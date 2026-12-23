"""Ficha de generalidades de un punto de estudio: validar, ubicar por coordenada, crear y medir la completitud."""
import copy
import json
import math

import pytest

from app.data.backends import LocalBackend
from app.integrations import planos
from app.lifecycle import dashboard as dash
from app.lifecycle import ficha as fch
from app.lifecycle import gates


@pytest.fixture(scope="module")
def backend():
    from tests.conftest import ROOT
    return LocalBackend(real_dir=ROOT / "tests" / "_sin_datos_reales")


@pytest.fixture(scope="module")
def limites(backend):
    return backend.leer("limites_admin")


@pytest.fixture(scope="module")
def existentes(backend):
    return backend.leer_proyectos()


@pytest.fixture(scope="module")
def trat(resultado):
    return {t["id"] for t in resultado.config["tratamientos"]["tratamientos"]}


@pytest.fixture(scope="module")
def punto_en_rm05(resultado):
    """Una coordenada que está sobre el camino RM05, en su primera mitad."""
    return fch.centro_del_proyecto({"carretera_id": "RM05", "km_ini": 0.0, "km_fin": 2.0}, resultado.tramos)


def datos(**extra):
    return {"nombre": "Camino de prueba", "carretera_id": "RM05", "km_ini": 0, "km_fin": 2.0, "responsable": "Ing. Prueba", **extra}


def validar(resultado, limites, existentes, trat, d, **kw):
    return fch.validar(d, resultado.tramos, limites, existentes, trat, **kw)


# ---------------------------------------------------------------- ubicar y tramo cercano
def test_ubicar_encuentra_el_municipio_de_una_coordenada(limites):
    fila = limites.iloc[7]
    p = fila.geometry.representative_point()
    m = fch.ubicar(p.y, p.x, limites)
    assert m == {"codigo": str(fila["codigo"]), "municipio": fila["municipio"], "departamento": fila["departamento"]}


def test_ubicar_fuera_de_todos_los_municipios_o_sin_capa_devuelve_none(limites):
    assert fch.ubicar(15.9, -84.0, limites) is None                  # dentro de Honduras pero lejos de la capa
    assert fch.ubicar(14.0, -87.9, None) is None
    assert fch.ubicar(14.0, -87.9, limites.iloc[0:0]) is None


def test_tramo_mas_cercano_sobre_el_camino_y_lejos_de_el(resultado):
    t = resultado.tramos.iloc[3]
    p = t.geometry.interpolate(0.5, normalized=True)
    c = fch.tramo_mas_cercano(p.y, p.x, resultado.tramos)
    assert c["tramo_id"] == t["tramo_id"] and c["distancia_m"] < 1.0 and c["carretera_id"] == t["carretera_id"]
    lejos = fch.tramo_mas_cercano(15.9, -84.0, resultado.tramos)
    assert lejos["distancia_m"] > 50_000
    assert fch.tramo_mas_cercano(14.0, -87.9, resultado.tramos.iloc[0:0]) is None


def test_el_centro_del_proyecto_cae_sobre_su_camino(resultado, existentes):
    for p in existentes:
        lat, lon = fch.centro_del_proyecto(p, resultado.tramos)
        c = fch.tramo_mas_cercano(lat, lon, resultado.tramos)
        assert c["carretera_id"] == p["carretera_id"] and c["distancia_m"] < 5.0
    assert fch.centro_del_proyecto({"carretera_id": "NO-EXISTE", "km_ini": 0, "km_fin": 1}, resultado.tramos) is None


