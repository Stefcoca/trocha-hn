# 00 · Léeme primero

> **Para retomar el trabajo:** abre [05 · Plan maestro](05_PLAN_DE_TRABAJO.md). Dice en qué etapa estamos y qué indicadores faltan
> para darla por terminada. El detalle de cada pendiente (códigos P, D, R, T, L) está en [09](09_PENDIENTES_Y_PASOS_PC.md).

## Qué es esto

Una **maqueta funcional** de un sistema de gestión de activos viales y planificación de inversión para Honduras.
Todo gira alrededor del **tramo** (pedazo de carretera de 500 m con ID): cada módulo le escribe indicadores y la
priorización los combina.

> **Descargo.** Es una herramienta de **apoyo a la decisión**. No sustituye el criterio ni la responsabilidad del
> ingeniero o la autoridad que decide. Hoy funciona con **datos ficticios** y con pesos, umbrales y costos **supuestos**.

## Qué hace hoy (con datos de maqueta)

- Parte la red en tramos y calcula qué tramos dependen de cuáles.
- Índice de condición (pavimentada y no pavimentada) → tratamiento recomendado por reglas → costo.
- Beneficiarios, escuelas, salud y área productiva por tramo.
- Riesgo climático por escenario y tamizaje ambiental.
- Priorización explicable y «qué alcanza» con un presupuesto.
- Ciclo del proyecto con puertas de aprobación.
- Vulnerabilidad por municipio, con análisis de sensibilidad.
- Inventario que dice qué dato es MAQUETA y cuál ya es REAL.

## Qué NO es todavía

- No tiene **ningún dato real**. La red, las comunidades y los municipios son inventados.
- **Ningún costo, peso ni umbral está validado** (lista completa en [07](07_PREGUNTAS_ABIERTAS.md)).
- **No hay modelo de visión entrenado.** Está el pipeline; falta grabar, etiquetar y entrenar ([04](04_GUIA_ENTRENAMIENTO_MODELO.md)).
- El tamizaje ambiental **no es** una categorización legal.

## Cómo está organizado

| Carpeta | Contenido |
|---|---|
| `app/` | Lógica por módulo: `network`, `condition`, `costs`, `prioritization`, `impact`, `climate`, `lifecycle`, `vulnerability`, `norms`, `data` |
| `config/` | **Todo lo ajustable** (pesos, umbrales, costos, reglas) en YAML, cada cosa con su `estado` y `fuente` |
| `data/sample/` | Datos ficticios de maqueta |
| `data/real/` | Aquí van tus datos reales (**no se suben a git**) |
| `data/catalog/` | Catálogo de datos y de normativas (versión máquina) |
| `ml/` | Pipeline de visión por computador |
| `scripts/` | Ingesta, exportación, Google Earth Engine, generación de docs |
| `frontend/` | Interfaz (React + TypeScript + Fluent UI): puntos de estudio y red general (mapa, prioridad, vulnerabilidad, zona, datos) |
| `docs/` | Esta documentación |

## Primeros pasos desde tu PC

```bash
git clone <tu-repo> && cd Maqueta_Ejecuci-n
git checkout claude/dreamy-carson-hwdzny
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -q                                              # debe pasar todo
uvicorn app.main:app --reload                          # abrir http://localhost:8000
```

Desde el teléfono en la misma wifi: `uvicorn app.main:app --host 0.0.0.0` y abrir `http://IP-de-tu-PC:8000`.

## En qué orden avanzar

El orden y los criterios de «hecho» viven **solo** en [05 · Plan maestro](05_PLAN_DE_TRABAJO.md), por etapas con indicadores:
**E0** base sana → **E1** decidir y elegir el sitio → **E2** contexto real del Caso A → **E3** campo y evidencia → **E4** relieve, clima y costos →
**E5** caso cerrado y contraste → **E6** motor de escenarios → **E7** visión por computador (en paralelo) → **E8** abrir al público.
La lista de datos «que desbloquean casi todo» (red vial, límites, población, escuelas y salud, áreas protegidas) está en el Anexo A de 05.

