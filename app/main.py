from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app import api
from app.config import settings

SIN_CONSTRUIR = """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>Activos viales</title></head>
<body style="font-family: 'Segoe UI', sans-serif; max-width: 40rem; margin: 3rem auto; padding: 0 1rem">
<h1>Activos viales</h1>
<p>La API funciona (documentación en <a href="/docs">/docs</a>), pero la interfaz todavía no está construida.</p>
<p>Para construirla: <code>cd frontend</code>, <code>npm install</code> y <code>npm run build</code>. Luego recarga esta página.</p>
<p>Para trabajar en la interfaz con recarga en vivo: <code>npm run dev</code> (puerto 5173).</p>
</body></html>"""


def montar_web(aplicacion: FastAPI, dist_dir: Path) -> str:
    """Sirve la interfaz (frontend/dist, generada con `npm run build`) en «/». Si no existe, o está a medias (sin index.html), «/» explica
    cómo construirla en lugar de dar un error; la API sigue funcionando. Devuelve «frontend» o «sin_construir»."""
    if (dist_dir / "index.html").exists():
        aplicacion.mount("/", StaticFiles(directory=dist_dir, html=True), name="frontend")
        return "frontend"

    @aplicacion.get("/", include_in_schema=False)
    def sin_construir() -> HTMLResponse:
        return HTMLResponse(SIN_CONSTRUIR)

    return "sin_construir"


app = FastAPI(title="Gestión de activos viales y planificación de inversión (maqueta)", version="0.2.0")
app.include_router(api.router)
montar_web(app, settings.frontend_dist_dir)
