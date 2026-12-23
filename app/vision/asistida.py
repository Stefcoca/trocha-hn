"""Inspección asistida por fotogramas: una PERSONA revisa fotogramas georreferenciados del video y marca el daño y su severidad; aquí se validan esas marcas y se
agregan por tramo al formato interno (`inspecciones` y `danos`, con `metodo: video_asistido`) para que el resto del sistema las use como cualquier inspección.

Reglas del proyecto que cumple:
  * Es dato REAL (lo marcó una persona), no una detección simulada. Cada inspección conserva su procedencia: proyecto, video, fecha de captura y método.
  * Un tramo con menos fotogramas revisados que el mínimo NO recibe inspección: se informa como pendiente (no se inventa un índice).
  * La extensión de un daño es un PROXY (porcentaje de fotogramas revisados donde se marcó), no metros medidos. Los tipos y severidades salen de `ml/classes.yaml`.
  * Se prefiere la inspección más reciente de cada tramo (lo decide `asignar_inspecciones`); si el video es más viejo que una inspección existente, esa gana.
Las mismas marcas sirven luego como etiquetas para entrenar el modelo (etapa D).
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import yaml

from app.config import settings
from app.vision import evidencia as ev

SEVERIDADES = ["baja", "media", "alta"]
COLS_INSP = ["inspeccion_id", "carretera_id", "km_ini", "km_fin", "fecha", "superficie", "metodo", "espesor_grava_cm", "alcantarillas_requeridas"]
COLS_DANOS = ["inspeccion_id", "tipo", "severidad", "extension_pct"]
RUTA_CLASES = Path(__file__).resolve().parent.parent.parent / "ml" / "classes.yaml"


def clases(superficie: str) -> list[dict]:
    """Clases de daño de una superficie con su definición y la descripción de cada severidad (de ml/classes.yaml)."""
    c = yaml.safe_load(RUTA_CLASES.read_text(encoding="utf-8"))
    if superficie not in c:
        return []
    return [{"tipo": x["nombre"], "definicion": x["definicion"], "severidad": x["severidad"]} for x in c[superficie]["clases"]]


def _ruta_marcas(proyecto_id: str) -> Path:
    return ev.carpeta(proyecto_id) / "marcas.json"


def leer_marcas(proyecto_id: str) -> dict:
    ruta = _ruta_marcas(proyecto_id)
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {"fotogramas": {}}


def _guardar(proyecto_id: str, m: dict) -> None:
    ev.carpeta(proyecto_id).mkdir(parents=True, exist_ok=True)
    _ruta_marcas(proyecto_id).write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")


def _fotograma(proyecto_id: str, frame_id: str) -> dict:
    if not ev.ID_FOTOGRAMA.match(str(frame_id)):
        raise ev.EvidenciaError("Código de fotograma no válido.")
    f = next((x for x in ev.fotogramas(proyecto_id, frame_id.split("_")[0]) if x["frame_id"] == frame_id), None)
    if f is None:
        raise ev.EvidenciaError(f"No existe el fotograma {frame_id}.")
    return f


def marcar(proyecto_id: str, frame_id: str, datos: dict, tramos_proy) -> dict:
    """Guarda la revisión de un fotograma. `danos` = [{tipo, severidad}] (lista vacía = «lo revisé y no hay daño»). Reemplaza la marca anterior del mismo fotograma."""
    f = _fotograma(proyecto_id, frame_id)
    inspector = str(datos.get("inspector") or "").strip()
    if not inspector:
        raise ev.EvidenciaError("Indica quién revisa el fotograma (inspector).")
    danos = datos.get("danos")
    if not isinstance(danos, list):
        raise ev.EvidenciaError("«danos» debe ser una lista (vacía si el fotograma no muestra daño).")
    superficie = None
    if f["tramo_id"]:
        fila = tramos_proy[tramos_proy.tramo_id == f["tramo_id"]]
        superficie = None if fila.empty else str(fila.iloc[0]["superficie"])
    validos = {c["tipo"] for c in clases(superficie)} if superficie else set()
    vistos, limpios = set(), []
    for d in danos:
        tipo, sev = (d or {}).get("tipo"), (d or {}).get("severidad")
        if superficie is None:
            raise ev.EvidenciaError("Este fotograma no tiene tramo asignado: se puede ver, pero no marcar un daño porque no se sabe qué superficie tiene.")
        if tipo not in validos:
            raise ev.EvidenciaError(f"Tipo de daño no válido para una superficie {superficie}: «{tipo}». Válidos: {', '.join(sorted(validos))}.")
        if sev not in SEVERIDADES:
            raise ev.EvidenciaError(f"Severidad no válida: «{sev}». Válidas: {', '.join(SEVERIDADES)}.")
        if tipo in vistos:
            raise ev.EvidenciaError(f"El daño «{tipo}» está repetido en el mismo fotograma.")
        vistos.add(tipo)
        limpios.append({"tipo": tipo, "severidad": sev})
    m = leer_marcas(proyecto_id)
    m["fotogramas"][frame_id] = {"danos": limpios, "inspector": inspector, "nota": str(datos.get("nota") or "").strip(), "revisado_en": datetime.now().isoformat(timespec="seconds"),
                                 "tramo_id": f["tramo_id"]}
    _guardar(proyecto_id, m)
    return {"frame_id": frame_id, **m["fotogramas"][frame_id]}


def quitar_marca(proyecto_id: str, frame_id: str) -> bool:
    if not ev.ID_FOTOGRAMA.match(str(frame_id)):
        raise ev.EvidenciaError("Código de fotograma no válido.")
    m = leer_marcas(proyecto_id)
    quito = m["fotogramas"].pop(frame_id, None) is not None
    if quito:
        _guardar(proyecto_id, m)
    return quito


def conteo(proyecto_id: str) -> dict:
    m = leer_marcas(proyecto_id)["fotogramas"]
    return {"revisados": len(m), "con_dano": sum(1 for x in m.values() if x["danos"]), "sin_dano": sum(1 for x in m.values() if not x["danos"])}


# ------------------------------------------------------------------ agregación por tramo
def _severidad(sevs: list[str], modo: str) -> str:
    idx = sorted(SEVERIDADES.index(s) for s in sevs)
    return SEVERIDADES[idx[-1] if modo == "maxima" else idx[len(idx) // 2]]


def inspecciones_de_un_proyecto(proyecto_id: str, tramos: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """(inspecciones, danos, resumen) de UN proyecto: una inspección por (video, tramo) con al menos `fotogramas_minimos_por_tramo` fotogramas revisados.
    `tramos` = todos los tramos de la red (con carretera_id, km_ini, km_fin, superficie)."""
    c = cfg["evidencia"]["inspeccion_asistida"]
    marcas = leer_marcas(proyecto_id)["fotogramas"]
    reg = {v["video_id"]: v for v in ev.leer_registro(proyecto_id)["videos"]}
    info = tramos.set_index("tramo_id")
    grupos: dict[tuple[str, str], list[dict]] = {}
    for fid, m in marcas.items():
        if m.get("tramo_id") in info.index:
            grupos.setdefault((fid.split("_")[0], m["tramo_id"]), []).append(m)
    insp, danos, pocos = [], [], []
    for (vid, tid), lista in sorted(grupos.items()):
        if len(lista) < c["fotogramas_minimos_por_tramo"] or vid not in reg:
            pocos.append({"video_id": vid, "tramo_id": tid, "revisados": len(lista)})
            continue
        t = info.loc[tid]
        iid = f"VAS-{proyecto_id}-{vid}-{tid}"
        insp.append({"inspeccion_id": iid, "carretera_id": t["carretera_id"], "km_ini": float(t["km_ini"]), "km_fin": float(t["km_fin"]), "fecha": reg[vid]["fecha_captura"],
                     "superficie": t["superficie"], "metodo": "video_asistido", "espesor_grava_cm": None, "alcantarillas_requeridas": 0})
        por_tipo: dict[str, list[str]] = {}
        for m in lista:
            for d in m["danos"]:
                por_tipo.setdefault(d["tipo"], []).append(d["severidad"])
        for tipo, sevs in sorted(por_tipo.items()):
            danos.append({"inspeccion_id": iid, "tipo": tipo, "severidad": _severidad(sevs, c["severidad_agregada"]), "extension_pct": round(100 * len(sevs) / len(lista), 1)})
    resumen = {"proyecto": proyecto_id, "fotogramas_revisados": len(marcas), "tramos_con_inspeccion": len(insp), "tramos_con_pocos_fotogramas": pocos}
    return pd.DataFrame(insp, columns=COLS_INSP), pd.DataFrame(danos, columns=COLS_DANOS), resumen


def inspecciones_asistidas(tramos: pd.DataFrame, cfg: dict, local_dir: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame, list[dict]]:
    """Inspecciones de TODOS los proyectos con marcas, para sumarlas a la red. Un proyecto con datos dañados se salta y se informa; no tumba el pipeline."""
    base = Path(local_dir or settings.local_dir) / "proyectos"
    ii, dd, res = [], [], []
    for carpeta_p in sorted(base.glob("*/evidencia/marcas.json")) if base.is_dir() else []:
        pid = carpeta_p.parent.parent.name
        try:
            if not ev.ID_PROYECTO.match(pid):
                continue
            i, d, r = inspecciones_de_un_proyecto(pid, tramos, cfg)
        except Exception as e:                                       # noqa: BLE001 - archivos locales editables a mano
            res.append({"proyecto": pid, "error": f"No se pudieron leer sus marcas: {e}"})
            continue
        ii.append(i), dd.append(d), res.append(r)
    ins = pd.concat(ii, ignore_index=True) if ii else pd.DataFrame(columns=COLS_INSP)
    dan = pd.concat(dd, ignore_index=True) if dd else pd.DataFrame(columns=COLS_DANOS)
    return ins, dan, res
