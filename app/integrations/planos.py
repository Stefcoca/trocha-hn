"""PUNTO DE INTEGRACIÓN con el sistema externo de generación automática de planos.

Este módulo NO conoce ese sistema (no se inventó su API). Solo define un "paquete de diseño": un JSON
autocontenido con lo que esta plataforma sabe de un proyecto y que un generador de planos necesitaría
como entrada. Cuando se conozca el formato real que espera el otro sistema, se adapta `paquete_diseno`
(o se escribe un traductor) sin tocar el resto de la app. Contrato descrito en docs/01_ARQUITECTURA.md.
"""
from __future__ import annotations

VERSION_CONTRATO = "0.1-borrador"


def tramos_del_proyecto(proyecto: dict, tramos) -> list[str]:
    """IDs de tramos cuya mitad o más queda dentro del rango km del proyecto (referencia lineal)."""
    t = tramos[tramos["carretera_id"] == proyecto["carretera_id"]]
    tras = t["km_fin"].clip(upper=proyecto["km_fin"]) - t["km_ini"].clip(lower=proyecto["km_ini"])
    return list(t[tras >= 0.5 * (t["km_fin"] - t["km_ini"])]["tramo_id"])


def paquete_diseno(proyecto: dict, resultado) -> dict:
    T = resultado.tramos
    ids = tramos_del_proyecto(proyecto, T)
    sel = T[T["tramo_id"].isin(ids)].sort_values("km_ini")
    tramos = []
    for t in sel.itertuples():
        det = resultado.detalle[t.tramo_id]
        tramos.append({
            "tramo_id": t.tramo_id, "km_ini": t.km_ini, "km_fin": t.km_fin, "longitud_m": t.longitud_m,
            "superficie": t.superficie, "ancho_calzada_m": t.ancho_m,
            "eje": {"type": "LineString", "crs": "EPSG:4326", "coordinates": [list(c) for c in t.geometry.coords]},
            "condicion": {"indice": t.indice_condicion, "categoria": t.categoria_condicion},
            "tratamiento": det["recomendacion"]["principal"]["tratamiento"] if det["recomendacion"]["principal"] else None,
            "partidas": det["costo"]["partidas"],
            "drenaje": {"cruces_cauce": int(t.cruces_cauce), "alcantarillas_requeridas":
                        sum(p["cantidad"] for p in det["costo"]["partidas"] if p["tratamiento"] == "alcantarilla")},
            "terreno": {"pendiente_media_pct": t.pendiente_pct, "amenaza_deslizamiento": t.amenaza_deslizamiento,
                        "amenaza_inundacion": t.amenaza_inundacion},
            "ambiental": {"nivel": det["ambiental"]["nivel"], "alertas": [a["id"] for a in det["ambiental"]["alertas"]],
                          "sin_evaluar": det["ambiental"]["sin_evaluar"]},
        })
    return {
        "contrato": {"nombre": "paquete_diseno", "version": VERSION_CONTRATO,
                     "nota": "Formato propuesto por esta plataforma; pendiente de acordar con el sistema de planos."},
        "proyecto": {k: proyecto.get(k) for k in ("id", "nombre", "carretera_id", "km_ini", "km_fin", "tratamiento")},
        "carretera": None if sel.empty else {"carretera_id": sel.iloc[0]["carretera_id"], "nombre": sel.iloc[0]["nombre"],
                                             "clasificacion": sel.iloc[0].get("clasificacion"), "tpda": sel.iloc[0].get("tpda")},
        "normativas_de_referencia": ["sieca_diseno_geometrico", "sieca_especificaciones", "sieca_hidrologia", "hn_manual_carreteras"],
        "datos_de_maqueta": any(e.estado != "REAL" for k, e in resultado.estados.items() if k not in ("estadisticas_tramo", "cobertura_via")),
        "tramos": tramos,
    }
