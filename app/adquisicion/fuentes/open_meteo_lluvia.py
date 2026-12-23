"""Lluvia del ENTORNO con Open-Meteo (reanálisis ERA5) → `estadisticas_tramo`. Porta `scripts/open_meteo_lluvia.py` al contrato de adaptador.

El clima es del entorno, no del tramo de 500 m (decisión de la autora, 15-dic-2026): el entorno es la VÍA (`carretera_id`, p. ej. LEP-029) y sus secciones de 500 m heredan su valor.
Una consulta por celda de ERA5 (~25 km); cada tramo cae en la celda de su centroide y la vía recibe la MEDIA PONDERADA POR LONGITUD de las celdas que cruza (supuesto declarado:
`agregacion_en_la_via`). Ambas variables son climatologías (la «máxima en 24 h» es el promedio de los máximos diarios anuales, ~2-3 años de retorno, no un extremo), por eso se promedian.
Sirve para comparar vías entre sí, NO para dimensionar obras (eso pide lluvia de diseño con periodo de retorno); es un reanálisis, no una estación, y suaviza los extremos de la montaña. Los tramos salen de `real/red_vial` con la misma segmentación de la app, así que si cambia la red hay que volver a correr (el adaptador avisa si
aparece una celda que el crudo no tiene). Solo escribe lluvia: pendiente, bosque, agua, población y NDVI quedan vacíos (otras fuentes). Uso GRATUITO SOLO NO COMERCIAL (VERIFICAR términos vigentes).
Criterios en `municipio.yaml → fuentes.open_meteo_lluvia`: el período, los días mínimos para contar un año y el tope de consultas.
"""
from __future__ import annotations

import json
import time
import urllib.parse
from collections import defaultdict
from datetime import date
from pathlib import Path

import geopandas as gpd
import pandas as pd

from app.adquisicion import http
from app.adquisicion.base import ErrorAdquisicion, Fuente, Municipio, Resultado
from app.adquisicion.util import escribir_json
from app.config import cargar_config, leer_yaml
from app.data import normalize
from app.network import segmentation as net

URL = "https://archive-api.open-meteo.com/v1/archive"
PASO_CELDA = 0.25                       # grados: tamaño de la celda de ERA5 (propiedad del dato, no un criterio)
AGREGACION = "media_ponderada_por_longitud"   # único criterio implementado: el parámetro `agregacion_en_la_via` debe decirlo
PAUSA_S = 1.0                           # entre consultas: Open-Meteo pide un uso moderado (límites 600/min, 5.000/h, 10.000/día)
COLUMNAS = ["tramo_id", "lluvia_anual_mm", "lluvia_max_24h_mm", "entorno_id", "pendiente_pct", "pendiente_max_pct", "bosque_pct", "perdida_bosque_pct", "agua_pct", "poblacion_buffer", "ndvi"]
ATRIBUCION = "Open-Meteo.com (CC BY 4.0), reanálisis ERA5 de Copernicus/ECMWF. Cita pedida: Zippenfenig (2023), Open-Meteo.com Weather API, Zenodo."


def tramos_del_municipio(m: Municipio) -> gpd.GeoDataFrame:
    ruta = m.real_dir / "red_vial" / "red_vial.geojson"
    if not ruta.is_file():
        raise ErrorAdquisicion(f"Falta {ruta}: la lluvia se calcula por tramo, y los tramos salen de la red. Corra primero `--solo osm_red`.")
    g = cargar_config()["general"]["red"]
    red = gpd.read_file(ruta).to_crs(m.crs_metrico)                   # se segmenta en metros, como la app; los centroides se toman luego en grados
    return net.segmentar(red, g["longitud_tramo_m"], g["longitud_minima_cola_m"]).to_crs(4326)


