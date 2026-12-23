"""Relieve del municipio desde el Copernicus DEM GLO-30 (espejo público AWS Open Data, sin cuenta) → `dem`. Porta `bajar_dem.py`, pero la ventana es el MUNICIPIO, no un punto focal.

Ventana = caja del polígono COD-AB del municipio + `margen_grados` (criterio en `municipio.yaml → fuentes.copernicus_dem`), alineada a la rejilla de la fuente (los píxeles son los mismos
de Copernicus, sin remuestrear). Si la ventana cruza varias teselas de 1° se unen. NO se rellena un hueco: si falta una tesela, se detiene.
Es un modelo digital de SUPERFICIE (copas de árboles y edificios incluidos), no del terreno; un DEM de 30 m es grueso para un camino angosto y no sustituye una nivelación.
La app no lee el DEM en vivo: es un GeoTIFF en `real/dem/` (el primero que encuentre).
"""
from __future__ import annotations

import json
import math
import os
import time
from datetime import date
from pathlib import Path

import numpy as np

from app.adquisicion.base import ErrorAdquisicion, Fuente, Municipio, Resultado
from app.adquisicion.util import escribir_json, poligono_municipio

PLANTILLA = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM/Copernicus_DSM_COG_10_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM.tif"
VENTANA = "dem_ventana.tif"


def teselas(bounds: tuple[float, float, float, float]) -> list[str]:
    """URLs de las teselas de 1° que cubren la caja (oeste, sur, este, norte). El nombre de cada una lleva su esquina suroeste."""
    w, s, e, n = bounds
    urls = []
    for lat in range(math.floor(s), math.ceil(n)):
        for lon in range(math.floor(w), math.ceil(e)):
            urls.append(PLANTILLA.format(ns="N" if lat >= 0 else "S", lat=abs(lat), ew="E" if lon >= 0 else "W", lon=abs(lon)))
    return urls


def alinear(bounds, origen: tuple[float, float], res: tuple[float, float]) -> tuple[float, float, float, float]:
    """Ajusta la caja HACIA AFUERA a la rejilla de la fuente (origen = esquina noroeste de una tesela; res = tamaño de píxel en x, y)."""
    w, s, e, n = bounds
    ox, oy = origen
    rx, ry = res
    return (ox + math.floor((w - ox) / rx) * rx, oy - math.ceil((oy - s) / ry) * ry, ox + math.ceil((e - ox) / rx) * rx, oy - math.floor((oy - n) / ry) * ry)


def leer_ventana(urls: list[str], bounds) -> dict:
    """Lee la ventana de las teselas (COG por HTTP, solo los bloques necesarios). Devuelve {datos, transform, crs, nodata}."""
    import rasterio
    from rasterio.merge import merge

    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_TIMEOUT="60"):
        fuentes = []
        try:
            for u in urls:
                fuentes.append(rasterio.open(u))
            t0 = fuentes[0].transform
            caja = alinear(bounds, (t0.c, t0.f), (t0.a, -t0.e))
            datos, trans = merge(fuentes, bounds=caja, res=(t0.a, -t0.e), nodata=fuentes[0].nodata)
            return {"datos": datos[0], "transform": trans, "crs": fuentes[0].crs, "nodata": fuentes[0].nodata}
        finally:
            for f in fuentes:
                f.close()


def escribir_tif(ruta: Path, d: dict) -> None:
    import rasterio

    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(ruta.name + ".tmp")
    with rasterio.open(tmp, "w", driver="GTiff", height=d["datos"].shape[0], width=d["datos"].shape[1], count=1, dtype="float32", crs=d["crs"], transform=d["transform"],
                       nodata=d["nodata"], compress="deflate", predictor=3) as dst:
        dst.write(d["datos"].astype("float32"), 1)
    os.replace(tmp, ruta)


