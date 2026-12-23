"""Vista del camino (hoy | con obra sobre el relieve): reglas del «después», presupuesto, cauces, relieve sin DEM y la interfaz."""
import json
from pathlib import Path

import pandas as pd
import pytest

from app.config import settings
from app.terrain import vista as v

ROOT = Path(__file__).resolve().parent.parent
IDS = ["P-001", "P-002", "P-003", "P-004", "P-005"]


# ---------------------------------------------------------------- reglas del «después»
def test_la_obra_nunca_empeora_el_tramo_y_sin_dato_no_se_inventa(cfg):
    eco = cfg["economia"]
    assert v.categoria_despues("malo", "rehabilitacion", eco) == "bueno"
    assert v.categoria_despues("malo", "mantenimiento", eco) == "regular"
    assert v.categoria_despues("bueno", "mantenimiento", eco) == "bueno"            # mantenimiento deja «regular», pero no baja un tramo bueno
    assert v.categoria_despues("sin_dato", "rehabilitacion", eco) is None            # sin inspección: pendiente
    assert v.categoria_despues(None, "rehabilitacion", eco) is None
    assert v.categoria_despues("malo", None, eco) is None and v.categoria_despues("malo", float("nan"), eco) is None
    assert v.categoria_despues("malo", "obra_que_no_existe", eco) is None


def test_estado_de_la_obra_cubre_todos_los_casos():
    fila = lambda **k: pd.Series({"tramo_id": "A", "indice_condicion": 50.0, "tipo_obra": "mejoramiento", **k})
    assert v.estado_obra(fila(indice_condicion=float("nan")), {}) == "sin_inspeccion"
    assert v.estado_obra(fila(tipo_obra=None), {}) == "sin_obra"
    assert v.estado_obra(fila(tipo_obra=float("nan")), {}) == "sin_obra"
    assert v.estado_obra(fila(), {}) == "fuera_del_ranking"
    assert v.estado_obra(fila(), {"A": {"financiado": True}}) == "financiado"
    assert v.estado_obra(fila(), {"A": {"financiado": False}}) == "no_alcanza"


# ---------------------------------------------------------------- la API
@pytest.mark.parametrize("pid", IDS)
def test_la_vista_de_cada_proyecto_se_arma_y_es_json_valido(client, pid):
    r = client.get(f"/api/proyectos/{pid}/vista")
    assert r.status_code == 200
    j = json.loads(r.text)                                                              # sin NaN: JSON estricto
    json.dumps(j, allow_nan=False)
    assert j["disponible"] is True and j["es_maqueta"] is True and j["tramos"]
    assert [t["n"] for t in j["tramos"]] == list(range(1, len(j["tramos"]) + 1))
    assert [t["km_ini"] for t in j["tramos"]] == sorted(t["km_ini"] for t in j["tramos"])
    w, h = j["marco"]["ancho_m"], j["marco"]["alto_m"]
    assert v.ASPECTO_MIN - 1e-6 <= w / h <= v.ASPECTO_MAX + 1e-6
    for t in j["tramos"]:                                                               # todo el camino cae dentro del recuadro
        assert len(t["geometria"]) >= 2 and all(0 <= x <= w and 0 <= y <= h for x, y in t["geometria"])
        assert t["estado_obra"] in v.ESTADOS_OBRA


def test_el_despues_solo_cambia_en_los_tramos_financiados(client):
    for pid in IDS:
        j = client.get(f"/api/proyectos/{pid}/vista").json()
        for t in j["tramos"]:
            if t["estado_obra"] == "sin_inspeccion":
                assert t["categoria_condicion"] in (None, "sin_dato") and t["categoria_despues"] is None
            elif t["estado_obra"] != "financiado":
                assert t["categoria_despues"] == t["categoria_condicion"]
            else:
                orden = v.ORDEN_CONDICION
                assert orden.index(t["categoria_despues"]) >= orden.index(t["categoria_condicion"])


def test_el_presupuesto_cero_no_financia_nada_y_uno_enorme_financia_lo_que_tiene_obra(client):
    cero = client.get("/api/proyectos/P-004/vista?presupuesto=0").json()
    assert cero["resumen"]["financiado"] == 0 and cero["resumen"]["costo_financiado_proyecto"] == 0
    assert cero["resumen"]["km"]["hoy"] == cero["resumen"]["km"]["despues"]
    grande = client.get("/api/proyectos/P-004/vista?presupuesto=1000000000").json()
    r = grande["resumen"]
    assert r["no_alcanza"] == 0 and r["financiado"] >= 1
    assert r["km"]["despues"]["malo"] + r["km"]["despues"]["muy_malo"] <= r["km"]["hoy"]["malo"] + r["km"]["hoy"]["muy_malo"]
    assert grande["presupuesto"]["valor"] == 1000000000 and grande["presupuesto"]["por_defecto"] > 0


def test_el_costo_financiado_del_proyecto_no_pasa_del_presupuesto_ni_del_costo_total(client):
    for pid in IDS:
        j = client.get(f"/api/proyectos/{pid}/vista?presupuesto=5000000").json()
        assert j["resumen"]["costo_financiado_proyecto"] <= 5_000_000
        assert j["resumen"]["costo_financiado_proyecto"] <= j["resumen"]["costo_obras_proyecto"]
        assert sum(j["resumen"][e] for e in v.ESTADOS_OBRA) == j["resumen"]["tramos"]


