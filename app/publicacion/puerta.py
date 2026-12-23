"""Puerta de publicación: de `compartida/` y `real/` a una carpeta generada que la API (local) sirve. Publicar es un paso aparte de adquirir y de UN SOLO SENTIDO.

CERRADA POR DEFECTO (D12). Un dataset sale solo si pasa TODAS las condiciones de `config/publicacion.yaml`. Cualquier duda = no sale. Esta puerta no despliega nada:
solo escribe archivos en una carpeta local; subirlos a Cloudflare sería otro paso, solo con la autorización expresa de la autora.
`publicado.json` es el ÚNICO registro de lo que es público: lista solo lo que salió (no los rechazados, para no divulgar qué existe en la carpeta privada).
"""
from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from app.adquisicion.base import Municipio
from app.adquisicion.fuentes import FUENTES
from app.config import leer_yaml, settings
from app.data import manifiesto as mf
from app.data.fuente import NOMBRE_ARCHIVO, leer_fuente

VERSION = 1
REGISTRO = "publicado.json"
# Datasets de trabajo o con datos de personas: no se publican bajo NINGUNA configuración (regla 3 de CLAUDE.md).
NUNCA = {"proyectos", "inform_honduras", "hogares", "personas", "campo", "local"}
USOS_CON_AVISO = {"no_comercial": "uso gratuito solo no comercial: quien reutilice estos datos debe respetarlo"}


class ErrorPublicacion(Exception):
    """La publicación no puede continuar (configuración inválida, destino ajeno...). No se escribió nada."""


@dataclass
class Decision:
    id: str                       # «compartida/<carpeta>» o «<municipio>/<dataset>»
    dataset: str
    carpeta: Path
    archivo: str
    publicar: bool = False
    motivos: list[str] = field(default_factory=list)       # por qué NO sale (vacío si sale)
    avisos: list[str] = field(default_factory=list)
    fuente: dict | None = None


def leer_habilitados() -> list[str]:
    cfg = leer_yaml(settings.config_dir / "publicacion.yaml")
    b = cfg.get("habilitados")
    if not isinstance(b, dict) or not isinstance(b.get("valor"), list) or not all(isinstance(x, str) for x in b["valor"]):
        raise ErrorPublicacion("config/publicacion.yaml: `habilitados.valor` debe ser una lista de textos.")
    if b.get("estado") not in ("supuesto", "referenciado", "decision_usuaria") or not str(b.get("fuente", "")).strip():
        raise ErrorPublicacion("config/publicacion.yaml: `habilitados` debe declarar `estado` (supuesto, referenciado o decision_usuaria) y `fuente`.")
    return list(b["valor"])


def candidatos(m: Municipio) -> list[Decision]:
    """Un candidato por cada salida de un adaptador. Lo que no tiene adaptador (proyectos, documentos...) no puede salir porque no hay un archivo de salida declarado."""
    out: list[Decision] = []
    for f in FUENTES.values():
        if f.alcance == "pais":
            carpeta, ident = m.compartida_dir / f.destino_pais, f"compartida/{f.destino_pais}"
        else:
            carpeta, ident = m.real_dir / f.destino, f"{m.id}/{f.destino}"
        out.append(Decision(id=ident, dataset=f.destino_pais if f.alcance == "pais" else f.destino, carpeta=carpeta, archivo=f.archivo_salida))
    return out