## Cómo se reemplaza un dato de maqueta por uno real

1. Copia el archivo (shapefile completo, GeoPackage, GeoJSON o CSV) a `data/real/<dataset>/`.
2. Si las columnas tienen otros nombres, decláralo en `config/mapeo_columnas.yaml` (trae ejemplos).
3. Recarga la app. En *Datos y normativas* verás **REAL**, o los errores exactos si no validó (y la app sigue con la maqueta).

Para ver los errores en la terminal: `python scripts/ingest.py <dataset> <archivo> --solo-validar`.

## Google Earth Engine (opcional, aún sin adaptador)

La app **nunca** depende de Earth Engine en vivo. El script que calculaba estadísticas por tramo (`gee_tramo_stats.py`) se **retiró el 16-dic-2026**: la lluvia es del entorno (la vía) y hoy sale de Open-Meteo con `python scripts/adquirir.py --solo open_meteo_lluvia`.

- Pendiente, bosque, agua, población y NDVI por tramo quedan para un adaptador de Earth Engine (fase 3 de `docs/20_ARQUITECTURA_DE_DATOS.md`). El relieve ya no pasa por Earth Engine: `scripts/gee_dem.py` se retiró el 16-dic-2026 y lo reemplaza el adaptador `copernicus_dem` (mismo GLO-30, sin cuenta).
- Con cuenta: `pip install -r requirements-gee.txt`, `earthengine authenticate`, proyecto de Google Cloud registrado.
- **Licencia:** gratuito para uso no comercial/investigación con cuota mensual; el **uso comercial (consultoría de pago)
  requiere plan de pago**. VERIFICAR términos y cuotas vigentes antes de usarlo en un trabajo remunerado.
- **Las llamadas reales a GEE no se han probado con credenciales**; los IDs de colección hay que confirmarlos.

## Qué sirve y qué no de las imágenes

| Fuente | Sirve para | No sirve para |
|---|---|---|
| Sentinel-2 (10 m) | Erosión y deslizamientos grandes, vegetación sobre la vía, inundación, cambio de uso | **Baches y grietas** (son más pequeños que un píxel) |
| Fotos/video desde vehículo + modelo propio | Daños de la superficie de rodadura | Contexto territorial |
| Cloud Vision genérico | Leer rótulos (OCR), etiquetas generales | **Daños viales** |

## Vulnerabilidad nacional: qué pide

La pestaña *Vulnerabilidad* muestra municipios **ficticios**. Para hacerla real, en este orden:

1. Límites de los 298 municipios con código (`limites_admin`).
2. Una tabla `indicadores_municipales.csv` con `codigo` y `poblacion`, y los indicadores que vayas consiguiendo:
   pobreza/NBI y analfabetismo (INE), IDH municipal (PNUD), amenazas (COPECO, INFORM 2018), tiempos de viaje (se pueden calcular).
3. El índice se calcula con lo que haya y **avisa de lo que falta**.

Distingue dos cosas: **vulnerable** (situación social) y **prioridad de inversión vial**
(vulnerabilidad × brecha de accesibilidad × costo-eficiencia). Un municipio puede ser muy vulnerable y no ser donde un camino rinde más.

## Decisiones pendientes (tuyas)

