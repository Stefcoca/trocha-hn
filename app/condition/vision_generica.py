"""Visión GENÉRICA (Google Cloud Vision): etiquetas generales y OCR de una foto.

NO detecta daños viales (grietas, baches): para eso está el modelo propio de ml/. Se conserva porque sí es
útil para leer rótulos/señales (OCR) y describir fotos de campo. Sin credenciales responde en modo simulado.
"""
from app.config import settings

AVISO = "Cloud Vision genérico no detecta daños de pavimento; usa el modelo propio (ver docs/04_GUIA_ENTRENAMIENTO_MODELO.md)."


def analizar_imagen(contenido: bytes) -> dict:
    if not settings.google_application_credentials:
        return {"modo": "simulado", "aviso": AVISO, "etiquetas": [], "texto": "", "bytes": len(contenido)}
    from google.cloud import vision  # dependencia opcional

    cliente = vision.ImageAnnotatorClient()
    res = cliente.annotate_image({
        "image": {"content": contenido},
        "features": [{"type_": vision.Feature.Type.LABEL_DETECTION, "max_results": 10},
                     {"type_": vision.Feature.Type.TEXT_DETECTION}],
    })
    return {"modo": "cloud_vision", "aviso": AVISO,
            "etiquetas": [{"descripcion": l.description, "puntaje": round(l.score, 3)} for l in res.label_annotations],
            "texto": res.text_annotations[0].description if res.text_annotations else "", "bytes": len(contenido)}
