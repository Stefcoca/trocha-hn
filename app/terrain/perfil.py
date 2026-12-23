"""Perfil del terreno de un punto de estudio: elevación, pendiente y tramos empinados a lo largo de su camino, a partir de un DEM.

Este módulo hace la parte de DATOS (buscar y leer el DEM, armar la línea del proyecto, repartir resultados por tramo). El cálculo numérico está en `app.terrain.calculo`.

Reglas del proyecto que cumple:
  * La app NUNCA llama a Google Earth Engine en vivo: el DEM es un archivo GeoTIFF en `data/real/dem/` (GLO-30), o el DTM experimental de `data/real/dem_gem15/` si existe
    y `config/terreno.yaml → dem.preferencia` lo pide, o el sintético de la maqueta. Cómo obtenerlos: `python scripts/adquirir.py --solo copernicus_dem` y `--solo gem15_dem`.
  * Donde el DEM no cubre el camino o no hay datos, el resultado es «sin dato», nunca cero ni un valor inventado.
  * Los umbrales de pendiente (config/terreno.yaml) se muestran con su fuente como REFERENCIA; no eligen un tratamiento.
  * El perfil es INDICATIVO: un DEM de decenas de metros no sustituye una nivelación topográfica.
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely.geometry import LineString

from app.config import cargar_config, settings
from app.integrations import planos
from app.terrain import calculo as c

CRS_METRICO = "EPSG:32616"
EXTENSIONES = ("*.tif", "*.tiff")
CARPETA_GEM15, ARCHIVO_GEM15 = "dem_gem15", "dem_dtm.tif"      # lo escribe app/adquisicion/fuentes/gem15_dem.py
FUENTES_DEM = ("gem15_dtm", "dem")                              # ids válidos de config/terreno.yaml → dem.preferencia
ADVERTENCIA_BASE = ("Un DEM tiene píxeles de decenas de metros y error vertical: el perfil es indicativo y no sustituye una nivelación topográfica. "
                    "El GPS de un celular tiene 5 a 10 m de error.")


# ------------------------------------------------------------------ el DEM
def preferencia_dem() -> list[str]:
    """Orden en que se buscan los DEM (config/terreno.yaml → dem.preferencia). Sin ese bloque, solo `dem` (como antes). Un id desconocido detiene: no se ignora en silencio."""
    p = ((cargar_config().get("terreno") or {}).get("dem") or {}).get("preferencia") or ["dem"]
    malos = [x for x in p if x not in FUENTES_DEM]
    if malos:
        raise ValueError(f"config/terreno.yaml → dem.preferencia tiene ids desconocidos {malos}; los válidos son {list(FUENTES_DEM)}.")
    return list(p)


def ruta_dem_real(ident: str) -> Path | None:
    """Archivo del DEM real `ident` (gem15_dtm = real/dem_gem15/dem_dtm.tif, dem = primer GeoTIFF de real/dem/), o None si no está."""
    if ident == "gem15_dtm":
        ruta = settings.real_dir / CARPETA_GEM15 / ARCHIVO_GEM15
        return ruta if ruta.is_file() else None
    real = settings.real_dir / "dem"
    for patron in EXTENSIONES:
        hallados = sorted(real.glob(patron)) if real.exists() else []
        if hallados:
            return hallados[0]
    return None


def buscar_dem() -> dict | None:
    """DEM que se usa: el primero que exista según `preferencia_dem()` (gem15_dtm = real/dem_gem15/, dem = real/dem/), siempre ENTERO (nunca se mezclan dos),
    y si no hay ninguno real, el sintético de la maqueta (MAQUETA). None si no hay ninguno. `id` dice cuál fue: gem15_dtm | dem | maqueta."""
    for ident in preferencia_dem():
        ruta = ruta_dem_real(ident)
        if ruta is not None:
            return {"ruta": ruta, "estado": "REAL", "id": ident}
    for patron in EXTENSIONES:
        hallados = sorted(settings.sample_dir.glob(f"dem*{patron[1:]}")) if settings.sample_dir.exists() else []
        if hallados:
            return {"ruta": hallados[0], "estado": "MAQUETA", "id": "maqueta"}
    return None


def info_dem(ruta: Path) -> dict:
    """Datos del DEM para mostrar. `fuente` sale del FUENTE.json de su carpeta («sin fuente» si no lo tiene) y `experimental` de ese mismo archivo."""
    import rasterio

    from app.data.fuente import leer_fuente

    fte, _ = leer_fuente(Path(ruta).parent)
    with rasterio.open(ruta) as s:
        geografico = s.crs is not None and s.crs.is_geographic
        res = abs(s.res[1]) * 111_320 if geografico else abs(s.res[1])
        return {"archivo": Path(ruta).name, "crs": str(s.crs), "resolucion_m": round(float(res), 0), "ficticio": s.tags().get("ficticio") == "1",
                "ancho": int(s.width), "alto": int(s.height), "fuente": (fte or {}).get("fuente") or "sin fuente", "experimental": (fte or {}).get("experimental") is True}


def muestrear_dem(ruta: Path, x, y, crs_xy: str = CRS_METRICO) -> np.ndarray:
    """Elevación del DEM en puntos (x, y) dados en `crs_xy`, con INTERPOLACIÓN BILINEAL entre los 4 píxeles vecinos.
    Devuelve NaN donde el punto cae fuera del DEM o algún vecino no tiene dato (no se inventa nada)."""
    import rasterio
    from pyproj import Transformer
    from rasterio.windows import Window

    x, y = np.asarray(x, float), np.asarray(y, float)
    salida = np.full(x.shape, np.nan)
    with rasterio.open(ruta) as src:
        X, Y = Transformer.from_crs(crs_xy, src.crs, always_xy=True).transform(x, y)
        inv = ~src.transform
        X, Y = np.asarray(X, float), np.asarray(Y, float)
        col, row = inv.a * X + inv.b * Y + inv.c, inv.d * X + inv.e * Y + inv.f
        c0 = np.floor(col - 0.5).astype(int)                          # el centro del píxel (r, c) está en (c + 0.5, r + 0.5)
        r0 = np.floor(row - 0.5).astype(int)
        fx, fy = (col - 0.5) - c0, (row - 0.5) - r0
        dentro = np.isfinite(col) & np.isfinite(row) & (c0 >= 0) & (r0 >= 0) & (c0 + 1 < src.width) & (r0 + 1 < src.height)
        if not dentro.any():
            return salida
        cmin, cmax, rmin, rmax = c0[dentro].min(), c0[dentro].max() + 1, r0[dentro].min(), r0[dentro].max() + 1
        a = np.ma.filled(src.read(1, window=Window(cmin, rmin, cmax - cmin + 1, rmax - rmin + 1), masked=True).astype("float64"), np.nan)
        i, j = r0[dentro] - rmin, c0[dentro] - cmin
        wx, wy = fx[dentro], fy[dentro]
        salida[dentro] = (a[i, j] * (1 - wx) * (1 - wy) + a[i, j + 1] * wx * (1 - wy) + a[i + 1, j] * (1 - wx) * wy + a[i + 1, j + 1] * wx * wy)
    return salida


# ------------------------------------------------------------------ la línea del proyecto
def linea_del_proyecto(proyecto: dict, tramos, crs: str = CRS_METRICO):
    """Vértices (N,2) en metros del camino del proyecto, uniendo sus tramos en orden de km, y la lista de tramos con su intervalo de distancia.
    Devuelve (vertices, filas, advertencias); filas = [{tramo_id, km_ini, km_fin, s_ini, s_fin}]. Vacío si el proyecto no tiene tramos."""
    ids = planos.tramos_del_proyecto(proyecto, tramos)
    sel = tramos[tramos.tramo_id.isin(ids)].sort_values("km_ini")
    if sel.empty:
        return np.empty((0, 2)), [], []
    geoms = list(sel.to_crs(crs).geometry)
    vertices: list[tuple[float, float]] = []
    filas, avisos, acumulado = [], [], 0.0
    for (_, t), g in zip(sel.iterrows(), geoms):
        pts = [(float(px), float(py)) for px, py in g.coords]
        if vertices:
            fin = vertices[-1]
            if np.hypot(pts[0][0] - fin[0], pts[0][1] - fin[1]) > np.hypot(pts[-1][0] - fin[0], pts[-1][1] - fin[1]):
                pts.reverse()                                         # el tramo está digitalizado en sentido contrario al recorrido
            hueco = float(np.hypot(pts[0][0] - fin[0], pts[0][1] - fin[1]))
            if hueco > 1.0:
                avisos.append(f"Los tramos {filas[-1]['tramo_id']} y {t['tramo_id']} no se tocan (separados {hueco:.0f} m): el perfil los une en línea recta.")
            else:
                pts = pts[1:]                                         # el primer vértice repite el último del tramo anterior
        tramo_con_empalme = ([vertices[-1]] if vertices else []) + pts
        largo = float(LineString(tramo_con_empalme).length) if len(tramo_con_empalme) > 1 else 0.0
        vertices.extend(pts)
        filas.append({"tramo_id": t["tramo_id"], "km_ini": float(t["km_ini"]), "km_fin": float(t["km_fin"]), "s_ini": acumulado, "s_fin": acumulado + largo})
        acumulado += largo
    return np.array(vertices, float), filas, avisos


# ------------------------------------------------------------------ el perfil
def _nan(lista) -> np.ndarray:
    return np.array([np.nan if v is None else v for v in lista], float)


def _vacio(motivo: str, dem: dict | None = None) -> dict:
    return {"disponible": False, "motivo": motivo, "dem": dem, "perfil": None, "estadisticas": None, "umbrales": [], "por_tramo": [], "advertencias": [ADVERTENCIA_BASE]}


def perfil_proyecto(proyecto: dict, tramos, cfg_terreno: dict, dem: dict | None = None) -> dict:
    """Perfil del terreno del proyecto. `dem` = {"ruta", "estado"}; si es None se busca (buscar_dem). Siempre devuelve un dict serializable a JSON."""
    dem = dem or buscar_dem()
    if dem is None:
        return _vacio("No hay un DEM cargado. Pon un GeoTIFF en data/real/dem/ (ver `scripts/adquirir.py --solo copernicus_dem`).")
    try:
        info = {**info_dem(dem["ruta"]), "estado": dem["estado"]}
    except ImportError:
        return _vacio("Falta la librería «rasterio» para leer el DEM (pip install rasterio).")
    except Exception as e:                                           # archivo dañado o formato no raster
        return _vacio(f"No se pudo abrir el DEM «{Path(dem['ruta']).name}»: {e}")
    vertices, filas, avisos = linea_del_proyecto(proyecto, tramos)
    if len(vertices) == 0:
        return _vacio("El proyecto no tiene tramos en la red: no hay camino sobre el cual calcular el perfil.", info)

    m = cfg_terreno["muestreo"]
    s, xy = c.puntos_a_lo_largo(vertices, m["paso_m"])
    z_crudo = muestrear_dem(dem["ruta"], xy[:, 0], xy[:, 1])
    umbrales = cfg_terreno["umbrales"]
    r = c.perfil_de_elevaciones(s, z_crudo, ventana_m=m["ventana_suavizado_m"], umbral_pct=umbrales[0]["pendiente_pct"], umbral_ruido_m=m["umbral_ruido_desnivel_m"])
    z, pend = _nan(r["z"]), _nan(r["pendiente_pct"])
    est = r["estadisticas"]
    largo_km = est["longitud_m"] / 1000 if est["longitud_m"] else None

    sobre = []
    for u in umbrales:
        trs = c.tramos_sobre_umbral(s, pend, u["pendiente_pct"])
        km = sum(t["longitud_m"] for t in trs) / 1000
        km0 = filas[0]["km_ini"]
        for t in trs:
            t["km_ini"], t["km_fin"] = round(km0 + t["s_ini"] / 1000, 3), round(km0 + t["s_fin"] / 1000, 3)
            t["tramo_ids"] = [f["tramo_id"] for f in filas if f["s_ini"] < t["s_fin"] and f["s_fin"] > t["s_ini"]]
        sobre.append({"id": u["id"], "nombre": u["nombre"], "pendiente_pct": u["pendiente_pct"], "criterio": u["criterio"], "estado": u.get("estado"), "fuente": u.get("fuente"),
                      "referencia": u.get("referencia"), "nota": u.get("nota", ""), "km_sobre": round(km, 3), "n_tramos": len(trs),
                      "porcentaje_del_camino": None if not largo_km else round(100 * km / largo_km, 1), "tramos": trs})

    por_tramo = []
    for f in filas:
        k = (s >= f["s_ini"] - 1e-9) & (s <= f["s_fin"] + 1e-9)
        if k.sum() >= 2:
            e = c.estadisticas_perfil(s[k], z[k], pend[k], umbrales[0]["pendiente_pct"], m["umbral_ruido_desnivel_m"])
            por_tramo.append({**f, "elevacion_ini_m": e["elevacion_ini_m"], "elevacion_fin_m": e["elevacion_fin_m"], "pendiente_media_abs_pct": e["pendiente_media_abs_pct"],
                              "pendiente_max_abs_pct": e["pendiente_max_abs_pct"], "pendiente_neta_pct": e["pendiente_neta_pct"]})
        else:
            por_tramo.append({**f, "elevacion_ini_m": None, "elevacion_fin_m": None, "pendiente_media_abs_pct": None, "pendiente_max_abs_pct": None, "pendiente_neta_pct": None})

    adv = [ADVERTENCIA_BASE, *avisos]
    if info["ficticio"]:
        adv.insert(0, "DEM SINTÉTICO de la maqueta: el relieve es ficticio y no representa ningún lugar real.")
    if info["experimental"]:
        adv.insert(0, f"El DEM es EXPERIMENTAL ({info['fuente']}): modelo del terreno sin validación publicada en Honduras; su licencia y datum siguen en VERIFICAR. Lo validó la propia autora contra ICESat-2 en Lepaterique, no es un dato oficial.")
    if est["pct_sin_dato"] and est["pct_sin_dato"] > 0:
        adv.append(f"El DEM no cubre o no tiene dato en el {est['pct_sin_dato']:.0f} % del camino: esos puntos quedan «sin dato», no se rellenan.")
    if info["resolucion_m"] and info["resolucion_m"] > m["paso_m"]:
        adv.append(f"El DEM tiene píxeles de unos {info['resolucion_m']:.0f} m y se muestrea cada {m['paso_m']} m: se interpola entre píxeles, no se gana detalle que el dato no tiene.")
    pc_capa = None
    sel = tramos[tramos.tramo_id.isin([f["tramo_id"] for f in filas])]
    if "pendiente_pct" in sel and sel.pendiente_pct.notna().any():
        pc_capa = round(float((sel.pendiente_pct * sel.longitud_m).sum() / sel.longitud_m[sel.pendiente_pct.notna()].sum()), 1)
    return {"disponible": True, "motivo": None, "dem": info, "paso_m": m["paso_m"], "ventana_m": m["ventana_suavizado_m"], "umbral_ruido_m": m["umbral_ruido_desnivel_m"],
            "perfil": {"s": r["s"], "z": r["z"], "z_crudo": r["z_crudo"], "pendiente_pct": r["pendiente_pct"], "km_ini": filas[0]["km_ini"]},
            "estadisticas": est, "umbrales": sobre, "por_tramo": por_tramo, "pendiente_capa_actual_pct": pc_capa, "advertencias": adv,
            "origen": [{"nombre": "Muestreo y suavizado del perfil", "estado": m.get("estado"), "fuente": m.get("fuente")},
                       *[{"nombre": f"Umbral: {u['nombre']}", "estado": u.get("estado"), "fuente": u.get("fuente")} for u in umbrales]]}
