"""Vulnerabilidad municipal: normalización, agregación, sensibilidad y prioridad vial."""
import copy

import numpy as np
import pandas as pd
import pytest

from app.vulnerability import index as V


def test_normalizar_metodos_y_sentido():
    s = pd.Series([0, 25, 50, 100, None])
    n = V.normalizar(s, "mayor_peor", "minmax")
    assert list(n[:4]) == [0, 0.25, 0.5, 1] and np.isnan(n.iloc[4])
    assert list(V.normalizar(s, "menor_peor", "minmax")[:4]) == [1, 0.75, 0.5, 0]
    assert list(V.normalizar(pd.Series([7, 7, 7]), "mayor_peor", "minmax")) == [0, 0, 0]
    assert list(V.normalizar(pd.Series([5, 1, 3]), "mayor_peor", "rango")) == [1, 0, 0.5]
    with pytest.raises(ValueError):
        V.normalizar(s, "al_reves")
    with pytest.raises(ValueError):
        V.normalizar(s, "mayor_peor", "zscore")


def test_recorte_de_atipicos():
    s = pd.Series(list(range(1, 100)) + [10_000])          # un atípico enorme
    simple = V.normalizar(s, "mayor_peor", "minmax")
    recortado = V.normalizar(s, "mayor_peor", "minmax_recortado", 5, 95)
    assert simple.iloc[49] < 0.01                          # el atípico aplasta al resto
    assert 0.4 < recortado.iloc[49] < 0.6                  # con recorte, el valor medio queda cerca de 0.5
    assert recortado.max() == 1 and recortado.min() == 0


def cfg_min():
    return {"normalizacion": {"metodo": "minmax", "percentil_inferior": 5, "percentil_superior": 95},
            "agregacion": {"metodo": "media_ponderada"},
            "dimensiones": [
                {"id": "socioeconomica", "nombre": "Socio", "peso": 60, "estado": "supuesto", "indicadores": [
                    {"id": "pobreza", "nombre": "Pobreza", "campo": "pobreza", "sentido": "mayor_peor", "peso": 50},
                    {"id": "ingreso", "nombre": "Ingreso", "campo": "ingreso", "sentido": "menor_peor", "peso": 50}]},
                {"id": "aislamiento", "nombre": "Aislamiento", "peso": 40, "estado": "supuesto", "indicadores": [
                    {"id": "tiempo", "nombre": "Tiempo", "campo": "tiempo", "sentido": "mayor_peor", "peso": 100}]},
                {"id": "productiva", "nombre": "Productiva", "peso": 10, "opcional": True, "estado": "supuesto", "indicadores": [
                    {"id": "cafe", "nombre": "Café", "campo": "cafe", "sentido": "mayor_peor", "peso": 100}]}],
            "categorias": [{"nombre": "alta", "min": 50}, {"nombre": "baja", "min": 0}],
            "sensibilidad": {"simulaciones": 200, "variacion_pesos": 0.5, "top_n": 2, "semilla": 1},
            "prioridad_vial": {"exponentes": {"vulnerabilidad": 1, "brecha": 1, "costo_eficiencia": 0.5}, "piso": 0.05,
                               "campo_poblacion": "poblacion", "campo_costo": "costo"}}


def datos():
    return pd.DataFrame({"pobreza": [80, 40, 0], "ingreso": [1000, 3000, 5000], "tiempo": [120, 0, 60],
                         "poblacion": [1000, 5000, 20000], "costo": [50e6, 5e6, 10e6]}, index=["pobre", "medio", "rico"])


def test_calcular_valores_exactos():
    t, avisos = V.calcular(datos(), cfg_min())
    assert list(t.dim_socioeconomica) == [100, 50, 0] and list(t.dim_aislamiento) == [100, 0, 50]
    assert list(t.vulnerabilidad) == [100.0, 30.0, 20.0]            # 0.6×socio + 0.4×aislamiento
    assert list(t.posicion) == [1, 2, 3] and list(t.categoria) == ["alta", "baja", "baja"]
    assert t.loc["medio", "dimension_principal"] == "socioeconomica" and t.loc["rico", "dimension_principal"] == "aislamiento"
    d = t.loc["medio", "desglose"]
    assert sum(x["aporte"] for x in d) == pytest.approx(30.0) and d[0]["indicadores"][0]["normalizado"] == 0.5
    assert avisos == ["Indicador sin datos: Café (columna 'cafe')"]  # dimensión opcional ausente: no rompe ni pesa


def test_dimension_obligatoria_ausente_avisa_y_renormaliza():
    t, avisos = V.calcular(datos().drop(columns="tiempo"), cfg_min())
    assert any("Dimensión sin datos" in a for a in avisos)
    assert list(t.vulnerabilidad) == [100.0, 50.0, 0.0]             # queda solo la socioeconómica
    with pytest.raises(ValueError):
        V.calcular(datos()[["poblacion"]], cfg_min())


def test_faltantes_por_fila_no_penalizan():
    d = datos()
    d.loc["medio", "ingreso"] = None
    t, _ = V.calcular(d, cfg_min())
    assert t.loc["medio", "dim_socioeconomica"] == 50               # usa solo pobreza para ese municipio


