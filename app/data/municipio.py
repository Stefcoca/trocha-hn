"""Identidad y parámetros del municipio en uso: `municipio.yaml` (docs/20 §4).

`app.config.cargar_config()` solo toma de ese archivo lo que pisa a `config/general.yaml` (hoy `red`). Lo que describe al lugar
(id, nombre, código COD-AB, relación OSM, punto focal, parámetros por fuente) se lee aquí. El archivo sigue siendo opcional.
Todo parámetro de `fuentes.<fuente>` declara `estado` y `fuente`, como en config/ (regla 2 de CLAUDE.md; nunca «verificado»).
"""
from __future__ import annotations

import re

from app.config import CLAVES_IDENTIDAD_MUNICIPIO, leer_yaml, settings

ESTADOS_VALIDOS = ("supuesto", "referenciado", "decision_usuaria")
_COD_AB = re.compile(r"\d{4}")
_PREFIJO = re.compile(r"[A-Z]{3}")      # prefijo de los códigos de carretera (LEP-###); D2: lo declara el municipio, no se deduce del nombre


def leer_municipio() -> dict:
    """Solo las claves de identidad de municipio.yaml; {} si el archivo no existe."""
    ruta = settings.municipio_yaml
    if not ruta.is_file():
        return {}
    crudo = leer_yaml(ruta)
    return {k: v for k, v in crudo.items() if k in CLAVES_IDENTIDAD_MUNICIPIO}


def validar_municipio(d: dict, municipio: str | None = None) -> list[str]:
    """Errores exactos de la identidad de un municipio (lista vacía = válida). No corrige nada."""
    municipio = settings.municipio if municipio is None else municipio
    errores: list[str] = []
    if not d:
        return errores
    if "id" in d and municipio and d["id"] != municipio:
        errores.append(f"id {d['id']!r} no coincide con MUNICIPIO={municipio!r}")
    if "nombre" in d and not (isinstance(d["nombre"], str) and d["nombre"].strip()):
        errores.append("nombre debe ser un texto no vacío")
    cod = d.get("codigo_cod_ab")
    if "codigo_cod_ab" in d and not (isinstance(cod, str) and _COD_AB.fullmatch(cod)):
        errores.append(f"codigo_cod_ab debe ser un texto de 4 dígitos entre comillas (p. ej. \"0809\"), no {cod!r}")
    pre = d.get("prefijo_codigos")
    if "prefijo_codigos" in d and not (isinstance(pre, str) and _PREFIJO.fullmatch(pre)):
        errores.append(f"prefijo_codigos debe ser un texto de 3 letras mayúsculas (p. ej. \"LEP\"), no {pre!r}")
    rel = d.get("osm_relacion")
    if "osm_relacion" in d and not (isinstance(rel, int) and not isinstance(rel, bool) and rel > 0):
        errores.append(f"osm_relacion debe ser un entero positivo, no {rel!r}")
    pf = d.get("punto_focal")
    if "punto_focal" in d and not (isinstance(pf, dict) and isinstance(pf.get("tramo"), str) and pf["tramo"].strip()):
        errores.append("punto_focal debe llevar «tramo» con el id del tramo")
    fuentes = d.get("fuentes")
    if "fuentes" in d:
        if not isinstance(fuentes, dict):
            errores.append("fuentes debe ser un objeto con un bloque por fuente")
        else:
            for nombre, bloque in fuentes.items():
                if not isinstance(bloque, dict):
                    errores.append(f"fuentes.{nombre} debe ser un objeto")
                    continue
                if "estado" in bloque or "fuente" in bloque:      # forma simple: un solo estado y fuente para todo el bloque
                    errores += _validar_estado_fuente(bloque, f"fuentes.{nombre}")
                    continue
                for param, spec in bloque.items():                # forma por parámetro: cada uno con su valor, estado y fuente
                    ruta = f"fuentes.{nombre}.{param}"
                    if not isinstance(spec, dict) or "valor" not in spec:
                        errores.append(f"{ruta}: debe ser {{valor: ..., estado: ..., fuente: ...}}")
                        continue
                    errores += _validar_estado_fuente(spec, ruta)
    return errores


def _validar_estado_fuente(d: dict, ruta: str) -> list[str]:
    errores = []
    if d.get("estado") not in ESTADOS_VALIDOS:
        errores.append(f"{ruta}: estado debe ser uno de {list(ESTADOS_VALIDOS)} (nunca «verificado»), no {d.get('estado')!r}")
    if not (isinstance(d.get("fuente"), str) and d["fuente"].strip()):
        errores.append(f"{ruta}: falta «fuente» (diga «sin fuente» si no la hay)")
    return errores
