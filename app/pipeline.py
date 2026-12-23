"""Orquestación: lee los datasets, segmenta la red y escribe en cada TRAMO los indicadores de todos los módulos.

El resultado se guarda en caché y se recalcula solo cuando cambia algún archivo de datos o de configuración.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

from app.climate import risk
from app.condition import index as cond
from app.config import cargar_config, huella_config
from app.costs import estimate
from app.data.backends import esquemas, get_backend, leer_o_vacio
from app.data.fuente import leer_fuente
from app.impact import socioeconomic as soc
from app.impact import zona as zona_mod
from app.maintenance import plan as mant
from app.network import clasificacion as clasif
from app.network import segmentation as net
from app.prioritization import mcda


@dataclass
class Resultado:
    tramos: gpd.GeoDataFrame          # EPSG:4326, una fila por tramo con indicadores planos
    detalle: dict[str, dict]          # por tramo: daños, partidas, riesgo por escenario, ambiental...
    comunidades: gpd.GeoDataFrame     # EPSG:4326 con tramo asignado y accesibilidad
    config: dict
    estados: dict[str, object]        # EstadoDataset por dataset interno
    avisos: list[str]


def _metros(gdf, crs):
    return gdf.to_crs(crs)


def construir(backend=None, config: dict | None = None) -> Resultado:
    backend = backend or get_backend()
    cfg = config or cargar_config()
    g = cfg["general"]
    crs = g["red"]["crs_metrico"]
    avisos: list[str] = []
    leer = lambda ds: _metros(backend.leer(ds), crs)
    # un dataset que FALTA (red real sin ese dato) entra como tabla vacía con su esquema: no se inventa nada y el resultado dice «sin dato»
    leer_v = lambda ds: _metros(leer_o_vacio(backend, ds), crs)

    # ---------------- 1. red y tramos ----------------
    red = leer("red_vial")
    tramos = net.segmentar(red, g["red"]["longitud_tramo_m"], g["red"]["longitud_minima_cola_m"])
    lista_uniones = net.uniones(red, g["red"]["tolerancia_union_m"])
    ady = net.construir_grafo(tramos, lista_uniones)
    o = g["red"]["origen"]
    origen = gpd.GeoSeries([Point(o["lon"], o["lat"])], crs="EPSG:4326").to_crs(crs).iloc[0]
    raiz = net.tramo_mas_cercano(tramos, origen)
    longitud = dict(zip(tramos.tramo_id, tramos.longitud_m))
    dist_origen, _, desc = net.arbol_dependencia(ady, raiz, longitud)
    sin_conexion = [t for t in tramos.tramo_id if t not in dist_origen]
    if sin_conexion:
        vias = sorted({t.rsplit("-", 1)[0] for t in sin_conexion})
        avisos.append(f"Carreteras sin conexión con el origen (revisar topología/tolerancia): {', '.join(vias)}")
    ramales = net.ramales_por_tramo(tramos, lista_uniones)
    T = tramos.set_index("tramo_id", drop=False)
    T.index.name = None
    T["dist_origen_km"] = pd.Series(dist_origen).div(1000).round(2)
    T["ramales_conectados"] = pd.Series({t: len(r) for t, r in ramales.items()}).reindex(T.index, fill_value=0)
    T["tramos_dependientes"] = pd.Series({t: len(d) for t, d in desc.items()})
    T["tpda"] = pd.to_numeric(T.get("tpda"), errors="coerce")
    clas, avisos_clas = clasif.evaluar(T, cfg["clasificacion_vial"])
    T = T.join(clas)
    avisos.extend(avisos_clas)
    anchos = cfg["tratamientos"]["ancho_por_defecto_m"]
    # `ancho_m` es opcional en el esquema: si la red real no la trae, todo el tramo usa el ancho por defecto de su superficie
    ancho_dado = pd.to_numeric(T["ancho_m"], errors="coerce") if "ancho_m" in T.columns else pd.Series(float("nan"), index=T.index)
    T["ancho_m"] = ancho_dado.fillna(T["superficie"].map(anchos))

    lim = leer_v("limites_admin")
    medios = gpd.GeoDataFrame({"tramo_id": T.index}, geometry=T.geometry.interpolate(0.5, normalized=True).values, crs=crs)
    j = gpd.sjoin(medios, lim[["codigo", "municipio", "departamento", "geometry"]], how="left", predicate="within").drop_duplicates("tramo_id").set_index("tramo_id")
    T["codigo_municipio"], T["municipio"], T["departamento"] = j["codigo"], j["municipio"], j["departamento"]

    # ---------------- 2. condición ----------------
    insp = leer_o_vacio(backend, "inspecciones")
    danos_df = leer_o_vacio(backend, "danos")
    extra = getattr(backend, "inspecciones_asistidas", None)
    if extra is not None:                                     # inspección asistida por fotogramas: se SUMA a las inspecciones de la red; la más reciente de cada tramo gana
        i_x, d_x, r_x = extra(T, cfg)
        avisos.extend(f"Inspección asistida del proyecto {r['proyecto']}: {r['error']}" for r in r_x if r.get("error"))
        if len(i_x):
            insp = pd.concat([insp, i_x], ignore_index=True)
            danos_df = pd.concat([danos_df, d_x], ignore_index=True)
    desconocidas = sorted(set(insp.carretera_id) - set(red.carretera_id))
    if desconocidas:
        avisos.append(f"Inspecciones de carreteras que no existen en la red: {desconocidas}")
    asignacion = cond.asignar_inspecciones(T, insp)
    insp_i = insp.set_index("inspeccion_id")
    danos_por_insp = {i: d[["tipo", "severidad", "extension_pct"]].to_dict("records") for i, d in danos_df.groupby("inspeccion_id")}
    cats = cfg["condicion"]["categorias"]
    detalle: dict[str, dict] = {}
    filas = {}
    for t in T.itertuples():
        iid = asignacion.get(t.tramo_id)
        d = {"inspeccion": None, "danos": [], "recomendacion": {"principal": None, "complementarios": []}}
        indice, atributos, lista = None, {}, []
        if iid is not None:
            fila = insp_i.loc[iid]
            lista = danos_por_insp.get(iid, [])
            atributos = {k: fila.get(k) for k in ("espesor_grava_cm", "alcantarillas_requeridas")}
            indice, desglose = cond.indice_condicion(lista, t.superficie, cfg["condicion"])
            d["inspeccion"] = {"id": iid, "fecha": str(fila["fecha"])[:10], "metodo": fila["metodo"],
                               "km_ini": float(fila["km_ini"]), "km_fin": float(fila["km_fin"]),
                               "espesor_grava_cm": None if pd.isna(atributos["espesor_grava_cm"]) else float(atributos["espesor_grava_cm"])}
            d["danos"] = desglose
            if fila["superficie"] != t.superficie:
                avisos.append(f"{iid}: superficie de la inspección distinta a la de la red")
        rec = cond.recomendar_tratamiento(t.superficie, indice, lista, atributos, cfg["tratamientos"])
        costo = estimate.costo_tramo(rec, t.longitud_m, t.ancho_m, atributos, cfg["tratamientos"])
        cat = cond.categoria(indice, cats)
        d["recomendacion"], d["costo"] = rec, costo
        dren = next((x for x in lista if x["tipo"] == "drenaje_deficiente"), None)
        filas[t.tramo_id] = {
            "indice_condicion": indice, "categoria_condicion": cat,
            "necesidad_condicion": cfg["condicion"]["sin_inspeccion"]["necesidad_por_defecto"] if indice is None else round((100 - indice) / 100, 3),
            "tratamiento": rec["principal"]["tratamiento"] if rec["principal"] else None,
            "tipo_obra": costo["tipo_obra"], "costo_total": costo["total"],
            "drenaje_deficiente": 0.0 if dren is None else round(cfg["condicion"]["factor_severidad"][dren["severidad"]] * min(dren["extension_pct"] / 30, 1), 2),
            "beneficio_costo": estimate.beneficio_costo(t.tpda, t.longitud_m / 1000, t.superficie, cat, costo["tipo_obra"], costo["total"], cfg["economia"]),
        }
        detalle[t.tramo_id] = d
    T = T.join(pd.DataFrame.from_dict(filas, orient="index"))
    nombres_trat = {x["id"]: x["nombre"] for x in cfg["tratamientos"]["tratamientos"]}
    T["tratamiento_nombre"] = T["tratamiento"].map(nombres_trat)
    T = T.join(mant.asignar_regimen(T["tratamiento"], cfg["mantenimiento"]))

    # ---------------- 3. impacto socioeconómico ----------------
    r_inf, r_serv = g["impacto"]["radio_influencia_m"], g["impacto"]["radio_servicios_m"]
    com = soc.asignar_al_tramo_mas_cercano(leer_v("comunidades"), tramos, r_inf)
    T = T.join(soc.poblacion_directa(com)).fillna({"poblacion_directa": 0, "comunidades": 0, "viviendas": 0})
    escuelas, salud, zonas = leer_v("escuelas"), leer_v("centros_salud"), leer_v("zonas_productivas")
    T["escuelas"] = soc.contar_en_radio(escuelas, tramos, r_serv)
    T["centros_salud"] = soc.contar_en_radio(salud, tramos, r_serv)
    T["area_productiva_ha"] = soc.area_en_influencia(zonas, tramos, r_inf)
    T["area_cafe_ha"] = soc.area_en_influencia(zonas, tramos, r_inf, zonas["cultivo"].str.lower().eq("cafe"))
    esc_asig = soc.asignar_al_tramo_mas_cercano(escuelas, tramos, r_inf).dropna(subset=["tramo_id"]).groupby("tramo_id").size()
    sal_asig = soc.asignar_al_tramo_mas_cercano(salud, tramos, r_inf).dropna(subset=["tramo_id"]).groupby("tramo_id").size()
    T["poblacion_acumulada"] = soc.acumular(T["poblacion_directa"], desc)
    T["servicios_dependientes"] = soc.acumular((esc_asig.reindex(T.index, fill_value=0) + 2 * sal_asig.reindex(T.index, fill_value=0)), desc)
    T["area_productiva_acumulada_ha"] = soc.acumular(soc.area_asignada(zonas, tramos, r_inf), desc).round(1)

    vel = g["velocidades_kmh"]
    minutos = {t.tramo_id: t.longitud_m / 1000 / vel[t.superficie].get(t.categoria_condicion, vel[t.superficie]["sin_dato"]) * 60 for t in T.itertuples()}
    long_km = {t: l / 1000 for t, l in longitud.items()}
    for nombre, asig in (("escuela", esc_asig), ("salud", sal_asig)):
        acc = soc.accesibilidad(ady, list(asig.index), long_km, minutos)
        T[f"dist_{nombre}_km"], T[f"tiempo_{nombre}_min"] = acc["dist_km"], acc["tiempo_min"]
    # servicios adicionales de config/servicios_zona.yaml (farmacias, clínicas, mercados...): mismo cálculo, sin entrar a la prioridad
    extra_cols = []
    for svc in cfg["servicios_zona"]["servicios"]:
        if svc["id"] in ("escuela", "salud"):
            continue                                   # ya calculados arriba (alimentan la prioridad)
        try:
            pts = zona_mod.puntos_del_servicio(leer(svc["dataset"]), svc)
        except FileNotFoundError:
            pts = None                                 # sin dataset: el servicio queda «sin datos» en el análisis de la zona
        asig = (soc.asignar_al_tramo_mas_cercano(pts, tramos, r_inf).dropna(subset=["tramo_id"]).groupby("tramo_id").size()
                if pts is not None and len(pts) else pd.Series(dtype=int))
        acc = soc.accesibilidad(ady, list(asig.index), long_km, minutos)
        T[f"dist_{svc['id']}_km"], T[f"tiempo_{svc['id']}_min"] = acc["dist_km"], acc["tiempo_min"]
        extra_cols += [f"dist_{svc['id']}_km", f"tiempo_{svc['id']}_min"]
    d_min, _ = net.dijkstra(ady, [raiz], minutos)
    T["tiempo_origen_min"] = pd.Series(d_min).round(1)
    com = com.merge(T[["dist_escuela_km", "tiempo_escuela_min", "dist_salud_km", "tiempo_salud_min", "dist_origen_km", "tiempo_origen_min", *extra_cols]],
                    left_on="tramo_id", right_index=True, how="left")
    com["en_area_influencia"] = com["tramo_id"].notna()
    fuera = int((~com["en_area_influencia"]).sum())
    if fuera:
        avisos.append(f"Comunidades fuera del área de influencia ({r_inf:g} m) de la red: {fuera}")

    # ---------------- 4. clima y ambiente ----------------
    cl = cfg["clima"]
    campos = ["lluvia_anual_mm", "lluvia_max_24h_mm", "pendiente_pct"]
    T = T.join(risk.muestrear_grilla(tramos, leer_v("clima_grilla"), campos))
    extra = _estadisticas_externas(backend, T, campos, avisos)
    procedencia = _cobertura_via(backend, T, extra, avisos)
    amenazas, cauces = leer_v("amenazas"), leer_v("cauces")
    T["amenaza_deslizamiento"] = risk.nivel_amenaza(tramos, amenazas, "deslizamiento", cl["niveles_amenaza"])
    T["amenaza_inundacion"] = risk.nivel_amenaza(tramos, amenazas, "inundacion", cl["niveles_amenaza"])
    T["cruces_cauce"] = risk.cruces_de_cauce(tramos, cauces)
    T["cruces_cauce_por_km"] = (T["cruces_cauce"] / (T["longitud_m"] / 1000)).round(2)
    T["es_no_pavimentada"] = (T["superficie"] == "no_pavimentada").astype(int)
    riesgos = risk.riesgo_escenarios(T, cl)
    ref = cfg["priorizacion"]["escenario_riesgo_referencia"]
    T["riesgo_climatico"] = pd.Series({t: r[ref]["indice"] for t, r in riesgos.items()})
    T["categoria_riesgo"] = pd.Series({t: r[ref]["categoria"] for t, r in riesgos.items()})
    for esc in cl["escenarios"]:
        T[f"riesgo_{esc['id']}"] = pd.Series({t: r[esc["id"]]["indice"] for t, r in riesgos.items()})
    ambiental = risk.tamizaje_ambiental(tramos, leer_v("areas_protegidas"), leer_v("bosque"), T["cruces_cauce"], T["tipo_obra"], cfg["ambiente"])
    T["nivel_ambiental"] = pd.Series({t: a["nivel"] for t, a in ambiental.items()})

    # ---------------- 5. priorización ----------------
    rank = mcda.priorizar(pd.DataFrame(T.drop(columns="geometry")), cfg["priorizacion"]).set_index("tramo_id")
    T["prioridad"], T["posicion"] = rank["puntaje"], rank["posicion"]
    T["prioridad_base"], T["factor_necesidad"] = rank["puntaje_base"], rank["factor_necesidad"]
    for t in T.index:
        detalle[t].update({"riesgo": riesgos[t], "ambiental": ambiental[t], "desglose_prioridad": rank.at[t, "desglose"],
                           "ramales": ramales.get(t, []), "externas": extra.get(t),
                           "procedencia_externas": procedencia.get(t)})

    estados = {ds: backend.estado(ds) for ds in esquemas()}
    salida = gpd.GeoDataFrame(T.reset_index(drop=True), geometry="geometry", crs=crs).to_crs("EPSG:4326")
    return Resultado(tramos=salida, detalle=detalle, comunidades=gpd.GeoDataFrame(com, geometry="geometry", crs=crs).to_crs("EPSG:4326"),
                     config=cfg, estados=estados, avisos=avisos)


def _estadisticas_externas(backend, T: pd.DataFrame, campos: list[str], avisos: list[str]) -> dict[str, dict]:
    """Dataset opcional `estadisticas_tramo` (p. ej. el CSV del adaptador open_meteo_lluvia).

    Si existe, sus valores de lluvia y pendiente SUSTITUYEN a los de la grilla para los tramos que trae;
    el resto de columnas (bosque_pct, agua_pct, poblacion_buffer, ndvi...) se muestran como información.
    """
    if backend.estado("estadisticas_tramo").estado != "REAL":
        return {}
    est = backend.leer("estadisticas_tramo").set_index("tramo_id")
    comunes = est.index.intersection(T.index)
    if len(comunes) < len(est):
        avisos.append(f"estadisticas_tramo: {len(est) - len(comunes)} filas con tramo_id que no existe (¿cambió la longitud de tramo?)")
    for c in campos:
        if c in est.columns:
            vals = pd.to_numeric(est.loc[comunes, c], errors="coerce").dropna()
            T[c] = pd.to_numeric(T[c], errors="coerce").astype("float64")      # la grilla puede traer enteros; la estadística trae decimales
            T.loc[vals.index, c] = vals
    otras = [c for c in est.columns if c not in campos]
    return {t: {c: (None if pd.isna(est.at[t, c]) else est.at[t, c]) for c in otras} for t in comunes}


COLUMNAS_COBERTURA = ("bosque_pct", "perdida_bosque_pct")


def _procedencia_dataset(backend, ds_id: str) -> dict:
    """De dónde sale un dataset, según su FUENTE.json; sin él se dice «sin fuente»."""
    archivo = backend.estado(ds_id).archivo
    ficha = (leer_fuente(Path(archivo).parent)[0] if archivo else None) or {}
    return {"dataset": ds_id, "fuente": ficha.get("fuente") or "sin fuente", "fecha_descarga": ficha.get("fecha_descarga"),
            "licencia": ficha.get("licencia"), "entorno": ficha.get("entorno")}


def _cobertura_via(backend, T: pd.DataFrame, externas: dict[str, dict], avisos: list[str]) -> dict[str, dict]:
    """Une `bosque_pct` y `perdida_bosque_pct` de `cobertura_via` a las externas de cada tramo y devuelve la procedencia por tramo y columna.

    Son valores del ENTORNO DE LA VÍA, informativos: no entran en alertas, priorización ni índices (el `bosque_pct` del tamizaje
    ambiental es otro, ver app/climate/risk.py). Un valor que ya traiga `estadisticas_tramo` se conserva y se avisa.
    """
    procedencia: dict[str, dict] = {}
    previas = {t: [c for c in COLUMNAS_COBERTURA if v.get(c) is not None] for t, v in externas.items()}
    if any(previas.values()):
        origen = _procedencia_dataset(backend, "estadisticas_tramo")
        origen.pop("entorno")
        for t, columnas in previas.items():
            for c in columnas:
                procedencia.setdefault(t, {})[c] = {**origen, "nota": None}
    if backend.estado("cobertura_via").estado != "REAL":
        return procedencia
    cob = backend.leer("cobertura_via").set_index("tramo_id")
    comunes = cob.index.intersection(T.index)
    if len(comunes) < len(cob):
        avisos.append(f"cobertura_via: {len(cob) - len(comunes)} filas con tramo_id que no existe (¿cambió la longitud de tramo?)")
    origen = _procedencia_dataset(backend, "cobertura_via")
    ancho = (origen.pop("entorno") or {}).get("buffer_via_m")
    medida = f"{ancho:g} m a cada lado" if ancho is not None else "ancho sin declarar en FUENTE.json"
    nota = f"Valor del entorno de la vía ({medida}), no del tramo."
    conservados = dict.fromkeys(COLUMNAS_COBERTURA, 0)
    for t in comunes:
        for c in COLUMNAS_COBERTURA:
            valor = cob.at[t, c]
            if pd.isna(valor):
                continue
            if externas.get(t, {}).get(c) is not None:
                conservados[c] += 1
                continue
            externas.setdefault(t, {})[c] = float(valor)
            procedencia.setdefault(t, {})[c] = {**origen, "entorno_id": cob.at[t, "entorno_id"], "buffer_via_m": ancho, "nota": nota}
    for c, n in conservados.items():
        if n:
            avisos.append(f"{c}: estadisticas_tramo ya trae valor en {n} tramo(s); se conserva y no entra el de cobertura_via")
    return procedencia


# ---------------- caché ----------------
_cache: dict = {"huella": None, "resultado": None}


def obtener() -> Resultado:
    backend = get_backend()
    huella = (backend.nombre, backend.huella(), huella_config())
    if _cache["huella"] != huella:
        if hasattr(backend, "_cache"):
            backend._cache.clear()
        _cache["resultado"], _cache["huella"] = construir(backend), huella
    return _cache["resultado"]


def invalidar():
    _cache["huella"] = None


# ---------------- utilidades de salida ----------------
def a_geojson(gdf: gpd.GeoDataFrame, columnas: list[str] | None = None, decimales: int = 6) -> dict:
    cols = [c for c in (columnas or [c for c in gdf.columns if c != "geometry"]) if c in gdf.columns]
    props = json.loads(pd.DataFrame(gdf[cols]).to_json(orient="records", date_format="iso"))
    feats = []
    for p, geom in zip(props, gdf.geometry):
        gj = geom.__geo_interface__
        feats.append({"type": "Feature", "properties": p,
                      "geometry": {"type": gj["type"], "coordinates": _redondear(gj["coordinates"], decimales)}})
    return {"type": "FeatureCollection", "features": feats}


def _redondear(c, n):
    if isinstance(c, (list, tuple)) and c and isinstance(c[0], (list, tuple)):
        return [_redondear(x, n) for x in c]
    return [round(c[0], n), round(c[1], n)]
