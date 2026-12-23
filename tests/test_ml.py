"""Pipeline de visión: solo la lógica que NO necesita GPU ni pesos (georreferenciación, conversión, agregación)."""
import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import LineString

from app.network import segmentation as net
from ml import extract_frames, geo, predict_video, prepare_dataset
from ml.aggregate import agregar_por_tramo, severidad_por_area

GPX = """<?xml version="1.0"?><gpx xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>
<trkpt lat="14.0000" lon="-88.0000"><time>2026-09-15T14:00:00Z</time></trkpt>
<trkpt lat="14.0000" lon="-87.9990"><time>2026-09-15T14:00:10Z</time></trkpt>
<trkpt lat="14.0000" lon="-87.9990"><time>2026-09-15T14:00:40Z</time></trkpt>
<trkpt lat="14.0000" lon="-87.9980"><time>2026-09-15T14:00:50Z</time></trkpt>
</trkseg></trk></gpx>"""

SRT = """1
00:00:00,000 --> 00:00:01,000
[iso : 100] [latitude: 14.000000] [longitude: -88.000000] [altitude: 800]

2
00:00:01,000 --> 00:00:02,000
[iso : 100] [latitude: 14.000090] [longitude: -88.000000] [altitude: 800]

3
00:00:02,000 --> 00:00:03,000
GPS(-88.000000, 14.000180, 15)
"""


def test_haversine():
    assert geo.haversine_m(14, -88, 14, -88) == 0
    assert geo.haversine_m(0, 0, 0, 1) == pytest.approx(111195, rel=1e-3)


def test_gpx_e_interpolacion(tmp_path):
    f = tmp_path / "t.gpx"
    f.write_text(GPX)
    pts = geo.leer_gpx(f)
    assert [p["t"] for p in pts] == [0, 10, 40, 50]
    dist = geo.distancia_acumulada(pts)
    assert dist[1] == pytest.approx(107.9, abs=0.5) and dist[2] == dist[1]            # parado entre t=10 y t=40
    p = geo.posicion_en(pts, 5, dist)
    assert p["lon"] == pytest.approx(-87.9995) and p["dist_m"] == pytest.approx(dist[1] / 2)
    assert geo.posicion_en(pts, 25)["lon"] == pytest.approx(-87.9990)
    assert geo.posicion_en(pts, 51) is None and geo.posicion_en(pts, -1) is None
    f.write_text(GPX.replace("<time>2026-09-15T14:00:10Z</time>", ""))
    with pytest.raises(ValueError, match="hora"):
        geo.leer_gpx(f)


