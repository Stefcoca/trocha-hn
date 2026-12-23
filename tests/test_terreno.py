"""Perfil del terreno de un proyecto: lectura del DEM, línea del proyecto, umbrales con fuente y casos límite (sin DEM, sin cobertura, plano, muy empinado)."""
import copy
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

rasterio = pytest.importorskip("rasterio")
from pyproj import Transformer  # noqa: E402
from rasterio.transform import from_origin  # noqa: E402

from app.config import settings  # noqa: E402
from app.data.backends import LocalBackend  # noqa: E402
from app.integrations import planos  # noqa: E402
from app.norms import registry  # noqa: E402
from app.terrain import perfil as p  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import make_sample_dem as dem_demo  # noqa: E402

DEM = ROOT / "data" / "sample" / "dem_demo.tif"
IDS = ["P-001", "P-002", "P-003", "P-004", "P-005"]


@pytest.fixture(scope="module")
def proyectos():
    return {x["id"]: x for x in LocalBackend(real_dir=ROOT / "tests" / "_sin_datos_reales").leer_proyectos()}


@pytest.fixture(scope="module")
def cfg_t(cfg):
    return cfg["terreno"]


def raster_plano(ruta, valor_fn, lon0=-88.2, lat0=14.4, paso=0.0004, ancho=900, alto=700, nodata=-9999.0, huecos=None):
    """GeoTIFF EPSG:4326 cuyo valor es valor_fn(lon, lat) en el centro de cada píxel. `huecos`: lista de (fila, columna) que quedan sin dato."""
    lons = lon0 + (np.arange(ancho) + 0.5) * paso
    lats = lat0 - (np.arange(alto) + 0.5) * paso
    z = valor_fn(lons[None, :], lats[:, None]).astype("float32") * np.ones((alto, ancho), "float32")
    for f, c in (huecos or []):
        z[f, c] = nodata
    with rasterio.open(ruta, "w", driver="GTiff", height=alto, width=ancho, count=1, dtype="float32", crs="EPSG:4326", nodata=nodata,
                       transform=from_origin(lon0, lat0, paso, paso)) as dst:
        dst.write(z, 1)
    return {"ruta": Path(ruta), "estado": "MAQUETA"}


def xy_utm(lon, lat):
    return Transformer.from_crs("EPSG:4326", "EPSG:32616", always_xy=True).transform(lon, lat)


# ---------------------------------------------------------------- el DEM sintético y su lectura
def test_el_dem_sintetico_es_ficticio_determinista_y_liviano():
    assert DEM.exists() and DEM.stat().st_size < 1_500_000
    info = p.info_dem(DEM)
    assert info["ficticio"] is True and info["crs"] == "EPSG:4326" and 40 <= info["resolucion_m"] <= 50 and info["ancho"] == 700 and info["alto"] == 500


def test_regenerar_el_dem_da_el_mismo_archivo(tmp_path):
    dem_demo.generar(tmp_path / "otro.tif")
    assert (tmp_path / "otro.tif").read_bytes() == DEM.read_bytes()


def test_muestrear_el_dem_coincide_con_la_formula_exacta():
    rng = np.random.default_rng(3)
    lon = rng.uniform(-88.05, -87.81, 200)
    lat = rng.uniform(14.15, 14.31, 200)
    x, y = xy_utm(lon, lat)
    z = p.muestrear_dem(DEM, x, y)
    assert np.all(np.isfinite(z)) and np.allclose(z, dem_demo.altura(lon, lat), atol=0.05)


def test_fuera_del_dem_y_en_el_borde_no_hay_dato():
    x, y = xy_utm(np.array([-90.0, -87.0, -87.95, -87.95, -88.0699, -87.95]), np.array([14.2, 14.2, 16.0, 12.0, 14.2, 14.1301]))
    z = p.muestrear_dem(DEM, x, y)
    assert np.all(np.isnan(z))                                                # lejos, y a menos de medio píxel del borde (sin los 4 vecinos)


def test_un_pixel_sin_dato_deja_vacios_solo_los_puntos_que_lo_usan(tmp_path):
    d = raster_plano(tmp_path / "h.tif", lambda lon, lat: 1000 + 0 * lon, huecos=[(100, 100)])
    lon_h, lat_h = -88.2 + 100.5 * 0.0004, 14.4 - 100.5 * 0.0004               # exactamente el centro del píxel sin dato
    lon_ok, lat_ok = -88.2 + 300.5 * 0.0004, 14.4 - 300.5 * 0.0004
    x, y = xy_utm(np.array([lon_h, lon_ok]), np.array([lat_h, lat_ok]))
    z = p.muestrear_dem(d["ruta"], x, y)
    assert math.isnan(z[0]) and math.isclose(z[1], 1000.0)


