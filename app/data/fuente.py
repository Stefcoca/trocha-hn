"""FUENTE.json de cada dataset de real/: lectura y validación (docs/20 §5c).

«Siempre la fuente»: un dataset sin FUENTE.json se dice «sin fuente»; no se oculta ni se inventa.
Los campos mínimos (fuente, fecha_descarga, licencia) son los que ya exigía `scripts/subir_a_supabase.py`; los de la
sección 5c de docs/20 son opcionales, pero si vienen se validan. `publicable` es `false` por defecto y solo lo cambia la
autora: ningún adaptador lo pone en `true`.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

OBLIGATORIOS = ("fuente", "fecha_descarga", "licencia")
USOS = ("libre", "no_comercial")
REDISTRIBUCION = ("permitida", "con_atribucion", "ODbL_compartir_igual", "no")
NOMBRE_ARCHIVO = "FUENTE.json"
_FECHA = re.compile(r"\d{4}-\d{2}-\d{2}")


def _texto(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def validar_fuente(f: dict) -> list[str]:
    """Errores exactos de un FUENTE.json ya leído (lista vacía = válido). No corrige nada."""
    if not isinstance(f, dict):
        return ["FUENTE.json debe ser un objeto JSON"]
    errores = [f"falta «{c}»" for c in OBLIGATORIOS if not _texto(f.get(c))]
    if _texto(f.get("fecha_descarga")) and not _FECHA.fullmatch(f["fecha_descarga"]):
        errores.append(f"fecha_descarga debe ser AAAA-MM-DD, no {f['fecha_descarga']!r}")
    if "uso" in f and f["uso"] not in USOS:
        errores.append(f"uso debe ser uno de {list(USOS)}, no {f['uso']!r}")
    if "redistribucion" in f and f["redistribucion"] not in REDISTRIBUCION:
        errores.append(f"redistribucion debe ser una de {list(REDISTRIBUCION)}, no {f['redistribucion']!r}")
    for campo in ("licencia_salida", "atribucion"):
        if campo in f and not _texto(f[campo]):
            errores.append(f"{campo} debe ser un texto no vacío")
    if "publicable" in f and not isinstance(f["publicable"], bool):
        errores.append(f"publicable debe ser true o false (sin comillas), no {f['publicable']!r}")
    if "computo" in f and not isinstance(f["computo"], dict):
        errores.append("computo debe ser un objeto (EECU-h, id_ee, versión del dataset)")
    if f.get("publicable") is True and f.get("redistribucion") in (None, "no"):
        errores.append("publicable: true exige declarar una redistribucion distinta de «no»")
    return errores


def es_publicable(f: dict | None) -> bool:
    """Falso por defecto y ante cualquier duda: solo `true` booleano, con la fuente válida, cuenta como publicable."""
    return bool(f) and f.get("publicable") is True and not validar_fuente(f)


def leer_fuente(carpeta: Path) -> tuple[dict | None, list[str]]:
    """(contenido, errores). Sin archivo → (None, ["sin FUENTE.json"]); JSON roto → (None, [motivo])."""
    ruta = Path(carpeta) / NOMBRE_ARCHIVO
    if not ruta.is_file():
        return None, ["sin FUENTE.json"]
    try:
        f = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return None, [f"FUENTE.json no es un JSON válido ({e})"]
    return (f if isinstance(f, dict) else None), validar_fuente(f)
