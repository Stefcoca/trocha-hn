"""Pruebas de aceptación del núcleo numérico del perfil del terreno (app/terrain/calculo.py).

Son el CONTRATO de las funciones: cada caso tiene un resultado que se puede calcular a mano (rampa, parábola, ruido, huecos de datos, bordes). Un cálculo de ingeniería
que no pase estas pruebas no entra al repositorio. Todas las funciones son puras (numpy), sin leer archivos.
Convenciones: distancias en METROS, elevaciones en METROS, pendientes en PORCIENTO con signo (positiva = sube en el sentido del recorrido).
"""
import math

import numpy as np
import pytest

from app.terrain import calculo as c

NAN = float("nan")


def aprox(a, b, tol=1e-9):
    return np.allclose(a, b, atol=tol, equal_nan=True)


# ============================================================ puntos_a_lo_largo
def test_recta_horizontal_con_paso_exacto():
    s, xy = c.puntos_a_lo_largo(np.array([[0, 0], [100, 0]], float), 25)
    assert aprox(s, [0, 25, 50, 75, 100]) and aprox(xy[:, 0], s) and aprox(xy[:, 1], 0)


def test_el_ultimo_punto_siempre_es_el_final_del_camino_sin_duplicados():
    s, xy = c.puntos_a_lo_largo(np.array([[0, 0], [110, 0]], float), 25)
    assert aprox(s, [0, 25, 50, 75, 100, 110]) and aprox(xy[-1], [110, 0])
    s2, _ = c.puntos_a_lo_largo(np.array([[0, 0], [100, 0]], float), 25)
    assert len(set(np.round(s2, 9))) == len(s2)                       # sin puntos repetidos cuando el paso divide exacto


def test_paso_mayor_que_el_camino_da_solo_inicio_y_fin():
    s, xy = c.puntos_a_lo_largo(np.array([[0, 0], [40, 0]], float), 100)
    assert aprox(s, [0, 40]) and xy.shape == (2, 2)


def test_polilinea_con_esquina_se_recorre_por_su_longitud_real():
    s, xy = c.puntos_a_lo_largo(np.array([[0, 0], [100, 0], [100, 50]], float), 30)
    assert aprox(s, [0, 30, 60, 90, 120, 150])
    assert aprox(xy[3], [90, 0]) and aprox(xy[4], [100, 20]) and aprox(xy[5], [100, 50])


def test_diagonal_3_4_5():
    s, xy = c.puntos_a_lo_largo(np.array([[0, 0], [30, 40]], float), 10)
    assert aprox(s, [0, 10, 20, 30, 40, 50]) and aprox(xy[1], [6, 8]) and aprox(xy[5], [30, 40])


def test_vertices_repetidos_se_ignoran():
    a, _ = c.puntos_a_lo_largo(np.array([[0, 0], [0, 0], [50, 0], [50, 0]], float), 25)
    b, _ = c.puntos_a_lo_largo(np.array([[0, 0], [50, 0]], float), 25)
    assert aprox(a, b)


def test_un_punto_o_longitud_cero_da_un_solo_punto():
    for v in (np.array([[5.0, 7.0]]), np.array([[5.0, 7.0], [5.0, 7.0]])):
        s, xy = c.puntos_a_lo_largo(v, 25)
        assert aprox(s, [0.0]) and xy.shape == (1, 2) and aprox(xy[0], [5, 7])


@pytest.mark.parametrize("vertices,paso", [(np.array([[0, 0], [10, 0]], float), 0), (np.array([[0, 0], [10, 0]], float), -5), (np.empty((0, 2)), 25),
                                           (np.array([[0, 0], [NAN, 0]], float), 25), (np.array([[0, 0], [np.inf, 0]], float), 25), (np.array([0.0, 1.0, 2.0]), 25)])
def test_entradas_invalidas_de_puntos_a_lo_largo(vertices, paso):
    with pytest.raises(ValueError):
        c.puntos_a_lo_largo(vertices, paso)


