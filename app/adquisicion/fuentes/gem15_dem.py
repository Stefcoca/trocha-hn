"""Relieve del TERRENO del municipio desde GEM-15 v1.1 DTM (Google, 15 m, EXPERIMENTAL; cogs públicos, sin cuenta) → `dem_gem15`.

Complementa a `copernicus_dem`, no lo reemplaza: escribe en `real/dem_gem15/`. La app lo lee solo si `config/terreno.yaml → dem.preferencia` lo pone antes que `dem` (`terrain.perfil.buscar_dem`).
La validación contra ICESat-2 del 16-dic-2026 (docs/20, memoria del proyecto) mostró que el DTM queda mucho más cerca del terreno que GLO-30 en altura; en pendiente la mejora es moderada.

Ventana = caja del polígono COD-AB del municipio + `margen_grados`, llevada al CRS de la fuente (UTM) y alineada HACIA AFUERA a su rejilla de 15 m: los píxeles son los de la fuente, sin remuestrear.
Las celdas de la fuente se solapan y tienen huecos sin dato: donde dos celdas traen dato se promedian, donde solo una lo trae se usa ese valor, donde ninguna, queda sin dato (no se rellena).
Las celdas que cubren el municipio van en `municipio.yaml → fuentes.gem15_dem.celdas`: no se deduce el esquema de nombres de la fuente, se declara (con su estado y fuente).
Si las celdas no cubren el municipio (cobertura bajo `cobertura_minima_pct`), no se escribe nada.
"""
from __future__ import annotations

import json
import math
import re
import time
from datetime import date
from pathlib import Path

import numpy as np

from app.adquisicion.base import ErrorAdquisicion, Fuente, Municipio, Resultado
from app.adquisicion.fuentes.copernicus_dem import alinear, escribir_tif
from app.adquisicion.http import CLIENTE
from app.adquisicion.util import escribir_json, poligono_municipio

BASE = "https://storage.googleapis.com/climate-and-sustainability/gem-15_v1.1.0/p10_m90"
PLANTILLA = BASE + "/{celda}/dtm/zall/mosaic.tif"
VENTANA = "dtm_ventana.tif"
CELDA = re.compile(r"[a-z]{1,3}\d{1,3}[a-z]\d{1,3}")        # forma de «wm88s14»: solo letras y números, para no armar una URL con texto libre


def urls_de(celdas) -> list[str]:
    """URL del DTM de cada celda declarada. Detiene si el nombre no tiene la forma de una celda de la fuente."""
    if not isinstance(celdas, list) or not celdas:
        raise ErrorAdquisicion("municipio.yaml → fuentes → gem15_dem → celdas debe ser una lista no vacía de celdas (p. ej. [wm88s14, wm88s13]).")
    malas = [c for c in celdas if not isinstance(c, str) or not CELDA.fullmatch(c)]
    if malas:
        raise ErrorAdquisicion(f"Celda(s) con un nombre que no tiene la forma de una celda de GEM-15 (letras, números, p. ej. wm88s14): {malas}")
    return [PLANTILLA.format(celda=c) for c in celdas]


