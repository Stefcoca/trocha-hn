"""Discrepancia de pendiente por tramo entre GEM-15 DTM y GLO-30 → «revisar en campo» (app/terrain/discrepancia.py)."""
import math
from pathlib import Path

import numpy as np
import pytest

rasterio = pytest.importorskip("rasterio")
from rasterio.transform import from_origin  # noqa: E402

from app.config import settings  # noqa: E402
from app.terrain import discrepancia as d  # noqa: E402
from app.terrain import perfil as p  # noqa: E402

PENDIENTE_LAT = 20000.0     # m de elevación por grado de latitud: ~18 % hacia el norte (1° ≈ 111 320 m); un tramo este-oeste queda casi plano


def raster(ruta, valor_fn, lon0=-88.2, lat0=14.4, paso=0.0004, ancho=900, alto=700, nodata=-9999.0):
    lons = lon0 + (np.arange(ancho) + 0.5) * paso
    lats = lat0 - (np.arange(alto) + 0.5) * paso
    z = (valor_fn(lons[None, :], lats[:, None]) * np.ones((alto, ancho))).astype("float32")
    with rasterio.open(ruta, "w", driver="GTiff", height=alto, width=ancho, count=1, dtype="float32", crs="EPSG:4326", nodata=nodata, transform=from_origin(lon0, lat0, paso, paso)) as dst:
        dst.write(z, 1)
    return Path(ruta)


def plano(lon, lat):
    return 900 + PENDIENTE_LAT * (lat - 14.1)


@pytest.fixture(scope="module")
def cfg_d(cfg):
    return cfg["terreno"]["discrepancia"]


def test_la_configuracion_declara_estado_fuente_y_que_no_dice_cual_modelo_acierta(cfg_d):
    assert cfg_d["estado"] == "supuesto" and cfg_d["fuente"] is None
    assert cfg_d["tolerancia_pp"] == 3 and cfg_d["paso_m"] > 0 and cfg_d["ventana_m"] >= cfg_d["paso_m"]
    assert "NO dice cuál modelo acierta" in cfg_d["nota"]


def test_dos_modelos_iguales_no_marcan_ningun_tramo(tmp_path, resultado, cfg_d):
    a = raster(tmp_path / "a.tif", plano)
    b = raster(tmp_path / "b.tif", plano)
    filas = d.comparar_tramos(resultado.tramos, a, b, cfg_d)
    assert len(filas) == len(resultado.tramos)
    medidos = [f for f in filas if f["medido"]]
    assert medidos, "la maqueta debe quedar dentro del raster de prueba"
    assert all(f["discrep_pp"] == pytest.approx(0, abs=1e-9) and f["revisar_en_campo"] is False for f in medidos)


def test_un_modelo_con_el_doble_de_relieve_discrepa_exactamente_la_pendiente_del_otro(tmp_path, resultado, cfg_d):
    """Si B = 900 + 2·(A − 900), la pendiente de B es el doble en cada ventana, así que |B − A| = |A| y la discrepancia media es la pendiente media de A."""
    a = raster(tmp_path / "a.tif", plano)
    b = raster(tmp_path / "b.tif", lambda lon, lat: 900 + 2 * (plano(lon, lat) - 900))
    filas = [f for f in d.comparar_tramos(resultado.tramos, a, b, cfg_d) if f["medido"]]
    for f in filas:
        assert f["pend_b_pct"] == pytest.approx(2 * f["pend_a_pct"], rel=1e-6, abs=1e-9)
        assert f["discrep_pp"] == pytest.approx(f["pend_a_pct"], rel=1e-6, abs=1e-9)
        assert f["revisar_en_campo"] == (f["discrep_pp"] > cfg_d["tolerancia_pp"])        # el límite es estricto: justo en la tolerancia no se marca
    assert any(f["revisar_en_campo"] for f in filas) and any(not f["revisar_en_campo"] for f in filas)   # hay tramos empinados y tramos casi planos


def test_la_tolerancia_sale_de_la_configuracion_y_el_borde_no_se_marca(tmp_path, resultado, cfg_d):
    a = raster(tmp_path / "a.tif", plano)
    b = raster(tmp_path / "b.tif", lambda lon, lat: 900 + 2 * (plano(lon, lat) - 900))
    base = [f for f in d.comparar_tramos(resultado.tramos, a, b, cfg_d) if f["medido"]]
    valor = base[0]["discrep_pp"]
    justo = d.comparar_tramos(resultado.tramos, a, b, {**cfg_d, "tolerancia_pp": valor})
    assert next(f for f in justo if f["tramo_id"] == base[0]["tramo_id"])["revisar_en_campo"] is False
    menos = d.comparar_tramos(resultado.tramos, a, b, {**cfg_d, "tolerancia_pp": valor - 1e-6})
    assert next(f for f in menos if f["tramo_id"] == base[0]["tramo_id"])["revisar_en_campo"] is True
    todos = d.comparar_tramos(resultado.tramos, a, b, {**cfg_d, "tolerancia_pp": 1e9})
    assert not any(f["revisar_en_campo"] for f in todos if f["medido"])


def test_donde_un_modelo_no_cubre_el_tramo_queda_sin_dato_no_medido_a_medias(tmp_path, resultado, cfg_d):
    a = raster(tmp_path / "a.tif", plano)
    b = raster(tmp_path / "b.tif", plano, lon0=-88.2, ancho=100)                         # cubre solo una franja al oeste
    filas = d.comparar_tramos(resultado.tramos, a, b, cfg_d)
    sin = [f for f in filas if not f["medido"]]
    assert sin and all(f["revisar_en_campo"] is None and f["discrep_pp"] is None and "no cubre" in f["motivo"] for f in sin)
    assert all(f["revisar_en_campo"] is not None for f in filas if f["medido"] and not f["muy_corto"])