# ---------------------------------------------------------------- validar: lo que se rechaza
@pytest.mark.parametrize("cambio,mensaje", [
    ({"nombre": ""}, "nombre es obligatorio"),
    ({"nombre": "   "}, "nombre es obligatorio"),
    ({"nombre": "ab"}, "al menos 3"),
    ({"nombre": "x" * 121}, "no puede pasar de 120"),
    ({"nombre": 123}, "debe ser texto"),
    ({"carretera_id": None}, "carretera es obligatoria"),
    ({"carretera_id": "NO-EXISTE"}, "no existe en la red"),
    ({"km_ini": 2, "km_fin": 2}, "menor que el km final"),
    ({"km_ini": 3, "km_fin": 1}, "menor que el km final"),
    ({"km_ini": -1}, "no puede ser menor que 0"),
    ({"km_ini": "abc"}, "debe ser un número"),
    ({"km_ini": float("nan")}, "no es un número válido"),
    ({"km_fin": float("inf")}, "no es un número válido"),
    ({"km_fin": True}, "debe ser un número"),
    ({"km_fin": 500}, "sale de la carretera"),
    ({"km_ini": None}, "obligatorios"),
    ({"lat": 14.0}, "latitud y longitud juntas"),
    ({"lon": -87.9}, "latitud y longitud juntas"),
    ({"lat": 40.7, "lon": -74.0}, "fuera de Honduras"),
    ({"lat": -14.0, "lon": -87.9}, "fuera de Honduras"),
    ({"lat": 14.0, "lon": 87.9}, "fuera de Honduras"),
    ({"lat": "norte", "lon": "oeste"}, "debe ser un número"),
    ({"origen_datos": "robado"}, "origen de los datos"),
    ({"presupuesto": -5}, "no puede ser menor que 0"),
    ({"tratamiento": "np_inventado"}, "no existe en el catálogo"),
    ({"descripcion": "y" * 2001}, "no puede pasar de 2000"),
])
def test_validar_rechaza_lo_que_no_se_puede_guardar(resultado, limites, existentes, trat, cambio, mensaje):
    r = validar(resultado, limites, existentes, trat, {**datos(), **cambio})
    assert r["errores"] and any(mensaje in e for e in r["errores"]), r["errores"]


def test_validar_acepta_numeros_como_texto_y_normaliza(resultado, limites, existentes, trat):
    r = validar(resultado, limites, existentes, trat, datos(km_ini="0", km_fin=" 1.5 ", nombre="  Camino   con   espacios  ", presupuesto="1500000"))
    assert r["errores"] == []
    v = r["valores"]
    assert v["km_fin"] == 1.5 and v["nombre"] == "Camino con espacios" and v["presupuesto"] == 1_500_000 and v["origen_datos"] == "propio"


def test_validar_elimina_caracteres_de_control_pero_conserva_saltos_de_linea(resultado, limites, existentes, trat):
    r = validar(resultado, limites, existentes, trat, datos(observaciones="línea 1\x00\x07\nlínea 2   con  espacios"))
    assert r["errores"] == [] and r["valores"]["observaciones"] == "línea 1\nlínea 2 con espacios"


def test_el_rango_debe_contener_al_menos_un_tramo(resultado, limites, existentes, trat):
    t = resultado.tramos[resultado.tramos.carretera_id == "RM05"].sort_values("km_ini").iloc[0]
    corto = {**datos(), "km_ini": float(t.km_ini) + 0.01, "km_fin": float(t.km_ini) + 0.02}      # menos de la mitad de un tramo
    assert any("ningún tramo" in e for e in validar(resultado, limites, existentes, trat, corto)["errores"])


# ---------------------------------------------------------------- duplicados, traslapes y avisos
def test_el_mismo_camino_y_rango_es_duplicado(resultado, limites, existentes, trat):
    p1 = next(p for p in existentes if p["id"] == "P-001")
    d = datos(carretera_id=p1["carretera_id"], km_ini=p1["km_ini"], km_fin=p1["km_fin"])
    assert any("P-001" in e and "mismo rango" in e for e in validar(resultado, limites, existentes, trat, d)["errores"])
    # al editar el propio P-001 no es duplicado de sí mismo
    assert validar(resultado, limites, existentes, trat, d, id_actual="P-001")["errores"] == []


