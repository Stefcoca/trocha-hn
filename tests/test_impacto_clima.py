"""Impacto socioeconómico, riesgo climático y tamizaje ambiental."""
import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import LineString, Point, box

from app.climate import risk
from app.impact import socioeconomic as soc
from app.network import segmentation as net

CRS = "EPSG:32616"


@pytest.fixture
def tramos():
    red = gpd.GeoDataFrame({"carretera_id": ["A"], "superficie": ["no_pavimentada"]}, geometry=[LineString([(0, 0), (2000, 0)])], crs=CRS)
    return net.segmentar(red, 500, 125)


def test_beneficiarios_sin_doble_conteo(tramos):
    com = gpd.GeoDataFrame({"nombre": ["cerca", "medio", "lejos"], "poblacion": [100, 200, 999], "viviendas": [20, 40, 200]},
                           geometry=[Point(100, 50), Point(750, -300), Point(1000, 5000)], crs=CRS)
    a = soc.asignar_al_tramo_mas_cercano(com, tramos, 2000)
    assert list(a.tramo_id) == ["A-00000", "A-00500", None]
    assert a.dist_tramo_m.iloc[0] == pytest.approx(50)
    p = soc.poblacion_directa(a)
    assert p.poblacion_directa.sum() == 300 and p.loc["A-00500", "viviendas"] == 40


def test_conteo_en_radio_y_area(tramos):
    esc = gpd.GeoDataFrame({"nombre": ["e1", "e2"]}, geometry=[Point(500, 100), Point(1900, 3000)], crs=CRS)
    n = soc.contar_en_radio(esc, tramos, 1000)
    assert n["A-00000"] == 1 and n["A-00500"] == 1 and n["A-01500"] == 0      # e1 cuenta en dos tramos vecinos
    zonas = gpd.GeoDataFrame({"cultivo": ["cafe", "maiz"]}, geometry=[box(0, 100, 100, 200), box(1600, -200, 1800, -100)], crs=CRS)
    ha = soc.area_en_influencia(zonas, tramos, 500)
    assert ha["A-00000"] == pytest.approx(1.0) and ha["A-01500"] == pytest.approx(2.0)
    assert soc.area_en_influencia(zonas, tramos, 500, zonas.cultivo == "cafe")["A-01500"] == 0
    asig = soc.area_asignada(zonas, tramos, 500)
    assert asig.sum() == pytest.approx(3.0) and asig["A-00000"] == pytest.approx(1.0)


def test_acumular_y_accesibilidad(tramos):
    desc = {"A-00000": {"A-00500", "A-01000", "A-01500"}, "A-00500": {"A-01000", "A-01500"}, "A-01000": {"A-01500"}, "A-01500": set()}
    acum = soc.acumular(pd.Series({"A-00000": 10, "A-00500": 0, "A-01000": 5, "A-01500": 1}), desc)
    assert acum.to_dict() == {"A-00000": 16, "A-00500": 6, "A-01000": 6, "A-01500": 1}
    ady = net.construir_grafo(tramos, [])
    km = {t: 0.5 for t in tramos.tramo_id}
    minutos = {t: 0.5 / 30 * 60 for t in tramos.tramo_id}       # 30 km/h
    acc = soc.accesibilidad(ady, ["A-00000"], km, minutos)
    assert acc.loc["A-00000", "dist_km"] == 0 and acc.loc["A-01500", "dist_km"] == pytest.approx(1.5)
    assert acc.loc["A-01500", "tiempo_min"] == pytest.approx(3.0)
    assert soc.accesibilidad(ady, [], km, minutos).empty


def test_exposicion(tramos):
    grilla = gpd.GeoDataFrame({"lluvia_max_24h_mm": [100, 200]}, geometry=[Point(200, 100), Point(1800, 100)], crs=CRS)
    m = risk.muestrear_grilla(tramos, grilla, ["lluvia_max_24h_mm"])
    assert m.loc["A-00000", "lluvia_max_24h_mm"] == 100 and m.loc["A-01500", "lluvia_max_24h_mm"] == 200
    am = gpd.GeoDataFrame({"tipo": ["deslizamiento", "deslizamiento", "inundacion"], "nivel": ["baja", "alta", "media"]},
                          geometry=[box(0, -10, 2000, 10), box(900, -10, 1100, 10), box(1700, -10, 1800, 10)], crs=CRS)
    niveles = {"ninguna": 0, "baja": 1, "media": 2, "alta": 3}
    des = risk.nivel_amenaza(tramos, am, "deslizamiento", niveles)
    assert des["A-00000"] == 1 and des["A-00500"] == 3            # se queda con el nivel máximo
    assert risk.nivel_amenaza(tramos, am, "inundacion", niveles).to_dict() == {"A-00000": 0, "A-00500": 0, "A-01000": 0, "A-01500": 2}
    cauces = gpd.GeoDataFrame({"nombre": ["r1", "r2"]}, geometry=[LineString([(250, -100), (250, 100)]), LineString([(300, -100), (300, 100)])], crs=CRS)
    assert risk.cruces_de_cauce(tramos, cauces).to_dict() == {"A-00000": 2, "A-00500": 0, "A-01000": 0, "A-01500": 0}


