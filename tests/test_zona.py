"""Análisis de la zona: cobertura de servicios por comunidad (app/impact/zona.py, config/servicios_zona.yaml, /api/zona)."""
import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point

from app.impact import zona

SVC = [{"id": "farmacia", "nombre": "Farmacias", "dataset": "puntos_interes", "tipo": "farmacia", "umbral_tiempo_min": 10, "estado": "supuesto", "fuente": None, "nota": "n"},
       {"id": "mercado", "nombre": "Mercados", "dataset": "puntos_interes", "tipo": "mercado", "umbral_tiempo_min": 20, "estado": "supuesto", "fuente": None, "nota": "n"}]


def comunidades(filas):
    return pd.DataFrame(filas, columns=["nombre", "poblacion", "tramo_id", "en_area_influencia", "tiempo_farmacia_min", "tiempo_mercado_min"])


# ---------------------------------------------------------------- lógica
def test_el_umbral_es_inclusivo_y_lo_que_pasa_queda_lejos():
    c = comunidades([("A", 100, "T1", True, 10.0, 5.0), ("B", 300, "T2", True, 10.1, 5.0)])
    r = zona.analizar(c, SVC, {"farmacia": 2, "mercado": 1}, {})
    farm = next(s for s in r["servicios"] if s["id"] == "farmacia")
    assert farm["comunidades_cubiertas"] == 1 and farm["poblacion_cubierta"] == 100 and farm["pct_poblacion_cubierta"] == 25.0
    estados = {f["nombre"]: f["estados"]["farmacia"] for f in r["comunidades"]}
    assert estados == {"A": "cubierta", "B": "lejos"}


def test_comunidad_fuera_de_la_red_o_sin_tiempo_es_sin_acceso_y_no_se_le_inventa_un_tiempo():
    c = comunidades([("Aislada", 200, None, False, float("nan"), float("nan")), ("Sin ruta", 50, "T9", True, float("nan"), 3.0),
                     ("Fuera con tiempo viejo", 80, "T3", False, 4.0, 4.0)])
    r = zona.analizar(c, SVC, {"farmacia": 1, "mercado": 1}, {})
    por = {f["nombre"]: f for f in r["comunidades"]}
    assert por["Aislada"]["estados"] == {"farmacia": "sin_acceso", "mercado": "sin_acceso"} and por["Aislada"]["tiempos"] == {"farmacia": None, "mercado": None}
    assert por["Sin ruta"]["estados"]["farmacia"] == "sin_acceso" and por["Sin ruta"]["estados"]["mercado"] == "cubierta"
    assert por["Fuera con tiempo viejo"]["tiempos"]["farmacia"] is None       # fuera del área de influencia: se ignora cualquier tiempo
    farm = next(s for s in r["servicios"] if s["id"] == "farmacia")
    assert farm["tiempo_medio_ponderado_min"] is None and farm["poblacion_cubierta"] == 0


def test_un_servicio_sin_puntos_se_dice_sin_datos_y_no_cuenta_como_brecha():
    c = comunidades([("A", 100, "T1", True, 4.0, 4.0)])
    r = zona.analizar(c, SVC, {"farmacia": 3, "mercado": 0}, {})
    merc = next(s for s in r["servicios"] if s["id"] == "mercado")
    assert merc["disponible"] is False and "pct_poblacion_cubierta" not in merc
    assert r["resumen"]["servicios_sin_datos"] == ["mercado"] and r["resumen"]["servicios_medidos"] == 1
    assert r["comunidades"][0]["brechas"] == [] and "mercado" not in r["comunidades"][0]["estados"]


def test_sin_comunidades_no_revienta_ni_divide_por_cero():
    r = zona.analizar(comunidades([]), SVC, {"farmacia": 1, "mercado": 1}, {})
    assert r["resumen"]["comunidades"] == 0 and r["resumen"]["poblacion"] == 0 and r["resumen"]["comunidades_con_todo_cubierto"] == 0
    assert all(s["pct_poblacion_cubierta"] is None for s in r["servicios"])


def test_ordena_por_numero_de_brechas_y_luego_por_poblacion_y_pondera_el_tiempo_medio():
    c = comunidades([("Chica", 100, "T1", True, 30.0, 30.0), ("Grande", 900, "T2", True, 30.0, 5.0), ("Bien", 5000, "T3", True, 1.0, 1.0)])
    r = zona.analizar(c, SVC, {"farmacia": 1, "mercado": 1}, {})
    assert [f["nombre"] for f in r["comunidades"]] == ["Chica", "Grande", "Bien"]
    assert r["comunidades"][0]["brechas"] == ["farmacia", "mercado"] and r["comunidades"][1]["brechas"] == ["farmacia"]
    farm = next(s for s in r["servicios"] if s["id"] == "farmacia")
    assert farm["tiempo_medio_ponderado_min"] == pytest.approx((100 * 30 + 900 * 30 + 5000 * 1) / 6000, abs=0.1)
    assert r["resumen"]["comunidades_con_todo_cubierto"] == 1 and r["resumen"]["poblacion_con_todo_cubierto"] == 5000


