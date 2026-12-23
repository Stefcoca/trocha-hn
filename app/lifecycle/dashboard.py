"""Dashboard de un punto de estudio (hoy: un proyecto = una carretera con rango de km).

NO calcula ingeniería nueva: agrega y enlaza lo que el pipeline ya calculó por tramo (`res.tramos`, `res.detalle`) y lo que ya existe en otros módulos
(ciclo, mantenimiento, criterios por fuente). Es la vista que junta los factores de UN lugar en vez de repartirlos en pantallas globales.

Reglas del proyecto que cumple:
  * SIEMPRE LA FUENTE: cada bloque y cada nodo de la cadena de factores trae `estado` y `fuente` (o `fuente: None`, que la interfaz muestra como «sin fuente»).
  * Un tramo sin inspección NO recibe índice ni tratamiento inventados: se informa como pendiente.
  * Los índices agregados son medias PONDERADAS POR LONGITUD (`METODO_AGREGACION`); los tramos sin dato no cuentan ni como cero.
"""
from __future__ import annotations

import math

import pandas as pd

from app.climate.risk import NIVEL

from app.integrations import planos
from app.lifecycle import ficha as fch
from app.lifecycle import gates
from app.maintenance import plan as mant
from app.norms import criterios as crit
from app.norms import registry

METODO_AGREGACION = ("Media ponderada por la longitud de cada tramo; los tramos sin dato (por ejemplo sin inspección) no cuentan, ni siquiera como cero.")
SEVERIDAD = {"baja": 0, "media": 1, "alta": 2}
CATEGORIAS_CONDICION = ("bueno", "regular", "malo", "muy_malo", "sin_dato")
TRATAMIENTOS_CON_BALASTO = ("np_regravado",)
TRATAMIENTOS_CON_CONFORMACION = ("np_regravado", "np_reconformacion")


# ------------------------------------------------------------------ utilidades
def _num(x, nd: int = 1):
    if x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) or math.isinf(v) else round(v, nd)


def _ponderada(valores: pd.Series, pesos: pd.Series, nd: int = 1):
    v, w = pd.to_numeric(valores, errors="coerce"), pd.to_numeric(pesos, errors="coerce")
    ok = v.notna() & w.notna() & (w > 0)
    if not ok.any():
        return None
    return _num((v[ok] * w[ok]).sum() / w[ok].sum(), nd)


def _origen(bloque, nombre: str | None = None) -> dict:
    """`estado` y `fuente` de un bloque de config. Si el bloque no los declara se devuelve None, no se inventan."""
    b = bloque if isinstance(bloque, dict) else {}
    out = {"estado": b.get("estado"), "fuente": b.get("fuente")}
    return {"nombre": nombre, **out} if nombre else out


def _catalogo(cfg: dict) -> dict:
    return {t["id"]: t for t in cfg["tratamientos"]["tratamientos"]}


def _moda_por_longitud(sel: pd.DataFrame, col: str):
    s = sel.dropna(subset=[col])
    if s.empty:
        return None
    return s.groupby(col)["longitud_m"].sum().idxmax()


# ------------------------------------------------------------------ secciones
def _tramos(sel: pd.DataFrame) -> list[dict]:
    cols = ["tramo_id", "km_ini", "km_fin", "longitud_m", "indice_condicion", "categoria_condicion", "tratamiento", "tratamiento_nombre", "costo_total",
            "prioridad", "posicion", "riesgo_climatico", "nivel_ambiental", "poblacion_directa", "municipio", "regimen_mantenimiento"]
    return [{c: (None if pd.isna(v) else v) for c, v in zip(cols, fila)} for fila in sel[cols].itertuples(index=False, name=None)]


def _resumen(proyecto: dict, sel: pd.DataFrame, total_red: int) -> dict:
    sin_insp = sel[sel.indice_condicion.isna()]
    costo = float(sel.costo_total.fillna(0).sum())
    pres = proyecto.get("presupuesto")
    return {"tramos": int(len(sel)), "longitud_km": _num(sel.longitud_m.sum() / 1000, 2),
            "tramos_inspeccionados": int(len(sel) - len(sin_insp)), "tramos_sin_inspeccion": list(sin_insp.tramo_id),
            "indice_condicion_medio": _ponderada(sel.indice_condicion, sel.longitud_m),
            "costo_estimado_sistema": _num(costo, 0), "presupuesto": pres,
            "diferencia_vs_presupuesto": None if pres is None else _num(pres - costo, 0),
            "prioridad_media": _ponderada(sel.prioridad, sel.longitud_m),
            "mejor_posicion_en_red": int(sel.posicion.min()), "tramos_en_la_red": int(total_red),
            "poblacion_directa": int(sel.poblacion_directa.fillna(0).sum()),
            "riesgo_climatico_max": _num(sel.riesgo_climatico.max()), "nivel_ambiental_max": max(sel.nivel_ambiental, key=NIVEL.get),
            "es_maqueta": bool(sel["ficticio"].any()) if "ficticio" in sel else None}


