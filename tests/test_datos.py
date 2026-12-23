"""Capa de datos: validación de esquemas, mapeo de columnas, reproyección y reemplazo MAQUETA → REAL."""
import json

import geopandas as gpd
import pandas as pd
import pytest
import yaml
from shapely.geometry import LineString, Point

from app.config import settings
from app.data import backends
from app.data.normalize import aplicar_mapeo, leer_crudo, normalizar, validar, ErrorDataset

ESQ_RED = None


@pytest.fixture(scope="module")
def esquemas():
    return backends.esquemas()


def red_utm():
    """Red 'institucional' en UTM 16N con nombres de columna distintos a los internos."""
    return gpd.GeoDataFrame({"CODIGO": ["V-101", "V-102"], "NOMBRE": ["Vía Real 1", "Vía Real 2"], "RODADURA": ["Asfalto", "Material Selecto"]},
                            geometry=[LineString([(390000, 1568000), (393000, 1568500)]), LineString([(391500, 1568250), (391600, 1570000)])],
                            crs="EPSG:32616")


MAPEO_RED = {"columnas": {"carretera_id": "CODIGO", "nombre": "NOMBRE", "superficie": "RODADURA"},
             "valores": {"superficie": {"asfalto": "pavimentada", "material selecto": "no_pavimentada"}},
             "constantes": {"jerarquia": "ramal"}}


def test_todas_las_maquetas_cumplen_su_esquema(esquemas):
    b = backends.LocalBackend(real_dir="/no/existe")
    for ds, d in esquemas.items():
        e = b.estado(ds)
        hay_maqueta = (not d.get("opcional")) or (b.sample_dir / d["interno"]["archivo"]).exists()   # un opcional puede o no traer maqueta
        assert e.estado == ("MAQUETA" if hay_maqueta else "FALTANTE"), ds
        assert (not hay_maqueta) or e.registros > 0, ds


def test_maqueta_marcada_como_ficticia():
    import json
    for f in settings.sample_dir.glob("*.geojson"):
        fc = json.loads(f.read_text(encoding="utf-8"))
        assert fc["metadata"]["ficticio"] is True and all(x["properties"]["ficticio"] for x in fc["features"]), f.name
    assert "FICTICIOS" in (settings.sample_dir / "proyectos.json").read_text(encoding="utf-8")


def test_validar_detecta_errores(esquemas):
    esq = esquemas["red_vial"]["interno"]
    ok = aplicar_mapeo(red_utm().to_crs("EPSG:4326"), MAPEO_RED)
    assert validar(ok, esq) == []
    assert any("carretera_id" in e for e in validar(ok.drop(columns="carretera_id"), esq))
    mal = ok.copy(); mal["superficie"] = ["pavimentada", "adoquin"]
    assert any("no permitidos" in e for e in validar(mal, esq))
    dup = ok.copy(); dup["carretera_id"] = "X"
    assert any("único" in e for e in validar(dup, esq))
    puntos = ok.copy(); puntos["geometry"] = [Point(-88, 14), Point(-88, 14.1)]
    assert any("Geometría esperada LineString" in e for e in validar(puntos, esq))
    sin_reproyectar = aplicar_mapeo(red_utm(), MAPEO_RED).set_crs("EPSG:4326", allow_override=True)
    assert any("fuera de rango" in e for e in validar(sin_reproyectar, esq))
    num = ok.copy(); num["ancho_m"] = ["seis", "5"]
    assert any("numérico" in e for e in validar(num, esq))
    assert validar(ok.iloc[0:0], esq) == ["El dataset está vacío"]
    assert validar(pd.DataFrame({"a": [1]}), esq)[0].startswith("Se esperaba geometría")


def test_mapeo_columnas_inexistentes():
    with pytest.raises(ErrorDataset, match="no están en el archivo"):
        aplicar_mapeo(red_utm(), {"columnas": {"carretera_id": "NO_EXISTE"}})


def test_shapefile_utm_se_reproyecta(tmp_path, esquemas):
    ruta = tmp_path / "red.shp"
    red_utm().to_file(ruta)
    df, errores = normalizar(ruta, esquemas["red_vial"]["interno"], MAPEO_RED)
    assert errores == [] and df.crs.to_epsg() == 4326
    assert -88.1 < df.total_bounds[0] < -87.9 and 14.1 < df.total_bounds[1] < 14.3     # UTM 16N → lon/lat de Honduras
    assert list(df.superficie) == ["pavimentada", "no_pavimentada"] and list(df.jerarquia) == ["ramal", "ramal"]