def test_riesgo_por_escenario(cfg):
    cl = cfg["clima"]
    base = {"lluvia_max_24h_mm": 140, "pendiente_pct": 18.5, "amenaza_deslizamiento": 0, "amenaza_inundacion": 0,
            "cruces_cauce_por_km": 0, "drenaje_deficiente": 0, "es_no_pavimentada": 0}
    exp = pd.DataFrame({"seguro": {**base, "lluvia_max_24h_mm": 60, "pendiente_pct": 2},
                        "medio": base,
                        "critico": {"lluvia_max_24h_mm": 300, "pendiente_pct": 50, "amenaza_deslizamiento": 3, "amenaza_inundacion": 3,
                                    "cruces_cauce_por_km": 5, "drenaje_deficiente": 1, "es_no_pavimentada": 1}}).T
    r = risk.riesgo_escenarios(exp, cl)
    assert r["seguro"]["historico"]["indice"] == 0 and r["critico"]["historico"]["indice"] == 100
    assert r["critico"]["historico"]["categoria"] == "alto" and r["seguro"]["historico"]["categoria"] == "bajo"
    # lluvia a mitad de escala (peso 25) + pendiente a mitad de escala (peso 15) = 20 de 100
    assert r["medio"]["historico"]["indice"] == pytest.approx(20.0)
    assert sum(s["aporte"] for s in r["medio"]["historico"]["subindicadores"]) == pytest.approx(20.0, abs=0.2)
    # más lluvia extrema en el escenario → más riesgo, nunca menos
    assert r["medio"]["ssp585_2050"]["indice"] > r["medio"]["ssp245_2050"]["indice"] > r["medio"]["historico"]["indice"]
    assert r["critico"]["ssp585_2050"]["indice"] == 100            # topado


def test_tamizaje_ambiental(tramos, cfg):
    ap = gpd.GeoDataFrame({"nombre": ["Reserva", "Reserva"], "zona": ["nucleo", "amortiguamiento"]},
                          geometry=[box(1600, -500, 2500, 500), box(900, -500, 1600, 500)], crs=CRS)
    bosque = gpd.GeoDataFrame({"tipo": ["x"]}, geometry=[box(0, -100, 250, 100)], crs=CRS)       # cubre 50 % del primer corredor
    cruces = pd.Series({"A-00000": 0, "A-00500": 1, "A-01000": 0, "A-01500": 0})
    obra = pd.Series({"A-00000": "mantenimiento", "A-00500": "mantenimiento", "A-01000": "mejoramiento", "A-01500": None})
    r = risk.tamizaje_ambiental(tramos, ap, bosque, cruces, obra, cfg["ambiente"])
    assert r["A-00000"]["bosque_pct"] == pytest.approx(50, abs=1) and [a["id"] for a in r["A-00000"]["alertas"]] == ["A3"]
    assert [a["id"] for a in r["A-00500"]["alertas"]] == ["A2", "A4"] and r["A-00500"]["nivel"] == "medio"
    assert {a["id"] for a in r["A-01000"]["alertas"]} == {"A2", "A5"}
    assert r["A-01500"]["nivel"] == "alto" and [a["id"] for a in r["A-01500"]["alertas"]] == ["A1"]   # núcleo domina
    sin = risk.tamizaje_ambiental(tramos, ap.iloc[0:0], bosque.iloc[0:0], cruces * 0, obra.map(lambda _: None), cfg["ambiente"])
    assert all(v["nivel"] == "sin_evaluar" and v["alertas"] == [] for v in sin.values())              # sin capa no es «sin alerta»
    assert all(v["bosque_pct"] is None and v["sin_evaluar"] == ["areas_protegidas", "bosque"] for v in sin.values())      # sin datos no es 0 %
    assert all(v["dictamen"] == cfg["ambiente"]["dictamen"]["sin_evaluar"] for v in sin.values())
    con_cauce = risk.tamizaje_ambiental(tramos, ap.iloc[0:0], bosque, cruces, obra, cfg["ambiente"])
    assert con_cauce["A-00500"]["nivel"] == "medio" and con_cauce["A-00500"]["sin_evaluar"] == ["areas_protegidas"]   # una alerta real se conserva
    assert all(v["sin_evaluar"] == [] for v in r.values())
    assert r["A-01500"]["bosque_pct"] == 0.0                                                          # hay capa y no toca: 0 real


def test_maqueta_impacto_y_riesgo(resultado):
    T, C = resultado.tramos, resultado.comunidades
    assert T.poblacion_directa.sum() == C[C.en_area_influencia].poblacion.sum()        # cada persona se cuenta una vez
    raiz = T.loc[T.tramo_id == "RD01-00000"].iloc[0]
    assert raiz.poblacion_acumulada == T.poblacion_directa.sum()
    assert (T.poblacion_acumulada >= T.poblacion_directa).all()
    assert (~C.en_area_influencia).sum() >= 1 and any("fuera del área de influencia" in a.lower() for a in resultado.avisos)
    assert T.dist_salud_km.notna().all() and (T.tiempo_salud_min >= 0).all()
    assert (T.riesgo_ssp585_2050 >= T.riesgo_historico).all()
    assert set(T.nivel_ambiental) == {"bajo", "medio", "alto"}
    assert T.riesgo_climatico.between(0, 100).all()
