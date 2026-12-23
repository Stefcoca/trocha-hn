"""Mantenimiento como ciclo: régimen, necesidad de conservación y plan anual con presupuesto."""
import pandas as pd
import pytest

from app.maintenance import plan as M


def tabla():
    return pd.DataFrame({
        "tramo_id": ["A", "B", "C", "D", "E", "F"],
        "carretera_id": ["R1"] * 6, "nombre": ["x"] * 6, "tratamiento_nombre": ["t"] * 6,
        "longitud_m": [500.0] * 6,
        "regimen_mantenimiento": ["rutinario", "rutinario", "periodico", "periodico", "rehabilitacion", None],
        "ciclo_anios": [1, 1, 4, 8, None, None],
        "costo_total": [100.0, 100.0, 300.0, 500.0, 900.0, 0.0],
        "prioridad": [10.0, 20.0, 50.0, 60.0, 90.0, 5.0],
    })


def test_asignar_regimen_desde_config(cfg):
    ids = pd.Series(["np_rutinario", "np_regravado", "np_mejoramiento", "pav_reconstruccion", None, "inexistente"])
    out = M.asignar_regimen(ids, cfg["mantenimiento"])
    assert list(out.regimen_mantenimiento[:4]) == ["rutinario", "periodico", "mejoramiento", "reconstruccion"]
    assert pd.isna(out.regimen_mantenimiento[4]) and pd.isna(out.regimen_mantenimiento[5])   # sin tratamiento o desconocido: vacío
    assert out.ciclo_anios[1] > 0 and pd.isna(out.ciclo_anios[2])          # el capital no tiene ciclo


def test_toda_la_config_de_tratamientos_tiene_regimen(cfg):
    principales = {t["id"] for t in cfg["tratamientos"]["tratamientos"] if t["superficie"] != "cualquiera"}
    assert principales <= {t["id"] for t in cfg["mantenimiento"]["tratamientos"]}
    for t in cfg["mantenimiento"]["tratamientos"]:
        assert t["regimen"] in M.CONSERVACION + M.CAPITAL, t["id"]
        assert (t["ciclo_anios"] is None) == (t["regimen"] in M.CAPITAL), t["id"]      # solo la conservación tiene ciclo
        assert t["estado"] == "supuesto", t["id"]                                       # nada de esto está validado


def test_resumen_red_separa_conservacion_de_capital():
    r = M.resumen_red(tabla())
    assert r["conservacion_ahora"] == 100 + 100 + 300 + 500
    assert r["conservacion_anual_equivalente"] == pytest.approx(100 + 100 + 300 / 4 + 500 / 8, abs=1)   # se redondea a lempiras enteros
    assert r["capital_pendiente"] == {"tramos": 1, "km": 0.5, "costo": 900.0}
    assert r["sin_tratamiento_o_costo"] == 1                                            # el tramo F no tiene costo


def test_plan_financia_primero_el_rutinario():
    p = M.plan_anual(tabla(), 250)
    assert p["rutinario"]["financiados"] == 2 and p["rutinario"]["costo_financiado"] == 200
    assert p["periodico"]["financiados"] == 0 and p["saldo"] == 50
    assert p["brecha"] == 1000 - 200 and p["capital_fuera_de_conservacion"]["costo"] == 900   # el capital nunca entra


def test_plan_periodico_por_prioridad_y_salta_lo_que_no_cabe():
    p = M.plan_anual(tabla(), 650)                                                     # 200 rutinario + 450 para periódico
    por_id = {x["tramo_id"]: x["financiado"] for x in p["periodico"]["lista"]}
    # D (prioridad 60, costo 500) no cabe en 450; se salta y se financia C (prioridad 50, costo 300)
    assert por_id == {"D": False, "C": True}
    assert p["gasto"] == 500 and p["saldo"] == 150
    assert p["cobertura_pct"] == 50.0


def test_presupuesto_cero_y_presupuesto_sobrado():
    cero = M.plan_anual(tabla(), 0)
    assert cero["gasto"] == 0 and cero["brecha"] == 1000 and cero["cobertura_pct"] == 0.0
    todo = M.plan_anual(tabla(), 10_000)
    assert todo["brecha"] == 0 and todo["cobertura_pct"] == 100.0 and todo["saldo"] == 10_000 - 1000


def test_red_sin_conservacion_no_divide_por_cero():
    t = tabla().assign(regimen_mantenimiento="rehabilitacion", ciclo_anios=None)
    p = M.plan_anual(t, 500)
    assert p["necesidad_conservacion"] == 0 and p["cobertura_pct"] == 100.0 and p["gasto"] == 0


def test_maqueta_tiene_regimen_en_todos_los_tramos_con_obra(resultado):
    T = resultado.tramos
    con_obra = T[T.costo_total.fillna(0) > 0]
    assert con_obra.regimen_mantenimiento.notna().all()
    assert {"rutinario", "periodico"} <= set(con_obra.regimen_mantenimiento)


def test_api_mantenimiento(client):
    d = client.get("/api/mantenimiento").json()
    assert d["plan"]["presupuesto"] == d["presupuesto_por_defecto"]
    assert d["plan"]["gasto"] <= d["plan"]["presupuesto"]
    assert "VENCIDO" in d["sin_historial"] or "vencido" in d["sin_historial"]
    assert all(c["estado"] == "supuesto" for c in d["ciclos"])
    mas = client.get("/api/mantenimiento", params={"presupuesto": 50_000_000}).json()["plan"]
    assert mas["brecha"] == 0 and mas["periodico"]["financiados"] == mas["periodico"]["tramos"]
    assert client.get("/api/mantenimiento", params={"presupuesto": -1}).status_code == 422
