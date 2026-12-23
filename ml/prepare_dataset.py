#!/usr/bin/env python
"""Prepara un dataset en formato YOLO (Ultralytics) a partir de anotaciones PascalVOC (RDD2022) o YOLO (CVAT/Label Studio).

  # RDD2022 (XML PascalVOC, clases D00/D10/D20/D40) → YOLO con las clases de ml/classes.yaml
  python ml/prepare_dataset.py voc --imagenes RDD2022/Japan/train/images --anotaciones RDD2022/Japan/train/annotations/xmls \\
         --superficie pavimentada --salida ml/datasets/pavimento --val 0.15 --test 0.05

  # Fotos propias ya exportadas en formato YOLO desde CVAT / Label Studio (añade al mismo dataset)
  python ml/prepare_dataset.py yolo --imagenes export/images --etiquetas export/labels \\
         --superficie pavimentada --salida ml/datasets/pavimento --grupo-por-prefijo

Crea: <salida>/{images,labels}/{train,val,test}/  y  <salida>/data.yaml

Partición: reproducible (hash del nombre). Con --grupo-por-prefijo todas las imágenes de un mismo recorrido
(prefijo antes del último "_") caen en la misma partición: evita que fotogramas casi idénticos queden en
entrenamiento y validación a la vez, lo que infla las métricas.

La conversión de anotaciones y la partición están probadas con tests. La copia masiva de imágenes de RDD2022
no se probó (no se pudo descargar el dataset en el entorno de desarrollo).
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent
EXT_IMG = (".jpg", ".jpeg", ".png")


def cargar_clases(superficie: str) -> list[dict]:
    return yaml.safe_load((RAIZ / "classes.yaml").read_text(encoding="utf-8"))[superficie]["clases"]


def mapa_rdd(clases: list[dict]) -> dict[str, int]:
    return {c["rdd2022"]: c["id"] for c in clases if c.get("rdd2022")}


def voc_a_yolo(xml_texto: str, mapa: dict[str, int]) -> list[str]:
    """Convierte un XML PascalVOC a líneas YOLO 'clase xc yc w h' normalizadas. Ignora clases fuera del mapa."""
    raiz = ET.fromstring(xml_texto)
    W, H = float(raiz.findtext("size/width")), float(raiz.findtext("size/height"))
    if W <= 0 or H <= 0:
        raise ValueError("El XML no trae tamaño de imagen válido")
    lineas = []
    for obj in raiz.iter("object"):
        nombre = (obj.findtext("name") or "").strip()
        if nombre not in mapa:
            continue
        b = obj.find("bndbox")
        x1, y1, x2, y2 = (float(b.findtext(k)) for k in ("xmin", "ymin", "xmax", "ymax"))
        x1, x2, y1, y2 = max(0, min(x1, x2)), min(W, max(x1, x2)), max(0, min(y1, y2)), min(H, max(y1, y2))
        if x2 - x1 < 1 or y2 - y1 < 1:
            continue
        lineas.append(f"{mapa[nombre]} {(x1 + x2) / 2 / W:.6f} {(y1 + y2) / 2 / H:.6f} {(x2 - x1) / W:.6f} {(y2 - y1) / H:.6f}")
    return lineas


def particion(nombre: str, val: float, test: float, grupo_por_prefijo: bool = False) -> str:
    """train / val / test determinista según el hash del nombre (o del prefijo del recorrido)."""
    clave = nombre.rsplit("_", 1)[0] if grupo_por_prefijo and "_" in nombre else nombre
    u = int(hashlib.sha1(clave.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return "test" if u < test else "val" if u < test + val else "train"


def escribir_data_yaml(salida: Path, clases: list[dict]) -> None:
    data = {"path": str(salida.resolve()), "train": "images/train", "val": "images/val", "test": "images/test",
            "names": {c["id"]: c["nombre"] for c in clases}}
    (salida / "data.yaml").write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _colocar(img: Path, lineas: list[str], salida: Path, parte: str, incluir_vacias: bool) -> bool:
    if not lineas and not incluir_vacias:
        return False
    for sub in ("images", "labels"):
        (salida / sub / parte).mkdir(parents=True, exist_ok=True)
    shutil.copy2(img, salida / "images" / parte / img.name)
    (salida / "labels" / parte / f"{img.stem}.txt").write_text("\n".join(lineas), encoding="utf-8")
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("formato", choices=["voc", "yolo"])
    ap.add_argument("--imagenes", required=True)
    ap.add_argument("--anotaciones", help="carpeta de XML (formato voc)")
    ap.add_argument("--etiquetas", help="carpeta de .txt (formato yolo)")
    ap.add_argument("--superficie", choices=["pavimentada", "no_pavimentada"], required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--val", type=float, default=0.15), ap.add_argument("--test", type=float, default=0.05)
    ap.add_argument("--grupo-por-prefijo", action="store_true")
    ap.add_argument("--incluir-vacias", action="store_true", help="incluye imágenes sin daños (fondos); recomendable ~10 %%")
    a = ap.parse_args(argv)
    clases = cargar_clases(a.superficie)
    salida = Path(a.salida)
    mapa = mapa_rdd(clases)
    conteo = {"train": 0, "val": 0, "test": 0}
    for img in sorted(p for p in Path(a.imagenes).iterdir() if p.suffix.lower() in EXT_IMG):
        if a.formato == "voc":
            xml = Path(a.anotaciones) / f"{img.stem}.xml"
            lineas = voc_a_yolo(xml.read_text(encoding="utf-8"), mapa) if xml.exists() else []
        else:
            txt = Path(a.etiquetas) / f"{img.stem}.txt"
            lineas = [l for l in txt.read_text(encoding="utf-8").splitlines() if l.strip()] if txt.exists() else []
        parte = particion(img.stem, a.val, a.test, a.grupo_por_prefijo)
        if _colocar(img, lineas, salida, parte, a.incluir_vacias):
            conteo[parte] += 1
    escribir_data_yaml(salida, clases)
    print(f"Dataset en {salida}: {conteo}  ·  clases: {[c['nombre'] for c in clases]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
