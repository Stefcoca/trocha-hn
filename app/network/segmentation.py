"""Red vial: segmentación en tramos con referencia lineal y topología (uniones y árbol de dependencia)."""
from __future__ import annotations

import heapq

import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import linemerge, substring


def _una_linea(geom) -> LineString:
    if isinstance(geom, LineString):
        return geom
    if isinstance(geom, MultiLineString):
        unida = linemerge(geom)
        if isinstance(unida, LineString):
            return unida
        # partes disjuntas: se toma la más larga y se avisa aguas arriba vía longitud
        return max(unida.geoms, key=lambda g: g.length)
    raise ValueError(f"Geometría no lineal: {geom.geom_type}")


def cortes(longitud_total: float, longitud_tramo: float, cola_minima: float) -> list[tuple[float, float]]:
    """Abscisas (inicio, fin) en metros. La cola corta se une al tramo anterior."""
    if longitud_total <= 0:
        return []
    bordes = [0.0]
    while bordes[-1] + longitud_tramo < longitud_total - 1e-6:
        bordes.append(bordes[-1] + longitud_tramo)
    bordes.append(longitud_total)
    if len(bordes) > 2 and bordes[-1] - bordes[-2] < cola_minima:
        bordes.pop(-2)
    return list(zip(bordes[:-1], bordes[1:]))


def tramo_id(carretera_id: str, inicio_m: float) -> str:
    """ID estable: carretera + abscisa de inicio en metros, p. ej. RD01-04500."""
    return f"{carretera_id}-{int(round(inicio_m)):05d}"


def segmentar(red: gpd.GeoDataFrame, longitud_tramo_m: float = 500, cola_minima_m: float = 125) -> gpd.GeoDataFrame:
    """Divide cada carretera en tramos. `red` debe estar en un CRS métrico.

    Devuelve un GeoDataFrame con tramo_id, carretera_id, km_ini, km_fin, longitud_m y los atributos de la carretera.
    """
    if red.crs is None or red.crs.is_geographic:
        raise ValueError("segmentar() necesita la red en un CRS métrico (p. ej. EPSG:32616)")
    filas = []
    for _, via in red.iterrows():
        linea = _una_linea(via.geometry)
        attrs = via.drop(labels=["geometry"]).to_dict()
        for ini, fin in cortes(linea.length, longitud_tramo_m, cola_minima_m):
            filas.append({**attrs, "tramo_id": tramo_id(via["carretera_id"], ini),
                          "km_ini": round(ini / 1000, 3), "km_fin": round(fin / 1000, 3),
                          "longitud_m": round(fin - ini, 1), "geometry": substring(linea, ini, fin)})
    return gpd.GeoDataFrame(filas, geometry="geometry", crs=red.crs)


def uniones(red: gpd.GeoDataFrame, tolerancia_m: float = 30) -> list[dict]:
    """Detecta dónde el extremo de una carretera toca a otra.

    Devuelve [{ramal, extremo ('inicio'|'fin'), en (carretera que lo recibe), abscisa_m}].
    """
    lineas = {v["carretera_id"]: _una_linea(v.geometry) for _, v in red.iterrows()}
    out = []
    for rid, linea in lineas.items():
        for extremo, pto in (("inicio", Point(linea.coords[0])), ("fin", Point(linea.coords[-1]))):
            for oid, otra in lineas.items():
                if oid != rid and otra.distance(pto) <= tolerancia_m:
                    out.append({"ramal": rid, "extremo": extremo, "en": oid, "abscisa_m": otra.project(pto)})
    return out


def _tramo_en_abscisa(tramos_via: pd.DataFrame, abscisa_m: float) -> str:
    km = abscisa_m / 1000
    dentro = tramos_via[(tramos_via.km_ini <= km + 1e-9) & (tramos_via.km_fin >= km - 1e-9)]
    return (dentro if len(dentro) else tramos_via.iloc[[-1]]).iloc[0]["tramo_id"]


