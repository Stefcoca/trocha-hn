"""Criterios que varían según la fuente: se evalúa contra todas y no se elige ganadora a escondidas."""
import copy

import pytest

from app.norms import criterios as c
from app.norms import registry

SIT, TOMO5, SIECA = "sit_lpr_108_2022", "soptravi_tomo5_1996", "sieca_2023"

# Muestra que cumple las tres fuentes a la vez (cada valor cae dentro del rango más estrecho).
MUESTRA_BUENA = {"ll": 30, "ip": 8, "cbr": 30, "n200_pasa": 12, "n4_pasa": 50, "desgaste_la": 30, "p50mm_pasa": 95}


def _fila(res, perfil, criterio):
    p = next(p for p in res["perfiles"] if p["id"] == perfil)
    return next(f for f in p["criterios"] if f["criterio"] == criterio)


def _veredictos(muestra, cfg):
    return c.evaluar("balasto", muestra, cfg)["veredictos"]


# ---------------------------------------------------------------- estructura y trazabilidad
def test_el_archivo_esta_cargado_y_bien_formado(cfg):
    assert "criterios_normativos" in cfg
    assert c.problemas(cfg) == []
    assert registry.problemas_trazabilidad(cfg) == []
    assert set(c.bloques(cfg)) == {"balasto", "conformacion"}


def test_cada_valor_por_fuente_declara_estado_y_fuente_real(cfg):
    t = [x for x in registry.trazabilidad(cfg) if x["ruta"].startswith("criterios_normativos.")]
    perfiles = [x for x in t if ".perfiles[" in x["ruta"] or ".perfiles." in x["ruta"]]
    assert len(perfiles) == 6                                      # 3 fuentes x 2 bloques
    assert all(x["estado"] == "referenciado" and x["fuente"] and x["fuente_nombre"] for x in perfiles)
    assert not any(x["estado"] == "verificado" for x in t)


def _sin_decidir(cfg):
    cfg2 = copy.deepcopy(cfg)
    cfg2["criterios_normativos"]["perfil_activo"].update(valor=None, estado="supuesto")
    return cfg2


def test_la_fuente_activa_es_sieca_por_decision_provisional_de_la_ingeniera(cfg):
    assert c.perfil_activo(cfg) == SIECA
    activa = next(x for x in registry.trazabilidad(cfg) if x["ruta"] == "criterios_normativos.perfil_activo")
    assert activa["estado"] == "decision_usuaria"
    d = c.decision_activa(cfg)
    assert d["valor"] == SIECA and "PROVISIONAL" in d["nota"] and "NO una validación" in d["nota"]


def test_si_la_ingeniera_no_ha_elegido_no_se_declara_ganadora_ninguna(cfg):
    sin = _sin_decidir(cfg)
    assert c.perfil_activo(sin) is None and c.problemas(sin) == []
    r = c.evaluar("balasto", {**MUESTRA_BUENA, "ip": 10}, sin)
    assert r["resultado_activo"] is None and not any(p["activo"] for p in r["perfiles"])


# ---------------------------------------------------------------- extremos incluidos y excluidos
def test_extremo_excluido_en_la_fuente_que_dice_mayor_de(cfg):
    # SIT: CBR «mayor de 20»; Tomo 5: «mayor que 25». El valor del límite NO cumple.
    r = c.evaluar("balasto", {"cbr": 20}, cfg)
    assert _fila(r, SIT, "cbr")["resultado"] == "no_cumple"
    r = c.evaluar("balasto", {"cbr": 20.01}, cfg)
    assert _fila(r, SIT, "cbr")["resultado"] == "cumple"
    assert _fila(c.evaluar("balasto", {"cbr": 25}, cfg), TOMO5, "cbr")["resultado"] == "no_cumple"


def test_extremo_incluido_donde_la_fuente_dice_no_mayor_de(cfg):
    # LL: SIT «no mayor de 35» (incluye 35); Tomo 5 «menor que 35» (no lo incluye); SIECA «no mayor de 35».
    r = c.evaluar("balasto", {"ll": 35}, cfg)
    assert _fila(r, SIT, "ll")["resultado"] == "cumple"
    assert _fila(r, SIECA, "ll")["resultado"] == "cumple"
    assert _fila(r, TOMO5, "ll")["resultado"] == "no_cumple"
    assert _fila(c.evaluar("balasto", {"ll": 34.9}, cfg), TOMO5, "ll")["resultado"] == "cumple"


