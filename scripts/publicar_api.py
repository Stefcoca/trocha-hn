"""Puerta de publicación hacia la API local (docs/20 §6b, decisión D12: por ahora NINGÚN dato es público).

  python scripts/publicar_api.py                      # informe: qué saldría y por qué no sale cada cosa (no escribe nada)
  python scripts/publicar_api.py --escribir           # genera api/public/data/ (hoy: solo un publicado.json vacío)
  python scripts/publicar_api.py --escribir --destino otra/carpeta

Nunca despliega: no llama a wrangler ni a ningún servicio. Publicar es decisión de la autora (config/publicacion.yaml y FUENTE.json).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.adquisicion.base import ErrorAdquisicion, Municipio  # noqa: E402
from app.config import ROOT, settings  # noqa: E402
from app.publicacion.puerta import ErrorPublicacion, evaluar, publicar  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("municipio", nargs="?", help="id del municipio (por defecto, MUNICIPIO del .env)")
    ap.add_argument("--escribir", action="store_true", help="genera la carpeta de datos publicados (sin esto solo informa)")
    ap.add_argument("--destino", default=str(ROOT / "api" / "public" / "data"))
    a = ap.parse_args()
    if a.municipio:
        settings.municipio = a.municipio
    if not settings.municipio:
        print("Falta el municipio: pase su id como argumento o defina MUNICIPIO en .env.")
        return 2
    try:
        m = Municipio.actual()
        decisiones = evaluar(m)
        print(f"Municipio: {m.id}\n")
        for d in decisiones:
            print(f"  [{'SALE' if d.publicar else 'no sale'}] {d.id}")
            for x in d.motivos:
                print(f"            - {x}")
            for x in d.avisos:
                print(f"            ! {x}")
        n = sum(d.publicar for d in decisiones)
        print(f"\n{n} de {len(decisiones)} datasets pasan la puerta." + ("  (D12: por ahora ningún dato es público.)" if n == 0 else ""))
        if a.escribir:
            r = publicar(m, Path(a.destino))
            print(f"Escrito: {Path(a.destino) / 'publicado.json'} ({len(r['datasets'])} datasets). No se desplegó nada.")
    except (ErrorPublicacion, ErrorAdquisicion) as e:
        print(f"ERROR: {e}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
