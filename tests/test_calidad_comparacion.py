"""Calidad de los datos (antigüedad y confianza) y comparación del ranking propio con INFORM."""
import pandas as pd
import pytest

from app.vulnerability import calidad as Q
from app.vulnerability import comparacion as C


def cfg_min(max_anios=5):
    return {"dimensiones": [{"id": "a", "indicadores": [{"campo": "x", "nombre": "X"}, {"campo": "y", "nombre": "Y"}]},
                            {"id": "b", "indicadores": [{"campo": "z", "nombre": "Z"}]}],
            "calidad_datos": {"antiguedad_max_anios": max_anios, "anio_actual": None}}


def ind():
    return pd.DataFrame({"x": [1.0, 2.0, None], "y": [1.0, 1.0, 1.0], "z": [5.0, 5.0, 5.0]}, index=["M1", "M2", "M3"])


def anios(**kw):
    filas = [{"campo": c, "anio": a, "fuente": "f", "nota": None} for c, a in kw.items()]
    return pd.DataFrame(filas)


def test_confianza_cuenta_solo_dato_presente_y_reciente():
    conf, res, det = Q.calidad_datos(ind(), anios(x=2025, y=2013, z=2024), cfg_min(), anio_actual=2026)
    # M1: x reciente + z reciente = 2 de 3 | M2: igual | M3: x sin dato -> solo z = 1 de 3 ; y (2013) es viejo y nunca suma
    assert conf.to_dict() == {"M1": 67.0, "M2": 67.0, "M3": 33.0}
    assert res["indicadores_configurados"] == 3 and res["indicadores_recientes"] == 2 and res["anio_mas_antiguo"] == 2013
    por = {d["campo"]: d for d in det}
    assert por["y"]["reciente"] is False and por["y"]["antiguedad"] == 13 and por["x"]["municipios_con_dato"] == 2


def test_limite_de_antiguedad_es_inclusivo():
    _, _, det = Q.calidad_datos(ind(), anios(x=2021, y=2020, z=2026), cfg_min(5), anio_actual=2026)
    por = {d["campo"]: d["reciente"] for d in det}
    assert por == {"x": True, "y": False, "z": True}                       # 2026-2021 = 5 -> reciente; 2026-2020 = 6 -> no


def test_sin_tabla_de_anios_la_confianza_es_cero_y_lo_dice():
    conf, res, det = Q.calidad_datos(ind(), None, cfg_min(), anio_actual=2026)
    assert (conf == 0).all() and res["hay_tabla_de_anios"] is False and res["anio_mas_antiguo"] is None
    assert all(d["anio"] is None and d["reciente"] is None for d in det)


def test_dato_sin_anio_conocido_no_suma():
    conf, res, _ = Q.calidad_datos(ind(), anios(x=2025), cfg_min(), anio_actual=2026)     # y y z sin año
    assert conf["M1"] == 33.0 and res["indicadores_sin_anio"] == 2


def test_columna_inexistente_no_rompe():
    conf, res, det = Q.calidad_datos(ind().drop(columns="z"), anios(x=2025, y=2025, z=2025), cfg_min(), anio_actual=2026)
    assert res["indicadores_con_dato"] == 2 and {d["campo"]: d["municipios_con_dato"] for d in det}["z"] == 0


# ---------------------------------------------------------------- comparación
def tabla(vals):
    return pd.DataFrame({"vulnerabilidad": vals, "municipio": [f"Mun {c}" for c in vals]}, index=list(vals))


def test_orden_identico_da_correlacion_1_y_solapamiento_total():
    t = tabla({"A": 90.0, "B": 70.0, "C": 50.0, "D": 30.0})
    inf = pd.DataFrame({"riesgo_actual": [9.0, 7.0, 5.0, 3.0]}, index=["A", "B", "C", "D"])
    r = C.comparar(t, inf, top_n=2)
    assert r["disponible"] and r["correlacion_rangos"] == 1.0 and r["solapamiento_top_n"] == 1.0
    assert r["mayores_diferencias"][0]["diferencia"] == 0


def test_orden_inverso_da_correlacion_menos_1_y_ninguna_coincidencia():
    t = tabla({"A": 90.0, "B": 70.0, "C": 50.0, "D": 30.0})
    inf = pd.DataFrame({"riesgo_actual": [3.0, 5.0, 7.0, 9.0]}, index=["A", "B", "C", "D"])
    r = C.comparar(t, inf, top_n=2)
    assert r["correlacion_rangos"] == -1.0 and r["solapamiento_top_n"] == 0.0
    assert set(r["solo_nuestro"]) == {"A", "B"} and set(r["solo_inform"]) == {"C", "D"}
    assert r["mayores_diferencias"][0]["municipio"] in ("Mun A", "Mun D") and abs(r["mayores_diferencias"][0]["diferencia"]) == 3


