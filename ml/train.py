#!/usr/bin/env python
"""Entrena (o ajusta) un detector YOLO con Ultralytics.

  # 1) Arranque con RDD2022 (pavimento)
  python ml/train.py --data ml/datasets/pavimento/data.yaml --nombre pavimento_rdd --epocas 100

  # 2) Ajuste fino con fotos hondureñas partiendo de los pesos anteriores
  python ml/train.py --data ml/datasets/pavimento_hn/data.yaml --pesos ml/runs/pavimento_rdd/weights/best.pt \\
         --nombre pavimento_hn --epocas 60 --lr0 0.002

  # Reanudar una corrida cortada (Colab desconectó): mismo data, pesos = el last.pt de esa corrida
  python ml/train.py --data ... --pesos ml/runs/pavimento_rdd/weights/last.pt --reanudar

  # Sin GPU / prueba rápida
  python ml/train.py --data ... --modelo yolo11n.pt --epocas 3 --imgsz 416 --lote 8 --dispositivo cpu

Requiere: pip install -r ml/requirements-ml.txt
NO PROBADO en el entorno de desarrollo de la maqueta (sin GPU ni pesos). Los hiperparámetros son puntos de
partida razonables, no valores afinados. Ver docs/04_GUIA_ENTRENAMIENTO_MODELO.md.

Licencia: Ultralytics YOLO se distribuye bajo AGPL-3.0; el uso en productos cerrados/comerciales requiere licencia
Enterprise de Ultralytics (VERIFICAR términos vigentes). Alternativas con licencia permisiva: RT-DETR vía otras
librerías, YOLOX (Apache-2.0).
"""
from __future__ import annotations

import argparse


def construir_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="data.yaml creado por ml/prepare_dataset.py")
    ap.add_argument("--modelo", default="yolo11s.pt", help="arquitectura/pesos base (n=rápido, s=equilibrado, m=más preciso)")
    ap.add_argument("--pesos", help="pesos propios para ajuste fino (sustituye a --modelo)")
    ap.add_argument("--nombre", default="exp")
    ap.add_argument("--proyecto", default="ml/runs",
                    help="carpeta donde se guardan las corridas (en Colab, una carpeta de Drive para que no se pierdan)")
    ap.add_argument("--reanudar", action="store_true",
                    help="continúa una corrida cortada: --pesos debe ser el last.pt de esa corrida (no reinicia las épocas)")
    ap.add_argument("--epocas", type=int, default=100)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--lote", type=int, default=16, help="-1 = automático según memoria de GPU")
    ap.add_argument("--lr0", type=float, default=0.01)
    ap.add_argument("--paciencia", type=int, default=20, help="épocas sin mejora antes de detener")
    ap.add_argument("--dispositivo", default=None, help="0 (GPU), cpu, mps; por defecto automático")
    ap.add_argument("--congelar", type=int, default=0, help="capas iniciales a congelar en ajuste fino (p. ej. 10)")
    return ap


def main(argv=None) -> int:
    ap = construir_parser()
    a = ap.parse_args(argv)
    if a.reanudar and not a.pesos:
        ap.error("--reanudar necesita --pesos con el last.pt de la corrida que se cortó")

    from ultralytics import YOLO  # dependencia de ml/requirements-ml.txt

    modelo = YOLO(a.pesos or a.modelo)
    if a.reanudar:
        # Ultralytics recupera de last.pt los argumentos y el calendario de épocas de la corrida original.
        modelo.train(resume=True)
    else:
        modelo.train(data=a.data, epochs=a.epocas, imgsz=a.imgsz, batch=a.lote, lr0=a.lr0, patience=a.paciencia,
                     device=a.dispositivo, freeze=a.congelar or None, project=a.proyecto, name=a.nombre, exist_ok=True,
                     # aumentos: se desactiva el volteo vertical (la carretera siempre está "abajo")
                     flipud=0.0, fliplr=0.5, hsv_v=0.4, mosaic=1.0, close_mosaic=10)
    # la validación final también va a --proyecto; si no, Ultralytics la deja en ./runs fuera de Drive y se pierde
    metricas = modelo.val(data=a.data, split="test", project=a.proyecto, name=f"{a.nombre}_test", exist_ok=True)
    print(f"\nmAP50 (test): {metricas.box.map50:.3f}   mAP50-95: {metricas.box.map:.3f}")
    print(f"Pesos: {a.proyecto}/{a.nombre}/weights/best.pt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