def test_pesos_metodo_y_escenario():
    c = cfg_min()
    t, _ = V.calcular(datos(), c, pesos_dimension={"socioeconomica": 0, "aislamiento": 1})
    assert list(t.vulnerabilidad) == [100.0, 0.0, 50.0]
    with pytest.raises(ValueError):
        V.calcular(datos(), c, pesos_dimension={"socioeconomica": 0, "aislamiento": 0})
    g, _ = V.calcular(datos(), c, metodo_agregacion="geometrica")
    assert g.loc["medio", "vulnerabilidad"] < 30 and g.loc["pobre", "vulnerabilidad"] == 100    # castiga el desequilibrio
    c2 = copy.deepcopy(c)
    c2["dimensiones"][1]["indicadores"][0]["aplica_cambio"] = "cambio"
    base, _ = V.calcular(datos(), c2, escenario={"cambio": 0})
    assert list(base.vulnerabilidad) == [100.0, 30.0, 20.0]


def test_sensibilidad_estable_y_reproducible():
    c = cfg_min()
    s1, s2 = V.sensibilidad(datos(), c), V.sensibilidad(datos(), c)
    assert s1["global"] == s2["global"]                             # misma semilla → mismo resultado
    assert s1["por_unidad"].loc["pobre", "frecuencia_top_n"] == 1.0  # domina en todo: siempre en el top
    assert s1["por_unidad"].loc["pobre", "posicion_p95"] == 1
    assert "pobre" in s1["global"]["robustos_top_n"]
    assert 0 <= s1["global"]["solapamiento_top_n_medio"] <= 1
    sin = V.sensibilidad(datos(), c, variacion=0)
    assert sin["global"]["solapamiento_top_n_medio"] == 1 and sin["global"]["correlacion_rangos_media"] == pytest.approx(1)
    assert list(sin["por_unidad"].posicion_mediana) == [1, 2, 3]
    with pytest.raises(ValueError):
        V.sensibilidad(datos(), c, variacion=1.5)


def test_sensibilidad_detecta_ranking_fragil():
    # dos municipios empatados: cada uno gana en una dimensión → el orden depende de los pesos
    d = pd.DataFrame({"pobreza": [100, 0, 50], "ingreso": [0, 100, 50], "tiempo": [0, 100, 10], "poblacion": 1, "costo": 1.0}, index=["a", "b", "c"])
    c = cfg_min()
    c["dimensiones"][0]["peso"] = c["dimensiones"][1]["peso"] = 50
    c["sensibilidad"]["top_n"] = 1
    s = V.sensibilidad(d, c)
    f = s["por_unidad"].frecuencia_top_n
    assert 0.1 < f["a"] < 0.9 and 0.1 < f["b"] < 0.9 and f["c"] == 0
    assert set(s["global"]["inestables_top_n"]) == {"a", "b"} and s["global"]["robustos_top_n"] == []


def test_prioridad_vial_distinta_de_vulnerabilidad():
    t, _ = V.calcular(datos(), cfg_min())
    p = V.prioridad_vial(t, cfg_min())
    assert p.prioridad_vial.max() == 100 and p.prioridad_vial.between(0, 100).all()
    # 'pobre' es el más vulnerable, pero cerrar su brecha cuesta 50 M para 1,000 personas (20 pers./millón)
    assert p.loc["pobre", "personas_por_millon_hnl"] == 20 and p.loc["rico", "personas_por_millon_hnl"] == 2000
    assert p.loc["pobre", "factor_costo_eficiencia"] == 0.05        # piso
    # 'medio' ya está bien conectado (brecha en el piso): baja aunque sea más vulnerable que 'rico'
    assert p.loc["medio", "factor_brecha"] == 0.05
    assert p.loc["rico", "posicion_vial"] < p.loc["medio", "posicion_vial"]
    sin_costo = V.prioridad_vial(t.drop(columns="costo"), cfg_min())
    assert (sin_costo.factor_costo_eficiencia == 1).all() and not sin_costo.costo_disponible.any()
    with pytest.raises(ValueError):
        V.prioridad_vial(t.drop(columns="dim_aislamiento"), cfg_min())


def test_config_y_maqueta_reales(cfg):
    from app.data.backends import LocalBackend

    v = cfg["vulnerabilidad"]
    assert sum(d["peso"] for d in v["dimensiones"]) == 100
    assert all(sum(i["peso"] for i in d["indicadores"]) == 100 for d in v["dimensiones"])
    b = LocalBackend(real_dir="/no/existe")
    ind = b.leer("indicadores_municipales").set_index("codigo")
    lim = b.leer("limites_admin")
    assert set(ind.index) == set(lim.codigo) and len(ind) >= 30
    campos = {i["campo"] for d in v["dimensiones"] for i in d["indicadores"]}
    assert campos <= set(ind.columns)                               # la maqueta trae todos los indicadores configurados
    t, avisos = V.calcular(ind, v)
    assert avisos == [] and t.vulnerabilidad.between(0, 100).all() and len(set(t.categoria)) >= 4
    s = V.sensibilidad(ind, v, simulaciones=200)
    assert s["global"]["correlacion_rangos_media"] > 0.9
