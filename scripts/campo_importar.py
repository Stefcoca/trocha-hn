#!/usr/bin/env python
"""Lee el GeoPackage que vuelve de QField, valida y escribe los CSV que lee la app.

  python scripts/campo_importar.py ruta/a/campo.gpkg                 # → salidas/campo/importado/
  python scripts/campo_importar.py campo.gpkg --salida otra/carpeta

Escribe (docs/11 §2.3 y §2.4):
  inspecciones.csv, danos.csv        las columnas exactas que lee la app
  inspecciones_extra.csv, danos_extra.csv   lo demás que se capturó (condición del día, lluvia, observaciones, fotos, lat/lon)
  mediciones_campo.csv               hoja de mediciones de §2.4 (la app aún no la lee)

NO escribe en data/real/: si el resultado es correcto, copiar inspecciones.csv y danos.csv a data/real/inspecciones/ y data/real/danos/
a mano y declarar la fuente (FUENTE.json). Si algo no cuadra, no escribe nada y lista los errores. Valida, no corrige.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import pyogrio

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import ROOT, cargar_config  # noqa: E402
from app.data import campo  # noqa: E402

COLS_MEDICIONES = ["carretera_id", "km", "fecha", "medicion", "valor", "unidad", "foto", "lat", "lon", "observacion"]


def _leer(gpkg: Path, capa: str):
    return pyogrio.read_dataframe(gpkg, layer=capa)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gpkg", help="campo.gpkg devuelto por QField")
    ap.add_argument("--salida", default=str(ROOT / "salidas" / "campo" / "importado"))
    a = ap.parse_args(argv)
    gpkg = Path(a.gpkg)
    if not gpkg.exists():
        print(f"No existe {gpkg}", file=sys.stderr)
        return 2

    ins_g = _leer(gpkg, "inspecciones")
    dan = pd.DataFrame(_leer(gpkg, "danos"))
    med_g = _leer(gpkg, "mediciones")
    ins = pd.DataFrame(ins_g.drop(columns="geometry", errors="ignore"))

    r = campo.convertir(ins, dan, cargar_config())
    for av in r["avisos"]:
        print(f"AVISO: {av}")
    if r["errores"]:
        print(f"\n{len(r['errores'])} error(es); no se escribió nada:", file=sys.stderr)
        for e in r["errores"]:
            print(f"  - {e}", file=sys.stderr)
        return 1

    salida = Path(a.salida)
    salida.mkdir(parents=True, exist_ok=True)
    r["inspecciones"].to_csv(salida / "inspecciones.csv", index=False, encoding="utf-8")
    r["danos"].to_csv(salida / "danos.csv", index=False, encoding="utf-8")

    extra = ins.drop(columns=[c for c in campo.COLS_INSPECCIONES if c != "inspeccion_id" and c in ins.columns])
    if len(ins_g):
        extra["lat"] = ins_g.geometry.y.round(6).values
        extra["lon"] = ins_g.geometry.x.round(6).values
    extra.to_csv(salida / "inspecciones_extra.csv", index=False, encoding="utf-8")
    dan.drop(columns=[c for c in ("tipo", "severidad", "extension_pct") if c in dan.columns]).to_csv(salida / "danos_extra.csv", index=False, encoding="utf-8")

    med = pd.DataFrame(med_g.drop(columns="geometry", errors="ignore"))
    if len(med_g):
        med["lat"] = med_g.geometry.y.round(6).values
        med["lon"] = med_g.geometry.x.round(6).values
        med["fecha"] = med["fecha"].map(campo._fecha)
    med.reindex(columns=COLS_MEDICIONES).to_csv(salida / "mediciones_campo.csv", index=False, encoding="utf-8")

    print(f"OK: {len(r['inspecciones'])} inspecciones, {len(r['danos'])} daños, {len(med)} mediciones → {salida}")
    print("Siguiente paso (a mano): copiar inspecciones.csv y danos.csv a data/real/inspecciones/ y data/real/danos/ y escribir su FUENTE.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