class CopernicusDem(Fuente):
    id = "copernicus_dem"
    destino = "dem"
    alcance = "municipio"
    modo = "auto"
    archivo_salida = "dem.tif"
    archivos_crudo = (VENTANA, "descarga.json")

    def _caja(self, m: Municipio) -> tuple[float, float, float, float]:
        margen = float(m.param(self.id, "margen_grados"))
        if margen < 0:
            raise ErrorAdquisicion(f"margen_grados no puede ser negativo (es {margen}).")
        w, s, e, n = poligono_municipio(m).bounds
        return (w - margen, s - margen, e + margen, n + margen)

    def descargar(self, m: Municipio, crudo: Path, pedir=None, dormir=None) -> list[Path]:
        dormir = dormir or time.sleep
        caja = self._caja(m)
        urls = teselas(caja)
        pedir = pedir or leer_ventana
        ultimo = ""
        for i in range(3):
            try:
                d = pedir(urls, caja)
                break
            except Exception as e:                                           # red caída, tesela inexistente, S3 lento...
                ultimo = f"{type(e).__name__}: {str(e)[:120]}"
                if i < 2:
                    dormir(30)
        else:
            raise ErrorAdquisicion(f"No se pudo leer el DEM de Copernicus ({len(urls)} tesela(s)) tras 3 intentos ({ultimo}). No se descargó nada: una tesela que falta no se rellena.")
        escribir_tif(crudo / VENTANA, d)
        escribir_json(crudo / "descarga.json", {"fecha": date.today().isoformat(), "origen": "descargado", "teselas": urls, "caja_pedida": list(caja), "px": [int(d["datos"].shape[1]), int(d["datos"].shape[0])]})
        return [crudo / VENTANA, crudo / "descarga.json"]

    def normalizar(self, m: Municipio, crudo: Path) -> Resultado:
        import rasterio

        with rasterio.open(crudo / VENTANA) as src:
            datos, trans, crs, nodata = src.read(1), src.transform, src.crs, src.nodata
        v = datos[np.isfinite(datos) & ((datos != nodata) if nodata is not None else True)]
        sin_dato = datos.size - v.size
        avisos = [f"{sin_dato} píxeles sin dato ({100 * sin_dato / datos.size:.1f} %)."] if sin_dato else []
        res = {"px": [int(datos.shape[1]), int(datos.shape[0])], "res_grados": round(abs(trans.a), 9), "sin_dato": int(sin_dato),
               "elevacion_m": [round(float(v.min()), 1), round(float(v.max()), 1), round(float(v.mean()), 1)] if v.size else None}
        return Resultado(datos={"datos": datos, "transform": trans, "crs": crs, "nodata": nodata}, avisos=avisos, resumen=res)

    def validar(self, m: Municipio, r: Resultado) -> list[str]:
        d = r.datos
        errores = []
        if str(d["crs"]) != "EPSG:4326":
            errores.append(f"el DEM debe estar en EPSG:4326 y está en {d['crs']}")
        if not r.resumen["elevacion_m"]:
            return errores + ["el DEM no tiene ningún píxel con dato"]
        if r.resumen["sin_dato"] > 0.05 * d["datos"].size:
            errores.append(f"más del 5 % del DEM no tiene dato ({r.resumen['sin_dato']} de {d['datos'].size} píxeles): ¿falta una tesela?")
        c = poligono_municipio(m).representative_point()                     # el punto debe caer sobre la ventana y traer elevación
        col, fila = ~d["transform"] @ (c.x, c.y)
        if not (0 <= int(fila) < d["datos"].shape[0] and 0 <= int(col) < d["datos"].shape[1]) or not np.isfinite(d["datos"][int(fila), int(col)]) or d["datos"][int(fila), int(col)] == d["nodata"]:
            errores.append("el punto central del municipio no tiene elevación en el DEM: la ventana no cubre el municipio")
        return errores

    def comparar_con(self, ruta: Path, r: Resultado):
        """Frente al DEM que ya hay: si cubre más o menos, y en la parte común, cuántos píxeles son idénticos y la mayor diferencia (la rejilla puede estar corrida < 1 píxel)."""
        import rasterio

        if not Path(ruta).is_file():
            return None
        d, dif = r.datos, []
        with rasterio.open(ruta) as src:
            if str(src.crs) != str(d["crs"]):
                return [f"CRS distinto: {src.crs} frente a {d['crs']}"]
            viejo, tv = src.read(1), src.transform
        if viejo.shape != d["datos"].shape:
            dif.append(f"extensión: lo actual tiene {viejo.shape[1]}×{viejo.shape[0]} px y lo nuevo {d['datos'].shape[1]}×{d['datos'].shape[0]} px")
        filas, cols = np.mgrid[0:viejo.shape[0], 0:viejo.shape[1]]
        xs, ys = tv @ (cols + 0.5, filas + 0.5)
        cn, fn = ~d["transform"] @ (xs, ys)
        dentro = (cn >= 0) & (fn >= 0) & (cn < d["datos"].shape[1]) & (fn < d["datos"].shape[0])
        if not dentro.any():
            return dif + ["lo actual y lo nuevo no se solapan"]
        nuevo = d["datos"][fn[dentro].astype(int), cn[dentro].astype(int)].astype(float)
        anterior = viejo[dentro].astype(float)
        diferencia = np.abs(nuevo - anterior)
        iguales = float((diferencia == 0).mean())
        if dentro.mean() < 1:
            dif.append(f"lo actual sale de la ventana nueva en {100 * (1 - dentro.mean()):.1f} % de sus píxeles")
        if iguales < 1:
            dif.append(f"en la parte común solo {100 * iguales:.1f} % de los píxeles es idéntico; diferencia máxima {diferencia.max():.1f} m, media {diferencia.mean():.2f} m (rejilla corrida o dato distinto)")
        return dif

    def escribir_salida(self, r: Resultado, ruta: Path) -> None:
        escribir_tif(ruta, r.datos)

    def fuente(self, m: Municipio, r: Resultado, crudo: Path) -> dict:
        d = json.loads((crudo / "descarga.json").read_text(encoding="utf-8"))
        s = r.resumen
        e = s["elevacion_m"]
        notas = (f"Ventana de {s['px'][0]}×{s['px'][1]} px (~{s['res_grados'] * 111320:.0f} m) sobre el municipio de {m.nombre}: caja del polígono COD-AB {m.codigo_cod_ab} más {m.param(self.id, 'margen_grados')}° de margen, "
                 f"alineada a la rejilla de la fuente (sin remuestrear). {len(d['teselas'])} tesela(s) de 1°. Elevación {e[0]:g}–{e[1]:g} m (media {e[2]:g} m); {s['sin_dato']} píxeles sin dato. "
                 "El dato es un modelo digital de SUPERFICIE: incluye copas de árboles y edificios, no solo el terreno. Un DEM de 30 m es grueso para un camino angosto y no sustituye una nivelación. "
                 f"Descarga: {d.get('origen', 'sin dato')}.")
        return {"fuente": "Copernicus DEM GLO-30 (espejo público AWS Open Data, sin cuenta)", "institucion": "Copernicus / ESA; datos de Airbus Defence and Space", "fecha_descarga": d["fecha"], "anio_dato": 2021,
                "url": d["teselas"][0], "licencia": "Licencia Copernicus DEM (uso gratuito con atribución). VERIFICAR el texto de atribución vigente antes de publicar.", "uso": "libre", "redistribucion": "con_atribucion",
                "licencia_salida": "Licencia Copernicus DEM (VERIFICAR)", "atribucion": "Copernicus DEM GLO-30 © DLR e. V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, provisto bajo contrato de la Unión Europea/ESA (VERIFICAR texto vigente)",
                "publicable": False, "notas": notas, "generado_por": "scripts/adquirir.py --solo copernicus_dem"}