def _condicion(sel: pd.DataFrame, res, cfg: dict) -> dict:
    km_total = float(sel.longitud_m.sum()) or 1.0
    por_cat = []
    for c in CATEGORIAS_CONDICION:
        g = sel[sel.categoria_condicion == c]
        if len(g):
            por_cat.append({"categoria": c, "tramos": int(len(g)), "km": _num(g.longitud_m.sum() / 1000, 2),
                            "porcentaje_km": _num(100 * g.longitud_m.sum() / km_total)})
    acum: dict[str, dict] = {}
    for tid in sel.tramo_id:
        for d in res.detalle[tid]["danos"]:
            a = acum.setdefault(d["tipo"], {"tipo": d["tipo"], "nombre": d.get("nombre") or d["tipo"], "tramos": 0, "ext": 0.0, "sev": 0})
            a["tramos"] += 1
            a["ext"] += float(d["extension_pct"])
            a["sev"] = max(a["sev"], SEVERIDAD.get(d["severidad"], 0))
    inv = {v: k for k, v in SEVERIDAD.items()}
    danos = sorted(({"tipo": a["tipo"], "nombre": a["nombre"], "tramos": a["tramos"], "extension_media_pct": _num(a["ext"] / a["tramos"]),
                     "severidad_maxima": inv[a["sev"]]} for a in acum.values()), key=lambda x: (-x["tramos"], -x["extension_media_pct"]))[:6]
    cond = cfg["condicion"]
    return {"indice_medio": _ponderada(sel.indice_condicion, sel.longitud_m), "por_categoria": por_cat, "danos_frecuentes": danos,
            "sin_inspeccion": list(sel[sel.indice_condicion.isna()].tramo_id),
            "origen": [_origen(cond.get("categorias_meta"), "Cortes de la escala de condición"),
                       _origen(cond.get("pavimentada"), "Método de daños en pavimentadas"),
                       _origen(cond.get("no_pavimentada"), "Método de daños en no pavimentadas")]}


def _tratamiento_costo(proyecto: dict, sel: pd.DataFrame, res, cfg: dict) -> dict:
    cat = _catalogo(cfg)
    por_trat = []
    for tid, g in sel.dropna(subset=["tratamiento"]).groupby("tratamiento"):
        t = cat.get(tid, {})
        por_trat.append({"tratamiento": tid, "nombre": t.get("nombre", tid), "tramos": int(len(g)), "km": _num(g.longitud_m.sum() / 1000, 2),
                         "costo": _num(g.costo_total.fillna(0).sum(), 0), "estado": t.get("estado"), "fuente": t.get("fuente")})
    por_trat.sort(key=lambda x: -x["km"])
    partidas: dict[str, dict] = {}
    for tid in sel.tramo_id:
        for p in res.detalle[tid]["costo"]["partidas"]:
            a = partidas.setdefault(p["tratamiento"], {"tratamiento": p["tratamiento"], "nombre": p["nombre"], "unidad": p["unidad"], "cantidad": 0.0, "costo": 0.0,
                                                        "costo_unitario": p["costo_unitario"], "estado_costo": p["estado_costo"], "fuente_costo": p.get("fuente_costo")})
            a["cantidad"] += p["cantidad"]
            a["costo"] += p["costo"]
    prop = proyecto.get("tratamiento")
    n_igual = int((sel.tratamiento == prop).sum()) if prop else 0
    costo = float(sel.costo_total.fillna(0).sum())
    return {"por_tratamiento": por_trat,
            "partidas": [{**a, "cantidad": _num(a["cantidad"], 2), "costo": _num(a["costo"], 0)} for a in sorted(partidas.values(), key=lambda x: -x["costo"])],
            "costo_estimado_sistema": _num(costo, 0), "presupuesto": proyecto.get("presupuesto"), "costo_real": proyecto.get("costo_real"),
            "diferencia_vs_presupuesto": None if proyecto.get("presupuesto") is None else _num(proyecto["presupuesto"] - costo, 0),
            "tratamiento_del_proyecto": {"id": prop, "nombre": cat.get(prop, {}).get("nombre", prop), "tramos_donde_el_sistema_coincide": n_igual,
                                         "tramos_totales": int(len(sel))},
            "tratamiento_dominante": _moda_por_longitud(sel, "tratamiento"),
            # los costos unitarios no llevan origen aquí: cada partida trae su `estado_costo` y su `fuente_costo`
            "origen": [_origen(cfg["tratamientos"].get("reglas_principales"), "Reglas condición → tratamiento")]}