def test_archivo_sin_crs_pide_crs_origen(tmp_path, esquemas):
    ruta = tmp_path / "red.shp"
    red_utm().to_file(ruta)
    (tmp_path / "red.prj").unlink()
    _, errores = normalizar(ruta, esquemas["red_vial"]["interno"], MAPEO_RED)
    assert "no declara sistema de coordenadas" in errores[0] and "EPSG:32616" in errores[0]
    df, errores = normalizar(ruta, esquemas["red_vial"]["interno"], {**MAPEO_RED, "crs_origen": "EPSG:32616"})
    assert errores == [] and df.crs.to_epsg() == 4326


def test_csv_con_coordenadas(tmp_path, esquemas):
    ruta = tmp_path / "centros.csv"
    pd.DataFrame({"NOMBRE_CENTRO": ["Escuela Real"], "LONGITUD": [-88.01], "LATITUD": [14.19]}).to_csv(ruta, index=False)
    df, errores = normalizar(ruta, esquemas["escuelas"]["interno"], {"col_lon": "LONGITUD", "col_lat": "LATITUD", "columnas": {"nombre": "NOMBRE_CENTRO"}})
    assert errores == [] and df.geometry.iloc[0].x == pytest.approx(-88.01)
    with pytest.raises(ErrorDataset):
        leer_crudo(ruta, col_lon="X", col_lat="Y")


def test_reemplazo_por_datos_reales(datos_tmp):
    """Soltar un shapefile real en data/real/<dataset>/ + mapeo → el sistema lo valida y lo usa."""
    from app import pipeline

    antes = pipeline.obtener()
    assert antes.estados["escuelas"].estado == "MAQUETA"
    carpeta = datos_tmp / "real" / "escuelas"
    carpeta.mkdir(parents=True)
    xy = antes.tramos.geometry.iloc[10].interpolate(0.5, normalized=True)
    gpd.GeoDataFrame({"NOM": ["Escuela Real Única"]}, geometry=[xy], crs="EPSG:4326").to_crs("EPSG:32616").to_file(carpeta / "centros_seduc.shp")

    backends.reiniciar_backend(); pipeline.invalidar()
    sin_mapeo = pipeline.obtener()                                     # falta el mapeo → se rechaza y sigue la maqueta
    e = sin_mapeo.estados["escuelas"]
    assert e.estado == "MAQUETA" and "nombre" in e.errores[0] and e.archivo_real_rechazado.endswith("centros_seduc.shp")

    mapeo = datos_tmp / "mapeo.yaml"
    mapeo.write_text(yaml.safe_dump({"datasets": {"escuelas": {"columnas": {"nombre": "NOM"}}}}), encoding="utf-8")
    import app.data.backends as B
    original = B.mapeos
    B.mapeos = lambda: yaml.safe_load(mapeo.read_text())["datasets"]
    try:
        backends.reiniciar_backend(); pipeline.invalidar()
        con = pipeline.obtener()
        assert con.estados["escuelas"].estado == "REAL" and con.estados["escuelas"].registros == 1
        assert con.tramos.escuelas.sum() < antes.tramos.escuelas.sum() and con.tramos.escuelas.max() == 1
        assert con.estados["red_vial"].estado == "MAQUETA"            # el resto sigue siendo maqueta
    finally:
        B.mapeos = original


def test_estadisticas_externas_sustituyen_grilla(datos_tmp):
    from app import pipeline

    base = pipeline.obtener()
    tid = base.tramos.tramo_id.iloc[5]
    carpeta = datos_tmp / "real" / "estadisticas_tramo"
    carpeta.mkdir(parents=True)
    pd.DataFrame({"tramo_id": [tid, "NO-EXISTE"], "lluvia_max_24h_mm": [219.0, 100.0], "pendiente_pct": [None, 5.0], "bosque_pct": [42.0, 1.0]}).to_csv(carpeta / "estadisticas_tramo.csv", index=False)
    backends.reiniciar_backend(); pipeline.invalidar()
    r = pipeline.obtener()
    fila = r.tramos.set_index("tramo_id").loc[tid]
    antes = base.tramos.set_index("tramo_id").loc[tid]
    assert r.estados["estadisticas_tramo"].estado == "REAL"
    assert fila.lluvia_max_24h_mm == 219 and fila.pendiente_pct == antes.pendiente_pct     # el vacío no pisa el dato de grilla
    assert fila.riesgo_climatico > antes.riesgo_climatico
    assert r.detalle[tid]["externas"]["bosque_pct"] == 42
    assert any("estadisticas_tramo" in a for a in r.avisos)


