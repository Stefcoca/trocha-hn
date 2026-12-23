"""Lectura de trazas GPS en varios formatos (GPX, SRT, KML/KMZ, TCX, GeoJSON, CSV): con hora y sin hora."""
import json
import zipfile

import pytest

from ml.geo import leer_traza, repartir_en_el_video, traza_sin_hora

KML = "http://www.opengis.net/kml/2.2"
GX = "http://www.google.com/kml/ext/2.2"


def _kml_linea(ruta, coords):
    texto = " ".join(f"{lo},{la},0" for lo, la in coords)
    ruta.write_text(f'<kml xmlns="{KML}"><Document><Placemark><LineString><coordinates>{texto}</coordinates></LineString></Placemark></Document></kml>', encoding="utf-8")
    return ruta


PUNTOS = [(-88.000, 14.2), (-88.001, 14.2), (-88.002, 14.2)]            # ≈ 108 m cada 0.001° de longitud a esta latitud


def test_kml_con_gx_track_trae_hora(tmp_path):
    horas = ["2026-11-10T14:00:00Z", "2026-11-10T14:00:10Z", "2026-11-10T14:00:20Z"]
    cuerpo = "".join(f"<when>{h}</when>" for h in horas) + "".join(f"<gx:coord>{lo} {la} 0</gx:coord>" for lo, la in PUNTOS)
    ruta = tmp_path / "ruta.kml"
    ruta.write_text(f'<kml xmlns="{KML}" xmlns:gx="{GX}"><Document><Placemark><gx:Track>{cuerpo}</gx:Track></Placemark></Document></kml>', encoding="utf-8")
    pts = leer_traza(ruta)
    assert [p["t"] for p in pts] == [0.0, 10.0, 20.0] and not traza_sin_hora(pts) and pts[0]["lon"] == -88.0 and pts[0]["lat"] == 14.2


def test_kml_con_una_linea_dibujada_no_trae_hora_y_no_se_inventa(tmp_path):
    pts = leer_traza(_kml_linea(tmp_path / "linea.kml", PUNTOS))
    assert traza_sin_hora(pts) and len(pts) == 3
    assert pts[0]["t"] == 0 and 100 < pts[1]["t"] < 115 and pts[2]["t"] > pts[1]["t"]            # `t` es la distancia en metros, no una hora


def test_kmz_es_un_kml_comprimido(tmp_path):
    kml = _kml_linea(tmp_path / "doc.kml", PUNTOS)
    kmz = tmp_path / "ruta.kmz"
    with zipfile.ZipFile(kmz, "w") as z:
        z.write(kml, "doc.kml")
    assert len(leer_traza(kmz)) == 3


def test_un_kml_sin_ninguna_linea_se_rechaza_con_un_motivo(tmp_path):
    ruta = tmp_path / "vacio.kml"
    ruta.write_text(f'<kml xmlns="{KML}"><Document><Placemark><Point><coordinates>-88,14.2,0</coordinates></Point></Placemark></Document></kml>', encoding="utf-8")
    with pytest.raises(ValueError, match="ninguna línea"):
        leer_traza(ruta)


def test_tcx_de_garmin_trae_hora(tmp_path):
    def tp(h, lat, lon):
        return f"<Trackpoint><Time>{h}</Time><Position><LatitudeDegrees>{lat}</LatitudeDegrees><LongitudeDegrees>{lon}</LongitudeDegrees></Position></Trackpoint>"
    ruta = tmp_path / "act.tcx"
    ruta.write_text('<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2"><Activities><Activity><Lap><Track>'
                    + tp("2026-11-10T14:00:00Z", 14.2, -88.0) + tp("2026-11-10T14:00:05Z", 14.2, -88.001)
                    + "<Trackpoint><Time>2026-11-10T14:00:06Z</Time></Trackpoint>"                      # sin posición: se ignora
                    + "</Track></Lap></Activity></Activities></TrainingCenterDatabase>", encoding="utf-8")
    pts = leer_traza(ruta)
    assert [p["t"] for p in pts] == [0.0, 5.0] and not traza_sin_hora(pts)


