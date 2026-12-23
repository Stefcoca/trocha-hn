"""Índice de condición, reglas de tratamiento y costos."""
import pandas as pd
import pytest

from app.condition import index as cond
from app.costs import estimate


def d(tipo, sev, ext):
    return {"tipo": tipo, "severidad": sev, "extension_pct": ext}


def test_indice_formula(cfg):
    c = cfg["condicion"]
    assert cond.indice_condicion([], "pavimentada", c)[0] == 100
    # bache: peso 1.2 × severidad alta 1.0 × 10 % = 12 ; grieta long.: 0.35 × 0.4 × 20 = 2.8
    indice, desglose = cond.indice_condicion([d("bache", "alta", 10), d("grieta_longitudinal", "baja", 20)], "pavimentada", c)
    assert indice == pytest.approx(85.2)
    assert [x["deduccion"] for x in desglose] == [12.0, 2.8]
    assert cond.indice_condicion([d("bache", "alta", 100), d("piel_cocodrilo", "alta", 100)], "pavimentada", c)[0] == 0   # piso 0
    # un daño de otra superficie se ignora y se marca
    indice, desglose = cond.indice_condicion([d("polvo", "alta", 50)], "pavimentada", c)
    assert indice == 100 and desglose[0]["ignorado"]


def test_severidad_y_extension_empeoran(cfg):
    c = cfg["condicion"]
    f = lambda sev, ext: cond.indice_condicion([d("erosion", sev, ext)], "no_pavimentada", c)[0]
    assert f("baja", 20) > f("media", 20) > f("alta", 20) > f("alta", 40)


def test_categorias(cfg):
    cats = cfg["condicion"]["categorias"]
    assert [cond.categoria(v, cats) for v in (95, 70, 69.9, 45, 30, 10, None)] == ["bueno", "bueno", "regular", "regular", "malo", "muy_malo", "sin_dato"]


def test_asignar_inspecciones_mas_reciente_y_traslape():
    tramos = pd.DataFrame({"tramo_id": ["A-0", "A-500", "A-1000"], "carretera_id": "A", "km_ini": [0, 0.5, 1.0], "km_fin": [0.5, 1.0, 1.5]})
    insp = pd.DataFrame({"inspeccion_id": ["vieja", "nueva", "parcial"], "carretera_id": "A",
                         "km_ini": [0, 0, 1.0], "km_fin": [1.0, 1.0, 1.1], "fecha": ["2025-01-01", "2026-01-01", "2026-06-01"]})
    a = cond.asignar_inspecciones(tramos, insp)
    assert a == {"A-0": "nueva", "A-500": "nueva", "A-1000": "parcial"}     # parcial: única disponible aunque cubra < 50 %
    assert cond.asignar_inspecciones(tramos, insp[insp.carretera_id == "Z"]) == {}


@pytest.mark.parametrize("superficie,indice,danos,attrs,esperado", [
    ("pavimentada", 20, [], {}, "pav_reconstruccion"),
    ("pavimentada", 40, [], {}, "pav_rehabilitacion"),
    ("pavimentada", 60, [], {}, "pav_recapeo"),
    ("pavimentada", 80, [d("piel_cocodrilo", "baja", 25)], {}, "pav_recapeo"),
    ("pavimentada", 90, [d("bache", "media", 1)], {}, "pav_bacheo"),
    ("pavimentada", 95, [d("grieta_transversal", "baja", 8)], {}, "pav_sello_grietas"),
    ("pavimentada", 99, [], {}, "pav_rutinario"),
    ("no_pavimentada", 20, [], {}, "np_mejoramiento"),
    ("no_pavimentada", 60, [d("erosion", "alta", 20)], {}, "np_estabilizacion"),
    ("no_pavimentada", 80, [], {"espesor_grava_cm": 3}, "np_regravado"),
    ("no_pavimentada", 70, [], {"espesor_grava_cm": 12}, "np_reconformacion"),
    ("no_pavimentada", 90, [], {"espesor_grava_cm": 12}, "np_rutinario"),
])
def test_reglas_principales(cfg, superficie, indice, danos, attrs, esperado):
    r = cond.recomendar_tratamiento(superficie, indice, danos, attrs, cfg["tratamientos"])
    assert r["principal"]["tratamiento"] == esperado