def test_el_escenario_climatico_cambia_el_riesgo_y_se_valida(client):
    j = client.get("/api/proyectos/P-002/vista?escenario=ssp585_2050").json()
    assert j["escenario"] == "ssp585_2050" and {e["id"] for e in j["escenarios"]} >= {"historico", "ssp585_2050"}
    assert all(set(t["riesgo"]) == {e["id"] for e in j["escenarios"]} for t in j["tramos"])
    assert any(t["riesgo"]["ssp585_2050"] > t["riesgo"]["historico"] for t in j["tramos"])
    assert client.get("/api/proyectos/P-002/vista?escenario=zzz").status_code == 422
    assert client.get("/api/proyectos/P-002/vista?presupuesto=-5").status_code == 422
    assert client.get("/api/proyectos/NO-EXISTE/vista").status_code == 404


def test_el_relieve_es_del_dem_ficticio_y_los_cauces_y_cruces_estan_en_el_recuadro(client):
    j = client.get("/api/proyectos/P-002/vista").json()
    rel = j["relieve"]
    assert rel["dem"]["ficticio"] is True and rel["dem"]["estado"] == "MAQUETA" and len(rel["z"]) == rel["nx"] * rel["ny"] and rel["pct_sin_dato"] == 0.0
    assert all(460 < z < 1150 for z in rel["z"] if z is not None) and j["relieve_motivo"] is None
    w, h = j["marco"]["ancho_m"], j["marco"]["alto_m"]
    assert j["cauces"] and all(0 <= x <= w + 1 and 0 <= y <= h + 1 for linea in j["cauces"] for x, y in linea)
    ids = {t["tramo_id"] for t in j["tramos"]}
    assert j["cruces"] and all(c["tramo_id"] in ids for c in j["cruces"])
    por_tramo = {t["tramo_id"]: t["cruces_cauce"] for t in j["tramos"]}
    assert all(por_tramo[c["tramo_id"]] >= 1 for c in j["cruces"])                      # un punto de cruce solo en tramos que el sistema cuenta con cruce


def test_sin_dem_no_hay_relieve_y_se_dice_por_que_sin_inventar(client):
    (settings.sample_dir / "dem_demo.tif").unlink()
    from app import pipeline
    pipeline.invalidar()
    j = client.get("/api/proyectos/P-002/vista").json()
    assert j["disponible"] is True and j["relieve"] is None and "DEM" in j["relieve_motivo"]
    assert j["tramos"] and any("no disponible" in o["nombre"] for o in j["origen"])


def test_un_dem_que_no_cubre_la_zona_no_dibuja_relieve(client, tmp_path):
    rasterio = pytest.importorskip("rasterio")
    import numpy as np
    from rasterio.transform import from_origin
    ruta = tmp_path / "lejos.tif"                                                          # un DEM en otro lugar de Honduras: no cubre el camino
    with rasterio.open(ruta, "w", driver="GTiff", height=100, width=100, count=1, dtype="float32", crs="EPSG:4326", nodata=-9999.0, transform=from_origin(-86.0, 15.0, 0.0004, 0.0004)) as dst:
        dst.write(np.full((100, 100), 100, "float32"), 1)
    d = {"ruta": ruta, "estado": "MAQUETA"}
    rel, motivo = v.relieve(400000.0, 1600000.0, 3000.0, 2000.0, d)
    assert rel is None and "no cubre" in motivo
    rel, motivo = v.relieve(0, 0, 10, 10, None)
    assert rel is None and "No hay un DEM" in motivo


def test_la_vista_declara_sus_limites_y_cita_estado_y_fuente_de_lo_que_usa(client):
    j = client.get("/api/proyectos/P-004/vista").json()
    txt = " ".join(j["limites"])
    assert "supuesta" in txt and "no modela" in txt and "TODA la red" in txt and "sin inspección" in txt
    por_nombre = {o["nombre"]: o for o in j["origen"]}
    despues = por_nombre["Condición después de la obra (condicion_despues)"]
    assert despues["estado"] == "supuesto" and despues["fuente"] is None                  # el supuesto se muestra como supuesto sin fuente, no se maquilla
    assert all("estado" in o and "fuente" in o for o in j["origen"])
    assert j["presupuesto"]["estado"] == "decision_usuaria"


def test_proyecto_sin_tramos_no_inventa_un_camino(resultado, cfg):
    vacio = resultado.tramos.iloc[0:0]
    j = v.armar_vista({"id": "P-900", "nombre": "Sin tramos"}, vacio, None, {}, cfg, None, True)
    assert j["disponible"] is False and j["tramos"] == [] and "no tiene tramos" in j["motivo"] and j["proyecto"]["id"] == "P-900"
    json.dumps(j, allow_nan=False)


def test_la_vista_no_modifica_los_tramos_de_la_red(client):
    from app import pipeline
    antes = pipeline.obtener().tramos.copy()
    client.get("/api/proyectos/P-004/vista?presupuesto=1000000000")
    assert antes.equals(pipeline.obtener().tramos)