def test_rango_con_ambos_extremos_incluidos(cfg):
    for ip, esperado in [(5.9, "no_cumple"), (6, "cumple"), (9, "cumple"), (9.01, "no_cumple")]:
        assert _fila(c.evaluar("balasto", {"ip": ip}, cfg), TOMO5, "ip")["resultado"] == esperado, ip


def test_el_n200_menor_de_18_de_sieca_excluye_el_18(cfg):
    assert _fila(c.evaluar("balasto", {"n200_pasa": 18}, cfg), SIECA, "n200_pasa")["resultado"] == "no_cumple"
    assert _fila(c.evaluar("balasto", {"n200_pasa": 17.9}, cfg), SIECA, "n200_pasa")["resultado"] == "cumple"


def test_el_tamiz_n4_es_un_solo_criterio_aunque_la_sit_lo_diga_como_retenido(cfg):
    # SIT pide 40 a 65 % RETENIDO; Tomo 5 y SIECA piden el que PASA. Se unifican en n4_pasa (pasa = 100 - retenido).
    r = c.evaluar("balasto", {"n4_pasa": 50}, cfg)
    assert all(any(f["criterio"] == "n4_pasa" for f in p["criterios"]) for p in r["perfiles"])
    assert not any(f["criterio"] == "n4_retenido" for p in r["perfiles"] for f in p["criterios"])
    assert "% retenido en el N° 4" in _fila(r, SIT, "n4_pasa")["equivale"]


def test_conversion_retenido_a_pasa_en_los_dos_bordes_de_la_sit(cfg):
    # retenido 40 a 65 incluido  ==  pasa 35 a 60 incluido
    for pasa, esperado in [(34.9, "no_cumple"), (35, "cumple"), (60, "cumple"), (60.1, "no_cumple")]:
        assert _fila(c.evaluar("balasto", {"n4_pasa": pasa}, cfg), SIT, "n4_pasa")["resultado"] == esperado, pasa


def test_dar_el_retenido_calcula_el_pasa_que_piden_las_otras_fuentes(cfg):
    r = c.evaluar("balasto", {"n4_retenido": 50}, cfg)
    assert r["muestra"]["n4_pasa"] == 50
    assert _fila(r, TOMO5, "n4_pasa")["resultado"] == "cumple" and _fila(r, SIT, "n4_pasa")["resultado"] == "cumple"
    assert _fila(c.evaluar("balasto", {"n4_retenido": 40}, cfg), SIT, "n4_pasa")["resultado"] == "cumple"      # borde: retenido 40 = pasa 60
    assert _fila(c.evaluar("balasto", {"n4_retenido": 39}, cfg), SIT, "n4_pasa")["resultado"] == "no_cumple"


def test_pasa_y_retenido_a_la_vez_deben_sumar_100_y_un_perfil_no_puede_tener_ambos(cfg):
    assert c.evaluar("balasto", {"n4_pasa": 60, "n4_retenido": 40}, cfg)["muestra"]["n4_pasa"] == 60
    cfg2 = copy.deepcopy(cfg)
    cfg2["criterios_normativos"]["balasto"]["perfiles"][TOMO5]["criterios"]["n4_retenido"] = {"min": 30, "max": 70}
    assert any("mismo criterio" in x for x in c.problemas(cfg2))


# ---------------------------------------------------------------- no exige / no consta / sin dato
def test_no_exige_no_consta_y_sin_dato_son_tres_cosas_distintas(cfg):
    r = c.evaluar("balasto", {"ll": 30}, cfg)
    assert _fila(r, SIECA, "cbr")["resultado"] == "no_exigido"       # se leyó la 203 y no pide CBR
    assert _fila(r, SIT, "cbr")["resultado"] == "sin_dato"           # lo exige, pero la muestra no lo trae
    assert _fila(r, SIT, "p50mm_pasa")["resultado"] == "no_consta"   # la SIT no trata el tamiz de 50 mm
    assert _fila(r, SIECA, "p50mm_pasa")["resultado"] == "sin_dato"


