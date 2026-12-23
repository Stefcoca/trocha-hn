"""Ríos y quebradas desde OpenStreetMap (Overpass) → `cauces`. Porta la consulta de `bajar_osm.py` y la normalización de la prueba de Lepaterique.

Criterios (en `municipio.yaml → fuentes.osm_cauces`, no aquí): qué valores de `waterway` entran y el `orden` que se asigna a cada tipo.
El `orden` es un SUPUESTO (1 río, 2 quebrada): NO es el orden hidrológico de Strahler. Se incluyen los cauces COMPLETOS que tocan el municipio, sin cortarlos
por el polígono (como la red vial); algunos salen del municipio. La columna `osm` (way/<id>) identifica cada cauce y su procedencia.
"""
from __future__ import annotations

import time
from datetime import date
from pathlib import Path

import geopandas as gpd

from app.adquisicion import overpass
from app.adquisicion.base import ErrorAdquisicion, Fuente, Municipio, Resultado
from app.adquisicion.util import escribir_json, leer_geojson
from app.config import leer_yaml
from app.data import normalize


class OsmCauces(Fuente):
    id = "osm_cauces"
    destino = "cauces"
    alcance = "municipio"
    modo = "auto"
    archivo_salida = "cauces.geojson"
    archivos_crudo = ("cauces.geojson", "descarga.json")
    clave = "osm"

    def descargar(self, m: Municipio, crudo: Path, pedir=None, dormir=None) -> list[Path]:
        if not m.osm_relacion:
            raise ErrorAdquisicion("Falta osm_relacion en municipio.yaml (relación OSM del municipio) para descargar los cauces.")
        dormir = dormir or time.sleep
        pedir = pedir or (lambda consulta: overpass.pedir(consulta, dormir=dormir))
        feats = overpass.a_features(pedir(overpass.consulta_elementos(m.osm_relacion, "waterway", m.param(self.id, "waterway"))))
        escribir_json(crudo / "cauces.geojson", {"type": "FeatureCollection", "features": feats})
        escribir_json(crudo / "descarga.json", {"fecha": date.today().isoformat(), "origen": "descargado", "endpoint": overpass.ENDPOINT,
                                                "relacion": m.osm_relacion, "elementos": {"cauces": len(feats)}})
        return [crudo / "cauces.geojson", crudo / "descarga.json"]

    def normalizar(self, m: Municipio, crudo: Path) -> Resultado:
        tipos, orden = list(m.param(self.id, "waterway")), m.param(self.id, "orden_por_tipo")
        sin_orden = [t for t in tipos if t not in orden]
        if sin_orden:
            raise ErrorAdquisicion(f"orden_por_tipo no cubre los waterway {sin_orden}: cada tipo consultado necesita su orden (no se adivina).")
        c = leer_geojson(crudo / "cauces.geojson", ("waterway", "name", "osm"))
        avisos = []
        fuera = c[~c["waterway"].isin(tipos)]
        if len(fuera):
            avisos.append(f"{len(fuera)} elemento(s) del crudo con waterway fuera de {tipos} quedaron fuera.")
        c = c[c["waterway"].isin(tipos)]
        nombres = c["name"].map(lambda v: v if isinstance(v, str) else "")
        gdf = gpd.GeoDataFrame({"nombre": nombres.values, "orden": c["waterway"].map(orden).astype(int).values, "osm": c["osm"].values},
                               geometry=c.geometry.values, crs=4326)
        km = float(gdf.to_crs(m.crs_metrico).length.sum() / 1000) if len(gdf) else 0.0
        return Resultado(datos=gdf, avisos=avisos, resumen={"cauces": len(gdf), "km": round(km, 1), "con_nombre": int((gdf["nombre"] != "").sum()),
                                                            "por_tipo": c["waterway"].value_counts().to_dict()})

    def validar(self, m: Municipio, r: Resultado) -> list[str]:
        cat = leer_yaml(m.catalog_dir / "datasets.yaml")
        return normalize.validar(r.datos, next(d["interno"] for d in cat["internos"] if d["id"] == "cauces"))

    def fuente(self, m: Municipio, r: Resultado, crudo: Path) -> dict:
        import json

        d = json.loads((crudo / "descarga.json").read_text(encoding="utf-8"))
        res, orden = r.resumen, m.param(self.id, "orden_por_tipo")
        notas = (f"waterway={'|'.join(m.param(self.id, 'waterway'))} del municipio de {m.nombre} (relación OSM {m.osm_relacion}): {res['cauces']} cauces, {res['km']} km, "
                 f"{res['con_nombre']} con nombre. 'orden' ASUMIDO por tipo ({orden}); NO es orden hidrológico. Se incluyen los cauces completos que tocan el municipio, "
                 f"sin cortarlos por el polígono. Descarga: {d.get('origen', 'sin dato')}. Criterios: municipio.yaml → fuentes → osm_cauces.")
        return {"fuente": "OpenStreetMap vía Overpass API (servidor público overpass-api.de)", "institucion": "OpenStreetMap contributors",
                "fecha_descarga": d["fecha"], "anio_dato": int(d["fecha"][:4]), "url": "https://overpass-api.de",
                "licencia": "ODbL (atribución y compartir igual; VERIFICAR alcance antes de redistribuir)",
                "uso": "libre", "redistribucion": "ODbL_compartir_igual", "licencia_salida": "ODbL 1.0", "atribucion": "© OpenStreetMap contributors",
                "publicable": False, "notas": notas, "generado_por": "scripts/adquirir.py --solo osm_cauces"}
