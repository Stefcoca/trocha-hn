"""Impacto socioeconómico por tramo: beneficiarios, servicios, área productiva y accesibilidad por la red.

Todas las capas deben llegar en el mismo CRS métrico.
"""
from __future__ import annotations

import geopandas as gpd
import pandas as pd

from app.network.segmentation import dijkstra


def asignar_al_tramo_mas_cercano(puntos: gpd.GeoDataFrame, tramos: gpd.GeoDataFrame, radio_m: float) -> pd.DataFrame:
    """Cada punto → su tramo más cercano dentro de radio_m (None si queda fuera). Sin doble conteo."""
    p = puntos.reset_index(drop=True).copy()
    p["_i"] = p.index
    j = gpd.sjoin_nearest(p[["_i", "geometry"]], tramos[["tramo_id", "geometry"]], how="left",
                          max_distance=radio_m, distance_col="dist_tramo_m").drop_duplicates("_i").set_index("_i")
    p["tramo_id"] = j["tramo_id"].reindex(p.index).astype(object).where(lambda s: s.notna(), None)
    p["dist_tramo_m"] = j["dist_tramo_m"].reindex(p.index).round(1)
    return p.drop(columns="_i")


def poblacion_directa(comunidades_asignadas: pd.DataFrame) -> pd.DataFrame:
    """Suma población y viviendas por tramo (solo comunidades dentro del radio de influencia)."""
    c = comunidades_asignadas.dropna(subset=["tramo_id"])
    agg = {"poblacion_directa": ("poblacion", "sum"), "comunidades": ("poblacion", "size")}
    if "viviendas" in c.columns:
        agg["viviendas"] = ("viviendas", "sum")
    return c.groupby("tramo_id").agg(**agg)


def contar_en_radio(puntos: gpd.GeoDataFrame, tramos: gpd.GeoDataFrame, radio_m: float) -> pd.Series:
    """Nº de puntos a menos de radio_m de cada tramo (un punto puede contarse en varios tramos)."""
    buf = tramos[["tramo_id", "geometry"]].copy()
    buf["geometry"] = buf.geometry.buffer(radio_m)
    j = gpd.sjoin(puntos[["geometry"]], buf, predicate="within")
    return j.groupby("tramo_id").size().reindex(tramos.tramo_id, fill_value=0)


def area_en_influencia(poligonos: gpd.GeoDataFrame, tramos: gpd.GeoDataFrame, radio_m: float,
                       filtro: pd.Series | None = None) -> pd.Series:
    """Hectáreas de polígonos dentro del área de influencia de cada tramo (intersección real)."""
    pol = poligonos if filtro is None else poligonos[filtro]
    if pol.empty:
        return pd.Series(0.0, index=tramos.tramo_id)
    union = pol.geometry.union_all()
    area = tramos.geometry.buffer(radio_m).intersection(union).area / 10_000
    return pd.Series(area.round(2).values, index=tramos.tramo_id)


def area_asignada(poligonos: gpd.GeoDataFrame, tramos: gpd.GeoDataFrame, radio_m: float,
                  filtro: pd.Series | None = None) -> pd.Series:
    """Hectáreas asignadas al tramo MÁS CERCANO al centroide de cada polígono (sin doble conteo, sirve para acumular)."""
    pol = poligonos if filtro is None else poligonos[filtro]
    if pol.empty:
        return pd.Series(0.0, index=tramos.tramo_id)
    cent = gpd.GeoDataFrame({"ha": pol.geometry.area.values / 10_000}, geometry=pol.geometry.centroid.values, crs=tramos.crs)
    a = asignar_al_tramo_mas_cercano(cent, tramos, radio_m).dropna(subset=["tramo_id"])
    return a.groupby("tramo_id")["ha"].sum().reindex(tramos.tramo_id, fill_value=0.0).round(2)


def acumular(valor_directo: pd.Series, descendientes: dict[str, set[str]]) -> pd.Series:
    """valor del tramo + valor de todos los tramos que dependen de él para llegar al origen."""
    v = valor_directo.to_dict()
    return pd.Series({t: v.get(t, 0) + sum(v.get(d, 0) for d in descendientes[t]) for t in valor_directo.index})


def accesibilidad(ady: dict, tramos_con_servicio: list[str], longitud_km: dict[str, float],
                  minutos: dict[str, float]) -> pd.DataFrame:
    """Distancia (km) y tiempo (min) por la red desde cada tramo al tramo con servicio más cercano."""
    if not tramos_con_servicio:
        return pd.DataFrame({"dist_km": pd.Series(dtype=float), "tiempo_min": pd.Series(dtype=float)})
    d_km, _ = dijkstra(ady, tramos_con_servicio, longitud_km)
    d_min, _ = dijkstra(ady, tramos_con_servicio, minutos)
    return pd.DataFrame({"dist_km": pd.Series(d_km).round(2), "tiempo_min": pd.Series(d_min).round(1)})