def test_un_criterio_no_exigido_no_se_evalua_aunque_la_muestra_lo_traiga(cfg):
    r = c.evaluar("balasto", {"cbr": 1}, cfg)                        # CBR de 1: pésimo, pero SIECA no lo exige
    assert _fila(r, SIECA, "cbr")["resultado"] == "no_exigido"
    assert _fila(r, SIT, "cbr")["resultado"] == "no_cumple"


def test_muestra_vacia_no_cumple_nada_y_no_inventa_resultados(cfg):
    r = c.evaluar("balasto", {}, cfg)
    assert set(r["veredictos"].values()) == {"incompleto"}
    assert all(f["resultado"] != "cumple" for p in r["perfiles"] for f in p["criterios"])


def test_nan_en_la_muestra_es_un_vacio_no_un_valor(cfg):
    r = c.evaluar("balasto", {"ip": float("nan")}, cfg)
    assert _fila(r, SIT, "ip")["resultado"] == "sin_dato"


# ---------------------------------------------------------------- veredictos: las fuentes pueden discrepar
def test_una_muestra_buena_cumple_las_tres_fuentes(cfg):
    r = c.evaluar("balasto", MUESTRA_BUENA, cfg)
    assert r["veredictos"] == {SIT: "cumple", TOMO5: "cumple", SIECA: "cumple"} and r["coinciden"] is True


def test_las_fuentes_discrepan_con_el_mismo_banco(cfg):
    # IP 10: dentro de SIT (6-12) y SIECA (5-11), fuera del Tomo 5 (6-9). El sistema lo muestra; no decide.
    r = c.evaluar("balasto", {**MUESTRA_BUENA, "ip": 10}, cfg)
    assert r["veredictos"] == {SIT: "cumple", TOMO5: "no_cumple", SIECA: "cumple"}
    assert r["coinciden"] is False and r["perfil_activo"] == SIECA
    assert [p["id"] for p in r["perfiles"] if p["activo"]] == [SIECA]


def test_el_resultado_principal_sale_de_la_fuente_activa_y_las_otras_son_contraste(cfg):
    r = c.evaluar("balasto", {**MUESTRA_BUENA, "ip": 10}, cfg)
    ra = r["resultado_activo"]
    assert ra["perfil"] == SIECA and ra["veredicto"] == "cumple"
    assert "Manual Centroamericano de Mantenimiento" in ra["referencia"] and "203" in ra["referencia"] and ra["fuente"] == "sieca_mantenimiento"
    # el Tomo 5 (IP 6 a 9) contradice a SIECA con este banco; la SIT (6 a 12) no. Se muestra quién discrepa y con qué cita.
    assert [d["perfil"] for d in ra["discrepan"]] == [TOMO5]
    assert ra["discrepan"][0]["fuente"] == "hn_manual_carreteras" and "Tomo 5" in ra["discrepan"][0]["referencia"]


def test_cambiar_la_fuente_activa_cambia_el_resultado_principal(cfg):
    cfg2 = copy.deepcopy(cfg)
    cfg2["criterios_normativos"]["perfil_activo"]["valor"] = TOMO5
    ra = c.evaluar("balasto", {**MUESTRA_BUENA, "ip": 10}, cfg2)["resultado_activo"]
    assert ra["perfil"] == TOMO5 and ra["veredicto"] == "no_cumple" and {d["perfil"] for d in ra["discrepan"]} == {SIT, SIECA}


# ---------------------------------------------------------------- siempre la fuente
def test_todo_perfil_trae_su_fuente_resuelta_y_su_cita(cfg):
    for bloque in c.bloques(cfg):
        for p in c.comparar(bloque, cfg)["perfiles"]:
            assert p["fuente"] and p["fuente_nombre"] and p["fuente_verificacion"], (bloque, p["id"])
            assert p["referencia"] and ("pág" in p["referencia"] or "renglón" in p["referencia"] or "sección" in p["referencia"]), (bloque, p["id"])
            assert p["fuente_donde"], (bloque, p["id"])


