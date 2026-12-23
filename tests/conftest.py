import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import cargar_config, settings  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def entorno_de_pruebas(tmp_path_factory):
    """Las pruebas NO dependen de lo que haya en data/real ni de la cabecera de config/general.yaml (que es la del lugar real en uso).
    Entorno aislado: maqueta + catálogo, sin datos reales, y la cabecera ficticia con la que se hizo la maqueta."""
    base = tmp_path_factory.mktemp("entorno")
    for sub in ("sample", "catalog"):
        shutil.copytree(ROOT / "data" / sub, base / "data" / sub)
    (base / "data" / "real").mkdir()
    shutil.copytree(ROOT / "config", base / "config")
    general = base / "config" / "general.yaml"
    texto = general.read_text(encoding="utf-8")
    inicio = texto.index("  origen:")
    fin = texto.index("  estado:", inicio)
    origen_demo = "  origen:" + chr(10) + '    nombre: "Cabecera Demo (ficticia)"' + chr(10) + "    lon: -88.0200" + chr(10) + "    lat: 14.1800" + chr(10)
    general.write_text(texto[:inicio] + origen_demo + texto[fin:], encoding="utf-8")
    mp = pytest.MonkeyPatch()
    mp.setattr(settings, "data_dir", base / "data")
    mp.setattr(settings, "config_dir", base / "config")
    mp.setattr(settings, "datos_dir", None)   # nunca leer la carpeta externa de datos reales del autor (DATOS_DIR en .env)
    mp.setattr(settings, "municipio", "")
    yield
    mp.undo()


@pytest.fixture(scope="session")
def cfg():
    return cargar_config()


@pytest.fixture(scope="session")
def resultado():
    """Pipeline completo sobre la maqueta (data/sample), ignorando lo que haya en data/real."""
    from app.data.backends import LocalBackend
    from app.pipeline import construir

    return construir(LocalBackend(real_dir=ROOT / "tests" / "_sin_datos_reales", local_dir=ROOT / "tests" / "_sin_datos_reales" / "local"))


@pytest.fixture
def datos_tmp(tmp_path, monkeypatch):
    """Copia aislada de data/ (sample + catalog) para probar reemplazo por datos reales y escritura de estado."""
    from app import pipeline
    from app.data import backends

    for sub in ("sample", "catalog"):
        shutil.copytree(ROOT / "data" / sub, tmp_path / sub)
    (tmp_path / "real").mkdir()
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "datos_dir", None)
    monkeypatch.setattr(settings, "municipio", "")
    monkeypatch.setattr(settings, "data_backend", "local")
    backends.reiniciar_backend()
    pipeline.invalidar()
    yield tmp_path
    backends.reiniciar_backend()
    pipeline.invalidar()


@pytest.fixture
def client(datos_tmp):
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)