def test_un_traslape_avisa_pero_no_impide_guardar(resultado, limites, existentes, trat):
    r = validar(resultado, limites, existentes, trat, datos(carretera_id="RM05", km_ini=1.0, km_fin=3.0))
    assert r["errores"] == [] and any("se traslapa" in a and "P-001" in a for a in r["avisos"])


def test_municipio_declarado_distinto_al_de_la_coordenada_se_avisa_no_se_corrige(resultado, limites, existentes, trat, punto_en_rm05):
    lat, lon = punto_en_rm05
    real = fch.ubicar(lat, lon, limites)
    assert real is not None
    otro = next(c for c in limites.codigo if str(c) != real["codigo"])
    r = validar(resultado, limites, existentes, trat, datos(lat=lat, lon=lon, municipio_codigo=str(otro)))
    assert r["errores"] == [] and any("Declaraste el municipio" in a and real["codigo"] in a for a in r["avisos"])
    ok = validar(resultado, limites, existentes, trat, datos(lat=lat, lon=lon, municipio_codigo=real["codigo"]))
    assert not any("Declaraste" in a for a in ok["avisos"])


def test_coordenada_lejos_del_camino_o_fuera_de_los_municipios_avisa(resultado, limites, existentes, trat):
    lejos = validar(resultado, limites, existentes, trat, datos(lat=15.9, lon=-84.0))
    assert lejos["errores"] == [] and any("km del camino" in a for a in lejos["avisos"]) and any("ningún municipio" in a for a in lejos["avisos"])


# ---------------------------------------------------------------- crear / actualizar
def test_nuevo_id_sigue_la_serie_y_no_reutiliza_huecos():
    assert fch.nuevo_id([]) == "P-001"
    assert fch.nuevo_id([{"id": "P-001"}, {"id": "P-005"}]) == "P-006"
    assert fch.nuevo_id([{"id": "P-001"}, {"id": "P-010"}, {"id": "otro"}, {"id": "P-003"}]) == "P-011"
    assert fch.nuevo_id([{"id": "P-999"}]) == "P-1000"


def test_crear_arma_un_proyecto_nuevo_sin_nada_dado_por_hecho(resultado, limites, existentes, trat, punto_en_rm05):
    lat, lon = punto_en_rm05
    p, avisos = fch.crear(datos(lat=lat, lon=lon, descripcion="Prueba", tratamiento="np_reconformacion", presupuesto=900000), resultado.tramos, limites, existentes, trat, hoy="2026-11-16")
    assert p["id"] == "P-006" and p["nombre"] == "Camino de prueba" and p["tratamiento"] == "np_reconformacion"
    assert p["aprobaciones"] == {} and p["requisitos_cumplidos"] == [] and p["hitos"] == [] and p["lecciones"] == []
    assert p["costo_real"] == 0 and p["avance_fisico_pct"] == 0 and p["avance_programado_pct"] == 0
    assert p["ficha"]["lat"] == lat and p["ficha"]["fecha_registro"] == "2026-11-16" and p["ficha"]["origen_datos"] == "propio"
    assert p["ficticio"] is True                                                          # la red de la maqueta es ficticia
    json.dumps(p)                                                                          # es serializable tal cual
    assert avisos == [] or all(isinstance(a, str) for a in avisos)


def test_un_proyecto_nuevo_funciona_en_el_ciclo_y_en_el_dashboard(resultado, limites, existentes, trat, punto_en_rm05):
    lat, lon = punto_en_rm05
    p, _ = fch.crear(datos(lat=lat, lon=lon), resultado.tramos, limites, existentes, trat)
    ciclo = gates.evaluar_puertas(p, resultado.config["ciclo"])
    assert ciclo["fase_actual"] == "inicio" and ciclo["puertas"][0]["estado"] in ("pendiente", "lista")
    d = dash.construir(p, resultado, None, limites)
    assert d["sin_tramos"] is False and d["resumen"]["tramos"] >= 1 and d["ficha"]["resumen"]["disponibles"] > 0


