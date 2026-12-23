"""Discrepancia de pendiente por tramo entre dos modelos de elevación (GEM-15 DTM y Copernicus GLO-30) → «revisar en campo».

Para cada tramo se muestrea su eje cada `paso_m`, se mide la pendiente en ventanas de `ventana_m` con cada modelo y la discrepancia del tramo es la media de
|pendiente B − pendiente A| en puntos porcentuales (pp). Si pasa `tolerancia_pp` el tramo queda «revisar_en_campo».
Un tramo más corto que `largo_minimo_m` se mide pero no se marca (`muy_corto`): con tan pocos píxeles la diferencia es ruido, no una pendiente distinta.

Reglas que cumple:
  * Los parámetros (config/terreno.yaml → discrepancia) son SUPUESTOS declarados; no hay verdad de campo.
  * La marca NO dice cuál modelo acierta: dice que no coinciden. Lo resuelve una nivelación o el GPS en el sitio.
  * Donde un modelo no cubre todo el eje del tramo (o falta alguno de los dos) el tramo queda «sin dato»: no se mide a medias ni se inventa.
  * Nunca se mezclan los dos modelos en un mismo valor: se comparan, no se combinan.
"""
from __future__ import annotations

import numpy as np

from app.terrain import perfil as p

MOTIVO_SIN_UN_MODELO = ("Para comparar hacen falta los dos modelos de elevación: Copernicus GLO-30 en data/real/dem/ y el DTM de GEM-15 en data/real/dem_gem15/ "
                        "(`scripts/adquirir.py --solo copernicus_dem` y `--solo gem15_dem`).")
EXPLICACION = ("«Revisar en campo» no dice cuál de los dos modelos acierta: dice que sus pendientes sobre el tramo no coinciden más de lo tolerado. "
               "La pendiente real la da una nivelación o el GPS en el sitio.")


def _lineas(tramos) -> tuple[list[str], list]:
    """(ids, geometrías LineString en UTM) de los tramos; un MultiLineString se une si se puede, y si no, el tramo no se mide (None)."""
    from shapely.ops import linemerge

    t = tramos.to_crs(p.CRS_METRICO)
    ids, geoms = [], []
    for tid, g in zip(t.tramo_id, t.geometry):
        if g is not None and g.geom_type == "MultiLineString":
            g = linemerge(g)
        ids.append(str(tid))
        geoms.append(g if g is not None and g.geom_type == "LineString" and g.length > 0 else None)
    return ids, geoms


def pendientes_por_ventana(z: np.ndarray, paso: float, ventana_pasos: int) -> np.ndarray:
    """Pendiente (%) entre puntos separados `ventana_pasos` pasos: (z[i+v] − z[i]) / (v·paso)·100."""
    return (z[ventana_pasos:] - z[:-ventana_pasos]) / (ventana_pasos * paso) * 100