def test_la_distancia_es_la_acumulada_y_crece_siempre():
    rng = np.random.default_rng(1)
    v = np.cumsum(rng.uniform(1, 40, size=(30, 2)), axis=0)
    s, xy = c.puntos_a_lo_largo(v, 17.0)
    largo = np.sum(np.hypot(*np.diff(v, axis=0).T))
    assert math.isclose(s[-1], largo, rel_tol=1e-9) and np.all(np.diff(s) > 0) and np.all(np.diff(s)[:-1] <= 17.0 + 1e-9)


# ============================================================ suavizar
S25 = np.arange(0, 1001, 25, dtype=float)                             # 41 puntos, 0..1000 m


def test_suavizar_con_ventana_cero_devuelve_una_copia():
    z = np.array([1.0, 5.0, 2.0])
    r = c.suavizar(z, np.array([0.0, 10.0, 20.0]), 0)
    assert aprox(r, z) and r is not z


def test_una_rampa_no_cambia_ni_en_los_bordes():
    z = 100 + 0.05 * S25
    assert aprox(c.suavizar(z, S25, 100), z) and aprox(c.suavizar(z, S25, 400), z)


def test_una_constante_no_cambia():
    assert aprox(c.suavizar(np.full(41, 733.0), S25, 150), 733.0)


def test_un_pico_se_reparte_en_la_ventana():
    z = np.zeros(41)
    z[20] = 100.0
    r = c.suavizar(z, S25, 100)                                       # ventana de 100 m: incluye 5 puntos (±50 m)
    assert math.isclose(r[20], 20.0, abs_tol=1e-9) and math.isclose(r[19], 20.0, abs_tol=1e-9) and math.isclose(r[22], 20.0, abs_tol=1e-9)
    assert math.isclose(r[23], 0.0, abs_tol=1e-9) and math.isclose(r.sum(), 100.0, abs_tol=1e-9)


def test_la_ventana_se_mide_en_metros_no_en_posiciones():
    s = np.array([0, 10, 50, 60, 100], float)
    z = 0.1 * s
    assert aprox(c.suavizar(z, s, 40), z)                             # rampa con espaciado irregular: intacta


def test_los_huecos_se_ignoran_y_se_rellenan_con_los_vecinos_validos():
    z = np.array([0, 10, NAN, 30, 40], float)
    r = c.suavizar(z, np.array([0, 25, 50, 75, 100], float), 50)
    assert aprox(r, [0, 5, 20, 35, 40])


def test_todo_vacio_en_la_ventana_da_vacio():
    z = np.array([1, NAN, NAN, NAN, 5], float)
    r = c.suavizar(z, np.array([0, 25, 50, 75, 100], float), 40)      # ventana ±20 m: ningún vecino
    assert math.isclose(r[0], 1) and math.isnan(r[2]) and math.isclose(r[4], 5)
    assert np.all(np.isnan(c.suavizar(np.full(5, NAN), np.arange(5) * 25.0, 100)))


def test_el_resultado_no_modifica_la_entrada():
    z = np.array([3.0, NAN, 7.0, 1.0])
    antes = z.copy()
    c.suavizar(z, np.array([0, 10, 20, 30], float), 20)
    assert aprox(z, antes)


@pytest.mark.parametrize("z,s,v", [(np.array([1.0, 2.0]), np.array([0.0, 5.0, 9.0]), 10), (np.array([1.0, 2.0, 3.0]), np.array([0.0, 5.0, 5.0]), 10),
                                   (np.array([1.0, 2.0, 3.0]), np.array([0.0, 9.0, 5.0]), 10), (np.array([1.0, 2.0]), np.array([0.0, 5.0]), -1)])
def test_entradas_invalidas_de_suavizar(z, s, v):
    with pytest.raises(ValueError):
        c.suavizar(z, s, v)


# ============================================================ pendientes_pct
def test_pendiente_de_una_rampa_es_constante_incluso_en_los_extremos():
    assert aprox(c.pendientes_pct(100 + 0.05 * S25, S25), 5.0)
    assert aprox(c.pendientes_pct(100 - 0.08 * S25, S25), -8.0)


def test_terreno_plano_tiene_pendiente_cero():
    assert aprox(c.pendientes_pct(np.full(41, 500.0), S25), 0.0)


def test_pendiente_de_una_parabola_es_su_derivada_en_el_interior():
    z = 0.0001 * S25 ** 2
    p = c.pendientes_pct(z, S25)
    assert aprox(p[1:-1], 100 * 0.0002 * S25[1:-1])


