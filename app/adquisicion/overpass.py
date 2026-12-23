"""Cliente mínimo de Overpass API (servidor público de OpenStreetMap). Solo lo que usa `osm_red`.

Respeto al servidor (docs/20 §2, principio 7 y regla 7 de CLAUDE.md): nombre de cliente genérico (sin correos ni datos personales), reintentos con
pausa larga, pausa entre consultas y NINGÚN intento de esquivar bloqueos: si el servidor no responde, se informa y se para.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from app.adquisicion.base import ErrorAdquisicion
from app.adquisicion.http import CLIENTE   # cliente genérico compartido

ENDPOINT = "https://overpass-api.de/api/interpreter"
_VALOR_HIGHWAY = re.compile(r"[a-z_]+")


def consulta_elementos(relacion: int, clave: str, valores: list[str]) -> str:
    """Consulta Overpass QL: vías (way) con `clave` (highway, waterway) de uno de los `valores`, dentro del área de la relación OSM del municipio, con geometría y etiquetas."""
    if clave not in ("highway", "waterway"):
        raise ErrorAdquisicion(f"Clave de OSM no admitida: {clave!r}.")
    if not valores or not all(isinstance(h, str) and _VALOR_HIGHWAY.fullmatch(h) for h in valores):
        raise ErrorAdquisicion(f"Los valores de {clave} deben ser minúsculas y guion bajo (p. ej. track, stream), no {valores!r}.")
    area = 3600000000 + int(relacion)
    filtro = "|".join(valores)
    return f'[out:json][timeout:120];area({area})->.a;(way(area.a)["{clave}"~"^({filtro})$"];);out geom tags;'


def consulta_vias(relacion: int, highways: list[str]) -> str:
    return consulta_elementos(relacion, "highway", highways)


def pedir(consulta: str, abrir=urllib.request.urlopen, dormir=time.sleep, reintentos: int = 4, pausa_s: float = 30) -> dict:
    """Ejecuta una consulta. Reintenta con pausa; si no hay respuesta, lanza ErrorAdquisicion (no sigue insistiendo)."""
    cuerpo = urllib.parse.urlencode({"data": consulta}).encode()
    ultimo = ""
    for i in range(reintentos):
        try:
            r = urllib.request.Request(ENDPOINT, cuerpo, {"User-Agent": CLIENTE})
            with abrir(r, timeout=150) as resp:
                return json.load(resp)
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as e:
            ultimo = f"{type(e).__name__}: {str(e)[:80]}"
            if i < reintentos - 1:
                dormir(pausa_s)
    raise ErrorAdquisicion(f"Overpass no respondió tras {reintentos} intentos ({ultimo}). No se descargó nada; vuelva a intentar más tarde.")


def a_features(respuesta: dict) -> list[dict]:
    """Elementos `way` con geometría → Features GeoJSON (LineString) con las etiquetas de OSM y la clave `osm` = way/<id>."""
    feats = []
    for e in respuesta.get("elements", []):
        if e.get("type") != "way" or not e.get("geometry"):
            continue
        coords = [[p["lon"], p["lat"]] for p in e["geometry"]]
        if len(coords) < 2:
            continue
        feats.append({"type": "Feature", "geometry": {"type": "LineString", "coordinates": coords},
                      "properties": {**e.get("tags", {}), "osm": f"way/{e['id']}"}})
    return feats