def test_toda_celda_y_toda_fila_de_resultado_arrastran_la_fuente(cfg):
    for bloque in c.bloques(cfg):
        for crit, por_fuente in c.comparar(bloque, cfg)["criterios"].items():
            for pid, celda in por_fuente.items():
                if celda["dato"] != "no_consta":                       # lo que no consta no tiene fuente de la que citar
                    assert celda["fuente"] and celda["referencia"], (bloque, crit, pid)
    r = c.evaluar("balasto", {"ip": 8, "cbr": 22}, cfg)
    for p in r["perfiles"]:
        for f in p["criterios"]:
            if f["resultado"] != "no_consta":
                assert f["fuente"] == p["fuente"] and f["referencia"] == p["referencia"], (p["id"], f["criterio"])


def test_un_perfil_sin_referencia_o_sin_fuente_se_reporta(cfg):
    cfg2 = copy.deepcopy(cfg)
    cfg2["criterios_normativos"]["balasto"]["perfiles"][SIECA]["referencia"] = "  "
    cfg2["criterios_normativos"]["balasto"]["perfiles"][SIT]["fuente"] = None
    p = c.problemas(cfg2)
    assert any("falta `referencia`" in x and SIECA in x for x in p) and any("falta `fuente`" in x and SIT in x for x in p)


def test_incompleto_cuando_nada_falla_pero_faltan_datos_que_la_fuente_exige(cfg):
    r = c.evaluar("balasto", {"ip": 8}, cfg)
    assert r["veredictos"][SIT] == "incompleto"


def test_un_incumplimiento_pesa_mas_que_los_datos_faltantes(cfg):
    assert c.evaluar("balasto", {"ip": 50}, cfg)["veredictos"][SIT] == "no_cumple"


# ---------------------------------------------------------------- elegir la fuente activa
def test_elegir_otra_fuente_activa_la_marca_pero_sigue_evaluando_todas(cfg):
    cfg2 = copy.deepcopy(cfg)
    cfg2["criterios_normativos"]["perfil_activo"]["valor"] = SIT
    assert c.problemas(cfg2) == []
    r = c.evaluar("balasto", MUESTRA_BUENA, cfg2)
    assert [p["id"] for p in r["perfiles"] if p["activo"]] == [SIT] and len(r["perfiles"]) == 3
    assert c.comparar("conformacion", cfg2)["perfil_activo"] == SIT


def test_fuente_activa_inexistente_se_detecta(cfg):
    cfg2 = copy.deepcopy(cfg)
    cfg2["criterios_normativos"]["perfil_activo"]["valor"] = "una_fuente_que_no_existe"
    assert any("no existe" in p for p in c.problemas(cfg2))


def test_deteccion_de_criterios_mal_escritos(cfg):
    cfg2 = copy.deepcopy(cfg)
    cfg2["criterios_normativos"]["balasto"]["perfiles"][SIT]["criterios"]["ip"] = {"min": 12, "max": 6}
    cfg2["criterios_normativos"]["balasto"]["perfiles"][TOMO5]["criterios"]["cbr"] = {"valor": 25}   # le falta min/max
    p = c.problemas(cfg2)
    assert any("min mayor que max" in x for x in p) and any("necesita min y/o max" in x for x in p)


# ---------------------------------------------------------------- entradas inválidas
@pytest.mark.parametrize("muestra", [{"cbrr": 20}, {"ip": "mucho"}, {"ip": True}, {"n200_pasa": 120}, {"n200_pasa": -1}, {"ll": float("inf")},
                                     {"n4_pasa": 60, "n4_retenido": 60}])
def test_muestras_invalidas_se_rechazan_en_vez_de_dar_un_resultado(cfg, muestra):
    with pytest.raises(ValueError):
        c.evaluar("balasto", muestra, cfg)


def test_numeros_como_texto_se_aceptan(cfg):
    assert _fila(c.evaluar("balasto", {"ip": "8"}, cfg), TOMO5, "ip")["resultado"] == "cumple"