def test_crear_con_errores_lanza_una_excepcion_con_la_lista_completa(resultado, limites, existentes, trat):
    with pytest.raises(fch.FichaInvalida) as e:
        fch.crear({"nombre": "", "carretera_id": "NO-EXISTE", "km_ini": 5, "km_fin": 1}, resultado.tramos, limites, existentes, trat)
    assert len(e.value.errores) >= 2 and "nombre" in e.value.errores[0].lower()


def test_actualizar_cambia_la_ficha_pero_no_el_ciclo_ni_el_codigo(resultado, limites, existentes, trat, punto_en_rm05):
    lat, lon = punto_en_rm05
    p0 = copy.deepcopy(next(p for p in existentes if p["id"] == "P-002"))
    nuevo, _ = fch.actualizar(p0, {"responsable": "Ing. Nueva", "lat": lat, "lon": lon, "observaciones": "Revisado"}, resultado.tramos, limites, existentes, trat)
    assert nuevo["id"] == "P-002" and nuevo["ficha"]["responsable"] == "Ing. Nueva" and nuevo["ficha"]["lat"] == lat
    assert nuevo["aprobaciones"] == p0["aprobaciones"] and nuevo["requisitos_cumplidos"] == p0["requisitos_cumplidos"] and nuevo["presupuesto"] == p0["presupuesto"]
    # intentar cambiar el código o el ciclo por la ficha no surte efecto
    n2, _ = fch.actualizar(p0, {"id": "P-999", "aprobaciones": {"G7": {}}, "nombre": "Otro nombre"}, resultado.tramos, limites, existentes, trat)
    assert n2["id"] == "P-002" and n2["aprobaciones"] == p0["aprobaciones"] and n2["nombre"] == "Otro nombre"
    with pytest.raises(fch.FichaInvalida):
        fch.actualizar(p0, {"km_ini": 5, "km_fin": 1}, resultado.tramos, limites, existentes, trat)


# ---------------------------------------------------------------- catálogo y completitud
def test_el_catalogo_de_variables_esta_bien_formado(cfg):
    cat = cfg["variables_proyecto"]
    ids = [v["id"] for v in cat["variables"]]
    assert len(ids) == len(set(ids)) and len(ids) >= 30
    grupos = {g["id"] for g in cat["grupos"]}
    for v in cat["variables"]:
        assert {"id", "nombre", "grupo", "origen", "etapa", "procedencia", "obligatoria"} <= set(v), v["id"]
        assert v["grupo"] in grupos and v["origen"] in ("declarada", "derivada", "medida") and v["etapa"] in ("A", "B", "C"), v["id"]
    assert set(cat["etapas_disponibles"]) <= {"A", "B", "C"} and cat["estado"] == "supuesto"
    assert {"declarada", "derivada", "medida"} == {v["origen"] for v in cat["variables"]}


def test_la_completitud_solo_cuenta_las_variables_de_etapas_disponibles(resultado, limites, existentes, cfg):
    p = next(p for p in existentes if p["id"] == "P-004")
    c = fch.completitud(p, resultado, limites, cfg)
    r = c["resumen"]
    por_estado = {e: sum(1 for v in c["variables"] if v["estado"] == e) for e in ("completa", "pendiente", "no_disponible")}
    assert r["completas"] == por_estado["completa"] and r["pendientes"] == por_estado["pendiente"] and r["no_disponibles"] == por_estado["no_disponible"]
    assert r["disponibles"] == r["completas"] + r["pendientes"] and 0 <= r["porcentaje"] <= 100
    assert all(v["estado"] != "no_disponible" for v in c["variables"] if v["etapa"] in ("A", "B", "C"))
    assert all(v["valor"] is None for v in c["variables"] if v["etapa"] == "C")                  # sin videos registrados, sus variables quedan vacías (no se inventan)
    assert all(v["valor"] is None for v in c["variables"] if v["etapa"] == "B")                  # sin pasar el perfil del terreno, sus variables quedan vacías (no se inventan)


