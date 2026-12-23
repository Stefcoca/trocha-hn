"""Flujo de campo (QField): listas desde config y validación de lo que vuelve del celular."""
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from app.data import campo  # noqa: E402


def ins(**kw):
    base = {"inspeccion_id": "INS-20261203-LEP-001-00000", "carretera_id": "LEP-001", "km_ini": 0.0, "km_fin": 0.5, "fecha": "2026-12-03",
            "superficie": "no_pavimentada", "metodo": "visual", "espesor_grava_cm": None, "alcantarillas_requeridas": None}
    return pd.DataFrame([{**base, **kw}])


def dan(**kw):
    base = {"inspeccion_id": "INS-20261203-LEP-001-00000", "tipo": "bache", "severidad": "media", "extension_pct": 12.0}
    return pd.DataFrame([{**base, **kw}])


def test_listas_salen_de_config(cfg):
    lst = campo.listas(cfg)
    assert set(lst["severidades"]) == {"baja", "media", "alta"}                      # sin las claves estado/fuente/nota
    assert "erosion" in lst["tipos_danos"]["no_pavimentada"] and "erosion" not in lst["tipos_danos"]["pavimentada"]
    assert lst["condiciones"] == cfg["evidencia"]["registro"]["condiciones_validas"]


def test_caso_correcto_produce_las_columnas_de_la_app(cfg):
    r = campo.convertir(ins(), dan(), cfg)
    assert r["errores"] == []
    assert list(r["inspecciones"].columns) == campo.COLS_INSPECCIONES
    assert list(r["danos"].columns) == campo.COLS_DANOS
    assert r["inspecciones"].loc[0, "fecha"] == "2026-12-03"


def test_fecha_con_hora_se_normaliza(cfg):
    r = campo.convertir(ins(fecha="2026-12-03T14:30:00"), dan(), cfg)
    assert r["inspecciones"].loc[0, "fecha"] == "2026-12-03"


@pytest.mark.parametrize("ins_kw,dan_kw,fragmento", [
    ({"km_ini": 0.5, "km_fin": 0.5}, {}, "km_ini < km_fin"),                           # borde: rango vacío
    ({"superficie": "tierra"}, {}, "superficie"),
    ({"metodo": "ojo"}, {}, "metodo"),
    ({"fecha": "no es fecha"}, {}, "fecha"),
    ({"inspeccion_id": None}, {}, "sin inspeccion_id"),
    ({}, {"tipo": "grieta_longitudinal"}, "no existe para superficie no_pavimentada"),  # tipo de otra superficie
    ({}, {"severidad": "grave"}, "severidad"),
    ({}, {"extension_pct": 100.1}, "entre 0 y 100"),
    ({}, {"extension_pct": -1}, "entre 0 y 100"),
    ({}, {"inspeccion_id": "OTRA"}, "huérfano"),
])
def test_errores_no_se_corrigen_ni_escriben(cfg, ins_kw, dan_kw, fragmento):
    r = campo.convertir(ins(**ins_kw), dan(**dan_kw), cfg)
    assert any(fragmento in e for e in r["errores"]), r["errores"]
    assert r["inspecciones"].empty and r["danos"].empty


def test_extension_en_los_bordes_es_valida(cfg):
    for ext in (0, 100):
        assert campo.convertir(ins(), dan(extension_pct=ext), cfg)["errores"] == []


def test_inspeccion_repetida(cfg):
    dobles = pd.concat([ins(), ins()], ignore_index=True)
    r = campo.convertir(dobles, dan(), cfg)
    assert any("repetido" in e for e in r["errores"])


def test_inspeccion_sin_danos_es_aviso_no_error(cfg):
    r = campo.convertir(ins(), dan().iloc[0:0], cfg)
    assert r["errores"] == [] and r["avisos"] and len(r["inspecciones"]) == 1


def test_falta_columna(cfg):
    r = campo.convertir(ins().drop(columns="metodo"), dan(), cfg)
    assert any("falta la columna" in e for e in r["errores"])


def test_script_importar_de_punta_a_punta(tmp_path, monkeypatch):
    import pyogrio
    import campo_importar

    gpkg = tmp_path / "campo.gpkg"
    g = gpd.GeoDataFrame(ins().assign(tramo_id="LEP-001-00000", observacion="x"), geometry=[Point(-87.0, 14.0)], crs="EPSG:4326")
    pyogrio.write_dataframe(g, gpkg, layer="inspecciones", driver="GPKG")
    pyogrio.write_dataframe(dan().assign(foto=None), gpkg, layer="danos", driver="GPKG", append=True)
    m = gpd.GeoDataFrame({"carretera_id": ["LEP-001"], "km": [0.2], "fecha": ["2026-12-03"], "medicion": ["alcantarilla"], "valor": [2.0],
                          "unidad": ["unidades"]}, geometry=[Point(-87.0, 14.0)], crs="EPSG:4326")
    pyogrio.write_dataframe(m, gpkg, layer="mediciones", driver="GPKG", append=True)
    salida = tmp_path / "out"
    assert campo_importar.main([str(gpkg), "--salida", str(salida)]) == 0
    assert list(pd.read_csv(salida / "inspecciones.csv").columns) == campo.COLS_INSPECCIONES
    assert list(pd.read_csv(salida / "danos.csv").columns) == campo.COLS_DANOS
    assert list(pd.read_csv(salida / "mediciones_campo.csv").columns) == campo_importar.COLS_MEDICIONES
    assert {"lat", "lon", "tramo_id"} <= set(pd.read_csv(salida / "inspecciones_extra.csv").columns)

    # con un daño inválido no se escribe nada y devuelve 1
    pyogrio.write_dataframe(dan(severidad="grave"), gpkg, layer="danos", driver="GPKG")
    salida2 = tmp_path / "out2"
    assert campo_importar.main([str(gpkg), "--salida", str(salida2)]) == 1
    assert not salida2.exists()