def _clima_ambiente(sel: pd.DataFrame, res, cfg: dict) -> dict:
    escenarios = []
    for e in cfg["clima"]["escenarios"]:
        col = f"riesgo_{e['id']}"
        if col in sel:
            escenarios.append({"id": e["id"], "nombre": e["nombre"], "maximo": _num(sel[col].max()), "medio": _ponderada(sel[col], sel.longitud_m),
                               "estado": e.get("estado"), "fuente": e.get("fuente")})
    niveles = {n: int((sel.nivel_ambiental == n).sum()) for n in NIVEL}
    if not niveles["sin_evaluar"]:
        del niveles["sin_evaluar"]
    alertas: dict[str, dict] = {}
    rutas: dict[str, str] = {}
    sin_evaluar: set[str] = set()
    for tid in sel.tramo_id:
        amb = res.detalle[tid]["ambiental"]
        sin_evaluar.update(amb["sin_evaluar"])
        for a in amb["alertas"]:
            x = alertas.setdefault(a["id"], {"id": a["id"], "nivel": a["nivel"], "mensaje": a["mensaje"], "tramos": 0})
            x["tramos"] += 1
        if amb.get("tramite"):                                  # algunos tramos no traen ruta de trámite: no se inventa
            rutas[amb["tramite"]["ruta"]] = amb["tramite"].get("seccion")
    amb_cfg = cfg["ambiente"]
    return {"escenarios_riesgo": escenarios, "nivel_ambiental_max": max(sel.nivel_ambiental, key=NIVEL.get), "tramos_por_nivel": niveles,
            "sin_evaluar": sorted(sin_evaluar),
            "alertas": sorted(alertas.values(), key=lambda a: (-NIVEL.get(a["nivel"], 0), -a["tramos"])), "rutas_de_tramite": [{"ruta": r, "seccion": s} for r, s in rutas.items()],
            "nota_legal": ("El tamizaje solo levanta alertas y NO es un trámite ni una categorización legal: la categoría ambiental la decide la Tabla de Categorización "
                           "vigente (Acuerdo Ministerial 705-2021), que dimensiona las obras viales por kilómetros del proyecto."),
            "origen": [_origen(amb_cfg, "Tamizaje ambiental"), _origen(amb_cfg.get("reglas"), "Reglas de alerta"), _origen(amb_cfg.get("tramites"), "Ruta de trámite (Tomo 8)")]}


