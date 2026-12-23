"""Estructura de la carpeta de datos de un municipio y su manifiesto (docs/20 fase 1).

  python scripts/manifiesto.py --crear-carpetas   # crea crudo/, campo/, local/ y compartida/ si faltan (no toca nada existente)
  python scripts/manifiesto.py                    # informe: qué datasets hay, cuáles sin fuente o con FUENTE.json inválido
  python scripts/manifiesto.py --escribir         # escribe/actualiza manifiesto.json (huellas sha256)
  python scripts/manifiesto.py --verificar        # compara el disco con manifiesto.json (útil tras copiar entre PC)

Usa DATOS_DIR y MUNICIPIO del .env. No descarga nada, no mueve ni borra archivos de datos.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings  # noqa: E402
from app.data import manifiesto as mf  # noqa: E402
from app.data.municipio import leer_municipio, validar_municipio  # noqa: E402


def crear_carpetas() -> list[Path]:
    creadas = []
    for d in (settings.crudo_dir, settings.campo_dir, settings.local_dir, settings.compartida_dir):
        if not d.exists():
            d.mkdir(parents=True)
            creadas.append(d)
    return creadas


def informe(m: dict) -> int:
    """Imprime el informe y devuelve cuántos problemas hay (0 = nada que corregir)."""
    problemas = 0
    print(f"Municipio: {settings.municipio or '(sin MUNICIPIO)'}  ·  real: {settings.real_dir}")
    for e in validar_municipio(leer_municipio()):
        print(f"  ! municipio.yaml: {e}")
        problemas += 1
    for d in m["datasets"]:
        n, mb = len(d["archivos"]), sum(a["bytes"] for a in d["archivos"]) / 1e6
        estado = "SIN FUENTE" if d["sin_fuente"] else f"fuente: {d['fuente'].get('fuente', '?')[:60]}"
        print(f"  · {d['dataset']:<22} {n:>3} archivos {mb:>8.1f} MB  {estado}")
        for e in d["errores_fuente"]:
            print(f"      ! {e}")
            problemas += 1
    if m["otras_carpetas"]:
        print(f"  Otras carpetas (no son datasets; no se recorren): {', '.join(m['otras_carpetas'])}")
    print(f"{len(m['datasets'])} datasets, {problemas} problemas.")
    return problemas


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--crear-carpetas", action="store_true")
    ap.add_argument("--escribir", action="store_true")
    ap.add_argument("--verificar", action="store_true")
    a = ap.parse_args()

    if a.crear_carpetas:
        creadas = crear_carpetas()
        print("Creadas:" if creadas else "Ya existían todas las carpetas.")
        for d in creadas:
            print(f"  {d}")
    previo = mf.leer(settings.manifiesto_path)
    if a.verificar:
        if previo is None:
            print(f"No hay manifiesto válido en {settings.manifiesto_path}. Escríbalo primero con --escribir.")
            return 1
        avisos = mf.verificar(settings.real_dir, settings.catalog_dir, previo)
        print("\n".join(f"  ! {x}" for x in avisos) if avisos else "El disco coincide con el manifiesto.")
        return 1 if avisos else 0
    m = mf.construir(settings.real_dir, settings.catalog_dir, settings.municipio, previo)
    problemas = informe(m)
    if a.escribir:
        mf.escribir(settings.manifiesto_path, m)
        print(f"Manifiesto escrito: {settings.manifiesto_path}")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
