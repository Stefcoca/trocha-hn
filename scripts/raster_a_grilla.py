#!/usr/bin/env python
"""Convierte rásters (lluvia + DEM) en la grilla de puntos `clima_grilla` que lee la app.

Alternativa local a Google Earth Engine. Requiere rasterio (pip install -r requirements-gee.txt).

  python scripts/raster_a_grilla.py --lluvia-anual chirps_media_anual.tif --lluvia-max24h chirps_max24h.tif \\
         --dem copernicus_glo30.tif --paso 1000

- Toma la extensión de la red vial cargada (más un margen) y crea un punto cada `--paso` metros.
- lluvia_anual_mm / lluvia_max_24h_mm: valor del píxel en cada punto.
- pendiente_pct: pendiente media del DEM en una ventana de `--ventana` metros alrededor del punto.
Los rásters pueden venir en cualquier CRS; el DEM se muestrea en su propio CRS.

Preparar antes (fuera de este script): con CHIRPS diario, calcular la media de las sumas anuales y la media
(o el cuantil de período de retorno) de los máximos diarios anuales. Ver docs/02_CATALOGO_DATOS.md.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
from shapely.geometry import Point  # noqa: E402


def grilla(bounds, paso: float, margen: float) -> list[Point]:
    minx, miny, maxx, maxy = bounds
    return [Point(x, y) for x in np.arange(minx - margen, maxx + margen + paso, paso)
            for y in np.arange(miny - margen, maxy + margen + paso, paso)]


def muestrear(ruta: Path, puntos: gpd.GeoSeries) -> np.ndarray:
    import rasterio

    with rasterio.open(ruta) as src:
        xy = [(p.x, p.y) for p in puntos.to_crs(src.crs)]
        vals = np.array([v[0] for v in src.sample(xy)], dtype=float)
        if src.nodata is not None:
            vals[vals == src.nodata] = np.nan
    return vals


def pendiente_media(ruta_dem: Path, puntos: gpd.GeoSeries, ventana_m: float, crs_metrico: str) -> np.ndarray:
    """Pendiente media (%) en una ventana cuadrada alrededor de cada punto, calculada en un CRS métrico."""
    import rasterio
    from rasterio.warp import Resampling, reproject
    from rasterio.transform import from_origin

    pts = puntos.to_crs(crs_metrico)
    out = np.full(len(pts), np.nan)
    with rasterio.open(ruta_dem) as src:
        res = 30.0
        n = max(3, int(round(2 * ventana_m / res)))
        for i, p in enumerate(pts):
            destino = np.full((n, n), np.nan, dtype="float32")
            t = from_origin(p.x - ventana_m, p.y + ventana_m, res, res)
            reproject(rasterio.band(src, 1), destino, dst_transform=t, dst_crs=crs_metrico, resampling=Resampling.bilinear,
                      dst_nodata=np.nan)
            if np.isnan(destino).all():
                continue
            dy, dx = np.gradient(destino, res)
            out[i] = float(np.nanmean(np.hypot(dx, dy)) * 100)
    return out


def main(argv=None) -> int:
    from app.config import cargar_config, settings
    from app.data.backends import get_backend

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lluvia-anual", required=True), ap.add_argument("--lluvia-max24h", required=True), ap.add_argument("--dem", required=True)
    ap.add_argument("--paso", type=float, default=1000), ap.add_argument("--margen", type=float, default=3000)
    ap.add_argument("--ventana", type=float, default=250)
    ap.add_argument("--salida", default=str(settings.real_dir / "clima_grilla" / "clima_grilla.geojson"))
    a = ap.parse_args(argv)
    crs = cargar_config()["general"]["red"]["crs_metrico"]
    red = get_backend().leer("red_vial").to_crs(crs)
    pts = gpd.GeoSeries(grilla(red.total_bounds, a.paso, a.margen), crs=crs)
    g = gpd.GeoDataFrame({"lluvia_anual_mm": muestrear(Path(a.lluvia_anual), pts).round(0),
                          "lluvia_max_24h_mm": muestrear(Path(a.lluvia_max24h), pts).round(0),
                          "pendiente_pct": pendiente_media(Path(a.dem), pts, a.ventana, crs).round(1)}, geometry=pts)
    antes = len(g)
    g = g.dropna()
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    g.to_crs("EPSG:4326").to_file(a.salida, driver="GeoJSON")
    print(f"{len(g)} puntos escritos en {a.salida} ({antes - len(g)} descartados por falta de dato)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
