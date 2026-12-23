"""Evidencia en video: registro desde una carpeta de la PC, validación, extracción real de fotogramas con OpenCV, asignación a tramos y API."""
import copy
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
from pyproj import Transformer  # noqa: E402

from app.data.backends import LocalBackend  # noqa: E402
from app.integrations import planos  # noqa: E402
from app.terrain import calculo as c  # noqa: E402
from app.terrain import perfil as terr  # noqa: E402
from app.vision import evidencia as ev  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LARGO_M, PASO_GPS_M, S_POR_PUNTO = 200.0, 20.0, 2.0          # 200 m a 10 m/s: 20 s de recorrido


@pytest.fixture(scope="module")
def proy():
    return {x["id"]: x for x in LocalBackend(real_dir=ROOT / "tests" / "_sin_datos_reales").leer_proyectos()}


def _lonlat_del_camino(resultado, proyecto, largo_m=LARGO_M, paso_m=PASO_GPS_M):
    v, _, _ = terr.linea_del_proyecto(proyecto, resultado.tramos)
    s, xy = c.puntos_a_lo_largo(v, paso_m)
    k = s <= largo_m + 1e-6
    lon, lat = Transformer.from_crs("EPSG:32616", "EPSG:4326", always_xy=True).transform(xy[k, 0], xy[k, 1])
    return list(zip(lon, lat))


def escribir_gpx(ruta, puntos):
    t0 = datetime(2026, 11, 10, 14, 0, 0, tzinfo=timezone.utc)
    pts = "".join(f'<trkpt lat="{la:.7f}" lon="{lo:.7f}"><time>{(t0 + timedelta(seconds=i * S_POR_PUNTO)).strftime("%Y-%m-%dT%H:%M:%SZ")}</time></trkpt>' for i, (lo, la) in enumerate(puntos))
    ruta.write_text(f'<?xml version="1.0"?><gpx version="1.1" creator="prueba"><trk><trkseg>{pts}</trkseg></trk></gpx>', encoding="utf-8")
    return ruta


