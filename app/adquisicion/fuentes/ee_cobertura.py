"""Cobertura del suelo y pérdida de bosque en el ENTORNO de cada vía, con Google Earth Engine → `cobertura_via` (docs/20 §5b, fase 3).

Qué hace: para cada vía (`carretera_id`) arma su entorno (el eje con un ancho a cada lado, `buffer_via_m`), pregunta UNA vez a Earth Engine qué porcentaje de ese entorno es arbolado, matorral, pastizal, cultivo…
(ESA WorldCover v200, 10 m) y cuánto perdió de copa arbórea (Hansen/UMD, 30 m), y cada tramo de 500 m hereda el valor de su vía (como la lluvia: el entorno es la vía, decisión de la autora, 15-dic-2026).
La app NUNCA llama a Earth Engine: esto solo corre desde `scripts/adquirir.py`, y lo que sale queda en real/cobertura_via/.

Costo y cuota (docs/20 §5b): nivel Community, 150 EECU-h al mes, sin facturación. Las consultas interactivas NO reportan EECU (solo las tareas por lotes lo hacen), así que el adaptador anota
el TIEMPO y el número de consultas en `compartida/presupuesto_ee.json` y el consumo real se mira en el monitoreo de Cloud. La PRIMERA corrida de una capa se limita sola a `vias_primera_corrida` vías
(5) para medir antes de gastar; el crudo es incremental (repetir el comando completa las vías que faltan) y se descarta si cambia un criterio o la red.

Criterios del lugar en `municipio.yaml → fuentes.ee_cobertura` (cada uno con estado y fuente): ancho del entorno, simplificación del polígono, umbral de copa, año de inicio de la pérdida, tamaño del lote
y vías de la primera corrida. Las capas (ID de Earth Engine, banda, escala, leyenda) viven en `config/fuentes_ee.yaml`. Uso NO comercial.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import date
from pathlib import Path

import geopandas as gpd
import pandas as pd

from app.adquisicion.base import ErrorAdquisicion, Fuente, Municipio, Resultado
from app.adquisicion.fuentes.open_meteo_lluvia import tramos_del_municipio
from app.adquisicion.util import escribir_json
from app.config import cargar_config, leer_yaml, settings
from app.data import normalize

CAPA_COBERTURA = "worldcover_v200"
CAPA_PERDIDA = "hansen_perdida_forestal"
PAUSA_S = 0.5                           # entre lotes: cortesía con el servicio (no es un criterio de ingeniería)
# clase de WorldCover (nombre en config/fuentes_ee.yaml) → columna de salida; las que no están aquí se suman en otras_clases_pct
COLUMNA_DE_CLASE = {"arbolado": "bosque_pct", "matorral": "matorral_pct", "pastizal": "pastizal_pct", "cultivo": "cultivo_pct", "construido": "construido_pct",
                    "suelo_desnudo": "suelo_desnudo_pct", "agua_permanente": "agua_permanente_pct"}
COLUMNAS_CLASES = [*COLUMNA_DE_CLASE.values(), "otras_clases_pct"]
COLUMNAS = ["tramo_id", "entorno_id", *COLUMNAS_CLASES, "copa_2000_pct", "perdida_bosque_pct"]
ATRIBUCION = ("Contiene datos de ESA WorldCover v200 (2021, CC BY 4.0, ESA/Copernicus) y de Hansen/UMD/Google/USGS/NASA, Global Forest Change 2025 v1.13 (CC BY 4.0), "
              "consultados con Google Earth Engine. Cita pedida por Hansen et al. (2013), Science 342:850–853. Atribución exacta y licencias: VERIFICAR en el catálogo de Earth Engine.")
PARAMS = ("buffer_via_m", "simplificar_m", "umbral_copa_pct", "perdida_desde_anio", "vias_por_consulta", "vias_primera_corrida")


# ---------------------------------------------------------------- piezas puras (se prueban sin red)

def capas() -> dict:
    return leer_yaml(settings.config_dir / "fuentes_ee.yaml")["capas"]


def parametros(m: Municipio, id_fuente: str = "ee_cobertura") -> dict:
    """Los criterios del lugar, validados. Sin valor por defecto escondido: si falta uno, `Municipio.param` dice dónde ponerlo."""
    p = {n: m.param(id_fuente, n) for n in PARAMS}
    for n in ("buffer_via_m", "simplificar_m"):
        if not isinstance(p[n], (int, float)) or isinstance(p[n], bool) or p[n] <= 0:
            raise ErrorAdquisicion(f"{n}: debe ser un número positivo de metros, no {p[n]!r} (municipio.yaml → fuentes → {id_fuente}).")
    if not isinstance(p["umbral_copa_pct"], (int, float)) or isinstance(p["umbral_copa_pct"], bool) or not 0 <= p["umbral_copa_pct"] <= 100:
        raise ErrorAdquisicion(f"umbral_copa_pct: debe estar entre 0 y 100, no {p['umbral_copa_pct']!r}.")
    if not isinstance(p["perdida_desde_anio"], int) or isinstance(p["perdida_desde_anio"], bool) or not 2001 <= p["perdida_desde_anio"] <= date.today().year:
        raise ErrorAdquisicion(f"perdida_desde_anio: debe ser un año entre 2001 (el primero de Hansen) y {date.today().year}, no {p['perdida_desde_anio']!r}.")
    for n in ("vias_por_consulta", "vias_primera_corrida"):
        if not isinstance(p[n], int) or isinstance(p[n], bool) or p[n] < 1:
            raise ErrorAdquisicion(f"{n}: debe ser un entero de 1 o más, no {p[n]!r}.")
    return p


def entornos(m: Municipio, p: dict) -> dict[str, dict]:
    """{carretera_id: geometría GeoJSON (lon/lat) del entorno}. Se arma en metros (CRS métrico): se une la vía, se le da el ancho `buffer_via_m` a cada lado y se simplifica."""
    ruta = m.real_dir / "red_vial" / "red_vial.geojson"
    if not ruta.is_file():
        raise ErrorAdquisicion(f"Falta {ruta}: el entorno se arma alrededor de cada vía. Corra primero `--solo osm_red`.")
    red = gpd.read_file(ruta).to_crs(m.crs_metrico)
    por_via = red.dissolve(by="carretera_id").sort_index()
    area = por_via.geometry.buffer(p["buffer_via_m"]).simplify(p["simplificar_m"])
    area = gpd.GeoSeries(area, crs=m.crs_metrico).to_crs(4326)
    return {via: json.loads(gpd.GeoSeries([g], crs=4326).to_json())["features"][0]["geometry"] for via, g in zip(por_via.index, area)}


def huella(p: dict, geoms: dict[str, dict]) -> str:
    """Identifica QUÉ se calculó: criterios, capas y entornos. Si cambia algo de esto, el crudo anterior ya no sirve y se descarta."""
    c = capas()
    base = {"params": {n: p[n] for n in PARAMS if n not in ("vias_por_consulta", "vias_primera_corrida")},
            "capas": {CAPA_COBERTURA: c[CAPA_COBERTURA]["id_ee"], CAPA_PERDIDA: c[CAPA_PERDIDA]["id_ee"]},
            "geoms": {v: g for v, g in sorted(geoms.items())}}
    return hashlib.sha256(json.dumps(base, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def porcentajes_cobertura(histograma: dict, clases: dict) -> dict:
    """Cuenta de píxeles por clase de WorldCover → % por columna de salida. Una clase que la leyenda no conoce NO se adivina: detiene (la leyenda cambió)."""
    total = float(sum(histograma.values()))
    if total <= 0:
        return {}
    nombres = {str(k): v for k, v in clases.items()}
    out = {c: 0.0 for c in COLUMNAS_CLASES}
    for k, n in histograma.items():
        if str(k) not in nombres:
            raise ErrorAdquisicion(f"WorldCover devolvió la clase {k}, que no está en la leyenda de config/fuentes_ee.yaml: la leyenda cambió, revísela antes de seguir.")
        out[COLUMNA_DE_CLASE.get(nombres[str(k)], "otras_clases_pct")] += 100.0 * float(n) / total
    return {c: round(v, 1) for c, v in out.items()}


def porcentajes_perdida(s: dict) -> dict:
    """Sumas de píxeles de Hansen (copa ≥ umbral en 2000, pérdida desde el año pedido, total) → %."""
    n = float(s.get("n") or 0)
    if n <= 0:
        return {}
    return {"copa_2000_pct": round(100.0 * float(s.get("arbol") or 0) / n, 1), "perdida_bosque_pct": round(100.0 * float(s.get("perdida") or 0) / n, 1)}


def leer_presupuesto(m: Municipio) -> dict:
    ruta = m.compartida_dir / "presupuesto_ee.json"
    if not ruta.is_file():
        return {"medidas": []}
    try:
        d = json.loads(ruta.read_text(encoding="utf-8"))
    except ValueError as e:
        raise ErrorAdquisicion(f"{ruta} no es un JSON válido ({e}); no se sobreescribe. Revíselo o apártelo.") from e
    if not isinstance(d, dict) or not isinstance(d.get("medidas"), list):
        raise ErrorAdquisicion(f"{ruta} no tiene la forma esperada ({{\"medidas\": [...]}}); no se sobreescribe.")
    return d


# ---------------------------------------------------------------- la llamada a Earth Engine (lo único que usa red)

def consultar_ee(lote: dict[str, dict], p: dict) -> dict[str, dict]:
    """Una consulta a Earth Engine por lote de vías: {via: {"cobertura": {clase: píxeles}, "perdida": {arbol, perdida, n}}}. Solo LEE; no exporta ni escribe nada en Earth Engine ni en Drive."""
    if not settings.ee_proyecto:
        raise ErrorAdquisicion("Falta EE_PROYECTO en .env (el ID del proyecto de Google Cloud con Earth Engine registrado; docs/20 §5b).")
    try:
        import ee
    except ImportError as e:
        raise ErrorAdquisicion("Falta la librería de Earth Engine: pip install -r requirements-gee.txt y luego `earthengine authenticate`.") from e
    try:
        ee.Initialize(project=settings.ee_proyecto)
    except Exception as e:                     # noqa: BLE001 — cualquier fallo de credenciales o de proyecto se informa tal cual, sin esquivarlo
        raise ErrorAdquisicion(f"Earth Engine no se pudo iniciar con el proyecto {settings.ee_proyecto!r}: {e}. Revise `earthengine authenticate` y que el proyecto esté registrado.") from e
    c = capas()
    wc, ha = c[CAPA_COBERTURA], c[CAPA_PERDIDA]
    fc = ee.FeatureCollection([ee.Feature(ee.Geometry(g), {"via": v}) for v, g in lote.items()])
    try:
        imagen_wc = ee.ImageCollection(wc["id_ee"]).first().select(wc["banda"])
        hist = imagen_wc.reduceRegions(collection=fc, reducer=ee.Reducer.frequencyHistogram(), scale=wc["escala_m"], tileScale=4).getInfo()
        h = ee.Image(ha["id_ee"])
        arbol = h.select("treecover2000").gte(p["umbral_copa_pct"])
        perdida = h.select("lossyear").gte(p["perdida_desde_anio"] - 2000).And(arbol)
        img = ee.Image.cat([arbol.rename("arbol"), perdida.rename("perdida"), ee.Image.constant(1).rename("n")])
        sumas = img.reduceRegions(collection=fc, reducer=ee.Reducer.sum(), scale=ha["escala_m"], tileScale=4).getInfo()
    except Exception as e:                     # noqa: BLE001
        raise ErrorAdquisicion(f"Earth Engine rechazó la consulta ({len(lote)} vías): {e}") from e
    out: dict[str, dict] = {v: {"cobertura": {}, "perdida": {}} for v in lote}
    for f in hist.get("features", []):
        out[f["properties"]["via"]]["cobertura"] = f["properties"].get("histogram") or {}
    for f in sumas.get("features", []):
        pr = f["properties"]
        out[pr["via"]]["perdida"] = {k: pr.get(k) for k in ("arbol", "perdida", "n")}
    return out


# ---------------------------------------------------------------- la fuente

class EeCobertura(Fuente):
    id = "ee_cobertura"
    destino = "cobertura_via"
    alcance = "municipio"
    modo = "auto"
    archivo_salida = "cobertura_via.csv"
    archivos_crudo = ("vias.json", "descarga.json")
    clave = "tramo_id"

    def _estado_crudo(self, m: Municipio):
        """(parámetros, entornos, huella, crudo guardado o None). El crudo solo vale si su huella es la de ahora."""
        p = parametros(m)
        geoms = entornos(m, p)
        h = huella(p, geoms)
        ruta = self.carpeta_crudo(m) / "vias.json"
        guardado = None
        if ruta.is_file():
            try:
                g = json.loads(ruta.read_text(encoding="utf-8"))
            except ValueError:
                g = None
            if isinstance(g, dict) and g.get("huella") == h:
                guardado = g
        return p, geoms, h, guardado

    def hay_crudo(self, m: Municipio) -> bool:
        """Crudo COMPLETO y vigente: con vías de menos o con otra huella hay que (seguir) descargando. Un parámetro que falta no es «no hay crudo»: se deja que `descargar` lo diga."""
        try:
            _, geoms, _, guardado = self._estado_crudo(m)
        except ErrorAdquisicion:
            return False
        return bool(guardado) and (self.carpeta_crudo(m) / "descarga.json").is_file() and set(geoms) <= set(guardado["vias"])

    def descargar(self, m: Municipio, crudo: Path, pedir=None, dormir=None) -> list[Path]:
        p, geoms, h, guardado = self._estado_crudo(m)
        pedir = pedir or consultar_ee
        dormir = dormir or time.sleep
        hechas = dict((guardado or {}).get("vias", {}))
        pendientes = [v for v in geoms if v not in hechas]
        presupuesto = leer_presupuesto(m)
        medida_previa = any(x.get("capa") == self.id for x in presupuesto["medidas"])
        primera = not medida_previa
        if primera:                                    # docs/20 §5b: sin medidas, la primera corrida de cada capa se limita
            pendientes = pendientes[: p["vias_primera_corrida"]]
        t0, consultas = time.monotonic(), 0
        for i in range(0, len(pendientes), p["vias_por_consulta"]):
            if consultas:
                dormir(PAUSA_S)
            lote = {v: geoms[v] for v in pendientes[i: i + p["vias_por_consulta"]]}
            respuesta = pedir(lote, p)
            faltan = [v for v in lote if v not in respuesta]
            if faltan:
                raise ErrorAdquisicion(f"Earth Engine no devolvió {len(faltan)} de las {len(lote)} vías pedidas ({faltan[:5]}): no se guarda un crudo a medias.")
            hechas.update({v: respuesta[v] for v in lote})
            consultas += 1
        segundos = round(time.monotonic() - t0, 1)
        escribir_json(crudo / "vias.json", {"huella": h, "vias": hechas})        # lo hecho se conserva aunque falten vías: repetir el comando continúa
        escribir_json(crudo / "descarga.json", {"fecha": date.today().isoformat(), "origen": "descargado", "capas": {CAPA_COBERTURA: capas()[CAPA_COBERTURA]["id_ee"], CAPA_PERDIDA: capas()[CAPA_PERDIDA]["id_ee"]},
                                                "vias_con_dato": len(hechas), "vias_de_la_red": len(geoms)})
        if pendientes:
            presupuesto["medidas"].append({"capa": self.id, "fecha": date.today().isoformat(), "mes": date.today().strftime("%Y-%m"), "vias": len(pendientes), "consultas": consultas, "segundos": segundos,
                                           "metodo": "interactivo", "eecu_h": None,
                                           "nota": "Las consultas interactivas no reportan EECU: el consumo real se mira en el monitoreo de Cloud (proyecto " + (settings.ee_proyecto or "?") + ")."})
            escribir_json(m.compartida_dir / "presupuesto_ee.json", presupuesto)
        return [crudo / "vias.json", crudo / "descarga.json"]

    def normalizar(self, m: Municipio, crudo: Path) -> Resultado:
        p, geoms, h, guardado = self._estado_crudo(m)
        if not guardado:
            raise ErrorAdquisicion("El crudo no corresponde a los criterios ni a la red de ahora (o no existe): borre crudo/ee_cobertura/ y vuelva a correr.")
        faltan = [v for v in geoms if v not in guardado["vias"]]
        if faltan:
            raise ErrorAdquisicion(f"Faltan {len(faltan)} de {len(geoms)} vías por consultar ({faltan[:5]}). Se hizo la corrida limitada para medir el tiempo (docs/20 §5b): "
                                   f"revise {m.compartida_dir / 'presupuesto_ee.json'} y el monitoreo de Cloud, y repita el comando para completar el resto.")
        clases = capas()[CAPA_COBERTURA]["clases"]
        por_via, sin_dato = {}, []
        for v in geoms:
            r = guardado["vias"][v]
            cob, per = porcentajes_cobertura(r.get("cobertura") or {}, clases), porcentajes_perdida(r.get("perdida") or {})
            if not cob or not per:
                sin_dato.append(v)
                continue
            por_via[v] = {**cob, **per}
        if sin_dato:
            raise ErrorAdquisicion(f"{len(sin_dato)} vía(s) sin ningún píxel con dato en Earth Engine ({sin_dato[:5]}): no se escribe un archivo con vacíos.")
        tramos = tramos_del_municipio(m)
        df = pd.DataFrame({"tramo_id": tramos["tramo_id"], "entorno_id": tramos["carretera_id"]})
        for c in (*COLUMNAS_CLASES, "copa_2000_pct", "perdida_bosque_pct"):
            df[c] = df["entorno_id"].map(lambda v, c=c: por_via[v][c])
        df = df.sort_values("tramo_id", kind="stable").reset_index(drop=True).reindex(columns=COLUMNAS)
        vias = pd.DataFrame(por_via).T
        peor = vias["perdida_bosque_pct"].astype(float).nlargest(3)
        return Resultado(datos=df, resumen={"tramos": len(df), "vias": len(por_via), "buffer_via_m": p["buffer_via_m"], "umbral_copa_pct": p["umbral_copa_pct"], "perdida_desde_anio": p["perdida_desde_anio"],
                                            "bosque_pct": [float(vias["bosque_pct"].min()), float(vias["bosque_pct"].max())],
                                            "perdida_bosque_pct": [float(vias["perdida_bosque_pct"].min()), float(vias["perdida_bosque_pct"].max())],
                                            "vias_con_mas_perdida": {v: float(x) for v, x in peor.items()}})

    def validar(self, m: Municipio, r: Resultado) -> list[str]:
        cat = leer_yaml(m.catalog_dir / "datasets.yaml")
        errores = normalize.validar(r.datos, next(d["interno"] for d in cat["internos"] if d["id"] == "cobertura_via"))
        if errores:
            return errores
        d = r.datos
        for c in (*COLUMNAS_CLASES, "copa_2000_pct", "perdida_bosque_pct"):
            if not d[c].between(0, 100).all():
                errores.append(f"«{c}» tiene valores fuera de 0–100")
        suma = d[COLUMNAS_CLASES].sum(axis=1)
        if not suma.between(99.0, 101.0).all():
            errores.append(f"Las clases de WorldCover no suman 100 % en {int((~suma.between(99.0, 101.0)).sum())} tramos (rango {suma.min():.1f}–{suma.max():.1f}): revise la leyenda de config/fuentes_ee.yaml")
        if (d["perdida_bosque_pct"] > d["copa_2000_pct"] + 0.05).any():
            errores.append("Hay entornos con más pérdida de copa que copa en 2000: es imposible por construcción; algo se calculó mal")
        return errores

    def comparar_con(self, ruta: Path, r: Resultado):
        from app.adquisicion.ejecutar import comparar_tabla

        return comparar_tabla(ruta, r.datos, self.clave)

    def escribir_salida(self, r: Resultado, ruta: Path) -> None:
        from app.adquisicion.ejecutar import escribir_csv

        escribir_csv(r.datos, ruta)

    def fuente(self, m: Municipio, r: Resultado, crudo: Path) -> dict:
        d = json.loads((crudo / "descarga.json").read_text(encoding="utf-8"))
        s = r.resumen
        c = capas()
        medidas = [x for x in leer_presupuesto(m)["medidas"] if x.get("capa") == self.id]
        notas = (f"Cobertura y pérdida de bosque del ENTORNO de cada vía: el eje de la vía con {s['buffer_via_m']:g} m a cada lado (estado: {m.estado_param(self.id, 'buffer_via_m')}), y los {s['tramos']} tramos de {s['vias']} vías heredan el valor de su vía (columna entorno_id). "
                 f"Clases de ESA WorldCover v200 ({c[CAPA_COBERTURA]['id_ee']}, 10 m, año 2021). Copa del año 2000 con umbral de {s['umbral_copa_pct']:g} % y pérdida de copa desde {s['perdida_desde_anio']} de Hansen/UMD "
                 f"({c[CAPA_PERDIDA]['id_ee']}, 30 m, hasta 2025): es pérdida de COBERTURA ARBÓREA, no dice la causa (tala, incendio, plaga, cultivo); un pico en un año es una pregunta para el campo, no una conclusión. "
                 f"WorldCover y Hansen son de fechas distintas y no se comparan como la misma. WorldCover subestima el cultivo de pequeños productores. Consulta interactiva a Earth Engine (nivel Community, uso no comercial); "
                 f"consumo anotado en compartida/presupuesto_ee.json ({len(medidas)} medida(s), sin EECU: las consultas interactivas no lo reportan). La app une bosque_pct y perdida_bosque_pct a cada tramo como información del entorno de su vía (app/pipeline.py): no cambian alertas, priorización ni índices; estadisticas_tramo.csv no se reescribe. "
                 f"Descarga: {d.get('origen', 'sin dato')}.")
        return {"fuente": "Google Earth Engine: ESA WorldCover v200 y Hansen/UMD Global Forest Change 2025 v1.13", "institucion": "ESA/Copernicus (WorldCover); Universidad de Maryland, Google, USGS y NASA (Hansen); servicio: Google Earth Engine",
                "fecha_descarga": d["fecha"], "anio_dato": 2025, "url": "https://developers.google.com/earth-engine/datasets",
                "licencia": "WorldCover y Hansen: CC BY 4.0 según el catálogo de Earth Engine (VERIFICAR texto vigente). Uso de Earth Engine: no comercial, nivel Community.",
                "uso": "no_comercial", "redistribucion": "con_atribucion", "licencia_salida": "CC BY 4.0", "atribucion": ATRIBUCION, "publicable": False,
                "computo": {"id_ee": {CAPA_COBERTURA: c[CAPA_COBERTURA]["id_ee"], CAPA_PERDIDA: c[CAPA_PERDIDA]["id_ee"]}, "eecu_h": None, "metodo": "interactivo",
                            "version_dataset": {CAPA_COBERTURA: "v200", CAPA_PERDIDA: "2025_v1_13"}},
                "entorno": {"buffer_via_m": s["buffer_via_m"], "estado": m.estado_param(self.id, "buffer_via_m")},
                "notas": notas, "generado_por": "scripts/adquirir.py --solo ee_cobertura"}
