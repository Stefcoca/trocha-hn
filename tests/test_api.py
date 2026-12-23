"""API de punta a punta sobre la maqueta."""
import pytest


def test_meta_y_banner_de_maqueta(client):
    m = client.get("/api/meta").json()
    assert m["es_maqueta"] is True and "red_vial" in m["datasets_maqueta"] and m["datasets_reales"] == []
    assert m["resumen"]["tramos"] > 80 and 40 <= m["resumen"]["km"] <= 60 and m["moneda"] == "HNL"
    assert client.get("/api/health").json() == {"status": "ok"}


def test_tramos_y_detalle(client):
    fc = client.get("/api/tramos").json()
    p = fc["features"][0]["properties"]
    assert {"tramo_id", "prioridad", "indice_condicion", "riesgo_climatico", "nivel_ambiental", "riesgo_ssp585_2050"} <= set(p)
    assert fc["features"][0]["geometry"]["type"] == "LineString"
    peor = max(fc["features"], key=lambda f: f["properties"]["prioridad"])["properties"]["tramo_id"]
    d = client.get(f"/api/tramos/{peor}").json()
    assert d["es_maqueta"] and d["inspeccion"] and d["danos"] and d["costo"]["total"] > 0
    assert set(d["riesgo"]) == {"historico", "ssp245_2050", "ssp585_2050"}
    assert all({"estado", "peso_pct", "aporte"} <= set(c) for c in d["desglose_prioridad"])
    assert d["ambiental"]["nivel"] in ("bajo", "medio", "alto") and d["ambiental"]["dictamen"]
    assert client.get("/api/tramos/NO-EXISTE").status_code == 404


def test_capas(client):
    for capa in ("comunidades", "escuelas", "centros_salud", "puntos_interes", "areas_protegidas", "zonas_productivas", "cauces", "amenazas", "bosque", "limites_admin"):
        fc = client.get(f"/api/capas/{capa}").json()
        assert fc["features"], capa
    assert "tiempo_salud_min" in client.get("/api/capas/comunidades").json()["features"][0]["properties"]
    assert client.get("/api/capas/secreta").status_code == 404


def test_priorizacion_y_presupuesto(client):
    p = client.get("/api/priorizacion").json()
    r = p["ranking"]
    assert [x["posicion"] for x in r] == list(range(1, len(r) + 1))
    assert all(a["puntaje"] >= b["puntaje"] for a, b in zip(r, r[1:]))
    assert p["resumen"]["costo_financiado"] <= p["presupuesto"] and p["resumen"]["financiados"] > 0
    assert p["rutinario"]["excluido_del_ranking"] and p["rutinario"]["tramos"] > 0 and len(p["sin_inspeccion"]) == 3
    assert not any("rutinario" in (x["tratamiento_nombre"] or "").lower() for x in r)
    poco = client.get("/api/priorizacion", params={"presupuesto": 1_000_000}).json()
    mucho = client.get("/api/priorizacion", params={"presupuesto": 1e12}).json()
    assert poco["resumen"]["financiados"] < p["resumen"]["financiados"] < mucho["resumen"]["financiados"] == mucho["resumen"]["candidatos"]
    assert client.get("/api/priorizacion", params={"presupuesto": -5}).status_code == 422
    assert client.get("/api/priorizacion", params={"escenario": "inventado"}).status_code == 422
    assert client.get("/api/priorizacion", params={"metodo": "inventado"}).status_code == 422


def test_priorizacion_con_pesos_y_escenario(client):
    base = client.get("/api/priorizacion").json()
    solo_riesgo = client.post("/api/priorizacion", json={"pesos": {c["id"]: (100 if c["id"] == "riesgo_climatico" else 0) for c in base["criterios"]}}).json()
    assert solo_riesgo["ranking"][0]["tramo_id"] != base["ranking"][0]["tramo_id"]
    assert next(c for c in solo_riesgo["criterios"] if c["id"] == "riesgo_climatico")["peso_pct"] == 100
    futuro = client.post("/api/priorizacion", json={"escenario": "ssp585_2050"}).json()
    assert futuro["escenario"] == "ssp585_2050"
    assert sum(x["riesgo_climatico"] for x in futuro["ranking"]) > sum(x["riesgo_climatico"] for x in base["ranking"])
    assert client.post("/api/priorizacion", json={"pesos": {"condicion": -1}}).status_code == 422
    assert client.get("/api/priorizacion").json()["criterios"] == base["criterios"]          # explorar no cambia la config


