"""Evidencia en video de un punto de estudio: registrar un video (y su traza GPS) desde una carpeta de la PC, extraer fotogramas georreferenciados y asignarlos a los tramos.

Reglas del proyecto que cumple:
  * El video NO se sube por el navegador: se registra una ruta local y el archivo se COPIA a `data/local/proyectos/<id>/evidencia/` (carpeta ignorada por git).
  * Cada video lleva su procedencia: quién lo grabó, fecha, condiciones, si es propio o de otra persona y, en ese caso, su consentimiento.
  * Todo video entra «sin difuminar» (rostros y placas visibles): no se comparte ni se exporta (docs/09, T7).
  * Un fotograma sin tramo cercano queda «sin tramo»; no se fuerza a ningún tramo. El GPS de un celular tiene 5 a 10 m de error: se avisa.
  * Esto es evidencia para que una persona inspeccione; NO es un diagnóstico automático.
Se reutilizan `ml/geo.py` (lectura de trazas) y `ml/extract_frames.py` (plan y extracción de fotogramas).
"""
from __future__ import annotations

import csv
import json
import re
import shutil
from datetime import date, datetime
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from app.config import settings
from app.network.segmentation import localizar_en_red
from app.terrain.perfil import CRS_METRICO
from ml import extract_frames as ef
from ml.geo import distancia_acumulada, leer_traza, repartir_en_el_video, traza_sin_hora

ID_PROYECTO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$")
ID_VIDEO = re.compile(r"^V-\d{3,4}$")
ID_FOTOGRAMA = re.compile(r"^V-\d{3,4}_\d{6}$")
LIMITES_HONDURAS = (-89.4, -83.1, 12.9, 16.6)          # lon_min, lon_max, lat_min, lat_max (los mismos de la ficha)


class EvidenciaError(ValueError):
    """Dato inválido al registrar o procesar evidencia; el mensaje es para la persona usuaria."""


def _id_proyecto(pid: str) -> str:
    if not isinstance(pid, str) or not ID_PROYECTO.match(pid):
        raise EvidenciaError("El código del proyecto solo admite letras, números, guion y guion bajo.")
    return pid


def carpeta(pid: str) -> Path:
    return settings.local_dir / "proyectos" / _id_proyecto(pid) / "evidencia"


def leer_registro(pid: str) -> dict:
    ruta = carpeta(pid) / "registro.json"
    if not ruta.exists():
        return {"videos": []}
    return json.loads(ruta.read_text(encoding="utf-8"))


def _guardar_registro(pid: str, reg: dict) -> None:
    c = carpeta(pid)
    c.mkdir(parents=True, exist_ok=True)
    (c / "registro.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")


def _linea_proyecto_m(tramos_proy: gpd.GeoDataFrame):
    return tramos_proy.to_crs(CRS_METRICO).geometry.union_all()


def _resumen_traza(traza: list[dict]) -> dict:
    d = distancia_acumulada(traza)
    lats, lons = [p["lat"] for p in traza], [p["lon"] for p in traza]
    sin_hora = traza_sin_hora(traza)
    return {"puntos": len(traza), "longitud_m": round(d[-1], 0), "duracion_s": None if sin_hora else round(traza[-1]["t"], 1), "sin_hora": sin_hora,
            "bbox": [round(min(lons), 6), round(min(lats), 6), round(max(lons), 6), round(max(lats), 6)]}


