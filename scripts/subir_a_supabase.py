#!/usr/bin/env python
"""Sube datos REALES (los que ya valida la app en data/real/) a las tablas de Supabase.

ES UN ENSAYO POR DEFECTO: sin `--ejecutar` solo muestra qué subiría y no toca la base ni usa la llave.

  python scripts/subir_a_supabase.py --listar
  python scripts/subir_a_supabase.py red_vial escuelas cauces estadisticas_tramo             # ensayo (no sube nada)
  python scripts/subir_a_supabase.py red_vial escuelas cauces estadisticas_tramo --ejecutar  # sube de verdad

Reglas de seguridad (CLAUDE.md: cargar datos a Supabase se confirma antes):
  - Antes de ejecutar de verdad, aplicar (con tu confirmación) supabase/migrations/003_cerrar_permisos.sql (permisos públicos)
    y 004_fuentes_datos.sql (tabla de fuentes). Ambas se aplicaron en el proyecto de Supabase el 2-dic-2026.
  - «Siempre la fuente»: cada dataset a subir necesita data/real/<dataset>/FUENTE.json. Sin él, no se sube (ni el ensayo pasa).
    Obligatorios: fuente, fecha_descarga (AAAA-MM-DD) y licencia («VERIFICAR» es una licencia válida: se dice, no se oculta).
    Opcionales: institucion, anio_dato, url y notas. Cada carga deja una fila en `fuentes_datos`.
  - Solo sube datasets que la app marca REAL (nunca la maqueta). Si no validan, no sube nada.
  - Si la tabla ya tiene filas, se detiene; `--reemplazar` borra las filas de ESA tabla antes de subir (nunca otras).
  - Un dataset por tabla y en orden: primero carreteras (las demás tablas la referencian).
  - La llave de servicio se lee de `.env` (SUPABASE_URL, SUPABASE_SERVICE_KEY). No se imprime ni se acepta por argumento.

Ejemplo de FUENTE.json:
  {"fuente": "OpenStreetMap vía Overpass API", "fecha_descarga": "2026-12-01", "licencia": "ODbL (VERIFICAR alcance)",
   "anio_dato": 2026, "url": "https://overpass-api.de", "notas": "34 vías con superficie declarada; 198 sin superficie quedaron fuera"}
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402
from shapely.geometry import MultiLineString, MultiPolygon  # noqa: E402

from app.config import settings  # noqa: E402
from app.data.backends import LocalBackend  # noqa: E402

LOTE = 500

# dataset interno → (tabla, columnas, geometría que espera la tabla)
TABLAS = {
    "red_vial": ("carreteras", ["carretera_id", "nombre", "superficie", "superficie_origen", "jerarquia", "clasificacion", "ancho_m", "tpda"], "LineString"),
    "comunidades": ("comunidades", ["nombre", "poblacion", "viviendas"], "Point"),
    "escuelas": ("escuelas", ["nombre", "nivel"], "Point"),
    "centros_salud": ("centros_salud", ["nombre", "tipo"], "Point"),
    "cauces": ("cauces", ["nombre", "orden"], "MultiLineString"),
    "estadisticas_tramo": ("estadisticas_tramo", ["tramo_id", "lluvia_anual_mm", "lluvia_max_24h_mm", "pendiente_pct", "pendiente_max_pct",
                                                  "bosque_pct", "perdida_bosque_pct", "agua_pct", "poblacion_buffer", "ndvi"], None),
}
ORDEN = list(TABLAS)          # red_vial va primero: las demás tablas pueden depender de ella


def _limpio(v):
    """None para vacíos (NaN/NA) y tipos de Python puros (el cliente HTTP no entiende numpy)."""
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return None
    if hasattr(v, "item"):
        v = v.item()
    return None if isinstance(v, float) and math.isnan(v) else v


def _wkt(geom, tipo: str) -> str:
    """EWKT con SRID 4326; las tablas de cauces esperan Multi* y la ingesta entrega líneas simples."""
    if tipo == "MultiLineString" and geom.geom_type == "LineString":
        geom = MultiLineString([geom])
    if tipo == "MultiPolygon" and geom.geom_type == "Polygon":
        geom = MultiPolygon([geom])
    return f"SRID=4326;{geom.wkt}"


def filas(ds_id: str, df) -> list[dict]:
    """Convierte el dataset a filas listas para insertar en su tabla."""
    _, columnas, geometria = TABLAS[ds_id]
    out = []
    for _, r in df.iterrows():
        fila = {c: _limpio(r.get(c)) for c in columnas if c in df.columns}
        if geometria:
            fila["geom"] = _wkt(r.geometry, geometria)
        out.append(fila)
    return out


OBLIGATORIOS = ("fuente", "fecha_descarga", "licencia")


def leer_fuente(origen, ds_id: str) -> tuple[dict | None, str | None]:
    """(fuente, problema). Lee data/real/<dataset>/FUENTE.json y exige lo mínimo para poder citar el dato."""
    ruta = Path(origen) / ds_id / "FUENTE.json"
    if not ruta.exists():
        return None, f"{ds_id}: sin fuente (falta {ruta.name} en su carpeta)"
    try:
        f = json.loads(ruta.read_text(encoding="utf-8"))
    except ValueError as e:
        return None, f"{ds_id}: FUENTE.json no es un JSON válido ({e})"
    faltan = [c for c in OBLIGATORIOS if not str(f.get(c) or "").strip()]
    if faltan:
        return None, f"{ds_id}: a FUENTE.json le faltan {faltan}"
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(f["fecha_descarga"])):
        return None, f"{ds_id}: fecha_descarga debe ser AAAA-MM-DD, no {f['fecha_descarga']!r}"
    return f, None


def preparar(ds_ids: list[str], backend) -> dict[str, list[dict]]:
    """Lee cada dataset desde la app y falla si alguno no es REAL (nunca se sube la maqueta)."""
    malos = [f"{d}: {backend.estado(d).estado}" for d in ds_ids if backend.estado(d).estado != "REAL"]
    if malos:
        raise ValueError("Solo se suben datasets REALES y válidos. No lo son: " + "; ".join(malos))
    res = {}
    for d in ds_ids:
        df = backend.leer(d)
        if hasattr(df, "to_crs") and df.crs is not None:
            df = df.to_crs("EPSG:4326")
        res[d] = filas(d, df)
    return res


def subir(cliente, datos: dict[str, list[dict]], fuentes: dict[str, dict], reemplazar: bool = False) -> dict[str, int]:
    """Inserta por lotes y deja la fuente de cada carga. Se detiene (sin borrar nada) si falta la fuente o la tabla de fuentes,
    o si una tabla ya tiene filas y no se pidió reemplazar."""
    sin_fuente = [d for d in datos if d not in fuentes]
    if sin_fuente:
        raise RuntimeError(f"Sin fuente para {sin_fuente}: nada se subió.")
    try:
        cliente.table("fuentes_datos").select("*", count="exact").limit(1).execute()
    except Exception as e:                           # la migración 004 no está aplicada
        raise RuntimeError(f"No existe la tabla fuentes_datos (¿falta aplicar 004_fuentes_datos.sql?). Nada se subió. Detalle: {e}") from e
    for d in datos:
        tabla = TABLAS[d][0]
        n = cliente.table(tabla).select("*", count="exact").limit(1).execute().count or 0
        if n and not reemplazar:
            raise RuntimeError(f"La tabla {tabla} ya tiene {n} filas. Nada se subió. Usa --reemplazar si quieres sustituirlas.")
    hechos = {}
    for d in ORDEN:
        if d not in datos:
            continue
        tabla, _, _ = TABLAS[d]
        if reemplazar:
            clave = "tramo_id" if d == "estadisticas_tramo" else ("carretera_id" if d == "red_vial" else "id")
            cliente.table(tabla).delete().not_.is_(clave, "null").execute()          # solo esta tabla
        for i in range(0, len(datos[d]), LOTE):
            cliente.table(tabla).insert(datos[d][i:i + LOTE]).execute()
        hechos[tabla] = len(datos[d])
        f = fuentes[d]
        cliente.table("fuentes_datos").insert({
            "dataset": d, "tabla": tabla, "fuente": f["fuente"], "institucion": f.get("institucion"), "fecha_descarga": f["fecha_descarga"],
            "anio_dato": f.get("anio_dato"), "licencia": f["licencia"], "url": f.get("url"), "notas": f.get("notas"), "registros": len(datos[d])}).execute()
    return hechos


def main(argv=None) -> int:
    for flujo in (sys.stdout, sys.stderr):      # en Windows la consola es cp1252 y la flecha «→» la rompe
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("datasets", nargs="*", help=f"datasets a subir: {', '.join(ORDEN)}")
    ap.add_argument("--listar", action="store_true", help="muestra qué datasets sabe subir y a qué tabla")
    ap.add_argument("--origen", default=str(settings.real_dir), help="carpeta con los datos reales (por defecto data/real)")
    ap.add_argument("--ejecutar", action="store_true", help="sube de verdad; sin esto es solo un ensayo")
    ap.add_argument("--reemplazar", action="store_true", help="borra las filas de las tablas elegidas antes de subir")
    a = ap.parse_args(argv)

    if a.listar:
        for d in ORDEN:
            print(f"- {d:20} → tabla {TABLAS[d][0]}")
        return 0
    if not a.datasets:
        print("✗ Indica qué datasets subir (usa --listar).")
        return 1
    desconocidos = [d for d in a.datasets if d not in TABLAS]
    if desconocidos:
        print(f"✗ No sé subir: {desconocidos}. Disponibles: {ORDEN}")
        return 1
    try:
        datos = preparar([d for d in ORDEN if d in a.datasets], LocalBackend(real_dir=a.origen))
    except ValueError as e:
        print(f"✗ {e}")
        return 2

    fuentes, problemas = {}, []
    for d in datos:
        f, problema = leer_fuente(a.origen, d)
        if problema:
            problemas.append(problema)
        else:
            fuentes[d] = f

    print(("SUBIDA REAL" if a.ejecutar else "ENSAYO (no se sube nada)") + f" · origen: {a.origen}")
    for d, f in datos.items():
        cita = f"{fuentes[d]['fuente']} · {fuentes[d]['fecha_descarga']} · {fuentes[d]['licencia']}" if d in fuentes else "SIN FUENTE"
        print(f"  {d:20} → {TABLAS[d][0]:20} {len(f):6} filas   [{cita}]")
        if f:
            print(f"      ejemplo: {str({k: v for k, v in f[0].items() if k != 'geom'})[:100]}")
    if problemas:
        print("✗ No se puede subir sin fuente (regla «siempre la fuente»):\n  - " + "\n  - ".join(problemas))
        return 5
    if not a.ejecutar:
        print("Para subir de verdad: agrega --ejecutar (antes, aplicar 003 y 004 con tu confirmación).")
        return 0

    if not settings.supabase_url or not settings.supabase_service_key:
        print("✗ Faltan SUPABASE_URL y SUPABASE_SERVICE_KEY en .env (la llave solo vive ahí).")
        return 3
    from supabase import create_client       # dependencia opcional

    try:
        hechos = subir(create_client(settings.supabase_url, settings.supabase_service_key), datos, fuentes, a.reemplazar)
    except RuntimeError as e:
        print(f"✗ {e}")
        return 4
    print("✓ Subido: " + ", ".join(f"{t}: {n}" for t, n in hechos.items()) + "  (y su fuente en fuentes_datos)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