def test_proyectos_y_puertas(client):
    data = client.get("/api/proyectos").json()
    por_id = {p["id"]: p for p in data["proyectos"]}
    assert [f["id"] for f in data["fases"]] == ["inicio", "ejecucion", "cierre"]
    assert {p["ciclo"]["fase_actual"] for p in por_id.values()} == {"inicio", "ejecucion", "cierre"}
    assert por_id["P-004"]["seguimiento"]["alertas"] and por_id["P-004"]["tramos"] and por_id["P-004"]["indicadores"]["costo_estimado_sistema"] > 0
    assert por_id["P-003"]["ciclo"]["siguiente_puerta"] == "G4"
    # P-003 tiene G4 lista → se puede aprobar; P-002 no (faltan requisitos)
    assert client.post("/api/proyectos/P-002/puertas/G2/aprobar", json={"rol": "técnica"}).status_code == 409
    r = client.post("/api/proyectos/P-003/puertas/G4/aprobar", json={"rol": "comité"})
    assert r.status_code == 200 and r.json()["ciclo"]["fase_actual"] == "ejecucion"
    assert client.post("/api/proyectos/P-003/puertas/G4/aprobar", json={}).status_code == 409
    # marcar el requisito que faltaba habilita la puerta, y el cambio persiste
    r = client.post("/api/proyectos/P-002/requisitos/tamizaje_amb", json={"cumplido": True}).json()
    assert next(g for g in r["ciclo"]["puertas"] if g["id"] == "G2")["estado"] == "lista"
    otra_vez = {p["id"]: p for p in client.get("/api/proyectos").json()["proyectos"]}
    assert "G4" in otra_vez["P-003"]["aprobaciones"] and "tamizaje_amb" in otra_vez["P-002"]["requisitos_cumplidos"]
    assert client.post("/api/proyectos/P-999/puertas/G1/aprobar", json={}).status_code == 404
    assert client.post("/api/proyectos/P-002/requisitos/inventado", json={"cumplido": True}).status_code == 409


def test_paquete_para_planos(client):
    p = client.get("/api/integracion/planos/P-004").json()
    assert p["contrato"]["nombre"] == "paquete_diseno" and p["datos_de_maqueta"] is True
    assert len(p["tramos"]) == 5 and p["tramos"][0]["eje"]["type"] == "LineString" and p["tramos"][0]["partidas"]
    assert client.get("/api/integracion/planos/P-999").status_code == 404


def test_inventario(client):
    inv = client.get("/api/inventario").json()
    assert inv["es_maqueta"] and inv["resumen"]["REAL"] == 0 and inv["resumen"]["MAQUETA"] >= 14
    red = next(i for i in inv["internos"] if i["id"] == "red_vial")
    assert red["estado"] == "MAQUETA" and red["carpeta_real"] == "data/real/red_vial/" and red["fuentes"]
    assert any(c["nombre"] == "carretera_id" for c in red["columnas"])
    assert next(i for i in inv["internos"] if i["id"] == "estadisticas_tramo")["opcional"]
    assert len(inv["fuentes"]) >= 25 and inv["gee"]["colecciones"]


def test_normativas(client):
    n = client.get("/api/normativas").json()
    assert n["problemas"] == [] and len(n["normativas"]) >= 20
    assert n["resumen"]["supuesto"] > 30 and all("ruta" in t for t in n["trazabilidad"])


def test_vulnerabilidad(client):
    v = client.get("/api/vulnerabilidad").json()
    assert v["es_maqueta"] and v["resumen"]["municipios"] == len(v["geojson"]["features"]) == len(v["municipios"]) >= 30
    m = v["municipios"]
    assert [x["posicion"] for x in m] == list(range(1, len(m) + 1)) and m[0]["vulnerabilidad"] >= m[-1]["vulnerabilidad"]
    assert {"desglose", "prioridad_vial", "posicion_vial", "frecuencia_top_n", "posicion_p05", "dimension_principal"} <= set(m[0])
    assert [x["posicion_vial"] for x in sorted(m, key=lambda x: x["posicion_vial"])] != [x["posicion"] for x in sorted(m, key=lambda x: x["posicion_vial"])]
    assert 0 < v["sensibilidad"]["solapamiento_top_n_medio"] <= 1 and v["sensibilidad"]["simulaciones"] >= 500
    assert v["resumen"]["municipios_con_red_inventariada"] >= 1
    cod = next(iter(v["enlace_red"]))
    assert v["enlace_red"][cod]["tramos_prioritarios"] and next(x for x in m if x["codigo"] == cod)["tramos_en_sistema"] > 0
    otro = client.post("/api/vulnerabilidad", json={"pesos": {"socioeconomica": 0, "aislamiento": 0, "productiva": 0, "amenazas": 100}, "metodo": "geometrica", "escenario": "ssp585_2050"}).json()
    assert otro["metodo"] == "geometrica" and otro["municipios"][0]["codigo"] != m[0]["codigo"]
    assert client.get("/api/vulnerabilidad", params={"metodo": "x"}).status_code == 422
    assert client.get("/api/vulnerabilidad", params={"escenario": "x"}).status_code == 422


def test_vision_generica_no_es_detector(client):
    assert client.post("/api/vision/generica", files={"file": ("a.txt", b"x", "text/plain")}).status_code == 415
    r = client.post("/api/vision/generica", files={"file": ("a.png", b"\x89PNG", "image/png")}).json()
    assert r["modo"] == "simulado" and "no detecta daños" in r["aviso"]


def test_web_estatica(client):
    """«/» responde con la interfaz (o, sin build, con la explicación de cómo construirla). El banner de maqueta lo prueba
    frontend/src/App.test.tsx (lo dibuja React)."""
    r = client.get("/")
    assert r.status_code == 200 and "Activos viales" in r.text