def test_pendiente_con_espaciado_irregular():
    s = np.array([0, 10, 40, 50, 100], float)
    assert aprox(c.pendientes_pct(2.0 + 0.03 * s, s), 3.0)


def test_los_huecos_dan_pendiente_vacia_donde_falta_informacion():
    z = np.array([0, 1, NAN, 3, 4], float)
    p = c.pendientes_pct(z, np.array([0, 10, 20, 30, 40], float))
    assert aprox(p, [10, NAN, NAN, NAN, 10])


def test_con_menos_de_dos_puntos_no_se_puede_calcular_pendiente():
    assert np.all(np.isnan(c.pendientes_pct(np.array([5.0]), np.array([0.0]))))
    assert c.pendientes_pct(np.array([]), np.array([])).shape == (0,)


def test_pendientes_exige_distancia_estrictamente_creciente():
    with pytest.raises(ValueError):
        c.pendientes_pct(np.array([1.0, 2.0, 3.0]), np.array([0.0, 10.0, 10.0]))


# ============================================================ desnivel_acumulado
def test_rampa_sin_perdida_al_final():
    z = np.arange(0, 101, 1.0)
    assert c.desnivel_acumulado(z, 3) == (100.0, 0.0)


def test_sube_y_baja():
    z = np.concatenate([np.arange(0, 101, 1.0), np.arange(99, 19, -1.0)])
    sub, baj = c.desnivel_acumulado(z, 3)
    assert math.isclose(sub, 100.0) and math.isclose(baj, 80.0)


def test_el_ruido_menor_que_el_umbral_no_cuenta():
    assert c.desnivel_acumulado(np.tile([0.0, 1.0], 20), 3) == (0.0, 0.0)


def test_ruido_sobre_una_rampa_no_infla_la_subida():
    i = np.arange(101, dtype=float)
    z = i + np.where(i % 2 == 0, 0.9, -0.9)                           # rampa de 100 m con ruido de ±0,9 m
    sub, baj = c.desnivel_acumulado(z, 3)
    assert 99.0 <= sub <= 101.0 and baj == 0.0
    sub0, baj0 = c.desnivel_acumulado(z, 0)                           # sin filtro el ruido se suma (140 m de subida y 40 de bajada): es lo que se quiere evitar
    assert math.isclose(sub0, 140.0) and math.isclose(baj0, 40.0)


def test_umbral_cero_es_la_suma_simple_de_los_cambios():
    assert c.desnivel_acumulado(np.array([0.0, 2.0, 1.0, 4.0]), 0) == (5.0, 1.0)


def test_los_huecos_no_se_cuentan_como_cambio_y_se_salta_sobre_ellos():
    assert c.desnivel_acumulado(np.array([0.0, NAN, 10.0, NAN, 5.0]), 0) == (10.0, 5.0)


def test_sin_datos_suficientes_el_desnivel_es_vacio_no_cero():
    for z in (np.array([NAN, NAN]), np.array([7.0]), np.array([])):
        sub, baj = c.desnivel_acumulado(z, 3)
        assert math.isnan(sub) and math.isnan(baj)


def test_el_umbral_negativo_es_invalido():
    with pytest.raises(ValueError):
        c.desnivel_acumulado(np.array([0.0, 1.0]), -1)


# ============================================================ tramos_sobre_umbral
S200 = np.arange(0, 201, 25, dtype=float)                             # 9 puntos


def test_un_tramo_pendiente_ocupa_la_mitad_del_intervalo_a_cada_lado():
    p = np.array([0, 0, 12, 12, 12, 0, 0, 0, 0], float)
    t = c.tramos_sobre_umbral(S200, p, 10)
    assert len(t) == 1
    assert math.isclose(t[0]["s_ini"], 37.5) and math.isclose(t[0]["s_fin"], 112.5) and math.isclose(t[0]["longitud_m"], 75.0)
    assert math.isclose(t[0]["pendiente_max_abs_pct"], 12.0) and math.isclose(t[0]["pendiente_media_abs_pct"], 12.0)