def _beneficiarios_territorio(sel: pd.DataFrame, res, cfg: dict, municipios: list[dict] | None) -> dict:
    com = res.comunidades[res.comunidades.tramo_id.isin(sel.tramo_id)]
    top = com.sort_values("poblacion", ascending=False).head(12)
    por_muni = []
    vul = {str(m.get("codigo")): m for m in (municipios or [])}
    for (cod, nombre, dpto), g in sel.groupby(["codigo_municipio", "municipio", "departamento"]):
        v = vul.get(str(cod))
        por_muni.append({"codigo": str(cod), "municipio": nombre, "departamento": dpto, "tramos": int(len(g)), "km_en_proyecto": _num(g.longitud_m.sum() / 1000, 2),
                         "vulnerabilidad": None if v is None else {"indice": v.get("vulnerabilidad"), "categoria": v.get("categoria"), "posicion": v.get("posicion"),
                                                                    "confianza_datos_pct": v.get("confianza_datos_pct")}})
    por_muni.sort(key=lambda m: -m["km_en_proyecto"])
    # un dato que no existe es «sin dato» (None), nunca 0: sin dataset de salud no hay «0 centros de salud», hay «no sabemos»
    falta = lambda ds: res.estados[ds].estado == "FALTANTE"
    viviendas = int(sel.viviendas.fillna(0).sum()) if "viviendas" in sel.columns and sel.viviendas.notna().any() else None
    return {"poblacion_directa": int(sel.poblacion_directa.fillna(0).sum()), "poblacion_acumulada_max": int(sel.poblacion_acumulada.fillna(0).max()),
            "viviendas": viviendas, "comunidades": int(len(com)),
            "escuelas": None if falta("escuelas") else int(sel.escuelas.sum()), "centros_salud": None if falta("centros_salud") else int(sel.centros_salud.sum()),
            "tiempo_escuela_min": _ponderada(sel.tiempo_escuela_min, sel.longitud_m), "tiempo_salud_min": _ponderada(sel.tiempo_salud_min, sel.longitud_m),
            "tiempo_origen_min": _ponderada(sel.tiempo_origen_min, sel.longitud_m),
            "area_productiva_ha": None if falta("zonas_productivas") else _num(sel.area_productiva_ha.fillna(0).sum()),
            "area_cafe_ha": None if falta("zonas_productivas") else _num(sel.area_cafe_ha.fillna(0).sum()),
            "comunidades_principales": [{"nombre": c.nombre, "poblacion": int(c.poblacion), "tramo_id": c.tramo_id, "tiempo_escuela_min": _num(c.tiempo_escuela_min),
                                         "tiempo_salud_min": _num(c.tiempo_salud_min)} for c in top.itertuples()],
            "municipios": por_muni, "vulnerabilidad_disponible": municipios is not None,
            "origen": [_origen(cfg["vulnerabilidad"].get("agregacion"), "Agregación del índice de vulnerabilidad"),
                       _origen(cfg["vulnerabilidad"].get("normalizacion"), "Normalización de indicadores")]}


def _mantenimiento(sel: pd.DataFrame, cfg: dict) -> dict:
    cm = cfg["mantenimiento"]
    por_id = {t["id"]: t for t in cm["tratamientos"]}
    presentes = [t for t in sel.tratamiento.dropna().unique()]
    return {"resumen": mant.resumen_red(sel),
            "regimenes": [{"tratamiento": t, "regimen": por_id.get(t, {}).get("regimen"), "ciclo_anios": por_id.get(t, {}).get("ciclo_anios"),
                           "estado": por_id.get(t, {}).get("estado"), "fuente": por_id.get(t, {}).get("fuente"), "nota": por_id.get(t, {}).get("nota", "")} for t in presentes],
            "sin_historial": {"nota": " ".join(cm["sin_historial"]["nota"].split()), **_origen(cm["sin_historial"])}}


def _prioridad(sel: pd.DataFrame, res, total_red: int, cfg: dict) -> dict:
    acum: dict[str, dict] = {}
    for fila in sel.itertuples():
        w = float(fila.longitud_m)
        for c in res.detalle[fila.tramo_id]["desglose_prioridad"]:
            a = acum.setdefault(c["criterio"], {"criterio": c["criterio"], "nombre": c["nombre"], "peso_pct": c["peso_pct"], "estado": c.get("estado"),
                                                "fuente": c.get("fuente"), "aporte": 0.0, "normalizado": 0.0, "w": 0.0})
            a["aporte"] += c["aporte"] * w
            a["normalizado"] += c["normalizado"] * w
            a["w"] += w
    desglose = [{**{k: a[k] for k in ("criterio", "nombre", "peso_pct", "estado", "fuente")}, "aporte": _num(a["aporte"] / a["w"], 2) if a["w"] else None,
                 "normalizado": _num(a["normalizado"] / a["w"], 3) if a["w"] else None} for a in acum.values()]
    mod = cfg["priorizacion"].get("modulacion_necesidad") or {}
    return {"valor": _ponderada(sel.prioridad, sel.longitud_m), "puntaje_base": _ponderada(sel.prioridad_base, sel.longitud_m),
            "factor_necesidad": _ponderada(sel.factor_necesidad, sel.longitud_m, 3), "mejor_posicion_en_red": int(sel.posicion.min()), "tramos_en_la_red": int(total_red),
            "desglose": desglose,
            "formula": ("Prioridad = suma de los aportes por criterio (puntaje base) × factor de necesidad por condición. Los aportes del desglose suman el puntaje base, "
                        "no la prioridad final."),
            "origen_modulacion": {**_origen(mod, "Factor de necesidad (piso y forma)"), "piso": mod.get("piso"), "activa": mod.get("activa")}}


