"""Red vial no pavimentada desde OpenStreetMap (Overpass). Porta `bajar_osm.py` e `incorporar_vias_sin_superficie.py` de la prueba de Lepaterique.

Criterios (decisión de la autora, 2-dic-2026; viven en `municipio.yaml → fuentes.osm_red`, no aquí):
  1. Entran las vías `highway=track` (superficie ASUMIDA no_pavimentada) y las de `highway_consultadas` con `surface` declarado, clasificada
     como pavimentada o no_pavimentada según la tabla `superficies`. Un valor de `surface` que no esté en la tabla NO se adivina: la vía queda fuera y se avisa.
  2. Las vías SIN `surface` entran solo si quedan a <= `tolerancia_vias_sin_superficie_m` de la red del punto 1 (una sola pasada: lo asumido no sirve de ancla
     para más asumidas, así repetir la corrida da siempre lo mismo). Su superficie es un SUPUESTO y queda marcada en `superficie_origen`.
  3. jerarquía = troncal si `highway` está en `jerarquia_troncal`; si no, ramal. Cada línea se orienta con su inicio cerca de la cabecera.
  4. Los códigos `PREFIJO-###` salen del registro de carreteras (D2): una vía registrada conserva su código; las nuevas siguen el último número,
     en este orden: pistas, con superficie declarada, asumidas; dentro de cada grupo, por id de OSM.
Se incluyen las vías COMPLETAS que tocan el municipio (no se cortan por el polígono): algunos tramos caen en municipios vecinos (LEEME de la prueba).
"""
from __future__ import annotations

import json
import os
import time
from collections import Counter
from datetime import date
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString, Point

from app.adquisicion import overpass, registro as reg
from app.adquisicion.util import escribir_json as _escribir_json, leer_geojson
from app.adquisicion.base import ErrorAdquisicion, Fuente, Municipio, Resultado
from app.config import leer_yaml
from app.data import normalize

PAUSA_CONSULTAS_S = 20
CATEGORIA = {"pista": 0, "declarada": 1, "asumida": 2}
ORIGEN = {"pista": "asumida (highway=track)", "declarada": "declarada", "asumida": "asumida (sin superficie en OSM)"}