# ------------------------------------------------------------------ registro
def validar(datos: dict, cfg: dict, tramos_proy: gpd.GeoDataFrame | None = None) -> dict:
    """Valida un registro de video sin copiar nada. Devuelve {errores, avisos, traza}; se registra solo si `errores` está vacío."""
    r = cfg["evidencia"]["registro"]
    errores: list[str] = []
    avisos: list[str] = []
    traza = None

    video = Path(str(datos.get("ruta_video") or "").strip().strip('"'))
    ruta_traza = Path(str(datos.get("ruta_traza") or "").strip().strip('"'))
    if not str(datos.get("ruta_video") or "").strip():
        errores.append("Falta la ruta del video en tu PC.")
    elif video.suffix.lower() not in r["extensiones_video"]:
        errores.append(f"Formato de video no admitido ({video.suffix or 'sin extensión'}). Admitidos: {', '.join(r['extensiones_video'])}.")
    elif not video.is_file():
        errores.append(f"No se encuentra el video «{video}».")
    elif video.stat().st_size == 0:
        errores.append("El archivo de video está vacío.")
    if not str(datos.get("ruta_traza") or "").strip():
        errores.append("Falta la traza GPS (.gpx o .srt): sin ella los fotogramas no se pueden ubicar en el camino.")
    elif ruta_traza.suffix.lower() not in r["extensiones_traza"]:
        errores.append(f"Formato de traza no admitido ({ruta_traza.suffix or 'sin extensión'}). Admitidos: {', '.join(r['extensiones_traza'])}.")
    elif not ruta_traza.is_file():
        errores.append(f"No se encuentra la traza «{ruta_traza}».")
    else:
        try:
            traza = leer_traza(ruta_traza)
        except Exception as e:                                   # noqa: BLE001 - un archivo ajeno puede fallar de muchas formas; se informa
            errores.append(f"No se pudo leer la traza: {e}")
    if traza:
        lon_min, lon_max, lat_min, lat_max = LIMITES_HONDURAS
        if not all(lon_min <= p["lon"] <= lon_max and lat_min <= p["lat"] <= lat_max for p in traza):
            errores.append("La traza tiene puntos fuera de Honduras: ¿están invertidas latitud y longitud?")
        elif traza[-1]["t"] <= 0:
            errores.append("La traza no avanza (todos sus puntos están en el mismo sitio o tienen la misma hora).")
        elif tramos_proy is not None and not tramos_proy.empty:
            linea = _linea_proyecto_m(tramos_proy)
            pts = gpd.GeoSeries(gpd.points_from_xy([p["lon"] for p in traza], [p["lat"] for p in traza]), crs="EPSG:4326").to_crs(CRS_METRICO)
            dmin = float(pts.distance(linea).min())
            if dmin > r["distancia_max_traza_a_proyecto_m"]:
                errores.append(f"La traza queda a {dmin:,.0f} m del proyecto (máximo {r['distancia_max_traza_a_proyecto_m']} m): ¿es el video de otro lugar?")
        if not errores:
            res = _resumen_traza(traza)
            if res["longitud_m"] < 20:
                avisos.append(f"La traza mide solo {res['longitud_m']:.0f} m: casi no hay recorrido que revisar.")
            if res["sin_hora"]:
                avisos.append("La traza no trae hora en sus puntos. Se SUPONE que el recorrido se hizo a velocidad constante durante todo el video: si hubo paradas, "
                              "o el video no empieza ni termina justo en los extremos de la línea, los fotogramas quedarán mal ubicados. Con GPX, SRT o TCX con hora "
                              "la ubicación es mucho más confiable.")
    if not str(datos.get("grabado_por") or "").strip():
        errores.append("Indica quién grabó el video (procedencia).")
    origen = datos.get("origen")
    if origen not in r["origenes_validos"]:
        errores.append("Indica si el video es «propio» o de «otra_persona».")
    elif origen == "otra_persona" and datos.get("consentimiento") is not True:
        errores.append("Un video de otra persona exige registrar su consentimiento.")
    fecha = str(datos.get("fecha_captura") or "").strip()
    try:
        f = date.fromisoformat(fecha)
        if f > date.today():
            errores.append("La fecha de captura está en el futuro.")
    except ValueError:
        errores.append("La fecha de captura debe tener formato AAAA-MM-DD.")
    cond = datos.get("condiciones")
    if cond not in (None, "") and cond not in r["condiciones_validas"]:
        errores.append(f"Condición no válida ({cond}). Válidas: {', '.join(r['condiciones_validas'])}.")
    if cond in ("lluvia", "noche", "contraluz"):
        avisos.append(f"Condición «{cond}»: la superficie se ve peor y la inspección por fotogramas es menos confiable.")
    return {"errores": errores, "avisos": avisos, "traza": _resumen_traza(traza) if traza and not errores else None}


