"""Hidrología del terreno a partir de un DEM: área aportante y altura sobre el drenaje más cercano (HAND).

Cuenta cuánta superficie vierte a cada punto y a qué altura queda el camino respecto del cauce al que drena. Es la primera pieza de la cadena
lluvia → escorrentía → nivel en el cruce de `docs/10`; por sí sola NO simula lluvia ni predice inundaciones.

Reglas del proyecto que cumple:
  * Solo numpy y rasterio (ya son dependencias): sin librerías hidrológicas nuevas.
  * El umbral que decide «qué es un cauce» (`config/terreno.yaml: hidrologia`) es un SUPUESTO declarado, no un dato.
  * Un punto fuera del DEM o que no llega a ningún cauce da «sin dato» (NaN), nunca cero.

LÍMITES DEL DATO: con un DEM de ~30 m (modelo de superficie: incluye copas) el cauce y el camino caen muchas veces en el mismo píxel, así que el HAND de un
cruce sale cercano a cero y NO sirve para medir el calado de una alcantarilla. Vale para ver qué tramos quedan bajos respecto del drenaje. Las depresiones del terreno se
rellenan para que el agua tenga salida: eso es un artefacto del método que hay que decir siempre.
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass
from pathlib import Path

import numpy as np

# Vecinos D8: (df, dc)
_VECINOS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
EPSILON = 1e-4          # m: al rellenar, cada celda queda apenas más alta que su salida, para que el agua nunca se estanque ni haya planos


def rellenar_depresiones(dem: np.ndarray) -> np.ndarray:
    """Priority-Flood con épsilon (Barnes et al.): sube cada depresión hasta su punto de salida. Las celdas sin dato (NaN) se tratan como borde."""
    z = dem.astype(float).copy()
    nf, nc = z.shape
    visto = np.zeros(z.shape, dtype=bool)
    cola: list[tuple[float, int, int]] = []
    for f in range(nf):
        for c in range(nc):
            borde = f in (0, nf - 1) or c in (0, nc - 1)
            if np.isnan(z[f, c]):
                visto[f, c] = True
            elif borde:
                visto[f, c] = True
                heapq.heappush(cola, (z[f, c], f, c))
    # los vecinos de un NaN interior también son salida
    for f in range(nf):
        for c in range(nc):
            if np.isnan(dem[f, c]) and not (f in (0, nf - 1) or c in (0, nc - 1)):
                for df, dc in _VECINOS:
                    g, d = f + df, c + dc
                    if 0 <= g < nf and 0 <= d < nc and not visto[g, d] and not np.isnan(z[g, d]):
                        visto[g, d] = True
                        heapq.heappush(cola, (z[g, d], g, d))
    while cola:
        alt, f, c = heapq.heappop(cola)
        for df, dc in _VECINOS:
            g, d = f + df, c + dc
            if 0 <= g < nf and 0 <= d < nc and not visto[g, d]:
                visto[g, d] = True
                if z[g, d] <= alt:
                    z[g, d] = alt + EPSILON
                heapq.heappush(cola, (z[g, d], g, d))
    return z


def direccion_d8(z: np.ndarray, dx_m: float, dy_m: float) -> np.ndarray:
    """Índice plano de la celda hacia donde baja el agua (máxima pendiente); -1 si sale del mapa o no hay dato. `z` ya debe estar rellenado."""
    nf, nc = z.shape
    destino = np.full(z.shape, -1, dtype=np.int64)
    dist = {(df, dc): float(np.hypot(df * dy_m, dc * dx_m)) for df, dc in _VECINOS}
    for f in range(nf):
        for c in range(nc):
            if np.isnan(z[f, c]):
                continue
            mejor, pend = -1, 0.0
            for df, dc in _VECINOS:
                g, d = f + df, c + dc
                if 0 <= g < nf and 0 <= d < nc and not np.isnan(z[g, d]):
                    p = (z[f, c] - z[g, d]) / dist[(df, dc)]
                    if p > pend:
                        mejor, pend = g * nc + d, p
            destino[f, c] = mejor
    return destino


def acumulacion(z: np.ndarray, destino: np.ndarray) -> np.ndarray:
    """Número de celdas que vierten a cada celda (ella incluida)."""
    nc = z.shape[1]
    acum = np.where(np.isnan(z), 0, 1).astype(np.int64).ravel()
    orden = np.argsort(-np.nan_to_num(z, nan=-np.inf).ravel(), kind="stable")      # de la más alta a la más baja
    d = destino.ravel()
    for i in orden:
        if d[i] >= 0:
            acum[d[i]] += acum[i]
    return acum.reshape(z.shape)


def altura_sobre_drenaje(z: np.ndarray, destino: np.ndarray, es_cauce: np.ndarray) -> np.ndarray:
    """HAND: para cada celda, su cota menos la cota del cauce al que llega siguiendo el agua. NaN si no llega a ningún cauce."""
    nf, nc = z.shape
    hand = np.full(z.shape, np.nan)
    objetivo = np.full(nf * nc, -1, dtype=np.int64)
    d = destino.ravel()
    plano = z.ravel()
    cauce = es_cauce.ravel()
    for i in np.argsort(np.nan_to_num(z, nan=np.inf).ravel(), kind="stable"):          # de la más baja a la más alta
        if np.isnan(plano[i]):
            continue
        if cauce[i]:
            objetivo[i] = i
        elif d[i] >= 0 and objetivo[d[i]] >= 0:
            objetivo[i] = objetivo[d[i]]
    ok = objetivo >= 0
    h = np.full(nf * nc, np.nan)
    h[ok] = plano[ok] - plano[objetivo[ok]]
    return h.reshape(z.shape)


@dataclass
class Hidrologia:
    """Resultado sobre una ventana de DEM. Las coordenadas se piden en lon/lat (EPSG:4326)."""
    z: np.ndarray                # DEM rellenado
    destino: np.ndarray
    acum: np.ndarray             # celdas aportantes
    es_cauce: np.ndarray
    hand: np.ndarray
    transform: object            # affine del GeoTIFF
    dx_m: float
    dy_m: float
    umbral_km2: float

    @property
    def celda_km2(self) -> float:
        return self.dx_m * self.dy_m / 1e6

    def celda_de(self, lon: float, lat: float) -> tuple[int, int] | None:
        c, f = ~self.transform @ (lon, lat)
        f, c = int(np.floor(f)), int(np.floor(c))
        return (f, c) if 0 <= f < self.z.shape[0] and 0 <= c < self.z.shape[1] else None

    def area_aportante_km2(self, f: int, c: int) -> float:
        return float(self.acum[f, c]) * self.celda_km2

    def cauce_mas_cercano(self, lon: float, lat: float, radio_celdas: int = 3) -> tuple[int, int] | None:
        """La celda de cauce con más área aportante cerca de un punto (para ajustar un cruce mapeado al cauce que calcula el DEM)."""
        ini = self.celda_de(lon, lat)
        if ini is None:
            return None
        f0, c0 = ini
        mejor, mejor_a = None, 0
        for f in range(max(0, f0 - radio_celdas), min(self.z.shape[0], f0 + radio_celdas + 1)):
            for c in range(max(0, c0 - radio_celdas), min(self.z.shape[1], c0 + radio_celdas + 1)):
                if self.es_cauce[f, c] and self.acum[f, c] > mejor_a:
                    mejor, mejor_a = (f, c), self.acum[f, c]
        return mejor

    def hand_en(self, lon: float, lat: float) -> float:
        """HAND en un punto (m); NaN si cae fuera del DEM o no llega a un cauce."""
        celda = self.celda_de(lon, lat)
        return float("nan") if celda is None else float(self.hand[celda])


def analizar(dem: np.ndarray, transform, dx_m: float, dy_m: float, umbral_km2: float) -> Hidrologia:
    """Rellena depresiones, calcula la dirección del agua, el área aportante, los cauces (donde el área aportante supera el umbral) y el HAND."""
    if umbral_km2 <= 0:
        raise ValueError("El umbral de cauce debe ser mayor que 0")
    z = rellenar_depresiones(dem)
    destino = direccion_d8(z, dx_m, dy_m)
    acum = acumulacion(z, destino)
    es_cauce = acum * (dx_m * dy_m / 1e6) >= umbral_km2
    return Hidrologia(z, destino, acum, es_cauce, altura_sobre_drenaje(z, destino, es_cauce), transform, dx_m, dy_m, umbral_km2)


def analizar_geotiff(ruta: Path, umbral_km2: float) -> Hidrologia:
    """Lee un GeoTIFF de elevación en grados (EPSG:4326, p. ej. Copernicus GLO-30) y lo analiza. Si el CRS es otro, se rechaza: no se adivina."""
    import rasterio

    with rasterio.open(ruta) as src:
        if not src.crs or src.crs.to_epsg() != 4326:
            raise ValueError(f"El DEM debe estar en EPSG:4326 y está en {src.crs}")
        dem = src.read(1).astype(float)
        if src.nodata is not None:
            dem[dem == src.nodata] = np.nan
        t = src.transform
        lat = (src.bounds.top + src.bounds.bottom) / 2
    dx_m = abs(t.a) * 111_320 * float(np.cos(np.radians(lat)))
    dy_m = abs(t.e) * 110_570
    return analizar(dem, t, dx_m, dy_m, umbral_km2)
