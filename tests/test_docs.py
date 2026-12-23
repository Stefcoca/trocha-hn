"""La documentación generada debe coincidir con los YAML (no puede quedar desfasada)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


def test_docs_generados_al_dia():
    import render_docs

    for nombre, texto in render_docs.generar().items():
        actual = (ROOT / "docs" / nombre).read_text(encoding="utf-8")
        assert actual == texto.rstrip() + "\n", f"docs/{nombre} está desfasado: ejecuta python scripts/render_docs.py"


def test_preguntas_cubren_todos_los_supuestos(cfg):
    from app.norms import registry

    texto = (ROOT / "docs" / "07_PREGUNTAS_ABIERTAS.md").read_text(encoding="utf-8")
    faltan = [t["ruta"] for t in registry.trazabilidad(cfg) if f"`{t['ruta']}`" not in texto]
    assert faltan == []


def test_enlaces_internos_de_docs_existen():
    import re

    for md in list((ROOT / "docs").glob("*.md")) + [ROOT / "README.md"]:
        for destino in re.findall(r"\]\((?!https?://|#|<)([^)#]+)", md.read_text(encoding="utf-8")):
            assert (md.parent / destino).exists(), f"{md.name}: enlace roto a {destino}"
