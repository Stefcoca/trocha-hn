"""Localidades (GeoNames) con población estimada (WorldPop) → `localidades`. Porta `geonames_poblados.py`, `recortar_municipio.py` y `poblacion_localidades.py`.

Qué hace: toma los lugares poblados de GeoNames (clase P) dentro del polígono COD-AB del municipio y reparte entre ellos la población que WorldPop estima por píxel de 100 m:
cada píxel con gente va a la localidad más cercana si está a ≤ `radio_asignacion_m`; lo que queda más lejos es población dispersa y NO se asigna a nadie (no se cuenta dos veces).
ES UNA ESTIMACIÓN MODELADA, NO UN CENSO; las posiciones de GeoNames son aproximadas. Criterios en `municipio.yaml → fuentes.geonames_worldpop` (todos supuestos hasta que ella decida).
Una localidad con menos de `poblacion_minima` personas estimadas queda SIN población (vacío, nunca 0). El crudo (HN.zip de GeoNames y el ráster nacional de WorldPop) es de todo el país y va a compartida/_crudo/.
"""
from __future__ import annotations

import csv
import io
import json
import time
import zipfile
from datetime import date
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from app.adquisicion import http
from app.adquisicion.base import ErrorAdquisicion, Fuente, Municipio, Resultado
from app.adquisicion.util import escribir_json, poligono_municipio
from app.config import leer_yaml
from app.data import normalize

URL_GEONAMES = "https://download.geonames.org/export/dump/HN.zip"
URL_WORLDPOP = "https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2025/HND/v1/100m/constrained/hnd_pop_2025_CN_100m_R2025A_v1.tif"
ZIP, TIF = "HN.zip", "hnd_pop_2025_CN_100m_R2025A_v1.tif"
COLUMNAS_MINIMAS = 15                       # el volcado de GeoNames tiene 19 columnas (tabuladas); aquí se usan hasta la 14


def _leer_geonames(ruta: Path) -> list[list[str]]:
    with zipfile.ZipFile(ruta) as z:
        texto = z.read("HN.txt").decode("utf-8")
    filas = [f for f in csv.reader(io.StringIO(texto), delimiter="\t", quoting=csv.QUOTE_NONE)]
    malas = [f for f in filas if len(f) < COLUMNAS_MINIMAS]
    if malas:
        raise ErrorAdquisicion(f"El volcado de GeoNames tiene {len(malas)} filas con menos de {COLUMNAS_MINIMAS} columnas; ¿cambió el formato?")
    return filas


def _poblacion_por_localidad(tif: Path, municipio, loc_utm: gpd.GeoDataFrame, radio: float, crs_metrico: str) -> tuple[np.ndarray, dict]:
    import rasterio
    from rasterio.mask import mask

    with rasterio.open(tif) as src:
        try:
            datos, trans = mask(src, [municipio.__geo_interface__], crop=True, nodata=-9999)
        except ValueError as e:
            raise ErrorAdquisicion(f"El polígono del municipio no cae sobre el ráster de WorldPop: {e}") from e
    v = datos[0]
    filas, cols = np.where(v > 0)
    pop = v[filas, cols].astype(float)
    if not len(pop):
        raise ErrorAdquisicion("El ráster de WorldPop no tiene píxeles con población dentro del municipio.")
    xs, ys = rasterio.transform.xy(trans, filas, cols)
    pix = gpd.GeoSeries(gpd.points_from_xy(xs, ys), crs=4326).to_crs(crs_metrico)
    px = np.column_stack([pix.x.values, pix.y.values])
    lc = np.column_stack([loc_utm.geometry.x.values, loc_utm.geometry.y.values])
    cerca, dmin = np.zeros(len(px), dtype=int), np.zeros(len(px))
    for i in range(0, len(px), 2000):                                      # por bloques: sin matriz píxeles × localidades completa en memoria
        d = np.sqrt(((px[i:i + 2000, None, :] - lc[None, :, :]) ** 2).sum(axis=2))
        cerca[i:i + 2000], dmin[i:i + 2000] = d.argmin(axis=1), d.min(axis=1)
    asig = dmin <= radio
    por_loc = np.bincount(cerca[asig], weights=pop[asig], minlength=len(loc_utm))
    total = float(pop.sum())
    return por_loc, {"total_municipio": round(total), "asignada": round(float(pop[asig].sum())), "dispersa": round(float(pop[~asig].sum())), "pixeles_con_gente": int(len(pop))}