def evaluar(m: Municipio, habilitados: list[str] | None = None) -> list[Decision]:
    habilitados = leer_habilitados() if habilitados is None else habilitados
    decisiones = candidatos(m)
    conocidos = {d.id for d in decisiones}
    desconocidos = [h for h in habilitados if h not in conocidos]
    if desconocidos:
        raise ErrorPublicacion(f"config/publicacion.yaml habilita {desconocidos}, que no corresponden a ningún dataset con adaptador (¿error de escritura?). Opciones: {sorted(conocidos)}.")
    for d in decisiones:
        fuente, errores = leer_fuente(d.carpeta)
        d.fuente = fuente
        if d.dataset in NUNCA:
            d.motivos.append("dataset de trabajo o con datos de personas: no se publica nunca")
        if not (d.carpeta / d.archivo).is_file():
            d.motivos.append(f"no existe {d.archivo}")
        if errores:
            d.motivos.append("FUENTE.json ausente o inválido: " + "; ".join(errores))
        else:
            if fuente.get("publicable") is not True:
                d.motivos.append("FUENTE.json no dice publicable: true")
            if fuente.get("redistribucion") in (None, "no"):
                d.motivos.append(f"redistribucion: {fuente.get('redistribucion') or 'sin declarar'} (no se puede redistribuir)")
            if fuente.get("uso") in USOS_CON_AVISO:
                d.avisos.append(USOS_CON_AVISO[fuente["uso"]])
        if d.id not in habilitados:
            d.motivos.append("no está en la lista blanca (config/publicacion.yaml)")
        d.publicar = not d.motivos
    return decisiones


def _entrada(d: Decision, ruta_rel: str) -> dict:
    f, arch = d.fuente or {}, d.carpeta / d.archivo
    return {"id": d.id, "ruta": ruta_rel, "bytes": arch.stat().st_size, "sha256": mf.sha256_archivo(arch), "fuente": f.get("fuente"), "institucion": f.get("institucion"),
            "fecha_descarga": f.get("fecha_descarga"), "licencia": f.get("licencia"), "licencia_salida": f.get("licencia_salida"), "redistribucion": f.get("redistribucion"),
            "atribucion": f.get("atribucion"), "uso": f.get("uso"), "avisos": d.avisos}


def _limpiar_previo(destino: Path) -> None:
    """Quita SOLO lo que una publicación anterior registró en publicado.json. Si la carpeta tiene otra cosa, se niega: no borra lo que no generó."""
    if not destino.exists():
        return
    registro = destino / REGISTRO
    if not registro.is_file():
        if any(destino.iterdir()):
            raise ErrorPublicacion(f"{destino} no está vacía y no tiene {REGISTRO}: no la genera esta puerta, así que no se toca. Use una carpeta vacía o nueva.")
        return
    try:
        previo = json.loads(registro.read_text(encoding="utf-8"))
        rutas = [d["ruta"] for d in previo["datasets"]]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise ErrorPublicacion(f"{registro} está dañado ({e!r}); no se puede saber qué borrar. Revíselo a mano.") from e
    for r in rutas:
        p = (destino / r).resolve()
        if destino.resolve() in p.parents and p.is_file():
            p.unlink()
    for carpeta in sorted((p for p in destino.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        if not any(carpeta.iterdir()):
            carpeta.rmdir()
    registro.unlink()


def publicar(m: Municipio, destino: Path, habilitados: list[str] | None = None) -> dict:
    """Escribe en `destino` lo que pasa la puerta (nada, con la configuración de D12) y SIEMPRE un publicado.json. Devuelve el registro."""
    destino = Path(destino)
    decisiones = evaluar(m, habilitados)
    salen = [d for d in decisiones if d.publicar]
    _limpiar_previo(destino)
    destino.mkdir(parents=True, exist_ok=True)
    entradas = []
    for d in salen:
        rel = f"{d.id}/{d.archivo}"
        objetivo = destino / rel
        objetivo.parent.mkdir(parents=True, exist_ok=True)
        tmp = objetivo.with_name(objetivo.name + ".tmp")
        shutil.copyfile(d.carpeta / d.archivo, tmp)
        os.replace(tmp, objetivo)
        entradas.append(_entrada(d, rel))
    registro = {"version": VERSION, "generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "datasets": entradas}
    tmp = destino / (REGISTRO + ".tmp")
    tmp.write_text(json.dumps(registro, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, destino / REGISTRO)
    return registro
