"""Manifiesto de un municipio: qué hay en real/, de qué fuente y con qué huella (docs/20 §3 y §5c).

El manifiesto NO es la fuente de verdad (lo son los archivos y su FUENTE.json): es el registro que permite saber si algo cambió,
se perdió o llegó sin fuente al copiar la carpeta entre PC. Lo escribe `scripts/manifiesto.py`; la app no lo necesita para arrancar.

Una carpeta de real/ cuenta como dataset si el catálogo la declara en `internos` o si trae FUENTE.json. Las demás (respaldos,
documentos, postulaciones…) se listan por nombre y NO se recorren: no son datos del municipio y pueden pesar cientos de MB.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import yaml

from app.data.fuente import NOMBRE_ARCHIVO, es_publicable, leer_fuente

VERSION = 1
_BLOQUE = 1024 * 1024


def ids_del_catalogo(catalog_dir: Path) -> set[str]:
    """Ids de los datasets internos que lee la app (data/catalog/datasets.yaml)."""
    ruta = Path(catalog_dir) / "datasets.yaml"
    if not ruta.is_file():
        return set()
    cat = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
    return {d["id"] for d in cat.get("internos", []) if isinstance(d, dict) and "id" in d}


def sha256_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        while bloque := f.read(_BLOQUE):
            h.update(bloque)
    return h.hexdigest()


def _archivos(carpeta: Path, previos: dict[str, dict]) -> list[dict]:
    """Archivos de un dataset (sin FUENTE.json, que va aparte). Reutiliza el sha256 anterior si tamaño y fecha no cambiaron.
    Límite conocido: una edición del mismo tamaño que conserve la fecha de modificación no se nota al actualizar el manifiesto
    (p. ej. un archivo copiado con la fecha original). `verificar` NO usa este atajo: recalcula todas las huellas."""
    salida = []
    for p in sorted(x for x in carpeta.rglob("*") if x.is_file() and not x.name.startswith(".") and x.name != NOMBRE_ARCHIVO):
        rel = p.relative_to(carpeta).as_posix()
        st = p.stat()
        previo = previos.get(rel)
        if previo and previo.get("bytes") == st.st_size and previo.get("modificado_ns") == st.st_mtime_ns and previo.get("sha256"):
            sha = previo["sha256"]
        else:
            sha = sha256_archivo(p)
        salida.append({"ruta": rel, "bytes": st.st_size, "modificado_ns": st.st_mtime_ns, "sha256": sha})
    return salida


def construir(real_dir: Path, catalog_dir: Path, municipio: str | None = None, previo: dict | None = None) -> dict:
    """Arma el manifiesto de real_dir. `previo` (el manifiesto anterior) evita recalcular huellas de archivos que no cambiaron."""
    real_dir = Path(real_dir)
    catalogo = ids_del_catalogo(catalog_dir)
    anteriores = {d["dataset"]: {a["ruta"]: a for a in d.get("archivos", [])} for d in (previo or {}).get("datasets", [])}
    datasets, otras = [], []
    if real_dir.is_dir():
        for carpeta in sorted(p for p in real_dir.iterdir() if p.is_dir() and not p.name.startswith(".")):
            if carpeta.name not in catalogo and not (carpeta / NOMBRE_ARCHIVO).is_file():
                otras.append(carpeta.name)
                continue
            fuente, errores = leer_fuente(carpeta)
            datasets.append({
                "dataset": carpeta.name,
                "sin_fuente": fuente is None,
                "errores_fuente": errores,
                "publicable": es_publicable(fuente),
                "fuente": fuente,
                "archivos": _archivos(carpeta, anteriores.get(carpeta.name, {})),
            })
    return {
        "version": VERSION,
        "municipio": municipio or None,
        "generado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "datasets": datasets,
        "otras_carpetas": otras,
    }


def leer(ruta: Path) -> dict | None:
    ruta = Path(ruta)
    if not ruta.is_file():
        return None
    try:
        m = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return m if isinstance(m, dict) and m.get("version") == VERSION else None


def escribir(ruta: Path, manifiesto: dict) -> None:
    """Escritura atómica: o queda el manifiesto nuevo completo o el anterior, nunca uno a medias."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(ruta.name + ".tmp")
    tmp.write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, ruta)


def verificar(real_dir: Path, catalog_dir: Path, manifiesto: dict) -> list[str]:
    """Diferencias entre lo que hay en disco y lo que dice el manifiesto (lista vacía = coincide). Recalcula todas las huellas."""
    actual = construir(real_dir, catalog_dir)
    antes = {d["dataset"]: {a["ruta"]: a["sha256"] for a in d["archivos"]} for d in manifiesto.get("datasets", [])}
    ahora = {d["dataset"]: {a["ruta"]: a["sha256"] for a in d["archivos"]} for d in actual["datasets"]}
    avisos = []
    for ds in sorted(antes.keys() - ahora.keys()):
        avisos.append(f"{ds}: estaba en el manifiesto y ya no está en real/")
    for ds in sorted(ahora.keys() - antes.keys()):
        avisos.append(f"{ds}: está en real/ y no en el manifiesto")
    for ds in sorted(antes.keys() & ahora.keys()):
        for ruta in sorted(antes[ds].keys() - ahora[ds].keys()):
            avisos.append(f"{ds}/{ruta}: falta")
        for ruta in sorted(ahora[ds].keys() - antes[ds].keys()):
            avisos.append(f"{ds}/{ruta}: archivo nuevo")
        for ruta in sorted(k for k in antes[ds].keys() & ahora[ds].keys() if antes[ds][k] != ahora[ds][k]):
            avisos.append(f"{ds}/{ruta}: cambió su contenido")
    return avisos