def escribir_video(ruta, segundos=20, fps=10, ancho=160, alto=120):
    w = cv2.VideoWriter(str(ruta), cv2.VideoWriter_fourcc(*"MJPG"), fps, (ancho, alto))
    assert w.isOpened()
    for i in range(int(segundos * fps)):
        img = np.full((alto, ancho, 3), (30 + i % 200, 120, 200 - i % 150), np.uint8)
        cv2.putText(img, str(i), (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        w.write(img)
    w.release()
    return ruta


@pytest.fixture
def clip(tmp_path, resultado, proy):
    """Video de 20 s y traza GPX sobre los primeros 200 m del proyecto P-001, en una carpeta de la 'PC' de la usuaria."""
    carpeta = tmp_path / "mi_pc"
    carpeta.mkdir()
    return {"video": escribir_video(carpeta / "recorrido.avi"), "gpx": escribir_gpx(carpeta / "recorrido.gpx", _lonlat_del_camino(resultado, proy["P-001"])), "dir": carpeta}


def datos(clip, **cambios):
    d = {"ruta_video": str(clip["video"]), "ruta_traza": str(clip["gpx"]), "fecha_captura": "2026-11-10", "grabado_por": "Equipo de campo", "origen": "propio", "condiciones": "seco"}
    d.update(cambios)
    return d


def tramos_de(resultado, proyecto):
    return resultado.tramos[resultado.tramos.tramo_id.isin(planos.tramos_del_proyecto(proyecto, resultado.tramos))]


# ---------------------------------------------------------------- validación
def test_un_registro_correcto_no_tiene_errores_y_resume_la_traza(clip, resultado, proy, cfg):
    v = ev.validar(datos(clip), cfg, tramos_de(resultado, proy["P-001"]))
    assert v["errores"] == [] and v["traza"]["puntos"] == 11 and 195 <= v["traza"]["longitud_m"] <= 205 and v["traza"]["duracion_s"] == 20.0


@pytest.mark.parametrize("cambio,texto", [
    ({"ruta_video": ""}, "ruta del video"), ({"ruta_video": "C:/no/existe.avi"}, "No se encuentra el video"), ({"ruta_video": "foto.png"}, "Formato de video no admitido"),
    ({"ruta_traza": ""}, "Falta la traza"), ({"ruta_traza": "C:/no/existe.gpx"}, "No se encuentra la traza"), ({"ruta_traza": "t.xyz"}, "Formato de traza no admitido"),
    ({"grabado_por": "  "}, "quién grabó"), ({"origen": "alguien"}, "propio"), ({"origen": "otra_persona"}, "consentimiento"),
    ({"fecha_captura": "10/11/2026"}, "AAAA-MM-DD"), ({"fecha_captura": (date.today() + timedelta(days=3)).isoformat()}, "futuro"), ({"condiciones": "nevando"}, "Condición no válida"),
])
def test_los_registros_incorrectos_se_rechazan_con_un_motivo_claro(clip, resultado, proy, cfg, cambio, texto):
    v = ev.validar(datos(clip, **cambio), cfg, tramos_de(resultado, proy["P-001"]))
    assert any(texto in e for e in v["errores"]), v["errores"]
    assert v["traza"] is None


def test_un_video_de_otra_persona_con_consentimiento_se_acepta(clip, resultado, proy, cfg):
    assert ev.validar(datos(clip, origen="otra_persona", consentimiento=True), cfg, tramos_de(resultado, proy["P-001"]))["errores"] == []


def test_una_traza_con_latitud_y_longitud_invertidas_o_de_otro_lugar_se_rechaza(clip, resultado, proy, cfg, tmp_path):
    pts = _lonlat_del_camino(resultado, proy["P-001"])
    inv = escribir_gpx(tmp_path / "inv.gpx", [(la, lo) for lo, la in pts])
    assert any("fuera de Honduras" in e for e in ev.validar(datos(clip, ruta_traza=str(inv)), cfg, tramos_de(resultado, proy["P-001"]))["errores"])
    lejos = escribir_gpx(tmp_path / "lejos.gpx", [(lo + 0.05, la) for lo, la in pts])                  # ≈ 5 km al este
    assert any("¿es el video de otro lugar?" in e for e in ev.validar(datos(clip, ruta_traza=str(lejos)), cfg, tramos_de(resultado, proy["P-001"]))["errores"])


def test_una_traza_sin_hora_se_acepta_pero_avisa_que_se_supone_velocidad_constante(clip, cfg, tmp_path):
    sin_hora = tmp_path / "sinhora.gpx"
    sin_hora.write_text('<gpx><trk><trkseg><trkpt lat="14.2" lon="-88.0"/><trkpt lat="14.2" lon="-88.001"/></trkseg></trk></gpx>', encoding="utf-8")
    v = ev.validar(datos(clip, ruta_traza=str(sin_hora)), cfg)
    assert v["errores"] == [] and v["traza"]["sin_hora"] is True and v["traza"]["duracion_s"] is None
    assert any("no trae hora" in a and "velocidad constante" in a for a in v["avisos"])


def test_un_gpx_con_hora_en_algunos_puntos_pero_no_en_todos_se_rechaza(clip, cfg, tmp_path):
    mixto = tmp_path / "mixto.gpx"
    mixto.write_text('<gpx><trk><trkseg><trkpt lat="14.2" lon="-88.0"><time>2026-11-10T14:00:00Z</time></trkpt><trkpt lat="14.2" lon="-88.001"/></trkseg></trk></gpx>', encoding="utf-8")
    assert any("algunos puntos pero no en todos" in e for e in ev.validar(datos(clip, ruta_traza=str(mixto)), cfg)["errores"])


def test_una_traza_ilegible_se_informa(clip, resultado, proy, cfg, tmp_path):
    roto = tmp_path / "roto.gpx"
    roto.write_text("esto no es xml", encoding="utf-8")
    assert any("No se pudo leer la traza" in e for e in ev.validar(datos(clip, ruta_traza=str(roto)), cfg)["errores"])


def test_la_lluvia_o_la_noche_avisan_que_la_inspeccion_es_menos_confiable(clip, resultado, proy, cfg):
    v = ev.validar(datos(clip, condiciones="lluvia"), cfg, tramos_de(resultado, proy["P-001"]))
    assert v["errores"] == [] and any("menos confiable" in a for a in v["avisos"])


# ---------------------------------------------------------------- registro
def test_registrar_copia_los_archivos_sin_tocar_los_originales_y_marca_la_privacidad(datos_tmp, clip, resultado, proy, cfg):
    antes = clip["video"].read_bytes()
    r = ev.registrar("P-001", datos(clip), cfg, tramos_de(resultado, proy["P-001"]))
    base = ev.carpeta("P-001") / "V-001"
    assert r["video_id"] == "V-001" and (base / "video.avi").read_bytes() == antes and (base / "traza.gpx").exists() and clip["video"].read_bytes() == antes
    assert r["sin_difuminar"] is True and r["estado"] == "registrado" and r["fotogramas"] == 0 and r["origen"] == "propio" and r["grabado_por"] == "Equipo de campo"
    assert datos_tmp in ev.carpeta("P-001").parents and "local" in ev.carpeta("P-001").parts          # vive en data/local (ignorado por git), no en data/sample
    r2 = ev.registrar("P-001", datos(clip, fecha_captura="2026-11-11"), cfg, tramos_de(resultado, proy["P-001"]))
    assert r2["video_id"] == "V-002" and [v["video_id"] for v in ev.leer_registro("P-001")["videos"]] == ["V-001", "V-002"]


def test_registrar_con_errores_no_deja_nada_en_disco(datos_tmp, clip, resultado, proy, cfg):
    with pytest.raises(ev.EvidenciaError, match="consentimiento"):
        ev.registrar("P-001", datos(clip, origen="otra_persona"), cfg, tramos_de(resultado, proy["P-001"]))
    assert not ev.carpeta("P-001").exists()


def test_los_codigos_con_caracteres_raros_no_salen_de_la_carpeta_del_proyecto(datos_tmp):
    for malo in ("../x", "P-001/../..", "", "a b", "x" * 80, "..\\y"):
        with pytest.raises(ev.EvidenciaError):
            ev.carpeta(malo)
    for malo in ("../../etc/passwd", "V-001_000000/../../x", "V-001_1", "x", ""):
        assert ev.ruta_imagen("P-001", malo) is None
    with pytest.raises(ev.EvidenciaError):
        ev.fotogramas("P-001", "../V-001")


# ---------------------------------------------------------------- extracción real con OpenCV
@pytest.fixture
def registrado(datos_tmp, clip, resultado, proy, cfg):
    ev.registrar("P-001", datos(clip), cfg, tramos_de(resultado, proy["P-001"]))
    return tramos_de(resultado, proy["P-001"])


def test_se_extraen_fotogramas_reales_georreferenciados_y_asignados_a_tramos(registrado, resultado, proy, cfg):
    r = ev.extraer("P-001", "V-001", registrado, cfg, cada_m=10)
    assert r["planificados"] == r["fotogramas"] == r["escritos"] and 20 <= r["fotogramas"] <= 22 and r["sin_tramo"] == 0
    assert any("5 a 10 m" in a for a in r["avisos"])
    fs = ev.fotogramas("P-001", "V-001")
    assert len(fs) == r["fotogramas"] and [f["frame_id"] for f in fs] == sorted(f["frame_id"] for f in fs)
    assert all(f["tramo_id"] in set(registrado.tramo_id) and f["distancia_a_via_m"] < 5 for f in fs)       # el recorrido va sobre el eje: cae a pocos metros
    assert all(b["dist_m"] > a["dist_m"] for a, b in zip(fs, fs[1:])) and fs[0]["dist_m"] == 0 and abs(fs[-1]["dist_m"] - 200) < 11
    assert abs(fs[1]["t_video_s"] - 1.0) < 0.15                                                        # 10 m a 10 m/s = 1 s
    primero = _lonlat_del_camino(resultado, proy["P-001"])[0]
    assert abs(fs[0]["lon"] - primero[0]) < 1e-5 and abs(fs[0]["lat"] - primero[1]) < 1e-5
    img = ev.ruta_imagen("P-001", fs[3]["frame_id"])
    arr = cv2.imread(str(img))
    assert arr is not None and arr.shape == (120, 160, 3)
    f0, f9 = cv2.imread(str(ev.ruta_imagen("P-001", fs[0]["frame_id"]))), cv2.imread(str(ev.ruta_imagen("P-001", fs[9]["frame_id"])))
    assert float(np.abs(f0.astype(int) - f9.astype(int)).mean()) > 5                                     # son imágenes distintas: se leyó el tiempo correcto de cada una
    fila = ev.leer_registro("P-001")["videos"][0]
    assert fila["estado"] == "fotogramas_extraidos" and fila["fotogramas"] == r["fotogramas"] and fila["extraccion"]["cada_m"] == 10


def test_volver_a_extraer_reemplaza_los_fotogramas_anteriores(registrado, cfg):
    ev.extraer("P-001", "V-001", registrado, cfg, cada_m=10)
    r = ev.extraer("P-001", "V-001", registrado, cfg, cada_m=50)
    jpgs = list((ev.carpeta("P-001") / "V-001" / "frames").glob("*.jpg"))
    assert len(jpgs) == r["fotogramas"] == len(ev.fotogramas("P-001", "V-001")) and r["fotogramas"] <= 6


def test_un_fotograma_lejos_del_camino_queda_sin_tramo_y_se_dice(registrado, resultado, proy, cfg):
    solo_el_ultimo = tramos_de(resultado, proy["P-001"]).sort_values("km_ini").tail(1)               # el recorrido de 200 m no pasa por ahí
    r = ev.extraer("P-001", "V-001", solo_el_ultimo, cfg, cada_m=10)
    assert r["sin_tramo"] == r["fotogramas"] and any("sin tramo" in a for a in r["avisos"])
    assert all(f["tramo_id"] is None for f in ev.fotogramas("P-001", "V-001"))


def test_el_desfase_mueve_los_fotogramas_en_el_video_y_descarta_los_que_quedan_fuera(registrado, cfg):
    base = ev.extraer("P-001", "V-001", registrado, cfg, cada_m=10)["fotogramas"]
    con = ev.extraer("P-001", "V-001", registrado, cfg, cada_m=10, desfase_s=-3.0)                  # el video empezó 3 s ANTES que el GPX
    assert con["fotogramas"] <= base and abs(ev.fotogramas("P-001", "V-001")[0]["t_video_s"] - 3.0) < 0.15
    with pytest.raises(ev.EvidenciaError, match="ningún punto"):
        ev.extraer("P-001", "V-001", registrado, cfg, cada_m=10, desfase_s=500)


@pytest.mark.parametrize("cada_m", [0, 1, 500, -5])
def test_la_separacion_entre_fotogramas_tiene_limites(registrado, cfg, cada_m):
    with pytest.raises(ev.EvidenciaError, match="entre"):
        ev.extraer("P-001", "V-001", registrado, cfg, cada_m=cada_m)


def test_demasiados_fotogramas_se_rechazan(registrado, cfg):
    cfg2 = copy.deepcopy(cfg)
    cfg2["evidencia"]["extraccion"]["max_fotogramas_por_video"] = 5
    with pytest.raises(ev.EvidenciaError, match="máximo 5"):
        ev.extraer("P-001", "V-001", registrado, cfg2, cada_m=10)


def test_un_video_danado_se_informa_y_un_codigo_inexistente_tambien(datos_tmp, clip, resultado, proy, cfg):
    roto = clip["dir"] / "roto.mp4"
    roto.write_bytes(b"no soy un video" * 100)
    tp = tramos_de(resultado, proy["P-001"])
    ev.registrar("P-001", datos(clip, ruta_video=str(roto)), cfg, tp)
    with pytest.raises(ev.EvidenciaError, match="No se pudo abrir el video"):
        ev.extraer("P-001", "V-001", tp, cfg)
    with pytest.raises(ev.EvidenciaError, match="no tiene el video"):
        ev.extraer("P-001", "V-009", tp, cfg)
    with pytest.raises(ev.EvidenciaError, match="no válido"):
        ev.extraer("P-001", "../V-001", tp, cfg)


def test_el_resumen_avisa_de_la_privacidad(registrado, cfg):
    assert ev.resumen("P-001")["n_videos"] == 1 and "sin difuminar" in ev.resumen("P-001")["alerta_privacidad"]
    vacio = ev.resumen("P-002")
    assert vacio["videos"] == [] and vacio["n_videos"] == 0 and vacio["fotogramas"] == 0 and vacio["ultima_captura"] is None and vacio["alerta_privacidad"] is None and vacio["fotogramas_marcados"] == 0


# ---------------------------------------------------------------- API
def test_api_flujo_completo_registrar_extraer_ver_y_descargar_un_fotograma(client, clip):
    assert client.get("/api/proyectos/P-001/evidencia").json()["n_videos"] == 0
    v = client.post("/api/proyectos/P-001/videos/validar", json=datos(clip)).json()
    assert v["errores"] == [] and v["traza"]["puntos"] == 11
    r = client.post("/api/proyectos/P-001/videos", json=datos(clip))
    assert r.status_code == 201 and r.json()["video_id"] == "V-001" and r.json()["sin_difuminar"] is True
    e = client.post("/api/proyectos/P-001/videos/V-001/fotogramas", json={"cada_m": 10}).json()
    assert e["fotogramas"] >= 20 and e["sin_tramo"] == 0
    fs = client.get("/api/proyectos/P-001/videos/V-001/fotogramas").json()
    assert len(fs) == e["fotogramas"] and fs[0]["tramo_id"]
    img = client.get(f"/api/proyectos/P-001/fotogramas/{fs[2]['frame_id']}.jpg")
    assert img.status_code == 200 and img.headers["content-type"] == "image/jpeg" and img.content[:2] == b"\xff\xd8"
    assert client.get("/api/proyectos/P-001/evidencia").json()["fotogramas"] == e["fotogramas"]


def test_api_errores(client, clip):
    assert client.post("/api/proyectos/P-001/videos", json=datos(clip, origen="otra_persona")).status_code == 422
    assert client.post("/api/proyectos/P-001/videos/V-001/fotogramas", json={}).status_code == 422
    assert client.get("/api/proyectos/NO-EXISTE/evidencia").status_code == 404
    assert client.post("/api/proyectos/NO-EXISTE/videos", json=datos(clip)).status_code == 404
    assert client.get("/api/proyectos/P-001/fotogramas/V-001_000000.jpg").status_code == 404
    assert client.get("/api/proyectos/P-001/fotogramas/..%2F..%2Fx.jpg").status_code in (404, 422)
    assert client.get("/api/proyectos/P-001/videos/..%2Fx/fotogramas").status_code in (404, 422)


# ---------------------------------------------------------------- configuración
def test_la_configuracion_de_evidencia_declara_que_son_supuestos(cfg):
    e = cfg["evidencia"]
    for bloque in ("extraccion", "registro"):
        assert e[bloque]["estado"] == "supuesto" and e[bloque]["fuente"] is None and e[bloque]["nota"].strip()
    x = e["extraccion"]
    assert 0 < x["cada_m_minimo"] <= x["cada_m_defecto"] <= x["cada_m_maximo"] and x["distancia_max_a_via_m"] > 0 and x["max_fotogramas_por_video"] > 0
    assert {"propio", "otra_persona"} == set(e["registro"]["origenes_validos"]) and ".mp4" in e["registro"]["extensiones_video"]


def test_el_dashboard_y_la_ficha_reflejan_los_videos_registrados(client, clip):
    assert client.get("/api/proyectos/P-001/dashboard").json()["evidencia"]["n_videos"] == 0
    client.post("/api/proyectos/P-001/videos", json=datos(clip))
    client.post("/api/proyectos/P-001/videos/V-001/fotogramas", json={"cada_m": 20})
    j = client.get("/api/proyectos/P-001/dashboard").json()
    v = {x["id"]: x for x in j["ficha"]["variables"]}
    assert j["evidencia"]["n_videos"] == 1 and j["evidencia"]["ultima_captura"] == "2026-11-10" and "sin difuminar" in j["evidencia"]["alerta_privacidad"]
    assert v["videos_registrados"]["valor"] == 1 and v["videos_registrados"]["estado"] == "completa" and v["fecha_ultima_captura"]["valor"] == "2026-11-10"
    assert v["fotogramas_marcados"]["estado"] == "pendiente"                                   # hay fotogramas, pero nadie los ha inspeccionado todavía


# ---------------------------------------------------------------- otros formatos de traza
def _escribir_kml_linea(ruta, puntos):
    coords = " ".join(f"{lo:.7f},{la:.7f},0" for lo, la in puntos)
    ruta.write_text(f'<?xml version="1.0"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark><LineString><coordinates>{coords}</coordinates></LineString></Placemark></Document></kml>', encoding="utf-8")
    return ruta


def test_una_linea_kml_sin_hora_se_registra_y_los_fotogramas_se_reparten_a_lo_largo_del_video(datos_tmp, clip, resultado, proy, cfg, tmp_path):
    kml = _escribir_kml_linea(tmp_path / "ruta.kml", _lonlat_del_camino(resultado, proy["P-001"]))
    tramos = tramos_de(resultado, proy["P-001"])
    r = ev.registrar("P-001", datos(clip, ruta_traza=str(kml)), cfg, tramos)
    assert (ev.carpeta("P-001") / "V-001" / "traza.kml").exists() and r["traza"]["sin_hora"] is True and any("no trae hora" in a for a in r["avisos"])
    e = ev.extraer("P-001", "V-001", tramos, cfg, cada_m=10)
    assert 20 <= e["fotogramas"] <= 22 and e["sin_tramo"] == 0 and any("no trae hora" in a for a in e["avisos"])
    fs = ev.fotogramas("P-001", "V-001")
    # 200 m repartidos en 20 s de video: 10 m ≈ 1 s, y el último fotograma cae hacia el final del video
    assert abs(fs[1]["t_video_s"] - 1.0) < 0.2 and 18 <= fs[-1]["t_video_s"] <= 20
    assert ev.leer_registro("P-001")["videos"][0]["extraccion"]["traza_sin_hora"] is True


def test_una_traza_con_hora_no_marca_la_extraccion_como_supuesta(registrado, cfg):
    ev.extraer("P-001", "V-001", registrado, cfg, cada_m=10)
    assert ev.leer_registro("P-001")["videos"][0]["extraccion"]["traza_sin_hora"] is False


def test_los_formatos_admitidos_estan_en_la_configuracion_y_se_dicen_al_rechazar(clip, cfg):
    for ext in (".gpx", ".srt", ".kml", ".kmz", ".tcx", ".geojson", ".csv"):
        assert ext in cfg["evidencia"]["registro"]["extensiones_traza"]
    for ext in (".mp4", ".mov", ".avi", ".mkv", ".webm", ".mts"):
        assert ext in cfg["evidencia"]["registro"]["extensiones_video"]
    v = ev.validar(datos(clip, ruta_traza="x.shp"), cfg)
    assert any("Formato de traza no admitido" in e and ".kml" in e for e in v["errores"])
