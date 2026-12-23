"""API REST. Toda la lógica vive en los módulos; aquí solo se arma la respuesta."""
from __future__ import annotations

import json
import math

import pandas as pd
from fastapi import APIRouter, Body, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from app import pipeline
from app.climate.risk import NIVEL
from app.condition import vision_generica
from app.config import settings
from app.data.backends import catalogo, esquemas, get_backend
from app.impact import zona as zona_mod
from app.integrations import planos
from app.lifecycle import dashboard as dash
from app.lifecycle import ficha as fch
from app.lifecycle import gates
from app.maintenance import plan as mant
from app.norms import criterios as crit_norm
from app.norms import registry
from app.prioritization import mcda
from app.vision import asistida
from app.vision import evidencia as evid
from app.vulnerability import calidad as vuln_calidad
from app.vulnerability import comparacion as vuln_comp
from app.vulnerability import index as vuln

router = APIRouter(prefix="/api")

COLUMNAS_MAPA = ["tramo_id", "carretera_id", "nombre", "superficie", "jerarquia", "categoria_vial", "categoria_vial_coincide", "km_ini", "km_fin", "longitud_m",
                 "indice_condicion", "categoria_condicion", "tratamiento_nombre", "costo_total", "prioridad", "posicion",
                 "riesgo_climatico", "categoria_riesgo", "nivel_ambiental", "poblacion_acumulada"]
CAPAS = {"comunidades": None, "localidades": None, "otros_lugares": None, "escuelas": None, "centros_salud": None, "puntos_interes": None, "zonas_productivas": None, "areas_protegidas": None,
         "bosque": None, "cauces": None, "amenazas": None, "limites_admin": None}