def test_frames_cada_x_metros_ignoran_paradas(tmp_path):
    f = tmp_path / "t.gpx"
    f.write_text(GPX)
    pts = geo.leer_traza(f)
    fr = geo.tiempos_cada_x_metros(pts, 20)
    total = geo.distancia_acumulada(pts)[-1]
    assert len(fr) == int(total // 20) + 1
    assert [round(x["dist_m"]) for x in fr[:3]] == [0, 20, 40]
    assert not any(10.5 < x["t"] < 39.5 for x in fr)                                  # vehículo detenido: no se repiten fotos
    with pytest.raises(ValueError):
        geo.tiempos_cada_x_metros(pts, 0)
    plan = extract_frames.planificar(pts, 20, desfase_s=5, duracion_video_s=30, prefijo="rec1")
    assert plan[0]["frame_id"] == "rec1_000000" and all(0 <= x["t_video_s"] <= 30 for x in plan)
    assert len(plan) < len(fr)
    extract_frames.escribir_csv(plan, tmp_path / "frames.csv")
    assert list(pd.read_csv(tmp_path / "frames.csv").columns) == extract_frames.CAMPOS


def test_srt_formatos(tmp_path):
    f = tmp_path / "t.srt"
    f.write_text(SRT)
    pts = geo.leer_srt(f)
    assert [(p["t"], round(p["lat"], 5), p["lon"]) for p in pts] == [(0, 14.0, -88.0), (1, 14.00009, -88.0), (2, 14.00018, -88.0)]
    f.write_text("1\n00:00:00,000 --> 00:00:01,000\nsin gps\n")
    with pytest.raises(ValueError):
        geo.leer_srt(f)
    with pytest.raises(ValueError):
        geo.leer_traza(tmp_path / "t.xyz")          # un formato que no se lee (los que sí: ver tests/test_trazas.py)


VOC = """<annotation><size><width>1000</width><height>500</height></size>
<object><name>D40</name><bndbox><xmin>100</xmin><ymin>200</ymin><xmax>300</xmax><ymax>300</ymax></bndbox></object>
<object><name>D00</name><bndbox><xmin>900</xmin><ymin>0</ymin><xmax>1100</xmax><ymax>500</ymax></bndbox></object>
<object><name>D43</name><bndbox><xmin>1</xmin><ymin>1</ymin><xmax>50</xmax><ymax>50</ymax></bndbox></object>
</annotation>"""


def test_voc_a_yolo_y_clases():
    clases = prepare_dataset.cargar_clases("pavimentada")
    mapa = prepare_dataset.mapa_rdd(clases)
    assert mapa == {"D00": 0, "D10": 1, "D20": 2, "D40": 3}
    lineas = prepare_dataset.voc_a_yolo(VOC, mapa)
    assert lineas[0] == "3 0.200000 0.500000 0.200000 0.200000"
    assert lineas[1] == "0 0.950000 0.500000 0.100000 1.000000"                       # caja recortada al borde
    assert len(lineas) == 2                                                           # D43 no está en el esquema
    assert [c["id"] for c in clases] == list(range(len(clases)))
    np_ = prepare_dataset.cargar_clases("no_pavimentada")
    assert [c["id"] for c in np_] == list(range(len(np_))) and not any(c.get("rdd2022") for c in np_)


def test_clases_coinciden_con_config_de_condicion(cfg):
    for sup in ("pavimentada", "no_pavimentada"):
        nombres = {c["nombre"] for c in prepare_dataset.cargar_clases(sup)}
        assert nombres <= set(cfg["condicion"][sup]["danos"]), sup                     # toda clase del modelo tiene peso en el índice


def test_todo_codigo_del_indice_tiene_forma_de_captura(cfg):
    """Cada código de daño de condicion.yaml es etiqueta del modelo, atributo manual o clase futura: ninguno queda sin definir."""
    from pathlib import Path

    import yaml

    cl = yaml.safe_load((Path(prepare_dataset.__file__).parent / "classes.yaml").read_text(encoding="utf-8"))
    for sup in ("pavimentada", "no_pavimentada"):
        definidos = {c["nombre"] for c in cl[sup]["clases"]} | set(cl[sup].get("atributos_manuales", [])) | set(cl[sup].get("clases_futuras", []))
        assert set(cfg["condicion"][sup]["danos"]) <= definidos, (sup, set(cfg["condicion"][sup]["danos"]) - definidos)


def test_particion_determinista_y_por_recorrido():
    partes = [prepare_dataset.particion(f"img_{i}", 0.15, 0.05) for i in range(2000)]
    assert partes == [prepare_dataset.particion(f"img_{i}", 0.15, 0.05) for i in range(2000)]
    assert 0.74 < partes.count("train") / 2000 < 0.86 and 0.02 < partes.count("test") / 2000 < 0.09
    assert len({prepare_dataset.particion(f"recorridoA_{i:06d}", 0.3, 0.2, grupo_por_prefijo=True) for i in range(50)}) == 1


@pytest.fixture
def tramos_m():
    red = gpd.GeoDataFrame({"carretera_id": ["A"], "superficie": ["pavimentada"]}, geometry=[LineString([(400000, 1548000), (401000, 1548000)])], crs="EPSG:32616")
    return net.segmentar(red, 500, 125)


def test_agregacion_por_tramo(tramos_m):
    cfg = {"confianza_minima": 0.35, "frames_minimos_por_tramo": 5, "distancia_max_a_via_m": 25, "severidad_por_area": {"media_desde": 0.02, "alta_desde": 0.08}}
    clases = prepare_dataset.cargar_clases("pavimentada")
    # 10 fotos en el primer tramo (cada 50 m), 3 en el segundo, 1 lejos de la vía
    xs = [400025 + 50 * i for i in range(10)] + [400600, 400700, 400800] + [400300]
    ys = [1548003] * 13 + [1548900]
    pts = gpd.GeoSeries(gpd.points_from_xy(xs, ys), crs="EPSG:32616").to_crs("EPSG:4326")
    frames = pd.DataFrame({"frame_id": [f"f{i}" for i in range(14)], "lat": pts.y, "lon": pts.x})
    det = pd.DataFrame([
        {"frame_id": "f0", "clase": 3, "confianza": 0.9, "w": 0.4, "h": 0.3},      # bache grande
        {"frame_id": "f0", "clase": 3, "confianza": 0.8, "w": 0.1, "h": 0.1},      # segundo bache en la misma foto: no suma extensión
        {"frame_id": "f1", "clase": 3, "confianza": 0.7, "w": 0.3, "h": 0.2},
        {"frame_id": "f2", "clase": 0, "confianza": 0.6, "w": 0.05, "h": 0.2},     # grieta fina
        {"frame_id": "f3", "clase": 0, "confianza": 0.2, "w": 0.5, "h": 0.5},      # baja confianza: descartada
        {"frame_id": "f10", "clase": 3, "confianza": 0.9, "w": 0.5, "h": 0.5},     # tramo con pocas fotos
        {"frame_id": "f13", "clase": 3, "confianza": 0.9, "w": 0.5, "h": 0.5},     # fuera de la red
        {"frame_id": "f4", "clase": 99, "confianza": 0.9, "w": 0.5, "h": 0.5},     # clase desconocida
    ])
    insp, danos, res = agregar_por_tramo(frames, det, tramos_m, clases, cfg, fecha="2026-10-01")
    assert res["frames_fuera_de_la_red"] == 1 and res["tramos_con_pocas_imagenes"] == ["A-00500"] and res["detecciones_usadas"] == 5
    assert list(insp.inspeccion_id) == ["VIS-20261001-A-00000"] and insp.iloc[0].metodo == "modelo_vision"
    d = danos.set_index("tipo")
    assert d.loc["bache", "extension_pct"] == 20.0 and d.loc["bache", "severidad"] == "alta"       # 2 de 10 fotos; área media 0.09
    assert d.loc["grieta_longitudinal", "extension_pct"] == 10.0 and d.loc["grieta_longitudinal", "severidad"] == "baja"
    assert severidad_por_area(0.05, cfg) == "media"


def test_salida_del_modelo_es_ingerible(tramos_m, cfg):
    """Lo que produce la agregación cumple el esquema interno y sirve para calcular el índice."""
    from app.condition.index import indice_condicion
    from app.data.backends import esquemas
    from app.data.normalize import validar

    todo = predict_video.cargar_clases()
    pts = gpd.GeoSeries(gpd.points_from_xy([400010 + 5 * i for i in range(190)], [1548002] * 190), crs="EPSG:32616").to_crs("EPSG:4326")
    frames = pd.DataFrame({"frame_id": [f"rec_{i:06d}" for i in range(190)], "lat": pts.y, "lon": pts.x})
    det = predict_video.detecciones_stub(frames, todo["pavimentada"]["clases"])
    assert det.equals(predict_video.detecciones_stub(frames, todo["pavimentada"]["clases"])) and len(det) > 20      # determinista
    insp, danos, _ = agregar_por_tramo(frames, det, tramos_m, todo["pavimentada"]["clases"], todo["agregacion"], fecha="2026-10-01")
    esq = esquemas()
    assert validar(insp, esq["inspecciones"]["interno"]) == [] and validar(danos, esq["danos"]["interno"]) == []
    lista = danos[danos.inspeccion_id == insp.inspeccion_id.iloc[0]][["tipo", "severidad", "extension_pct"]].to_dict("records")
    assert 0 <= indice_condicion(lista, "pavimentada", cfg["condicion"])[0] < 100


# ---------- train.py: carpeta de corridas y reanudación (sin GPU: se sustituye ultralytics por un doble) ----------

@pytest.fixture
def yolo_falso(monkeypatch):
    """Registra con qué se construye YOLO y con qué argumentos entrena; no necesita ultralytics ni GPU."""
    import sys
    import types

    registro = {"modelo": None, "train": None, "val": None}

    class _Caja:
        map50, map = 0.5, 0.3

    class _Metricas:
        box = _Caja()

    class _YOLO:
        def __init__(self, pesos):
            registro["modelo"] = pesos

        def train(self, **kw):
            registro["train"] = kw

        def val(self, **kw):
            registro["val"] = kw
            return _Metricas()

    monkeypatch.setitem(sys.modules, "ultralytics", types.SimpleNamespace(YOLO=_YOLO))
    return registro


def test_train_por_defecto_guarda_en_ml_runs(yolo_falso):
    from ml import train
    assert train.main(["--data", "d.yaml", "--nombre", "x"]) == 0
    assert yolo_falso["train"]["project"] == "ml/runs" and yolo_falso["train"]["name"] == "x"
    assert yolo_falso["modelo"] == "yolo11s.pt"
    assert yolo_falso["train"]["flipud"] == 0.0          # una carretera no aparece de cabeza


def test_train_acepta_carpeta_de_corridas_en_drive(yolo_falso):
    from ml import train
    train.main(["--data", "d.yaml", "--proyecto", "/content/drive/MyDrive/TrochaHN_ML/runs"])
    assert yolo_falso["train"]["project"] == "/content/drive/MyDrive/TrochaHN_ML/runs"
    assert yolo_falso["val"]["project"] == yolo_falso["train"]["project"]   # la validación final tampoco se queda fuera de Drive


def test_train_reanudar_usa_last_pt_y_no_reinicia_epocas(yolo_falso):
    from ml import train
    train.main(["--data", "d.yaml", "--pesos", "runs/a/weights/last.pt", "--reanudar"])
    assert yolo_falso["modelo"] == "runs/a/weights/last.pt"
    assert yolo_falso["train"] == {"resume": True}       # sin epochs ni lr0: Ultralytics los toma del last.pt


def test_train_reanudar_sin_pesos_es_error(yolo_falso):
    from ml import train
    with pytest.raises(SystemExit):
        train.main(["--data", "d.yaml", "--reanudar"])
    assert yolo_falso["train"] is None                   # no llegó a entrenar nada


# ---------- ml/rdd.py y ml/empaquetar.py ----------

def _rdd_falso(raiz, pais="India", con_xml=5, sin_xml=2):
    imgs = raiz / "RDD2022" / pais / "train" / "images"
    xmls = raiz / "RDD2022" / pais / "train" / "annotations" / "xmls"
    test = raiz / "RDD2022" / pais / "test" / "images"
    for d in (imgs, xmls, test):
        d.mkdir(parents=True)
    for i in range(con_xml):
        (imgs / f"{pais}_{i:06d}.jpg").write_bytes(b"x")
        (xmls / f"{pais}_{i:06d}.xml").write_text("<annotation/>", encoding="utf-8")
    for i in range(con_xml, con_xml + sin_xml):                 # imagen de train sin XML: no se puede usar
        (imgs / f"{pais}_{i:06d}.jpg").write_bytes(b"x")
    (test / f"{pais}_999999.jpg").write_bytes(b"x")             # test: solo imágenes, nunca se toma
    return imgs, xmls


def test_rdd_localiza_el_pais_correcto(tmp_path):
    from ml import rdd
    _rdd_falso(tmp_path, "India")
    _rdd_falso(tmp_path, "Japan")
    imgs, xmls = rdd.localizar_pais(tmp_path, "Japan")
    assert imgs.parts[-3:] == ("Japan", "train", "images") and xmls.name == "xmls"
    with pytest.raises(FileNotFoundError):
        rdd.localizar_pais(tmp_path, "Norway")


def test_rdd_submuestreo_solo_imagenes_con_xml_y_es_determinista(tmp_path):
    from ml import rdd
    imgs, xmls = _rdd_falso(tmp_path, con_xml=5, sin_xml=2)
    n = rdd.submuestrear(imgs, xmls, tmp_path / "sub", max_imagenes=3)
    assert n == 3
    assert sorted(p.name for p in (tmp_path / "sub" / "images").iterdir()) == ["India_000000.jpg", "India_000001.jpg", "India_000002.jpg"]
    assert rdd.submuestrear(imgs, xmls, tmp_path / "todas", max_imagenes=None) == 5     # las 2 sin XML no cuentan
    assert rdd.submuestrear(imgs, xmls, tmp_path / "cero", max_imagenes=0) == 5         # 0 = todas


def test_rdd_reparar_data_yaml_apunta_a_donde_esta(tmp_path):
    import yaml
    from ml import rdd
    ds = tmp_path / "nuevo_sitio"
    ds.mkdir()
    (ds / "data.yaml").write_text("path: /otra/pc/ds\ntrain: images/train\nnames:\n  0: bache\n", encoding="utf-8")
    rdd.reparar_data_yaml(ds)
    d = yaml.safe_load((ds / "data.yaml").read_text(encoding="utf-8"))
    assert d["path"] == str(ds.resolve()) and d["train"] == "images/train" and d["names"] == {0: "bache"}


def test_empaquetar_solo_codigo_sin_datos_ni_pesos(tmp_path):
    import zipfile
    from ml import empaquetar
    nombres = empaquetar.empaquetar(tmp_path / "ml.zip")
    assert "ml/train.py" in nombres and "ml/prepare_dataset.py" in nombres and "ml/classes.yaml" in nombres and "ml/rdd.py" in nombres
    assert not [n for n in nombres if n.endswith(".pt") or "/runs/" in n or "/datos/" in n or "/datasets/" in n]
    with zipfile.ZipFile(tmp_path / "ml.zip") as z:
        assert z.testzip() is None
