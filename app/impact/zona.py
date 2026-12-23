"""Análisis de la zona: cobertura de servicios (escuelas, salud, farmacias, mercados...) por comunidad.

Se apoya en lo que el pipeline ya escribió: para cada comunidad, el tiempo por la red desde su tramo hasta el tramo más cercano
que tiene cada servicio (columnas `tiempo_<id>_min`). Aquí solo se compara con el umbral de `config/servicios_zona.yaml` y se resume.
Nada se inventa: una comunidad sin tramo asignado queda «sin acceso por la red» y un servicio sin puntos cargados se dice «sin datos».
"""
from __future__ import annotations

import geopandas as gpd
import pandas as pd


def puntos_del_servicio(gdf: gpd.GeoDataFrame, svc: dict) -> gpd.GeoDataFrame:
    """Los puntos del dataset que corresponden al servicio (si el dataset mezcla tipos, solo el `tipo` pedido)."""
    if svc.get("tipo") is None:
        return gdf
    if "tipo" not in gdf.columns:
        return gdf.iloc[0:0]
    return gdf[gdf["tipo"].astype(str).str.lower() == str(svc["tipo"]).lower()]


def _estado(tiempo, umbral: float, en_area: bool) -> str:
    if not en_area or pd.isna(tiempo):
        return "sin_acceso"                      # fuera del área de influencia, o la red no llega a ningún punto de este servicio
    return "cubierta" if tiempo <= umbral else "lejos"


def analizar(comunidades: pd.DataFrame, servicios: list[dict], n_puntos: dict[str, int], estado_datos: dict[str, str]) -> dict:
    """Cobertura por servicio y por comunidad.

    comunidades: nombre, poblacion, tramo_id, en_area_influencia y `tiempo_<id>_min` por servicio.
    n_puntos: nº de puntos cargados por servicio (0 = sin datos). estado_datos: «MAQUETA» o «REAL» del dataset de cada servicio.
    """
    c = comunidades.reset_index(drop=True)
    en_area = c["en_area_influencia"].astype(bool)
    poblacion_total = float(c["poblacion"].sum())
    filas = [{"nombre": r.nombre, "poblacion": int(r.poblacion), "tramo_id": None if pd.isna(r.tramo_id) else r.tramo_id,
              "en_area_influencia": bool(r.en_area_influencia), "tiempos": {}, "estados": {}} for r in c.itertuples()]
    por_servicio = []
    for svc in servicios:
        sid, umbral = svc["id"], float(svc["umbral_tiempo_min"])
        n = int(n_puntos.get(sid, 0))
        col = f"tiempo_{sid}_min"
        base = {"id": sid, "nombre": svc["nombre"], "dataset": svc["dataset"], "tipo": svc.get("tipo"), "umbral_tiempo_min": umbral,
                "n_puntos": n, "estado": svc["estado"], "fuente": svc.get("fuente"), "nota": str(svc.get("nota", "")).strip(),
                "estado_datos": estado_datos.get(svc["dataset"])}
        if n == 0 or col not in c.columns:
            por_servicio.append({**base, "disponible": False})
            continue
        estados = [_estado(t, umbral, a) for t, a in zip(c[col], en_area)]
        for fila, t, a, e in zip(filas, c[col], en_area, estados):
            fila["tiempos"][sid] = None if (pd.isna(t) or not a) else round(float(t), 1)
            fila["estados"][sid] = e
        cubierta = pd.Series([e == "cubierta" for e in estados], index=c.index)
        pob_cub = float(c.loc[cubierta, "poblacion"].sum())
        con_t = c[col].notna() & en_area
        medio = None if not con_t.any() else round(float((c.loc[con_t, col] * c.loc[con_t, "poblacion"]).sum() / c.loc[con_t, "poblacion"].sum()), 1)
        sin_cubrir = sorted(({"nombre": f["nombre"], "poblacion": f["poblacion"], "tiempo_min": f["tiempos"][sid], "estado": f["estados"][sid]}
                             for f in filas if f["estados"][sid] != "cubierta"), key=lambda x: -x["poblacion"])
        por_servicio.append({**base, "disponible": True, "comunidades_cubiertas": int(cubierta.sum()), "comunidades_total": len(c),
                             "poblacion_cubierta": int(pob_cub), "poblacion_total": int(poblacion_total),
                             "pct_poblacion_cubierta": None if poblacion_total == 0 else round(100 * pob_cub / poblacion_total, 1),
                             "tiempo_medio_ponderado_min": medio, "sin_cubrir": sin_cubrir})
    medidos = [s["id"] for s in por_servicio if s["disponible"]]
    for fila in filas:
        fila["brechas"] = [s for s in medidos if fila["estados"][s] != "cubierta"]
    filas.sort(key=lambda f: (-len(f["brechas"]), -f["poblacion"]))
    todo_cubierto = [f for f in filas if medidos and not f["brechas"]]
    return {"servicios": por_servicio, "comunidades": filas,
            "resumen": {"comunidades": len(filas), "poblacion": int(poblacion_total), "servicios_medidos": len(medidos),
                        "servicios_sin_datos": [s["id"] for s in por_servicio if not s["disponible"]],
                        "comunidades_con_todo_cubierto": len(todo_cubierto), "poblacion_con_todo_cubierto": int(sum(f["poblacion"] for f in todo_cubierto)),
                        "comunidades_con_brechas": len([f for f in filas if f["brechas"]]),
                        "brechas_totales": int(sum(len(f["brechas"]) for f in filas))}}
