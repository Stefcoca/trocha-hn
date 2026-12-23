"""Utilidades para trabajar RDD2022 en Colab: localizar un país en lo descomprimido, tomar un subconjunto y reparar el data.yaml.

RDD2022 viene como  RDD2022/<País>/train/{images, annotations/xmls}  y  <País>/test/images (el test NO trae anotaciones;
fuente: Directory_Structure_CRDDC_RDD2022.txt del registro de Figshare). La lógica va aparte del cuaderno para poder probarla.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import yaml


def localizar_pais(base: Path, pais: str) -> tuple[Path, Path]:
    """(carpeta de imágenes, carpeta de XML) de `pais` bajo `base`, sin suponer cuántos niveles hay entre ambos."""
    for imgs in sorted(Path(base).rglob("images")):
        if imgs.parent.name == "train" and imgs.parent.parent.name == pais:
            xmls = imgs.parent / "annotations" / "xmls"
            if xmls.is_dir():
                return imgs, xmls
    raise FileNotFoundError(f"No encontré {pais}/train/images ni su annotations/xmls bajo {base}")


def submuestrear(imagenes: Path, xmls: Path, destino: Path, max_imagenes: int | None) -> int:
    """Copia a `destino/{images,xmls}` hasta `max_imagenes` imágenes que tengan XML (orden por nombre, determinista).
    `None` o 0 = todas. Devuelve cuántas copió."""
    imagenes, xmls, destino = Path(imagenes), Path(xmls), Path(destino)
    (destino / "images").mkdir(parents=True, exist_ok=True)
    (destino / "xmls").mkdir(parents=True, exist_ok=True)
    n = 0
    for xml in sorted(xmls.glob("*.xml")):
        img = next((imagenes / f"{xml.stem}{e}" for e in (".jpg", ".jpeg", ".png") if (imagenes / f"{xml.stem}{e}").exists()), None)
        if img is None:
            continue
        shutil.copy2(img, destino / "images" / img.name)
        shutil.copy2(xml, destino / "xmls" / xml.name)
        n += 1
        if max_imagenes and n >= max_imagenes:
            break
    return n


def reparar_data_yaml(ds: Path) -> Path:
    """Reescribe `path:` del data.yaml con la ubicación real del dataset. Hace falta al descomprimirlo en otra PC o sesión,
    porque prepare_dataset.py guarda la ruta absoluta de donde se creó."""
    f = Path(ds) / "data.yaml"
    d = yaml.safe_load(f.read_text(encoding="utf-8"))
    d["path"] = str(Path(ds).resolve())
    f.write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return f
