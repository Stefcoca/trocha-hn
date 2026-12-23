"""Clima y ambiente: exposición por tramo, índice de riesgo por escenario y tamizaje ambiental.

El índice de riesgo es un modelo de REGLAS (suma ponderada de subindicadores con escala fija). La función
`riesgo_escenarios` es el punto donde se enchufa un modelo predictivo real: basta con sustituirla por otra
que devuelva la misma estructura (ver docs/01_ARQUITECTURA.md).
"""
from __future__ import annotations

import geopandas as gpd
import pandas as pd


# ---------- exposición (cruces espaciales) ----------

def muestrear_grilla(tramos: gpd.GeoDataFrame, grilla: gpd.GeoDataFrame, campos: list[str]) -> pd.DataFrame:
    """Valor del punto de grilla más cercano al punto medio de cada tramo (equivale a muestrear un ráster)."""
    medios = gpd.GeoDataFrame({"tramo_id": tramos.tramo_id.values},
                              geometry=tramos.geometry.interpolate(0.5, normalized=True).values, crs=tramos.crs)
    j = gpd.sjoin_nearest(medios, grilla[campos + ["geometry"]], how="left").drop_duplicates("tramo_id")
    return j.set_index("tramo_id")[campos]


def nivel_amenaza(tramos: gpd.GeoDataFrame, amenazas: gpd.GeoDataFrame, tipo: str, niveles: dict) -> pd.Series:
    """Nivel máximo (0–3) de la amenaza `tipo` que toca cada tramo."""
    a = amenazas[amenazas["tipo"] == tipo].copy()
    out = pd.Series(0, index=tramos.tramo_id, dtype=float)
    if a.empty:
        return out
    a["_n"] = a["nivel"].map(niveles).fillna(0)
    j = gpd.sjoin(tramos[["tramo_id", "geometry"]], a[["_n", "geometry"]], predicate="intersects")
    out.update(j.groupby("tramo_id")["_n"].max())
    return out


def cruces_de_cauce(tramos: gpd.GeoDataFrame, cauces: gpd.GeoDataFrame) -> pd.Series:
    """Número de cauces distintos que cruza cada tramo."""
    j = gpd.sjoin(tramos[["tramo_id", "geometry"]], cauces[["geometry"]], predicate="intersects")
    return j.groupby("tramo_id").size().reindex(tramos.tramo_id, fill_value=0)


# ---------- índice de riesgo ----------

def _categoria(valor: float, categorias: list[dict]) -> str:
    for c in categorias:
        if valor >= c["min"]:
            return c["nombre"]
    return categorias[-1]["nombre"]


def riesgo_escenarios(exposicion: pd.DataFrame, cfg: dict) -> dict[str, dict]:
    """Índice de riesgo 0–100 por tramo y escenario.

    exposicion: índice = tramo_id, columnas = los `campo` de cfg['subindicadores']['lista'].
    Devuelve {tramo_id: {escenario_id: {indice, categoria, subindicadores: [{id, valor, normalizado, aporte}]}}}
    """
    subs = cfg["subindicadores"]["lista"]
    suma = sum(s["peso"] for s in subs)
    out: dict[str, dict] = {t: {} for t in exposicion.index}
    for esc in cfg["escenarios"]:
        for t, fila in exposicion.iterrows():
            total, detalle = 0.0, []
            for s in subs:
                v = fila.get(s["campo"])
                v = 0.0 if v is None or pd.isna(v) else float(v)
                if s.get("aplica_cambio"):
                    v *= 1 + esc.get(s["aplica_cambio"], 0) / 100
                lo, hi = s["escala"]["min"], s["escala"]["max"]
                n = min(max((v - lo) / (hi - lo), 0.0), 1.0)
                aporte = 100 * n * s["peso"] / suma
                total += aporte
                detalle.append({"id": s["id"], "nombre": s["nombre"], "valor": round(v, 2),
                                "normalizado": round(n, 3), "aporte": round(aporte, 1)})
            out[t][esc["id"]] = {"indice": round(total, 1), "categoria": _categoria(total, cfg["categorias"]),
                                 "subindicadores": detalle}
    return out


# ---------- tamizaje ambiental ----------

# Orden para quedarse con el peor nivel de varios tramos. «sin_evaluar» pesa más que «bajo»: lo no revisado no es «sin alerta».
NIVEL = {"bajo": 0, "sin_evaluar": 1, "medio": 2, "alto": 3}


def tamizaje_ambiental(tramos: gpd.GeoDataFrame, areas_protegidas: gpd.GeoDataFrame, bosque: gpd.GeoDataFrame,
                       cruces: pd.Series, tipo_obra: pd.Series, cfg: dict) -> dict[str, dict]:
    """Cruza el corredor de cada tramo con áreas protegidas, bosque y cauces. NO es categorización legal.

    Devuelve {tramo_id: {nivel, dictamen, alertas: [{id, nivel, mensaje}], areas: [...], bosque_pct, cruces_cauce, sin_evaluar}}

    Sin polígonos de bosque, `bosque_pct` es None, la regla de bosque no se evalúa y `sin_evaluar` lo dice: no es «0 % de bosque».
    Sin polígonos de áreas protegidas, un tramo sin otras alertas no queda «bajo» sino «sin_evaluar».
    """
    corredor = tramos[["tramo_id", "geometry"]].copy()
    corredor["geometry"] = corredor.geometry.buffer(cfg["corredor_m"], cap_style="flat")
    area_corr = corredor.set_index("tramo_id").geometry.area

    j = gpd.sjoin(corredor, areas_protegidas[["nombre", "zona", "geometry"]], predicate="intersects")
    por_tramo = {t: g[["nombre", "zona"]].drop_duplicates().to_dict("records") for t, g in j.groupby("tramo_id")}

    sin_evaluar = [capa for capa, datos in (("areas_protegidas", areas_protegidas), ("bosque", bosque)) if not len(datos)]
    if len(bosque):
        union = bosque.geometry.union_all()
        bosque_pct = (corredor.set_index("tramo_id").geometry.intersection(union).area / area_corr * 100).round(1)
    else:
        bosque_pct = dict.fromkeys(area_corr.index)

    reglas = cfg["reglas"]["lista"]
    tramites = cfg.get("tramites", {}).get("por_tipo_obra", {})
    out = {}
    for t in tramos.tramo_id:
        areas = por_tramo.get(t, [])
        zonas = {a["zona"] for a in areas}
        hechos = {
            "zona_nucleo": "nucleo" in zonas,
            "zona_amortiguamiento": "amortiguamiento" in zonas and "nucleo" not in zonas,
            "bosque": bosque_pct[t] is not None and bosque_pct[t] >= cfg["umbral_bosque_pct"],
            "cruce_cauce": cruces.get(t, 0) > 0,
            "obra_mayor": tipo_obra.get(t) == "mejoramiento",
        }
        alertas = [{"id": r["id"], "nivel": r["nivel"], "mensaje": r["mensaje"]} for r in reglas if hechos[r["condicion"]]]
        nivel = max((a["nivel"] for a in alertas), key=NIVEL.get, default="sin_evaluar" if "areas_protegidas" in sin_evaluar else "bajo")
        out[t] = {"nivel": nivel, "dictamen": cfg["dictamen"][nivel], "alertas": alertas, "areas": areas,
                  "bosque_pct": None if bosque_pct[t] is None else float(bosque_pct[t]), "cruces_cauce": int(cruces.get(t, 0)),
                  "sin_evaluar": list(sin_evaluar),
                  "tramite": tramites.get(tipo_obra.get(t))}
    return out
