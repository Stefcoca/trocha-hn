"""Hidrología del terreno: área aportante y altura sobre el drenaje (HAND) con terrenos sintéticos de resultado conocido."""
import numpy as np
import pytest
from affine import Affine

from app.config import cargar_config
from app.terrain import hidrologia as h

DX = DY = 30.0


def valle_en_v(n=21):
    """Un valle con el eje en la columna central que baja de norte a sur: la altura sube hacia los lados y hacia el norte."""
    f, c = np.mgrid[0:n, 0:n]
    return 100 + 5.0 * np.abs(c - n // 2) + 1.0 * (n - 1 - f)


def analizar(dem, umbral=0.01):          # 0,01 km² = ~11 celdas de 30 m
    t = Affine(0.0003, 0, -87.5, 0, -0.0003, 14.2)
    return h.analizar(dem, t, DX, DY, umbral)


def test_el_agua_del_valle_se_junta_en_el_eje_y_el_area_crece_aguas_abajo():
    r = analizar(valle_en_v())
    c = r.z.shape[1] // 2
    assert r.acum[19, c] > r.acum[5, c] > 1                         # más área aportante cuanto más abajo
    assert r.es_cauce[19, c] and not r.es_cauce[19, 2]               # el eje es cauce; la ladera no
    assert r.area_aportante_km2(19, c) == pytest.approx(r.acum[19, c] * 900 / 1e6)
    assert r.acum.sum() > 0 and r.acum[:, c].max() <= r.z.size


def test_hand_es_cero_en_el_cauce_y_crece_hacia_las_laderas():
    r = analizar(valle_en_v())
    c = r.z.shape[1] // 2
    assert r.hand[15, c] == pytest.approx(0)
    assert r.hand[15, c + 2] > r.hand[15, c + 1] > 0                 # a más distancia del eje, más alto sobre el cauce
    assert r.hand[15, c + 4] > r.hand[15, c + 2]                      # y sigue subiendo hacia la cumbre


def test_una_depresion_se_rellena_y_el_agua_sale():
    dem = valle_en_v()
    dem[10, 3] -= 30                                                 # un hoyo en la ladera
    z = h.rellenar_depresiones(dem)
    assert z[10, 3] > dem[10, 3]                                     # se levantó hasta su salida
    d = h.direccion_d8(z, DX, DY)
    assert d[10, 3] >= 0                                             # ya no atrapa el agua


def test_celdas_sin_dato_y_puntos_fuera_son_nan_y_no_cero():
    dem = valle_en_v()
    dem[:, :2] = np.nan
    r = analizar(dem)
    assert np.isnan(r.hand[5, 0]) and r.acum[5, 0] == 0
    assert np.isnan(r.hand_en(-80.0, 14.0))                         # fuera del DEM
    assert r.celda_de(-80.0, 14.0) is None


def test_umbral_invalido_y_ajuste_de_un_cruce_al_cauce_calculado():
    with pytest.raises(ValueError):
        analizar(valle_en_v(), umbral=0)
    r = analizar(valle_en_v())
    c = r.z.shape[1] // 2
    lon, lat = (r.transform @ (c + 2.5, 15.5))                       # un punto a dos columnas del eje
    assert r.cauce_mas_cercano(lon, lat, radio_celdas=3) is not None
    assert r.cauce_mas_cercano(lon, lat, radio_celdas=0) is None     # sin margen no hay cauce en esa celda


def test_el_umbral_de_cauce_esta_declarado_como_supuesto_en_config():
    b = cargar_config()["terreno"]["hidrologia"]
    assert b["estado"] == "supuesto" and b["fuente"] is None and b["umbral_drenaje_km2"] > 0