def leer_celdas(urls: list[str], bounds) -> dict:
    """Lee la ventana (oeste, sur, este, norte en grados) de cada celda y las une SIN remuestrear. Devuelve {datos, transform, crs, nodata}.

    Todas las celdas deben compartir CRS, tamaño de píxel y rejilla (con desfase de un número entero de píxeles); si no, se detiene: no se remuestrea."""
    import rasterio
    from pyproj import Transformer
    from rasterio.transform import from_origin
    from rasterio.windows import Window

    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_TIMEOUT="90", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="3",
                      GDAL_HTTP_USERAGENT=CLIENTE):
        abiertas = []
        try:
            for u in urls:
                abiertas.append(rasterio.open(u))
            r0 = abiertas[0]
            t0, crs = r0.transform, r0.crs
            if crs is None or not crs.is_projected:
                raise ErrorAdquisicion(f"Las celdas de GEM-15 deben venir en un CRS proyectado (UTM) y vienen en {crs}.")
            rx, ry = t0.a, -t0.e
            for r in abiertas:
                if r.crs != crs or abs(r.transform.a - rx) > 1e-9 or abs(-r.transform.e - ry) > 1e-9:
                    raise ErrorAdquisicion("Las celdas no comparten CRS o tamaño de píxel: no se remuestrea, se detiene.")
                dx, dy = (r.transform.c - t0.c) / rx, (t0.f - r.transform.f) / ry
                if abs(dx - round(dx)) > 1e-6 or abs(dy - round(dy)) > 1e-6:
                    raise ErrorAdquisicion("Las celdas no caen en la misma rejilla (desfase que no es un número entero de píxeles): no se remuestrea, se detiene.")
            w, s, e, n = bounds
            xs, ys = Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform([w, w, e, e], [s, n, s, n])
            W, S, E, N = alinear((min(xs), min(ys), max(xs), max(ys)), (t0.c, t0.f), (rx, ry))
            ncol, nfil = int(round((E - W) / rx)), int(round((N - S) / ry))
            suma, cuenta = np.zeros((nfil, ncol), dtype="float64"), np.zeros((nfil, ncol), dtype="int32")
            for r in abiertas:
                b = r.bounds
                c0, c1 = max(0, int(round((b.left - W) / rx))), min(ncol, int(round((b.right - W) / rx)))
                f0, f1 = max(0, int(round((N - b.top) / ry))), min(nfil, int(round((N - b.bottom) / ry)))
                if c1 <= c0 or f1 <= f0:
                    continue
                col, fil = int(round((W + c0 * rx - r.transform.c) / rx)), int(round((r.transform.f - (N - f0 * ry)) / ry))
                z = r.read(1, window=Window(col, fil, c1 - c0, f1 - f0)).astype("float64")
                if r.nodata is not None and np.isfinite(r.nodata):
                    z[z == r.nodata] = np.nan
                ok = np.isfinite(z)
                suma[f0:f1, c0:c1] += np.where(ok, z, 0.0)
                cuenta[f0:f1, c0:c1] += ok
            if not (cuenta > 0).any():
                raise ErrorAdquisicion("Ninguna de las celdas declaradas tiene dato dentro de la ventana del municipio: revise fuentes → gem15_dem → celdas en municipio.yaml.")
            datos = np.where(cuenta > 0, suma / np.maximum(cuenta, 1), np.nan).astype("float32")
            return {"datos": datos, "transform": from_origin(W, N, rx, ry), "crs": crs, "nodata": float("nan")}
        finally:
            for r in abiertas:
                r.close()


