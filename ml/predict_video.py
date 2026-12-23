#!/usr/bin/env python
"""Corre el modelo sobre los fotogramas georreferenciados y agrega las detecciones POR TRAMO.

  # con pesos reales
  python ml/predict_video.py ml/datos/recorrido_01 --pesos ml/runs/pavimento_hn/weights/best.pt --superficie pavimentada

  # sin GPU ni pesos: detecciones simuladas (deterministas) para probar todo el flujo
  python ml/predict_video.py ml/datos/recorrido_01 --stub --superficie pavimentada

Entrada: carpeta con frames.csv (+ frames/*.jpg) creada por ml/extract_frames.py.
Salida (en <carpeta>/resultado/):
  detecciones.csv   frame_id, lat, lon, clase, nombre, confianza, x, y, w, h     (georreferenciado)
  inspecciones.csv, danos.csv                                                    (formato interno de la app)
Para usarlas en la app: copiar inspecciones.csv y danos.csv a data/real/inspecciones/ y data/real/danos/
(o pasar --instalar). OJO: los datos reales SUSTITUYEN a los de maqueta completos, no se mezclan.

El modo --stub y la agregación están probados con tests. La inferencia con pesos reales NO se probó.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parent))

from ml.aggregate import agregar_por_tramo  # noqa: E402

CAMPOS_DET = ["frame_id", "lat", "lon", "clase", "nombre", "confianza", "x", "y", "w", "h"]


def cargar_clases() -> dict:
    return yaml.safe_load((RAIZ / "classes.yaml").read_text(encoding="utf-8"))


def detecciones_stub(frames: pd.DataFrame, clases: list[dict], tasa: float = 0.35) -> pd.DataFrame:
    """Detecciones FALSAS pero deterministas (dependen solo del frame_id). Solo para probar el flujo."""
    filas = []
    for fr in frames.itertuples():
        h = hashlib.sha1(str(fr.frame_id).encode()).digest()
        if h[0] / 255 > tasa:
            continue
        for k in range(1 + h[1] % 2):
            c = clases[h[2 + k] % len(clases)]
            w, alto = 0.05 + h[4 + k] / 255 * 0.35, 0.04 + h[6 + k] / 255 * 0.25
            filas.append({"frame_id": fr.frame_id, "lat": fr.lat, "lon": fr.lon, "clase": c["id"], "nombre": c["nombre"],
                          "confianza": round(0.4 + h[8 + k] / 255 * 0.55, 3), "x": 0.5, "y": 0.7, "w": round(w, 4), "h": round(alto, 4)})
    return pd.DataFrame(filas, columns=CAMPOS_DET)


def detecciones_modelo(carpeta: Path, frames: pd.DataFrame, pesos: str, clases: list[dict], imgsz: int, conf: float) -> pd.DataFrame:
    from ultralytics import YOLO  # dependencia de ml/requirements-ml.txt

    modelo = YOLO(pesos)
    nombres = {c["id"]: c["nombre"] for c in clases}
    filas = []
    for fr in frames.itertuples():
        res = modelo.predict(str(carpeta / fr.archivo), imgsz=imgsz, conf=conf, verbose=False)[0]
        for caja in res.boxes:
            x, y, w, h = (float(v) for v in caja.xywhn[0])
            cid = int(caja.cls[0])
            filas.append({"frame_id": fr.frame_id, "lat": fr.lat, "lon": fr.lon, "clase": cid, "nombre": nombres.get(cid, str(cid)),
                          "confianza": round(float(caja.conf[0]), 3), "x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4)})
    return pd.DataFrame(filas, columns=CAMPOS_DET)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta", help="carpeta con frames.csv")
    ap.add_argument("--superficie", choices=["pavimentada", "no_pavimentada"], required=True)
    ap.add_argument("--pesos"), ap.add_argument("--stub", action="store_true")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--fecha", help="fecha de la inspección AAAA-MM-DD (por defecto hoy)")
    ap.add_argument("--instalar", action="store_true", help="copia inspecciones.csv y danos.csv a data/real/")
    a = ap.parse_args(argv)
    if not a.stub and not a.pesos:
        print("✗ Indica --pesos o usa --stub para probar sin modelo.", file=sys.stderr)
        return 2

    from app import pipeline
    from app.config import settings

    carpeta = Path(a.carpeta)
    frames = pd.read_csv(carpeta / "frames.csv")
    todo = cargar_clases()
    clases, cfg = todo[a.superficie]["clases"], todo["agregacion"]
    det = detecciones_stub(frames, clases) if a.stub else detecciones_modelo(carpeta, frames, a.pesos, clases, a.imgsz, cfg["confianza_minima"])
    res = pipeline.construir()
    crs = res.config["general"]["red"]["crs_metrico"]
    tramos = res.tramos[["tramo_id", "carretera_id", "km_ini", "km_fin", "superficie", "geometry"]].to_crs(crs)
    tramos = tramos[tramos["superficie"] == a.superficie]
    insp, danos, resumen = agregar_por_tramo(frames, det, tramos, clases, cfg, a.fecha)
    salida = carpeta / "resultado"
    salida.mkdir(parents=True, exist_ok=True)
    det.to_csv(salida / "detecciones.csv", index=False)
    insp.to_csv(salida / "inspecciones.csv", index=False)
    danos.to_csv(salida / "danos.csv", index=False)
    print(("⚠ MODO STUB: detecciones simuladas, NO usar como dato real.\n" if a.stub else "") + f"Resumen: {resumen}\nSalida: {salida}")
    if a.instalar and not a.stub:
        for nombre, df in (("inspecciones", insp), ("danos", danos)):
            destino = settings.real_dir / nombre
            destino.mkdir(parents=True, exist_ok=True)
            df.to_csv(destino / f"{nombre}.csv", index=False)
        print("Instalado en data/real/inspecciones y data/real/danos")
    elif a.instalar:
        print("(--instalar se ignora en modo --stub)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
