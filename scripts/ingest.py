#!/usr/bin/env python
"""Convierte un archivo nacional (shapefile, GDB, GeoPackage, GeoJSON, CSV/Excel) al formato interno.

Lee con el mapeo de config/mapeo_columnas.yaml, reproyecta a EPSG:4326, valida contra el esquema del
catálogo y, si pasa, escribe data/real/<dataset>/<dataset>.geojson (o .csv para tablas).

Ejemplos:
  python scripts/ingest.py --listar
  python scripts/ingest.py red_vial ~/Descargas/red_vial_sit.shp
  python scripts/ingest.py escuelas centros.csv --col-lon LONGITUD --col-lat LATITUD
  python scripts/ingest.py areas_protegidas datos.gdb --capa AreasProtegidas --crs-origen EPSG:32616
  python scripts/ingest.py red_vial red.shp --solo-validar

No es obligatorio: la app también lee directamente lo que haya en data/real/<dataset>/ aplicando el mismo mapeo.
Este script sirve para (a) ver los errores en la terminal, (b) recortar a una zona (--bbox) y (c) dejar un
archivo liviano ya normalizado.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import geopandas as gpd  # noqa: E402

from app.config import settings  # noqa: E402
from app.data.backends import esquemas, mapeos  # noqa: E402
from app.data.normalize import normalizar  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dataset", nargs="?", help="id del dataset interno (ver --listar)")
    ap.add_argument("archivo", nargs="?", help="archivo de origen")
    ap.add_argument("--listar", action="store_true", help="muestra los datasets internos y sus columnas")
    ap.add_argument("--capa", help="capa dentro de un .gdb/.gpkg")
    ap.add_argument("--crs-origen", help="CRS si el archivo no lo declara, p. ej. EPSG:32616")
    ap.add_argument("--col-lon"), ap.add_argument("--col-lat")
    ap.add_argument("--bbox", help="recorte lon_min,lat_min,lon_max,lat_max (EPSG:4326)")
    ap.add_argument("--solo-validar", action="store_true", help="no escribe nada")
    ap.add_argument("--salida", help="carpeta de salida (por defecto data/real/<dataset>/)")
    a = ap.parse_args(argv)

    esq = esquemas()
    if a.listar or not a.dataset:
        for d in esq.values():
            cols = ", ".join(f"{k}{'' if v.get('requerido', True) else '?'}" for k, v in (d["interno"].get("columnas") or {}).items())
            print(f"- {d['id']:<24} [{d['interno'].get('geometria') or 'tabla'}]  {cols}")
        print("\n(? = columna opcional)")
        return 0
    if a.dataset not in esq:
        print(f"Dataset desconocido: {a.dataset}. Usa --listar.", file=sys.stderr)
        return 2
    if not a.archivo:
        print("Falta el archivo de origen.", file=sys.stderr)
        return 2

    mapeo = dict(mapeos().get(a.dataset) or {})
    for clave, valor in (("capa", a.capa), ("crs_origen", a.crs_origen), ("col_lon", a.col_lon), ("col_lat", a.col_lat)):
        if valor:
            mapeo[clave] = valor
    interno = esq[a.dataset]["interno"]
    df, errores = normalizar(Path(a.archivo).expanduser(), interno, mapeo)
    if errores:
        print(f"✗ {a.dataset}: NO válido", file=sys.stderr)
        for e in errores:
            print(f"   - {e}", file=sys.stderr)
        print("  Ajusta config/mapeo_columnas.yaml y vuelve a intentar.", file=sys.stderr)
        return 1
    if a.bbox and isinstance(df, gpd.GeoDataFrame):
        x0, y0, x1, y1 = (float(v) for v in a.bbox.split(","))
        antes = len(df)
        df = df.cx[x0:x1, y0:y1]
        print(f"  recorte: {antes} → {len(df)} registros")
    print(f"✓ {a.dataset}: {len(df)} registros válidos")
    if a.solo_validar:
        return 0
    carpeta = Path(a.salida) if a.salida else settings.real_dir / a.dataset
    carpeta.mkdir(parents=True, exist_ok=True)
    cols = list((interno.get("columnas") or {}).keys())
    if isinstance(df, gpd.GeoDataFrame):
        destino = carpeta / f"{a.dataset}.geojson"
        df[[c for c in cols if c in df.columns] + ["geometry"]].to_file(destino, driver="GeoJSON")
    else:
        destino = carpeta / f"{a.dataset}.csv"
        df[[c for c in cols if c in df.columns]].to_csv(destino, index=False)
    print(f"  escrito: {destino}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