def test_puntos_del_servicio_filtra_por_tipo_sin_distinguir_mayusculas_y_tolera_dataset_sin_tipo():
    g = gpd.GeoDataFrame({"nombre": ["a", "b", "c"], "tipo": ["Farmacia", "mercado", "farmacia"]}, geometry=[Point(0, 0)] * 3, crs="EPSG:32616")
    assert len(zona.puntos_del_servicio(g, {"tipo": "farmacia"})) == 2
    assert len(zona.puntos_del_servicio(g, {"tipo": None})) == 3
    assert len(zona.puntos_del_servicio(g.drop(columns="tipo"), {"tipo": "farmacia"})) == 0


# ---------------------------------------------------------------- configuración
def test_cada_servicio_declara_estado_y_fuente_y_nunca_verificado(cfg):
    servicios = cfg["servicios_zona"]["servicios"]
    assert len({s["id"] for s in servicios}) == len(servicios) >= 5
    assert all(s["estado"] == "supuesto" and "fuente" in s and s["nota"].strip() and s["umbral_tiempo_min"] > 0 for s in servicios)
    assert {s["dataset"] for s in servicios} <= {"escuelas", "centros_salud", "puntos_interes"}


# ---------------------------------------------------------------- pipeline y API
def test_el_pipeline_escribe_el_tiempo_de_cada_servicio_en_el_tramo_y_en_la_comunidad(resultado, cfg):
    for s in cfg["servicios_zona"]["servicios"]:
        assert f"tiempo_{s['id']}_min" in resultado.tramos.columns and f"tiempo_{s['id']}_min" in resultado.comunidades.columns
    cab = resultado.comunidades[resultado.comunidades.nombre == "Cabecera Demo"].iloc[0]
    assert cab.tiempo_farmacia_min == 0                                  # la cabecera tiene farmacia en su propio tramo
    fuera = resultado.comunidades[~resultado.comunidades.en_area_influencia]
    assert len(fuera) >= 1 and fuera.tiempo_farmacia_min.isna().all()    # fuera del área de influencia: sin tiempo, no un tiempo inventado


def test_los_puntos_de_interes_de_la_maqueta_son_ficticios_y_de_los_tipos_declarados(client, cfg):
    gj = client.get("/api/capas/puntos_interes").json()
    assert gj["features"] and all(f["properties"]["ficticio"] for f in gj["features"])
    tipos = {f["properties"]["tipo"] for f in gj["features"]}
    assert tipos == {s["tipo"] for s in cfg["servicios_zona"]["servicios"] if s["dataset"] == "puntos_interes"}


def test_api_zona_de_toda_la_red(client):
    d = client.get("/api/zona").json()
    assert d["alcance"]["tipo"] == "red" and d["es_maqueta"] is True and "supuestos" in d["nota"]
    assert d["resumen"]["servicios_medidos"] == len(d["servicios"]) == 7 and d["resumen"]["servicios_sin_datos"] == []
    assert all({"umbral_tiempo_min", "estado", "fuente", "n_puntos", "estado_datos", "pct_poblacion_cubierta"} <= set(s) for s in d["servicios"])
    assert all(s["estado"] == "supuesto" and s["estado_datos"] == "MAQUETA" for s in d["servicios"])
    assert d["resumen"]["comunidades"] == len(d["comunidades"]) > 20
    assert any(f["en_area_influencia"] is False and len(f["brechas"]) == 7 for f in d["comunidades"])      # la comunidad aislada falla en todo


def test_api_zona_de_un_proyecto_solo_cuenta_sus_comunidades(client):
    todo = client.get("/api/zona").json()
    p = client.get("/api/zona?proyecto=P-001").json()
    assert p["alcance"] == {"tipo": "proyecto", "id": "P-001", "nombre": p["alcance"]["nombre"]}
    assert 0 < p["resumen"]["comunidades"] < todo["resumen"]["comunidades"]
    assert {f["nombre"] for f in p["comunidades"]} <= {f["nombre"] for f in todo["comunidades"]}
    assert client.get("/api/zona?proyecto=NO-EXISTE").status_code == 404