def registrar(proyecto_id: str, datos: dict, cfg: dict, tramos_proy: gpd.GeoDataFrame | None = None) -> dict:
    v = validar(datos, cfg, tramos_proy)
    if v["errores"]:
        raise EvidenciaError(" ".join(v["errores"]))
    reg = leer_registro(proyecto_id)
    n = 1 + max([int(x["video_id"][2:]) for x in reg["videos"]] or [0])
    vid = f"V-{n:03d}"
    destino = carpeta(proyecto_id) / vid
    destino.mkdir(parents=True, exist_ok=True)
    origen_v, origen_t = Path(str(datos["ruta_video"]).strip().strip('"')), Path(str(datos["ruta_traza"]).strip().strip('"'))
    arch_v, arch_t = f"video{origen_v.suffix.lower()}", f"traza{origen_t.suffix.lower()}"
    shutil.copy2(origen_v, destino / arch_v)
    shutil.copy2(origen_t, destino / arch_t)
    fila = {"video_id": vid, "archivo_video": arch_v, "archivo_traza": arch_t, "nombre_original": origen_v.name, "tamano_mb": round((destino / arch_v).stat().st_size / 1_048_576, 2),
            "fecha_captura": datos["fecha_captura"], "grabado_por": datos["grabado_por"].strip(), "origen": datos["origen"], "consentimiento": datos.get("consentimiento") is True,
            "condiciones": datos.get("condiciones") or None, "notas": (datos.get("notas") or "").strip(), "registrado_en": datetime.now().isoformat(timespec="seconds"),
            "sin_difuminar": True, "traza": v["traza"], "estado": "registrado", "fotogramas": 0, "extraccion": None}
    reg["videos"].append(fila)
    _guardar_registro(proyecto_id, reg)
    return {**fila, "avisos": v["avisos"]}


# ------------------------------------------------------------------ fotogramas
def _duracion_video_s(ruta: Path) -> float | None:
    import cv2

    cap = cv2.VideoCapture(str(ruta))
    if not cap.isOpened():
        cap.release()
        raise EvidenciaError("No se pudo abrir el video: el archivo está dañado o su formato no lo lee OpenCV.")
    fps, n = cap.get(cv2.CAP_PROP_FPS), cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    return n / fps if fps and n and n > 0 else None


def extraer(proyecto_id: str, video_id: str, tramos_proy: gpd.GeoDataFrame, cfg: dict, cada_m: float | None = None, desfase_s: float = 0.0) -> dict:
    """Extrae fotogramas cada `cada_m` metros, los georreferencia con la traza y los asigna al tramo más cercano del proyecto (a menos de la distancia máxima)."""
    e = cfg["evidencia"]["extraccion"]
    if not ID_VIDEO.match(str(video_id)):
        raise EvidenciaError("Código de video no válido.")
    cada_m = e["cada_m_defecto"] if cada_m is None else float(cada_m)
    if not (e["cada_m_minimo"] <= cada_m <= e["cada_m_maximo"]):
        raise EvidenciaError(f"La separación entre fotogramas debe estar entre {e['cada_m_minimo']} y {e['cada_m_maximo']} m.")
    if not np.isfinite(desfase_s) or abs(desfase_s) > 3600:
        raise EvidenciaError("El desfase entre video y GPS debe estar entre −3600 y 3600 s.")
    reg = leer_registro(proyecto_id)
    fila = next((v for v in reg["videos"] if v["video_id"] == video_id), None)
    if fila is None:
        raise EvidenciaError(f"El proyecto no tiene el video {video_id}.")
    base = carpeta(proyecto_id) / video_id
    traza = leer_traza(base / fila["archivo_traza"])
    try:
        duracion = _duracion_video_s(base / fila["archivo_video"])
    except ImportError as exc:
        raise EvidenciaError("Falta OpenCV para leer el video (pip install opencv-python-headless).") from exc
    sin_hora = traza_sin_hora(traza)
    if sin_hora:
        if duracion is None:
            raise EvidenciaError("La traza no trae hora y no se pudo leer la duración del video, así que no hay forma de repartir el recorrido: usa una traza con hora.")
        traza = repartir_en_el_video(traza, duracion)
    planeadas = ef.planificar(traza, cada_m, desfase_s, duracion, prefijo=video_id)
    if not planeadas:
        raise EvidenciaError("Con ese desfase ningún punto de la traza cae dentro del video: revisa el desfase o la traza.")
    if len(planeadas) > e["max_fotogramas_por_video"]:
        raise EvidenciaError(f"Saldrían {len(planeadas)} fotogramas (máximo {e['max_fotogramas_por_video']}): sube la separación entre fotogramas.")
    shutil.rmtree(base / "frames", ignore_errors=True)
    n_ok = ef.extraer_imagenes(base / fila["archivo_video"], planeadas, base)
    hechos = [f for f in planeadas if (base / f["archivo"]).exists()]
    if not hechos:
        raise EvidenciaError("No se pudo leer ningún fotograma del video.")
    df = pd.DataFrame(hechos)
    tm = tramos_proy.to_crs(CRS_METRICO)
    pts = gpd.GeoSeries(gpd.points_from_xy(df["lon"], df["lat"]), crs="EPSG:4326", index=df.index).to_crs(CRS_METRICO)
    loc = localizar_en_red(tm, pts, e["distancia_max_a_via_m"])
    df["tramo_id"] = loc["tramo_id"].values
    df["distancia_a_via_m"] = loc["distancia_m"].round(1).values
    campos = ["frame_id", "archivo", "t_video_s", "lat", "lon", "dist_m", "tramo_id", "distancia_a_via_m"]
    df.to_csv(base / "frames.csv", index=False, columns=campos, encoding="utf-8")
    sin_tramo = int(df["tramo_id"].isna().sum())
    avisos = ["El GPS de un celular tiene 5 a 10 m de error: un fotograma cerca del borde de un tramo puede estar asignado al vecino."]
    if sin_hora:
        avisos.append("La traza no trae hora: los fotogramas se ubicaron suponiendo velocidad constante a lo largo de todo el video. Revisa que cada fotograma esté en el tramo correcto.")
    if sin_tramo:
        avisos.append(f"{sin_tramo} fotograma(s) quedaron sin tramo (a más de {e['distancia_max_a_via_m']} m del camino del proyecto): no se asignan a ninguno.")
    if len(hechos) < len(planeadas):
        avisos.append(f"Se planificaron {len(planeadas)} fotogramas pero solo se pudieron leer {len(hechos)} del video.")
    fila.update({"estado": "fotogramas_extraidos", "fotogramas": len(hechos), "sin_tramo": sin_tramo,
                 "extraccion": {"cada_m": cada_m, "desfase_s": desfase_s, "traza_sin_hora": sin_hora, "en": datetime.now().isoformat(timespec="seconds"), "estado": e.get("estado"), "fuente": e.get("fuente")}})
    _guardar_registro(proyecto_id, reg)
    return {"video_id": video_id, "fotogramas": len(hechos), "planificados": len(planeadas), "escritos": n_ok, "sin_tramo": sin_tramo, "avisos": avisos}