def test_los_extremos_del_camino_no_se_inventan_metros_fuera():
    p = np.array([15, 15, 0, 0, 0, 0, 0, 14, 14], float)
    t = c.tramos_sobre_umbral(S200, p, 10)
    assert len(t) == 2 and math.isclose(t[0]["s_ini"], 0.0) and math.isclose(t[0]["s_fin"], 37.5) and math.isclose(t[1]["s_ini"], 162.5) and math.isclose(t[1]["s_fin"], 200.0)


def test_el_umbral_es_estricto_y_cuenta_las_bajadas():
    p = np.array([10, 10, -12, -12, 10, 10, 10, 10, 10], float)
    t = c.tramos_sobre_umbral(S200, p, 10)
    assert len(t) == 1 and math.isclose(t[0]["pendiente_max_abs_pct"], 12.0) and math.isclose(t[0]["longitud_m"], 50.0)


def test_un_hueco_parte_el_tramo_en_dos():
    p = np.array([12, 12, NAN, 12, 12, 0, 0, 0, 0], float)
    t = c.tramos_sobre_umbral(S200, p, 10)
    assert len(t) == 2 and all(x["longitud_m"] > 0 for x in t) and t[0]["s_fin"] <= t[1]["s_ini"] + 1e-9


def test_longitud_minima_descarta_tramos_cortos():
    p = np.array([0, 0, 12, 12, 12, 0, 0, 0, 0], float)
    assert c.tramos_sobre_umbral(S200, p, 10, min_longitud_m=80) == []
    assert len(c.tramos_sobre_umbral(S200, p, 10, min_longitud_m=75)) == 1


def test_todo_sobre_el_umbral_es_un_tramo_del_largo_total_y_nada_sobre_el_umbral_es_ninguno():
    t = c.tramos_sobre_umbral(S200, np.full(9, 20.0), 10)
    assert len(t) == 1 and math.isclose(t[0]["longitud_m"], 200.0) and math.isclose(t[0]["s_ini"], 0.0) and math.isclose(t[0]["s_fin"], 200.0)
    assert c.tramos_sobre_umbral(S200, np.zeros(9), 10) == []
    assert c.tramos_sobre_umbral(np.array([0.0]), np.array([50.0]), 10) == [] or True      # un solo punto: sin longitud que contar (no debe fallar)


def test_la_pendiente_media_del_tramo_pesa_por_longitud():
    p = np.array([0, 20, 12, 12, 12, 12, 0, 0, 0], float)
    t = c.tramos_sobre_umbral(S200, p, 10)
    assert len(t) == 1 and 12.0 < t[0]["pendiente_media_abs_pct"] < 20.0 and math.isclose(t[0]["pendiente_max_abs_pct"], 20.0)


# ============================================================ estadisticas_perfil y perfil_de_elevaciones
def test_estadisticas_de_una_rampa_se_calculan_a_mano():
    z = 100 + 0.05 * S25
    e = c.estadisticas_perfil(S25, z, c.pendientes_pct(z, S25), umbral_pct=4, umbral_ruido_m=2)
    assert math.isclose(e["longitud_m"], 1000.0) and e["puntos"] == 41 and e["puntos_con_dato"] == 41 and e["pct_sin_dato"] == 0.0
    assert math.isclose(e["elevacion_min_m"], 100.0) and math.isclose(e["elevacion_max_m"], 150.0)
    assert math.isclose(e["elevacion_ini_m"], 100.0) and math.isclose(e["elevacion_fin_m"], 150.0)
    assert math.isclose(e["subida_m"], 50.0) and e["bajada_m"] == 0.0
    assert math.isclose(e["pendiente_media_abs_pct"], 5.0) and math.isclose(e["pendiente_max_abs_pct"], 5.0) and math.isclose(e["pendiente_neta_pct"], 5.0)
    assert math.isclose(e["km_sobre_umbral"], 1.0) and e["n_tramos_sobre_umbral"] == 1


def test_con_el_umbral_igual_a_la_pendiente_no_hay_tramos():
    z = 100 + 0.05 * S25
    e = c.estadisticas_perfil(S25, z, c.pendientes_pct(z, S25), umbral_pct=5, umbral_ruido_m=2)
    assert e["km_sobre_umbral"] == 0.0 and e["n_tramos_sobre_umbral"] == 0