class OsmRed(Fuente):
    id = "osm_red"
    destino = "red_vial"
    alcance = "municipio"
    modo = "auto"
    archivo_salida = "red_vial.geojson"
    archivos_crudo = ("vias_tierra.geojson", "vias_otras.geojson", "descarga.json")
    clave = "carretera_id"

    # ---- descargar ----
    def descargar(self, m: Municipio, crudo: Path, pedir=None, dormir=None) -> list[Path]:
        if not m.osm_relacion:
            raise ErrorAdquisicion("Falta osm_relacion en municipio.yaml (relación OSM del municipio) para descargar la red.")
        dormir = dormir or time.sleep
        pedir = pedir or (lambda consulta: overpass.pedir(consulta, dormir=dormir))
        grupos = (("vias_tierra", m.param(self.id, "highway_pista")), ("vias_otras", m.param(self.id, "highway_consultadas")))
        bajado = {}
        for i, (nombre, highways) in enumerate(grupos):       # todo en memoria primero: si una consulta falla, no queda un crudo a medias
            bajado[nombre] = overpass.a_features(pedir(overpass.consulta_vias(m.osm_relacion, highways)))
            if i < len(grupos) - 1:
                dormir(PAUSA_CONSULTAS_S)
        rutas = []
        for nombre, feats in bajado.items():
            _escribir_json(crudo / f"{nombre}.geojson", {"type": "FeatureCollection", "features": feats})
            rutas.append(crudo / f"{nombre}.geojson")
        _escribir_json(crudo / "descarga.json", {"fecha": date.today().isoformat(), "origen": "descargado", "endpoint": overpass.ENDPOINT,
                                                  "relacion": m.osm_relacion, "elementos": {k: len(v) for k, v in bajado.items()}})
        return [*rutas, crudo / "descarga.json"]

    # ---- normalizar ----
    def normalizar(self, m: Municipio, crudo: Path) -> Resultado:
        if not m.prefijo:
            raise ErrorAdquisicion("Falta prefijo_codigos en municipio.yaml (p. ej. \"LEP\"): los códigos de carretera llevan ese prefijo.")
        p = lambda n: m.param(self.id, n)  # noqa: E731
        superficies = {str(v).strip().lower(): clase for clase, vals in p("superficies").items() for v in vals}
        asumida, tol, troncal = p("superficie_asumida"), float(p("tolerancia_vias_sin_superficie_m")), set(p("jerarquia_troncal"))
        registro = reg.leer(m.registro_path)
        registradas = dict(zip(registro["osm"], registro["carretera_id"])) if registro is not None else {}

        filas, candidatas, sin_clasificar = [], [], {}
        todas = set()
        for r in leer_geojson(crudo / "vias_tierra.geojson", ("highway", "name", "surface", "osm")).to_dict("records"):
            todas.add(r["osm"])
            filas.append({**r, "grupo": "pista", "superficie": asumida})
        for r in leer_geojson(crudo / "vias_otras.geojson", ("highway", "name", "surface", "osm")).to_dict("records"):
            todas.add(r["osm"])
            s = r["surface"]
            if pd.notna(s) and str(s).strip():
                clase = superficies.get(str(s).strip().lower())
                if clase is None:
                    sin_clasificar.setdefault(str(s), []).append(r["osm"])
                else:
                    filas.append({**r, "grupo": "declarada", "superficie": clase})
            else:
                candidatas.append(r)

        # vías sin superficie: ancla = SOLO pistas y declaradas (una pasada), más las ya registradas (conservan su código)
        if filas and tol > 0:
            ancla = gpd.GeoDataFrame(filas, geometry="geometry", crs=4326).to_crs(m.crs_metrico).geometry.union_all().buffer(tol)
            cerca = gpd.GeoSeries([c["geometry"] for c in candidatas], crs=4326).to_crs(m.crs_metrico).intersects(ancla).tolist() if candidatas else []
        else:
            cerca = [False] * len(candidatas)
        for r, esta_cerca in zip(candidatas, cerca):
            if esta_cerca or r["osm"] in registradas:
                filas.append({**r, "grupo": "asumida", "superficie": asumida})

        avisos = []
        for valor, ids in sorted(sin_clasificar.items()):
            avisos.append(f"surface={valor!r} no está en la tabla `superficies`: {len(ids)} vía(s) quedaron FUERA sin adivinar su superficie ({', '.join(ids[:3])}{'…' if len(ids) > 3 else ''}).")
        incluidas = {f["osm"] for f in filas}
        for osm, cod in sorted(registradas.items(), key=lambda kv: kv[1]):
            if osm not in todas:
                avisos.append(f"{cod} ({osm}) está en el registro pero ya no aparece en la descarga: sale de la red; su código NO se reutiliza.")
            elif osm not in incluidas:
                avisos.append(f"{cod} ({osm}) está en el registro y hoy no cumple ningún criterio de entrada: sale de la red; su código NO se reutiliza.")

        # códigos: los registrados se conservan; las nuevas siguen el último número (pistas, declaradas, asumidas; por id de OSM)
        nuevas = sorted((f for f in filas if f["osm"] not in registradas), key=lambda f: (CATEGORIA[f["grupo"]], int(str(f["osm"]).split("/")[-1])))
        n = reg.siguiente_numero(registro, m.prefijo)
        for f in nuevas:
            registradas[f["osm"]] = f"{m.prefijo}-{n:03d}"
            n += 1

        origen = gpd.GeoSeries([Point(m.origen)], crs=4326).to_crs(m.crs_metrico).iloc[0] if m.origen else None
        salida = []
        for f in filas:
            linea = f["geometry"]
            if origen is not None and isinstance(linea, LineString):
                ini, fin = gpd.GeoSeries([Point(linea.coords[0]), Point(linea.coords[-1])], crs=4326).to_crs(m.crs_metrico)
                if fin.distance(origen) < ini.distance(origen):
                    linea = LineString(list(linea.coords)[::-1])
            nombre = f["name"] if isinstance(f["name"], str) and f["name"].strip() else f"Sin nombre (OSM {f['osm']})"
            salida.append({"carretera_id": registradas[f["osm"]], "nombre": nombre, "superficie": f["superficie"],
                           "jerarquia": "troncal" if f["highway"] in troncal else "ramal", "superficie_origen": ORIGEN[f["grupo"]],
                           "osm": f["osm"], "geometry": linea})
        if salida:
            gdf = gpd.GeoDataFrame(salida, geometry="geometry", crs=4326).sort_values("carretera_id").reset_index(drop=True)
        else:                                                    # ninguna vía cumple los criterios: red vacía (validar lo dice; no se rompe)
            gdf = gpd.GeoDataFrame({"carretera_id": [], "nombre": [], "superficie": [], "jerarquia": [], "superficie_origen": [], "osm": []},
                                   geometry=gpd.GeoSeries([], crs=4326), crs=4326)

        # registro nuevo: lo anterior (también lo que hoy no está en la descarga) más las vías de esta corrida con sus atributos actuales
        previo = registro if registro is not None else pd.DataFrame(columns=reg.COLUMNAS)
        actual = gdf[["carretera_id", "osm", "superficie", "jerarquia", "superficie_origen"]]
        nuevo_registro = pd.concat([previo[~previo["osm"].isin(actual["osm"])][reg.COLUMNAS], actual], ignore_index=True)
        km = float(gdf.to_crs(m.crs_metrico).length.sum() / 1000) if len(gdf) else 0.0
        resumen = {"vias": len(gdf), "km": round(km, 1), "por_origen": dict(Counter(gdf["superficie_origen"])) if len(gdf) else {},
                   "troncales": int((gdf["jerarquia"] == "troncal").sum()) if len(gdf) else 0, "vias_nuevas_en_el_registro": len(nuevas),
                   "sin_clasificar": {k: len(v) for k, v in sin_clasificar.items()}}
        return Resultado(datos=gdf.drop(columns=["osm"]), avisos=avisos, resumen=resumen, extra={"registro": nuevo_registro, "registro_previo": registro})

    # ---- validar ----
    def validar(self, m: Municipio, r: Resultado) -> list[str]:
        cat = leer_yaml(m.catalog_dir / "datasets.yaml")
        esquema = next(d["interno"] for d in cat["internos"] if d["id"] == "red_vial")
        errores = normalize.validar(r.datos, esquema)
        if len(r.datos):
            malos = [c for c in r.datos["carretera_id"] if not (c.startswith(f"{m.prefijo}-") and c[len(m.prefijo) + 1:].isdigit() and len(c) == len(m.prefijo) + 4)]
            if malos:
                errores.append(f"Códigos que no son {m.prefijo}-### (3 dígitos): {malos[:5]}. Con más de 999 vías hay que ampliar el formato.")
        existente = self.carpeta_destino(m) / self.archivo_salida
        if r.extra.get("registro_previo") is None and existente.is_file():
            errores.append(f"Ya existe {self.destino}/{self.archivo_salida} pero no hay registro_carreteras.csv: correr así RENUMERARÍA las vías "
                           "y rompería proyectos y estadísticas que usan los códigos actuales. Cree primero el registro a partir de la red que ya tiene.")
        return errores

    # ---- fuente ----
    def fuente(self, m: Municipio, r: Resultado, crudo: Path) -> dict:
        d = json.loads((crudo / "descarga.json").read_text(encoding="utf-8"))
        res, tol = r.resumen, m.param(self.id, "tolerancia_vias_sin_superficie_m")
        origen = ", ".join(f"{k}: {v}" for k, v in sorted(res["por_origen"].items()))
        notas = (f"Municipio de {m.nombre} (relación OSM {m.osm_relacion}). {res['vias']} vías, {res['km']} km ({origen}); {res['troncales']} troncales "
                 f"(highway en {m.param(self.id, 'jerarquia_troncal')}), el resto ramales. Las vías sin superficie en OSM entran solo a ≤ {tol} m de la red con superficie "
                 f"declarada o highway=track, como no_pavimentada ASUMIDA (marcada en superficie_origen; confirmar en campo). Se incluyen las vías completas que tocan el "
                 f"municipio: algunos tramos caen en municipios vecinos. Códigos {m.prefijo}-### asignados por el proyecto (registro_carreteras.csv). "
                 f"Descarga: {d.get('origen', 'sin dato')}. PRUEBA, no es un inventario oficial. Criterios: municipio.yaml → fuentes → osm_red.")
        return {"fuente": "OpenStreetMap vía Overpass API (servidor público overpass-api.de)", "institucion": "OpenStreetMap contributors",
                "fecha_descarga": d["fecha"], "anio_dato": int(d["fecha"][:4]), "url": "https://overpass-api.de",
                "licencia": "ODbL (atribución y compartir igual; VERIFICAR alcance antes de redistribuir)",
                "uso": "libre", "redistribucion": "ODbL_compartir_igual", "licencia_salida": "ODbL 1.0", "atribucion": "© OpenStreetMap contributors",
                "publicable": False, "notas": notas, "generado_por": "scripts/adquirir.py --solo osm_red"}

    # ---- confirmar ----
    def confirmar(self, m: Municipio, r: Resultado) -> list[Path]:
        reg.escribir(m.registro_path, r.extra["registro"])
        return [m.registro_path]
