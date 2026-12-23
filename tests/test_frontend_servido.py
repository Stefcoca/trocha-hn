"""El back sirve la interfaz (frontend/dist). Sin build no se rompe: «/» explica cómo construirla y la API sigue funcionando."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import montar_web


def _sitio(tmp_path, con_index: bool):
    dist = tmp_path / "dist"
    dist.mkdir()
    if con_index:
        (dist / "index.html").write_text("NUEVA", encoding="utf-8")
    aplicacion = FastAPI()
    quedo = montar_web(aplicacion, dist)
    return TestClient(aplicacion), quedo


def test_con_build_la_interfaz_va_en_la_raiz(tmp_path):
    cliente, quedo = _sitio(tmp_path, con_index=True)
    assert quedo == "frontend"
    assert cliente.get("/").text == "NUEVA"


def test_sin_build_la_raiz_explica_como_construir_la_interfaz(tmp_path):
    cliente, quedo = _sitio(tmp_path, con_index=False)
    assert quedo == "sin_construir"
    r = cliente.get("/")
    assert r.status_code == 200 and "npm run build" in r.text and "Activos viales" in r.text


def test_una_carpeta_dist_que_no_existe_tampoco_rompe_el_arranque(tmp_path):
    aplicacion = FastAPI()
    assert montar_web(aplicacion, tmp_path / "no_existe") == "sin_construir"
    assert TestClient(aplicacion).get("/").status_code == 200
