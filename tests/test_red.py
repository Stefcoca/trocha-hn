"""Red vial: segmentación, referencia lineal y topología."""
import geopandas as gpd
import pytest
from shapely.geometry import LineString, MultiLineString, Point

from app.network import segmentation as net

CRS = "EPSG:32616"


def red_T():
    """Troncal de 2 km (oeste→este) y un ramal de 1.2 km que sale hacia el norte en el km 1.0."""
    return gpd.GeoDataFrame({"carretera_id": ["A", "B"], "superficie": ["pavimentada", "no_pavimentada"]},
                            geometry=[LineString([(0, 0), (2000, 0)]), LineString([(1000, 5), (1000, 1205)])], crs=CRS)


def test_cortes_y_cola_corta():
    assert net.cortes(2000, 500, 125) == [(0, 500), (500, 1000), (1000, 1500), (1500, 2000)]
    assert net.cortes(1100, 500, 125) == [(0, 500), (500, 1100)]          # cola de 100 m se une
    assert net.cortes(1200, 500, 125) == [(0, 500), (500, 1000), (1000, 1200)]
    assert net.cortes(300, 500, 125) == [(0, 300)]
    assert net.cortes(0, 500, 125) == []


def test_segmentar_conserva_longitud_e_ids():
    t = net.segmentar(red_T(), 500, 125)
    assert list(t[t.carretera_id == "A"].tramo_id) == ["A-00000", "A-00500", "A-01000", "A-01500"]
    assert t.longitud_m.sum() == pytest.approx(3200, abs=0.5)
    assert t.geometry.length.sum() == pytest.approx(3200, abs=0.5)
    b = t[t.carretera_id == "B"]
    assert list(b.km_fin) == [0.5, 1.0, 1.2]
    assert t.iloc[0]["superficie"] == "pavimentada"     # hereda atributos de la carretera


def test_segmentar_exige_crs_metrico_y_une_multilinea():
    with pytest.raises(ValueError):
        net.segmentar(red_T().to_crs("EPSG:4326"))
    multi = gpd.GeoDataFrame({"carretera_id": ["M"]}, geometry=[MultiLineString([[(0, 0), (400, 0)], [(400, 0), (900, 0)]])], crs=CRS)
    assert net.segmentar(multi, 500, 125).longitud_m.sum() == pytest.approx(900)


def test_uniones_y_arbol_de_dependencia():
    red = red_T()
    t = net.segmentar(red, 500, 125)
    u = net.uniones(red, 30)
    assert u == [{"ramal": "B", "extremo": "inicio", "en": "A", "abscisa_m": pytest.approx(1000)}]
    assert net.ramales_por_tramo(t, u) in ({"A-00500": ["B"]}, {"A-01000": ["B"]})
    ady = net.construir_grafo(t, u)
    raiz = net.tramo_mas_cercano(t, Point(0, 0))
    assert raiz == "A-00000"
    dist, padre, desc = net.arbol_dependencia(ady, raiz, dict(zip(t.tramo_id, t.longitud_m)))
    assert len(desc["A-00000"]) == len(t) - 1                 # todo depende del primer tramo
    assert desc["A-01500"] == set() and desc["B-01000"] == set()
    assert {"B-00000", "B-00500", "B-01000"} <= desc["A-00500"]
    assert dist["A-01500"] == pytest.approx(1500)             # centro a centro


def test_sin_union_fuera_de_tolerancia():
    red = red_T()
    red.loc[1, "geometry"] = LineString([(1000, 80), (1000, 1280)])
    assert net.uniones(red, 30) == []


def test_localizar_puntos_en_red():
    t = net.segmentar(red_T(), 500, 125)
    pts = gpd.GeoSeries([Point(250, 10), Point(1005, 700), Point(5000, 5000)], crs=CRS)
    r = net.localizar_en_red(t, pts, 25)
    assert list(r.tramo_id[:2]) == ["A-00000", "B-00500"] and r.tramo_id.isna().iloc[2]      # fuera de tolerancia
    assert r.distancia_m.iloc[0] == pytest.approx(10)


def test_red_de_maqueta(resultado):
    T = resultado.tramos
    assert 40 <= T.longitud_m.sum() / 1000 <= 60 and T.carretera_id.nunique() == 7
    assert T.tramo_id.is_unique and T.dist_origen_km.notna().all()      # toda la red conecta con el origen
    assert T.ramales_conectados.sum() == 6                              # 5 ramales + 1 subramal
    assert T.loc[T.tramo_id == "RD01-00000", "tramos_dependientes"].iloc[0] == len(T) - 1


def test_red_real_sin_columnas_opcionales_no_rompe_el_pipeline(tmp_path):
    """Una red vial real puede no traer `ancho_m`, `tpda` ni `clasificacion` (son opcionales en el esquema):
    el pipeline debe usar el ancho por defecto de la superficie y no caerse (antes daba 500 en toda la API)."""
    import json

    from app.config import settings
    from app.data.backends import LocalBackend
    from app.pipeline import construir

    red = json.loads((settings.sample_dir / "red_vial.geojson").read_text(encoding="utf-8"))
    for f in red["features"]:
        for k in ("ancho_m", "tpda", "clasificacion"):
            f["properties"].pop(k, None)
    (tmp_path / "red_vial").mkdir()
    (tmp_path / "red_vial" / "red_vial.geojson").write_text(json.dumps(red), encoding="utf-8")

    res = construir(LocalBackend(real_dir=tmp_path, local_dir=tmp_path / "local"))
    assert len(res.tramos) > 0
    assert res.tramos.ancho_m.notna().all()          # salió del ancho por defecto de cada superficie


def test_estadisticas_reales_con_decimales_sustituyen_a_la_grilla_de_enteros(resultado, tmp_path):
    """La grilla de la maqueta trae lluvia en enteros; un CSV real (Open-Meteo, Earth Engine) trae decimales.
    Antes eso tumbaba el pipeline (pandas no deja meter 1985.6 en una columna entera)."""
    from app.data.backends import LocalBackend
    from app.pipeline import construir

    tid = resultado.tramos.tramo_id.iloc[0]
    (tmp_path / "estadisticas_tramo").mkdir()
    (tmp_path / "estadisticas_tramo" / "estadisticas_tramo.csv").write_text(
        f"tramo_id,lluvia_anual_mm,lluvia_max_24h_mm\n{tid},1985.6,91.8\n", encoding="utf-8")
    res = construir(LocalBackend(real_dir=tmp_path, local_dir=tmp_path / "local"))
    fila = res.tramos.set_index("tramo_id").loc[tid]
    assert fila.lluvia_anual_mm == 1985.6 and fila.lluvia_max_24h_mm == 91.8
