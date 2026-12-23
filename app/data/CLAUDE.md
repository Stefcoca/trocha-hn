# app/data/CLAUDE.md · Datos

Vale también para `app/adquisicion/` y `app/publicacion/`. Reglas generales: `../../CLAUDE.md`.
Diseño: `../../docs/19_DATOS_POR_MUNICIPIO.md` y `../../docs/20_ARQUITECTURA_DE_DATOS.md`.

- Los datos reales nunca entran a git ni a las pruebas.
- Cada dataset real lleva su `FUENTE.json`.
- Una fuente nueva es un módulo en `adquisicion/fuentes/`, registrado en su `__init__.py`.
- Las pruebas corren sin red y con datos sintéticos.
- Publicar pasa por `publicacion/puerta.py`, cerrada por defecto.
- No tocar la verificación TLS.
