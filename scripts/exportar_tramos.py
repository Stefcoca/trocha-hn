#!/usr/bin/env python
"""Exporta los tramos calculados por la app a GeoJSON (ejes y, opcionalmente, buffers).

Sirve como entrada para QGIS o para el sistema de planos.

  python scripts/exportar_tramos.py                      # → salidas/tramos.geojson
  python scripts/exportar_tramos.py --buffer 100         # además salidas/tramos_buffer_100m.geojson
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import pipeline  # noqa: E402
from app.config import ROOT  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--buffer", type=float, default=0, help="radio del buffer en metros (0 = solo ejes)")
    ap.add_argument("--salida", default=str(ROOT / "salidas"))
    a = ap.parse_args(argv)
    res = pipeline.construir()
    carpeta = Path(a.salida)
    carpeta.mkdir(parents=True, exist_ok=True)
    cols = ["tramo_id", "carretera_id", "km_ini", "km_fin", "longitud_m", "superficie"]
    (carpeta / "tramos.geojson").write_text(json.dumps(pipeline.a_geojson(res.tramos, cols)), encoding="utf-8")
    print(f"{len(res.tramos)} tramos → {carpeta / 'tramos.geojson'}")
    if a.buffer > 0:
        crs = res.config["general"]["red"]["crs_metrico"]
        buf = res.tramos[cols + ["geometry"]].to_crs(crs)
        buf["geometry"] = buf.geometry.buffer(a.buffer)
        destino = carpeta / f"tramos_buffer_{int(a.buffer)}m.geojson"
        destino.write_text(json.dumps(pipeline.a_geojson(buf.to_crs("EPSG:4326"), cols, decimales=5)), encoding="utf-8")
        print(f"buffers de {a.buffer:g} m → {destino}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