def test_un_proyecto_sin_ficha_muestra_lo_derivado_y_lo_declarado_pendiente(resultado, limites, existentes, cfg):
    p = next(p for p in existentes if p["id"] == "P-001")                 # proyecto de la maqueta: sin coordenada, sin responsable
    c = fch.completitud(p, resultado, limites, cfg)
    v = {x["id"]: x for x in c["variables"]}
    assert v["municipio"]["estado"] == "completa" and "tramos del proyecto" in v["municipio"]["procedencia"]      # derivado de los tramos, y lo dice
    assert v["lat"]["estado"] == "pendiente" and v["responsable"]["estado"] == "pendiente"
    assert {"lat", "lon", "responsable"} <= set(c["resumen"]["obligatorias_pendientes"])
    assert c["coordenada_sugerida"] and fch.tramo_mas_cercano(c["coordenada_sugerida"]["lat"], c["coordenada_sugerida"]["lon"], resultado.tramos)["carretera_id"] == "RM05"


def test_con_coordenada_el_municipio_sale_de_la_coordenada(resultado, limites, existentes, trat, cfg, punto_en_rm05):
    lat, lon = punto_en_rm05
    p, _ = fch.crear(datos(lat=lat, lon=lon, responsable="Ing. Prueba"), resultado.tramos, limites, existentes, trat)
    c = fch.completitud(p, resultado, limites, cfg)
    v = {x["id"]: x for x in c["variables"]}
    assert v["municipio"]["procedencia"] == "la coordenada" and v["lat"]["estado"] == "completa" and v["responsable"]["estado"] == "completa"
    assert c["coordenada_sugerida"] is None                                # ya tiene coordenada: no se sugiere otra
    assert not {"lat", "lon", "responsable"} & set(c["resumen"]["obligatorias_pendientes"])


def test_el_valor_cero_cuenta_como_dato_y_el_vacio_no(resultado, limites, existentes, cfg):
    p = copy.deepcopy(next(p for p in existentes if p["id"] == "P-001"))
    p["presupuesto"] = 0
    p["descripcion"] = "  "
    v = {x["id"]: x for x in fch.completitud(p, resultado, limites, cfg)["variables"]}
    assert v["presupuesto"]["estado"] == "completa" and v["descripcion"]["estado"] == "pendiente"


def test_la_completitud_de_un_proyecto_sin_tramos_no_revienta(resultado, limites, cfg):
    p = {"id": "P-X", "nombre": "Fuera de la red", "carretera_id": "RM05", "km_ini": 900.0, "km_fin": 905.0, "aprobaciones": {}, "requisitos_cumplidos": []}
    c = fch.completitud(p, resultado, limites, cfg)
    assert {v["id"]: v for v in c["variables"]}["municipio"]["estado"] == "pendiente" and c["coordenada_sugerida"] is None
    assert not any(isinstance(v["valor"], float) and math.isnan(v["valor"]) for v in c["variables"])


# ---------------------------------------------------------------- API
def test_api_ubicar_devuelve_municipio_y_propuesta_de_carretera(client, resultado):
    lat, lon = fch.centro_del_proyecto({"carretera_id": "RM02", "km_ini": 0.0, "km_fin": 3.0}, resultado.tramos)
    j = client.get(f"/api/ubicar?lat={lat}&lon={lon}").json()
    assert j["dentro_de_honduras"] and j["municipio"]["codigo"] and j["propuesta"]["carretera_id"] == "RM02" and j["tramo_cercano"]["distancia_m"] < 5
    lejos = client.get("/api/ubicar?lat=15.9&lon=-84.0").json()
    assert lejos["propuesta"] is None and "2 km" in lejos["aviso"]
    fuera = client.get("/api/ubicar?lat=40.7&lon=-74.0").json()
    assert fuera["dentro_de_honduras"] is False and fuera["municipio"] is None
    assert client.get("/api/ubicar?lat=abc&lon=1").status_code == 422


