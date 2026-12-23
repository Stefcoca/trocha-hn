"""Ficha de generalidades de un punto de estudio (proyecto): validar, ubicar por coordenada, crear y medir qué tan completa está.

Reglas del proyecto que cumple:
  * Municipio y departamento SALEN de la coordenada (punto en polígono sobre `limites_admin`); si la persona declara otro, se AVISA la discrepancia, no se corrige en silencio.
  * Cada variable declara si es declarada, derivada o medida y de dónde sale (config/variables_proyecto.yaml). Lo que aún no se puede llenar se muestra
    «no disponible», no se inventa.
  * Un proyecto nuevo nace sin aprobaciones, sin requisitos cumplidos y sin avance: nada se da por hecho.
Funciones puras: reciben los datos (tramos, límites, proyectos existentes) y no leen ni escriben archivos; la API es la que persiste.
"""
from __future__ import annotations

import math
import re
from datetime import date

import geopandas as gpd
import pandas as pd

from app.climate.risk import NIVEL
from shapely.geometry import Point

from app.integrations import planos
from app.lifecycle import gates

LIMITES_HN = {"lat": (12.9, 16.6), "lon": (-89.4, -83.1)}          # caja que contiene a Honduras, con holgura; descarta coordenadas absurdas
ORIGENES_DATOS = ("propio", "otra_persona")
LARGO_NOMBRE = (3, 120)
LARGO_TEXTO = 2000
CRS_METRICO = "EPSG:32616"
TOLERANCIA_COORDENADA_M = 2000.0                                    # más lejos que esto del proyecto, se avisa
CAMPOS_FICHA = ("lat", "lon", "responsable", "fecha_registro", "origen_datos", "observaciones", "municipio_declarado")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class FichaInvalida(ValueError):
    """La ficha no se puede guardar. `errores` lista cada problema en lenguaje llano."""

    def __init__(self, errores: list[str], avisos: list[str] | None = None):
        super().__init__("; ".join(errores))
        self.errores, self.avisos = errores, avisos or []


# ------------------------------------------------------------------ utilidades
def _numero(x, nombre: str, errores: list[str], *, minimo: float | None = None) -> float | None:
    if x is None or (isinstance(x, str) and not x.strip()):
        return None
    if isinstance(x, bool) or not isinstance(x, (int, float, str)):
        errores.append(f"{nombre} debe ser un número.")
        return None
    try:
        v = float(x)
    except ValueError:
        errores.append(f"{nombre} debe ser un número (llegó «{x}»).")
        return None
    if math.isnan(v) or math.isinf(v):
        errores.append(f"{nombre} no es un número válido.")
        return None
    if minimo is not None and v < minimo:
        errores.append(f"{nombre} no puede ser menor que {minimo:g}.")
        return None
    return v


def _texto(x, nombre: str, errores: list[str], *, largo=(0, LARGO_TEXTO), obligatorio: bool = False) -> str | None:
    if x is None or (isinstance(x, str) and not x.strip()):
        if obligatorio:
            errores.append(f"{nombre} es obligatorio.")
        return None
    if not isinstance(x, str):
        errores.append(f"{nombre} debe ser texto.")
        return None
    t = "\n".join(" ".join(linea.split()) for linea in _CONTROL.sub(" ", x).splitlines()).strip()      # sin caracteres de control; conserva los saltos de línea
    if len(t) < largo[0]:
        errores.append(f"{nombre} debe tener al menos {largo[0]} caracteres.")
    elif len(t) > largo[1]:
        errores.append(f"{nombre} no puede pasar de {largo[1]} caracteres.")
    return t


# ------------------------------------------------------------------ ubicación
def ubicar(lat: float, lon: float, limites) -> dict | None:
    """Municipio que contiene la coordenada, según `limites_admin`. None si cae fuera de todos o no hay capa de límites."""
    if limites is None or len(limites) == 0:
        return None
    hit = limites[limites.geometry.contains(Point(lon, lat))]
    if hit.empty:
        return None
    r = hit.iloc[0]
    return {"codigo": str(r["codigo"]), "municipio": r["municipio"], "departamento": r["departamento"]}


