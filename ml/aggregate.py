"""De detecciones por imagen a daños por TRAMO, en el formato de inspecciones.csv / danos.csv de la app.

Lógica (toda configurable en ml/classes.yaml → agregacion; son SUPUESTOS a calibrar contra campo):
  1. Cada imagen se asigna al tramo más cercano (si está a menos de distancia_max_a_via_m).
  2. Por tramo y clase:  extensión_% = 100 × imágenes con ≥1 detección / imágenes del tramo.
  3. Severidad según el área relativa media de la caja más grande de esa clase en cada imagen.
Un tramo con menos de `frames_minimos_por_tramo` imágenes no genera inspección (cobertura insuficiente).
"""
from __future__ import annotations

from datetime import date

import geopandas as gpd
import pandas as pd

from app.network.segmentation import localizar_en_red


def severidad_por_area(area_media: float, cfg: dict) -> str:
    s = cfg["severidad_por_area"]
    return "alta" if area_media >= s["alta_desde"] else "media" if area_media >= s["media_desde"] else "baja"


def asignar_frames(frames: pd.DataFrame, tramos_m: gpd.GeoDataFrame, distancia_max_m: float) -> pd.DataFrame:
    """Añade tramo_id y distancia_m a cada imagen. `tramos_m` en CRS métrico; frames con lat/lon WGS84."""
    pts = gpd.GeoSeries(gpd.points_from_xy(frames["lon"], frames["lat"]), crs="EPSG:4326", index=frames.index).to_crs(tramos_m.crs)
    return frames.join(localizar_en_red(tramos_m, pts, distancia_max_m))


def agregar_por_tramo(frames: pd.DataFrame, detecciones: pd.DataFrame, tramos_m: gpd.GeoDataFrame, clases: list[dict],
                      cfg: dict, fecha: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Devuelve (inspecciones, danos, resumen) con los esquemas internos de la app.

    frames: frame_id, lat, lon.   detecciones: frame_id, clase (id), confianza, w, h (ancho y alto de caja, 0–1).
    """
    fecha = fecha or date.today().isoformat()
    nombres = {c["id"]: c["nombre"] for c in clases}
    f = asignar_frames(frames, tramos_m, cfg["distancia_max_a_via_m"])
    fuera = int(f["tramo_id"].isna().sum())
    f = f.dropna(subset=["tramo_id"])
    det = detecciones[detecciones["confianza"] >= cfg["confianza_minima"]].copy()
    det = det[det["clase"].isin(nombres)]
    det["area"] = det["w"] * det["h"]
    det = det.merge(f[["frame_id", "tramo_id"]], on="frame_id", how="inner")
    por_tramo = f.groupby("tramo_id")["frame_id"].nunique()
    info = tramos_m.set_index("tramo_id")
    insp, danos, pocos = [], [], []
    for tid, n in por_tramo.items():
        if n < cfg["frames_minimos_por_tramo"]:
            pocos.append(tid)
            continue
        t = info.loc[tid]
        iid = f"VIS-{fecha.replace('-', '')}-{tid}"
        insp.append({"inspeccion_id": iid, "carretera_id": t["carretera_id"], "km_ini": t["km_ini"], "km_fin": t["km_fin"],
                     "fecha": fecha, "superficie": t["superficie"], "metodo": "modelo_vision",
                     "espesor_grava_cm": None, "alcantarillas_requeridas": 0})
        d = det[det["tramo_id"] == tid]
        if d.empty:
            continue
        mayor = d.groupby(["clase", "frame_id"])["area"].max().reset_index()   # caja más grande por imagen y clase
        for clase, g in mayor.groupby("clase"):
            danos.append({"inspeccion_id": iid, "tipo": nombres[clase],
                          "severidad": severidad_por_area(float(g["area"].mean()), cfg),
                          "extension_pct": round(100 * g["frame_id"].nunique() / n, 1)})
    cols_i = ["inspeccion_id", "carretera_id", "km_ini", "km_fin", "fecha", "superficie", "metodo", "espesor_grava_cm", "alcantarillas_requeridas"]
    cols_d = ["inspeccion_id", "tipo", "severidad", "extension_pct"]
    resumen = {"frames": len(frames), "frames_fuera_de_la_red": fuera, "tramos_con_inspeccion": len(insp),
               "tramos_con_pocas_imagenes": sorted(pocos), "detecciones_usadas": len(det)}
    return pd.DataFrame(insp, columns=cols_i), pd.DataFrame(danos, columns=cols_d), resumen