def construir_grafo(tramos: gpd.GeoDataFrame, lista_uniones: list[dict]) -> dict[str, set[str]]:
    """Grafo no dirigido de adyacencia entre tramos (nodos = tramos)."""
    ady: dict[str, set[str]] = {t: set() for t in tramos.tramo_id}
    por_via = {cid: g.sort_values("km_ini") for cid, g in tramos.groupby("carretera_id")}
    for g in por_via.values():
        ids = list(g.tramo_id)
        for a, b in zip(ids[:-1], ids[1:]):
            ady[a].add(b), ady[b].add(a)
    for u in lista_uniones:
        g = por_via[u["ramal"]]
        extremo = g.iloc[0]["tramo_id"] if u["extremo"] == "inicio" else g.iloc[-1]["tramo_id"]
        receptor = _tramo_en_abscisa(por_via[u["en"]], u["abscisa_m"])
        ady[extremo].add(receptor), ady[receptor].add(extremo)
    return ady


def dijkstra(ady: dict[str, set[str]], fuentes: list[str], costo: dict[str, float]) -> tuple[dict, dict]:
    """Camino mínimo desde varias fuentes. El costo de moverse de A a B es (costo[A]+costo[B])/2
    (se viaja de centro de tramo a centro de tramo). Devuelve (distancia, padre)."""
    dist = {f: 0.0 for f in fuentes}
    padre: dict[str, str | None] = {f: None for f in fuentes}
    cola = [(0.0, f) for f in fuentes]
    heapq.heapify(cola)
    while cola:
        d, n = heapq.heappop(cola)
        if d > dist.get(n, float("inf")):
            continue
        for v in sorted(ady[n]):
            nd = d + (costo[n] + costo[v]) / 2
            if nd < dist.get(v, float("inf")):
                dist[v], padre[v] = nd, n
                heapq.heappush(cola, (nd, v))
    return dist, padre


def arbol_dependencia(ady, raiz: str, longitud: dict[str, float]) -> tuple[dict, dict, dict]:
    """Árbol de caminos mínimos desde el origen (mercado/cabecera).

    Devuelve (dist_m al origen, padre, descendientes) donde descendientes[t] = tramos cuyo camino al origen
    pasa por t (sin incluir t). En una red arborescente equivale a "lo que queda aislado si t se corta".
    """
    dist, padre = dijkstra(ady, [raiz], longitud)
    desc: dict[str, set[str]] = {t: set() for t in ady}
    for t in sorted(dist, key=dist.get, reverse=True):  # de más lejano a más cercano
        p = padre[t]
        if p is not None:
            desc[p] |= desc[t] | {t}
    return dist, padre, desc


def tramo_mas_cercano(tramos: gpd.GeoDataFrame, punto: Point) -> str:
    return tramos.iloc[tramos.distance(punto).values.argmin()]["tramo_id"]


def ramales_por_tramo(tramos: gpd.GeoDataFrame, lista_uniones: list[dict]) -> dict[str, list[str]]:
    """{tramo_id: [carreteras que se unen en ese tramo]}"""
    por_via = {cid: g.sort_values("km_ini") for cid, g in tramos.groupby("carretera_id")}
    out: dict[str, list[str]] = {}
    for u in lista_uniones:
        receptor = _tramo_en_abscisa(por_via[u["en"]], u["abscisa_m"])
        out.setdefault(receptor, [])
        if u["ramal"] not in out[receptor]:
            out[receptor].append(u["ramal"])
    return out


def localizar_en_red(tramos: gpd.GeoDataFrame, puntos: gpd.GeoSeries, distancia_max_m: float) -> pd.DataFrame:
    """Asigna cada punto al tramo más cercano (map-matching simple). Para detecciones del modelo de visión.

    Devuelve DataFrame alineado con `puntos`: tramo_id (None si está más lejos que distancia_max_m) y distancia_m.
    """
    pts = gpd.GeoDataFrame({"_i": range(len(puntos))}, geometry=list(puntos), crs=tramos.crs)
    j = gpd.sjoin_nearest(pts, tramos[["tramo_id", "geometry"]], how="left", max_distance=distancia_max_m,
                          distance_col="distancia_m").drop_duplicates("_i").sort_values("_i")
    ids = [None if pd.isna(v) else v for v in j["tramo_id"]]
    return pd.DataFrame({"tramo_id": pd.Series(ids, dtype=object).values,
                         "distancia_m": j["distancia_m"].values}, index=puntos.index)
