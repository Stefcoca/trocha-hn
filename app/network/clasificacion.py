"""Clasificación legal de la red (Ley de Vías de Comunicación Terrestre, vía Tomo 3 del Manual de Carreteras).

Compara la categoría DECLARADA de cada carretera con la que correspondería a su TPDA según los rangos del manual y
levanta una alerta si no coinciden. Es una revisión de consistencia, no una reclasificación: el manual habla de tránsito
proyectado a 10 años y los datos traen TPDA actual.
"""
from __future__ import annotations

import unicodedata

import pandas as pd


def _norm(valor) -> str | None:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    s = unicodedata.normalize("NFKD", str(valor)).encode("ascii", "ignore").decode().strip().lower()
    return s or None


def categoria_declarada(valor, cfg: dict) -> str | None:
    """Convierte el texto de la red ("Vecinal", "Troncal"...) a un id de categoría; None si no se reconoce."""
    return cfg["alias"]["mapa"].get(_norm(valor))


def categoria_por_tpda(tpda, cfg: dict) -> str | None:
    """Categoría que corresponde a un TPDA según los rangos del manual (límite inferior incluido)."""
    if tpda is None or pd.isna(tpda) or tpda < 0:
        return None
    for c in cfg["rangos_tpd"]["categorias"]:
        if tpda >= c["tpd_min"] and (c["tpd_max"] is None or tpda < c["tpd_max"]):
            return c["id"]
    return None


def evaluar(tramos: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, list[str]]:
    """Devuelve columnas por tramo y la lista de avisos (uno por carretera, no por tramo).

    Columnas: categoria_vial (la declarada si se reconoce; si no, la derivada del TPDA), categoria_vial_tpda y
    categoria_vial_coincide (True / False / None si falta algún dato).
    """
    nombres = {c["id"]: c["nombre"] for c in cfg["rangos_tpd"]["categorias"]}
    decl = tramos["clasificacion"].map(lambda v: categoria_declarada(v, cfg)) if "clasificacion" in tramos else pd.Series(None, index=tramos.index)
    deriv = tramos["tpda"].map(lambda v: categoria_por_tpda(v, cfg))
    out = pd.DataFrame(index=tramos.index)
    out["categoria_vial"] = decl.where(decl.notna(), deriv)
    out["categoria_vial_tpda"] = deriv
    out["categoria_vial_coincide"] = [None if (a is None or pd.isna(a) or b is None or pd.isna(b)) else bool(a == b) for a, b in zip(decl, deriv)]

    avisos: list[str] = []
    vistos: set[str] = set()
    for t in tramos.itertuples():
        cid = getattr(t, "carretera_id", None)
        if cid in vistos:
            continue
        vistos.add(cid)
        d, v = decl.at[t.Index], deriv.at[t.Index]
        crudo = getattr(t, "clasificacion", None)
        if _norm(crudo) is not None and (d is None or pd.isna(d)):
            avisos.append(f"{cid}: clasificación '{crudo}' no reconocida; se usó la derivada del TPDA (revisar config/clasificacion_vial.yaml, alias)")
        elif d is not None and not pd.isna(d) and v is not None and not pd.isna(v) and d != v:
            avisos.append(f"{cid}: declarada '{nombres[d]}' pero su TPDA ({t.tpda:g} veh/día) corresponde a '{nombres[v]}' "
                          f"según el Tomo 3 (el manual usa tránsito proyectado a 10 años); revisar")
    return out, avisos
