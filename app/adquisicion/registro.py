"""Registro de carreteras: qué vía de OSM corresponde a cada código `LEP-###` (D2, docs/20).

Los códigos los asigna el proyecto, no OSM; de ellos dependen proyectos, el punto focal y las estadísticas por tramo. Por eso viven en un archivo
propio (`registro_carreteras.csv`, junto a municipio.yaml) y volver a descargar NUNCA renumera: una vía registrada conserva su código, una vía
nueva recibe el siguiente número libre. El archivo no se puede regenerar desde la descarga: se respalda.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import pandas as pd

COLUMNAS = ["carretera_id", "osm", "superficie", "jerarquia", "superficie_origen"]


def leer(ruta: Path) -> pd.DataFrame | None:
    """None si el registro no existe. Error claro si existe y no sirve (no se adivina)."""
    ruta = Path(ruta)
    if not ruta.is_file():
        return None
    df = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    faltan = [c for c in ("carretera_id", "osm") if c not in df.columns]
    if faltan:
        raise ValueError(f"{ruta.name}: faltan las columnas {faltan}")
    if df["carretera_id"].duplicated().any() or df["osm"].duplicated().any():
        raise ValueError(f"{ruta.name}: hay códigos o vías de OSM repetidos")
    return df


def siguiente_numero(df: pd.DataFrame | None, prefijo: str) -> int:
    """Primer número libre después del mayor ya usado con ese prefijo (los huecos no se reutilizan)."""
    if df is None or df.empty:
        return 1
    patron = re.compile(rf"{re.escape(prefijo)}-(\d+)")
    usados = [int(m.group(1)) for c in df["carretera_id"] if (m := patron.fullmatch(c))]
    return max(usados, default=0) + 1


def escribir(ruta: Path, df: pd.DataFrame) -> None:
    """Atómico: queda el registro nuevo completo o el anterior."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(ruta.name + ".tmp")
    df[COLUMNAS].sort_values("carretera_id").to_csv(tmp, index=False)
    os.replace(tmp, ruta)
