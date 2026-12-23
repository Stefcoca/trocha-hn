"""Sección típica del camino sobre el terreno del DEM (app/terrain/seccion.py, config/secciones_tipicas.yaml)."""
from __future__ import annotations

import numpy as np
import pytest
import rasterio
from pyproj import Transformer
from rasterio.transform import from_origin
from shapely.geometry import LineString

from app.terrain import seccion as S

DESP = np.linspace(-25, 25, 21)           # perfil de 25 m a cada lado, cada 2.5 m


@pytest.fixture(scope="module")
def cfg_s(cfg):
    return cfg["secciones_tipicas"]


@pytest.fixture(scope="module")
def sec(cfg_s):
    return {x["id"]: x for x in cfg_s["secciones"]}


def terreno(pendiente_pct: float = 0.0, base: float = 100.0) -> np.ndarray:
    """Terreno plano o inclinado: sube hacia la derecha si la pendiente es positiva."""
    return base + pendiente_pct / 100 * DESP


# ---------------------------------------------------------------- la configuración
def test_las_medidas_son_las_del_manual_tomo_3_grafico_3_i_11(sec):
    p, v = sec["penetracion"], sec["vecinal"]
    assert (p["carriles"], p["carril_m"], p["hombro_m"], p["cuneta_ancho_m"], p["retiro_m"]) == (2, 2.00, 0.70, 2.00, 1.00)
    assert (v["carriles"], v["carril_m"], v["hombro_m"], v["cuneta_ancho_m"], v["retiro_m"]) == (2, 2.75, 0.75, 2.00, 1.00)
    for s in (p, v):
        assert s["pendiente_hombro_pct"] == 5 and s["bombeo_pct_rango"] == [4, 5]
        assert s["estado"] == "referenciado" and s["fuente"] == "hn_manual_carreteras" and "gráfico 3-I-11" in s["referencia"]


def test_el_bombeo_elegido_cae_en_el_rango_del_manual_y_lo_elegido_es_supuesto_sin_fuente(cfg_s, sec):
    b = cfg_s["supuestos"]["bombeo_pct"]
    for s in sec.values():
        assert s["bombeo_pct_rango"][0] <= b["valor"] <= s["bombeo_pct_rango"][1]
    # La profundidad de la cuneta y los taludes NO los da el Manual: se dicen supuestos, nunca referenciados.
    for k in ("cuneta", "taludes", "rasante", "cuneta_por_lado", "muestreo", "bombeo_pct"):
        assert cfg_s["supuestos"][k]["estado"] == "supuesto" and cfg_s["supuestos"][k]["fuente"] is None and cfg_s["supuestos"][k]["nota"].strip()
    assert "NO SON ESE ESTUDIO" in cfg_s["supuestos"]["taludes"]["nota"]


def test_cada_escenario_apunta_a_una_seccion_que_existe_y_es_un_supuesto(cfg_s, sec):
    assert {e["id"] for e in cfg_s["escenarios"]} == {"penetracion_tierra", "penetracion_balasto", "vecinal_balasto"}
    for e in cfg_s["escenarios"]:
        assert e["seccion"] in sec and e["estado"] == "supuesto" and e["balasto_cm"] >= 0


# ---------------------------------------------------------------- la geometría
def test_en_terreno_plano_la_seccion_es_simetrica_y_la_huella_sale_de_la_formula(cfg_s, sec):
    s, sup = sec["penetracion"], cfg_s["supuestos"]
    d = S.disenar(DESP, terreno(0), s, 0, sup)
    izq, der = d["lados"]
    assert izq["tipo"] == der["tipo"] == "corte" and izq["cuneta"] and der["cuneta"] and izq["pie_m"] == der["pie_m"]
    # Pie del talud a mano: borde del hombro + pared de la vía + fondo + subida del corte hasta el terreno.
    B = s["carril_m"] + s["hombro_m"]
    bombeo, c = sup["bombeo_pct"]["valor"] / 100, sup["cuneta"]
    za = 100 - bombeo * s["carril_m"] - s["pendiente_hombro_pct"] / 100 * s["hombro_m"]
    fondo = s["cuneta_ancho_m"] - c["profundidad_m"] * c["talud_lado_via_hv"] - c["profundidad_m"] * sup["taludes"]["corte_hv"]
    esperado = B + c["profundidad_m"] * c["talud_lado_via_hv"] + fondo + (100 - (za - c["profundidad_m"])) * sup["taludes"]["corte_hv"]
    assert izq["pie_m"] == pytest.approx(esperado, abs=0.01)
    assert d["huella_m"] == pytest.approx(2 * esperado, abs=0.02) and d["ancho_franja_m"] == pytest.approx(d["huella_m"] + 2 * s["retiro_m"], abs=0.01)
    assert d["relleno_m2"] == 0 and d["corte_m2"] > 0 and not d["avisos"]