def _criterios(proyecto: dict, cfg: dict) -> dict:
    t = proyecto.get("tratamiento")
    bloques = []
    if t in TRATAMIENTOS_CON_BALASTO:
        bloques.append("balasto")
    if t in TRATAMIENTOS_CON_CONFORMACION:
        bloques.append("conformacion")
    if not bloques:
        return {"aplica": False, "motivo": f"El tratamiento del proyecto ({t or 'sin tratamiento definido'}) no usa los criterios de balasto ni de conformación.",
                "perfil_activo": crit.perfil_activo(cfg), "bloques": []}
    return {"aplica": True, "perfil_activo": crit.perfil_activo(cfg), "decision": crit.decision_activa(cfg), "bloques": [crit.comparar(b, cfg) for b in bloques]}


# ------------------------------------------------------------------ cadena de factores
def _nodo(id_: str, nombre: str, valor, depende_de: list[str], alimenta: list[str], seccion: str, origen: list[dict], detalle: str = "") -> dict:
    return {"id": id_, "nombre": nombre, "valor": valor, "detalle": detalle, "depende_de": depende_de, "alimenta": alimenta, "seccion": seccion, "origen": origen}


def _cadena(resumen: dict, cond: dict, tc: dict, ca: dict, bt: dict, pr: dict, ciclo: dict, cfg: dict) -> list[dict]:
    dom = next((c for c in sorted(cond["por_categoria"], key=lambda c: -c["km"]) if c["categoria"] != "sin_dato"), None)
    ref = cfg["priorizacion"].get("escenario_riesgo_referencia")
    esc_ref = next((e for e in ca["escenarios_riesgo"] if e["id"] == ref), ca["escenarios_riesgo"][0] if ca["escenarios_riesgo"] else None)
    pares_costo = sorted({(a["estado_costo"], a["fuente_costo"]) for a in tc["partidas"]}, key=str)
    origen_costo = [{"nombre": "Costo unitario de las partidas", "estado": e, "fuente": f} for e, f in pares_costo] or [{"nombre": "Costos", "estado": None, "fuente": None}]
    por_crit = {c["criterio"]: c for c in pr["desglose"]}
    origen_prio = [{"nombre": f"Peso de «{c['nombre']}» ({c['peso_pct']:g} %)", "estado": c["estado"], "fuente": c["fuente"]} for c in pr["desglose"]]
    origen_prio.append({k: pr["origen_modulacion"][k] for k in ("nombre", "estado", "fuente")})
    etapa = ciclo.get("etapa_actual_nombre") or ciclo.get("fase_actual_nombre")
    return [
        _nodo("condicion", "Condición", resumen["indice_condicion_medio"], [], ["tratamiento"], "condicion", cond["origen"],
              "índice 0–100" + (f" · dominante: {dom['categoria'].replace('_', ' ')}" if dom else " · sin inspección en este proyecto")),
        _nodo("tratamiento", "Tratamiento", (tc["por_tratamiento"][0]["nombre"] if tc["por_tratamiento"] else None), ["condicion"], ["costo"], "tratamiento", tc["origen"][:1],
              "regla de ingeniería sobre condición, daños y atributos del tramo (no es aprendizaje automático)"),
        _nodo("costo", "Costo", tc["costo_estimado_sistema"], ["tratamiento"], ["prioridad", "ciclo"], "tratamiento", origen_costo, "lempiras (HNL), partidas por tratamiento y longitud"),
        _nodo("beneficiarios", "Beneficiarios", bt["poblacion_directa"], [], ["prioridad"], "beneficiarios",
              [{"nombre": "Peso del criterio de beneficiarios", **{k: por_crit.get("beneficiarios", {}).get(k) for k in ("estado", "fuente")}}], "habitantes en el área de influencia"),
        _nodo("riesgo", "Riesgo climático", esc_ref["maximo"] if esc_ref else None, [], ["prioridad"], "clima",
              [{"nombre": esc_ref["nombre"], "estado": esc_ref["estado"], "fuente": esc_ref["fuente"]}] if esc_ref else [], "máximo del proyecto, escenario de referencia"),
        _nodo("ambiental", "Nivel ambiental", resumen["nivel_ambiental_max"], [], ["ciclo"], "clima", ca["origen"][:1], "tamizaje: alerta, no dictamen legal"),
        _nodo("prioridad", "Prioridad", pr["valor"], [c["criterio"] for c in pr["desglose"]], ["ciclo"], "prioridad", origen_prio,
              f"puntaje base {pr['puntaje_base']} × factor de necesidad {pr['factor_necesidad']} · mejor tramo en la posición {pr['mejor_posicion_en_red']} de {pr['tramos_en_la_red']}"),
        _nodo("ciclo", "Puerta del ciclo", etapa, ["prioridad", "costo", "ambiental"], [], "ciclo", [_origen(cfg["ciclo"], "Ciclo del proyecto")],
              f"siguiente puerta: {ciclo['siguiente_puerta']}" if ciclo.get("siguiente_puerta") else ""),
    ]


