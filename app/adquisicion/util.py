"""Piezas comunes de los adaptadores: lectura tolerante de GeoJSON, escritura atómica de JSON y polígono del municipio."""
from __future__ import annotations

import json
import os
from pathlib import Path

import geopandas as gpd

from app.adquisicion.base import ErrorAdquisicion, Municipio


def leer_geojson(ruta: Path, columnas: tuple[str, ...] = ()) -> gpd.GeoDataFrame:
    """GeoJSON → GeoDataFrame en 4326; si no hay elementos o falta alguna de `columnas`, la crea vacía en vez de romper."""
    feats = json.loads(Path(ruta).read_text(encoding="utf-8")).get("features", [])
    gdf = gpd.GeoDataFrame.from_features(feats, crs=4326) if feats else gpd.GeoDataFrame({"geometry": []}, geometry="geometry", crs=4326)
    for c in columnas:
        if c not in gdf.columns:
            gdf[c] = None
    return gdf


def escribir_json(ruta: Path, objeto) -> None:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(ruta.name + ".tmp")
    tmp.write_text(json.dumps(objeto, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, ruta)


def poligono_municipio(m: Municipio):
    """Polígono oficial del municipio (COD-AB, D6) desde compartida/. Recortar siempre por este polígono y nunca por un rectángulo (lección de las escuelas)."""
    ruta = m.compartida_dir / "limites_admin_hn" / "limites_admin.geojson"
    if not ruta.is_file():
        raise ErrorAdquisicion(f"Falta {ruta}: corra primero `python scripts/adquirir.py --solo cod_ab_limites` (el recorte usa el polígono oficial del municipio).")
    if not m.codigo_cod_ab:
        raise ErrorAdquisicion("Falta codigo_cod_ab en municipio.yaml: sin él no se sabe qué polígono usar para recortar.")
    lim = gpd.read_file(ruta)
    fila = lim[lim["codigo"] == m.codigo_cod_ab]
    if fila.empty:
        raise ErrorAdquisicion(f"El código {m.codigo_cod_ab} no está en los límites de {ruta.name}.")
    return fila.geometry.iloc[0]
