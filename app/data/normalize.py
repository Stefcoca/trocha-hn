"""Lectura, normalización y validación de datasets contra el esquema interno.

Un archivo "crudo" (shapefile, GeoPackage, GeoJSON, capa de GDB, CSV con lat/lon) se convierte al formato
interno: EPSG:4326, nombres de columna del esquema y valores normalizados, usando el mapeo de
config/mapeo_columnas.yaml. La misma función la usan el backend local (data/real/) y scripts/ingest.py.
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pandas as pd

EXT_GEO = (".geojson", ".json", ".gpkg", ".shp", ".gdb", ".kml", ".fgb")
EXT_TABLA = (".csv", ".xlsx")
CRS_INTERNO = "EPSG:4326"

_GEOM_COMPATIBLE = {
    "Point": {"Point", "MultiPoint"},
    "LineString": {"LineString", "MultiLineString"},
    "Polygon": {"Polygon", "MultiPolygon"},
}


class ErrorDataset(Exception):
    pass


def leer_crudo(ruta: Path, capa: str | None = None, crs_origen: str | None = None,
               col_lon: str | None = None, col_lat: str | None = None):
    """Lee cualquier formato soportado. Devuelve GeoDataFrame en EPSG:4326 o DataFrame (tablas sin geometría)."""
    ruta = Path(ruta)
    ext = ruta.suffix.lower()
    if ext in EXT_TABLA:
        df = pd.read_excel(ruta) if ext == ".xlsx" else pd.read_csv(ruta)
        if col_lon and col_lat:
            if col_lon not in df.columns or col_lat not in df.columns:
                raise ErrorDataset(f"No existen las columnas de coordenadas '{col_lon}'/'{col_lat}' en {ruta.name}")
            gdf = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df[col_lon], df[col_lat]), crs=crs_origen or CRS_INTERNO)
            return gdf.to_crs(CRS_INTERNO)
        return df
    if ext in EXT_GEO:
        gdf = gpd.read_file(ruta, layer=capa) if capa else gpd.read_file(ruta)
        if gdf.crs is None:
            if not crs_origen:
                raise ErrorDataset(
                    f"{ruta.name} no declara sistema de coordenadas (falta .prj). Indica 'crs_origen' en "
                    "config/mapeo_columnas.yaml (p. ej. EPSG:32616 para UTM 16N WGS84, EPSG:26716 para NAD27 UTM 16N).")
            gdf = gdf.set_crs(crs_origen)
        return gdf.to_crs(CRS_INTERNO)
    raise ErrorDataset(f"Formato no soportado: {ruta.name}")


def aplicar_mapeo(df, mapeo: dict | None):
    """Renombra columnas, traduce valores y fija constantes según el mapeo.

    mapeo = {columnas: {interna: original}, valores: {interna: {original: interno}}, constantes: {interna: valor}}
    """
    if not mapeo:
        return df
    df = df.copy()
    cols = mapeo.get("columnas") or {}
    faltan = [orig for orig in cols.values() if orig not in df.columns]
    if faltan:
        raise ErrorDataset(f"El mapeo pide columnas que no están en el archivo: {faltan}. Columnas disponibles: {list(df.columns)}")
    df = df.rename(columns={orig: interna for interna, orig in cols.items()})
    for interna, tabla in (mapeo.get("valores") or {}).items():
        if interna in df.columns:
            norm = {str(k).strip().lower(): v for k, v in tabla.items()}
            df[interna] = df[interna].map(lambda v: norm.get(str(v).strip().lower(), v))
    for interna, valor in (mapeo.get("constantes") or {}).items():
        df[interna] = valor
    return df


def validar(df, esquema: dict) -> list[str]:
    """Devuelve la lista de errores (vacía = válido) al comparar con el esquema interno del catálogo."""
    errores: list[str] = []
    if df is None or len(df) == 0:
        return ["El dataset está vacío"]
    geom = esquema.get("geometria")
    if geom:
        if not isinstance(df, gpd.GeoDataFrame):
            return [f"Se esperaba geometría {geom} y el archivo es una tabla sin geometría"]
        tipos = set(df.geom_type.dropna().unique())
        if not tipos <= _GEOM_COMPATIBLE[geom]:
            errores.append(f"Geometría esperada {geom}; encontrada {sorted(tipos)}")
        if df.geometry.isna().any() or df.geometry.is_empty.any():
            errores.append("Hay registros sin geometría")
        else:
            minx, miny, maxx, maxy = df.total_bounds
            if not (-180 <= minx <= 180 and -90 <= miny <= 90 and maxx <= 180 and maxy <= 90):
                errores.append("Coordenadas fuera de rango lon/lat: revisa el CRS de origen")
    for nombre, spec in (esquema.get("columnas") or {}).items():
        if nombre not in df.columns:
            if spec.get("requerido", True):
                errores.append(f"Falta la columna requerida '{nombre}' ({spec.get('descripcion', '')})")
            continue
        col = df[nombre]
        if spec.get("requerido", True) and col.isna().any():
            errores.append(f"'{nombre}' tiene {int(col.isna().sum())} valores vacíos")
        tipo = spec.get("tipo", "str")
        if tipo in ("int", "float"):
            if pd.to_numeric(col.dropna(), errors="coerce").isna().any():
                errores.append(f"'{nombre}' debe ser numérico")
        elif tipo == "fecha":
            if pd.to_datetime(col.dropna(), errors="coerce").isna().any():
                errores.append(f"'{nombre}' debe ser fecha (AAAA-MM-DD)")
        permitidos = spec.get("valores")
        if permitidos:
            malos = sorted({str(v) for v in col.dropna().unique()} - {str(v) for v in permitidos})
            if malos:
                errores.append(f"'{nombre}' tiene valores no permitidos {malos[:6]}; permitidos: {permitidos}")
        if spec.get("unico") and col.duplicated().any():
            errores.append(f"'{nombre}' debe ser único y tiene duplicados")
    return errores


def tipar(df, esquema: dict):
    """Convierte columnas numéricas/fecha al tipo del esquema (después de validar)."""
    df = df.copy()
    for nombre, spec in (esquema.get("columnas") or {}).items():
        if nombre not in df.columns:
            continue
        tipo = spec.get("tipo", "str")
        if tipo in ("int", "float"):
            df[nombre] = pd.to_numeric(df[nombre], errors="coerce")
        elif tipo == "str":
            df[nombre] = df[nombre].where(df[nombre].isna(), df[nombre].astype(str))
    return df


def normalizar(ruta: Path, esquema: dict, mapeo: dict | None = None):
    """Lee + mapea + valida. Devuelve (df, errores)."""
    mapeo = mapeo or {}
    try:
        df = leer_crudo(ruta, capa=mapeo.get("capa"), crs_origen=mapeo.get("crs_origen"),
                        col_lon=mapeo.get("col_lon"), col_lat=mapeo.get("col_lat"))
        df = aplicar_mapeo(df, mapeo)
    except ErrorDataset as e:
        return None, [str(e)]
    except Exception as e:  # archivo corrupto, driver ausente, etc.
        return None, [f"No se pudo leer {Path(ruta).name}: {e}"]
    errores = validar(df, esquema)
    return (tipar(df, esquema) if not errores else df), errores