def test_en_ladera_se_corta_del_lado_alto_y_se_rellena_del_bajo(cfg_s, sec):
    d = S.disenar(DESP, terreno(30), sec["penetracion"], 0, cfg_s["supuestos"])     # sube hacia la derecha
    izq, der = d["lados"]
    assert (izq["tipo"], der["tipo"]) == ("relleno", "corte") and der["cuneta"] and not izq["cuneta"]
    assert d["corte_m2"] > 0 and d["relleno_m2"] > 0
    espejo = S.disenar(DESP, terreno(-30), sec["penetracion"], 0, cfg_s["supuestos"])   # baja hacia la derecha: todo al revés
    assert (espejo["lados"][0]["tipo"], espejo["lados"][1]["tipo"]) == ("corte", "relleno")
    assert espejo["corte_m2"] == pytest.approx(d["corte_m2"], abs=0.02) and espejo["relleno_m2"] == pytest.approx(d["relleno_m2"], abs=0.02)


def test_cuanto_mas_empinado_el_terreno_mas_movimiento_de_tierra(cfg_s, sec):
    vol = [S.disenar(DESP, terreno(p), sec["penetracion"], 0, cfg_s["supuestos"]) for p in (0, 15, 30)]
    movimiento = [d["corte_m2"] + d["relleno_m2"] for d in vol]
    assert movimiento == sorted(movimiento) and len(set(movimiento)) == 3


def test_la_seccion_vecinal_es_mas_ancha_y_el_balasto_baja_la_subrasante(cfg_s, sec):
    sup = cfg_s["supuestos"]
    pen, vec = S.disenar(DESP, terreno(20), sec["penetracion"], 15, sup), S.disenar(DESP, terreno(20), sec["vecinal"], 15, sup)
    assert vec["ancho_corona_m"] == 7.0 and pen["ancho_corona_m"] == 5.4                  # 2 × (2×2.75/2 + 0.75) y 2 × (2.00 + 0.70)
    assert vec["huella_m"] > pen["huella_m"] and vec["corte_m2"] > pen["corte_m2"]
    sin, con = S.disenar(DESP, terreno(20), sec["penetracion"], 0, sup), S.disenar(DESP, terreno(20), sec["penetracion"], 15, sup)
    assert con["corte_m2"] > sin["corte_m2"] and con["balasto_cm"] == 15


def test_las_zonas_dibujadas_suman_las_mismas_areas_que_el_calculo(cfg_s, sec):
    d = S.disenar(DESP, terreno(25), sec["vecinal"], 15, cfg_s["supuestos"])
    por_tipo = {t: sum(z["area_m2"] for z in d["zonas"] if z["tipo"] == t) for t in ("corte", "relleno")}
    assert por_tipo["corte"] == pytest.approx(d["corte_m2"], abs=0.05) and por_tipo["relleno"] == pytest.approx(d["relleno_m2"], abs=0.05)
    assert all(z["anillo"][0] == z["anillo"][-1] for z in d["zonas"])                      # polígonos cerrados


def test_la_superficie_terminada_pasa_por_el_terreno_en_el_eje_y_tiene_bombeo(cfg_s, sec):
    d = S.disenar(DESP, terreno(10, base=250.0), sec["vecinal"], 15, cfg_s["supuestos"])
    centro = next(z for x, z in d["superficie"] if x == 0)
    assert centro == pytest.approx(250.0, abs=0.01)                                       # rasante = terreno en el eje (supuesto declarado)
    borde = d["superficie"][-1][1]
    assert borde < centro and (centro - d["superficie"][2 + 1][1]) == pytest.approx(0.045 * 2.75, abs=0.01)


def test_si_el_talud_no_llega_al_terreno_dentro_del_perfil_lo_avisa_en_vez_de_cortarlo_en_silencio(cfg_s, sec):
    d = S.disenar(DESP, terreno(-70), sec["vecinal"], 0, cfg_s["supuestos"])
    assert any(l["truncado"] for l in d["lados"]) and any("no llega al terreno" in a for a in d["avisos"])


