"""Empaqueta el código de ml/ en un zip para subirlo a Drive (el repositorio es privado: Colab no lo puede clonar).

  python -m ml.empaquetar salida/ml.zip

Incluye solo el código (*.py, classes.yaml, requirements-ml.txt). Nunca datos, corridas ni pesos.
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
INCLUIR = ("*.py", "classes.yaml", "requirements-ml.txt")
EXCLUIR_CARPETAS = {"datos", "datasets", "runs", "__pycache__", "colab"}


def archivos() -> list[Path]:
    salida = []
    for patron in INCLUIR:
        for f in sorted(RAIZ.glob(patron)):
            if f.is_file() and f.suffix != ".pt" and not (set(f.relative_to(RAIZ).parts[:-1]) & EXCLUIR_CARPETAS):
                salida.append(f)
    return salida


def empaquetar(destino: Path) -> list[str]:
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    nombres = []
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for f in archivos():
            z.write(f, f"ml/{f.name}")
            nombres.append(f"ml/{f.name}")
    return nombres


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print("\n".join(empaquetar(Path(sys.argv[1]))))