def test_un_tramo_mas_corto_que_la_ventana_se_mide_de_punta_a_punta(tmp_path, resultado, cfg_d):
    a = raster(tmp_path / "a.tif", plano)
    b = raster(tmp_path / "b.tif", lambda lon, lat: 900 + 2 * (plano(lon, lat) - 900))
    cortos = [f for f in d.comparar_tramos(resultado.tramos, a, b, cfg_d) if f["medido"] and f["longitud_m"] < cfg_d["ventana_m"]]
    for f in cortos:
        assert math.isfinite(f["discrep_pp"]) and f["discrep_pp"] == pytest.approx(f["pend_a_pct"], rel=1e-6, abs=1e-9)


def test_un_tramo_muy_corto_se_mide_pero_no_se_marca(tmp_path, resultado, cfg_d):
    """La maqueta no tiene tramos de menos de 50 m: se acorta uno a 20 m. Con relieve doble discrepa mucho, pero no se marca."""
    from shapely.ops import substring

    a = raster(tmp_path / "a.tif", plano)
    b = raster(tmp_path / "b.tif", lambda lon, lat: 900 + 2 * (plano(lon, lat) - 900))
    t = resultado.tramos.copy().to_crs(p.CRS_METRICO)
    base = next(f for f in d.comparar_tramos(resultado.tramos, a, b, cfg_d) if f["medido"] and f["discrep_pp"] > cfg_d["tolerancia_pp"] and f["longitud_m"] > 200)
    k = t.index[t.tramo_id == base["tramo_id"]][0]
    t.loc[k, "geometry"] = substring(t.loc[k, "geometry"], 0, 20)
    corto = next(f for f in d.comparar_tramos(t.to_crs(resultado.tramos.crs), a, b, cfg_d) if f["tramo_id"] == base["tramo_id"])
    assert corto["medido"] and corto["muy_corto"] and corto["revisar_en_campo"] is None and "muy corto" in corto["motivo"]
    assert corto["discrep_pp"] > cfg_d["tolerancia_pp"]                                                    # superaría la tolerancia, pero un tramo tan corto no se marca
    sin_minimo = next(f for f in d.comparar_tramos(t.to_crs(resultado.tramos.crs), a, b, {**cfg_d, "largo_minimo_m": 0}) if f["tramo_id"] == base["tramo_id"])
    assert sin_minimo["muy_corto"] is False and sin_minimo["revisar_en_campo"] is True
    assert base["muy_corto"] is False


def test_pendientes_por_ventana_es_desnivel_sobre_distancia():
    z = np.array([0.0, 1.0, 3.0, 6.0, 10.0])
    assert d.pendientes_por_ventana(z, 10.0, 2).tolist() == pytest.approx([15.0, 25.0, 35.0])


# ---------------------------------------------------------------- API
def _modelos(real, glo, dtm):
    (real / "dem").mkdir(parents=True, exist_ok=True)
    (real / "dem_gem15").mkdir(parents=True, exist_ok=True)
    raster(real / "dem" / "glo30.tif", glo)
    raster(real / "dem_gem15" / "dem_dtm.tif", dtm)


def test_la_api_dice_que_faltan_modelos_y_no_inventa(client):
    j = client.get("/api/terreno/discrepancia").json()
    assert j["disponible"] is False and "GLO-30" in j["motivo"] and "GEM-15" in j["motivo"] and j["tramos"] == [] and j["resumen"] is None
    assert j["origen"]["estado"] == "supuesto" and j["parametros"]["tolerancia_pp"] == 3


def test_la_api_con_un_solo_modelo_tampoco_compara(client):
    (settings.real_dir / "dem").mkdir(parents=True, exist_ok=True)
    raster(settings.real_dir / "dem" / "glo30.tif", plano)
    assert client.get("/api/terreno/discrepancia").json()["disponible"] is False


def test_la_api_compara_los_dos_modelos_y_filtra_los_que_hay_que_revisar(client):
    _modelos(settings.real_dir, plano, lambda lon, lat: 900 + 2 * (plano(lon, lat) - 900))
    j = client.get("/api/terreno/discrepancia").json()
    assert j["disponible"] is True and j["modelo_a"]["id"] == "dem" and j["modelo_b"]["id"] == "gem15_dtm" and "ruta" not in j["modelo_a"]
    r = j["resumen"]
    assert r["total_tramos"] == len(j["tramos"]) == r["medidos"] + r["sin_dato"] and r["revisar_en_campo"] == sum(1 for t in j["tramos"] if t["revisar_en_campo"])
    assert r["muy_cortos"] == sum(1 for t in j["tramos"] if t["muy_corto"])
    assert 0 < r["revisar_en_campo"] < r["medidos"]
    medidos = [t["discrep_pp"] for t in j["tramos"] if t["medido"]]
    assert medidos == sorted(medidos, reverse=True)                                    # los de mayor discrepancia primero
    assert "NO dice cuál" not in j["explicacion"] and "no dice cuál" in j["explicacion"]
    solo = client.get("/api/terreno/discrepancia", params={"solo_revisar": True}).json()
    assert len(solo["tramos"]) == r["revisar_en_campo"] and all(t["revisar_en_campo"] for t in solo["tramos"]) and solo["resumen"] == r
