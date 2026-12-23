"""Normativas y trazabilidad: qué regla/umbral/peso de la app se apoya en qué documento (o es un supuesto)."""
from __future__ import annotations

from app.config import cargar_config, leer_yaml, settings

ESTADOS_VALIDOS = {"supuesto", "referenciado", "decision_usuaria"}


def normativas() -> list[dict]:
    return leer_yaml(settings.catalog_dir / "normativas.yaml")["normativas"]


def _etiqueta(nodo: dict, ruta: str) -> str:
    return str(nodo.get("nombre") or nodo.get("id") or ruta.split(".")[-1])


def _recorrer(nodo, ruta: str, out: list[dict]):
    if isinstance(nodo, dict):
        if "estado" in nodo:
            out.append({"ruta": ruta, "elemento": _etiqueta(nodo, ruta), "estado": nodo["estado"],
                        "fuente": nodo.get("fuente"), "nota": (nodo.get("nota") or "").strip()})
        for k, v in nodo.items():
            _recorrer(v, f"{ruta}.{k}" if ruta else k, out)
    elif isinstance(nodo, list):
        for i, v in enumerate(nodo):
            clave = v.get("id", i) if isinstance(v, dict) else i
            _recorrer(v, f"{ruta}[{clave}]", out)


def trazabilidad(config: dict | None = None) -> list[dict]:
    """Lista todos los bloques de config/ que declaran `estado`, con su fuente resuelta contra normativas.yaml."""
    config = config or cargar_config()
    por_id = {n["id"]: n for n in normativas()}
    out: list[dict] = []
    for archivo, contenido in config.items():
        _recorrer(contenido, archivo, out)
    for item in out:
        n = por_id.get(item["fuente"]) if item["fuente"] else None
        item["fuente_nombre"] = n["nombre"] if n else None
        item["fuente_verificacion"] = n["verificacion"] if n else None
    return out


def problemas_trazabilidad(config: dict | None = None) -> list[str]:
    """Errores de integridad: estados inválidos o fuentes que no existen en normativas.yaml."""
    ids = {n["id"] for n in normativas()}
    problemas = []
    for item in trazabilidad(config):
        if item["estado"] not in ESTADOS_VALIDOS:
            problemas.append(f"{item['ruta']}: estado inválido '{item['estado']}'")
        if item["fuente"] and item["fuente"] not in ids:
            problemas.append(f"{item['ruta']}: fuente '{item['fuente']}' no existe en normativas.yaml")
        if item["estado"] == "referenciado" and not item["fuente"]:
            problemas.append(f"{item['ruta']}: 'referenciado' exige una fuente")
    return problemas