def tramo_mas_cercano(lat: float, lon: float, tramos, crs: str = CRS_METRICO) -> dict | None:
    """Tramo de la red más cercano a una coordenada (distancia en metros, en el CRS métrico). Sirve para proponer carretera y km al hacer clic en el mapa."""
    if tramos is None or len(tramos) == 0:
        return None
    p = gpd.GeoSeries([Point(lon, lat)], crs="EPSG:4326").to_crs(crs).iloc[0]
    d = tramos.to_crs(crs).geometry.distance(p)
    i = d.idxmin()
    t = tramos.loc[i]
    return {"tramo_id": t["tramo_id"], "carretera_id": t["carretera_id"], "nombre": t["nombre"], "km_ini": float(t["km_ini"]), "km_fin": float(t["km_fin"]),
            "distancia_m": round(float(d.loc[i]), 1)}


def centro_del_proyecto(proyecto: dict, tramos) -> tuple[float, float] | None:
    """Punto sobre el camino, a la mitad del proyecto. Es la coordenada que se sugiere cuando el proyecto no tiene una."""
    ids = planos.tramos_del_proyecto(proyecto, tramos)
    sel = tramos[tramos.tramo_id.isin(ids)].sort_values("km_ini")
    if sel.empty:
        return None
    p = sel.iloc[len(sel) // 2].geometry.interpolate(0.5, normalized=True)
    return round(p.y, 6), round(p.x, 6)


def _distancia_al_proyecto_m(lat: float, lon: float, proyecto: dict, tramos, crs: str = CRS_METRICO) -> float | None:
    ids = planos.tramos_del_proyecto(proyecto, tramos)
    sel = tramos[tramos.tramo_id.isin(ids)]
    if sel.empty:
        return None
    p = gpd.GeoSeries([Point(lon, lat)], crs="EPSG:4326").to_crs(crs).iloc[0]
    return float(sel.to_crs(crs).geometry.distance(p).min())


# ------------------------------------------------------------------ validar
def validar(datos: dict, tramos, limites, existentes: list[dict], tratamientos_validos: set[str] | None = None, id_actual: str | None = None) -> dict:
    """Revisa una ficha. Devuelve {valores, errores, avisos}; con errores no se guarda. Los avisos no impiden guardar pero se muestran."""
    errores: list[str] = []
    avisos: list[str] = []
    v: dict = {}
    v["nombre"] = _texto(datos.get("nombre"), "El nombre", errores, largo=LARGO_NOMBRE, obligatorio=True)
    v["descripcion"] = _texto(datos.get("descripcion"), "La descripción", errores)
    v["responsable"] = _texto(datos.get("responsable"), "El responsable", errores, largo=(2, 120))
    v["observaciones"] = _texto(datos.get("observaciones"), "Las observaciones", errores)
    origen = datos.get("origen_datos") or "propio"
    if origen not in ORIGENES_DATOS:
        errores.append(f"El origen de los datos debe ser uno de: {', '.join(ORIGENES_DATOS)}.")
    v["origen_datos"] = origen

    # ---- carretera y rango de km
    cid = datos.get("carretera_id")
    v["carretera_id"] = cid
    km_ini = _numero(datos.get("km_ini"), "El km inicial", errores, minimo=0)
    km_fin = _numero(datos.get("km_fin"), "El km final", errores, minimo=0)
    v["km_ini"], v["km_fin"] = km_ini, km_fin
    if not cid:
        errores.append("La carretera es obligatoria.")
    elif tramos is None or cid not in set(tramos.carretera_id):
        errores.append(f"La carretera «{cid}» no existe en la red.")
    elif km_ini is None or km_fin is None:
        errores.append("El km inicial y el km final son obligatorios.")
    elif km_ini >= km_fin:
        errores.append("El km inicial debe ser menor que el km final.")
    else:
        t = tramos[tramos.carretera_id == cid]
        lo, hi = float(t.km_ini.min()), float(t.km_fin.max())
        if km_ini < lo - 1e-9 or km_fin > hi + 1e-9:
            errores.append(f"El rango km {km_ini:g}–{km_fin:g} sale de la carretera {cid}, que va de km {lo:g} a {hi:g}.")
        elif not planos.tramos_del_proyecto({"carretera_id": cid, "km_ini": km_ini, "km_fin": km_fin}, tramos):
            errores.append(f"El rango km {km_ini:g}–{km_fin:g} no contiene ningún tramo de la red.")

    # ---- coordenada
    lat = _numero(datos.get("lat"), "La latitud", errores)
    lon = _numero(datos.get("lon"), "La longitud", errores)
    if (lat is None) != (lon is None):
        errores.append("La coordenada necesita latitud y longitud juntas.")
        lat = lon = None
    if lat is not None:
        if not (LIMITES_HN["lat"][0] <= lat <= LIMITES_HN["lat"][1] and LIMITES_HN["lon"][0] <= lon <= LIMITES_HN["lon"][1]):
            errores.append(f"La coordenada ({lat:g}, {lon:g}) queda fuera de Honduras. Revisa que la latitud sea positiva y la longitud negativa.")
            lat = lon = None
    v["lat"], v["lon"] = lat, lon

    # ---- opcionales
    trat = datos.get("tratamiento") or None
    if trat and tratamientos_validos is not None and trat not in tratamientos_validos:
        errores.append(f"El tratamiento «{trat}» no existe en el catálogo.")
    v["tratamiento"] = trat
    v["presupuesto"] = _numero(datos.get("presupuesto"), "El presupuesto", errores, minimo=0)
    v["municipio_declarado"] = datos.get("municipio_codigo") or None

    if errores:
        return {"valores": v, "errores": errores, "avisos": avisos}

    # ---- duplicados y traslapes (con el resto de proyectos)
    for e in existentes:
        if e["id"] == id_actual or e.get("carretera_id") != cid:
            continue
        if abs(e["km_ini"] - km_ini) < 1e-9 and abs(e["km_fin"] - km_fin) < 1e-9:
            errores.append(f"Ya existe el proyecto {e['id']} sobre la misma carretera y el mismo rango de km.")
        elif km_ini < e["km_fin"] and e["km_ini"] < km_fin:
            avisos.append(f"El rango se traslapa con el proyecto {e['id']} ({e['nombre']}).")

    # ---- coordenada contra límites y contra el proyecto
    if lat is not None:
        m = ubicar(lat, lon, limites)
        if limites is not None and len(limites) and m is None:
            avisos.append("La coordenada no cae en ningún municipio de la capa de límites; no se pudo determinar municipio y departamento.")
        elif m and v["municipio_declarado"] and str(v["municipio_declarado"]) != m["codigo"]:
            avisos.append(f"Declaraste el municipio {v['municipio_declarado']}, pero la coordenada cae en {m['municipio']} ({m['codigo']}). Se usa el de la coordenada; revisa cuál es el correcto.")
        d = _distancia_al_proyecto_m(lat, lon, {"carretera_id": cid, "km_ini": km_ini, "km_fin": km_fin}, tramos)
        if d is not None and d > TOLERANCIA_COORDENADA_M:
            avisos.append(f"La coordenada queda a {d / 1000:.1f} km del camino del proyecto; confirma que es la correcta.")
    return {"valores": v, "errores": errores, "avisos": avisos}


def nuevo_id(existentes: list[dict]) -> str:
    """Siguiente código `P-NNN` (no reutiliza los números de proyectos borrados)."""
    n = [int(m.group(1)) for e in existentes if (m := re.fullmatch(r"P-(\d+)", str(e.get("id", ""))))]
    return f"P-{(max(n) + 1) if n else 1:03d}"


def _armar(valores: dict, ficha_previa: dict | None, hoy: str) -> dict:
    ficha = dict(ficha_previa or {})
    ficha.update({"lat": valores["lat"], "lon": valores["lon"], "responsable": valores["responsable"], "origen_datos": valores["origen_datos"],
                  "observaciones": valores["observaciones"], "municipio_declarado": valores["municipio_declarado"]})
    ficha.setdefault("fecha_registro", hoy)
    return {k: valores[k] for k in ("nombre", "carretera_id", "km_ini", "km_fin", "descripcion", "tratamiento", "presupuesto")} | {"ficha": ficha}


def crear(datos: dict, tramos, limites, existentes: list[dict], tratamientos_validos: set[str] | None = None, hoy: str | None = None) -> tuple[dict, list[str]]:
    """Proyecto nuevo con su ficha. Lanza FichaInvalida si hay errores. Devuelve (proyecto, avisos)."""
    r = validar(datos, tramos, limites, existentes, tratamientos_validos)
    if r["errores"]:
        raise FichaInvalida(r["errores"], r["avisos"])
    v = r["valores"]
    ids = planos.tramos_del_proyecto(v, tramos)
    sel = tramos[tramos.tramo_id.isin(ids)]
    p = {"id": nuevo_id(existentes), **_armar(v, None, hoy or date.today().isoformat()),
         "costo_real": 0, "avance_fisico_pct": 0, "avance_programado_pct": 0, "requisitos_cumplidos": [], "aprobaciones": {}, "hitos": [], "lecciones": [],
         "ficticio": bool(sel["ficticio"].any()) if "ficticio" in sel else True}
    return p, r["avisos"]


def actualizar(proyecto: dict, datos: dict, tramos, limites, existentes: list[dict], tratamientos_validos: set[str] | None = None) -> tuple[dict, list[str]]:
    """Cambia campos de la ficha de un proyecto. El código y el ciclo (puertas, avance, hitos) NO se tocan."""
    ficha = proyecto.get("ficha") or {}
    base = {"nombre": proyecto["nombre"], "descripcion": proyecto.get("descripcion"), "carretera_id": proyecto["carretera_id"], "km_ini": proyecto["km_ini"],
            "km_fin": proyecto["km_fin"], "tratamiento": proyecto.get("tratamiento"), "presupuesto": proyecto.get("presupuesto"),
            "lat": ficha.get("lat"), "lon": ficha.get("lon"), "responsable": ficha.get("responsable"), "origen_datos": ficha.get("origen_datos"),
            "observaciones": ficha.get("observaciones"), "municipio_codigo": ficha.get("municipio_declarado")}
    fusion = {**base, **{k: v for k, v in datos.items() if k in base}}
    r = validar(fusion, tramos, limites, existentes, tratamientos_validos, id_actual=proyecto["id"])
    if r["errores"]:
        raise FichaInvalida(r["errores"], r["avisos"])
    nuevo = {**proyecto, **_armar(r["valores"], ficha, date.today().isoformat())}
    return nuevo, r["avisos"]


# ------------------------------------------------------------------ variables y completitud
def _ponderada(serie: pd.Series, pesos: pd.Series):
    v, w = pd.to_numeric(serie, errors="coerce"), pd.to_numeric(pesos, errors="coerce")
    ok = v.notna() & w.notna() & (w > 0)
    return None if not ok.any() else float((v[ok] * w[ok]).sum() / w[ok].sum())


def _moda(serie: pd.Series, pesos: pd.Series):
    d = pd.DataFrame({"v": serie, "w": pesos}).dropna(subset=["v"])
    return None if d.empty else d.groupby("v")["w"].sum().idxmax()


def valores(proyecto: dict, res, limites, ciclo_cfg: dict, terreno: dict | None = None, evidencia: dict | None = None) -> dict[str, dict]:
    """Valor y procedencia concreta de cada variable del catálogo para este proyecto. Lo que no se puede obtener queda en None.
    `terreno`: perfil del terreno ya calculado (app.terrain.perfil.perfil_proyecto); sin él, o sin DEM, las variables de terreno quedan vacías."""
    T = res.tramos
    sel = T[T.tramo_id.isin(planos.tramos_del_proyecto(proyecto, T))]
    ficha = proyecto.get("ficha") or {}
    out: dict[str, dict] = {}

    def poner(id_, valor, procedencia=None):
        out[id_] = {"valor": None if valor is None or (isinstance(valor, float) and math.isnan(valor)) else valor, "procedencia": procedencia}

    for k in ("id", "nombre", "descripcion", "carretera_id", "km_ini", "km_fin", "tratamiento", "presupuesto"):
        poner(k, proyecto.get(k))
    for k in ("responsable", "fecha_registro", "origen_datos"):
        poner(k, ficha.get(k))
    poner("lat", ficha.get("lat"))
    poner("lon", ficha.get("lon"))
    # municipio y departamento: de la coordenada si la hay y cae en un municipio; si no, de los tramos del proyecto (y se dice)
    m = ubicar(ficha["lat"], ficha["lon"], limites) if ficha.get("lat") is not None and ficha.get("lon") is not None else None
    if m:
        poner("municipio", f"{m['municipio']} ({m['codigo']})", "la coordenada")
        poner("departamento", m["departamento"], "la coordenada")
    elif not sel.empty:
        poner("municipio", _moda(sel.municipio, sel.longitud_m), "los tramos del proyecto (sin coordenada que lo confirme)")
        poner("departamento", _moda(sel.departamento, sel.longitud_m), "los tramos del proyecto (sin coordenada que lo confirme)")
    else:
        poner("municipio", None)
        poner("departamento", None)
    if sel.empty:
        for k in ("longitud_km", "tramos", "superficie", "clasificacion", "ancho_m", "tpda", "pendiente_pct", "lluvia_anual_mm", "riesgo_climatico_max", "nivel_ambiental",
                  "poblacion_directa", "escuelas", "centros_salud", "indice_condicion_medio", "tramos_inspeccionados"):
            poner(k, None)
    else:
        w = sel.longitud_m
        poner("longitud_km", round(float(w.sum()) / 1000, 2))
        poner("tramos", int(len(sel)))
        poner("superficie", _moda(sel.superficie, w))
        clasif = sel.clasificacion if "clasificacion" in sel and sel.clasificacion.notna().any() else sel.categoria_vial
        poner("clasificacion", _moda(clasif, w))
        for campo, nd in (("ancho_m", 1), ("tpda", 0), ("pendiente_pct", 1), ("lluvia_anual_mm", 0), ("indice_condicion", 1)):
            val = _ponderada(sel[campo], w) if campo in sel else None
            poner("indice_condicion_medio" if campo == "indice_condicion" else campo, None if val is None else round(val, nd))
        poner("riesgo_climatico_max", None if sel.riesgo_climatico.isna().all() else round(float(sel.riesgo_climatico.max()), 1))
        poner("nivel_ambiental", max(sel.nivel_ambiental, key=NIVEL.get))
        poner("poblacion_directa", int(sel.poblacion_directa.fillna(0).sum()))
        poner("escuelas", int(sel.escuelas.sum()))
        poner("centros_salud", int(sel.centros_salud.sum()))
        poner("tramos_inspeccionados", int(sel.indice_condicion.notna().sum()))
    poner("fase", gates.evaluar_puertas(proyecto, ciclo_cfg)["fase_actual_nombre"])
    ev = evidencia or {}
    poner("videos_registrados", ev.get("n_videos") or None, "evidencia del proyecto (videos registrados desde la PC)")
    poner("fecha_ultima_captura", ev.get("ultima_captura"), "fecha de captura declarada al registrar el video")
    poner("fotogramas_marcados", ev.get("fotogramas_marcados") or None, "inspección asistida por fotogramas")
    e = (terreno or {}).get("estadisticas") if (terreno or {}).get("disponible") else None
    if e:
        d = terreno["dem"]
        tipo = "sintético de la maqueta, ficticio" if d["ficticio"] else d["estado"].lower() + (", EXPERIMENTAL" if d.get("experimental") else "")
        proc = f"DEM «{d['archivo']}» ({tipo}; fuente: {d.get('fuente') or 'sin fuente'}); perfil cada {terreno['paso_m']} m, indicativo"
        poner("elevacion_min_m", None if e["elevacion_min_m"] is None else round(e["elevacion_min_m"], 0), proc)
        poner("elevacion_max_m", None if e["elevacion_max_m"] is None else round(e["elevacion_max_m"], 0), proc)
        poner("desnivel_m", None if e["subida_m"] is None else round(e["subida_m"], 0), proc + "; suma de subidas, ignorando variaciones de menos de " + f"{terreno['umbral_ruido_m']} m")
        poner("pendiente_dem_max_pct", None if e["pendiente_max_abs_pct"] is None else round(e["pendiente_max_abs_pct"], 1), proc + "; sobre elevación suavizada")
    else:
        for k in ("elevacion_min_m", "elevacion_max_m", "desnivel_m", "pendiente_dem_max_pct"):
            poner(k, None)
    return out


def completitud(proyecto: dict, res, limites, cfg: dict, terreno: dict | None = None, evidencia: dict | None = None) -> dict:
    """Variables del catálogo con su valor y estado: completa | pendiente | no_disponible (la etapa en que se llenan aún no existe)."""
    cat = cfg["variables_proyecto"]
    grupos = {g["id"]: g["nombre"] for g in cat["grupos"]}
    disponibles = set(cat.get("etapas_disponibles", []))
    vals = valores(proyecto, res, limites, cfg["ciclo"], terreno, evidencia)
    filas = []
    for var in cat["variables"]:
        dato = vals.get(var["id"], {"valor": None, "procedencia": None})
        falta = dato["valor"] is None or (isinstance(dato["valor"], str) and not dato["valor"].strip())
        estado = "no_disponible" if var["etapa"] not in disponibles else ("pendiente" if falta else "completa")
        filas.append({"id": var["id"], "nombre": var["nombre"], "grupo": var["grupo"], "grupo_nombre": grupos.get(var["grupo"], var["grupo"]), "origen": var["origen"],
                      "unidad": var.get("unidad"), "obligatoria": bool(var.get("obligatoria")), "etapa": var["etapa"], "estado": estado, "valor": dato["valor"],
                      "procedencia": dato["procedencia"] or var["procedencia"]})
    disp = [f for f in filas if f["estado"] != "no_disponible"]
    comp = [f for f in disp if f["estado"] == "completa"]
    ob_pend = [f["id"] for f in disp if f["obligatoria"] and f["estado"] == "pendiente"]
    sug = None if (proyecto.get("ficha") or {}).get("lat") is not None else centro_del_proyecto(proyecto, res.tramos)
    return {"variables": filas, "grupos": [{"id": g["id"], "nombre": g["nombre"]} for g in cat["grupos"]],
            "resumen": {"disponibles": len(disp), "completas": len(comp), "pendientes": len(disp) - len(comp), "no_disponibles": len(filas) - len(disp),
                        "obligatorias_pendientes": ob_pend, "porcentaje": round(100 * len(comp) / len(disp), 0) if disp else 0.0},
            "coordenada_sugerida": None if sug is None else {"lat": sug[0], "lon": sug[1]},
            "origen": {"estado": cat.get("estado"), "fuente": cat.get("fuente"), "nota": " ".join((cat.get("nota") or "").split())}}