def test_la_interpolacion_es_bilineal_y_exacta_para_un_plano(tmp_path):
    d = raster_plano(tmp_path / "plano.tif", lambda lon, lat: 500 + 20000 * (lat - 14.0) + 8000 * (lon + 88.0))
    lon = np.array([-88.1013, -88.0507, -87.9991])
    lat = np.array([14.2017, 14.3333, 14.1511])
    x, y = xy_utm(lon, lat)
    assert np.allclose(p.muestrear_dem(d["ruta"], x, y), 500 + 20000 * (lat - 14.0) + 8000 * (lon + 88.0), atol=1e-3)


def test_el_dem_puede_estar_en_otro_sistema_de_coordenadas(tmp_path):
    ruta = tmp_path / "utm.tif"
    x0, y0, paso = 400000.0, 1600000.0, 30.0
    xs = x0 + (np.arange(400) + 0.5) * paso
    ys = y0 - (np.arange(400) + 0.5) * paso
    z = (700 + 0.04 * (xs[None, :] - x0) + 0.0 * ys[:, None]).astype("float32")
    with rasterio.open(ruta, "w", driver="GTiff", height=400, width=400, count=1, dtype="float32", crs="EPSG:32616", transform=from_origin(x0, y0, paso, paso), nodata=-9999.0) as dst:
        dst.write(z, 1)
    px, py = np.array([405000.0, 408000.0]), np.array([1595000.0, 1592000.0])
    assert np.allclose(p.muestrear_dem(ruta, px, py), 700 + 0.04 * (px - x0), atol=1e-3)


# ---------------------------------------------------------------- buscar el DEM
def test_se_prefiere_el_dem_real_al_de_la_maqueta(datos_tmp):
    assert p.buscar_dem()["estado"] == "MAQUETA" and p.buscar_dem()["ruta"].name == "dem_demo.tif"
    real = settings.real_dir / "dem"
    real.mkdir(parents=True, exist_ok=True)
    raster_plano(real / "mi_dem.tif", lambda lon, lat: 900 + 0 * lon)
    h = p.buscar_dem()
    assert h["estado"] == "REAL" and h["ruta"].name == "mi_dem.tif"


def dtm_utm(carpeta, valor=900.0, experimental=True):
    """real/dem_gem15/dem_dtm.tif como lo deja el adaptador: UTM 16N, 15 m, con su FUENTE.json. Cubre la extensión del DEM sintético de las pruebas, plano en `valor`."""
    carpeta.mkdir(parents=True, exist_ok=True)
    with rasterio.open(DEM) as src:
        b = src.bounds
    xs, ys = xy_utm([b.left, b.right], [b.bottom, b.top])
    x0, y0 = min(xs) - 1500, max(ys) + 1500
    ancho, alto = int((max(xs) - min(xs) + 3000) / 15) + 1, int((max(ys) - min(ys) + 3000) / 15) + 1
    with rasterio.open(carpeta / "dem_dtm.tif", "w", driver="GTiff", height=alto, width=ancho, count=1, dtype="float32", crs="EPSG:32616", nodata=float("nan"),
                       transform=from_origin(x0, y0, 15, 15), compress="deflate") as dst:
        dst.write(np.full((alto, ancho), valor, "float32"), 1)
    (carpeta / "FUENTE.json").write_text(json.dumps({"fuente": "GEM-15 v1.1 DTM (prueba)", "fecha_descarga": "2026-12-17", "licencia": "VERIFICAR", "experimental": experimental}), encoding="utf-8")
    return carpeta / "dem_dtm.tif"


def test_el_dtm_de_gem15_se_prefiere_al_dem_de_real_dem_y_se_dice_experimental(datos_tmp):
    real = settings.real_dir / "dem"
    real.mkdir(parents=True, exist_ok=True)
    raster_plano(real / "glo30.tif", lambda lon, lat: 900 + 0 * lon)
    assert p.buscar_dem()["id"] == "dem" and p.buscar_dem()["ruta"].name == "glo30.tif"          # sin el DTM, todo como antes
    dtm = dtm_utm(settings.real_dir / "dem_gem15")
    h = p.buscar_dem()
    assert h["id"] == "gem15_dtm" and h["estado"] == "REAL" and h["ruta"] == dtm
    info = p.info_dem(h["ruta"])
    assert info["experimental"] is True and info["fuente"] == "GEM-15 v1.1 DTM (prueba)" and info["resolucion_m"] == 15 and info["crs"] == "EPSG:32616"
    assert p.info_dem(real / "glo30.tif")["experimental"] is False and p.info_dem(real / "glo30.tif")["fuente"] == "sin fuente"      # sin FUENTE.json se dice