def test_el_rango_1_es_el_mas_vulnerable_en_ambos():
    t = tabla({"A": 10.0, "B": 99.0, "C": 50.0})
    inf = pd.DataFrame({"riesgo_actual": [1.0, 9.0, 5.0]}, index=["A", "B", "C"])
    f = {m["codigo"]: m for m in C.comparar(t, inf, top_n=1, max_diferencias=3)["mayores_diferencias"]}
    assert f["B"]["pos_nuestra"] == 1 and f["B"]["pos_inform"] == 1 and f["A"]["pos_nuestra"] == 3


def test_codigos_que_no_coinciden_se_avisan_y_no_inventan_resultado():
    t = tabla({"A": 90.0, "B": 70.0, "C": 50.0})
    inf = pd.DataFrame({"riesgo_actual": [9.0, 7.0]}, index=["0101", "0102"])           # códigos de otro formato
    r = C.comparar(t, inf)
    assert r["disponible"] is False and "códigos" in r["motivo"] and r["n_comun"] == 0
    assert r["sin_pareja_nuestra"] == 3 and r["sin_pareja_inform"] == 2


def test_municipios_sin_pareja_se_cuentan():
    t = tabla({"A": 90.0, "B": 70.0, "C": 50.0, "D": 30.0})
    inf = pd.DataFrame({"riesgo_actual": [9.0, 7.0, 5.0, 4.0, 1.0]}, index=["A", "B", "C", "X", "Y"])
    r = C.comparar(t, inf, top_n=1)
    assert r["n_comun"] == 3 and r["sin_pareja_nuestra"] == 1 and r["sin_pareja_inform"] == 2


def test_valores_vacios_se_ignoran():
    t = tabla({"A": 90.0, "B": 70.0, "C": 50.0, "D": 30.0})
    inf = pd.DataFrame({"riesgo_actual": [9.0, None, 5.0, 3.0]}, index=["A", "B", "C", "D"])
    assert C.comparar(t, inf, top_n=1)["n_comun"] == 3


def test_referencia_desconocida_o_columna_ausente():
    t = tabla({"A": 1.0, "B": 2.0, "C": 3.0})
    inf = pd.DataFrame({"riesgo_actual": [1.0, 2.0, 3.0]}, index=["A", "B", "C"])
    with pytest.raises(ValueError, match="Referencia desconocida"):
        C.comparar(t, inf, referencia="nada")
    r = C.comparar(t, inf, referencia="riesgo_2090_pesimista")
    assert r["disponible"] is False and "no trae la columna" in r["motivo"]


def test_top_n_no_supera_el_numero_de_municipios():
    t = tabla({"A": 3.0, "B": 2.0, "C": 1.0})
    inf = pd.DataFrame({"riesgo_actual": [3.0, 2.0, 1.0]}, index=["A", "B", "C"])
    assert C.comparar(t, inf, top_n=10)["top_n"] == 3


# ---------------------------------------------------------------- de punta a punta sobre la maqueta
def test_api_trae_calidad_y_comparacion(client):
    v = client.get("/api/vulnerabilidad").json()
    q = v["calidad_datos"]
    assert q["hay_tabla_de_anios"] and q["indicadores_configurados"] == 15 and q["anio_mas_antiguo"] == 2013
    assert all("anio" in i for d in v["dimensiones"] for i in d["indicadores"])
    assert all("confianza_datos_pct" in m for m in v["municipios"])
    c = v["comparacion_inform"]
    assert c["disponible"] and c["estado_datos"] == "MAQUETA" and c["n_comun"] == 45 and -1 <= c["correlacion_rangos"] <= 1
    assert c["sin_pareja_nuestra"] == 0 and c["sin_pareja_inform"] == 0
    d = v["municipios"][0]["desglose"][0]["indicadores"][0]
    assert d["anio"] == 2013                                                           # pobreza NBI: año ficticio 2013 en la maqueta


def test_api_referencia_y_error(client):
    r = client.get("/api/vulnerabilidad", params={"referencia": "riesgo_2090_pesimista"}).json()["comparacion_inform"]
    assert r["referencia"] == "riesgo_2090_pesimista" and r["disponible"]
    assert client.get("/api/vulnerabilidad", params={"referencia": "inventada"}).status_code == 422
    post = client.post("/api/vulnerabilidad", json={"referencia": "riesgo_2050_optimista"}).json()
    assert post["comparacion_inform"]["referencia"] == "riesgo_2050_optimista"


def test_el_ranking_no_cambia_por_la_calidad(client, resultado):
    """La calidad de los datos se MUESTRA; no altera el índice ni el ranking."""
    v = client.get("/api/vulnerabilidad").json()
    posiciones = [m["posicion"] for m in v["municipios"]]
    assert posiciones == sorted(posiciones) and posiciones[0] == 1
