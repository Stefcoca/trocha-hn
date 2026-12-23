"""Dataset `localidades`: aldeas y caseríos con nombre y ubicación, sin exigir población (a diferencia de `comunidades`)."""
import json

from app.data import backends
from app.pipeline import obtener


def _geojson(feats):
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": p} for lon, lat, p in feats]}


def _escribir(datos_tmp, feats):
    carpeta = datos_tmp / "real" / "localidades"
    carpeta.mkdir()
    (carpeta / "localidades.geojson").write_text(json.dumps(_geojson(feats)), encoding="utf-8")
    backends.reiniciar_backend()


def test_sin_datos_la_capa_esta_vacia_y_no_es_un_error(client):
    r = client.get("/api/capas/localidades")
    assert r.status_code == 200 and r.json() == {"type": "FeatureCollection", "features": []}      # opcional y sin maqueta: se dice «vacía», no se inventa
    assert backends.get_backend().estado("localidades").estado == "FALTANTE"


def test_localidades_reales_sin_poblacion_validan_y_se_ven(client, datos_tmp):
    _escribir(datos_tmp, [(-87.47, 14.06, {"nombre": "Lepaterique"}), (-87.50, 14.10, {"nombre": "La Mutuosa", "poblacion": None})])
    e = backends.get_backend().estado("localidades")
    assert e.estado == "REAL" and e.registros == 2
    nombres = [f["properties"]["nombre"] for f in client.get("/api/capas/localidades").json()["features"]]
    assert nombres == ["Lepaterique", "La Mutuosa"]


def test_localidades_no_alimentan_los_beneficiarios(client, datos_tmp):
    """Sin población no se calculan beneficiarios: las localidades solo se muestran, `comunidades` sigue siendo lo que cuenta."""
    antes = obtener().tramos.poblacion_directa.sum()
    _escribir(datos_tmp, [(-87.47, 14.06, {"nombre": "Lepaterique"})])
    from app import pipeline
    pipeline.invalidar()
    assert obtener().tramos.poblacion_directa.sum() == antes


def test_un_nombre_vacio_se_rechaza(datos_tmp):
    _escribir(datos_tmp, [(-87.47, 14.06, {"nombre": None})])
    e = backends.get_backend().estado("localidades")
    assert e.estado == "FALTANTE" and e.errores                     # no se acepta una localidad sin nombre


# ---------------- con la red real no se carga maqueta ----------------
def _red_real(datos_tmp):
    import shutil

    (datos_tmp / "real" / "red_vial").mkdir()
    shutil.copy(datos_tmp / "sample" / "red_vial.geojson", datos_tmp / "real" / "red_vial" / "red_vial.geojson")
    backends.reiniciar_backend()
    from app import pipeline
    pipeline.invalidar()


def test_con_la_red_de_maqueta_las_capas_se_muestran_completas(client):
    fc = client.get("/api/capas/puntos_interes").json()
    assert len(fc["features"]) > 0
    assert any(f["properties"].get("ficticio") for f in fc["features"])


def test_con_la_red_real_las_capas_sin_dato_real_salen_vacias_no_con_maqueta(client, datos_tmp):
    """Con red real la maqueta (de otro lugar) ni se carga: una capa sin dato real es una capa vacía, no puntos ficticios."""
    _red_real(datos_tmp)
    for capa in ("puntos_interes", "centros_salud", "areas_protegidas", "zonas_productivas"):
        assert client.get(f"/api/capas/{capa}").json()["features"] == [], capa
    assert client.get("/api/capas/comunidades").json()["features"] == []


def test_lo_real_si_se_dibuja_aunque_la_red_sea_real(client, datos_tmp):
    _red_real(datos_tmp)
    _escribir(datos_tmp, [(-87.47, 14.06, {"nombre": "Lepaterique"})])
    fc = client.get("/api/capas/localidades").json()
    assert [f["properties"]["nombre"] for f in fc["features"]] == ["Lepaterique"] 


def test_la_poblacion_estimada_lleva_su_fuente_en_cada_localidad(client, datos_tmp):
    """Una población estimada nunca viaja sola: `poblacion_fuente` dice que es estimación y de dónde sale; sin estimación queda vacío, no 0."""
    _escribir(datos_tmp, [(-87.47, 14.06, {"nombre": "Lepaterique", "poblacion": 2920, "poblacion_fuente": "Estimación WorldPop 2025 (no es censo)"}),
                          (-87.50, 14.10, {"nombre": "La Mutuosa", "poblacion": None, "poblacion_fuente": None})])
    assert backends.get_backend().estado("localidades").estado == "REAL"
    f = {x["properties"]["nombre"]: x["properties"] for x in client.get("/api/capas/localidades").json()["features"]}
    assert f["Lepaterique"]["poblacion"] == 2920 and "no es censo" in f["Lepaterique"]["poblacion_fuente"]
    assert f["La Mutuosa"]["poblacion"] is None