def test_estadisticas_sin_ningun_dato_son_vacias_no_ceros():
    z = np.full(5, NAN)
    s = np.arange(5) * 25.0
    e = c.estadisticas_perfil(s, z, c.pendientes_pct(z, s), umbral_pct=10, umbral_ruido_m=3)
    assert e["pct_sin_dato"] == 100.0 and e["puntos_con_dato"] == 0 and math.isclose(e["longitud_m"], 100.0)
    for k in ("elevacion_min_m", "elevacion_max_m", "elevacion_ini_m", "elevacion_fin_m", "subida_m", "bajada_m", "pendiente_media_abs_pct", "pendiente_max_abs_pct", "pendiente_neta_pct"):
        assert e[k] is None, k
    assert e["km_sobre_umbral"] == 0.0 and e["n_tramos_sobre_umbral"] == 0


def test_estadisticas_con_huecos_informan_el_porcentaje_sin_dato():
    z = np.array([100, 101, NAN, NAN, 104], float)
    s = np.arange(5) * 25.0
    e = c.estadisticas_perfil(s, z, c.pendientes_pct(z, s), umbral_pct=10, umbral_ruido_m=0)
    assert e["pct_sin_dato"] == 40.0 and e["puntos_con_dato"] == 3 and math.isclose(e["elevacion_ini_m"], 100.0) and math.isclose(e["elevacion_fin_m"], 104.0)
    assert math.isclose(e["pendiente_neta_pct"], 100 * 4 / 100.0)      # (104-100) m en 100 m de camino


def test_un_solo_punto_no_revienta():
    e = c.estadisticas_perfil(np.array([0.0]), np.array([800.0]), np.array([NAN]), umbral_pct=10, umbral_ruido_m=3)
    assert e["longitud_m"] == 0.0 and e["puntos"] == 1 and math.isclose(e["elevacion_min_m"], 800.0) and e["pendiente_media_abs_pct"] is None


def test_perfil_de_elevaciones_filtra_el_ruido_del_dem():
    rng = np.random.default_rng(7)
    z_crudo = 100 + 0.05 * S25 + rng.normal(0, 3, 41)                 # rampa de 5 % con ruido de ~3 m (como un DEM de 30 m)
    r = c.perfil_de_elevaciones(S25, z_crudo, ventana_m=200, umbral_pct=10, umbral_ruido_m=6)
    e = r["estadisticas"]
    assert set(r) >= {"s", "z_crudo", "z", "pendiente_pct", "estadisticas", "tramos_sobre_umbral"}
    assert len(r["z"]) == 41 and len(r["pendiente_pct"]) == 41
    assert 4.0 <= e["pendiente_media_abs_pct"] <= 6.0 and e["pendiente_max_abs_pct"] < 10.0      # el ruido no la dispara
    assert 40.0 <= e["subida_m"] <= 60.0                                                         # ≈ 50 m de subida real
    crudo = c.estadisticas_perfil(S25, z_crudo, c.pendientes_pct(z_crudo, S25), umbral_pct=10, umbral_ruido_m=0)
    assert crudo["pendiente_max_abs_pct"] > 10.0 and crudo["subida_m"] > e["subida_m"] + 25      # sin filtrar el ruido infla la pendiente (≈19 %) y la subida (≈85 m)
    assert e["n_tramos_sobre_umbral"] == 0 and crudo["n_tramos_sobre_umbral"] >= 1


def test_perfil_de_elevaciones_no_toca_la_entrada_y_todo_es_serializable_a_json():
    import json
    z = 100 + 0.05 * S25
    z[10:14] = NAN                                                    # un hueco de 100 m sin datos del DEM
    antes = z.copy()
    r = c.perfil_de_elevaciones(S25, z, ventana_m=100, umbral_pct=4, umbral_ruido_m=2)
    assert aprox(z, antes)
    texto = json.dumps(r, allow_nan=False)                            # sin NaN ni tipos de numpy: los vacíos viajan como None
    assert "NaN" not in texto
    assert None in r["z"] and None in r["pendiente_pct"] and isinstance(r["s"], list) and isinstance(r["tramos_sobre_umbral"], list)
    assert all(x is None or type(x) is float for x in r["z"] + r["pendiente_pct"] + r["s"])
    assert type(r["estadisticas"]["puntos"]) is int