def test_perfil_con_huecos_se_rellena_pero_sin_dato_en_el_eje_no_hay_seccion():
    z = terreno(10)
    z[3] = np.nan
    assert S._rellenar(z) is not None and np.isfinite(S._rellenar(z)).all()
    z[len(z) // 2] = np.nan
    assert S._rellenar(z) is None                                                         # no se inventa el terreno bajo el camino
    assert S._rellenar(np.full(21, np.nan)) is None


def test_la_pendiente_transversal_tiene_signo_hacia_donde_sube():
    assert S.pendiente_transversal_pct(DESP, terreno(25)) == pytest.approx(25.0)
    assert S.pendiente_transversal_pct(DESP, terreno(-8)) == pytest.approx(-8.0)


# ---------------------------------------------------------------- el tramo completo sobre un DEM
def _dem(ruta, pendiente_este_pct: float):
    """DEM EPSG:32616 de 30 m cuya altura sube hacia el este: así un camino que va al norte ve el terreno subir hacia su derecha."""
    x0, y0, paso, n = 500_000.0, 1_550_000.0, 30.0, 120
    xs = x0 + (np.arange(n) + 0.5) * paso
    z = (1000 + pendiente_este_pct / 100 * (xs - x0))[None, :] * np.ones((n, 1), "float32")
    with rasterio.open(ruta, "w", driver="GTiff", height=n, width=n, count=1, dtype="float32", crs="EPSG:32616", nodata=-9999.0, transform=from_origin(x0, y0, paso, paso)) as dst:
        dst.write(z.astype("float32"), 1)
    return ruta


def test_un_tramo_hacia_el_norte_sobre_un_terreno_que_sube_al_este_corta_a_la_derecha(tmp_path, cfg_s):
    dem = _dem(tmp_path / "dem.tif", 20)
    linea = LineString([(501_500.0, 1_548_500.0), (501_500.0, 1_549_000.0)])             # 500 m hacia el norte; la derecha es el este
    r = S.analizar_tramo(linea, dem, cfg_s, 0.5)
    assert r["disponible"] and r["largo_m"] == 500.0 and r["estaciones_sin_dato"] == 0
    assert r["pendiente_transversal_pct"] == pytest.approx(20.0, abs=0.5)
    for e in r["escenarios"]:
        izq, der = e["estacion"]["lados"]
        assert (izq["tipo"], der["tipo"]) == ("relleno", "corte")
        t = e["tramo"]
        assert t["corte_m3"] > 0 and t["relleno_m3"] > 0 and t["estaciones"] == 11 and t["largo_cubierto_m"] == 500.0
    por_id = {e["id"]: e for e in r["escenarios"]}
    assert por_id["penetracion_tierra"]["tramo"]["balasto_m3"] == 0
    assert por_id["penetracion_balasto"]["tramo"]["balasto_m3"] == pytest.approx(0.15 * 5.4 * 500, abs=0.1)      # espesor × ancho de corona × largo
    assert por_id["vecinal_balasto"]["tramo"]["balasto_m3"] == pytest.approx(0.15 * 7.0 * 500, abs=0.1)
    # Volumen estimado ≈ área media por largo (terreno uniforme: el área es la misma en todas las estaciones).
    e = por_id["penetracion_tierra"]
    assert e["tramo"]["corte_m3"] == pytest.approx(e["estacion"]["corte_m2"] * 500, rel=0.02)


def test_un_tramo_fuera_del_dem_dice_que_no_hay_terreno_en_vez_de_inventarlo(tmp_path, cfg_s):
    dem = _dem(tmp_path / "dem.tif", 20)
    lejos = LineString([(800_000.0, 1_700_000.0), (800_000.0, 1_700_500.0)])
    r = S.analizar_tramo(lejos, dem, cfg_s, 0.5)
    assert r["disponible"] is False and "no cubre" in r["motivo"] and "escenarios" not in r


def test_un_tramo_que_entra_a_medias_en_el_dem_estima_solo_donde_hay_terreno(tmp_path, cfg_s):
    dem = _dem(tmp_path / "dem.tif", 20)
    borde_norte = 1_550_000.0 - 20                                                      # el DEM empieza aquí hacia el sur
    linea = LineString([(501_500.0, borde_norte - 250), (501_500.0, borde_norte + 250)])  # la mitad queda fuera
    r = S.analizar_tramo(linea, dem, cfg_s, 0.2)
    assert r["disponible"] and r["estaciones_sin_dato"] > 0
    assert all(e["tramo"]["largo_cubierto_m"] < 500 for e in r["escenarios"])


# ---------------------------------------------------------------- la API
def test_api_seccion_de_un_tramo_con_su_fuente_y_sus_supuestos(client):
    tramos = client.get("/api/tramos").json()["features"]
    hallado = None
    for f in tramos:
        r = client.get(f"/api/tramos/{f['properties']['tramo_id']}/seccion")
        assert r.status_code == 200
        if r.json()["disponible"]:
            hallado = r.json()
            break
    assert hallado is not None, "ningún tramo de la maqueta cae dentro del DEM sintético"
    assert hallado["dem"]["estado"] in ("MAQUETA", "REAL") and hallado["supuestos"]["taludes"]["estado"] == "supuesto"
    assert {x["id"] for x in hallado["secciones"]} == {"penetracion", "vecinal"} and len(hallado["escenarios"]) == 3
    assert len(hallado["avisos"]) == 2 and "decenas de metros" in hallado["avisos"][0]
    e = hallado["escenarios"][0]
    assert {"superficie", "movimiento", "corte_m2", "relleno_m2", "huella_m", "ancho_franja_m", "lados"} <= set(e["estacion"])


def test_api_seccion_tramo_inexistente_y_sin_dem(client, monkeypatch):
    assert client.get("/api/tramos/NO-EXISTE/seccion").status_code == 404
    from app.terrain import perfil as terr
    monkeypatch.setattr(terr, "buscar_dem", lambda: None)
    tid = client.get("/api/tramos").json()["features"][0]["properties"]["tramo_id"]
    r = client.get(f"/api/tramos/{tid}/seccion").json()
    assert r["disponible"] is False and "DEM" in r["motivo"] and r["secciones"]
    assert client.get(f"/api/tramos/{tid}/seccion?pos=1.5").status_code == 422            # la posición es de 0 a 1


def test_la_posicion_a_lo_largo_del_tramo_cambia_la_estacion(client):
    tramos = client.get("/api/tramos").json()["features"]
    for f in tramos:
        tid = f["properties"]["tramo_id"]
        a, b = client.get(f"/api/tramos/{tid}/seccion?pos=0.1").json(), client.get(f"/api/tramos/{tid}/seccion?pos=0.9").json()
        if a["disponible"] and b["disponible"]:
            assert b["pos_m"] > a["pos_m"] and a["tramo_id"] == b["tramo_id"] == tid
            return
    pytest.skip("ningún tramo de la maqueta cae dentro del DEM sintético")


def test_solo_cuentan_los_tramos_con_dato_en_el_inicio_el_medio_y_el_fin(tmp_path):
    dem = _dem(tmp_path / "dem.tif", 5)
    dentro = LineString([(501_000.0, 1_548_000.0), (501_000.0, 1_548_500.0)])
    fuera = LineString([(900_000.0, 1_548_000.0), (900_000.0, 1_548_500.0)])
    a_medias = LineString([(501_000.0, 1_549_900.0), (501_000.0, 1_550_400.0)])         # el fin queda al norte del DEM
    assert S.tramos_con_terreno({"A": dentro, "B": fuera, "C": a_medias}, dem) == {"A"}
    assert S.tramos_con_terreno({}, dem) == set()


def test_api_secciones_lista_solo_los_tramos_con_terreno(client, monkeypatch):
    r = client.get("/api/secciones").json()
    assert r["disponible"] and r["total_tramos"] >= len(r["tramos"]) > 0 and r["dem"]["resolucion_m"] > 0
    assert {"tramo_id", "nombre", "carretera_id"} <= set(r["tramos"][0])
    tid = r["tramos"][0]["tramo_id"]
    assert client.get(f"/api/tramos/{tid}/seccion").json()["disponible"] is True          # lo que la lista ofrece, el cálculo lo puede dibujar
    from app.terrain import perfil as terr
    monkeypatch.setattr(terr, "buscar_dem", lambda: None)
    sin = client.get("/api/secciones").json()
    assert sin["disponible"] is False and sin["tramos"] == [] and "DEM" in sin["motivo"]


def test_limites_para_mapa_recorta_a_la_zona_y_simplifica():
    """Los límites de todo el país congelaban el navegador (56 MB): el mapa recibe solo los municipios cercanos a la red y con el borde simplificado."""
    import geopandas as gpd
    from shapely.geometry import Polygon

    from app.api import limites_para_mapa

    cerca = Polygon([(0, 0), (0.1, 0.00001), (0.2, 0), (0.2, 0.2), (0, 0.2)])    # con un vértice casi alineado que se simplifica
    lejos = Polygon([(5, 5), (5.2, 5), (5.2, 5.2), (5, 5.2)])
    g = gpd.GeoDataFrame({"municipio": ["cerca", "lejos"]}, geometry=[cerca, lejos], crs="EPSG:4326")
    r = limites_para_mapa(g, (0.05, 0.05, 0.1, 0.1))
    assert list(r["municipio"]) == ["cerca"]
    assert len(r.geometry.iloc[0].exterior.coords) < len(cerca.exterior.coords)