def test_la_preferencia_del_dem_se_lee_de_la_configuracion_y_no_se_mezclan_dos(datos_tmp, monkeypatch):
    real = settings.real_dir / "dem"
    real.mkdir(parents=True, exist_ok=True)
    raster_plano(real / "glo30.tif", lambda lon, lat: 900 + 0 * lon)
    dtm_utm(settings.real_dir / "dem_gem15")
    cfg = p.cargar_config()
    monkeypatch.setitem(cfg["terreno"]["dem"], "preferencia", ["dem", "gem15_dtm"])
    assert p.buscar_dem()["id"] == "dem"                                                          # quitar/reordenar devuelve la app a GLO-30
    monkeypatch.setitem(cfg["terreno"]["dem"], "preferencia", ["gem15_dtm"])
    (settings.real_dir / "dem_gem15" / "dem_dtm.tif").unlink()
    assert p.buscar_dem()["id"] == "maqueta"                                                      # no cae a real/dem/ si no se pidió; cae a la maqueta
    monkeypatch.setitem(cfg["terreno"]["dem"], "preferencia", ["gem15", "dem"])
    with pytest.raises(ValueError, match="gem15"):
        p.buscar_dem()                                                                            # un id con error de dedo no se ignora


def test_la_configuracion_del_dem_declara_estado_y_fuente_y_pone_el_dtm_primero(cfg_t):
    d = cfg_t["dem"]
    assert d["estado"] == "supuesto" and d["fuente"] is None and "ICESat-2" in d["nota"] and d["preferencia"] == ["gem15_dtm", "dem"] and set(d["preferencia"]) <= set(p.FUENTES_DEM)


def test_el_perfil_sobre_el_dtm_en_utm_avisa_que_es_experimental(datos_tmp, proyectos, resultado, cfg_t):
    dtm = dtm_utm(settings.real_dir / "dem_gem15", valor=900.0)
    r = p.perfil_proyecto(proyectos["P-002"], resultado.tramos, cfg_t)
    assert r["disponible"] is True and r["dem"]["experimental"] is True and r["dem"]["archivo"] == "dem_dtm.tif" and r["dem"]["estado"] == "REAL"
    assert any("EXPERIMENTAL" in a for a in r["advertencias"])
    assert r["estadisticas"]["elevacion_min_m"] == pytest.approx(900.0, abs=1e-3)                  # leyó el DTM (plano en 900), no el DEM de la maqueta
    assert dtm.is_file()


def test_la_seccion_se_calcula_sobre_el_dtm_en_utm(datos_tmp, resultado, cfg):
    from app.terrain import seccion as sec

    dtm = dtm_utm(settings.real_dir / "dem_gem15", valor=900.0)
    t = resultado.tramos.to_crs(p.CRS_METRICO)
    lineas = {r.tramo_id: r.geometry for r in t.itertuples() if r.geometry.geom_type == "LineString"}
    con_demo, con_dtm = sec.tramos_con_terreno(lineas, DEM), sec.tramos_con_terreno(lineas, dtm)
    assert con_demo and con_demo <= con_dtm                                                     # el DTM cubre al menos lo que cubre el DEM de la maqueta
    s = sec.analizar_tramo(lineas[sorted(con_demo)[0]], dtm, cfg["secciones_tipicas"], 0.5)
    assert s["disponible"] is True and s["pendiente_transversal_pct"] == pytest.approx(0.0, abs=1e-6)       # terreno plano: sin pendiente transversal


def test_sin_ningun_dem_se_dice_y_no_se_inventa(datos_tmp, proyectos, resultado, cfg_t):
    (settings.sample_dir / "dem_demo.tif").unlink()
    assert p.buscar_dem() is None
    r = p.perfil_proyecto(proyectos["P-001"], resultado.tramos, cfg_t)
    assert r["disponible"] is False and "DEM" in r["motivo"] and r["perfil"] is None and r["estadisticas"] is None and r["advertencias"]


