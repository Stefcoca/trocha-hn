"""Vista de un proyecto sobre el relieve: cómo está el camino hoy y cómo quedaría con lo que alcanza el presupuesto.

Arma, con los indicadores que YA calcula el sistema, lo que la interfaz necesita para dibujar el camino sobre el DEM con un deslizador «hoy | con obra».
No calcula nada nuevo de ingeniería. Reglas que cumple:
  * El «después» es una CATEGORÍA de condición (config/economia.yaml: condicion_despues, un supuesto sin fuente), nunca un número. Una obra no empeora el tramo.
  * El sistema NO modela el efecto de la obra sobre el riesgo climático, las amenazas ni los cruces de cauce: esas capas son iguales en los dos lados y así se declara.
  * Un tramo sin inspección no recibe «después»; se informa como pendiente.
  * Sin DEM, o con un DEM que no cubre la zona, no hay relieve y se dice por qué: no se inventa.
  * Las coordenadas salen en metros locales (EPSG:32616 menos la esquina del recuadro) para que la interfaz dibuje sin proyecciones.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from shapely.geometry import box
from shapely.ops import unary_union

from app.terrain import perfil as terr

CRS_METRICO = terr.CRS_METRICO
ORDEN_CONDICION = ["muy_malo", "malo", "regular", "bueno"]
ESTADOS_OBRA = ("financiado", "no_alcanza", "fuera_del_ranking", "sin_obra", "sin_inspeccion")
CELDAS_RELIEVE = 96                  # columnas de la cuadrícula del relieve: lo justo para sombrear, no para medir
ASPECTO_MIN, ASPECTO_MAX = 1.0, 2.4  # ancho/alto del recuadro: ni una franja ni un cuadrado vacío
MARGEN = 0.12


def _num(v, d: int | None = None):
    if v is None or pd.isna(v):
        return None
    return round(float(v), d) if d is not None else float(v)


def _txt(v):
    return None if v is None or pd.isna(v) else str(v)


def categoria_despues(cat_antes, tipo_obra, cfg_economia: dict) -> str | None:
    """Categoría de condición que deja la obra, o None si no se puede decir (sin obra, sin inspección o tipo de obra sin regla). Nunca peor que la de hoy."""
    if _txt(tipo_obra) is None or _txt(cat_antes) not in ORDEN_CONDICION:
        return None
    despues = cfg_economia["condicion_despues"].get(str(tipo_obra))
    if despues not in ORDEN_CONDICION:
        return None
    return cat_antes if ORDEN_CONDICION.index(despues) < ORDEN_CONDICION.index(cat_antes) else despues


def estado_obra(fila, ranking: dict[str, dict]) -> str:
    """Qué pasa con el tramo con el presupuesto dado: financiado, no alcanza, fuera del ranking (rutinario), sin obra o sin inspección."""
    if pd.isna(fila["indice_condicion"]):
        return "sin_inspeccion"
    if _txt(fila["tipo_obra"]) is None:
        return "sin_obra"
    r = ranking.get(fila["tramo_id"])
    if r is None:
        return "fuera_del_ranking"
    return "financiado" if r.get("financiado") else "no_alcanza"


def recuadro(tramos_m, aspecto_min: float = ASPECTO_MIN, aspecto_max: float = ASPECTO_MAX) -> tuple[float, float, float, float]:
    """(x0, y0, ancho, alto) en metros: el recuadro de los tramos con margen, ensanchado hacia el lado corto para que su proporción quede entre los límites."""
    minx, miny, maxx, maxy = tramos_m.total_bounds
    w, h = max(maxx - minx, 1.0), max(maxy - miny, 1.0)
    pad = max(MARGEN * max(w, h), 80.0)
    w, h = w + 2 * pad, h + 2 * pad
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
    if w / h > aspecto_max:
        h = w / aspecto_max
    elif w / h < aspecto_min:
        w = h * aspecto_min
    return cx - w / 2, cy - h / 2, w, h


def _local(coords, x0: float, y0: float) -> list[list[float]]:
    return [[round(x - x0, 1), round(y - y0, 1)] for x, y in coords]


def relieve(x0: float, y0: float, w: float, h: float, dem: dict | None) -> tuple[dict | None, str | None]:
    """Cuadrícula de elevaciones del DEM sobre el recuadro. Devuelve (relieve, motivo): uno de los dos es None."""
    if dem is None:
        return None, "No hay un DEM cargado: no se dibuja relieve. Pon un GeoTIFF en data/real/dem/ (ver `scripts/adquirir.py --solo copernicus_dem`)."
    try:
        info = {**terr.info_dem(dem["ruta"]), "estado": dem["estado"]}
        nx = CELDAS_RELIEVE
        ny = max(2, int(round(nx * h / w)))
        dx, dy = w / nx, h / ny
        xs = x0 + (np.arange(nx) + 0.5) * dx
        ys = y0 + h - (np.arange(ny) + 0.5) * dy                      # la fila 0 es el norte
        X, Y = np.meshgrid(xs, ys)
        z = terr.muestrear_dem(dem["ruta"], X.ravel(), Y.ravel())
    except ImportError:
        return None, "Falta la librería «rasterio» para leer el DEM (pip install rasterio)."
    except Exception as e:                                             # archivo dañado o formato no raster
        return None, f"No se pudo abrir el DEM «{getattr(dem['ruta'], 'name', dem['ruta'])}»: {e}"
    if not np.isfinite(z).any():
        return None, "El DEM no cubre esta zona: no se dibuja relieve."
    return {"nx": nx, "ny": ny, "dx_m": round(dx, 2), "dy_m": round(dy, 2), "z": [None if not np.isfinite(v) else round(float(v), 1) for v in z],
            "pct_sin_dato": round(100 * float((~np.isfinite(z)).mean()), 1), "dem": info}, None


def cauces_y_cruces(tramos_m, cauces_m, x0: float, y0: float, w: float, h: float) -> tuple[list, list]:
    """Cauces recortados al recuadro (líneas) y puntos donde cada tramo cruza un cauce, en metros locales."""
    if cauces_m is None or cauces_m.empty:
        return [], []
    marco = box(x0, y0, x0 + w, y0 + h)
    dentro = cauces_m[cauces_m.intersects(marco)]
    lineas = []
    for g in dentro.geometry.intersection(marco):
        for parte in getattr(g, "geoms", [g]):
            if parte.geom_type == "LineString" and len(parte.coords) >= 2:
                lineas.append(_local(parte.simplify(2.0).coords, x0, y0))
    union = unary_union(list(dentro.geometry)) if len(dentro) else None
    cruces = []
    if union is not None:
        for t in tramos_m.itertuples():
            inter = t.geometry.intersection(union)
            if inter.is_empty:
                continue
            puntos = [inter] if inter.geom_type == "Point" else list(inter.geoms) if inter.geom_type == "MultiPoint" else [inter.centroid]
            for p in puntos:
                pt = p if p.geom_type == "Point" else p.centroid
                cruces.append({"tramo_id": t.tramo_id, "x": round(pt.x - x0, 1), "y": round(pt.y - y0, 1)})
    return lineas, cruces


def km_por_categoria(filas: list[dict], clave: str) -> dict[str, float]:
    out = {c: 0.0 for c in [*ORDEN_CONDICION, "sin_dato"]}
    for f in filas:
        cat = f[clave] if f[clave] in ORDEN_CONDICION else "sin_dato"
        out[cat] += f["longitud_m"] / 1000
    return {k: round(v, 2) for k, v in out.items()}


def armar_vista(proyecto: dict, tramos, cauces, prio: dict, cfg: dict, dem: dict | None, es_maqueta: bool) -> dict:
    """`tramos`: GeoDataFrame (EPSG:4326) con SOLO los tramos del proyecto. `prio`: respuesta de la priorización de la red (su ranking decide qué se financia)."""
    esc = cfg["clima"]["escenarios"]
    ids_esc = [e["id"] for e in esc]
    base = {"proyecto": {"id": proyecto["id"], "nombre": proyecto["nombre"]}, "escenarios": [
        {"id": e["id"], "nombre": e["nombre"], "estado": e["estado"], "fuente": e.get("fuente"), "cambio_lluvia_extrema_pct": e["cambio_lluvia_extrema_pct"]} for e in esc]}
    if tramos.empty:
        return {**base, "disponible": False, "motivo": "El proyecto no tiene tramos en la red: no hay camino que dibujar.", "tramos": []}

    T = tramos.sort_values("km_ini").reset_index(drop=True)
    Tm = T.to_crs(CRS_METRICO)
    x0, y0, w, h = recuadro(Tm)
    ranking = {r["tramo_id"]: r for r in prio["ranking"]}
    eco = cfg["economia"]
    filas = []
    for n, (i, t) in enumerate(T.iterrows(), start=1):
        est = estado_obra(t, ranking)
        despues = categoria_despues(t["categoria_condicion"], t["tipo_obra"], eco) if est == "financiado" else _txt(t["categoria_condicion"])
        if est == "sin_inspeccion":
            despues = None
        filas.append({
            "n": n, "tramo_id": t["tramo_id"], "km_ini": _num(t["km_ini"], 3), "km_fin": _num(t["km_fin"], 3), "longitud_m": _num(t["longitud_m"], 1),
            "geometria": _local(Tm.geometry.iloc[i].coords, x0, y0),
            "indice_condicion": _num(t["indice_condicion"], 1), "categoria_condicion": _txt(t["categoria_condicion"]), "categoria_despues": despues,
            "tratamiento": _txt(t["tratamiento"]), "tratamiento_nombre": _txt(t["tratamiento_nombre"]), "tipo_obra": _txt(t["tipo_obra"]),
            "costo_total": _num(t["costo_total"], 0), "estado_obra": est, "posicion_en_ranking": (ranking.get(t["tramo_id"]) or {}).get("posicion"),
            "prioridad": _num(t["prioridad"], 1), "posicion_red": None if pd.isna(t["posicion"]) else int(t["posicion"]),
            "riesgo": {e: _num(t[f"riesgo_{e}"], 1) for e in ids_esc},
            "amenaza_deslizamiento": _num(t["amenaza_deslizamiento"], 2), "amenaza_inundacion": _num(t["amenaza_inundacion"], 2), "cruces_cauce": int(t["cruces_cauce"]),
            "poblacion_directa": int(t["poblacion_directa"]), "poblacion_acumulada": int(t["poblacion_acumulada"]), "area_cafe_ha": _num(t["area_cafe_ha"], 1),
            "pendiente_pct": _num(t["pendiente_pct"], 1), "nivel_ambiental": _txt(t["nivel_ambiental"])})

    rel, motivo_rel = relieve(x0, y0, w, h, dem)
    lineas, cruces = cauces_y_cruces(Tm, None if cauces is None else cauces.to_crs(CRS_METRICO), x0, y0, w, h)
    fin = [f for f in filas if f["estado_obra"] == "financiado"]
    cuenta = {e: sum(1 for f in filas if f["estado_obra"] == e) for e in ESTADOS_OBRA}
    pr_cfg = cfg["priorizacion"]["presupuesto"]
    return {
        **base, "disponible": True, "motivo": None, "es_maqueta": es_maqueta, "escenario": prio["escenario"],
        "marco": {"ancho_m": round(w, 1), "alto_m": round(h, 1)}, "tramos": filas,
        "relieve": rel, "relieve_motivo": motivo_rel, "cauces": lineas, "cruces": cruces,
        "presupuesto": {"valor": prio["presupuesto"], "por_defecto": pr_cfg["disponible_hnl"], "metodo": prio["metodo"], "estado": pr_cfg["estado"], "fuente": pr_cfg.get("fuente"),
                        "costo_financiado_red": prio["resumen"]["costo_financiado"], "saldo": prio["resumen"]["saldo"], "tramos_financiados_red": prio["resumen"]["financiados"]},
        "resumen": {"tramos": len(filas), **cuenta, "costo_financiado_proyecto": round(sum(f["costo_total"] or 0 for f in fin), 0),
                    "costo_obras_proyecto": round(sum(f["costo_total"] or 0 for f in filas if f["estado_obra"] in ("financiado", "no_alcanza", "fuera_del_ranking")), 0),
                    "km": {"hoy": km_por_categoria(filas, "categoria_condicion"), "despues": km_por_categoria(filas, "categoria_despues")}},
        "limites": [
            "El «después» es una categoría de condición supuesta por tipo de obra (config/economia.yaml, sin fuente), no un cálculo del efecto de la obra.",
            "El sistema no modela cómo la obra cambia el riesgo climático, las amenazas ni los cruces de cauce: esas capas son iguales en los dos lados.",
            "Qué obras se financian lo decide la priorización de TODA la red con el presupuesto indicado, no solo la de este proyecto.",
            "Un tramo sin inspección no tiene condición ni «después»: queda pendiente, no se inventa.",
            "El relieve es un DEM de decenas de metros: sirve para ubicar el camino en el terreno, no para medir ni diseñar."],
        "origen": [
            {"nombre": "Índice de condición de caminos no pavimentados", "estado": cfg["condicion"]["no_pavimentada"].get("estado"), "fuente": cfg["condicion"]["no_pavimentada"].get("fuente")},
            {"nombre": "Índice de condición de caminos pavimentados", "estado": cfg["condicion"]["pavimentada"].get("estado"), "fuente": cfg["condicion"]["pavimentada"].get("fuente")},
            {"nombre": "Cortes de las categorías de condición", "estado": cfg["condicion"]["categorias_meta"].get("estado"), "fuente": cfg["condicion"]["categorias_meta"].get("fuente")},
            {"nombre": "Condición después de la obra (condicion_despues)", "estado": eco["condicion_despues"].get("estado"), "fuente": eco["condicion_despues"].get("fuente")},
            {"nombre": "Presupuesto y método de selección", "estado": pr_cfg["estado"], "fuente": pr_cfg.get("fuente")},
            *[{"nombre": f"Riesgo climático: {e['nombre']}", "estado": e["estado"], "fuente": e.get("fuente")} for e in esc],
            {"nombre": f"Relieve (DEM): {rel['dem']['archivo']} · {'real' if rel['dem']['estado'] == 'REAL' else 'maqueta'}" if rel else "Relieve (DEM): no disponible",
             "estado": None if not rel else ("REAL" if rel["dem"]["estado"] == "REAL" else "MAQUETA"), "fuente": None}],
    }
