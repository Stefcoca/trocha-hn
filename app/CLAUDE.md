# app/CLAUDE.md · Back y análisis

Reglas generales: `../CLAUDE.md`. Mapa de zonas: `../docs/01_ARQUITECTURA.md`. Datos: `data/CLAUDE.md`.

## Back (`main.py`, `api.py`, `pipeline.py`)
- La API solo arma respuestas; el cálculo vive en los módulos y lo orquesta `pipeline.py`.
- No cambiar direcciones ni forma de las respuestas sin revisar `frontend/src/api/types.ts`.
- Todo valor que sale lleva su fuente; lo ausente va vacío, nunca 0.

## Análisis (`condition`, `costs`, `maintenance`, `prioritization`, `impact`, `climate`, `terrain`, `vulnerability`)
- Funciones sobre tablas en el CRS métrico (EPSG:32616), sin rutas de API ni lectura de archivos propios.
- Umbrales, pesos y costos van en `config/*.yaml`, con `estado` y `fuente`.
- Cada cambio de lógica lleva prueba en `tests/`, incluidos los casos límite.