def celdas_de(tramos: gpd.GeoDataFrame) -> dict[tuple[int, int], dict]:
    """{(fila, columna) de la celda: {"ids": [tramo_id...], "punto": (lon, lat) del primer tramo}}. El centroide se calcula en grados, como en el script original."""
    out: dict = {}
    for tid, geom in zip(tramos["tramo_id"], tramos.geometry):
        c = geom.centroid
        k = (int(c.y // PASO_CELDA), int(c.x // PASO_CELDA))
        out.setdefault(k, {"ids": [], "punto": (c.x, c.y)})["ids"].append(tid)
    return dict(sorted(out.items()))


def resumir(fechas: list[str], valores: list, ini: int, fin: int, min_dias: int) -> dict:
    """Promedio anual de la suma y del máximo diario. Ignora los años con menos de `min_dias` días con dato."""
    por_anio: dict[int, list[float]] = defaultdict(list)
    for f, v in zip(fechas, valores):
        a = int(f[:4])
        if v is not None and ini <= a <= fin:
            por_anio[a].append(float(v))
    completos = {a: v for a, v in por_anio.items() if len(v) >= min_dias}
    if not completos:
        return {"lluvia_anual_mm": None, "lluvia_max_24h_mm": None, "anios": 0}
    n = len(completos)
    return {"lluvia_anual_mm": round(sum(sum(v) for v in completos.values()) / n, 1), "lluvia_max_24h_mm": round(sum(max(v) for v in completos.values()) / n, 1), "anios": n}


def agregar_en_la_via(filas: pd.DataFrame) -> pd.DataFrame:
    """Valor del ENTORNO: cada vía (`carretera_id`) recibe la media de sus tramos ponderada por `longitud_m` y todos sus tramos heredan ese valor.
    `filas` trae tramo_id, carretera_id, longitud_m y las variables de lluvia de la celda de cada tramo. Una vía dentro de una sola celda queda igual que la celda."""
    out = filas.copy()
    peso = out["longitud_m"].astype(float)
    for c in ("lluvia_anual_mm", "lluvia_max_24h_mm"):
        ponderado = (out[c] * peso).groupby(out["carretera_id"]).transform("sum") / peso.groupby(out["carretera_id"]).transform("sum")
        out[c] = ponderado.round(1)
    out["entorno_id"] = out["carretera_id"]
    return out


def url_consulta(lon: float, lat: float, ini: int, fin: int) -> str:
    q = {"latitude": f"{lat:.4f}", "longitude": f"{lon:.4f}", "start_date": f"{ini}-01-01", "end_date": f"{fin}-12-31", "daily": "precipitation_sum", "timezone": "UTC"}
    return f"{URL}?{urllib.parse.urlencode(q)}"


class OpenMeteoLluvia(Fuente):
    id = "open_meteo_lluvia"
    destino = "estadisticas_tramo"
    alcance = "municipio"
    modo = "auto"
    archivo_salida = "estadisticas_tramo.csv"
    archivos_crudo = ("celdas.json", "descarga.json")
    clave = "tramo_id"

    def _periodo(self, m: Municipio) -> tuple[int, int]:
        ini, fin = int(m.param(self.id, "anio_inicial")), int(m.param(self.id, "anio_final"))
        if ini > fin or fin >= date.today().year:
            raise ErrorAdquisicion(f"Período inválido ({ini}–{fin}): el último año debe estar completo y ser posterior al inicial.")
        return ini, fin

    def descargar(self, m: Municipio, crudo: Path, pedir=None, dormir=None) -> list[Path]:
        ini, fin = self._periodo(m)
        dormir = dormir or time.sleep
        pedir = pedir or (lambda url: http.obtener(url, dormir=dormir, timeout=120))
        celdas = celdas_de(tramos_del_municipio(m))
        tope = int(m.param(self.id, "max_consultas"))
        if len(celdas) > tope:
            raise ErrorAdquisicion(f"Haría {len(celdas)} consultas a Open-Meteo y el tope de municipio.yaml (max_consultas) es {tope}. Súbalo solo si es a propósito.")
        respuestas = []
        for i, (k, c) in enumerate(celdas.items()):
            if i:
                dormir(PAUSA_S)
            lon, lat = c["punto"]
            try:
                d = json.loads(pedir(url_consulta(lon, lat, ini, fin)))
                _ = d["daily"]["time"], d["daily"]["precipitation_sum"]
            except (ValueError, KeyError, TypeError) as e:
                raise ErrorAdquisicion(f"Open-Meteo respondió algo que no es la serie diaria esperada para la celda {k}: {e!r}.") from e
            respuestas.append({"celda": list(k), "consulta": {"lon": round(lon, 4), "lat": round(lat, 4)}, "celda_open_meteo": {"lon": d.get("longitude"), "lat": d.get("latitude")},
                               "fechas": d["daily"]["time"], "precipitacion_mm": d["daily"]["precipitation_sum"]})
        escribir_json(crudo / "celdas.json", respuestas)             # se escribe todo o nada: una celda que falla no deja un crudo a medias
        escribir_json(crudo / "descarga.json", {"fecha": date.today().isoformat(), "origen": "descargado", "url": URL, "periodo": [ini, fin], "celdas": len(respuestas)})
        return [crudo / "celdas.json", crudo / "descarga.json"]

    def normalizar(self, m: Municipio, crudo: Path) -> Resultado:
        ini, fin = self._periodo(m)
        min_dias = int(m.param(self.id, "dias_minimos_por_anio"))
        guardadas = {tuple(r["celda"]): r for r in json.loads((crudo / "celdas.json").read_text(encoding="utf-8"))}
        d = json.loads((crudo / "descarga.json").read_text(encoding="utf-8"))
        if d.get("periodo") != [ini, fin]:
            raise ErrorAdquisicion(f"El crudo es del período {d.get('periodo')} y municipio.yaml pide {[ini, fin]}: corra con --refrescar.")
        criterio = m.param(self.id, "agregacion_en_la_via")
        if criterio != AGREGACION:
            raise ErrorAdquisicion(f"agregacion_en_la_via: «{criterio}» no está implementado; el único criterio es «{AGREGACION}» (municipio.yaml → fuentes → {self.id}).")
        tramos = tramos_del_municipio(m)
        celdas = celdas_de(tramos)
        faltan = [k for k in celdas if k not in guardadas]
        if faltan:
            raise ErrorAdquisicion(f"La red tiene tramos en {len(faltan)} celda(s) de ERA5 que el crudo no tiene {faltan}: la red cambió desde la descarga. Corra con --refrescar.")
        filas, detalle = [], []
        for k, c in celdas.items():
            r = guardadas[k]
            res = resumir(r["fechas"], r["precipitacion_mm"], ini, fin, min_dias)
            if res["lluvia_anual_mm"] is None:
                raise ErrorAdquisicion(f"La celda {k} no trajo ningún año completo (≥{min_dias} días con dato): no se escribe un archivo con vacíos.")
            detalle.append({"celda_open_meteo": r["celda_open_meteo"], "tramos": len(c["ids"]), "anios_completos": res["anios"]})
            filas += [{"tramo_id": t, "celda": k, "lluvia_anual_mm": res["lluvia_anual_mm"], "lluvia_max_24h_mm": res["lluvia_max_24h_mm"]} for t in c["ids"]]
        por_celda = pd.DataFrame(filas).merge(tramos[["tramo_id", "carretera_id", "longitud_m"]], on="tramo_id", how="left")
        df = agregar_en_la_via(por_celda).sort_values("tramo_id", kind="stable").reset_index(drop=True)
        varias = [{"via": v, "celdas": int(g["celda"].nunique()), "tramos": len(g), "anual_celdas_mm": [float(g["lluvia_anual_mm"].min()), float(g["lluvia_anual_mm"].max())]}
                  for v, g in por_celda.groupby("carretera_id") if g["celda"].nunique() > 1]
        # `por_celda` conserva el valor de CADA celda: el resumen dice cuánto cambió al pasar a la vía
        df = df.reindex(columns=COLUMNAS)
        return Resultado(datos=df, resumen={"tramos": len(df), "vias": int(df["entorno_id"].nunique()), "celdas": len(celdas), "periodo": [ini, fin], "detalle": detalle,
                                            "vias_en_varias_celdas": varias, "lluvia_anual_mm": [float(df["lluvia_anual_mm"].min()), float(df["lluvia_anual_mm"].max())]})

    def validar(self, m: Municipio, r: Resultado) -> list[str]:
        cat = leer_yaml(m.catalog_dir / "datasets.yaml")
        return normalize.validar(r.datos, next(d["interno"] for d in cat["internos"] if d["id"] == "estadisticas_tramo"))

    def comparar_con(self, ruta: Path, r: Resultado):
        from app.adquisicion.ejecutar import comparar_tabla

        return comparar_tabla(ruta, r.datos, self.clave)

    def escribir_salida(self, r: Resultado, ruta: Path) -> None:
        from app.adquisicion.ejecutar import escribir_csv

        escribir_csv(r.datos, ruta)

    def fuente(self, m: Municipio, r: Resultado, crudo: Path) -> dict:
        d = json.loads((crudo / "descarga.json").read_text(encoding="utf-8"))
        s = r.resumen
        celdas = "; ".join(f"celda ({c['celda_open_meteo'].get('lat')}, {c['celda_open_meteo'].get('lon')}): {c['tramos']} tramos, {c['anios_completos']} años completos" for c in s["detalle"])
        varias = s["vias_en_varias_celdas"]
        cruce = (f"{len(varias)} vía(s) cruzan más de una celda ({', '.join(v['via'] for v in varias)}) y reciben la media ponderada por longitud" if varias
                 else "ninguna vía cruza más de una celda")
        notas = (f"Lluvia del ENTORNO, no del tramo de 500 m: se calcula por vía (carretera_id) y sus {s['tramos']} tramos de {s['vias']} vías la heredan (columna entorno_id). Lluvia anual y máximo diario "
                 f"(promedio anual de las máximas, ~2-3 años de retorno: no es un extremo), promedio {s['periodo'][0]}-{s['periodo'][1]}, de {s['celdas']} celda(s) ERA5 de ~25 km "
                 f"({celdas}); {cruce} (criterio {AGREGACION}, supuesto). Sirve para comparar vías, no para dimensionar obras. Reanálisis, no estación; las lluvias locales pueden ser más fuertes que el promedio de celda. Los tramos salen de la red vial con la misma segmentación de la app: si cambia la red o el origen hay que volver a correr. "
                 f"Solo lluvia: pendiente, bosque, agua, población y NDVI quedan vacíos. Descarga: {d.get('origen', 'sin dato')}. Uso gratuito solo no comercial (VERIFICAR términos vigentes de Open-Meteo).")
        return {"fuente": "Open-Meteo Historical Weather API (reanálisis ERA5)", "institucion": "Open-Meteo.com; ERA5 de Copernicus/ECMWF", "fecha_descarga": d["fecha"], "anio_dato": s["periodo"][1],
                "url": "https://open-meteo.com/en/docs/historical-weather-api", "licencia": "CC BY 4.0 (atribución: Zippenfenig 2023, Open-Meteo.com; ERA5 Copernicus). Uso gratuito solo no comercial.",
                "uso": "no_comercial", "redistribucion": "con_atribucion", "licencia_salida": "CC BY 4.0", "atribucion": ATRIBUCION, "publicable": False, "notas": notas,
                "generado_por": "scripts/adquirir.py --solo open_meteo_lluvia"}