class GeonamesWorldpop(Fuente):
    id = "geonames_worldpop"
    destino = "localidades"
    alcance = "municipio"
    crudo_pais = True
    modo = "auto"
    archivo_salida = "localidades.geojson"
    archivos_crudo = (ZIP, TIF, "descarga.json")
    clave = ""                                                               # GeoNames se compara en su orden: si cambia el orden del volcado, se verá como diferencia
    instrucciones_manual = f"descargue {URL_GEONAMES} y {URL_WORLDPOP} en compartida/_crudo/geonames_worldpop/ (más un descarga.json con la fecha)."

    def descargar(self, m: Municipio, crudo: Path, pedir=None, dormir=None) -> list[Path]:
        dormir = dormir or time.sleep
        pedir = pedir or (lambda url: http.obtener(url, dormir=dormir, timeout=300))
        zip_bytes, tif_bytes = pedir(URL_GEONAMES), pedir(URL_WORLDPOP)          # las dos primero: si una falla no queda nada a medias
        crudo.mkdir(parents=True, exist_ok=True)
        for nombre, datos in ((ZIP, zip_bytes), (TIF, tif_bytes)):
            tmp = crudo / (nombre + ".tmp")
            tmp.write_bytes(datos)
            tmp.replace(crudo / nombre)
        _leer_geonames(crudo / ZIP)                                          # si el volcado vino roto, se detiene aquí
        escribir_json(crudo / "descarga.json", {"fecha": date.today().isoformat(), "origen": "descargado", "url_geonames": URL_GEONAMES, "url_worldpop": URL_WORLDPOP,
                                                "bytes_geonames": len(zip_bytes), "bytes_worldpop": len(tif_bytes)})
        return [crudo / ZIP, crudo / TIF, crudo / "descarga.json"]

    def normalizar(self, m: Municipio, crudo: Path) -> Resultado:
        clases, radio, minima = list(m.param(self.id, "clase_geonames")), float(m.param(self.id, "radio_asignacion_m")), float(m.param(self.id, "poblacion_minima"))
        etiqueta_fuente = m.param(self.id, "etiqueta_poblacion")
        filas = _leer_geonames(crudo / ZIP)
        pob = [f for f in filas if f[6] in clases]
        g = gpd.GeoDataFrame({"nombre": [f[1] for f in pob]}, geometry=gpd.points_from_xy([float(f[5]) for f in pob], [float(f[4]) for f in pob]), crs=4326)
        poligono = poligono_municipio(m)
        loc = g[g.within(poligono)].reset_index(drop=True)                   # SIEMPRE el polígono del municipio, nunca un rectángulo
        avisos = []
        if loc.empty:
            return Resultado(datos=gpd.GeoDataFrame({"nombre": [], "poblacion": [], "poblacion_fuente": []}, geometry=gpd.GeoSeries([], crs=4326), crs=4326), avisos=avisos,
                             resumen={"en_el_pais": len(pob), "dentro_del_municipio": 0})
        por_loc, rep = _poblacion_por_localidad(crudo / TIF, poligono, loc.to_crs(m.crs_metrico), radio, m.crs_metrico)
        est = np.round(por_loc).astype(int)
        loc["poblacion"] = pd.Series(np.where(est >= minima, est, -1)).astype("Int64").replace(-1, pd.NA)       # sin estimación = vacío, nunca 0
        loc["poblacion_fuente"] = [etiqueta_fuente.format(radio_km=f"{radio / 1000:g}") if pd.notna(p) else None for p in loc["poblacion"]]
        con = int(loc["poblacion"].notna().sum())
        repetidas = int(loc.geometry.apply(lambda p: (round(p.x, 6), round(p.y, 6))).duplicated(keep=False).sum())
        if repetidas:
            avisos.append(f"{repetidas} localidades comparten coordenada con otra: la posición de GeoNames es aproximada.")
        return Resultado(datos=loc[["nombre", "poblacion", "poblacion_fuente", "geometry"]], avisos=avisos,
                         resumen={"en_el_pais": len(pob), "dentro_del_municipio": len(loc), "con_poblacion": con, "suma_asignada": int(loc["poblacion"].fillna(0).sum()), **rep,
                                  "radio_m": radio, "poblacion_minima": minima})

    def validar(self, m: Municipio, r: Resultado) -> list[str]:
        cat = leer_yaml(m.catalog_dir / "datasets.yaml")
        return normalize.validar(r.datos, next(d["interno"] for d in cat["internos"] if d["id"] == "localidades"))

    def fuente(self, m: Municipio, r: Resultado, crudo: Path) -> dict:
        d = json.loads((crudo / "descarga.json").read_text(encoding="utf-8"))
        s = r.resumen
        miles = lambda n: f"{n:,}".replace(",", ".")                           # 27647 → 27.647 (solo en los números)
        pct = round(100 * s["asignada"] / s["total_municipio"]) if s.get("total_municipio") else 0
        metodo = (f"ESTIMACIÓN MODELADA, NO CENSO. Ráster WorldPop R2025A 2025 'constrained' de 100 m. Cada píxel con gente del municipio de {m.nombre} (polígono COD-AB {m.codigo_cod_ab}) se asignó a la localidad de GeoNames "
                  f"más cercana si estaba a ≤{s['radio_m']:g} m (supuesto). Se reparte así el {pct} % de las ~{miles(s['total_municipio'])} personas estimadas del municipio; el resto (~{miles(s['dispersa'])}) es población dispersa o de caseríos "
                  f"que GeoNames no tiene, y no se asigna a nadie. Las posiciones de GeoNames son aproximadas. Una localidad con menos de {s['poblacion_minima']:g} persona estimada queda sin población. No sustituye al INE.")
        notas = (f"{s['dentro_del_municipio']} localidades (aldeas y caseríos; GeoNames no los distingue) dentro del polígono del municipio de {m.nombre}, de {s['en_el_pais']} lugares poblados del país. "
                 f"{s['con_poblacion']} con población estimada. Aldeas y caseríos no se distinguen entre sí. Descarga: {d.get('origen', 'sin dato')}"
                 + (f" (ráster de WorldPop del {d['fecha_worldpop']})" if d.get('fecha_worldpop') else '') + f". | POBLACIÓN: {metodo}")
        return {"fuente": "GeoNames, lugares poblados de Honduras (download.geonames.org/export/dump/HN.zip) + población de WorldPop R2025A", "institucion": "GeoNames; WorldPop (Universidad de Southampton)",
                "fecha_descarga": d["fecha"], "anio_dato": 2025, "url": URL_GEONAMES, "licencia": "CC BY 4.0 (GeoNames y WorldPop; VERIFICAR el texto de atribución vigente)",
                "uso": "libre", "redistribucion": "con_atribucion", "licencia_salida": "CC BY 4.0", "atribucion": "GeoNames (geonames.org) y WorldPop (Universidad de Southampton)",
                "publicable": False, "notas": notas, "metodo_poblacion": metodo, "url_worldpop": URL_WORLDPOP, "fecha_worldpop": d.get("fecha_worldpop", d["fecha"]), "generado_por": "scripts/adquirir.py --solo geonames_worldpop"}