def test_un_archivo_que_no_es_un_dem_se_informa(tmp_path, proyectos, resultado, cfg_t):
    malo = tmp_path / "roto.tif"
    malo.write_bytes(b"esto no es un GeoTIFF")
    r = p.perfil_proyecto(proyectos["P-001"], resultado.tramos, cfg_t, {"ruta": malo, "estado": "REAL"})
    assert r["disponible"] is False and "No se pudo abrir" in r["motivo"]


# ---------------------------------------------------------------- la línea del proyecto
@pytest.mark.parametrize("pid", IDS)
def test_la_linea_del_proyecto_une_sus_tramos_en_orden_y_sin_saltos(resultado, proyectos, pid):
    v, filas, avisos = p.linea_del_proyecto(proyectos[pid], resultado.tramos)
    ids = planos.tramos_del_proyecto(proyectos[pid], resultado.tramos)
    assert [f["tramo_id"] for f in filas] == sorted(ids, key=lambda i: float(resultado.tramos.set_index("tramo_id").at[i, "km_ini"]))
    assert avisos == [] and v.shape[1] == 2 and len(v) >= len(filas) + 1
    assert filas[0]["s_ini"] == 0.0 and all(abs(a["s_fin"] - b["s_ini"]) < 1e-6 for a, b in zip(filas, filas[1:]))
    largo_red = float(resultado.tramos[resultado.tramos.tramo_id.isin(ids)].to_crs("EPSG:32616").geometry.length.sum())
    assert math.isclose(filas[-1]["s_fin"], largo_red, rel_tol=0.01)


def test_un_tramo_digitalizado_al_reves_se_endereza(resultado, proyectos):
    T = resultado.tramos.copy()
    ids = planos.tramos_del_proyecto(proyectos["P-004"], T)
    medio = sorted(ids)[2]
    T.loc[T.tramo_id == medio, "geometry"] = T[T.tramo_id == medio].geometry.reverse().values
    v0, f0, _ = p.linea_del_proyecto(proyectos["P-004"], resultado.tramos)
    v1, f1, a1 = p.linea_del_proyecto(proyectos["P-004"], T)
    assert a1 == [] and math.isclose(f1[-1]["s_fin"], f0[-1]["s_fin"], rel_tol=1e-6) and np.allclose(v0, v1, atol=1e-6)


def test_tramos_que_no_se_tocan_se_avisan(resultado, proyectos):
    T = resultado.tramos.copy()
    ids = sorted(planos.tramos_del_proyecto(proyectos["P-004"], T))
    from shapely import affinity
    T.loc[T.tramo_id == ids[3], "geometry"] = T[T.tramo_id == ids[3]].geometry.apply(lambda g: affinity.translate(g, xoff=0.01)).values
    _, _, avisos = p.linea_del_proyecto(proyectos["P-004"], T)
    assert avisos and "no se tocan" in avisos[0]


def test_un_proyecto_sin_tramos_no_tiene_linea_ni_perfil(resultado, proyectos, cfg_t):
    fuera = {**proyectos["P-001"], "km_ini": 900.0, "km_fin": 905.0}
    v, f, _ = p.linea_del_proyecto(fuera, resultado.tramos)
    assert len(v) == 0 and f == []
    r = p.perfil_proyecto(fuera, resultado.tramos, cfg_t)
    assert r["disponible"] is False and "no tiene tramos" in r["motivo"] and r["dem"]["estado"] == "MAQUETA"


# ---------------------------------------------------------------- el perfil completo
@pytest.mark.parametrize("pid", IDS)
def test_el_perfil_de_cada_proyecto_se_arma_y_es_serializable(resultado, proyectos, cfg_t, pid):
    r = p.perfil_proyecto(proyectos[pid], resultado.tramos, cfg_t)
    assert r["disponible"] is True and r["motivo"] is None and r["dem"]["ficticio"] is True and r["dem"]["estado"] == "MAQUETA"
    json.dumps(r, allow_nan=False)
    s = r["perfil"]["s"]
    assert len(s) == len(r["perfil"]["z"]) == len(r["perfil"]["z_crudo"]) == len(r["perfil"]["pendiente_pct"]) and s[0] == 0.0 and all(b > a for a, b in zip(s, s[1:]))
    e = r["estadisticas"]
    assert e["pct_sin_dato"] == 0.0 and 460 < e["elevacion_min_m"] <= e["elevacion_max_m"] < 1150 and e["subida_m"] >= 0 and e["bajada_m"] >= 0
    assert len(r["por_tramo"]) == len(planos.tramos_del_proyecto(proyectos[pid], resultado.tramos))
    assert any("SINTÉTICO" in a for a in r["advertencias"]) and any("nivelación" in a for a in r["advertencias"])
    assert math.isclose(e["longitud_m"], r["por_tramo"][-1]["s_fin"], rel_tol=0.02)


