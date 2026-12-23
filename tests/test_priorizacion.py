"""Priorización multicriterio y selección por presupuesto."""
import pandas as pd
import pytest

from app.prioritization import mcda

CFG = {"criterios": [
    {"id": "cond", "nombre": "Condición", "indicador": "necesidad_condicion", "normalizacion": {"fija": {"min": 0, "max": 1}}, "peso": 60, "estado": "supuesto"},
    {"id": "pob", "nombre": "Población", "indicador": "pob", "normalizacion": "minmax", "peso": 40, "estado": "supuesto"}]}


def tabla():
    return pd.DataFrame({"tramo_id": ["a", "b", "c"], "necesidad_condicion": [0.9, 0.2, 0.5], "pob": [100, 1000, 550]})


def test_normalizar():
    s = pd.Series([10, 20, 30, None])
    assert list(mcda.normalizar_serie(s, "minmax").fillna(-1)) == [0, 0.5, 1, -1]
    assert list(mcda.normalizar_serie(pd.Series([5, 5]), "minmax")) == [0, 0]
    assert list(mcda.normalizar_serie(pd.Series([-10, 50, 500]), {"fija": {"min": 0, "max": 100}})) == [0, 0.5, 1]


def test_puntaje_y_desglose_suman():
    r = mcda.priorizar(tabla(), CFG).set_index("tramo_id")
    assert r.loc["a", "puntaje"] == pytest.approx(54.0)      # 0.9×60 + 0×40
    assert r.loc["b", "puntaje"] == pytest.approx(52.0)      # 0.2×60 + 1×40
    assert r.loc["c", "puntaje"] == pytest.approx(50.0)
    assert list(r.sort_values("posicion").index) == ["a", "b", "c"]
    for _, fila in r.iterrows():
        assert sum(x["aporte"] for x in fila["desglose"]) == pytest.approx(fila["puntaje_base"], abs=0.02)
        assert sum(x["peso_pct"] for x in fila["desglose"]) == pytest.approx(100)


def test_pesos_cambian_el_orden_y_se_validan():
    r = mcda.priorizar(tabla(), CFG, {"cond": 10, "pob": 90})
    assert r.iloc[0]["tramo_id"] == "b"
    with pytest.raises(ValueError):
        mcda.priorizar(tabla(), CFG, {"cond": -1})
    with pytest.raises(ValueError):
        mcda.priorizar(tabla(), CFG, {"cond": 0, "pob": 0})
    with pytest.raises(KeyError):
        mcda.priorizar(tabla().drop(columns="pob"), CFG)


def test_modulacion_por_necesidad():
    cfg = {**CFG, "modulacion_necesidad": {"activa": True, "piso": 0.3}}
    r = mcda.priorizar(tabla(), cfg).set_index("tramo_id")
    assert r.loc["b", "factor_necesidad"] == pytest.approx(0.3 + 0.7 * 0.2)
    assert r.loc["b", "puntaje"] == pytest.approx(52.0 * 0.44, abs=0.01)
    assert r.loc["a", "posicion"] == 1 and r.loc["b", "posicion"] == 3     # el tramo en buen estado baja


def test_presupuesto_voraz_y_estricto():
    rank = pd.DataFrame({"tramo_id": list("abcd"), "costo_total": [60, 50, 30, 0]})
    v = mcda.seleccionar_por_presupuesto(rank, 100, "voraz_con_salto")
    assert list(v.financiado) == [True, False, True, False] and list(v.costo_acumulado) == [60, 60, 90, 90]
    e = mcda.seleccionar_por_presupuesto(rank, 100, "corte_estricto")
    assert list(e.financiado) == [True, False, False, False]
    assert not mcda.seleccionar_por_presupuesto(rank, 0).financiado.any()
    with pytest.raises(ValueError):
        mcda.seleccionar_por_presupuesto(rank, 100, "otro")


def test_config_real_es_consistente(cfg, resultado):
    p = cfg["priorizacion"]
    assert sum(c["peso"] for c in p["criterios"]) == 100
    T = resultado.tramos
    assert all(c["indicador"] in T.columns for c in p["criterios"])
    assert T.prioridad.between(0, 100).all() and sorted(T.posicion) == list(range(1, len(T) + 1))
    # un tramo en muy mal estado debe quedar por encima de la mediana
    assert T[T.categoria_condicion == "muy_malo"].posicion.max() < len(T) / 2
