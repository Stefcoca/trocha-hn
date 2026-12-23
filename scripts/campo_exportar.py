#!/usr/bin/env python
"""Arma el paquete de campo para QField con los tramos de la app (GeoPackage + proyecto QGIS con formularios).

  python scripts/campo_exportar.py                         # → salidas/campo/<caso>/
  python scripts/campo_exportar.py --caso lepaterique      # nombre del caso (por defecto, el id del lugar en general.yaml o «caso»)
  python scripts/campo_exportar.py --qgis "C:\\Program Files\\QGIS 3.34.13\\bin\\python-qgis-ltr.bat"

Hace dos cosas: (1) con el Python del proyecto exporta los tramos y las listas de valores desde `config/`; (2) con el Python de QGIS
(necesario: genera el proyecto con `qgis.core`) llama a `scripts/qgis_campo_proyecto.py`. Copia la carpeta resultante al celular
y ábrela con QField (docs/17_FLUJO_CAMPO_QFIELD.md). La carpeta queda en `salidas/` (ignorada por git: lleva la red real).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import pipeline  # noqa: E402
from app.config import ROOT  # noqa: E402
from app.data import campo  # noqa: E402

CANDIDATOS_QGIS = [r"C:\Program Files\QGIS 3.34.13\bin\python-qgis-ltr.bat"]


def buscar_qgis(indicado: str | None) -> str | None:
    if indicado:
        return indicado if Path(indicado).exists() else None
    for base in sorted(Path(r"C:\Program Files").glob("QGIS *")):
        for nombre in ("python-qgis-ltr.bat", "python-qgis.bat"):
            if (base / "bin" / nombre).exists():
                return str(base / "bin" / nombre)
    return next((c for c in CANDIDATOS_QGIS if Path(c).exists()), None)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--caso", default="caso", help="nombre corto del lugar, sin espacios (va en el nombre del proyecto)")
    ap.add_argument("--salida", default=str(ROOT / "salidas" / "campo"))
    ap.add_argument("--qgis", default=None, help="ruta de python-qgis-ltr.bat (si no, se busca en C:\\Program Files)")
    a = ap.parse_args(argv)

    qgis = buscar_qgis(a.qgis)
    if not qgis:
        print("No encuentro QGIS (python-qgis-ltr.bat). Instálalo (osgeo.org/projects/qgis) o indica la ruta con --qgis.", file=sys.stderr)
        return 2

    res = pipeline.construir()
    carpeta = Path(a.salida) / a.caso
    entrada = carpeta / "_entrada"
    entrada.mkdir(parents=True, exist_ok=True)
    cols = ["tramo_id", "carretera_id", "km_ini", "km_fin", "longitud_m", "superficie"]
    (entrada / "tramos.geojson").write_text(json.dumps(pipeline.a_geojson(res.tramos, cols)), encoding="utf-8")
    ent = {"caso": a.caso, "tramos_geojson": str(entrada / "tramos.geojson"), "listas": campo.listas(res.config)}
    (entrada / "entrada.json").write_text(json.dumps(ent, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(res.tramos)} tramos y listas de config/ → {entrada}")

    r = subprocess.run([qgis, str(ROOT / "scripts" / "qgis_campo_proyecto.py"), str(entrada / "entrada.json"), str(carpeta)], text=True)
    if r.returncode != 0:
        print("Falló el armado con QGIS (ver arriba).", file=sys.stderr)
        return r.returncode
    print(f"Paquete listo en {carpeta}\nCopia campo.gpkg y campo_{a.caso}.qgz (juntos) al celular y ábrelo con QField.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