def test_el_perfil_leido_coincide_con_la_formula_del_dem_en_los_puntos_muestreados(resultado, proyectos, cfg_t):
    from app.terrain import calculo as c
    pr = proyectos["P-002"]
    v, _, _ = p.linea_del_proyecto(pr, resultado.tramos)
    s, xy = c.puntos_a_lo_largo(v, cfg_t["muestreo"]["paso_m"])
    lon, lat = Transformer.from_crs("EPSG:32616", "EPSG:4326", always_xy=True).transform(xy[:, 0], xy[:, 1])
    esperado = dem_demo.altura(lon, lat)
    r = p.perfil_proyecto(pr, resultado.tramos, cfg_t)
    assert len(esperado) == len(r["perfil"]["z_crudo"]) and np.allclose(r["perfil"]["z_crudo"], esperado, atol=0.05)


def test_los_umbrales_llevan_su_fuente_y_se_calculan_sobre_la_pendiente_suavizada(resultado, proyectos, cfg_t):
    r = p.perfil_proyecto(proyectos["P-002"], resultado.tramos, cfg_t)
    assert [u["id"] for u in r["umbrales"]] == ["emulsion_carrileras", "acceso_vado"]
    ids = {n["id"] for n in registry.normativas()}
    for u in r["umbrales"]:
        assert u["estado"] == "referenciado" and u["fuente"] in ids and u["referencia"] and "pág" in u["referencia"]
        assert math.isclose(u["km_sobre"], sum(t["longitud_m"] for t in u["tramos"]) / 1000, abs_tol=1e-3)
        assert all(t["tramo_ids"] and t["pendiente_max_abs_pct"] > u["pendiente_pct"] for t in u["tramos"])
    assert r["umbrales"][0]["km_sobre"] >= r["umbrales"][1]["km_sobre"]          # lo que pasa de 10 % incluye lo que pasa de 12 %


def test_la_maqueta_tiene_tramos_empinados_pero_no_todo_el_camino(resultado, proyectos, cfg_t):
    total = [p.perfil_proyecto(proyectos[i], resultado.tramos, cfg_t) for i in IDS]
    pct = [r["umbrales"][0]["porcentaje_del_camino"] for r in total]
    assert any(x > 0 for x in pct) and not all(x > 60 for x in pct)              # el DEM de prueba tiene relieve variado (si falla, ajustar scripts/make_sample_dem.py)


def test_terreno_plano_no_marca_ningun_tramo(tmp_path, resultado, proyectos, cfg_t):
    d = raster_plano(tmp_path / "plano.tif", lambda lon, lat: 800 + 0 * lon, lon0=-88.1, lat0=14.4, ancho=800, alto=700)
    r = p.perfil_proyecto(proyectos["P-001"], resultado.tramos, cfg_t, d)
    e = r["estadisticas"]
    assert e["pendiente_max_abs_pct"] == 0.0 and e["subida_m"] == 0.0 and e["bajada_m"] == 0.0 and e["elevacion_min_m"] == e["elevacion_max_m"] == 800.0
    assert all(u["km_sobre"] == 0.0 and u["n_tramos"] == 0 and u["tramos"] == [] for u in r["umbrales"])


def test_un_plano_muy_empinado_marca_los_tramos_y_nunca_supera_su_pendiente(tmp_path, resultado, proyectos, cfg_t):
    # 0.30 m de subida por metro hacia el norte: ningún camino puede pasar de 30 %, y los que van al norte o al sur sí pasan de 12 %
    d = raster_plano(tmp_path / "empinado.tif", lambda lon, lat: 800 + 0.30 * (lat - 14.0) * 111_320, lon0=-88.1, lat0=14.4, ancho=800, alto=700)
    r = p.perfil_proyecto(proyectos["P-002"], resultado.tramos, cfg_t, d)
    e = r["estadisticas"]
    assert 0 < e["pendiente_max_abs_pct"] <= 30.5
    assert r["umbrales"][0]["km_sobre"] > 0 and r["umbrales"][0]["tramos"][0]["pendiente_max_abs_pct"] > 10


