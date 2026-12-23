#!/usr/bin/env python
"""Baja de OpenStreetMap (Overpass) los servicios de la vista Zona que no vienen de escuelas ni de salud: farmacias, mercados, albergues y acopio.

Recorta por el POLÍGONO de un municipio (relación de OSM), nunca por un rectángulo. Guarda lo CRUDO (con todas sus etiquetas) en la carpeta de salida,
para revisarlo antes de armar data/real/puntos_interes/. No escribe nada en data/real/puntos_interes/ por sí solo.

  python scripts/bajar_puntos_interes_osm.py 13775092 data/real/lepaterique_prueba/osm_crudo

Etiquetas (las de OSM; cada una es una pregunta abierta, no una definición oficial):
  farmacia  amenity=pharmacy
  mercado   amenity=marketplace
  albergue  amenity=shelter | social_facility=shelter      ← amenity=shelter en OSM suele ser un refugio de senderista o una parada techada, NO un albergue de emergencia
  acopio    building=warehouse | industrial=coffee... con nombre de café/acopio/beneficio/cooperativa
Servidor público de Overpass: se hace una consulta por capa con pausa entre ellas.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

ENDPOINT = "https://overpass-api.de/api/interpreter"
AGENTE = "maqueta-activos-viales/0.1 (uso no comercial)"
NOMBRE_ACOPIO = "cafe|café|acopio|beneficio|cooperativa|coop\\.|cooperative"

CONSULTAS = {
    "farmacias": 'nwr(area.a)["amenity"="pharmacy"];',
    "mercados": 'nwr(area.a)["amenity"="marketplace"];',
    "albergues": 'nwr(area.a)["amenity"="shelter"];nwr(area.a)["social_facility"="shelter"];',
    "acopio_bodegas": 'nwr(area.a)["building"="warehouse"];',
    "acopio_por_nombre": f'nwr(area.a)["name"~"{NOMBRE_ACOPIO}",i]["amenity"!~"^(restaurant|cafe|fast_food|bar)$"]["shop"!~"."];',
}


def pedir(relacion: int, consulta: str) -> dict | None:
    cuerpo = urllib.parse.urlencode({"data": f"[out:json][timeout:120];area({3600000000 + relacion})->.a;({consulta});out center tags;"}).encode()
    for intento in range(4):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(ENDPOINT, cuerpo, {"User-Agent": AGENTE}), timeout=150))
        except Exception as e:  # noqa: BLE001
            print(f"   reintento {intento + 1}: {type(e).__name__} {str(e)[:60]}")
            time.sleep(30)
    return None


def punto(e: dict) -> list[float] | None:
    if e["type"] == "node":
        return [e["lon"], e["lat"]]
    c = e.get("center")
    return [c["lon"], c["lat"]] if c else None


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    relacion, salida = int(sys.argv[1]), Path(sys.argv[2])
    salida.mkdir(parents=True, exist_ok=True)
    # Control: con el servidor sobrecargado Overpass contesta «0 elementos» sin error, y un 0 así no quiere decir «no hay». Si las escuelas del
    # municipio (que existen) no aparecen, se aborta sin escribir nada.
    control = pedir(relacion, 'nwr(area.a)["amenity"="school"];')
    if not control or not control["elements"]:
        print("Control fallido: Overpass no devolvió ni las escuelas del municipio (servidor sobrecargado o relación incorrecta). No se escribió nada; reintenta más tarde.")
        return 1
    print(f"Control correcto: {len(control['elements'])} escuelas en el municipio.")
    time.sleep(10)
    for nombre, consulta in CONSULTAS.items():
        datos = pedir(relacion, consulta)
        if datos is None:
            print(f"{nombre}: sin respuesta del servidor (no se escribió nada)")
            continue
        feats = []
        for e in datos["elements"]:
            p = punto(e)
            if p:
                feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": p}, "properties": {**e.get("tags", {}), "osm": f'{e["type"]}/{e["id"]}'}})
        (salida / f"{nombre}.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False), encoding="utf-8")
        claves = Counter(k for f in feats for k in f["properties"] if k in ("amenity", "social_facility", "shelter_type", "building", "name", "industrial", "man_made", "shop"))
        print(f"{nombre}: {len(feats)} elementos" + (" (0 con el control correcto: ahora sí es «no hay en OSM»)" if not feats else "") + f" · etiquetas: {dict(claves)}")
        time.sleep(10)
    return 0


if __name__ == "__main__":
    sys.exit(main())
