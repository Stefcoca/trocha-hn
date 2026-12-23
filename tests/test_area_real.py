"""Área real sin maqueta (2-dic-2026): con una red vial REAL, lo que no tiene dato real queda FALTANTE; la maqueta de otro lugar no se mezcla."""
import json
import shutil

import pytest

from app import pipeline
from app.config import settings
from app.data import backends

SOLO_LA_RED = {"red_vial"}


@pytest.fixture
def area_real(datos_tmp):
    """data/ de prueba donde SOLO la red vial es real (la de la maqueta, copiada como si el usuario la hubiera cargado)."""
    destino = datos_tmp / "real" / "red_vial"
    destino.mkdir(parents=True)
    shutil.copy(datos_tmp / "sample" / "red_vial.geojson", destino / "red_vial.geojson")
    backends.reiniciar_backend()
    pipeline.invalidar()
    return datos_tmp


def test_con_red_real_nada_cae_a_maqueta(area_real):
    b = backends.get_backend()
    assert b.area_real()
    estados = {ds: b.estado(ds).estado for ds in backends.esquemas()}
    assert estados["red_vial"] == "REAL"
    assert {ds for ds, e in estados.items() if e == "MAQUETA"} == set(), estados
    assert {ds for ds, e in estados.items() if e == "REAL"} == SOLO_LA_RED


def test_sin_red_real_la_maqueta_sigue_como_siempre(datos_tmp):
    b = backends.get_backend()
    assert not b.area_real()
    assert b.estado("red_vial").estado == "MAQUETA" and b.estado("inspecciones").estado == "MAQUETA"


def test_leer_un_faltante_avisa_y_leer_o_vacio_entrega_su_esquema(area_real):
    b = backends.get_backend()
    with pytest.raises(FileNotFoundError):
        b.leer("inspecciones")
    vacia = backends.leer_o_vacio(b, "inspecciones")
    assert len(vacia) == 0 and "inspeccion_id" in vacia.columns
    puntos = backends.leer_o_vacio(b, "escuelas")
    assert len(puntos) == 0 and puntos.crs is not None and "nombre" in puntos.columns


def test_el_pipeline_corre_sin_inspecciones_ni_riesgo_inventados(area_real):
    res = pipeline.construir(backends.get_backend())
    T = res.tramos
    assert len(T) > 0
    assert T["indice_condicion"].isna().all()                     # sin inspección real no hay índice
    assert T["tratamiento"].isna().all()                          # ni tratamiento
    assert (T["escuelas"] == 0).all() and (T["poblacion_directa"] == 0).all()
    assert not any(e.estado == "MAQUETA" for e in res.estados.values())


def test_no_hay_proyectos_de_maqueta_con_red_real(area_real):
    b = backends.get_backend()
    assert b.leer_proyectos() == []
    real = area_real / "real" / "proyectos"
    real.mkdir()
    (real / "proyectos.json").write_text(json.dumps({"proyectos": [{"id": "P-001", "nombre": "Real", "carretera_id": "RM05", "km_ini": 0, "km_fin": 1}]}), encoding="utf-8")
    assert [p["id"] for p in b.leer_proyectos()] == ["P-001"]


def test_la_api_responde_con_red_real(area_real):
    from fastapi.testclient import TestClient

    from app.main import app

    c = TestClient(app)
    meta = c.get("/api/meta").json()
    assert meta["es_maqueta"] is False and meta["datasets_maqueta"] == []
    assert meta["datasets_reales"] == ["red_vial"]
    assert {"inspecciones", "danos", "clima_grilla"} <= set(meta["datasets_faltantes"])     # lo que falta se dice, no se oculta
    assert c.get("/api/capas/escuelas").json()["features"] == []
    assert c.get("/api/tramos").status_code == 200
    v = c.get("/api/vulnerabilidad")
    assert v.status_code == 404 and "indicadores" in v.json()["detail"].lower()


def test_sin_ninguna_inspeccion_la_priorizacion_y_la_vista_responden_vacias_no_fallan(area_real):
    """Red real sin inspecciones: no hay candidatos que financiar. Es «sin dato», no un error."""
    from fastapi.testclient import TestClient

    from app.main import app

    c = TestClient(app)
    r = c.get("/api/priorizacion")
    assert r.status_code == 200
    assert r.json()["resumen"]["candidatos"] == 0 and r.json()["resumen"]["financiados"] == 0 and len(r.json()["sin_inspeccion"]) > 0
    for pid in [p["id"] for p in c.get("/api/proyectos").json()["proyectos"]]:
        assert c.get(f"/api/proyectos/{pid}/vista").status_code in (200, 404)