| Decisión | Valor por defecto puesto | Dónde se cambia |
|---|---|---|
| Longitud del tramo | 500 m | `config/general.yaml` |
| Radio de influencia de una comunidad | 2 km | `config/general.yaml` |
| Punto «origen» de la red (mercado/cabecera) | Cabecera ficticia | `config/general.yaml` |
| Pesos de priorización | 30/20/12/12/8/8/10 (supuestos) | `config/priorizacion.yaml` |
| Multiplicar por necesidad de condición | Sí, piso 0.3 | `config/priorizacion.yaml` |
| Mantenimiento rutinario fuera del ranking | Sí | `config/priorizacion.yaml` |
| Presupuesto de ejemplo | L 25 millones | `config/priorizacion.yaml` |
| Pesos de las dimensiones de vulnerabilidad | 35/30/25/10 (supuestos) | `config/vulnerabilidad.yaml` |
| Sitio de estudio | Sin definir. Dos caminos de 3 a 10 km en una misma zona | Criterio único en [12](12_GUIA_PASO_A_PASO_DOS_CASOS.md), Parte A2 |
| **Licencia del código** | Decidido el 14-dic-2026: Apache-2.0 para el código y CC BY 4.0 para la documentación ([LICENSE](../LICENSE), [LICENSE-docs](../LICENSE-docs.md), [NOTICE](../NOTICE)) | Hecho |
| Base de datos | Archivos locales; Supabase/PostGIS preparado y **no probado** | `.env` |
| Formato de intercambio con tu sistema de planos | Propuesta «paquete de diseño» v0.1 | [01](01_ARQUITECTURA.md) |
| Arquitectura del detector (licencia) | Ultralytics YOLO (AGPL-3.0; VERIFICAR implicaciones si el producto es cerrado) | [04](04_GUIA_ENTRENAMIENTO_MODELO.md) |

## Código abierto y datos

- Se puede publicar **el código, la metodología y los datos de maqueta**.
- **Tus datos reales no se publican**: `data/real/` está excluido de git.
- Los datos de terceros **conservan su licencia** (p. ej. OpenStreetMap: ODbL, exige atribución y compartir igual — VERIFICAR alcance para tu caso).
- **Nunca** publicar datos de hogares o personas: solo agregados (por comunidad, tramo o municipio).
- Fotos de campo: difuminar rostros y placas antes de compartir ([06](06_PILOTOS_Y_VALIDACION.md)).

## Índice de documentos

| Doc | Para qué |
|---|---|
| [01 Arquitectura](01_ARQUITECTURA.md) | Cómo está hecho y por qué |
| [02 Catálogo de datos](02_CATALOGO_DATOS.md) | Qué datos conseguir, dónde y en qué formato |
| [03 Normativas y metodologías](03_NORMATIVAS_Y_METODOLOGIAS.md) | En qué se apoya (o debería apoyarse) cada regla |
| [04 Guía de entrenamiento](04_GUIA_ENTRENAMIENTO_MODELO.md) | Del video al modelo, paso a paso |
| **[05 Plan maestro](05_PLAN_DE_TRABAJO.md)** | **Empezar aquí:** etapas, indicadores de cierre y orden de trabajo |
| [06 Pilotos y validación](06_PILOTOS_Y_VALIDACION.md) | Cómo demostrar que funciona, y colaboradores |
| [07 Preguntas abiertas](07_PREGUNTAS_ABIERTAS.md) | Todo lo supuesto, como preguntas para revisores |
| [08 Borrador de tratamientos](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md) | Daños y tratamientos de caminos no pavimentados |
| [09 Pendientes](09_PENDIENTES_Y_PASOS_PC.md) | Detalle de cada pendiente por código (P, D, R, T, L) |
| [10 Objetivo y escenarios](10_OBJETIVO_Y_ESCENARIOS.md) | La idea madre del proyecto |
| [11 Manual de datos](11_MANUAL_DE_DATOS_CASO_REAL.md) | Qué datos, con qué columnas y de dónde, para un caso real |
| [12 Guía paso a paso](12_GUIA_PASO_A_PASO_DOS_CASOS.md) | La secuencia de acciones para dos casos funcionales, **incluido cómo elegir el sitio** |
| [13 Guía de campo (PDF)](13_GUIA_DE_CAMPO.pdf) | Cómo grabar y medir en campo, con ejemplos sencillos |
| [15 Hoja de campo](15_HOJA_DE_CAMPO_ENTRENAMIENTO.html) · [16 Etiquetas](16_LISTA_DE_ETIQUETAS.md) | Material para el campo y el entrenamiento |
