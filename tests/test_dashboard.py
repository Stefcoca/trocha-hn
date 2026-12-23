"""Dashboard de un punto de estudio: agrega y enlaza lo del pipeline, con la fuente de cada bloque y sin inventar datos faltantes."""
import copy
import dataclasses
import json
import math

import numpy as np
import pandas as pd
import pytest

from app.data.backends import LocalBackend
from app.integrations import planos
from app.lifecycle import dashboard as dash
from app.norms import registry

IDS = ["P-001", "P-002", "P-003", "P-004", "P-005"]


@pytest.fixture(scope="module")
def proyectos():
    from tests.conftest import ROOT
    return {p["id"]: p for p in LocalBackend(real_dir=ROOT / "tests" / "_sin_datos_reales").leer_proyectos()}


def _con_tramos(resultado, T):
    """Copia del resultado con otra tabla de tramos, para probar casos límite sin tocar el pipeline."""
    return dataclasses.replace(resultado, tramos=T)


def _sin_nan(obj, ruta="raiz"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            _sin_nan(v, f"{ruta}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _sin_nan(v, f"{ruta}[{i}]")
    elif isinstance(obj, float):
        assert not (math.isnan(obj) or math.isinf(obj)), f"NaN/inf en {ruta}"


# ---------------------------------------------------------------- forma y coherencia con lo que ya existe
@pytest.mark.parametrize("pid", IDS)
def test_cada_proyecto_arma_todas_las_secciones(resultado, proyectos, pid):
    d = dash.construir(proyectos[pid], resultado)
    assert d["sin_tramos"] is False and d["tramos"]
    for sec in ("resumen", "condicion", "tratamiento_costo", "clima_ambiente", "beneficiarios_territorio", "mantenimiento", "prioridad", "criterios", "cadena"):
        assert d[sec], sec
    _sin_nan(json.loads(json.dumps(d, default=lambda o: o.item() if hasattr(o, "item") else str(o))))


@pytest.mark.parametrize("pid", IDS)
def test_los_tramos_son_los_mismos_que_usa_el_resto_del_sistema(resultado, proyectos, pid):
    d = dash.construir(proyectos[pid], resultado)
    assert [t["tramo_id"] for t in d["tramos"]] == sorted(planos.tramos_del_proyecto(proyectos[pid], resultado.tramos),
                                                          key=lambda i: float(resultado.tramos.set_index("tramo_id").at[i, "km_ini"]))
    T = resultado.tramos[resultado.tramos.tramo_id.isin(planos.tramos_del_proyecto(proyectos[pid], resultado.tramos))]
    assert d["resumen"]["tramos"] == len(T) and d["resumen"]["longitud_km"] == pytest.approx(T.longitud_m.sum() / 1000, abs=0.01)
    assert d["resumen"]["costo_estimado_sistema"] == pytest.approx(T.costo_total.fillna(0).sum(), abs=1)


def test_las_fases_del_ciclo_de_los_proyectos_se_conservan(resultado, proyectos):
    fases = {dash.construir(p, resultado)["ciclo"]["fase_actual"] for p in proyectos.values()}
    assert fases == {"inicio", "ejecucion", "cierre"}            # incluye el proyecto cerrado


# ---------------------------------------------------------------- agregación ponderada por longitud
def test_el_indice_medio_pesa_por_longitud_no_es_un_promedio_simple(resultado, proyectos):
    p = proyectos["P-001"]
    T = resultado.tramos.copy()
    ids = planos.tramos_del_proyecto(p, T)
    T.loc[T.tramo_id == ids[0], ["indice_condicion", "longitud_m"]] = [100.0, 3000.0]      # un tramo largo y bueno
    T.loc[T.tramo_id.isin(ids[1:]), "indice_condicion"] = 0.0                              # el resto, malo y de 500 m
    sel = T[T.tramo_id.isin(ids)]
    esperado = 100.0 * 3000 / sel.longitud_m.sum()
    d = dash.construir(p, _con_tramos(resultado, T))
    assert d["resumen"]["indice_condicion_medio"] == pytest.approx(esperado, abs=0.1)
    assert d["resumen"]["indice_condicion_medio"] != pytest.approx(sel.indice_condicion.mean(), abs=0.5)
    assert "ponderada por la longitud" in d["metodo_agregacion"]


# ---------------------------------------------------------------- datos faltantes: no se inventan
def test_tramos_sin_inspeccion_se_informan_y_no_cuentan_como_cero(resultado, proyectos):
    p = proyectos["P-001"]
    T = resultado.tramos.copy()
    ids = planos.tramos_del_proyecto(p, T)
    ya_faltaban = set(T[T.tramo_id.isin(ids) & T.indice_condicion.isna()].tramo_id)          # la maqueta ya trae tramos sin inspección
    assert ya_faltaban, "el caso natural debe existir en la maqueta"
    malos = [i for i in ids if i not in ya_faltaban][:2]
    T.loc[T.tramo_id.isin(malos), ["indice_condicion", "costo_total", "tratamiento", "tratamiento_nombre"]] = np.nan
    T.loc[T.tramo_id.isin(malos), "categoria_condicion"] = "sin_dato"
    d = dash.construir(p, _con_tramos(resultado, T))
    faltan = ya_faltaban | set(malos)
    assert set(d["resumen"]["tramos_sin_inspeccion"]) == faltan and d["resumen"]["tramos_inspeccionados"] == len(ids) - len(faltan)
    assert set(d["condicion"]["sin_inspeccion"]) == faltan
    assert any(c["categoria"] == "sin_dato" and c["tramos"] == len(faltan) for c in d["condicion"]["por_categoria"])
    assert any(a["seccion"] == "condicion" and "sin inspección" in a["mensaje"] for a in d["alertas"])
    resto = T[T.tramo_id.isin(ids) & ~T.tramo_id.isin(faltan)]
    assert d["resumen"]["indice_condicion_medio"] == pytest.approx((resto.indice_condicion * resto.longitud_m).sum() / resto.longitud_m.sum(), abs=0.1)
    _sin_nan(json.loads(json.dumps(d, default=lambda o: o.item() if hasattr(o, "item") else str(o))))


def test_si_ningun_tramo_tiene_inspeccion_no_hay_division_por_cero(resultado, proyectos):
    p = proyectos["P-002"]
    T = resultado.tramos.copy()
    ids = planos.tramos_del_proyecto(p, T)
    T.loc[T.tramo_id.isin(ids), ["indice_condicion", "costo_total", "tratamiento", "tratamiento_nombre"]] = np.nan
    T.loc[T.tramo_id.isin(ids), "categoria_condicion"] = "sin_dato"
    d = dash.construir(p, _con_tramos(resultado, T))
    assert d["resumen"]["indice_condicion_medio"] is None and d["condicion"]["indice_medio"] is None
    assert d["resumen"]["costo_estimado_sistema"] == 0 and d["tratamiento_costo"]["por_tratamiento"] == []
    assert next(n for n in d["cadena"] if n["id"] == "condicion")["valor"] is None
    assert next(n for n in d["cadena"] if n["id"] == "tratamiento")["valor"] is None


def test_proyecto_sin_tramos_en_el_sistema_no_revienta_y_lo_dice(resultado, proyectos):
    fuera = {**proyectos["P-001"], "km_ini": 900.0, "km_fin": 905.0}
    d = dash.construir(fuera, resultado)
    assert d["sin_tramos"] is True and d["tramos"] == [] and d["resumen"] is None and d["cadena"] == []
    assert d["alertas"][0]["nivel"] == "alto" and "no contiene tramos" in d["alertas"][0]["mensaje"]
    assert d["ciclo"]["puertas"]                                  # el ciclo se puede gestionar aunque no haya tramos
    inexistente = dash.construir({**proyectos["P-001"], "carretera_id": "NO-EXISTE"}, resultado)
    assert inexistente["sin_tramos"] is True


# ---------------------------------------------------------------- presupuesto: nulo, cero y excedido
def test_presupuesto_nulo_cero_y_excedido(resultado, proyectos):
    base = proyectos["P-001"]
    sin = dash.construir({**base, "presupuesto": None}, resultado)
    assert sin["resumen"]["diferencia_vs_presupuesto"] is None and any("no tiene presupuesto" in a["mensaje"] for a in sin["alertas"])
    cero = dash.construir({**base, "presupuesto": 0}, resultado)                 # cero NO es «sin definir»: el costo lo supera
    assert cero["resumen"]["diferencia_vs_presupuesto"] == -cero["resumen"]["costo_estimado_sistema"]
    assert any(a["nivel"] == "alto" and "supera el presupuesto" in a["mensaje"] for a in cero["alertas"])
    holgado = dash.construir({**base, "presupuesto": 1e12}, resultado)
    assert holgado["resumen"]["diferencia_vs_presupuesto"] > 0 and not any("supera" in a["mensaje"] for a in holgado["alertas"])


def test_rango_de_km_en_el_borde_de_un_tramo(resultado, proyectos):
    T = resultado.tramos
    t = T[T.carretera_id == "RD01"].sort_values("km_ini")
    a, b = t.iloc[2], t.iloc[3]
    p = {**proyectos["P-003"], "carretera_id": "RD01", "km_ini": float(a.km_ini), "km_fin": float(a.km_fin)}      # exactamente un tramo
    assert [x["tramo_id"] for x in dash.construir(p, resultado)["tramos"]] == [a.tramo_id]
    assert b.tramo_id not in [x["tramo_id"] for x in dash.construir(p, resultado)["tramos"]]


# ---------------------------------------------------------------- siempre la fuente
@pytest.mark.parametrize("pid", IDS)
def test_toda_cifra_trae_estado_y_fuente_y_lo_referenciado_nunca_va_sin_fuente(resultado, proyectos, pid):
    d = dash.construir(proyectos[pid], resultado)
    for n in d["cadena"]:
        assert n["origen"], n["id"]
        for o in n["origen"]:
            assert {"estado", "fuente"} <= set(o), (n["id"], o)
            assert o["estado"] != "referenciado" or o["fuente"], (n["id"], o)
    for sec in ("condicion", "tratamiento_costo", "clima_ambiente", "beneficiarios_territorio"):
        for o in d[sec]["origen"]:
            assert {"estado", "fuente"} <= set(o), (sec, o)
    assert all({"estado_costo", "fuente_costo"} <= set(a) for a in d["tratamiento_costo"]["partidas"])
    assert all({"estado", "fuente"} <= set(e) for e in d["clima_ambiente"]["escenarios_riesgo"])
    assert all({"estado", "fuente"} <= set(c) for c in d["prioridad"]["desglose"])
    assert {"estado", "fuente"} <= set(d["origen_ciclo"])


@pytest.mark.parametrize("pid", IDS)
def test_las_fuentes_citadas_existen_y_lo_sin_fuente_se_declara(resultado, proyectos, pid):
    d = dash.construir(proyectos[pid], resultado)
    ids = {n["id"] for n in registry.normativas()}
    assert d["fuentes"] and all(f["id"] in ids and f["nombre"] and f["verificacion"] for f in d["fuentes"])
    declaradas = {f["id"] for f in d["fuentes"]}
    for n in d["cadena"]:
        for o in n["origen"]:
            if o["fuente"] and o["fuente"] in ids:
                assert o["fuente"] in declaradas
    # los orígenes de la cadena sin fuente quedan listados, no escondidos
    assert d["sin_fuente"] == [f"{n['nombre']} · {o.get('nombre') or 'valor'}" for n in d["cadena"] for o in n["origen"] if not o.get("fuente")]
    assert d["sin_fuente"], "la maqueta tiene supuestos sin fuente: el dashboard debe mostrarlos"


# ---------------------------------------------------------------- cadena de factores
def test_la_cadena_enlaza_los_factores_y_cada_nodo_lleva_a_una_seccion(resultado, proyectos):
    d = dash.construir(proyectos["P-001"], resultado)
    nodos = {n["id"]: n for n in d["cadena"]}
    assert {"condicion", "tratamiento", "costo", "beneficiarios", "riesgo", "ambiental", "prioridad", "ciclo"} == set(nodos)
    assert nodos["tratamiento"]["depende_de"] == ["condicion"] and nodos["costo"]["depende_de"] == ["tratamiento"]
    assert set(nodos["prioridad"]["depende_de"]) == {c["criterio"] for c in d["prioridad"]["desglose"]}
    assert {"prioridad", "costo"} <= set(nodos["ciclo"]["depende_de"])
    for n in nodos.values():
        assert n["seccion"] in ("condicion", "tratamiento", "beneficiarios", "clima", "prioridad", "ciclo")
        for destino in n["alimenta"]:
            assert destino in nodos


def test_el_desglose_suma_el_puntaje_base_y_la_prioridad_final_incluye_el_factor_de_necesidad(resultado, proyectos):
    d = dash.construir(proyectos["P-002"], resultado)
    pr = d["prioridad"]
    assert sum(c["aporte"] for c in pr["desglose"]) == pytest.approx(pr["puntaje_base"], abs=0.3)
    assert pr["valor"] < pr["puntaje_base"] and 0 < pr["factor_necesidad"] < 1          # el factor de necesidad reduce el puntaje base
    assert "no la prioridad final" in pr["formula"]
    o = pr["origen_modulacion"]
    assert {"estado", "fuente", "piso"} <= set(o) and o["estado"] in ("supuesto", "referenciado", "decision_usuaria")
    nodo = next(n for n in d["cadena"] if n["id"] == "prioridad")
    assert any("Factor de necesidad" in x["nombre"] for x in nodo["origen"]) and "factor de necesidad" in nodo["detalle"]


# ---------------------------------------------------------------- criterios por fuente (balasto / conformación)
def test_los_criterios_aplican_solo_si_el_tratamiento_usa_balasto_o_conformacion(resultado, proyectos):
    regravado = dash.construir(proyectos["P-001"], resultado)["criterios"]
    assert regravado["aplica"] and [b["bloque"] for b in regravado["bloques"]] == ["balasto", "conformacion"] and regravado["perfil_activo"] == "sieca_2023"
    assert all(p["fuente"] and p["referencia"] for b in regravado["bloques"] for p in b["perfiles"])
    reconf = dash.construir({**proyectos["P-001"], "tratamiento": "np_reconformacion"}, resultado)["criterios"]
    assert [b["bloque"] for b in reconf["bloques"]] == ["conformacion"]
    otro = dash.construir(proyectos["P-004"], resultado)["criterios"]
    assert otro["aplica"] is False and "no usa los criterios" in otro["motivo"] and otro["bloques"] == []
    sin_trat = dash.construir({**proyectos["P-001"], "tratamiento": None}, resultado)["criterios"]
    assert sin_trat["aplica"] is False


# ---------------------------------------------------------------- territorio y vulnerabilidad municipal
def test_municipios_se_unen_a_la_vulnerabilidad_y_sin_ella_se_declara(resultado, proyectos):
    p = proyectos["P-001"]
    sel = resultado.tramos[resultado.tramos.tramo_id.isin(planos.tramos_del_proyecto(p, resultado.tramos))]
    cods = sorted(sel.codigo_municipio.unique())
    filas = [{"codigo": c, "vulnerabilidad": 55.5, "categoria": "alta", "posicion": 3, "confianza_datos_pct": 60.0} for c in cods]
    con = dash.construir(p, resultado, filas)["beneficiarios_territorio"]
    assert con["vulnerabilidad_disponible"] is True and all(m["vulnerabilidad"]["indice"] == 55.5 for m in con["municipios"])
    assert sorted(m["codigo"] for m in con["municipios"]) == cods
    assert sum(m["km_en_proyecto"] for m in con["municipios"]) == pytest.approx(sel.longitud_m.sum() / 1000, abs=0.05)
    sin = dash.construir(p, resultado, None)["beneficiarios_territorio"]
    assert sin["vulnerabilidad_disponible"] is False and all(m["vulnerabilidad"] is None for m in sin["municipios"])
    parcial = dash.construir(p, resultado, filas[:1])["beneficiarios_territorio"]            # un municipio sin fila: queda None, no se inventa
    assert any(m["vulnerabilidad"] is None for m in parcial["municipios"]) or len(cods) == 1


# ---------------------------------------------------------------- API
def test_la_lista_de_proyectos_informa_cuantos_tramos_no_tienen_inspeccion(client):
    por_id = {p["id"]: p for p in client.get("/api/proyectos").json()["proyectos"]}
    assert all(isinstance(p["indicadores"]["tramos_sin_inspeccion"], int) for p in por_id.values())
    assert por_id["P-001"]["indicadores"]["tramos_sin_inspeccion"] >= 1                    # la maqueta trae tramos sin inspección en P-001
    dash_ = client.get("/api/proyectos/P-001/dashboard").json()
    assert por_id["P-001"]["indicadores"]["tramos_sin_inspeccion"] == len(dash_["resumen"]["tramos_sin_inspeccion"])


def test_api_dashboard_responde_y_el_404_es_claro(client):
    r = client.get("/api/proyectos/P-004/dashboard")
    assert r.status_code == 200
    j = r.json()
    assert j["proyecto"]["id"] == "P-004" and j["resumen"]["tramos"] == len(j["tramos"]) and j["beneficiarios_territorio"]["vulnerabilidad_disponible"] is True
    assert client.get("/api/proyectos/P-999/dashboard").status_code == 404
    assert "No existe el proyecto" in client.get("/api/proyectos/P-999/dashboard").json()["detail"]


def test_api_dashboard_no_devuelve_nan_ni_infinito(client):
    for pid in IDS:
        texto = client.get(f"/api/proyectos/{pid}/dashboard").text
        assert "NaN" not in texto and "Infinity" not in texto, pid


def test_api_dashboard_refleja_una_aprobacion_hecha_en_el_ciclo(client):
    antes = client.get("/api/proyectos/P-003/dashboard").json()["ciclo"]
    assert antes["siguiente_puerta"] == "G4"
    assert client.post("/api/proyectos/P-003/puertas/G4/aprobar", json={"rol": "comité"}).status_code == 200
    despues = client.get("/api/proyectos/P-003/dashboard").json()["ciclo"]
    assert next(g for g in despues["puertas"] if g["id"] == "G4")["estado"] == "aprobada" and despues["fase_actual"] == "ejecucion"


def test_api_dashboard_guarda_la_vulnerabilidad_en_el_resultado_y_no_la_recalcula(client, monkeypatch):
    from app import api
    client.get("/api/proyectos/P-001/dashboard")                       # calienta la caché
    llamadas = []
    original = api._vulnerabilidad
    monkeypatch.setattr(api, "_vulnerabilidad", lambda *a, **k: llamadas.append(1) or original(*a, **k))
    client.get("/api/proyectos/P-002/dashboard")
    assert llamadas == []
