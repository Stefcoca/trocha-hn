"""Costos: cantidades y costo por tramo a partir del tratamiento recomendado, y B/C simplificada."""
from __future__ import annotations

import pandas as pd


def catalogo_tratamientos(cfg_trat: dict) -> dict[str, dict]:
    return {t["id"]: t for t in cfg_trat["tratamientos"]}


def _cantidad(trat: dict, item: dict, longitud_m: float, ancho_m: float, atributos: dict) -> float:
    unidad = trat["unidad"]
    if unidad == "km":
        return longitud_m / 1000
    if unidad == "m2":
        disp = item.get("disparador")
        ext = disp["extension_pct"] / 100 if disp else 1.0
        return longitud_m * ancho_m * ext
    if unidad == "unidad":
        regla_cant = item.get("cantidad") or ""
        if isinstance(regla_cant, str) and regla_cant.startswith("atributo:"):
            v = atributos.get(regla_cant.split(":", 1)[1])
            return float(v) if v is not None and not pd.isna(v) else 0.0
        return 1.0
    raise ValueError(f"Unidad desconocida: {unidad}")


def costo_tramo(recomendacion: dict, longitud_m: float, ancho_m: float, atributos: dict, cfg_trat: dict) -> dict:
    """Devuelve {partidas: [{tratamiento, nombre, unidad, cantidad, costo_unitario, costo, regla}], total, tipo_obra}."""
    cat = catalogo_tratamientos(cfg_trat)
    partidas = []
    items = ([recomendacion["principal"]] if recomendacion.get("principal") else []) + recomendacion.get("complementarios", [])
    for item in items:
        trat = cat[item["tratamiento"]]
        cant = _cantidad(trat, item, longitud_m, ancho_m, atributos)
        partidas.append({"tratamiento": trat["id"], "nombre": trat["nombre"], "unidad": trat["unidad"],
                         "cantidad": round(cant, 3), "costo_unitario": trat["costo_unitario"],
                         "costo": round(cant * trat["costo_unitario"], 2), "regla": item["regla"],
                         "estado_costo": trat.get("estado", "supuesto"), "fuente_costo": trat.get("fuente")})
    principal = recomendacion.get("principal")
    return {"partidas": partidas, "total": round(sum(p["costo"] for p in partidas), 2),
            "tipo_obra": cat[principal["tratamiento"]]["tipo_obra"] if principal else None}


def valor_presente_anualidad(tasa: float, anios: int) -> float:
    return anios if tasa == 0 else (1 - (1 + tasa) ** -anios) / tasa


def beneficio_costo(tpda: float, longitud_km: float, superficie: str, cat_antes: str, tipo_obra: str | None,
                    costo: float, cfg_eco: dict) -> float | None:
    """B/C simplificada por ahorro de costo de operación vehicular. None si no aplica."""
    if not costo or tipo_obra is None or tpda is None or pd.isna(tpda):
        return None
    cov = cfg_eco["costo_operacion_vehicular_hnl_por_veh_km"][superficie]
    orden = ["muy_malo", "malo", "regular", "bueno"]
    despues = cfg_eco["condicion_despues"][tipo_obra]
    if cat_antes in orden and orden.index(despues) < orden.index(cat_antes):
        despues = cat_antes  # una obra no empeora la condición
    ahorro = max(0.0, cov.get(cat_antes, cov["sin_dato"]) - cov[despues])
    anual = tpda * 365 * longitud_km * ahorro
    vp = anual * valor_presente_anualidad(cfg_eco["tasa_descuento"], cfg_eco["horizonte_anios"])
    return round(vp / costo, 2)