# ------------------------------------------------------------------ alertas y fuentes
def _alertas(proyecto: dict, resumen: dict, tc: dict, ca: dict, ciclo: dict, seg: dict) -> list[dict]:
    out = []
    n, sin = resumen["tramos"], len(resumen["tramos_sin_inspeccion"])
    if sin:
        out.append({"nivel": "medio", "seccion": "condicion", "mensaje": f"{sin} de {n} tramos sin inspección: no tienen índice ni tratamiento; se informan como pendientes."})
    pres, costo = proyecto.get("presupuesto"), resumen["costo_estimado_sistema"]
    if pres is None:                                         # None = sin definir; 0 es un presupuesto de cero y sí se compara
        out.append({"nivel": "info", "seccion": "tratamiento", "mensaje": "El proyecto aún no tiene presupuesto definido."})
    elif costo and costo > pres:
        out.append({"nivel": "alto", "seccion": "tratamiento", "mensaje": f"El costo según el sistema (L {costo:,.0f}) supera el presupuesto (L {pres:,.0f})."})
    t = tc["tratamiento_del_proyecto"]
    if t["id"] and t["tramos_donde_el_sistema_coincide"] < t["tramos_totales"] - sin:
        out.append({"nivel": "info", "seccion": "tratamiento", "mensaje": f"El proyecto propone «{t['nombre']}»; el sistema recomienda ese tratamiento en "
                                                                          f"{t['tramos_donde_el_sistema_coincide']} de {t['tramos_totales']} tramos."})
    if ca["tramos_por_nivel"]["alto"]:
        out.append({"nivel": "alto", "seccion": "clima", "mensaje": f"Nivel ambiental alto en {ca['tramos_por_nivel']['alto']} tramo(s): confirmar en la Tabla de Categorización."})
    if ciclo.get("siguiente_puerta"):
        g = next((g for g in ciclo["puertas"] if g["id"] == ciclo["siguiente_puerta"]), None)
        if g and g["estado"] == "lista":
            out.append({"nivel": "info", "seccion": "ciclo", "mensaje": f"La puerta {g['id']} tiene sus requisitos completos y espera aprobación."})
    out += [{"nivel": "medio", "seccion": "ciclo", "mensaje": a} for a in seg.get("alertas", [])]
    return out


