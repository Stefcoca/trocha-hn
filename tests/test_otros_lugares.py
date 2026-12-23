"""Dataset `otros_lugares`: lugares de contexto (comercios, oficinas) sin verificar; solo se ven en el mapa y no alimentan ningún cálculo."""
import json

from app.data import backends


def _escribir(datos_tmp, feats):
    carpeta = datos_tmp / "real" / "otros_lugares"
    carpeta.mkdir()
    fc = {"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": p} for lon, lat, p in feats]}
    (carpeta / "otros_lugares.geojson").write_text(json.dumps(fc), encoding="utf-8")
    backends.reiniciar_backend()


def test_sin_datos_la_capa_esta_vacia_y_no_es_un_error(client):
    r = client.get("/api/capas/otros_lugares")
    assert r.status_code == 200 and r.json() == {"type": "FeatureCollection", "features": []}
    assert backends.get_backend().estado("otros_lugares").estado == "FALTANTE"       # opcional y sin maqueta: se dice «vacía», no se inventa


def test_los_lugares_se_ven_con_su_categoria_y_confianza_y_no_cambian_los_calculos(client, datos_tmp):
    antes = client.get("/api/zona").json()
    _escribir(datos_tmp, [(-87.44, 14.07, {"nombre": "Farmacia Demo", "categoria": "pharmacy_and_drug_store", "confianza": 0.66})])
    assert backends.get_backend().estado("otros_lugares").estado == "REAL"
    f = client.get("/api/capas/otros_lugares").json()["features"]
    assert [x["properties"]["nombre"] for x in f] == ["Farmacia Demo"] and f[0]["properties"]["confianza"] == 0.66
    assert client.get("/api/zona").json() == antes       # solo contexto: la cobertura de servicios no cambia