def _limpio(obj):
    """Convierte NaN/numpy a tipos JSON."""
    if isinstance(obj, dict):
        return {k: _limpio(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_limpio(v) for v in obj]
    if hasattr(obj, "item") and not isinstance(obj, (str, bytes)):
        obj = obj.item()
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    return obj


def _es_maqueta(res) -> bool:
    """Hay maqueta de verdad en uso. Un dataset FALTANTE no es maqueta: con una red real se dice «falta», no «maqueta» (ver `datasets_faltantes`)."""
    return any(e.estado == "MAQUETA" for e in res.estados.values())


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/meta")
def meta():
    res = pipeline.obtener()
    T = res.tramos
    cfg = res.config
    minx, miny, maxx, maxy = T.total_bounds
    return _limpio({
        "es_maqueta": _es_maqueta(res),
        "datasets_maqueta": [k for k, e in res.estados.items() if e.estado == "MAQUETA"],
        "datasets_reales": [k for k, e in res.estados.items() if e.estado == "REAL"],
        "datasets_faltantes": [k for k, e in res.estados.items() if e.estado == "FALTANTE" and not esquemas()[k].get("opcional")],
        "backend": get_backend().nombre,
        "limites": [[miny, minx], [maxy, maxx]],
        "resumen": {"tramos": len(T), "carreteras": int(T.carretera_id.nunique()), "km": round(T.longitud_m.sum() / 1000, 1),
                    "km_pavimentada": round(T[T.superficie == "pavimentada"].longitud_m.sum() / 1000, 1),
                    "km_no_pavimentada": round(T[T.superficie == "no_pavimentada"].longitud_m.sum() / 1000, 1),
                    "costo_total": round(float(T.costo_total.sum()), 0), "sin_inspeccion": int(T.indice_condicion.isna().sum()),
                    "poblacion_en_influencia": int(T.poblacion_directa.sum())},
        "longitud_tramo_m": cfg["general"]["red"]["longitud_tramo_m"],
        "origen": cfg["general"]["red"]["origen"],
        "moneda": cfg["tratamientos"]["moneda"],
        "categorias_condicion": cfg["condicion"]["categorias"],
        "categorias_riesgo": cfg["clima"]["categorias"],
        "escenarios": [{"id": e["id"], "nombre": e["nombre"]} for e in cfg["clima"]["escenarios"]],
        "presupuesto_por_defecto": cfg["priorizacion"]["presupuesto"]["disponible_hnl"],
        "avisos": res.avisos,
    })


@router.get("/tramos")
def tramos():
    res = pipeline.obtener()
    cols = COLUMNAS_MAPA + [f"riesgo_{e['id']}" for e in res.config["clima"]["escenarios"]]
    return pipeline.a_geojson(res.tramos, cols)


@router.get("/tramos/{tramo_id}")
def tramo(tramo_id: str):
    res = pipeline.obtener()
    fila = res.tramos[res.tramos.tramo_id == tramo_id]
    if fila.empty:
        raise HTTPException(404, f"No existe el tramo {tramo_id}")
    props = json.loads(pd.DataFrame(fila.drop(columns="geometry")).to_json(orient="records"))[0]
    com = res.comunidades[res.comunidades.tramo_id == tramo_id]
    return _limpio({
        "propiedades": props, **res.detalle[tramo_id],
        "comunidades": json.loads(pd.DataFrame(com.drop(columns="geometry")).to_json(orient="records")),
        "escenarios": [{"id": e["id"], "nombre": e["nombre"], "estado": e["estado"], "fuente": e.get("fuente"), "nota": e.get("nota", "").strip(),
                        "cambio_lluvia_extrema_pct": e["cambio_lluvia_extrema_pct"]} for e in res.config["clima"]["escenarios"]],
        "es_maqueta": _es_maqueta(res),
    })


@router.get("/secciones")
def secciones_disponibles():
    """Tramos que tienen terreno (DEM) para dibujar su sección típica. Un DEM cubre solo una parte de la red: el resto se dice «sin terreno», no se dibuja. Ver /tramos/{id}/seccion."""
    from app.terrain import perfil as terr
    from app.terrain import seccion as sec

    res = pipeline.obtener()
    dem = terr.buscar_dem()
    if dem is None:
        return {"disponible": False, "motivo": "No hay un DEM cargado (va en data/real/dem/).", "tramos": [], "total_tramos": int(len(res.tramos))}
    t = res.tramos.to_crs(terr.CRS_METRICO)
    lineas = {r.tramo_id: r.geometry for r in t.itertuples() if r.geometry.geom_type == "LineString"}
    con = sec.tramos_con_terreno(lineas, dem["ruta"])
    filas = res.tramos[res.tramos.tramo_id.isin(con)].sort_values(["carretera_id", "km_ini"])
    return _limpio({"disponible": True, "dem": {**terr.info_dem(dem["ruta"]), "estado": dem["estado"]}, "total_tramos": int(len(res.tramos)),
                    "tramos": [{"tramo_id": r.tramo_id, "nombre": r.nombre, "carretera_id": r.carretera_id, "km_ini": r.km_ini, "km_fin": r.km_fin} for r in filas.itertuples()]})


@router.get("/tramos/{tramo_id}/seccion")
def tramo_seccion(tramo_id: str, pos: float = Query(0.5, ge=0, le=1, description="Posición a lo largo del tramo, de 0 (inicio) a 1 (fin)")):
    """Sección típica del camino sobre el terreno del DEM, en una posición del tramo, para cada escenario (acceso o penetración de tierra, con balasto, vecinal), y el movimiento
    de tierra estimado del tramo. Simulación para decidir: medidas del Manual, taludes y cuneta SUPUESTOS (config/secciones_tipicas.yaml). Sin DEM, o con un DEM que no cubre el
    tramo, lo dice: no inventa terreno. Ver app/terrain/seccion.py."""
    from app.terrain import perfil as terr
    from app.terrain import seccion as sec

    res = pipeline.obtener()
    fila = res.tramos[res.tramos.tramo_id == tramo_id]
    if fila.empty:
        raise HTTPException(404, f"No existe el tramo {tramo_id}")
    cfg = res.config["secciones_tipicas"]
    base = {"tramo_id": tramo_id, "secciones": cfg["secciones"], "supuestos": cfg["supuestos"], "es_maqueta": _es_maqueta(res)}
    dem = terr.buscar_dem()
    if dem is None:
        return _limpio({**base, "disponible": False, "motivo": "No hay un DEM cargado: no hay terreno para dibujar la sección (ver docs/11, el DEM va en data/real/dem/)."})
    linea = fila.to_crs(terr.CRS_METRICO).geometry.iloc[0]
    if linea.geom_type == "MultiLineString":
        from shapely.ops import linemerge
        linea = linemerge(linea)
    try:
        out = sec.analizar_tramo(linea, dem["ruta"], cfg, pos)
    except Exception as e:  # noqa: BLE001  (un DEM ilegible no debe tumbar la pantalla)
        return _limpio({**base, "disponible": False, "motivo": f"No se pudo leer el DEM: {e}"})
    return _limpio({**base, **out, "dem": {**terr.info_dem(dem["ruta"]), "estado": dem["estado"]}})


@router.get("/capas/{nombre}")
def capa(nombre: str):
    if nombre not in CAPAS:
        raise HTTPException(404, f"Capa desconocida. Disponibles: {sorted(CAPAS)}")
    if nombre == "comunidades":
        return pipeline.a_geojson(pipeline.obtener().comunidades)
    if get_backend().estado(nombre).estado == "FALTANTE":      # un dataset opcional sin datos (p. ej. localidades) es una capa vacía, no un error
        return {"type": "FeatureCollection", "features": []}
    gdf = get_backend().leer(nombre)
    if nombre == "limites_admin":
        gdf = limites_para_mapa(gdf, pipeline.obtener().tramos.total_bounds)
    return pipeline.a_geojson(gdf)


# Margen (en grados, ~28 km) alrededor de la red y tolerancia de simplificación (~55 m) de los límites que se dibujan en el mapa.
MARGEN_LIMITES_GRADOS = 0.25
TOLERANCIA_LIMITES_GRADOS = 0.0005


def limites_para_mapa(limites, caja):
    """Los límites municipales de TODO el país pesan decenas de MB (56 MB en JSON) y congelaban el navegador. El mapa solo necesita los municipios
    cercanos a la red, con el borde simplificado. Los datos completos siguen en el backend (ficha y vulnerabilidad los leen directo)."""
    import shapely
    xmin, ymin, xmax, ymax = caja
    cerca = limites[limites.intersects(shapely.box(xmin - MARGEN_LIMITES_GRADOS, ymin - MARGEN_LIMITES_GRADOS, xmax + MARGEN_LIMITES_GRADOS, ymax + MARGEN_LIMITES_GRADOS))].copy()
    cerca["geometry"] = cerca.geometry.simplify(TOLERANCIA_LIMITES_GRADOS, preserve_topology=True)
    return cerca


@router.get("/zona")
def zona(proyecto: str | None = Query(None, description="ID de un proyecto: limita el análisis a las comunidades de sus tramos")):
    """Cobertura de servicios (escuelas, salud, farmacias, mercados...) por comunidad y por servicio. Umbrales: config/servicios_zona.yaml (todos supuestos)."""
    res = pipeline.obtener()
    cfg = res.config["servicios_zona"]
    backend = get_backend()
    com = pd.DataFrame(res.comunidades.drop(columns="geometry"))
    alcance = {"tipo": "red", "id": None, "nombre": "Toda la red"}
    if proyecto:
        p, _, tr = _proyecto_y_tramos(proyecto)
        com = com[com["tramo_id"].isin(set(tr.tramo_id))]
        alcance = {"tipo": "proyecto", "id": p["id"], "nombre": p["nombre"]}
    n_puntos = {}
    for svc in cfg["servicios"]:
        try:
            n_puntos[svc["id"]] = len(zona_mod.puntos_del_servicio(backend.leer(svc["dataset"]), svc))
        except FileNotFoundError:
            n_puntos[svc["id"]] = 0
    estado_datos = {s["dataset"]: res.estados[s["dataset"]].estado for s in cfg["servicios"] if s["dataset"] in res.estados}
    out = zona_mod.analizar(com, cfg["servicios"], n_puntos, estado_datos)
    out["alcance"] = alcance
    out["es_maqueta"] = any(e == "MAQUETA" for e in estado_datos.values())
    out["nota"] = ("Tiempo por la red desde el tramo de la comunidad al servicio más cercano; no incluye el trayecto a pie ni la espera. "
                   "Los umbrales de cada servicio son supuestos (config/servicios_zona.yaml): es una ilustración, no un diagnóstico.")
    return _limpio(out)


def _priorizacion(presupuesto: float | None, metodo: str | None, pesos: dict | None, escenario: str | None) -> dict:
    res = pipeline.obtener()
    cfg = res.config["priorizacion"]
    tabla = pd.DataFrame(res.tramos.drop(columns="geometry"))
    ids_esc = [e["id"] for e in res.config["clima"]["escenarios"]]
    escenario = escenario or cfg["escenario_riesgo_referencia"]
    if escenario not in ids_esc:
        raise HTTPException(422, f"Escenario desconocido. Disponibles: {ids_esc}")
    tabla["riesgo_climatico"] = tabla[f"riesgo_{escenario}"]
    try:
        rank = mcda.priorizar(tabla, cfg, pesos)
    except ValueError as e:
        raise HTTPException(422, str(e))
    rutinarios = set(cfg.get("tratamientos_rutinarios", []))
    es_rut = rank["tratamiento"].isin(rutinarios)
    sin_insp = rank["indice_condicion"].isna()
    excluir = cfg.get("excluir_rutinario_del_ranking", False)
    candidatos = rank[~sin_insp & ~(es_rut & excluir)].reset_index(drop=True)
    candidatos["posicion"] = candidatos.index + 1
    presupuesto = cfg["presupuesto"]["disponible_hnl"] if presupuesto is None else presupuesto
    metodo = metodo or cfg["presupuesto"]["metodo"]
    try:
        sel = mcda.seleccionar_por_presupuesto(candidatos, presupuesto, metodo)
    except ValueError as e:
        raise HTTPException(422, str(e))
    cols = ["posicion", "tramo_id", "carretera_id", "nombre", "km_ini", "km_fin", "longitud_m", "superficie", "indice_condicion",
            "categoria_condicion", "tratamiento_nombre", "costo_total", "costo_acumulado", "financiado", "puntaje", "puntaje_base",
            "factor_necesidad", "poblacion_acumulada", "riesgo_climatico", "nivel_ambiental", "beneficio_costo", "desglose"]
    fin = sel[sel.financiado]
    suma_w = sum(float((pesos or {}).get(c["id"], c["peso"])) for c in cfg["criterios"])
    return _limpio({
        "criterios": [{"id": c["id"], "nombre": c["nombre"], "peso": float((pesos or {}).get(c["id"], c["peso"])),
                       "peso_pct": round(100 * float((pesos or {}).get(c["id"], c["peso"])) / suma_w, 1),
                       "peso_por_defecto": c["peso"], "estado": c["estado"], "fuente": c.get("fuente"), "nota": c.get("nota", "")}
                      for c in cfg["criterios"]],
        "modulacion_necesidad": cfg.get("modulacion_necesidad"),
        "escenario": escenario, "presupuesto": presupuesto, "metodo": metodo,
        "resumen": {"candidatos": len(sel), "financiados": int(sel.financiado.sum()), "costo_candidatos": round(float(sel.costo_total.sum()), 0),
                    "costo_financiado": round(float(fin.costo_total.sum()), 0), "saldo": round(presupuesto - float(fin.costo_total.sum()), 0),
                    "km_financiados": round(float(fin.longitud_m.sum()) / 1000, 1),
                    "poblacion_directa_financiada": int(fin.poblacion_directa.sum())},
        "rutinario": {"excluido_del_ranking": excluir, "tramos": int(es_rut.sum()), "km": round(float(rank[es_rut].longitud_m.sum()) / 1000, 1),
                      "costo_anual": round(float(rank[es_rut].costo_total.sum()), 0)},
        "sin_inspeccion": sorted(rank[sin_insp].tramo_id),
        "ranking": json.loads(sel[cols].to_json(orient="records")),
    })


@router.get("/priorizacion")
def priorizacion(presupuesto: float | None = Query(None, ge=0), metodo: str | None = None, escenario: str | None = None):
    return _priorizacion(presupuesto, metodo, None, escenario)


@router.post("/priorizacion")
def priorizacion_con_pesos(cuerpo: dict = Body(...)):
    """Cuerpo: {pesos: {criterio: peso}, presupuesto, metodo, escenario}. No modifica config/: es exploratorio."""
    return _priorizacion(cuerpo.get("presupuesto"), cuerpo.get("metodo"), cuerpo.get("pesos"), cuerpo.get("escenario"))


@router.get("/mantenimiento")
def mantenimiento(presupuesto: float | None = Query(None, ge=0)):
    """Necesidad de conservación de la red, costo anual equivalente y Plan Anual de Mantenimiento con un presupuesto."""
    res = pipeline.obtener()
    cfg = res.config["mantenimiento"]
    T = pd.DataFrame(res.tramos.drop(columns="geometry"))
    por_defecto = cfg["presupuesto"]["anual_conservacion_hnl"]
    return _limpio({
        "presupuesto_por_defecto": por_defecto,
        "resumen_red": mant.resumen_red(T),
        "plan": mant.plan_anual(T, por_defecto if presupuesto is None else presupuesto),
        "sin_historial": cfg["sin_historial"]["nota"].strip(),
        "ciclos": [{"id": c["id"], "regimen": c["regimen"], "ciclo_anios": c["ciclo_anios"], "estado": c["estado"], "fuente": c.get("fuente"), "nota": c.get("nota", "")}
                   for c in cfg["tratamientos"]],
    })


# ---------------- ciclo del proyecto ----------------
def _vista_proyecto(p: dict, res) -> dict:
    cfg = res.config["ciclo"]
    T = res.tramos
    ids = planos.tramos_del_proyecto(p, T)
    sel = T[T.tramo_id.isin(ids)]
    return {**p, "ciclo": gates.evaluar_puertas(p, cfg), "seguimiento": gates.seguimiento(p, cfg),
            "tramos": ids,
            "indicadores": None if sel.empty else {
                "longitud_km": round(float(sel.longitud_m.sum()) / 1000, 2),
                "tramos_sin_inspeccion": int(sel.indice_condicion.isna().sum()),
                "indice_condicion_medio": None if sel.indice_condicion.isna().all() else round(float(sel.indice_condicion.mean()), 1),
                "costo_estimado_sistema": round(float(sel.costo_total.sum()), 0),
                "poblacion_directa": int(sel.poblacion_directa.sum()),
                "poblacion_acumulada_max": int(sel.poblacion_acumulada.max()),
                "prioridad_media": round(float(sel.prioridad.mean()), 1),
                "riesgo_climatico_max": round(float(sel.riesgo_climatico.max()), 1),
                "nivel_ambiental": max(sel.nivel_ambiental, key=NIVEL.get)}}


@router.get("/proyectos")
def proyectos():
    res = pipeline.obtener()
    cfg = res.config["ciclo"]
    return _limpio({"fases": [{"id": f["id"], "nombre": f["nombre"], "etapas": [{"id": e["id"], "nombre": e["nombre"]} for e in f["etapas"]]} for f in cfg["fases"]],
                    "fuente": {"estado": cfg["estado"], "fuente": cfg["fuente"], "nota": cfg["nota"].strip()},
                    "proyectos": [_vista_proyecto(p, res) for p in get_backend().leer_proyectos()]})


def _limites():
    """Capa de límites municipales (para ubicar una coordenada). None si no hay."""
    try:
        return get_backend().leer("limites_admin")
    except FileNotFoundError:
        return None


def _tratamientos_validos(res) -> set[str]:
    return {t["id"] for t in res.config["tratamientos"]["tratamientos"]}


@router.get("/variables-proyecto")
def variables_proyecto():
    """Catálogo de variables de un punto de estudio: cuáles declara una persona, cuáles se derivan y cuáles se miden, y de dónde sale cada una."""
    return _limpio(pipeline.obtener().config["variables_proyecto"])


@router.get("/ubicar")
def ubicar(lat: float = Query(...), lon: float = Query(...)):
    """Dada una coordenada: municipio y departamento, y el tramo de la red más cercano con la carretera y el rango de km que se proponen para el proyecto."""
    res = pipeline.obtener()
    dentro = (fch.LIMITES_HN["lat"][0] <= lat <= fch.LIMITES_HN["lat"][1]) and (fch.LIMITES_HN["lon"][0] <= lon <= fch.LIMITES_HN["lon"][1])
    if not dentro:
        return {"lat": lat, "lon": lon, "dentro_de_honduras": False, "municipio": None, "tramo_cercano": None, "propuesta": None,
                "aviso": "La coordenada queda fuera de Honduras. Revisa que la latitud sea positiva y la longitud negativa."}
    cerca = fch.tramo_mas_cercano(lat, lon, res.tramos)
    cerca_ok = cerca is not None and cerca["distancia_m"] <= fch.TOLERANCIA_COORDENADA_M
    return _limpio({"lat": lat, "lon": lon, "dentro_de_honduras": True, "municipio": fch.ubicar(lat, lon, _limites()), "tramo_cercano": cerca,
                    "propuesta": {"carretera_id": cerca["carretera_id"], "km_ini": cerca["km_ini"], "km_fin": cerca["km_fin"]} if cerca_ok else None,
                    "aviso": None if cerca_ok else "No hay ningún camino de la red a menos de 2 km de esa coordenada."})


@router.post("/proyectos/validar")
def proyecto_validar(cuerpo: dict = Body(...)):
    """Revisa una ficha sin guardarla: errores (impiden guardar) y avisos (no lo impiden)."""
    res = pipeline.obtener()
    r = fch.validar(cuerpo, res.tramos, _limites(), get_backend().leer_proyectos(), _tratamientos_validos(res), id_actual=cuerpo.get("id"))
    return {"ok": not r["errores"], "errores": r["errores"], "avisos": r["avisos"]}


def _guardar_proyectos(backend, lista: list[dict]):
    try:
        backend.guardar_proyectos(lista)
    except NotImplementedError as e:
        raise HTTPException(501, str(e)) from e


@router.post("/proyectos", status_code=201)
def proyecto_crear(cuerpo: dict = Body(...)):
    """Crea un proyecto (punto de estudio) con su ficha de generalidades. El código se asigna solo."""
    res, backend = pipeline.obtener(), get_backend()
    lista = backend.leer_proyectos()
    try:
        p, avisos = fch.crear(cuerpo, res.tramos, _limites(), lista, _tratamientos_validos(res))
    except fch.FichaInvalida as e:
        raise HTTPException(422, " · ".join(e.errores)) from e
    _guardar_proyectos(backend, [*lista, p])
    return _limpio({"proyecto": _vista_proyecto(p, res), "avisos": avisos})


@router.put("/proyectos/{pid}/ficha")
def proyecto_ficha(pid: str, cuerpo: dict = Body(...)):
    """Cambia la ficha de un proyecto. El código y el ciclo (puertas, avance, hitos) no se tocan."""
    res, backend = pipeline.obtener(), get_backend()
    lista = backend.leer_proyectos()
    i = next((i for i, p in enumerate(lista) if p["id"] == pid), None)
    if i is None:
        raise HTTPException(404, f"No existe el proyecto {pid}")
    try:
        nuevo, avisos = fch.actualizar(lista[i], cuerpo, res.tramos, _limites(), lista, _tratamientos_validos(res))
    except fch.FichaInvalida as e:
        raise HTTPException(422, " · ".join(e.errores)) from e
    lista[i] = nuevo
    _guardar_proyectos(backend, lista)
    return _limpio({"proyecto": _vista_proyecto(nuevo, res), "avisos": avisos})


def _municipios_para_dashboard(res):
    """Filas de vulnerabilidad municipal para el dashboard. Calcularlas cuesta ~1 s: se guardan en el resultado del pipeline, que se reconstruye solo
    cuando cambian los datos o la config, y por eso la caché no queda vieja. Sin datos de vulnerabilidad devuelve None (el dashboard lo declara)."""
    if not hasattr(res, "_municipios_vuln"):
        try:
            res._municipios_vuln = _vulnerabilidad(None, None, None)["municipios"]
        except (HTTPException, FileNotFoundError, KeyError):
            res._municipios_vuln = None
    return res._municipios_vuln


@router.get("/terreno/discrepancia")
def terreno_discrepancia(solo_revisar: bool = Query(False, description="Solo los tramos marcados «revisar en campo»")):
    """Discrepancia de pendiente por tramo entre el DTM de GEM-15 y Copernicus GLO-30. Pasa la tolerancia (config/terreno.yaml → discrepancia, SUPUESTO) → «revisar en campo».
    No dice cuál modelo acierta. Sin los dos modelos lo dice y no inventa. Ver app/terrain/discrepancia.py."""
    from app.terrain import discrepancia as dis

    res = pipeline.obtener()
    if not hasattr(res, "_discrepancia"):
        res._discrepancia = dis.discrepancia_de_la_red(res.tramos, res.config["terreno"])
    out = res._discrepancia
    if solo_revisar:
        out = {**out, "tramos": [t for t in out["tramos"] if t["revisar_en_campo"]]}
    return _limpio({**out, "es_maqueta": _es_maqueta(res)})


@router.get("/proyectos/{pid}/terreno")
def proyecto_terreno(pid: str):
    """Perfil del terreno del proyecto desde el DEM (REAL en data/real/dem/ o el sintético de la maqueta). Si no hay DEM lo dice: no inventa."""
    from app.terrain import perfil as terr

    p = next((x for x in get_backend().leer_proyectos() if x["id"] == pid), None)
    if p is None:
        raise HTTPException(404, f"No existe el proyecto {pid}")
    res = pipeline.obtener()
    return _limpio(terr.perfil_proyecto(p, res.tramos, res.config["terreno"]))


@router.get("/proyectos/{pid}/vista")
def proyecto_vista(pid: str, presupuesto: float | None = Query(None, ge=0), escenario: str | None = None):
    """El camino del proyecto sobre el relieve: hoy y con lo que alcanza el presupuesto (la priorización de toda la red decide qué se financia).
    El «después» es una categoría supuesta; el sistema no modela el efecto de la obra sobre el riesgo. Ver app/terrain/vista.py."""
    from app.terrain import perfil as terr
    from app.terrain import vista as vis

    p, res, tr = _proyecto_y_tramos(pid)
    prio = _priorizacion(presupuesto, None, None, escenario)
    try:
        cauces = get_backend().leer("cauces")
    except FileNotFoundError:
        cauces = None
    return _limpio(vis.armar_vista(p, tr, cauces, prio, res.config, terr.buscar_dem(), _es_maqueta(res)))


# ------------------------------------------------------------------ evidencia en video
def _proyecto_y_tramos(pid: str):
    p = next((x for x in get_backend().leer_proyectos() if x["id"] == pid), None)
    if p is None:
        raise HTTPException(404, f"No existe el proyecto {pid}")
    res = pipeline.obtener()
    ids = planos.tramos_del_proyecto(p, res.tramos)
    return p, res, res.tramos[res.tramos.tramo_id.isin(ids)]


def _evidencia(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except evid.EvidenciaError as e:
        raise HTTPException(422, str(e)) from e


@router.get("/proyectos/{pid}/evidencia")
def proyecto_evidencia(pid: str):
    """Videos registrados del proyecto, con su procedencia, y el aviso de privacidad."""
    _proyecto_y_tramos(pid)
    return _evidencia(evid.resumen, pid)


@router.post("/proyectos/{pid}/videos/validar")
def validar_video(pid: str, datos: dict = Body(...)):
    """Valida un registro de video sin copiar nada: errores, avisos y resumen de la traza."""
    _, res, tp = _proyecto_y_tramos(pid)
    return evid.validar(datos, res.config, tp)


@router.post("/proyectos/{pid}/videos", status_code=201)
def registrar_video(pid: str, datos: dict = Body(...)):
    """Registra un video desde una carpeta de la PC (se copia a data/local/proyectos/<id>/evidencia/). No se sube por el navegador."""
    _, res, tp = _proyecto_y_tramos(pid)
    return _evidencia(evid.registrar, pid, datos, res.config, tp)


@router.post("/proyectos/{pid}/videos/{vid}/fotogramas")
def extraer_fotogramas(pid: str, vid: str, datos: dict = Body(default={})):
    """Extrae fotogramas cada X metros, los georreferencia con la traza y los asigna al tramo más cercano del proyecto."""
    _, res, tp = _proyecto_y_tramos(pid)
    return _evidencia(evid.extraer, pid, vid, tp, res.config, datos.get("cada_m"), float(datos.get("desfase_s") or 0.0))


@router.get("/proyectos/{pid}/videos/{vid}/fotogramas")
def listar_fotogramas(pid: str, vid: str):
    _, _, tp = _proyecto_y_tramos(pid)
    fs = _evidencia(evid.fotogramas, pid, vid)
    superficie = dict(zip(tp.tramo_id, tp.superficie))
    marcas = _evidencia(asistida.leer_marcas, pid)["fotogramas"]
    return [{**f, "superficie": superficie.get(f["tramo_id"]), "marca": marcas.get(f["frame_id"])} for f in fs]


@router.get("/proyectos/{pid}/fotogramas/{frame_id}.jpg")
def imagen_fotograma(pid: str, frame_id: str):
    _proyecto_y_tramos(pid)
    ruta = _evidencia(evid.ruta_imagen, pid, frame_id)
    if ruta is None:
        raise HTTPException(404, "No existe ese fotograma")
    return FileResponse(ruta, media_type="image/jpeg")


@router.get("/clases-dano/{superficie}")
def clases_dano(superficie: str):
    """Clases de daño que se pueden marcar en un fotograma, con su definición y la descripción de cada severidad (ml/classes.yaml)."""
    if superficie not in ("pavimentada", "no_pavimentada"):
        raise HTTPException(404, "Superficie desconocida (pavimentada o no_pavimentada)")
    return {"superficie": superficie, "clases": asistida.clases(superficie), "estado": "supuesto",
            "nota": "Rangos orientativos de ml/classes.yaml; confirmar contra el manual antes de usarlos en campo."}


@router.get("/proyectos/{pid}/marcas")
def listar_marcas(pid: str):
    """Revisiones de fotogramas del proyecto (quién, cuándo, qué daño) y las inspecciones que generan por tramo."""
    _, res, tp = _proyecto_y_tramos(pid)
    i, d, r = asistida.inspecciones_de_un_proyecto(pid, res.tramos, res.config)
    return {"marcas": _evidencia(asistida.leer_marcas, pid)["fotogramas"], "conteo": asistida.conteo(pid), "resumen_inspeccion": r,
            "inspecciones": i.to_dict("records"), "danos": d.to_dict("records")}


@router.put("/proyectos/{pid}/fotogramas/{frame_id}/marca")
def marcar_fotograma(pid: str, frame_id: str, datos: dict = Body(...)):
    """Una persona revisa un fotograma: marca los daños (lista vacía = sin daño). Reemplaza su marca anterior y rehace la condición de los tramos."""
    _, res, tp = _proyecto_y_tramos(pid)
    m = _evidencia(asistida.marcar, pid, frame_id, datos, tp)
    pipeline.invalidar()
    return m


@router.delete("/proyectos/{pid}/fotogramas/{frame_id}/marca")
def quitar_marca(pid: str, frame_id: str):
    _proyecto_y_tramos(pid)
    quito = _evidencia(asistida.quitar_marca, pid, frame_id)
    if not quito:
        raise HTTPException(404, "Ese fotograma no tiene marca")
    pipeline.invalidar()
    return {"quitada": True}


@router.get("/proyectos/{pid}/dashboard")
def proyecto_dashboard(pid: str):
    """Dashboard del punto de estudio: los factores de UN proyecto juntos y enlazados, cada uno con su fuente."""
    p = next((p for p in get_backend().leer_proyectos() if p["id"] == pid), None)
    if p is None:
        raise HTTPException(404, f"No existe el proyecto {pid}")
    res = pipeline.obtener()
    return _limpio(dash.construir(p, res, _municipios_para_dashboard(res), _limites()))


def _editar_proyecto(pid: str, fn):
    backend = get_backend()
    lista = backend.leer_proyectos()
    i = next((i for i, p in enumerate(lista) if p["id"] == pid), None)
    if i is None:
        raise HTTPException(404, f"No existe el proyecto {pid}")
    try:
        lista[i] = fn(lista[i])
    except ValueError as e:
        raise HTTPException(409, str(e))
    backend.guardar_proyectos(lista)
    return _limpio(_vista_proyecto(lista[i], pipeline.obtener()))


@router.post("/proyectos/{pid}/puertas/{puerta_id}/aprobar")
def aprobar(pid: str, puerta_id: str, cuerpo: dict = Body(default={})):
    cfg = pipeline.obtener().config["ciclo"]
    return _editar_proyecto(pid, lambda p: gates.aprobar_puerta(p, puerta_id, cuerpo.get("rol") or "sin especificar", cfg))


@router.post("/proyectos/{pid}/requisitos/{requisito_id}")
def requisito(pid: str, requisito_id: str, cuerpo: dict = Body(...)):
    cfg = pipeline.obtener().config["ciclo"]
    return _editar_proyecto(pid, lambda p: gates.marcar_requisito(p, requisito_id, bool(cuerpo.get("cumplido")), cfg))


@router.get("/integracion/planos/{pid}")
def paquete_planos(pid: str):
    p = next((p for p in get_backend().leer_proyectos() if p["id"] == pid), None)
    if p is None:
        raise HTTPException(404, f"No existe el proyecto {pid}")
    return _limpio(planos.paquete_diseno(p, pipeline.obtener()))


# ---------------- vulnerabilidad territorial ----------------
def _vulnerabilidad(pesos: dict | None, escenario: str | None, metodo: str | None, referencia: str | None = None) -> dict:
    res = pipeline.obtener()
    cfg = res.config["vulnerabilidad"]
    backend = get_backend()
    try:
        ind = backend.leer("indicadores_municipales").set_index("codigo")
        lim = backend.leer("limites_admin").set_index("codigo")
    except FileNotFoundError:
        raise HTTPException(404, "No hay indicadores municipales ni límites reales cargados: la vulnerabilidad no se calcula con datos de maqueta sobre un lugar real. "
                                 "Carga indicadores_municipales y limites_admin (docs/11).")
    escenarios = {e["id"]: e for e in res.config["clima"]["escenarios"]}
    escenario = escenario or res.config["priorizacion"]["escenario_riesgo_referencia"]
    if escenario not in escenarios:
        raise HTTPException(422, f"Escenario desconocido. Disponibles: {sorted(escenarios)}")
    if metodo and metodo not in ("media_ponderada", "geometrica"):
        raise HTTPException(422, "metodo debe ser media_ponderada o geometrica")
    cfg_uso = {**cfg, "agregacion": {**cfg["agregacion"], "metodo": metodo or cfg["agregacion"]["metodo"]}}
    if pesos:
        cfg_uso["dimensiones"] = [{**d, "peso": float(pesos.get(d["id"], d["peso"]))} for d in cfg["dimensiones"]]
    try:
        tabla, avisos = vuln.calcular(ind, cfg_uso, escenario=escenarios[escenario])
        sens = vuln.sensibilidad(ind, cfg_uso, escenario=escenarios[escenario])
        tabla = vuln.prioridad_vial(tabla, cfg_uso)
    except ValueError as e:
        raise HTTPException(422, str(e))
    tabla = tabla.join(sens["por_unidad"][["posicion_mediana", "posicion_p05", "posicion_p95", "frecuencia_top_n"]])
    sin_poligono = sorted(set(tabla.index) - set(lim.index))
    sin_datos = sorted(set(lim.index) - set(tabla.index))
    if sin_poligono:
        avisos.append(f"{len(sin_poligono)} municipios con indicadores pero sin polígono: {sin_poligono[:5]}")
    if sin_datos:
        avisos.append(f"{len(sin_datos)} municipios sin indicadores: {sin_datos[:5]}")
    tabla = tabla.join(lim[["municipio", "departamento"]])
    # calidad de los datos (año de cada indicador) y comparación con INFORM: ambos opcionales
    def _opcional(ds):
        try:
            return backend.leer(ds)
        except FileNotFoundError:
            return None
    anios = _opcional("anios_indicadores")
    confianza, calidad, calidad_ind = vuln_calidad.calidad_datos(ind, anios, cfg_uso)
    tabla["confianza_datos_pct"] = confianza
    anio_de = {d["campo"]: d["anio"] for d in calidad_ind}
    inform = _opcional("inform_municipal")
    if inform is None:
        comparacion = {"disponible": False, "motivo": "No hay datos INFORM cargados (dataset inform_municipal).", "referencias": vuln_comp.REFERENCIAS}
    else:
        try:
            comparacion = vuln_comp.comparar(tabla, inform.set_index("codigo"), referencia or "riesgo_actual")
        except ValueError as e:
            raise HTTPException(422, str(e))
        comparacion["estado_datos"] = backend.estado("inform_municipal").estado
    # vínculo con la red inventariada
    T = res.tramos
    enlace = {}
    for cod, g in T.groupby("codigo_municipio"):
        top = g.sort_values("prioridad", ascending=False).head(5)
        enlace[cod] = {"tramos": len(g), "km": round(float(g.longitud_m.sum()) / 1000, 1), "costo_total": round(float(g.costo_total.sum()), 0),
                       "indice_condicion_medio": None if g.indice_condicion.isna().all() else round(float(g.indice_condicion.mean()), 1),
                       "carreteras": sorted(g.carretera_id.unique()),
                       "tramos_prioritarios": top[["tramo_id", "nombre", "prioridad", "tratamiento_nombre", "costo_total"]].to_dict("records")}
    tabla["tramos_en_sistema"] = pd.Series({c: e["tramos"] for c, e in enlace.items()}).reindex(tabla.index, fill_value=0)
    dims = [d for d in cfg_uso["dimensiones"] if f"dim_{d['id']}" in tabla.columns]
    cols_mapa = ["codigo", "municipio", "departamento", "poblacion", "vulnerabilidad", "categoria", "posicion", "prioridad_vial", "posicion_vial",
                 "frecuencia_top_n", "tramos_en_sistema", "confianza_datos_pct"] + [f"dim_{d['id']}" for d in dims]
    geo = lim[["municipio", "departamento", "geometry"]].join(tabla.drop(columns=["municipio", "departamento"]), how="inner").reset_index()
    filas = json.loads(tabla.reset_index().drop(columns=[c for c in ("ficticio",) if c in tabla.columns]).sort_values("posicion").to_json(orient="records"))
    campo_de = {i["id"]: i["campo"] for d in cfg_uso["dimensiones"] for i in d["indicadores"]}
    for fila in filas:                                   # año de referencia junto a cada valor del desglose
        for dd in fila.get("desglose") or []:
            for ii in dd["indicadores"]:
                ii["anio"] = anio_de.get(campo_de.get(ii["id"]))
    suma = sum(d["peso"] for d in dims)
    return _limpio({
        "es_maqueta": backend.estado("indicadores_municipales").estado != "REAL" or backend.estado("limites_admin").estado != "REAL",
        "escenario": escenario, "metodo": cfg_uso["agregacion"]["metodo"],
        "dimensiones": [{"id": d["id"], "nombre": d["nombre"], "peso": d["peso"], "peso_pct": round(100 * d["peso"] / suma, 1),
                         "peso_por_defecto": next(x["peso"] for x in cfg["dimensiones"] if x["id"] == d["id"]),
                         "estado": d["estado"], "fuente": d.get("fuente"), "nota": d.get("nota", ""),
                         "indicadores": [{**{k: i.get(k) for k in ("id", "nombre", "campo", "sentido", "peso", "estado", "fuente")}, "anio": anio_de.get(i["campo"])}
                                         for i in d["indicadores"]]} for d in dims],
        "categorias": cfg["categorias"], "normalizacion": cfg["normalizacion"], "prioridad_vial": cfg["prioridad_vial"],
        "sensibilidad": sens["global"], "avisos": avisos,
        "calidad_datos": {**calidad, "por_indicador": calidad_ind}, "comparacion_inform": comparacion,
        "resumen": {"municipios": len(tabla), "departamentos": int(tabla["departamento"].nunique()),
                    "poblacion_muy_alta_o_alta": int(tabla[tabla.categoria.isin(["muy_alta", "alta"])]["poblacion"].sum()),
                    "municipios_con_red_inventariada": len(enlace)},
        "municipios": filas, "enlace_red": enlace,
        "geojson": pipeline.a_geojson(geo, cols_mapa, decimales=5),
    })


@router.get("/vulnerabilidad")
def vulnerabilidad(escenario: str | None = None, metodo: str | None = None, referencia: str | None = None):
    return _vulnerabilidad(None, escenario, metodo, referencia)


@router.post("/vulnerabilidad")
def vulnerabilidad_con_pesos(cuerpo: dict = Body(...)):
    """Cuerpo: {pesos: {dimension: peso}, escenario, metodo, referencia}. Exploratorio: no modifica config/."""
    return _vulnerabilidad(cuerpo.get("pesos"), cuerpo.get("escenario"), cuerpo.get("metodo"), cuerpo.get("referencia"))


# ---------------- datos y normativas ----------------
@router.get("/inventario")
def inventario():
    res = pipeline.obtener()
    cat = catalogo()
    fuentes_por_interno: dict[str, list] = {}
    for f in cat["fuentes"]:
        for destino in f.get("alimenta", []):
            fuentes_por_interno.setdefault(destino, []).append({"id": f["id"], "nombre": f["nombre"], "prioridad": f["prioridad"]})
    internos = []
    for d in cat["internos"]:
        e = res.estados[d["id"]]
        internos.append({"id": d["id"], "nombre": d["nombre"], "modulos": d["modulos"], "opcional": d.get("opcional", False),
                         "estado": e.estado, "registros": e.registros, "archivo": e.archivo,
                         "errores_real": e.errores, "archivo_real_rechazado": e.archivo_real_rechazado,
                         "carpeta_real": (f"{settings.real_dir.as_posix()}/{d['id']}/" if settings.datos_dir else f"data/real/{d['id']}/"), "geometria": d["interno"].get("geometria"),
                         "columnas": [{"nombre": k, **v} for k, v in (d["interno"].get("columnas") or {}).items()],
                         "nota": d.get("nota"), "fuentes": fuentes_por_interno.get(d["id"], [])})
    return _limpio({"es_maqueta": _es_maqueta(res), "internos": internos, "fuentes": cat["fuentes"], "gee": cat.get("gee"),
                    "resumen": {s: sum(1 for i in internos if i["estado"] == s) for s in ("REAL", "MAQUETA", "FALTANTE")}})


@router.get("/normativas")
def normativas():
    traz = registry.trazabilidad()
    return {"normativas": registry.normativas(), "trazabilidad": traz,
            "resumen": {s: sum(1 for t in traz if t["estado"] == s) for s in sorted(registry.ESTADOS_VALIDOS)},
            "problemas": registry.problemas_trazabilidad()}


@router.get("/criterios")
def criterios():
    """Criterios que varían según la fuente normativa, lado a lado. No declara ninguna fuente ganadora mientras la ingeniera no la elija."""
    return {"perfil_activo": crit_norm.perfil_activo(), "decision": crit_norm.decision_activa(),
            "bloques": [crit_norm.comparar(b) for b in crit_norm.bloques()],
            "problemas": crit_norm.problemas()}


@router.post("/criterios/{bloque}/evaluar")
def criterios_evaluar(bloque: str, muestra: dict = Body(...)):
    """Evalúa una muestra (p. ej. un banco de préstamo de balasto) contra TODAS las fuentes del bloque."""
    try:
        return crit_norm.evaluar(bloque, muestra)
    except KeyError as e:
        raise HTTPException(404, str(e.args[0])) from e
    except ValueError as e:
        raise HTTPException(422, str(e)) from e


@router.get("/config")
def config():
    return pipeline.obtener().config


@router.post("/recargar")
def recargar():
    pipeline.invalidar()
    return {"tramos": len(pipeline.obtener().tramos)}


@router.post("/vision/generica")
async def vision(file: UploadFile = File(...)):
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(415, "Se espera una imagen")
    return vision_generica.analizar_imagen(await file.read())