class Gem15Dem(Fuente):
    id = "gem15_dem"
    destino = "dem_gem15"
    alcance = "municipio"
    modo = "auto"
    archivo_salida = "dem_dtm.tif"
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
        celdas = m.param(self.id, "celdas")
        urls = urls_de(celdas)
        pedir = pedir or leer_celdas
        ultimo = ""
        for i in range(3):
            try:
                d = pedir(urls, caja)
                break
            except ErrorAdquisicion:
                raise                                                         # rejillas distintas o ninguna celda con dato: repetir no lo arregla
            except Exception as e:                                           # red caída, celda inexistente, almacenamiento lento...
                ultimo = f"{type(e).__name__}: {str(e)[:120]}"
                if i < 2:
                    dormir(30)
        else:
            raise ErrorAdquisicion(f"No se pudo leer GEM-15 ({len(urls)} celda(s)) tras 3 intentos ({ultimo}). No se descargó nada.")
        escribir_tif(crudo / VENTANA, d)
        escribir_json(crudo / "descarga.json", {"fecha": date.today().isoformat(), "origen": "descargado", "celdas": list(celdas), "urls": urls, "caja_pedida": list(caja),
                                                "px": [int(d["datos"].shape[1]), int(d["datos"].shape[0])]})
        return [crudo / VENTANA, crudo / "descarga.json"]

    def normalizar(self, m: Municipio, crudo: Path) -> Resultado:
        import rasterio
        import geopandas as gpd
        from rasterio.features import rasterize

        with rasterio.open(crudo / VENTANA) as src:
            datos, trans, crs = src.read(1), src.transform, src.crs
        valido = np.isfinite(datos)
        v = datos[valido]
        sin_dato = int(datos.size - v.size)
        poli = gpd.GeoSeries([poligono_municipio(m)], crs=4326).to_crs(crs).iloc[0]
        dentro = rasterize([(poli, 1)], out_shape=datos.shape, transform=trans, fill=0, dtype="uint8").astype(bool)
        cobertura = float(valido[dentro].mean() * 100) if dentro.any() else 0.0
        avisos = [f"{sin_dato} píxeles sin dato ({100 * sin_dato / datos.size:.1f} %) en la ventana; dentro del municipio {100 - cobertura:.1f} % sin dato (no se rellenan)."] if sin_dato else []
        res = {"px": [int(datos.shape[1]), int(datos.shape[0])], "res_m": round(abs(trans.a), 3), "sin_dato": sin_dato, "px_en_municipio": int(dentro.sum()),
               "cobertura_municipio_pct": round(cobertura, 2),
               "elevacion_m": [round(float(v.min()), 1), round(float(v.max()), 1), round(float(v.mean()), 1)] if v.size else None}
        return Resultado(datos={"datos": datos, "transform": trans, "crs": crs, "nodata": float("nan")}, avisos=avisos, resumen=res)

    def validar(self, m: Municipio, r: Resultado) -> list[str]:
        d, s = r.datos, r.resumen
        errores = []
        if d["crs"] is None or not d["crs"].is_projected:
            errores.append(f"el DTM debe venir en un CRS proyectado (UTM) y está en {d['crs']}")
        if not s["elevacion_m"]:
            return errores + ["el DTM no tiene ningún píxel con dato"]
        if s["px_en_municipio"] == 0:
            return errores + ["el polígono del municipio no cae sobre la ventana leída"]
        minimo = float(m.param(self.id, "cobertura_minima_pct"))
        if s["cobertura_municipio_pct"] < minimo:
            errores.append(f"solo {s['cobertura_municipio_pct']:.1f} % del municipio tiene dato en GEM-15 y se exige {minimo:g} %: ¿falta una celda en fuentes → gem15_dem → celdas? "
                           "(una sola celda no basta si la otra rellena sus huecos). No se rellena con otra fuente.")
        return errores

    def comparar_con(self, ruta: Path, r: Resultado):
        """Frente al DTM que ya hay: extensión y, en la parte común (misma rejilla), cuántos píxeles son idénticos y la mayor diferencia."""
        import rasterio

        if not Path(ruta).is_file():
            return None
        d, dif = r.datos, []
        with rasterio.open(ruta) as src:
            if src.crs != d["crs"]:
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
        if dentro.mean() < 1:
            dif.append(f"lo actual sale de la ventana nueva en {100 * (1 - dentro.mean()):.1f} % de sus píxeles")
        a, b = np.isfinite(nuevo), np.isfinite(anterior)
        if (a != b).any():
            dif.append(f"{int((a != b).sum())} píxeles de la parte común cambian entre tener y no tener dato")
        ambos = a & b
        diferencia = np.abs(nuevo[ambos] - anterior[ambos])
        if ambos.any() and (diferencia > 0).any():
            dif.append(f"en la parte común {100 * float((diferencia == 0).mean()):.1f} % de los píxeles con dato es idéntico; diferencia máxima {diferencia.max():.2f} m, media {diferencia.mean():.3f} m")
        return dif

    def escribir_salida(self, r: Resultado, ruta: Path) -> None:
        escribir_tif(ruta, r.datos)

    def fuente(self, m: Municipio, r: Resultado, crudo: Path) -> dict:
        d = json.loads((crudo / "descarga.json").read_text(encoding="utf-8"))
        s = r.resumen
        e = s["elevacion_m"]
        notas = (f"EXPERIMENTAL. Ventana de {s['px'][0]}×{s['px'][1]} px de {s['res_m']:g} m, en el CRS de la fuente (UTM), sobre el municipio de {m.nombre}: caja del polígono COD-AB {m.codigo_cod_ab} más "
                 f"{m.param(self.id, 'margen_grados')}° de margen, alineada a la rejilla de la fuente (sin remuestrear). Celdas: {', '.join(d['celdas'])}; donde dos celdas traen dato se promedian. "
                 f"Elevación {e[0]:g}–{e[1]:g} m (media {e[2]:g} m); {s['cobertura_municipio_pct']:g} % del municipio con dato, el resto queda sin dato (no se rellena). "
                 "Es un modelo digital del TERRENO (DTM), no de la superficie. Es un producto v1.1 experimental de Google, sin validación publicada en Honduras: la validación local fue contra ICESat-2 ATL08 "
                 "(sesgo +0,4 m, MAE 2,3 m en 5 813 segmentos; filtros supuestos), ver validacion_icesat2_2026-12-16. El datum vertical (EGM2008) se comprobó por esa validación, no se leyó en la documentación de la fuente: VERIFICAR. "
                 f"Descarga: {d.get('origen', 'sin dato')}.")
        return {"fuente": "GEM-15 v1.1 DTM (Google, experimental; COG públicos en Google Cloud Storage, sin cuenta)", "institucion": "Google", "fecha_descarga": d["fecha"],
                "url": d["urls"][0], "licencia": "CC BY 4.0 según el manifiesto de la descarga del 16-dic-2026 (experimental). VERIFICAR en la documentación oficial antes de publicar.", "uso": "libre", "redistribucion": "con_atribucion",
                "licencia_salida": "CC BY 4.0 (VERIFICAR)", "atribucion": "This dataset is produced by Google", "publicable": False, "experimental": True, "notas": notas, "generado_por": "scripts/adquirir.py --solo gem15_dem"}