def test_el_bloque_de_parametros_no_se_evalua_y_uno_inexistente_falla(cfg):
    with pytest.raises(ValueError):
        c.evaluar("conformacion", {"ip": 8}, cfg)
    with pytest.raises(KeyError):
        c.evaluar("no_existe", {}, cfg)


# ---------------------------------------------------------------- comparar (lado a lado)
def test_comparar_conformacion_muestra_que_las_tres_fuentes_difieren(cfg):
    r = c.comparar("conformacion", cfg)
    esc = {p: v["spec"]["valor"] for p, v in r["criterios"]["escarificar_cm"].items()}
    assert esc == {SIT: 10, TOMO5: 15, SIECA: 15}
    comp = {p: v["spec"]["pct"] for p, v in r["criterios"]["compactacion"].items()}
    assert comp == {SIT: 95, TOMO5: 100, SIECA: 95}


def test_comparar_balasto_distingue_no_exige_de_no_consta(cfg):
    r = c.comparar("balasto", cfg)["criterios"]
    assert r["cbr"][SIECA]["dato"] == "no_exigido" and r["cbr"][SIT]["dato"] == "exigido"
    assert r["p50mm_pasa"][SIT]["dato"] == "no_consta" and r["p50mm_pasa"][SIECA]["dato"] == "exigido"
    assert "n4_retenido" not in r and r["n4_pasa"][SIT]["spec"] == {"min": 35, "incluye_min": True, "max": 60, "incluye_max": True,
                                                                     "equivale": "la fuente lo expresa como % retenido en el N° 4: ≥ 40 y ≤ 65"}


# ---------------------------------------------------------------- API
def test_api_criterios_lista_todo_con_la_fuente_activa_y_su_decision(client):
    j = client.get("/api/criterios").json()
    assert j["perfil_activo"] == SIECA and j["problemas"] == [] and j["decision"]["estado"] == "decision_usuaria"
    assert all(p["fuente"] and p["referencia"] for b in j["bloques"] for p in b["perfiles"])
    assert {b["bloque"] for b in j["bloques"]} == {"balasto", "conformacion"}


def test_api_evaluar_balasto(client):
    r = client.post("/api/criterios/balasto/evaluar", json={**MUESTRA_BUENA, "ip": 10})
    assert r.status_code == 200
    assert r.json()["veredictos"] == {SIT: "cumple", TOMO5: "no_cumple", SIECA: "cumple"}
    ra = r.json()["resultado_activo"]
    assert ra["perfil"] == SIECA and ra["referencia"] and [d["perfil"] for d in ra["discrepan"]] == [TOMO5]


def test_api_errores_claros(client):
    assert client.post("/api/criterios/no_existe/evaluar", json={}).status_code == 404
    assert client.post("/api/criterios/conformacion/evaluar", json={}).status_code == 422
    assert client.post("/api/criterios/balasto/evaluar", json={"cbrr": 3}).status_code == 422
    assert client.post("/api/criterios/balasto/evaluar", json={"n200_pasa": 500}).status_code == 422


# ---------------------------------------------------------------- la regla «siempre la fuente» en el resto de la API
def test_api_tramo_costos_escenarios_y_prioridad_traen_su_fuente(client):
    tid = client.get("/api/tramos").json()["features"][0]["properties"]["tramo_id"]
    d = client.get(f"/api/tramos/{tid}").json()
    assert d["costo"]["partidas"] and all("fuente_costo" in p and "estado_costo" in p for p in d["costo"]["partidas"])
    assert all("fuente" in e for e in d["escenarios"]) and all("fuente" in x for x in d["desglose_prioridad"])
    # lo «referenciado» nunca va sin fuente; lo «supuesto» puede no tenerla, pero la clave viaja y la interfaz dice «sin fuente»
    for e in d["escenarios"]:
        assert e["estado"] != "referenciado" or e["fuente"]
    for x in d["desglose_prioridad"]:
        assert x["estado"] != "referenciado" or x["fuente"]


def test_api_mantenimiento_y_priorizacion_traen_fuente_por_elemento(client):
    j = client.get("/api/mantenimiento").json()
    assert j["ciclos"] and all("fuente" in c for c in j["ciclos"])
    p = client.get("/api/priorizacion").json()
    assert all("fuente" in c for c in p["criterios"])