def test_geojson_de_una_linea_no_trae_hora_y_con_coordTimes_si(tmp_path):
    sin = tmp_path / "linea.geojson"
    sin.write_text(json.dumps({"type": "Feature", "properties": {}, "geometry": {"type": "LineString", "coordinates": [[lo, la] for lo, la in PUNTOS]}}), encoding="utf-8")
    assert traza_sin_hora(leer_traza(sin))
    con = tmp_path / "hora.json"
    con.write_text(json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"coordTimes": ["2026-11-10T14:00:00Z", "2026-11-10T14:00:07Z", "2026-11-10T14:00:09Z"]},
                                                                            "geometry": {"type": "LineString", "coordinates": [[lo, la] for lo, la in PUNTOS]}}]}), encoding="utf-8")
    pts = leer_traza(con)
    assert [p["t"] for p in pts] == [0.0, 7.0, 9.0] and not traza_sin_hora(pts)


def test_geojson_sin_lineas_se_rechaza(tmp_path):
    ruta = tmp_path / "puntos.geojson"
    ruta.write_text(json.dumps({"type": "Point", "coordinates": [-88, 14.2]}), encoding="utf-8")
    with pytest.raises(ValueError, match="ninguna línea"):
        leer_traza(ruta)


def test_csv_con_hora_iso_con_segundos_y_sin_hora(tmp_path):
    iso = tmp_path / "a.csv"
    iso.write_text("latitude,longitude,time\n14.2,-88.0,2026-11-10T14:00:00Z\n14.2,-88.001,2026-11-10T14:00:12Z\n", encoding="utf-8")
    assert [p["t"] for p in leer_traza(iso)] == [0.0, 12.0]
    seg = tmp_path / "b.csv"
    seg.write_text("lat,lon,t\n14.2,-88.0,100\n14.2,-88.001,130\n", encoding="utf-8")
    assert [p["t"] for p in leer_traza(seg)] == [0.0, 30.0]
    sin = tmp_path / "c.csv"
    sin.write_text("lat,lon\n14.2,-88.0\n14.2,-88.001\n", encoding="utf-8")
    assert traza_sin_hora(leer_traza(sin))


def test_csv_de_excel_en_espanol_con_punto_y_coma_y_coma_decimal(tmp_path):
    ruta = tmp_path / "es.csv"
    ruta.write_text("Latitud;Longitud\n14,2;-88,0\n14,2;-88,001\n", encoding="utf-8-sig")
    pts = leer_traza(ruta)
    assert len(pts) == 2 and pts[0]["lat"] == 14.2 and pts[1]["lon"] == -88.001


def test_csv_sin_columnas_de_coordenadas_dice_cuales_hacen_falta(tmp_path):
    ruta = tmp_path / "mal.csv"
    ruta.write_text("a,b\n1,2\n3,4\n", encoding="utf-8")
    with pytest.raises(ValueError, match="latitud y otra de longitud"):
        leer_traza(ruta)


def test_un_formato_desconocido_dice_cuales_se_admiten(tmp_path):
    ruta = tmp_path / "x.shp"
    ruta.write_bytes(b"")
    with pytest.raises(ValueError, match="formatos: .gpx, .srt, .kml"):
        leer_traza(ruta)


def test_repartir_en_el_video_supone_velocidad_constante(tmp_path):
    pts = leer_traza(_kml_linea(tmp_path / "l.kml", PUNTOS))
    rep = repartir_en_el_video(pts, 40.0)
    assert rep[0]["t"] == 0 and abs(rep[-1]["t"] - 40.0) < 1e-9 and abs(rep[1]["t"] - 20.0) < 0.5      # la mitad del camino, a la mitad del video


def test_una_traza_que_no_avanza_no_se_puede_repartir(tmp_path):
    pts = leer_traza(_kml_linea(tmp_path / "q.kml", [(-88.0, 14.2), (-88.0, 14.2)]))
    with pytest.raises(ValueError, match="no avanza"):
        repartir_en_el_video(pts, 10.0)
