#!/usr/bin/env python
"""Genera el modelo de elevación (DEM) SINTÉTICO de la maqueta: data/sample/dem_demo.tif. Determinista.

  python scripts/make_sample_dem.py            # escribe data/sample/dem_demo.tif
  python scripts/make_sample_dem.py --salida otra/ruta.tif

██ ES FICTICIO ██  No representa el relieve real de ningún lugar. Es una superficie ondulada con FÓRMULA CONOCIDA (`altura`), de modo que las pruebas pueden comparar
lo que lee el sistema contra el valor exacto. Sirve para probar el perfil del terreno sin un DEM real. Para datos reales: poner un GeoTIFF (p. ej. Copernicus GLO-30)
en data/real/dem/ (ver docs/04 y `scripts/adquirir.py --solo copernicus_dem`).

Resolución: 0.0004° (≈ 44 m), mucho más gruesa que la realidad de un DEM de 30 m recortado; alcanza para la maqueta y mantiene el archivo pequeño.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "data" / "sample" / "dem_demo.tif"
EXTENSION = {"lon_min": -88.07, "lon_max": -87.79, "lat_min": 14.13, "lat_max": 14.33}   # la red de la maqueta ocupa lon −88.02…−87.84, lat 14.18…14.28
PASO_GRADOS = 0.0004


def altura(lon, lat):
    """Elevación sintética en metros. Funciona con números o con arreglos de numpy. Es la ÚNICA fuente de verdad del DEM de la maqueta."""
    x, y = np.asarray(lon, float) + 88.0, np.asarray(lat, float) - 14.2
    return (800.0 + 150.0 * np.sin(2 * math.pi * x / 0.16 + 0.6) + 120.0 * np.cos(2 * math.pi * y / 0.11 + 0.3)
            + 70.0 * np.sin(2 * math.pi * (x + y) / 0.07))


def generar(ruta: Path = SALIDA) -> Path:
    import rasterio
    from rasterio.transform import from_origin

    ancho = int(round((EXTENSION["lon_max"] - EXTENSION["lon_min"]) / PASO_GRADOS))
    alto = int(round((EXTENSION["lat_max"] - EXTENSION["lat_min"]) / PASO_GRADOS))
    lons = EXTENSION["lon_min"] + (np.arange(ancho) + 0.5) * PASO_GRADOS          # centros de píxel
    lats = EXTENSION["lat_max"] - (np.arange(alto) + 0.5) * PASO_GRADOS
    z = altura(lons[None, :], lats[:, None]).astype("float32")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(ruta, "w", driver="GTiff", height=alto, width=ancho, count=1, dtype="float32", crs="EPSG:4326", nodata=-9999.0, compress="deflate", predictor=3,
                       transform=from_origin(EXTENSION["lon_min"], EXTENSION["lat_max"], PASO_GRADOS, PASO_GRADOS)) as dst:
        dst.write(z, 1)
        dst.update_tags(ficticio="1", descripcion="DEM SINTÉTICO de la maqueta (scripts/make_sample_dem.py). No es relieve real.")
    return ruta


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--salida", type=Path, default=SALIDA)
    a = ap.parse_args(argv)
    r = generar(a.salida)
    print(f"DEM sintético escrito en {r} ({r.stat().st_size / 1024:.0f} KB). FICTICIO: no es relieve real.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