def test_api_validar_no_guarda_nada(client):
    antes = len(client.get("/api/proyectos").json()["proyectos"])
    ok = client.post("/api/proyectos/validar", json=datos()).json()
    assert ok["ok"] is True and ok["errores"] == []
    mal = client.post("/api/proyectos/validar", json={"nombre": "", "carretera_id": "X"}).json()
    assert mal["ok"] is False and len(mal["errores"]) >= 2
    assert len(client.get("/api/proyectos").json()["proyectos"]) == antes


def test_api_crear_un_proyecto_lo_guarda_y_aparece_en_la_lista_y_en_el_dashboard(client, resultado):
    lat, lon = fch.centro_del_proyecto({"carretera_id": "RM05", "km_ini": 0.0, "km_fin": 2.0}, resultado.tramos)
    r = client.post("/api/proyectos", json=datos(lat=lat, lon=lon, tratamiento="np_regravado"))
    assert r.status_code == 201
    j = r.json()
    assert j["proyecto"]["id"] == "P-006" and j["proyecto"]["ciclo"]["fase_actual"] == "inicio" and j["proyecto"]["tramos"]
    ids = [p["id"] for p in client.get("/api/proyectos").json()["proyectos"]]
    assert ids[-1] == "P-006" and len(ids) == 6
    d = client.get("/api/proyectos/P-006/dashboard").json()
    assert d["ficha"]["resumen"]["completas"] > 5 and d["ficha_datos"]["lat"] == lat
    assert {v["id"]: v for v in d["ficha"]["variables"]}["municipio"]["procedencia"] == "la coordenada"
    # el siguiente proyecto toma el código siguiente
    r2 = client.post("/api/proyectos", json=datos(nombre="Otro camino", km_ini=3.0, km_fin=5.0))
    assert r2.status_code == 201 and r2.json()["proyecto"]["id"] == "P-007"


def test_api_crear_con_errores_responde_422_con_los_motivos_y_no_guarda(client):
    r = client.post("/api/proyectos", json={"nombre": "", "carretera_id": "NO-EXISTE", "km_ini": 9, "km_fin": 1})
    assert r.status_code == 422 and "nombre es obligatorio" in r.json()["detail"].lower() and "no existe en la red" in r.json()["detail"]
    assert len(client.get("/api/proyectos").json()["proyectos"]) == 5
    dup = client.post("/api/proyectos", json=datos(carretera_id="RM05", km_ini=0, km_fin=5.4))
    assert dup.status_code == 422 and "P-001" in dup.json()["detail"]


def test_api_actualizar_la_ficha_y_los_errores(client, resultado):
    lat, lon = fch.centro_del_proyecto({"carretera_id": "RM02", "km_ini": 0.0, "km_fin": 7.0}, resultado.tramos)
    r = client.put("/api/proyectos/P-002/ficha", json={"responsable": "Ing. Ruiz", "lat": lat, "lon": lon})
    assert r.status_code == 200 and r.json()["proyecto"]["ficha"]["responsable"] == "Ing. Ruiz"
    d = client.get("/api/proyectos/P-002/dashboard").json()
    assert d["ficha_datos"]["responsable"] == "Ing. Ruiz" and d["ciclo"]["siguiente_puerta"] == "G2"                  # el ciclo no se tocó
    assert client.put("/api/proyectos/P-999/ficha", json={}).status_code == 404
    assert client.put("/api/proyectos/P-002/ficha", json={"lat": 40.7, "lon": -74.0}).status_code == 422


def test_api_el_backend_sin_escritura_responde_501(client, monkeypatch):
    from app.data import backends
    def no_escribe(self, proyectos):
        raise NotImplementedError("Escritura de proyectos en Supabase: pendiente")
    monkeypatch.setattr(backends.LocalBackend, "guardar_proyectos", no_escribe)
    r = client.post("/api/proyectos", json=datos())
    assert r.status_code == 501 and "pendiente" in r.json()["detail"]


def test_api_catalogo_de_variables(client):
    j = client.get("/api/variables-proyecto").json()
    assert j["etapas_disponibles"] == ["A", "B", "C"] and len(j["variables"]) >= 30 and j["estado"] == "supuesto"