def comparar_tramos(tramos, ruta_a, ruta_b, cfg: dict) -> list[dict]:
    """Una fila por tramo con la discrepancia entre el modelo A (`ruta_a`) y el B (`ruta_b`). `cfg` = config/terreno.yaml → discrepancia.
    Campos: tramo_id, longitud_m, medido, muy_corto, pend_a_pct, pend_b_pct, discrep_pp, discrep_max_pp, revisar_en_campo (None si no se pudo medir o es muy corto), motivo."""
    paso, ventana, tol, minimo = float(cfg["paso_m"]), float(cfg["ventana_m"]), float(cfg["tolerancia_pp"]), float(cfg["largo_minimo_m"])
    ids, geoms = _lineas(tramos)
    puntos, x, y = [], [], []
    for k, g in enumerate(geoms):
        if g is None:
            continue
        n = max(int(round(g.length / paso)), 1)
        for j in range(n + 1):
            q = g.interpolate(j / n, normalized=True)
            puntos.append((k, g.length / n))
            x.append(q.x)
            y.append(q.y)
    k_pto = np.array([k for k, _ in puntos], int)
    za = p.muestrear_dem(ruta_a, x, y) if x else np.empty(0)
    zb = p.muestrear_dem(ruta_b, x, y) if x else np.empty(0)

    filas = []
    for k, (tid, g) in enumerate(zip(ids, geoms)):
        fila = {"tramo_id": tid, "longitud_m": None if g is None else round(g.length), "medido": False, "muy_corto": False, "pend_a_pct": None, "pend_b_pct": None, "discrep_pp": None,
                "discrep_max_pp": None, "revisar_en_campo": None, "motivo": None}
        if g is None:
            fila["motivo"] = "El tramo no tiene un eje de línea que se pueda medir."
        else:
            m = k_pto == k
            a, b, step = za[m], zb[m], puntos[int(np.argmax(m))][1]
            v = int(min(max(round(ventana / step), 1), len(a) - 1))
            if not (np.isfinite(a).all() and np.isfinite(b).all()):
                fila["motivo"] = "Un modelo no cubre todo el eje del tramo (o tiene huecos): no se mide a medias."
            else:
                ga, gb = pendientes_por_ventana(a, step, v), pendientes_por_ventana(b, step, v)
                d = np.abs(gb - ga)
                fila.update(medido=True, pend_a_pct=float(np.mean(np.abs(ga))), pend_b_pct=float(np.mean(np.abs(gb))), discrep_pp=float(np.mean(d)), discrep_max_pp=float(np.max(d)))
                if g.length < minimo:
                    fila["muy_corto"] = True
                    fila["motivo"] = f"Tramo muy corto (menos de {minimo:.0f} m): se mide, pero con tan pocos píxeles la diferencia es ruido del modelo y no se marca."
                else:
                    fila["revisar_en_campo"] = bool(fila["discrep_pp"] > tol)
        filas.append(fila)
    return filas


def discrepancia_de_la_red(tramos, cfg_terreno: dict) -> dict:
    """Compara GEM-15 DTM (B) con GLO-30 (A) en todos los tramos. Siempre devuelve un dict serializable; si falta uno de los dos modelos lo dice, no inventa."""
    cfg = cfg_terreno["discrepancia"]
    base = {"disponible": False, "motivo": None, "parametros": {k: cfg[k] for k in ("tolerancia_pp", "paso_m", "ventana_m", "largo_minimo_m")},
            "origen": {"nombre": "Discrepancia de pendiente entre modelos", "estado": cfg.get("estado"), "fuente": cfg.get("fuente")}, "explicacion": EXPLICACION,
            "resumen": None, "tramos": []}
    ra, rb = p.ruta_dem_real("dem"), p.ruta_dem_real("gem15_dtm")
    if ra is None or rb is None:
        return {**base, "motivo": MOTIVO_SIN_UN_MODELO}
    filas = comparar_tramos(tramos, ra, rb, cfg)
    med = [f for f in filas if f["medido"]]
    d = np.array([f["discrep_pp"] for f in med], float)
    q = np.quantile(d, [.5, .9]) if len(d) else [None, None]
    resumen = {"total_tramos": len(filas), "medidos": len(med), "sin_dato": len(filas) - len(med), "muy_cortos": sum(f["muy_corto"] for f in med),
               "revisar_en_campo": int(sum(bool(f["revisar_en_campo"]) for f in med)),
               "discrep_mediana_pp": None if not len(d) else round(float(q[0]), 2), "discrep_p90_pp": None if not len(d) else round(float(q[1]), 2)}
    orden = sorted(filas, key=lambda f: (f["discrep_pp"] is None, -(f["discrep_pp"] or 0)))
    return {**base, "disponible": True, "modelo_a": {**p.info_dem(ra), "id": "dem"}, "modelo_b": {**p.info_dem(rb), "id": "gem15_dtm"}, "resumen": resumen, "tramos": orden}