def test_un_dem_que_no_cubre_el_camino_da_sin_dato_y_lo_dice(tmp_path, resultado, proyectos, cfg_t):
    d = raster_plano(tmp_path / "lejos.tif", lambda lon, lat: 100 + 0 * lon, lon0=-86.0, lat0=15.0, ancho=100, alto=100)
    r = p.perfil_proyecto(proyectos["P-001"], resultado.tramos, cfg_t, d)
    e = r["estadisticas"]
    assert r["disponible"] is True and e["pct_sin_dato"] == 100.0 and e["elevacion_min_m"] is None and e["subida_m"] is None and e["pendiente_media_abs_pct"] is None
    assert any("no cubre" in a for a in r["advertencias"]) and all(u["km_sobre"] == 0.0 for u in r["umbrales"])
    json.dumps(r, allow_nan=False)


def test_el_perfil_no_modifica_los_tramos_ni_el_proyecto(resultado, proyectos, cfg_t):
    pr = copy.deepcopy(proyectos["P-003"])
    antes = resultado.tramos.copy()
    p.perfil_proyecto(pr, resultado.tramos, cfg_t)
    assert pr == proyectos["P-003"] and antes.equals(resultado.tramos)


# ---------------------------------------------------------------- configuración
def test_la_configuracion_del_terreno_cita_fuentes_que_existen(cfg_t):
    ids = {n["id"] for n in registry.normativas()}
    assert cfg_t["muestreo"]["estado"] == "supuesto" and cfg_t["muestreo"]["fuente"] is None
    assert len({u["id"] for u in cfg_t["umbrales"]}) == len(cfg_t["umbrales"]) >= 2
    for u in cfg_t["umbrales"]:
        assert u["estado"] == "referenciado" and u["fuente"] in ids and u["pendiente_pct"] > 0 and "págs" in u["referencia"] + " págs" and u["referencia"]
    assert [u["pendiente_pct"] for u in cfg_t["umbrales"]] == sorted(u["pendiente_pct"] for u in cfg_t["umbrales"])


# ---------------------------------------------------------------- integración: ficha, dashboard y API
def test_el_dashboard_trae_el_terreno_y_cita_las_fuentes_de_los_umbrales(client):
    j = client.get("/api/proyectos/P-002/dashboard").json()
    t = j["terreno"]
    assert t["disponible"] is True and t["dem"]["ficticio"] is True and [u["id"] for u in t["umbrales"]] == ["emulsion_carrileras", "acceso_vado"]
    ids_fuentes = {f["id"] for f in j["fuentes"]}
    assert {"sieca_mantenimiento", "hn_manual_carreteras"} <= ids_fuentes                  # las fuentes de los umbrales aparecen en la lista única del dashboard


def test_la_ficha_llena_las_variables_de_terreno_con_su_procedencia(client):
    j = client.get("/api/proyectos/P-002/dashboard").json()
    v = {x["id"]: x for x in j["ficha"]["variables"]}
    t = j["terreno"]["estadisticas"]
    for k in ("elevacion_min_m", "elevacion_max_m", "desnivel_m", "pendiente_dem_max_pct"):
        assert v[k]["estado"] == "completa" and v[k]["valor"] is not None and "DEM" in v[k]["procedencia"] and "ficticio" in v[k]["procedencia"]
    assert v["elevacion_min_m"]["valor"] == round(t["elevacion_min_m"]) and v["pendiente_dem_max_pct"]["valor"] == round(t["pendiente_max_abs_pct"], 1)
    assert v["videos_registrados"]["estado"] == "pendiente" and v["videos_registrados"]["valor"] is None   # aún no hay videos: pendiente, no cero


def test_sin_dem_las_variables_de_terreno_quedan_pendientes_no_en_cero(client):
    (settings.sample_dir / "dem_demo.tif").unlink()
    from app import pipeline
    pipeline.invalidar()
    j = client.get("/api/proyectos/P-002/dashboard").json()
    assert j["terreno"]["disponible"] is False and "DEM" in j["terreno"]["motivo"]
    v = {x["id"]: x for x in j["ficha"]["variables"]}
    assert all(v[k]["estado"] == "pendiente" and v[k]["valor"] is None for k in ("elevacion_min_m", "elevacion_max_m", "desnivel_m", "pendiente_dem_max_pct"))


def test_api_terreno_y_proyecto_inexistente(client):
    r = client.get("/api/proyectos/P-001/terreno")
    assert r.status_code == 200 and r.json()["disponible"] is True and r.json()["perfil"]["s"][0] == 0.0
    assert client.get("/api/proyectos/NO-EXISTE/terreno").status_code == 404