def test_backend_supabase_exige_credenciales(monkeypatch):
    monkeypatch.setattr(settings, "data_backend", "supabase")
    monkeypatch.setattr(settings, "supabase_url", "")
    backends.reiniciar_backend()
    with pytest.raises(RuntimeError, match="SUPABASE_URL"):
        backends.get_backend()
    monkeypatch.setattr(settings, "data_backend", "local")
    backends.reiniciar_backend()


def _escribir_dataset(datos_tmp, ds, filas, fuente=None):
    carpeta = datos_tmp / "real" / ds
    carpeta.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(filas).to_csv(carpeta / f"{ds}.csv", index=False)
    if fuente:
        (carpeta / "FUENTE.json").write_text(json.dumps(fuente), encoding="utf-8")


def _cobertura(datos_tmp, tids, **extra):
    filas = [{"tramo_id": t, "entorno_id": t.rsplit("-", 1)[0], "bosque_pct": 55.0, "matorral_pct": 0, "pastizal_pct": 45.0, "cultivo_pct": 0, "construido_pct": 0,
              "suelo_desnudo_pct": 0, "agua_permanente_pct": 0, "otras_clases_pct": 0, "copa_2000_pct": 60.0, "perdida_bosque_pct": 7.5} for t in tids]
    fuente = {"fuente": "Fuente de prueba", "fecha_descarga": "2026-12-21", "licencia": "CC BY 4.0", "entorno": {"buffer_via_m": 250, "estado": "supuesto"}}
    _escribir_dataset(datos_tmp, "cobertura_via", filas, {**fuente, **extra})


def _releer():
    from app import pipeline

    backends.reiniciar_backend()
    pipeline.invalidar()
    return pipeline.obtener()


def test_cobertura_via_llega_al_tramo_con_su_fuente_sin_tocar_nada_mas(datos_tmp):
    base = _releer()
    con, sin_fila = base.tramos.tramo_id.iloc[0], base.tramos.tramo_id.iloc[1]
    assert base.detalle[con]["externas"] is None and base.detalle[con]["procedencia_externas"] is None      # sin cobertura_via no entra nada
    _cobertura(datos_tmp, [con, "NO-EXISTE"])
    r = _releer()
    assert r.estados["cobertura_via"].estado == "REAL" and r.estados["estadisticas_tramo"].estado == "FALTANTE"
    assert r.detalle[con]["externas"] == {"bosque_pct": 55.0, "perdida_bosque_pct": 7.5}
    pr = r.detalle[con]["procedencia_externas"]["bosque_pct"]
    assert pr["dataset"] == "cobertura_via" and pr["fuente"] == "Fuente de prueba" and pr["entorno_id"] == con.rsplit("-", 1)[0]
    assert pr["nota"] == "Valor del entorno de la vía (250 m a cada lado), no del tramo."
    assert pr["buffer_via_m"] == 250
    assert r.detalle[sin_fila]["externas"] is None and r.detalle[sin_fila]["procedencia_externas"] is None
    assert any("cobertura_via: 1 filas" in a for a in r.avisos)
    pd.testing.assert_frame_equal(pd.DataFrame(r.tramos.drop(columns="geometry")), pd.DataFrame(base.tramos.drop(columns="geometry")))   # informativo
    assert r.detalle[con]["ambiental"] == base.detalle[con]["ambiental"]


def test_cobertura_via_no_pisa_lo_que_ya_trae_estadisticas_tramo(datos_tmp):
    tid = _releer().tramos.tramo_id.iloc[0]
    _escribir_dataset(datos_tmp, "estadisticas_tramo", [{"tramo_id": tid, "bosque_pct": 42.0, "perdida_bosque_pct": None}])
    _cobertura(datos_tmp, [tid])
    r = _releer()
    assert r.detalle[tid]["externas"]["bosque_pct"] == 42 and r.detalle[tid]["externas"]["perdida_bosque_pct"] == 7.5
    pr = r.detalle[tid]["procedencia_externas"]
    assert pr["bosque_pct"]["dataset"] == "estadisticas_tramo" and pr["bosque_pct"]["fuente"] == "sin fuente"
    assert pr["perdida_bosque_pct"]["dataset"] == "cobertura_via"
    assert any(a.startswith("bosque_pct: estadisticas_tramo ya trae valor en 1") for a in r.avisos)
    assert not any(a.startswith("perdida_bosque_pct:") for a in r.avisos)
