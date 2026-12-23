"""Adquisición de datos de un municipio (docs/20 fase 2).

  python scripts/adquirir.py --listar                       # fuentes disponibles
  python scripts/adquirir.py --informe                      # qué hay y qué falta por fuente, con su origen (no descarga ni escribe)
  python scripts/adquirir.py --dry-run                      # qué haría cada fuente y en qué difiere de lo que ya hay (no descarga ni escribe)
  python scripts/adquirir.py --solo osm_red --dry-run       # una sola fuente
  python scripts/adquirir.py --solo osm_red                 # descarga (si falta el crudo), valida y escribe real/red_vial + FUENTE.json + manifiesto
  python scripts/adquirir.py --solo osm_red --refrescar     # vuelve a descargar aunque haya crudo (usa Overpass: servidor público, con pausas)
  python scripts/adquirir.py otro-municipio --dry-run       # el municipio también puede ir como argumento (si no, MUNICIPIO del .env)

Usa DATOS_DIR y MUNICIPIO del .env y municipio.yaml del lugar. Si la validación falla no escribe nada. Las fuentes manuales (COD-AB) piden el archivo y dicen dónde dejarlo.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.adquisicion.base import ErrorAdquisicion, Municipio  # noqa: E402
from app.adquisicion.ejecutar import Informe, correr, informe_fuentes  # noqa: E402
from app.adquisicion.fuentes import FUENTES  # noqa: E402
from app.config import settings  # noqa: E402


def mostrar(i: Informe) -> None:
    marca = {"escrito": "ESCRITO", "ensayo": "ENSAYO", "error": "ERROR", "falta_crudo": "FALTA ARCHIVO", "sin_descargar": "SIN CRUDO"}[i.estado]
    print(f"\n[{marca}] {i.fuente_id}")
    if i.mensaje:
        print(f"  {i.mensaje}")
    if i.resumen:
        print(f"  resumen: {i.resumen}")
    for e in i.errores:
        print(f"  ! {e}")
    for a in i.avisos:
        print(f"  · aviso: {a}")
    if i.diferencias is None and i.ok:
        print("  frente a lo que hay: no hay archivo actual con qué comparar")
    elif i.diferencias == [] and i.ok:
        print("  frente a lo que hay: IDÉNTICO (mismas filas, atributos y geometría)")
    elif i.diferencias:
        print("  frente a lo que hay: DIFERENCIAS")
        for d in i.diferencias:
            print(f"    - {d}")
    for p in i.escritos:
        print(f"  escrito: {p}")


def mostrar_informe(inf: dict) -> int:
    pendientes = 0
    print("\nFuentes con adaptador:")
    for f in inf["fuentes"]:
        marca = "ok" if f["salida"] == "hay" and not f["problemas"] else "FALTA"
        pendientes += marca != "ok"
        print(f"  [{marca}] {f['fuente']:<16} {f['modo']:<7} {f['alcance']:<9} crudo: {f['crudo']:<5} salida: {f['salida']:<5} "
              f"fecha: {f['fecha_descarga'] or '—'} · publicable: {'sí' if f['publicable'] else 'no'}")
        print(f"         origen: {f['origen']}")
        for e in f["problemas"]:
            print(f"         ! {e}")
    if inf["datasets_sin_adaptador"]:
        print("\nDatasets de real/ que todavía no tienen adaptador (se cargaron a mano; su FUENTE.json dice de dónde salen):")
        print("  " + ", ".join(inf["datasets_sin_adaptador"]))
    if inf["otras_carpetas"]:
        print(f"\nOtras carpetas en real/ (no son datasets): {', '.join(inf['otras_carpetas'])}")
    return 1 if pendientes else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("municipio", nargs="?", help="id del municipio (por defecto, MUNICIPIO del .env)")
    ap.add_argument("--solo", choices=sorted(FUENTES), help="correr una sola fuente")
    ap.add_argument("--dry-run", action="store_true", help="no descarga ni escribe; muestra qué haría y qué cambiaría")
    ap.add_argument("--refrescar", action="store_true", help="descargar de nuevo aunque ya haya crudo")
    ap.add_argument("--listar", action="store_true")
    ap.add_argument("--informe", action="store_true", help="qué hay y qué falta, con la fuente de cada cosa (no descarga ni escribe)")
    a = ap.parse_args()

    if a.listar:
        for f in FUENTES.values():
            print(f"{f.id:<16} {f.modo:<7} alcance {f.alcance:<9} → {f.destino}")
        return 0
    if a.municipio:
        settings.municipio = a.municipio
    if not settings.municipio:
        print("Falta el municipio: pase su id como argumento o defina MUNICIPIO en .env.")
        return 2
    try:
        m = Municipio.actual()
    except ErrorAdquisicion as e:
        print(f"ERROR: {e}")
        return 2
    print(f"Municipio: {m.id} · datos: {m.real_dir.parent}")
    if a.informe:
        return mostrar_informe(informe_fuentes(FUENTES.values(), m))
    informes = [correr(f, m, ensayo=a.dry_run, refrescar=a.refrescar) for f in ([FUENTES[a.solo]] if a.solo else FUENTES.values())]
    for i in informes:
        mostrar(i)
    return 0 if all(i.ok for i in informes) else 1


if __name__ == "__main__":
    sys.exit(main())