def fotogramas(proyecto_id: str, video_id: str) -> list[dict]:
    """Fotogramas extraídos de un video, en orden de recorrido; tramo_id None = sin tramo."""
    if not ID_VIDEO.match(str(video_id)):
        raise EvidenciaError("Código de video no válido.")
    ruta = carpeta(proyecto_id) / video_id / "frames.csv"
    if not ruta.exists():
        return []
    with open(ruta, encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    out = []
    for r in filas:
        out.append({"frame_id": r["frame_id"], "t_video_s": float(r["t_video_s"]), "lat": float(r["lat"]), "lon": float(r["lon"]), "dist_m": float(r["dist_m"]),
                    "tramo_id": r["tramo_id"] or None, "distancia_a_via_m": float(r["distancia_a_via_m"]) if r["distancia_a_via_m"] else None})
    return out


def ruta_imagen(proyecto_id: str, frame_id: str) -> Path | None:
    """Ruta del JPG de un fotograma, o None si no existe. Valida el código para que no se pueda salir de la carpeta del proyecto."""
    if not ID_FOTOGRAMA.match(str(frame_id)):
        return None
    ruta = carpeta(proyecto_id) / frame_id.split("_")[0] / "frames" / f"{frame_id}.jpg"
    return ruta if ruta.is_file() else None


def resumen(proyecto_id: str) -> dict:
    """Videos registrados, para el dashboard y la ficha."""
    vids = leer_registro(proyecto_id)["videos"]
    fechas = [v["fecha_captura"] for v in vids]
    from app.vision import asistida

    cuenta = asistida.conteo(proyecto_id)
    return {"videos": vids, "n_videos": len(vids), "fotogramas": sum(v.get("fotogramas", 0) for v in vids), "ultima_captura": max(fechas) if fechas else None,
            "fotogramas_marcados": cuenta["revisados"], "marcados_con_dano": cuenta["con_dano"], "marcados_sin_dano": cuenta["sin_dano"],
            "alerta_privacidad": "Los videos están «sin difuminar» (rostros y placas visibles): no los compartas ni los exportes todavía." if vids else None}
