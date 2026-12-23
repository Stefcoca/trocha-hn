# 17 · Flujo de campo con QField

> Propuesta de la sesión del 3-dic-2026, a partir del catálogo de proyectos de OSGeo (QField, QGIS). **Armado y probado en QGIS sin interfaz; NO probado en un celular.**
> Es la forma de capturar la Fase 2 de `docs/11` (inspección visual + mediciones) sin digitar a mano después.

## Qué es y qué no es

- **QField** es una app de campo (Android, iOS, Windows…) que abre proyectos de QGIS. Licencia GPL v2 o superior; la app no cuesta. **QFieldCloud** (sincronización en la nube) es opcional y tiene planes de pago: aquí **no se usa**; se copia la carpeta al celular y se trae de vuelta.
- El paquete lo arma `scripts/campo_exportar.py` desde los tramos que ya calcula la app. **No inventa valores:** las listas de tipos de daño, severidad, superficie y condición salen de `config/condicion.yaml` y `config/evidencia.yaml`.
- No reemplaza la inspección asistida por video (`vision`): son dos formas de llenar las mismas tablas. Si un tramo tiene ambas, se suman (`metodo` las distingue).

## Pasos

| # | Dónde | Qué |
|---|---|---|
| 1 | PC | `python scripts/campo_exportar.py --caso lepaterique` → `salidas/campo/lepaterique/` (necesita QGIS instalado; busca `python-qgis-ltr.bat` en `C:\Program Files\QGIS *`) |
| 2 | PC → celular | copiar **juntos** `campo.gpkg` y `campo_lepaterique.qgz` a una carpeta del celular y abrir el `.qgz` con QField |
| 3 | Celular | en el tramo: «+» en la capa **inspecciones** → el formulario sugiere tramo, carretera, km y superficie; agregar **daños** (tipo, severidad, % afectado) y fotos |
| 4 | Celular | mediciones sueltas (alcantarilla, ancho, cruce de quebrada…) en la capa **mediciones** |
| 5 | celular → PC | traer `campo.gpkg` de vuelta |
| 6 | PC | `python scripts/campo_importar.py ruta/campo.gpkg` → valida y escribe CSV en `salidas/campo/importado/` |
| 7 | PC, a mano | copiar `inspecciones.csv` y `danos.csv` a `data/real/inspecciones/` y `data/real/danos/` y escribir su `FUENTE.json`. El importador **no toca `data/real/`** |

## Qué lleva el formulario

- **inspecciones** (punto): `tramo_id`, `inspeccion_id`, `carretera_id`, `km_ini`, `km_fin`, `fecha`, `superficie`, `metodo` (por defecto `visual`), `espesor_grava_cm` (**medido**), `alcantarillas_requeridas`, y de `docs/11` §2.1: `condicion`, `lluvia_reciente`, `lluvia_mm`, observaciones y foto. Las columnas de `docs/11` §2.3 van a `inspecciones.csv`; el resto, a `inspecciones_extra.csv` (con lat/lon).
- **danos** (tabla hija de la inspección): `tipo`, `severidad`, `extension_pct` (0–100, con restricción), observaciones, foto. El tipo se valida contra la superficie de la inspección.
- **mediciones** (punto): las nueve de `docs/11` §2.4, con valor, unidad, foto y coordenada → `mediciones_campo.csv`. La app **aún no las lee**; se guardan desde la primera visita.
- **tramos** (solo lectura): los 500 m con su ID, para ubicarse.

## Decisiones que son suyas (no las tomé)

- **Criterio de severidad** (`baja`/`media`/`alta`): el formulario solo ofrece las tres; **qué es cada una sigue sin estar definido por escrito** (`docs/11` §2.3, `docs/08`). Definirlo **antes** de salir.
- **Código de inspección:** `INS-AAAAMMDD-<tramo_id>` (ej. `INS-20261203-LEP-001-00000`). Usé la fecha completa y no solo el año del ejemplo de `docs/11` porque las reinspecciones del mismo tramo (antes y después de lluvias) son justo lo valioso y chocarían con el mismo código. Es un supuesto; el código es libre.
- **Qué campos más quiere** (p. ej. estado de cunetas por tramo, ancho de calzada fijo): se agrega en `scripts/qgis_campo_proyecto.py`.

## Límites conocidos (hecho y probado / hecho sin probar / pendiente)

- **Probado** (QGIS 3.34 sin interfaz): el proyecto abre; la relación inspección → daños es válida; el tramo, carretera, km y superficie se rellenan solos al crear un punto sobre un tramo; un punto a ~2 km deja el tramo vacío en vez de asignar uno equivocado; las restricciones rechazan un daño sin tipo; ida y vuelta con un GeoPackage real; los CSV resultantes pasan el validador de la app. Tests: `tests/test_campo.py`.
- **Sin probar en el celular** (`VERIFICAR` con un tramo corto antes de salir): que QField evalúe `overlay_nearest` y las expresiones por defecto igual que QGIS; las fotos (carpeta `DCIM`, rutas relativas); el uso del GPS del celular al crear el punto. Si las expresiones no corren, el tramo se elige a mano de una lista con búsqueda.
- **Radio de asignación al tramo:** ~33 m (`0.0003°` en `scripts/qgis_campo_proyecto.py`), por el error de 5–10 m del GPS del celular. Es un supuesto.
- **Sin mapa base:** el paquete trae solo los tramos. Para campo sin señal falta un mapa base sin conexión (p. ej. MBTiles); queda pendiente.
- **Rango de un tramo corto:** los tramos de cola corta (p. ej. 253 m) llevan su `km_fin` real; la regla «alinear a múltiplos de 500 m» de `docs/11` se cumple por tramo, no por kilómetro redondo.
- Los tramos de `superficie_origen = asumida` (84 vías de OSM sin superficie declarada) llegan con `no_pavimentada` sugerida: **confirmar en campo** y corregir en el formulario. Cambiar el tramo después no vuelve a calcular la superficie.
- **Privacidad:** el GeoPackage trae la red real; queda en `salidas/` (ignorada por git). Las fotos pueden mostrar rostros o placas: no compartirlas.
