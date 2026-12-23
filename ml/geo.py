"""Georreferenciación de fotogramas: lectura de trazas GPS (GPX, SRT, KML/KMZ, TCX, GeoJSON, CSV) e interpolación de posición por tiempo.

Solo usa la librería estándar (se puede probar sin GPU ni OpenCV).
"""
from __future__ import annotations

import csv
import json
import math
import re
import xml.etree.ElementTree as ET
import zipfile
from bisect import bisect_right
from datetime import datetime, timezone
from pathlib import Path

R_TIERRA = 6_371_008.8


def haversine_m(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * R_TIERRA * math.asin(math.sqrt(a))


def _iso(s: str) -> datetime:
    d = datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _etiqueta(el) -> str:
    """Nombre de una etiqueta XML sin su espacio de nombres: «{http://…}trkpt» → «trkpt»."""
    return el.tag.rsplit("}", 1)[-1]


def _con_hora(puntos: list[dict], formato: str) -> list[dict]:
    """Puntos {lat, lon, hora} → traza {t, lat, lon, hora} ordenada por hora, con `t` en segundos desde el primer punto."""
    if len(puntos) < 2:
        raise ValueError(f"El {formato} necesita al menos dos puntos")
    pts = sorted(puntos, key=lambda p: p["hora"])
    t0 = pts[0]["hora"]
    for p in pts:
        p["t"] = (p["hora"] - t0).total_seconds()
    return pts


def _sin_hora(coordenadas: list[tuple[float, float]], formato: str) -> list[dict]:
    """Traza de un archivo que NO trae hora (una línea dibujada, un GPX sin hora).

    No se inventa una hora: `t` guarda la distancia recorrida (en metros) y cada punto lleva `sin_hora=True`. Quien extrae los fotogramas debe
    repartir esa distancia a lo largo de la duración del video (velocidad constante: es una SUPOSICIÓN) y avisarlo; ver `repartir_en_el_video`.
    """
    pts = [{"lat": lat, "lon": lon} for lat, lon in coordenadas]
    if len(pts) < 2:
        raise ValueError(f"El {formato} necesita al menos dos puntos")
    for p, d in zip(pts, distancia_acumulada(pts)):
        p["t"] = d
        p["sin_hora"] = True
    return pts


def traza_sin_hora(pts: list[dict]) -> bool:
    return bool(pts) and all(p.get("sin_hora") for p in pts)


def repartir_en_el_video(pts: list[dict], duracion_s: float) -> list[dict]:
    """Supone que el recorrido se hizo a velocidad constante durante todo el video: t = distancia / distancia total × duración."""
    total = pts[-1]["t"]
    if total <= 0:
        raise ValueError("La traza no avanza")
    return [{**p, "t": p["t"] / total * duracion_s} for p in pts]


def leer_gpx(ruta: Path) -> list[dict]:
    """Devuelve [{t (segundos desde el primer punto), lat, lon, hora (datetime UTC)}] ordenado por tiempo.

    Si NINGÚN punto trae hora, se lee como una traza sin hora (ver `_sin_hora`); si solo algunos la traen, el archivo es ambiguo y se rechaza.
    """
    raiz = ET.parse(ruta).getroot()
    pts, sin = [], []
    for el in raiz.iter():
        if el.tag.endswith("trkpt") or el.tag.endswith("rtept"):
            hora = next((h.text for h in el if h.tag.endswith("time")), None)
            lat, lon = float(el.attrib["lat"]), float(el.attrib["lon"])
            if hora is None:
                sin.append((lat, lon))
            else:
                pts.append({"lat": lat, "lon": lon, "hora": _iso(hora)})
    if pts and sin:
        raise ValueError("El GPX trae hora en algunos puntos pero no en todos; no se puede saber cuál es la buena")
    if sin:
        return _sin_hora(sin, "GPX")
    if len(pts) < 2:
        raise ValueError("El GPX necesita al menos dos puntos con hora")
    pts.sort(key=lambda p: p["hora"])
    t0 = pts[0]["hora"]
    for p in pts:
        p["t"] = (p["hora"] - t0).total_seconds()
    return pts


_SRT_TIEMPO = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->")
_SRT_LATLON = [re.compile(r"\[latitude\s*:\s*(-?\d+\.\d+)\].*?\[long\w*\s*:\s*(-?\d+\.\d+)\]", re.S),
               re.compile(r"GPS\s*\(\s*(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)"),          # GPS(lon, lat, alt) de algunos DJI
               re.compile(r"(-?\d{1,2}\.\d{4,})\s*[,;]\s*(-?\d{2,3}\.\d{4,})")]    # "lat, lon" genérico


def leer_srt(ruta: Path) -> list[dict]:
    """Subtítulos con telemetría (drones DJI, varias cámaras de acción). Devuelve [{t, lat, lon}].

    Reconoce: "[latitude: 14.1][longitude: -88.0]", "GPS(-88.0, 14.1, 12)" y "14.1, -88.0".
    """
    pts = []
    for bloque in re.split(r"\n\s*\n", Path(ruta).read_text(encoding="utf-8", errors="ignore")):
        m = _SRT_TIEMPO.search(bloque)
        if not m:
            continue
        h, mi, s, ms = m.groups()
        t = int(h) * 3600 + int(mi) * 60 + int(s) + int(ms) / 10 ** len(ms)
        for i, patron in enumerate(_SRT_LATLON):
            g = patron.search(bloque)
            if g:
                a, b = float(g.group(1)), float(g.group(2))
                lat, lon = (b, a) if i == 1 else (a, b)
                if abs(lat) <= 90 and abs(lon) <= 180 and (lat, lon) != (0.0, 0.0):
                    pts.append({"t": t, "lat": lat, "lon": lon})
                break
    if len(pts) < 2:
        raise ValueError("No se encontraron al menos dos posiciones GPS en el SRT")
    return sorted(pts, key=lambda p: p["t"])


def distancia_acumulada(pts: list[dict]) -> list[float]:
    d = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        d.append(d[-1] + haversine_m(a["lat"], a["lon"], b["lat"], b["lon"]))
    return d


def posicion_en(pts: list[dict], t: float, dist: list[float] | None = None) -> dict | None:
    """Posición interpolada linealmente en el tiempo t. None si t cae fuera de la traza."""
    if t < pts[0]["t"] or t > pts[-1]["t"]:
        return None
    ts = [p["t"] for p in pts]
    i = min(bisect_right(ts, t), len(pts) - 1)
    a, b = pts[i - 1], pts[i]
    f = 0.0 if b["t"] == a["t"] else (t - a["t"]) / (b["t"] - a["t"])
    out = {"t": t, "lat": a["lat"] + f * (b["lat"] - a["lat"]), "lon": a["lon"] + f * (b["lon"] - a["lon"])}
    if dist is not None:
        out["dist_m"] = dist[i - 1] + f * (dist[i] - dist[i - 1])
    return out


def tiempos_cada_x_metros(pts: list[dict], cada_m: float) -> list[dict]:
    """Instantes de la traza separados `cada_m` metros de recorrido (el vehículo parado no genera fotogramas).

    Devuelve [{t, lat, lon, dist_m}] empezando en la distancia 0.
    """
    if cada_m <= 0:
        raise ValueError("cada_m debe ser positivo")
    dist = distancia_acumulada(pts)
    out, objetivo, i = [], 0.0, 0
    while objetivo <= dist[-1] + 1e-9:
        while i < len(pts) - 2 and dist[i + 1] < objetivo:
            i += 1
        tramo = dist[i + 1] - dist[i]
        f = 0.0 if tramo == 0 else min(max((objetivo - dist[i]) / tramo, 0.0), 1.0)
        a, b = pts[i], pts[i + 1]
        out.append({"t": a["t"] + f * (b["t"] - a["t"]), "lat": a["lat"] + f * (b["lat"] - a["lat"]),
                    "lon": a["lon"] + f * (b["lon"] - a["lon"]), "dist_m": objetivo})
        objetivo += cada_m
    return out


def _coordenadas_de_texto(texto: str) -> list[tuple[float, float]]:
    """«lon,lat[,alt] lon,lat[,alt] …» (como las escribe KML) → [(lat, lon)]."""
    out = []
    for trozo in texto.split():
        partes = trozo.split(",")
        if len(partes) >= 2:
            out.append((float(partes[1]), float(partes[0])))
    return out


def leer_kml(ruta: Path) -> list[dict]:
    """KML (Google Earth, Google My Maps, muchas apps) o KMZ (el mismo KML comprimido).

    Con `gx:Track` (hora y posición de cada punto) la traza trae hora. Con una línea dibujada (`LineString`) NO la trae: se lee sin hora.
    """
    ruta = Path(ruta)
    if ruta.suffix.lower() == ".kmz":
        with zipfile.ZipFile(ruta) as z:
            nombre = next((n for n in z.namelist() if n.lower().endswith(".kml")), None)
            if nombre is None:
                raise ValueError("El KMZ no trae ningún archivo .kml")
            raiz = ET.fromstring(z.read(nombre))
    else:
        raiz = ET.parse(ruta).getroot()
    con_hora, lineas = [], []
    for el in raiz.iter():
        nombre = _etiqueta(el)
        if nombre == "Track":                                      # gx:Track: <when> y <gx:coord> en el mismo orden
            horas = [h.text for h in el if _etiqueta(h) == "when" and h.text]
            posiciones = [c.text.split() for c in el if _etiqueta(c) == "coord" and c.text]
            if len(horas) == len(posiciones):
                con_hora += [{"lat": float(p[1]), "lon": float(p[0]), "hora": _iso(h)} for h, p in zip(horas, posiciones) if len(p) >= 2]
        elif nombre == "LineString":
            c = next((x.text for x in el if _etiqueta(x) == "coordinates" and x.text), None)
            if c:
                lineas += _coordenadas_de_texto(c)
    if con_hora:
        return _con_hora(con_hora, "KML")
    if lineas:
        return _sin_hora(lineas, "KML")
    raise ValueError("El KML no trae ninguna línea (LineString) ni gx:Track")


def leer_tcx(ruta: Path) -> list[dict]:
    """TCX (Garmin Connect, Strava y otros): cada Trackpoint trae hora y posición."""
    raiz = ET.parse(ruta).getroot()
    pts = []
    for el in raiz.iter():
        if _etiqueta(el) != "Trackpoint":
            continue
        hijos = {_etiqueta(h): h for h in el}
        pos = hijos.get("Position")
        if pos is None or "Time" not in hijos or not hijos["Time"].text:
            continue
        coords = {_etiqueta(c): c.text for c in pos}
        pts.append({"lat": float(coords["LatitudeDegrees"]), "lon": float(coords["LongitudeDegrees"]), "hora": _iso(hijos["Time"].text)})
    return _con_hora(pts, "TCX")


def _lineas_geojson(g: dict, lineas: list[tuple[list, list | None]]) -> None:
    """Recoge las líneas de cualquier GeoJSON: [(coordenadas, horas o None)]."""
    tipo = g.get("type")
    if tipo == "FeatureCollection":
        for f in g.get("features", []):
            _lineas_geojson(f, lineas)
    elif tipo == "Feature":
        geom = g.get("geometry") or {}
        horas = (g.get("properties") or {}).get("coordTimes")        # así guardan la hora las conversiones GPX → GeoJSON
        if geom.get("type") == "LineString":
            lineas.append((geom["coordinates"], horas if isinstance(horas, list) and len(horas) == len(geom["coordinates"]) else None))
        else:
            _lineas_geojson(geom, lineas)
    elif tipo == "LineString":
        lineas.append((g["coordinates"], None))
    elif tipo == "MultiLineString":
        lineas.extend((parte, None) for parte in g["coordinates"])
    elif tipo == "GeometryCollection":
        for parte in g.get("geometries", []):
            _lineas_geojson(parte, lineas)


def leer_geojson(ruta: Path) -> list[dict]:
    """GeoJSON con una o varias líneas. Trae hora solo si cada línea tiene `properties.coordTimes`; si no, se lee sin hora."""
    lineas: list[tuple[list, list | None]] = []
    _lineas_geojson(json.loads(Path(ruta).read_text(encoding="utf-8-sig")), lineas)
    if not lineas:
        raise ValueError("El GeoJSON no trae ninguna línea (LineString)")
    if all(h is not None for _, h in lineas):
        return _con_hora([{"lat": c[1], "lon": c[0], "hora": _iso(t)} for coords, horas in lineas for c, t in zip(coords, horas)], "GeoJSON")
    return _sin_hora([(c[1], c[0]) for coords, _ in lineas for c in coords], "GeoJSON")


_COL_LAT = ("lat", "latitude", "latitud", "y")
_COL_LON = ("lon", "lng", "long", "longitude", "longitud", "x")
_COL_HORA = ("time", "hora", "timestamp", "datetime", "fecha_hora", "date_time")
_COL_T = ("t", "segundos", "seconds")


def _decimal(valor: str) -> float:
    return float(valor.strip().replace(",", "."))


def leer_csv(ruta: Path) -> list[dict]:
    """CSV con una columna de latitud y otra de longitud (lat/lon, latitude/longitude, latitud/longitud…).

    La hora puede venir como fecha ISO (time, hora, timestamp…) o como segundos (t, segundos). Sin columna de hora se lee sin hora.
    """
    texto = Path(ruta).read_text(encoding="utf-8-sig")
    delim = ";" if texto.splitlines()[0].count(";") > texto.splitlines()[0].count(",") else ","
    filas = list(csv.DictReader(texto.splitlines(), delimiter=delim))
    if not filas:
        raise ValueError("El CSV no trae filas")
    cols = {c.strip().lower(): c for c in filas[0] if c}
    pick = lambda opciones: next((cols[o] for o in opciones if o in cols), None)   # noqa: E731 - elige la primera columna que exista
    c_lat, c_lon, c_hora, c_t = pick(_COL_LAT), pick(_COL_LON), pick(_COL_HORA), pick(_COL_T)
    if not c_lat or not c_lon:
        raise ValueError("El CSV necesita una columna de latitud y otra de longitud (lat/lon o latitud/longitud)")
    pos = [(_decimal(f[c_lat]), _decimal(f[c_lon])) for f in filas if f[c_lat].strip() and f[c_lon].strip()]
    if c_hora:
        return _con_hora([{"lat": a, "lon": b, "hora": _iso(f[c_hora])} for (a, b), f in zip(pos, filas)], "CSV")
    if c_t:
        pts = sorted(({"lat": a, "lon": b, "t": _decimal(f[c_t])} for (a, b), f in zip(pos, filas)), key=lambda p: p["t"])
        if len(pts) < 2:
            raise ValueError("El CSV necesita al menos dos puntos")
        t0 = pts[0]["t"]
        return [{**p, "t": p["t"] - t0} for p in pts]
    return _sin_hora(pos, "CSV")


LECTORES = {".gpx": leer_gpx, ".srt": leer_srt, ".kml": leer_kml, ".kmz": leer_kml, ".tcx": leer_tcx, ".geojson": leer_geojson, ".json": leer_geojson, ".csv": leer_csv}


def leer_traza(ruta: Path) -> list[dict]:
    """Lee una traza GPS del formato que sea (por su extensión). Las que no traen hora quedan marcadas con `sin_hora` (ver `traza_sin_hora`)."""
    ext = Path(ruta).suffix.lower()
    if ext not in LECTORES:
        raise ValueError(f"Traza no soportada ({ext}); formatos: {', '.join(LECTORES)}")
    return LECTORES[ext](ruta)