def test_reglas_complementarias_y_sin_inspeccion(cfg):
    t = cfg["tratamientos"]
    r = cond.recomendar_tratamiento("no_pavimentada", 60, [d("drenaje_deficiente", "media", 15)], {"alcantarillas_requeridas": 2}, t)
    assert [c["tratamiento"] for c in r["complementarios"]] == ["cunetas", "alcantarilla"]
    # el mejoramiento integral ya incluye drenaje: no se duplican cunetas
    r = cond.recomendar_tratamiento("no_pavimentada", 10, [d("drenaje_deficiente", "alta", 50)], {}, t)
    assert r["principal"]["tratamiento"] == "np_mejoramiento" and r["complementarios"] == []
    assert cond.recomendar_tratamiento("pavimentada", None, [], {}, t) == {"principal": None, "complementarios": []}
    with pytest.raises(ValueError):
        cond.evaluar_condicion({"inventada": 1}, 50, [], {})


def test_costo_por_unidad(cfg):
    t = cfg["tratamientos"]
    cat = estimate.catalogo_tratamientos(t)
    r = cond.recomendar_tratamiento("no_pavimentada", 45, [d("drenaje_deficiente", "alta", 30)], {"alcantarillas_requeridas": 2, "espesor_grava_cm": 2}, t)
    c = estimate.costo_tramo(r, 500, 5.0, {"alcantarillas_requeridas": 2}, t)
    esperado = 0.5 * cat["np_regravado"]["costo_unitario"] + 0.5 * cat["cunetas"]["costo_unitario"] + 2 * cat["alcantarilla"]["costo_unitario"]
    assert c["total"] == pytest.approx(esperado) and c["tipo_obra"] == "mantenimiento"
    # m2: longitud × ancho × extensión del daño que disparó la regla
    r = cond.recomendar_tratamiento("pavimentada", 90, [d("bache", "media", 2)], {}, t)
    c = estimate.costo_tramo(r, 500, 6.5, {}, t)
    assert c["partidas"][0]["cantidad"] == pytest.approx(500 * 6.5 * 0.02)
    assert estimate.costo_tramo({"principal": None, "complementarios": []}, 500, 5, {}, t)["total"] == 0


def test_todos_los_costos_marcados_como_supuesto(cfg):
    assert all(t["estado"] == "supuesto" for t in cfg["tratamientos"]["tratamientos"])


def test_beneficio_costo(cfg):
    e = cfg["economia"]
    assert estimate.valor_presente_anualidad(0, 10) == 10
    assert estimate.valor_presente_anualidad(0.12, 10) == pytest.approx(5.650, abs=1e-3)
    cov = e["costo_operacion_vehicular_hnl_por_veh_km"]["no_pavimentada"]
    bc = estimate.beneficio_costo(100, 1.0, "no_pavimentada", "malo", "mantenimiento", 500000, e)
    assert bc == pytest.approx(100 * 365 * (cov["malo"] - cov["regular"]) * 5.650 / 500000, abs=0.01)
    assert estimate.beneficio_costo(100, 1.0, "no_pavimentada", "bueno", "mantenimiento", 500000, e) == 0   # no empeora
    assert estimate.beneficio_costo(100, 1.0, "pavimentada", "malo", None, 0, e) is None


def test_maqueta_cubre_todas_las_categorias(resultado):
    T = resultado.tramos
    assert set(T.categoria_condicion) == {"bueno", "regular", "malo", "muy_malo", "sin_dato"}
    assert T[T.indice_condicion.isna()].costo_total.sum() == 0          # sin inspección no hay recomendación
    assert (T.costo_total >= 0).all() and T.costo_total.sum() > 0
