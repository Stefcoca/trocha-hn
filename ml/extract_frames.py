#!/usr/bin/env python
"""Extrae fotogramas de un video cada X metros de recorrido y los georreferencia con la traza GPS.

  python ml/extract_frames.py video.mp4 traza.gpx --cada-m 5 --salida ml/datos/recorrido_01
  python ml/extract_frames.py video.mp4 traza.gpx --cada-m 5 --dry-run        # solo el CSV, sin abrir el video

Salida: <salida>/frames.csv  (frame_id, archivo, t_video_s, lat, lon, dist_m)  y  <salida>/frames/*.jpg

Sincronización video ↔ GPS:
  - .gpx: el segundo 0 del video se asume igual al primer punto del GPX. Si empezaste a grabar antes o después,
    corrige con --desfase-s (positivo = el video empezó DESPUÉS que el GPX).
  - .srt (telemetría de la cámara): ya viene en tiempo de video; no necesita desfase.

--dry-run no necesita OpenCV: calcula qué fotogramas se extraerían y escribe frames.csv. Probado con tests.
La extracción real de imágenes (OpenCV) NO se probó en el entorno de desarrollo de esta maqueta.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ml.geo import leer_traza, tiempos_cada_x_metros  # noqa: E402

CAMPOS = ["frame_id", "archivo", "t_video_s", "lat", "lon", "dist_m"]


def planificar(traza: list[dict], cada_m: float, desfase_s: float = 0.0, duracion_video_s: float | None = None,
               prefijo: str = "f") -> list[dict]:
    """Lista de fotogramas a extraer. t_video = t_traza − desfase; se descartan los que caen fuera del video."""
    filas = []
    for p in tiempos_cada_x_metros(traza, cada_m):
        tv = p["t"] - desfase_s
        if tv < 0 or (duracion_video_s is not None and tv > duracion_video_s):
            continue
        fid = f"{prefijo}_{len(filas):06d}"
        filas.append({"frame_id": fid, "archivo": f"frames/{fid}.jpg", "t_video_s": round(tv, 3),
                      "lat": round(p["lat"], 7), "lon": round(p["lon"], 7), "dist_m": round(p["dist_m"], 1)})
    return filas


def escribir_csv(filas: list[dict], destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with open(destino, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(filas)


def extraer_imagenes(video: Path, filas: list[dict], carpeta: Path, calidad: int = 92) -> int:
    import cv2  # dependencia de ml/requirements-ml.txt

    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise RuntimeError(f"No se pudo abrir el video {video}")
    (carpeta / "frames").mkdir(parents=True, exist_ok=True)
    ok = 0
    for fila in filas:
        cap.set(cv2.CAP_PROP_POS_MSEC, fila["t_video_s"] * 1000)
        leido, img = cap.read()
        if leido:
            cv2.imwrite(str(carpeta / fila["archivo"]), img, [cv2.IMWRITE_JPEG_QUALITY, calidad])
            ok += 1
    cap.release()
    return ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video"), ap.add_argument("traza", help=".gpx o .srt")
    ap.add_argument("--cada-m", type=float, default=5.0, help="separación entre fotogramas en metros (por defecto 5)")
    ap.add_argument("--desfase-s", type=float, default=0.0)
    ap.add_argument("--salida", default=None)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    video = Path(a.video)
    salida = Path(a.salida) if a.salida else Path("ml/datos") / video.stem
    traza = leer_traza(Path(a.traza))
    duracion = None
    if not a.dry_run:
        import cv2

        cap = cv2.VideoCapture(str(video))
        fps, n = cap.get(cv2.CAP_PROP_FPS), cap.get(cv2.CAP_PROP_FRAME_COUNT)
        cap.release()
        duracion = n / fps if fps else None
    filas = planificar(traza, a.cada_m, a.desfase_s, duracion, prefijo=video.stem)
    escribir_csv(filas, salida / "frames.csv")
    print(f"{len(filas)} fotogramas planificados cada {a.cada_m:g} m → {salida / 'frames.csv'}")
    if a.dry_run:
        print("DRY-RUN: no se extrajeron imágenes.")
        return 0
    print(f"{extraer_imagenes(video, filas, salida)} imágenes escritas en {salida / 'frames'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