def _fuentes(resultado: dict) -> list[dict]:
    """Lista única de las fuentes citadas en todo el dashboard, con nombre y dónde conseguirlas (de normativas.yaml)."""
    ids: set[str] = set()

    def rec(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("fuente", "fuente_costo") and isinstance(v, str):
                    ids.add(v)
                else:
                    rec(v)
        elif isinstance(x, list):
            for v in x:
                rec(v)

    rec(resultado)
    por_id = {n["id"]: n for n in registry.normativas()}
    return [{"id": i, "nombre": por_id[i]["nombre"], "donde": por_id[i].get("donde"), "verificacion": " ".join(por_id[i]["verificacion"].split())}
            for i in sorted(ids) if i in por_id]


def _sin_fuente(cadena: list[dict]) -> list[str]:
    """Orígenes de la cadena de factores que no declaran fuente: se muestran como «sin fuente», no se esconden."""
    return [f"{n['nombre']} · {o.get('nombre') or 'valor'}" for n in cadena for o in n["origen"] if not o.get("fuente")]


def _terreno(proyecto: dict, T, cfg: dict) -> dict:
    """Perfil del terreno del proyecto (DEM). Un fallo inesperado al leer el DEM no tumba el dashboard: se declara como «no disponible» con el motivo."""
    from app.terrain import perfil as terr

    try:
        return terr.perfil_proyecto(proyecto, T, cfg["terreno"])
    except Exception as e:                                           # noqa: BLE001 - el DEM es un archivo externo; no debe romper el resto del dashboard
        return {"disponible": False, "motivo": f"No se pudo calcular el perfil del terreno: {e}", "dem": None, "perfil": None, "estadisticas": None, "umbrales": [], "por_tramo": [],
                "advertencias": []}


def _evidencia(proyecto: dict, cfg: dict) -> dict:
    """Videos registrados del proyecto (data/local). Un código de proyecto raro o un registro dañado no tumba el dashboard."""
    from app.vision import evidencia as evid

    c = cfg["evidencia"]
    origen = [{"nombre": n, "estado": c[k].get("estado"), "fuente": c[k].get("fuente")}
              for n, k in (("Extracción de fotogramas", "extraccion"), ("Registro de videos", "registro"), ("Inspección asistida", "inspeccion_asistida"))]
    try:
        return {**evid.resumen(proyecto["id"]), "origen": origen}
    except Exception as e:                                           # noqa: BLE001
        return {"videos": [], "n_videos": 0, "fotogramas": 0, "ultima_captura": None, "alerta_privacidad": None, "origen": origen, "error": f"No se pudo leer la evidencia: {e}"}


# ------------------------------------------------------------------ ensamblado
def construir(proyecto: dict, res, municipios: list[dict] | None = None, limites=None) -> dict:
    """Dashboard completo de un proyecto. `municipios`: filas de vulnerabilidad municipal (opcional); sin ellas se declara `vulnerabilidad_disponible: False`.
    `limites`: capa de límites municipales (opcional) para ubicar la coordenada de la ficha."""
    cfg = res.config
    T = res.tramos
    ids = planos.tramos_del_proyecto(proyecto, T)
    sel = T[T.tramo_id.isin(ids)].sort_values("km_ini")
    ciclo = gates.evaluar_puertas(proyecto, cfg["ciclo"])
    seg = gates.seguimiento(proyecto, cfg["ciclo"])
    terreno = _terreno(proyecto, T, cfg)
    evidencia = _evidencia(proyecto, cfg)
    base = {"proyecto": {k: proyecto.get(k) for k in ("id", "nombre", "carretera_id", "km_ini", "km_fin", "descripcion", "tratamiento", "presupuesto", "costo_real",
                                                       "hitos", "lecciones", "ficticio")},
            "ciclo": ciclo, "seguimiento": seg, "origen_ciclo": _origen(cfg["ciclo"]), "metodo_agregacion": METODO_AGREGACION,
            "ficha": fch.completitud(proyecto, res, limites, cfg, terreno, evidencia), "ficha_datos": proyecto.get("ficha") or {}, "terreno": terreno, "evidencia": evidencia}
    if sel.empty:
        return {**base, "sin_tramos": True, "tramos": [], "resumen": None, "condicion": None, "tratamiento_costo": None, "clima_ambiente": None,
                "beneficiarios_territorio": None, "mantenimiento": None, "prioridad": None, "criterios": _criterios(proyecto, cfg), "cadena": [], "fuentes": [], "sin_fuente": [],
                "alertas": [{"nivel": "alto", "seccion": "resumen",
                             "mensaje": f"El rango km {proyecto.get('km_ini')}–{proyecto.get('km_fin')} de la carretera {proyecto.get('carretera_id')} no contiene tramos en el sistema."}]}
    total = len(T)
    resumen = _resumen(proyecto, sel, total)
    cond = _condicion(sel, res, cfg)
    tc = _tratamiento_costo(proyecto, sel, res, cfg)
    ca = _clima_ambiente(sel, res, cfg)
    bt = _beneficiarios_territorio(sel, res, cfg, municipios)
    pr = _prioridad(sel, res, total, cfg)
    cadena = _cadena(resumen, cond, tc, ca, bt, pr, ciclo, cfg)
    out = {**base, "sin_tramos": False, "tramos": _tramos(sel), "resumen": resumen, "condicion": cond, "tratamiento_costo": tc, "clima_ambiente": ca,
           "beneficiarios_territorio": bt, "mantenimiento": _mantenimiento(sel, cfg), "prioridad": pr, "criterios": _criterios(proyecto, cfg), "cadena": cadena,
           "alertas": _alertas(proyecto, resumen, tc, ca, ciclo, seg)}
    out["sin_fuente"] = _sin_fuente(cadena)
    out["fuentes"] = _fuentes(out)
    return out
