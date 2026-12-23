"""Ciclo del proyecto: puertas de aprobación y seguimiento."""
import pytest

from app.lifecycle import gates


def req(cfg, hasta_puerta):
    ids = []
    for p in gates.puertas_en_orden(cfg):
        ids += [r["id"] for r in p["requisitos"]]
        if p["id"] == hasta_puerta:
            return ids


def test_orden_de_puertas(cfg):
    p = gates.puertas_en_orden(cfg["ciclo"])
    assert [x["id"] for x in p] == ["G1", "G2", "G3", "G4", "G5", "G6", "G7"]
    assert [x["fase"] for x in p] == ["inicio"] * 4 + ["ejecucion"] * 2 + ["cierre"]
    todos = [r["id"] for x in p for r in x["requisitos"]]
    assert len(todos) == len(set(todos))


def test_estados_de_puerta(cfg):
    c = cfg["ciclo"]
    ev = gates.evaluar_puertas({}, c)
    assert [p["estado"] for p in ev["puertas"]] == ["pendiente"] + ["bloqueada"] * 6
    assert ev["etapa_actual"] == "idea" and ev["siguiente_puerta"] == "G1" and not ev["cerrado"]
    ev = gates.evaluar_puertas({"requisitos_cumplidos": req(c, "G2"), "aprobaciones": {"G1": {"fecha": "2026-01-01", "rol": "x"}}}, c)
    assert [p["estado"] for p in ev["puertas"]][:3] == ["aprobada", "lista", "bloqueada"]
    assert ev["fase_actual"] == "inicio" and ev["etapa_actual"] == "perfil"


def test_aprobar_respeta_orden_y_requisitos(cfg):
    c = cfg["ciclo"]
    p = {"requisitos_cumplidos": ["problema"]}
    with pytest.raises(ValueError, match="faltan requisitos"):
        gates.aprobar_puerta(p, "G1", "técnico", c)
    p = gates.marcar_requisito(p, "condicion", True, c)
    with pytest.raises(ValueError, match="puerta anterior"):
        gates.aprobar_puerta(p, "G2", "técnico", c)
    p2 = gates.aprobar_puerta(p, "G1", "técnico", c, fecha="2026-03-01")
    assert p2["aprobaciones"]["G1"] == {"fecha": "2026-03-01", "rol": "técnico"} and "aprobaciones" not in p   # no muta
    with pytest.raises(ValueError, match="ya está aprobada"):
        gates.aprobar_puerta(p2, "G1", "técnico", c)
    with pytest.raises(ValueError):
        gates.aprobar_puerta(p2, "G99", "técnico", c)
    with pytest.raises(ValueError, match="ya fue aprobada"):
        gates.marcar_requisito(p2, "problema", False, c)
    with pytest.raises(ValueError):
        gates.marcar_requisito(p2, "inventado", True, c)


def test_recorrido_completo_hasta_cierre(cfg):
    c = cfg["ciclo"]
    p = {"requisitos_cumplidos": req(c, "G7")}
    for g in ["G1", "G2", "G3", "G4", "G5", "G6", "G7"]:
        p = gates.aprobar_puerta(p, g, "comité", c)
    ev = gates.evaluar_puertas(p, c)
    assert ev["cerrado"] and ev["fase_actual"] == "cerrado" and ev["inconsistencias"] == []


def test_inconsistencia_si_se_aprobo_sin_requisitos(cfg):
    ev = gates.evaluar_puertas({"aprobaciones": {"G1": {"fecha": "2026-01-01", "rol": "x"}}}, cfg["ciclo"])
    assert ev["inconsistencias"]


def test_seguimiento_valor_ganado(cfg):
    s = gates.seguimiento({"presupuesto": 1000, "costo_real": 600, "avance_fisico_pct": 50, "avance_programado_pct": 70}, cfg["ciclo"])
    assert s["valor_ganado"] == 500 and s["cpi"] == pytest.approx(0.83) and s["spi"] == pytest.approx(0.71)
    assert s["costo_proyectado"] == pytest.approx(1000 / 0.83, abs=0.01) and s["avance_financiero_pct"] == 60
    assert len(s["alertas"]) == 2
    ok = gates.seguimiento({"presupuesto": 1000, "costo_real": 480, "avance_fisico_pct": 50, "avance_programado_pct": 50}, cfg["ciclo"])
    assert ok["alertas"] == [] and ok["cpi"] > 1
    vacio = gates.seguimiento({}, cfg["ciclo"])
    assert vacio["cpi"] is None and vacio["spi"] is None and vacio["alertas"] == []
