<!-- GENERADO por scripts/render_docs.py — no editar a mano; editar el YAML y regenerar -->


# 02 · Catálogo de datos

Qué datos necesita el sistema, **de dónde salen, cómo pedirlos y en qué formato dejarlos**. La versión que lee la app es `data/catalog/datasets.yaml`; este documento se genera desde ahí.

## Cómo leer este catálogo

- **Datasets internos** (parte A): los archivos que la app lee. Hoy todos son **MAQUETA** (`data/sample/`). Cuando pongas uno real en `data/real/<dataset>/`, la app lo valida y lo usa (pantalla *Datos y normativas*).
- **Fuentes** (parte B): de dónde sale cada dato en el mundo real, con alternativa internacional.
- **Google Earth Engine** (parte C): atajo para lluvia, relieve, cobertura y población sin descargar rásters.
- **Prioridad**: *imprescindible* = sin esto el módulo no dice nada real; *deseable* = mejora el análisis.

### Qué significa «verificación»

Esta base se preparó en noviembre de 2026 con búsquedas web, **sin poder abrir los sitios** (el entorno de trabajo no tenía salida a esos dominios). Por eso cada fuente dice una de tres cosas:

| Marca | Significa |
|---|---|
| `encontrado_en_busqueda` | El nombre o la URL apareció en resultados de búsqueda. No se abrió la página. |
| `conocimiento_general` | Dato ampliamente conocido, no comprobado en esta sesión (se indica la confianza). |
| `VERIFICAR` | No se pudo confirmar. Es una pista, no un hecho. |

**Antes de citar cualquier fuente en un informe, ábrela desde tu PC y confírmala.**

### Sistemas de coordenadas (CRS)

El formato interno es **EPSG:4326** (lat/lon WGS84). La ingesta reproyecta sola si el archivo trae su `.prj`. Códigos confirmados en la base EPSG (cuál usa cada institución hay que verlo en su `.prj`: VERIFICAR):

| EPSG | Nombre | Cuándo aparece |
|---|---|---|
| 4326 | WGS 84 geográficas | GPS, OSM, productos globales |
| 32616 | WGS 84 / UTM 16N | Casi todo Honduras (oeste de 84°W). Es el CRS métrico de la app |
| 32617 | WGS 84 / UTM 17N | Extremo oriental (parte de Gracias a Dios) |
| 26716 | NAD27 / UTM 16N | Cartografía antigua (hojas 1:50,000). Confundirlo con WGS84 desplaza ~200 m |
| 31970 | SIRGAS 2000 / UTM 16N | Equivalente práctico a WGS84 para este uso |

No se pudo confirmar cuál es el marco geodésico oficial vigente de Honduras ni la existencia de una realización nacional de SIRGAS: **VERIFICAR** con el Instituto de la Propiedad.

---

## A. Datasets internos (lo que la app lee)

| Dataset | Geometría | Módulos | Archivo de maqueta | Carpeta para el dato real |
|---|---|---|---|---|
| `red_vial` | LineString | red, costos, priorizacion | `data/sample/red_vial.geojson` | `data/real/red_vial/` |
| `comunidades` | Point | impacto, priorizacion | `data/sample/comunidades.geojson` | `data/real/comunidades/` |
| `localidades` *(opcional)* | Point | impacto | `data/sample/localidades.geojson` | `data/real/localidades/` |
| `otros_lugares` *(opcional)* | Point | impacto | `data/sample/otros_lugares.geojson` | `data/real/otros_lugares/` |
| `escuelas` | Point | impacto | `data/sample/escuelas.geojson` | `data/real/escuelas/` |
| `centros_salud` | Point | impacto | `data/sample/centros_salud.geojson` | `data/real/centros_salud/` |
| `puntos_interes` *(opcional)* | Point | impacto | `data/sample/puntos_interes.geojson` | `data/real/puntos_interes/` |
| `zonas_productivas` | Polygon | impacto, priorizacion | `data/sample/zonas_productivas.geojson` | `data/real/zonas_productivas/` |
| `areas_protegidas` | Polygon | ambiente | `data/sample/areas_protegidas.geojson` | `data/real/areas_protegidas/` |
| `bosque` | Polygon | ambiente | `data/sample/bosque.geojson` | `data/real/bosque/` |
| `cauces` | LineString | clima, ambiente | `data/sample/cauces.geojson` | `data/real/cauces/` |
| `amenazas` | Polygon | clima | `data/sample/amenazas.geojson` | `data/real/amenazas/` |
| `clima_grilla` | Point | clima | `data/sample/clima_grilla.geojson` | `data/real/clima_grilla/` |
| `limites_admin` | Polygon | red, reportes | `data/sample/limites_admin.geojson` | `data/real/limites_admin/` |
| `indicadores_municipales` | tabla | vulnerabilidad | `data/sample/indicadores_municipales.csv` | `data/real/indicadores_municipales/` |
| `anios_indicadores` *(opcional)* | tabla | vulnerabilidad | `data/sample/anios_indicadores.csv` | `data/real/anios_indicadores/` |
| `inform_municipal` *(opcional)* | tabla | vulnerabilidad | `data/sample/inform_municipal.csv` | `data/real/inform_municipal/` |
| `inspecciones` | tabla | condicion | `data/sample/inspecciones.csv` | `data/real/inspecciones/` |
| `danos` | tabla | condicion | `data/sample/danos.csv` | `data/real/danos/` |
| `proyectos` | tabla | ciclo | `data/sample/proyectos.json` | `data/real/proyectos/` |
| `estadisticas_tramo` *(opcional)* | tabla | clima, ambiente, impacto | `data/sample/estadisticas_tramo.csv` | `data/real/estadisticas_tramo/` |
| `cobertura_via` *(opcional)* | tabla | ambiente, clima | `data/sample/cobertura_via.csv` | `data/real/cobertura_via/` |

### Esquema mínimo de columnas

Columnas con `?` son opcionales. Si tu archivo usa otros nombres, decláralo en `config/mapeo_columnas.yaml`.

#### `red_vial` — Red vial (ejes de carretera)

> Una línea por carretera, digitalizada desde el origen (km 0) hacia el final. Los tramos se generan solos.

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `carretera_id` | str (único) | — | Código único de la carretera/ramal (se usa en inspecciones y proyectos) |
| `nombre` | str | — | Nombre de la vía |
| `superficie` | str | pavimentada, no_pavimentada | Tipo de superficie de rodadura |
| `jerarquia` | str | troncal, ramal | Papel en la red |
| `clasificacion`? | str | — | Clasificación oficial (principal, secundaria, vecinal...) |
| `ancho_m`? | float | — | Ancho de calzada en metros |
| `tpda`? | float | — | Tránsito promedio diario anual (veh/día) |

#### `comunidades` — Comunidades / centros poblados con población

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `nombre` | str | — | Nombre de la aldea/caserío |
| `poblacion` | int | — | Habitantes |
| `viviendas`? | int | — | Número de viviendas |

#### `localidades` — Localidades (aldeas y caseríos) con nombre y ubicación

> OPCIONAL y sin maqueta. Sirve para ver dónde hay gente aunque todavía no se tenga su población. Si hay población, el dataset `comunidades` es el que alimenta los cálculos de beneficiarios.

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `nombre` | str | — | Nombre de la aldea o caserío |
| `poblacion`? | int | — | Habitantes, si se conocen (si no, se deja vacío: nunca se inventa) |
| `poblacion_fuente`? | str | — | De dónde sale la población y si es estimación (p. ej. «Estimación WorldPop 2025 (no es censo)»); se muestra junto al número |

#### `otros_lugares` — Otros lugares de la zona (comercios, oficinas, servicios) sin verificar

> OPCIONAL y sin maqueta. Solo se muestra en el mapa como contexto (lo que se ve en un mapa comercial): NO alimenta ningún cálculo ni la cobertura de servicios. Sin verificar en campo; cobertura parcial en zonas rurales.

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `nombre` | str | — | Nombre del lugar |
| `categoria`? | str | — | Categoría de la fuente (p. ej. pharmacy_and_drug_store); va tal cual, en inglés |
| `confianza`? | float | — | Confianza que da la fuente al lugar, de 0 a 1 |

#### `escuelas` — Centros educativos

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `nombre` | str | — | Nombre del centro educativo |
| `nivel`? | str | — | Prebásica, básica, media... |

#### `centros_salud` — Establecimientos de salud

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `nombre` | str | — | Nombre del establecimiento |
| `tipo`? | str | — | Tipo de establecimiento según la Secretaría de Salud |

#### `puntos_interes` — Puntos de interés de la zona (farmacias, clínicas, mercados, centros de acopio, albergues)

> OPCIONAL. Alimenta el análisis de la zona (cobertura de servicios por comunidad). Escuelas y centros de salud públicos tienen su propio dataset. La maqueta trae puntos FICTICIOS.

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `nombre` | str | — | Nombre del lugar |
| `tipo` | str | — | farmacia | clinica | mercado | acopio | albergue (los tipos que se analizan están en config/servicios_zona.yaml) |

#### `zonas_productivas` — Zonas / parcelas productivas

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `cultivo` | str | — | Cultivo o uso productivo (cafe, granos_basicos, hortalizas, ganaderia...) |
| `nombre`? | str | — | Nombre de la zona |

#### `areas_protegidas` — Áreas protegidas (con zonificación)

> Si la capa oficial no trae zonificación, cargar todo como 'amortiguamiento' y pedir la zonificación al ICF.

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `nombre` | str | — | Nombre del área protegida |
| `zona` | str | nucleo, amortiguamiento | Zona de manejo |
| `categoria`? | str | — | Categoría de manejo (parque nacional, reserva biológica...) |

#### `bosque` — Cobertura boscosa

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `tipo`? | str | — | Tipo de bosque (latifoliado, conífera, mixto...) |

#### `cauces` — Red hídrica (ríos y quebradas)

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `nombre`? | str | — | Nombre del río o quebrada |
| `orden`? | int | — | Orden de corriente (Strahler) si existe |

#### `amenazas` — Zonas de amenaza (inundación y deslizamiento)

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `tipo` | str | inundacion, deslizamiento | Tipo de amenaza |
| `nivel` | str | baja, media, alta | Nivel de amenaza/susceptibilidad |

#### `clima_grilla` — Grilla de clima y relieve (puntos que resumen rásters)

> Se genera con scripts/raster_a_grilla.py a partir de CHIRPS + DEM. La maqueta trae valores inventados.

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `lluvia_anual_mm` | float | — | Precipitación media anual (mm) |
| `lluvia_max_24h_mm` | float | — | Precipitación máxima en 24 h representativa (mm), p. ej. período de retorno 10–25 años |
| `pendiente_pct` | float | — | Pendiente media del terreno alrededor (%) |

#### `limites_admin` — Límites municipales

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `codigo` | str (único) | — | Código oficial del municipio (INE, 4 dígitos: departamento + municipio) |
| `municipio` | str | — | Nombre del municipio |
| `departamento` | str | — | Nombre del departamento |

#### `indicadores_municipales` — Indicadores por municipio (vulnerabilidad)

> Solo 'codigo' y 'poblacion' son obligatorios: el índice se calcula con los indicadores que haya y avisa de los que faltan.

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `codigo` | str (único) | — | Código del municipio (igual que en limites_admin) |
| `poblacion` | float | — | Población del municipio |
| `pobreza_nbi_pct`? | float | — | % de hogares con al menos una necesidad básica insatisfecha |
| `analfabetismo_pct`? | float | — | % de población de 15+ años que no sabe leer ni escribir |
| `ingreso_per_capita_hnl`? | float | — | Ingreso per cápita mensual (HNL) |
| `desempleo_pct`? | float | — | Tasa de desempleo o subempleo (%) |
| `tiempo_salud_min`? | float | — | Tiempo medio de viaje al establecimiento de salud más cercano (min) |
| `tiempo_escuela_min`? | float | — | Tiempo medio de viaje a un centro de educación media (min) |
| `tiempo_cabecera_min`? | float | — | Tiempo medio de viaje a la cabecera o mercado (min) |
| `red_no_pavimentada_pct`? | float | — | % de la red vial del municipio sin pavimentar |
| `red_mal_estado_pct`? | float | — | % de la red vial en mal o muy mal estado |
| `amenaza_deslizamiento_pct`? | float | — | % del territorio con amenaza media-alta de deslizamiento |
| `amenaza_inundacion_pct`? | float | — | % del territorio con amenaza media-alta de inundación |
| `sequia_indice`? | float | — | Índice de sequía 0–1 (p. ej. frecuencia de años secos) |
| `lluvia_extrema_mm`? | float | — | Lluvia máxima diaria representativa (mm) |
| `area_cafe_pct`? | float | — | % del territorio con café |
| `empleo_agricola_pct`? | float | — | % de ocupados en agricultura |
| `km_red_vial`? | float | — | Km de red vial inventariada en el municipio |
| `costo_brecha_vial_hnl`? | float | — | Costo estimado de llevar la red en mal estado a condición aceptable (HNL) |

#### `anios_indicadores` — Año de referencia y fuente de cada indicador municipal

> OPCIONAL. Permite mostrar la antigüedad de cada dato y calcular el indicador de confianza. La maqueta trae años FICTICIOS.

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `campo` | str (único) | — | Nombre del campo en indicadores_municipales (p. ej. pobreza_nbi_pct) |
| `anio` | int | — | Año de referencia del dato (si es un rango, el último año) |
| `fuente`? | str | — | Institución o documento de donde sale el dato |
| `nota`? | str | — | Advertencias sobre el dato (p. ej. el año no coincide con la fuente citada) |

#### `inform_municipal` — Índices INFORM por municipio (para comparar con el ranking propio)

> OPCIONAL. Se usa SOLO para comparar y validar el ranking de vulnerabilidad propio; no entra al índice. La maqueta trae valores FICTICIOS.

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `codigo` | str (único) | — | Código del municipio (igual que en limites_admin; en datos reales, 4 dígitos) |
| `riesgo_actual` | float | — | Índice de riesgo INFORM actual (0–10; mayor = más riesgo) |
| `riesgo_2050_optimista`? | float | — | Riesgo a mediados de siglo, escenario optimista |
| `riesgo_2050_pesimista`? | float | — | Riesgo a mediados de siglo, escenario pesimista |
| `riesgo_2090_optimista`? | float | — | Riesgo a finales de siglo, escenario optimista |
| `riesgo_2090_pesimista`? | float | — | Riesgo a finales de siglo, escenario pesimista |
| `peligro_exposicion`? | float | — | Dimensión de peligro y exposición actual (0–10) |
| `vulnerabilidad`? | float | — | Dimensión de vulnerabilidad (0–10) |
| `capacidad_respuesta`? | float | — | Dimensión de capacidad de respuesta (0–10); VERIFICAR el sentido (¿más alto = más capacidad o más carencia?) |
| `rango`? | float | — | Posición en el ranking INFORM (1 = el municipio con más riesgo) |

#### `inspecciones` — Inspecciones de condición (encabezado)

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `inspeccion_id` | str (único) | — | Identificador de la inspección |
| `carretera_id` | str | — | Carretera inspeccionada (debe existir en red_vial) |
| `km_ini` | float | — | Abscisa inicial (km desde el origen de la carretera) |
| `km_fin` | float | — | Abscisa final (km) |
| `fecha` | fecha | — | Fecha de inspección AAAA-MM-DD |
| `superficie` | str | pavimentada, no_pavimentada | Superficie observada |
| `metodo` | str | visual, modelo_vision, mixto | Cómo se obtuvo |
| `espesor_grava_cm`? | float | — | Espesor de grava remanente (solo no pavimentada) |
| `alcantarillas_requeridas`? | int | — | Alcantarillas nuevas o a reemplazar |

#### `danos` — Daños observados por inspección

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `inspeccion_id` | str | — | Inspección a la que pertenece |
| `tipo` | str | — | Tipo de daño (ver config/condicion.yaml) |
| `severidad` | str | baja, media, alta | Severidad |
| `extension_pct` | float | — | % de la longitud inspeccionada afectada (0–100) |

#### `proyectos` — Proyectos y su ciclo

> Ver estructura en data/sample/proyectos.json. Las aprobaciones hechas en la app se guardan en data/local/.

#### `estadisticas_tramo` — Estadísticas por tramo calculadas fuera de la app (Google Earth Engine u otro SIG)

> OPCIONAL y sin maqueta. Lo produce el adaptador open_meteo_lluvia (python scripts/adquirir.py --solo open_meteo_lluvia): lluvia por entorno (la vía). Pendiente, bosque, agua, población y NDVI no tienen productor desde que se retiró scripts/gee_tramo_stats.py (16-dic-2026). Cobertura y pérdida de bosque tienen productor propio: cobertura_via (adaptador ee_cobertura); la app los une a cada tramo en app/pipeline.py sin reescribir este archivo, y un valor que ya esté aquí se conserva. La app nunca llama a GEE en vivo.

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `tramo_id` | str (único) | — | ID del tramo tal como lo genera la app (carretera-abscisa) |
| `lluvia_anual_mm`? | float | — | Lluvia media anual DEL ENTORNO (la vía, entorno_id), no del tramo de 500 m (sustituye a la grilla) |
| `lluvia_max_24h_mm`? | float | — | Promedio de las máximas diarias anuales DEL ENTORNO (la vía), ~2-3 años de retorno, no un extremo (sustituye a la grilla) |
| `entorno_id`? | str | — | Vía (carretera_id) de la que sale el valor de lluvia: el clima es del entorno y sus tramos lo heredan |
| `pendiente_pct`? | float | — | Pendiente media del terreno en el buffer (sustituye a la grilla) |
| `pendiente_max_pct`? | float | — | Pendiente máxima en el buffer (informativo) |
| `bosque_pct`? | float | — | % del buffer con cobertura arbórea (informativo) |
| `perdida_bosque_pct`? | float | — | % del buffer con pérdida de bosque registrada (informativo) |
| `agua_pct`? | float | — | % del buffer con agua superficial alguna vez detectada (informativo) |
| `poblacion_buffer`? | float | — | Población estimada dentro del buffer (informativo) |
| `ndvi`? | float | — | NDVI mediano reciente en el buffer (informativo) |

#### `cobertura_via` — Cobertura del suelo y pérdida de bosque en el entorno de cada vía (Earth Engine, calculado fuera de la app)

> OPCIONAL y sin maqueta. Lo produce el adaptador ee_cobertura (python scripts/adquirir.py --solo ee_cobertura), que consulta Earth Engine UNA vez y deja el resultado aquí; la app nunca llama a Earth Engine en vivo. Es un valor por VÍA (entorno), heredado por sus tramos. Uso no comercial. WorldCover es de 2021 y Hansen llega a 2025: no se comparan como si fueran la misma fecha. La app une bosque_pct y perdida_bosque_pct a cada tramo como información (no cambian alertas, priorización ni índices); las demás columnas todavía no las consume ningún módulo.

| Columna | Tipo | Valores permitidos | Descripción |
|---|---|---|---|
| `tramo_id` | str (único) | — | ID del tramo tal como lo genera la app (carretera-abscisa) |
| `entorno_id` | str | — | Vía (carretera_id) de la que sale el valor: el entorno es la vía y sus tramos de 500 m lo heredan |
| `bosque_pct` | float | — | % del entorno de la vía clasificado como arbolado en ESA WorldCover v200 (2021, 10 m). No es lo mismo que copa_2000_pct (otra fuente, otro año) |
| `matorral_pct` | float | — | % del entorno clasificado como matorral (WorldCover) |
| `pastizal_pct` | float | — | % del entorno clasificado como pastizal (WorldCover) |
| `cultivo_pct` | float | — | % del entorno clasificado como cultivo (WorldCover). Subestima el cultivo de pequeños productores |
| `construido_pct` | float | — | % del entorno clasificado como construido (WorldCover) |
| `suelo_desnudo_pct` | float | — | % del entorno clasificado como suelo desnudo o vegetación escasa (WorldCover) |
| `agua_permanente_pct` | float | — | % del entorno clasificado como cuerpo de agua permanente (WorldCover). No es el agua «alguna vez detectada» de estadisticas_tramo |
| `otras_clases_pct` | float | — | % de las clases restantes de WorldCover (nieve, humedal, manglar, musgo): casi siempre 0 en Honduras |
| `copa_2000_pct` | float | — | % del entorno con copa arbórea del año 2000 igual o mayor al umbral declarado en municipio.yaml (Hansen/UMD, 30 m) |
| `perdida_bosque_pct` | float | — | % del entorno que tenía copa arbórea (≥ umbral) en 2000 y la perdió desde el año declarado en municipio.yaml (Hansen/UMD). Pérdida de cobertura, no tala: el dato no dice la causa |

---

## B. Fuentes: de dónde sale cada dato

### Prioridad: imprescindible

#### Red vial oficial e inventario vial

- **Alimenta:** `red_vial` · **Módulos:** red
- **Fuente oficial:** Secretaría de Infraestructura y Transporte (SIT) — área de planificación vial (UPEG / Departamento de Planificación Vial)
- **Cómo obtenerlo:** Solicitud formal por escrito (o por el portal de transparencia IAIP/SIELHO) pidiendo: shapefile de la red vial oficial con código de ruta, clasificación, tipo de superficie, longitud y, si existe, inventario de condición. El INE publica boletines de carreteras cuya fuente es esa misma unidad de la SIT.
- **Enlace:** —
- **Verificación:** encontrado_en_busqueda — confirmado que la SIT existe en 2026 y que su Departamento de Planificación Vial/UPEG es la fuente de las estadísticas viales del INE. No se encontró un portal de descarga público: VERIFICAR.
- **Alternativas:**
  - HeiGIT · Honduras Road Surface Data (predicción de superficie sobre OSM, vía HDX) — <https://data.humdata.org/dataset/honduras-road-surface-data> · _encontrado_en_busqueda — comprobado el 1-dic-2026 (API pública de HDX): ODbL, GeoPackage de 103 MB, clasificación pavimentada o no pavimentada por aprendizaje profundo. NO descargado (HDX bloqueó). Es una PREDICCIÓN, no una medición: hay que contrastarla con las vías de OSM que sí declaran superficie antes de usarla_
  - Overpass API (extracción de OSM por municipio o camino) — <https://overpass-api.de> · _encontrado_en_busqueda — comprobado el 1-dic-2026 con el municipio de Lepaterique; servidor público compartido: uso moderado, un 502 se resolvió reintentando. ODbL_
  - OpenStreetMap vía Geofabrik (extracto Honduras) — <https://download.geofabrik.de/central-america/honduras.html> · _conocimiento_general (confianza alta)_
  - Overture Maps (tema transportation) — <https://overturemaps.org> · _conocimiento_general (confianza alta)_
  - Levantamiento propio con GPS mientras se graba el video — — · _n/a_
- **Formato:** Shapefile / GDB (oficial); .osm.pbf o shapefile (OSM); GeoParquet (Overture) · **Escala/resolución:** Oficial: desconocida (VERIFICAR). OSM: variable, buena en troncales, incompleta en caminos vecinales
- **Licencia / restricciones:** Oficial: uso según la institución. OSM: ODbL (atribución y compartir igual). Overture: según tema (CDLA/ODbL)
- **Notas:** Para arrancar basta OSM + corrección propia. Los códigos de ruta oficiales son necesarios para hablar el mismo idioma que la SIT.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Límites administrativos (departamento, municipio, aldea)

- **Alimenta:** `limites_admin` · **Módulos:** red, reportes, impacto
- **Fuente oficial:** SINIT (Sistema Nacional de Información Territorial) / Instituto de la Propiedad (cartografía oficial, antes IGN) / INE (cartografía censal)
- **Cómo obtenerlo:** Descarga desde geoportales que republican capas SINIT (UNAH) o solicitud al Instituto de la Propiedad / INE.
- **Enlace:** <https://geoportalouot.unah.edu.hn>
- **Verificación:** encontrado_en_busqueda — los geoportales de la UNAH (geoportalouot.unah.edu.hn y territoriosenriesgo.unah.edu.hn) listan 'Limite_Municipal_HN', 'hnd_departamentos' y 'limite_aldeas_hn' con descarga shapefile y fuente SINIT. No se encontró la URL actual del portal SINIT: VERIFICAR.
- **Alternativas:**
  - HDX · COD-AB Honduras v01, nivel 2 (298 municipios), descargado por la autora — <https://data.humdata.org/dataset/cod-ab-hnd> · _aportado_por_autora — descargado a mano el 1-dic-2026 (shapefile de 69 MB, guardado en data/real/documentos/hdx_cod_ab_hnd/). Leído y cargado en la prueba de Lepaterique: 298 códigos de 4 dígitos únicos, Lepaterique = 0809 (coincide con los códigos de Educación), 567 km², 99 % de solape con el polígono de OSM. Nombres sin acentos. CC BY-IGO_
  - SINIT · portal oficial y catálogo de capas (Secretaría de Planificación Estratégica) — <https://sinit.hn/catalogo-capas/> · _encontrado_en_busqueda — comprobado el 1-dic-2026: https://sinit.hn responde; su catálogo (https://sinit.hn/catalogo-capas/) dice ofrecer descarga directa y enlaza un manual (https://sinit.hn/docs/Manual_de_descarga_de_datos.pdf); sus geoservicios listan un WMS en https://geonode.sinit.hn/geoserver/geonode/wms. La lista de capas no se ve sin ejecutar el visor, así que NO se confirmó ninguna capa concreta (aldeas, caseríos, salud, escuelas, hidrografía). Desde mi conexión geonode.sinit.hn no respondió (se agotó el tiempo): probar desde la PC de la autora. Sin licencia ni términos de uso en las páginas leídas, solo «Todos los derechos reservados SINIT 2025»: VERIFICAR antes de redistribuir_
  - HDX · Honduras - Subnational Administrative Boundaries (COD-AB, OCHA; fuente SINIT) — <https://data.humdata.org/dataset/cod-ab-hnd> · _encontrado_en_busqueda — comprobado el 1-dic-2026 (API pública de HDX): 18 departamentos y 298 municipios, revisado el 30-sep-2026, licencia CC BY-IGO, shapefile de 69 MB. NO descargado: HDX respondió después con un desafío anti-robots; hay que bajarlo desde el navegador y VERIFICAR que el código municipal empata con `codigo` de 4 dígitos_
  - HDX — Honduras Subnational Administrative Boundaries (COD-AB, OCHA) — <https://data.humdata.org/group/hnd> · _conocimiento_general (confianza alta en que existe; confirmar nombre exacto del dataset)_
  - geoBoundaries / GADM — <https://www.geoboundaries.org> · _conocimiento_general (confianza alta)_
- **Formato:** Shapefile / GeoJSON · **Escala/resolución:** Nacional; aldeas ~1:50,000 (VERIFICAR)
- **Licencia / restricciones:** HDX COD: abierta con atribución (ver ficha). Oficial: según institución
- **Notas:** Usar los códigos oficiales de municipio (INE) para poder unir con el censo.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Censo de población y vivienda / proyecciones

- **Alimenta:** `comunidades`, `localidades` · **Módulos:** impacto
- **Fuente oficial:** Instituto Nacional de Estadística (INE)
- **Cómo obtenerlo:** Último censo publicado: 2013 (XVII de Población y VI de Vivienda), con proyecciones 2014–2030. En agosto de 2026 se lanzó el XVIII Censo de Población y VII de Vivienda (levantamiento digital); cuando haya resultados, reemplazar. Pedir al INE población por aldea/caserío con coordenadas o código.
- **Enlace:** <https://ine.gob.hn>
- **Verificación:** encontrado_en_busqueda — censo 2013, proyecciones 2014–2030 y lanzamiento del censo 2026 confirmados por prensa y documentos del INE (dominios ine.gob.hn y temp.ine.gob.hn aparecen en resultados). Portal de descarga por caserío: VERIFICAR.
- **Alternativas:**
  - GeoNames · localidades (aldeas y caseríos) y relieve de Honduras; también es la base de Mapcarta — <https://download.geonames.org/export/dump/HN.zip> · _encontrado_en_busqueda — descargado y probado el 1-dic-2026: 12.966 lugares poblados en el país; dentro del municipio de Lepaterique 74 localidades, 25 elementos de relieve (cerros y montes) y 21 de hidrografía (quebradas), con nombre. Casi ninguno trae población y varios comparten coordenada: la posición es aproximada. SIRVE PARA NOMBRES Y UBICACIÓN, NO PARA POBLACIÓN: no es un servicio (farmacia, mercado, acopio, albergue), así que no va en el dataset puntos_interes. Mapcarta (mapcarta.com) se basa en GeoNames y Wikidata, con texto CC BY-SA 4.0 y mapa propio: no aporta datos nuevos y no conviene rasparla. Licencia GeoNames CC BY 4.0: VERIFICAR_
  - Ver 'poblacion_grilla' (WorldPop, Meta/HDX, GHSL) — — · _n/a_
- **Formato:** Tablas por departamento/municipio/aldea/caserío; cartografía censal si se obtiene · **Escala/resolución:** Aldea / caserío
- **Licencia / restricciones:** Estadística pública; microdatos con restricciones
- **Notas:** El dato de 2013 está desactualizado 13 años: declarar siempre el año y, si se proyecta, el método.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Centros educativos georreferenciados

- **Alimenta:** `escuelas` · **Módulos:** impacto
- **Fuente oficial:** Secretaría de Educación (SEDUC) — sistemas SACE (administración de centros educativos) y SIPLIE (planificación de infraestructura); unidad de estadística USINIEH
- **Cómo obtenerlo:** Solicitud formal del listado de centros con código, nivel, matrícula y coordenadas. SACE es consultable en línea pero no se confirmó descarga masiva.
- **Enlace:** <https://sace.se.gob.hn>
- **Verificación:** encontrado_en_busqueda — SACE, SIPLIE y USINIEH confirmados como sistemas/unidad de SEDUC. No se encontró dataset abierto con coordenadas: VERIFICAR.
- **Alternativas:**
  - Secretaría de Educación · Estadísticas, búsqueda de centros educativos (base oficial) — <http://www.estadisticas.se.gob.hn/see/busqueda.php> · _encontrado_en_busqueda — comprobado el 1-dic-2026: consulta pública (http, sin cuenta) por departamento y municipio; para Lepaterique (depto 8, municipio 118) devuelve 141 centros con código, nombre, departamento y municipio, en 8 páginas de 20. La lista NO trae coordenadas ni matrícula; existe un «Detalle de Centro» por centro que no se pudo abrir de forma automática: VERIFICAR qué campos tiene (aldea, zona, matrícula, ubicación). Licencia y términos de uso: sin consultar_
  - Giga · School Geolocation and Connectivity Status, Honduras (HDX; a partir del Ministerio de Educación) — <https://data.humdata.org/dataset/honduras-school-geolocation-and-connectivity-status> · _encontrado_en_busqueda — comprobado el 1-dic-2026: 15.492 de 17.920 escuelas con coordenada, CC BY, columnas nombre, nivel, lon, lat y conectividad (sin matrícula). Dentro del municipio de Lepaterique (polígono de OSM) da 67 filas en 61 ubicaciones, incluidas las 7 instituciones de la lista de la autora (OSM daba 2). Los nombres vienen en mayúsculas y se repiten entre aldeas; el nivel hay que traducirlo. OJO: un primer recorte por rectángulo dio 133 por incluir municipios vecinos_
  - OpenStreetMap (amenity=school) — exportaciones HOT en HDX — <https://data.humdata.org/group/hnd> · _conocimiento_general (confianza alta); cobertura rural incompleta_
- **Formato:** Tabla con lat/lon o shapefile de puntos · **Escala/resolución:** Punto
- **Licencia / restricciones:** Según institución; OSM: ODbL
- **Notas:** Validar en campo las coordenadas de centros rurales: suelen venir con errores.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Establecimientos de salud georreferenciados

- **Alimenta:** `centros_salud` · **Módulos:** impacto
- **Fuente oficial:** Secretaría de Salud (SESAL) — listado de establecimientos por región sanitaria
- **Cómo obtenerlo:** Solicitud formal (o IAIP) del listado de establecimientos con tipo y coordenadas.
- **Enlace:** —
- **Verificación:** encontrado_en_busqueda — existen cuadros de establecimientos por región sanitaria en el portal de transparencia. Listado con coordenadas: VERIFICAR. La sigla 'RUPS' citada en algunos documentos no se pudo confirmar como registro descargable.
- **Alternativas:**
  - Healthsites (healthsites.io) · datos de salud construidos sobre OpenStreetMap — <https://github.com/healthsites/healthsites> · _encontrado_en_busqueda — comprobado el 1-dic-2026 (API y README de GitHub): proyecto activo (último cambio 12-oct-2026), código BSD-3, datos ODbL con crédito a los colaboradores de OpenStreetMap. Como se alimenta de OSM, NO se espera que traiga más que OSM donde OSM no tiene nada (en Lepaterique OSM dio 0 centros de salud). No se probó el acceso a sus datos de Honduras ni si pide clave de API: VERIFICAR. El texto que lo citaba como CC BY 4.0 en HDX no coincide con la licencia ODbL del repositorio_
  - HDX · hotosm_hnd_health_facilities (HOT, exportación de OSM) — <https://data.humdata.org/dataset/hotosm_hnd_health_facilities> · _encontrado_en_busqueda — comprobado el 1-dic-2026 en la API pública de HDX: ODbL, actualizado 3-nov-2026. Mismos limites que OSM. HDX bloqueo el acceso automatico despues con un desafio anti-robots: descargar desde el navegador_
  - healthsites.io / OSM (amenity=clinic|hospital) — exportaciones en HDX — <https://healthsites.io> · _conocimiento_general (confianza alta)_
- **Formato:** Tabla con lat/lon o shapefile de puntos · **Escala/resolución:** Punto
- **Licencia / restricciones:** Según institución; healthsites/OSM: ODbL
- **Notas:** Registrar el tipo de establecimiento con la nomenclatura vigente de SESAL (VERIFICAR nomenclatura).
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Áreas protegidas (SINAPH) y su zonificación

- **Alimenta:** `areas_protegidas` · **Módulos:** ambiente
- **Fuente oficial:** Instituto de Conservación y Desarrollo Forestal, Áreas Protegidas y Vida Silvestre (ICF)
- **Cómo obtenerlo:** Geoportal del ICF: elegir la capa de áreas protegidas y usar el botón de descarga (zip). Pedir al ICF la zonificación (núcleo/amortiguamiento) de las áreas de interés.
- **Enlace:** <https://geoportal.icf.gob.hn>
- **Verificación:** encontrado_en_busqueda — un manual oficial del ICF (2024) indica esa dirección y describe la descarga de la capa de áreas protegidas.
- **Alternativas:**
  - WDPA — Protected Planet (UNEP-WCMC) — <https://www.protectedplanet.net> · _conocimiento_general (confianza alta)_
  - Geoportal UNAH (capa areas_protegidas) — <https://geoportalouot.unah.edu.hn> · _encontrado_en_busqueda_
- **Formato:** Shapefile · **Escala/resolución:** Nacional
- **Licencia / restricciones:** Oficial: según ICF. WDPA: uso no comercial con condiciones
- **Notas:** La zonificación define restricciones; sin ella el tamizaje trata todo como amortiguamiento.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Cobertura forestal y uso de la tierra

- **Alimenta:** `bosque`, `zonas_productivas` · **Módulos:** ambiente, impacto
- **Fuente oficial:** ICF — SIGMOF (Sistema de Información para la Gestión y Monitoreo Forestal)
- **Cómo obtenerlo:** Geoportal ICF / SIGMOF. Mapa de cobertura forestal y uso de la tierra 2018; existe protocolo metodológico de un mapa 2024 (publicado en 2025).
- **Enlace:** <https://sigmof.icf.gob.hn>
- **Verificación:** encontrado_en_busqueda — protocolos 2018 y 2024 alojados en sigmof.icf.gob.hn. Disponibilidad de descarga del mapa 2024: VERIFICAR.
- **Alternativas:**
  - ESA WorldCover 10 m, 2021 v200 (espejo AWS Open Data, sin cuenta) — <https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N12W090_Map.tif> · _encontrado_en_busqueda — comprobado el 1-dic-2026 (ventana por rasterio): a 500 m de LEP-031, 80 % árboles y 19 % pastizal. La clase «árboles» incluye cultivos bajo sombra y no distingue bosque natural. Licencia CC BY 4.0 según el producto: VERIFICAR_
  - Global Forest Watch / Hansen Global Forest Change (pérdida anual de cobertura, 30 m) — <https://www.globalforestwatch.org> · _conocimiento_general (confianza alta)_
  - ESA WorldCover (10 m, 2020 y 2021) — <https://esa-worldcover.org> · _conocimiento_general (confianza alta)_
- **Formato:** Shapefile / GeoTIFF · **Escala/resolución:** Oficial: basada en imágenes de resolución media-alta (ver protocolo); GFW 30 m; WorldCover 10 m
- **Licencia / restricciones:** GFW/Hansen y WorldCover: CC BY 4.0 (confirmar)
- **Notas:** Para el tamizaje basta un polígono de 'bosque'; conservar la clase original para reportes.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Amenazas: inundación y deslizamiento

- **Alimenta:** `amenazas` · **Módulos:** clima
- **Fuente oficial:** COPECO (coordina el SINAGER); mapas municipales de amenaza en planes de gestión de riesgo; UNAH (IHCIT, Atlas climático y de gestión de riesgo)
- **Cómo obtenerlo:** Revisar geoportal de COPECO (geonode) y geoportal 'Territorios en riesgo' de la UNAH; pedir a la municipalidad su plan municipal de gestión de riesgo con mapas.
- **Enlace:** <https://territoriosenriesgo.unah.edu.hn>
- **Verificación:** encontrado_en_busqueda — un documento del Banco Mundial cita geonode.copeco.gob.hn como geoportal de COPECO (fuente antigua; VERIFICAR que siga activo). El geoportal de la UNAH aparece activo en resultados.
- **Alternativas:**
  - NASA · Global Landslide Catalog (exportación de 2016, eventos reportados por prensa) — <https://data.nasa.gov/docs/legacy/Global_Landslide_Catalog_Export/Global_Landslide_Catalog_Export_rows.csv> · _encontrado_en_busqueda — descargado y leído el 1-dic-2026: 11.033 eventos en el mundo con corte del 7-mar-2016; 39 en Honduras, ninguno dentro del municipio de Lepaterique y el más cercano a LEP-031 a 24,8 km (precisión de ubicación de 1 a 50 km). Está armado con noticias, así que que no haya eventos NO significa que no haya deslizamientos. No sirve para LEP-031. La versión actual vive en COOLR (landslides.nasa.gov) y no se pudo consultar. Cita pedida: Kirschbaum, Stanley y Zhou (2015), Geomorphology 249, 4-15. Licencia: VERIFICAR_
  - Susceptibilidad propia: pendiente (DEM) + litología + lluvia — — · _n/a_
  - Productos globales (p. ej. mapas de susceptibilidad a deslizamientos de NASA, inundación JRC) — — · _VERIFICAR nombres y resolución; suelen ser gruesos para caminos rurales_
- **Formato:** Shapefile de polígonos con nivel · **Escala/resolución:** Municipal (variable)
- **Licencia / restricciones:** Según institución
- **Notas:** Homologar los niveles a baja/media/alta en config/mapeo_columnas.yaml.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Lluvia histórica

- **Alimenta:** `clima_grilla` · **Módulos:** clima
- **Fuente oficial:** CENAOS (Centro de Estudios Atmosféricos, Oceanográficos y Sísmicos, COPECO) — servicio meteorológico; estaciones también de otras instituciones
- **Cómo obtenerlo:** Solicitud de series diarias de estaciones cercanas. Para cubrir todo el territorio, usar CHIRPS.
- **Enlace:** —
- **Verificación:** encontrado_en_busqueda — CENAOS citado con el sitio cenaos.copeco.gob.hn en un documento del Banco Mundial (fuente antigua): VERIFICAR dirección y procedimiento.
- **Alternativas:**
  - Open-Meteo · Historical Weather API (reanálisis ERA5, celdas de ~25 km) — <https://open-meteo.com/en/docs/historical-weather-api> · _encontrado_en_busqueda — comprobado el 1-dic-2026: lluvia diaria desde 1940 sin clave ni registro; scripts/open_meteo_lluvia.py calcula la lluvia anual y el máximo diario por tramo. CC BY 4.0 con atribución; gratis solo para uso no comercial (VERIFICAR términos vigentes). Los tramos de una misma celda comparten valor_
  - CHIRPS (lluvia diaria, 0.05° ≈ 5.5 km, desde 1981) — <https://www.chc.ucsb.edu/data/chirps> · _conocimiento_general (confianza alta)_
  - ERA5 / ERA5-Land (reanálisis horario, 9–31 km) — Copernicus Climate Data Store — <https://cds.climate.copernicus.eu> · _conocimiento_general (confianza alta)_
- **Formato:** GeoTIFF / NetCDF; CSV por estación · **Escala/resolución:** CHIRPS ≈ 5.5 km; estaciones puntuales
- **Licencia / restricciones:** CHIRPS: dominio público. ERA5: licencia Copernicus (libre con atribución)
- **Notas:** De la serie diaria se derivan: media anual y máxima en 24 h por período de retorno (ajuste Gumbel/GEV).
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Modelo digital de elevación

- **Alimenta:** `clima_grilla` · **Módulos:** clima, red
- **Fuente oficial:** Cartografía oficial (curvas de nivel 1:50,000) — Instituto de la Propiedad / SINIT
- **Cómo obtenerlo:** Para análisis regional es más práctico un DEM global.
- **Enlace:** —
- **Verificación:** VERIFICAR disponibilidad de un DEM oficial.
- **Alternativas:**
  - Copernicus DEM GLO-30 en AWS Open Data (sin cuenta, ventana por rasterio) — <https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N14_00_W088_00_DEM/Copernicus_DSM_COG_10_N14_00_W088_00_DEM.tif> · _encontrado_en_busqueda — comprobado el 1-dic-2026: baldosa de 1° x 1° (N14 W088) en GeoTIFF optimizado; se lee una ventana sin bajar la baldosa completa y la sección Terreno la usa. Es un modelo de superficie (incluye copas). VERIFICAR el texto de atribución vigente_
  - Copernicus DEM GLO-30 (30 m) — <https://dataspace.copernicus.eu> · _conocimiento_general (confianza alta; también en OpenTopography y AWS Open Data)_
  - SRTM 1 arc-second (30 m) — USGS EarthExplorer / OpenTopography — <https://opentopography.org> · _conocimiento_general (confianza alta)_
- **Formato:** GeoTIFF · **Escala/resolución:** 30 m
- **Licencia / restricciones:** Copernicus DEM: libre con atribución. SRTM: dominio público
- **Notas:** De aquí salen pendiente del terreno y, con la red, pendiente longitudinal aproximada del camino.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Hidrografía y cuencas

- **Alimenta:** `cauces` · **Módulos:** clima, ambiente
- **Fuente oficial:** Cartografía oficial (red hídrica) — SINIT / Instituto de la Propiedad; cuencas — SERNA (recursos hídricos)
- **Cómo obtenerlo:** Buscar en geoportales UNAH/ICF; solicitar la red hídrica 1:50,000.
- **Enlace:** —
- **Verificación:** VERIFICAR — no se buscó específicamente.
- **Alternativas:**
  - Delimitaciones hidrográficas de Honduras (visor del CIAT en aguadehonduras.gob.hn) — <https://aguadehonduras.gob.hn/delimitacioneshonduras> · _encontrado_en_busqueda — comprobado el 1-dic-2026: la página solo ofrece un visor de ArcGIS (portal de CGIAR); sin enlace de descarga, sin licencia ni fecha, solo derechos de autor del CIAT 2026. No se abrió el visor: puede que permita descargar. VERIFICAR_
  - HydroSHEDS / HydroRIVERS / HydroBASINS — <https://www.hydrosheds.org> · _conocimiento_general (confianza alta)_
  - OpenStreetMap (waterway=*) — <https://download.geofabrik.de/central-america/honduras.html> · _conocimiento_general (confianza alta)_
  - Derivar drenajes del DEM (acumulación de flujo) — — · _n/a_
- **Formato:** Shapefile de líneas / polígonos de cuenca · **Escala/resolución:** HydroRIVERS ≈ 500 m (15 arcosegundos); oficial 1:50,000
- **Licencia / restricciones:** HydroSHEDS: libre con atribución (ver licencia)
- **Notas:** Las quebradas pequeñas que cortan caminos rurales no aparecen en productos globales: derivarlas del DEM o levantarlas en campo.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Costos unitarios de obras viales (HNL)

- **Alimenta:** `config_tratamientos` · **Módulos:** costos
- **Fuente oficial:** SIT (fichas de costos / presupuestos base); contratos adjudicados (ONCAE); Cámara Hondureña de la Industria de la Construcción (CHICO) para precios de insumos
- **Cómo obtenerlo:** Extraer precios unitarios de contratos recientes por tipo de obra y zona; actualizar por inflación; escribirlos en config/tratamientos.yaml cambiando estado a 'referenciado' y citando el contrato.
- **Enlace:** <https://datosabiertos.oncae.gob.hn>
- **Verificación:** encontrado_en_busqueda (ONCAE). No se encontró un índice de costos de carreteras publicado por CHICO: VERIFICAR. El pliego LPR-SIT-108-2022 (aportado por la autora) da los renglones, unidades y cantidades de una obra de conservación de caminos no pavimentados, pero su formulario de precios está EN BLANCO: hacen falta los precios ofertados o adjudicados. Las ediciones 2010 y 2023 del Manual Centroamericano de Mantenimiento de Carreteras (leídas parcialmente el 16-nov-2026) tampoco traen precios.
- **Alternativas:**
  - ROCKS — Road Costs Knowledge System (Banco Mundial), costos históricos por tipo de obra en USD — <https://datacatalog.worldbank.org/search/dataset/0065670/road-costs-knowledge-system-rocks> · _encontrado_en_busqueda — la base se actualizó por última vez en 2008 (más un manual 2018): solo orden de magnitud_
- **Formato:** Tabla: tratamiento, unidad, costo, fecha, fuente · **Escala/resolución:** Por tipo de obra y región
- **Licencia / restricciones:** Información pública
- **Notas:** TODOS los costos de la maqueta son ilustrativos. Este es el reemplazo más importante antes de usar la priorización.
- **Estado en el sistema:** sin maqueta (insumo externo o configuración)

#### Inspecciones de condición propias (video/fotos con GPS)

- **Alimenta:** `inspecciones`, `danos` · **Módulos:** condicion
- **Fuente oficial:** Levantamiento propio (no existe fuente pública equivalente)
- **Cómo obtenerlo:** Protocolo de captura de docs/04_GUIA_ENTRENAMIENTO_MODELO.md → ml/extract_frames.py → ml/predict_video.py → data/real/inspecciones y data/real/danos. Mientras no haya modelo: inspección visual con el mismo formato.
- **Enlace:** —
- **Verificación:** n/a
- **Alternativas:**
  - Mapillary (imágenes a nivel de calle de terceros, donde existan) — <https://www.mapillary.com> · _conocimiento_general (confianza alta); cobertura rural en Honduras probablemente escasa: VERIFICAR en el mapa_
- **Formato:** CSV (inspecciones.csv + danos.csv) · **Escala/resolución:** Tramo
- **Licencia / restricciones:** Propia
- **Notas:** Es el dato que da valor al sistema. Repetir cada año o tras la temporada de lluvias.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### RDD2022 — dataset público de daños en pavimento

- **Alimenta:** `ml` · **Módulos:** condicion
- **Fuente oficial:** Sekimoto Lab (Univ. de Tokio) y colaboradores — Crowdsensing-based Road Damage Detection Challenge
- **Cómo obtenerlo:** Descarga desde el registro de Figshare (4 archivos). Artículos: arXiv 2209.08538 y Geoscience Data Journal, DOI 10.1002/gdj3.260 (enlace aportado por la autora; no se pudo abrir desde el entorno de desarrollo). Repositorio del laboratorio como referencia.
- **Enlace:** <https://figshare.com/articles/dataset/RDD2022_-_The_multi-national_Road_Damage_Dataset_released_through_CRDDC_2022/21431547>
- **Verificación:** encontrado_en_busqueda — registro de Figshare localizado por búsqueda; 47,420 imágenes de 6 países (Japón, India, Rep. Checa, Noruega, EE. UU., China), más de 55,000 daños anotados, clases D00 grieta longitudinal, D10 transversal, D20 piel de cocodrilo, D40 bache; anotaciones PascalVOC. VERIFICAR: lista de los 4 archivos, tamaño total y partición entrenamiento/prueba en la página de Figshare.
- **Alternativas:**
  - Otros conjuntos derivados en Roboflow Universe / Mendeley (calidad variable) — — · _encontrado_en_busqueda_
- **Formato:** JPG + XML (PascalVOC) · **Escala/resolución:** Imagen
- **Licencia / restricciones:** SEÑALES CONTRADICTORIAS: CC BY-SA 4.0 en agregadores del artículo y de Dataset Ninja; CC BY 4.0 en copias de Roboflow (no oficiales). VERIFICAR en el campo de licencia del registro de Figshare antes de redistribuir el dataset o un modelo derivado (BY-SA exige compartir igual).
- **Notas:** Solo pavimento y de países con clima y carreteras distintos a Honduras: sirve de arranque, pero hay que ajustar con fotos hondureñas. No hay dataset público equivalente para caminos no pavimentados: hay que etiquetar fotos propias.
- **Estado en el sistema:** sin maqueta (insumo externo o configuración)

#### NBI, analfabetismo y otros indicadores censales por municipio

- **Alimenta:** `indicadores_municipales` · **Módulos:** vulnerabilidad
- **Fuente oficial:** INE — Censo de Población y Vivienda 2013 (tomos municipales); resultados del Censo 2026 cuando se publiquen
- **Cómo obtenerlo:** Tomos y tabulados municipales del censo 2013 en el sitio del INE; microdatos del censo en el catálogo de microdatos del Banco Mundial. La UNAH (Observatorio Económico y de Emprendimiento) publicó perfiles sociodemográficos por municipio (2022) con datos censales proyectados.
- **Enlace:** <https://ine.gob.hn>
- **Verificación:** encontrado_en_busqueda — censo 2013 y perfiles municipales UNAH (oee.unah.edu.hn) confirmados; Honduras: 18 departamentos y 298 municipios (confirmado, también por INFORM 2018). NO se confirmó una tabla descargable de NBI por municipio: VERIFICAR.
- **Alternativas:**
  - Perfiles sociodemográficos municipales UNAH — <https://oee.unah.edu.hn> · _encontrado_en_busqueda (PDF por municipio; habría que tabular)_
  - Capas socioeconómicas municipales en el geoportal 'Territorios en riesgo' (UNAH), años 2015, 2018, 2019 — <https://territoriosenriesgo.unah.edu.hn> · _encontrado_en_busqueda (contenido no revisado)_
- **Formato:** Tabla por código de municipio · **Escala/resolución:** Municipio
- **Licencia / restricciones:** Estadística pública
- **Notas:** Dato de 2013: declarar el año. Con el censo 2026 habrá que recalcular todo.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Índice de Desarrollo Humano municipal

- **Alimenta:** `indicadores_municipales` · **Módulos:** vulnerabilidad
- **Fuente oficial:** PNUD Honduras — Informe sobre Desarrollo Humano de Honduras 2022 (IDH para los 298 municipios)
- **Cómo obtenerlo:** Descargar el informe y sus anexos estadísticos desde el sitio del PNUD Honduras.
- **Enlace:** <https://www.undp.org/es/honduras>
- **Verificación:** encontrado_en_busqueda — el informe 2022 reporta IDH municipal (100 de 298 municipios en nivel bajo). URL exacta del anexo: VERIFICAR.
- **Formato:** PDF / Excel · **Escala/resolución:** Municipio
- **Licencia / restricciones:** Publicación abierta del PNUD (citar)
- **Notas:** Puede usarse como indicador único de la dimensión socioeconómica o para validar el índice propio (deben correlacionar).
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

### Prioridad: deseable

#### Tránsito (TPDA) por carretera

- **Alimenta:** `red_vial` · **Módulos:** priorizacion, costos
- **Fuente oficial:** SIT (conteos vehiculares) / estudios de factibilidad de proyectos financiados por BID, BCIE, Banco Mundial
- **Cómo obtenerlo:** Solicitud a la SIT; revisar estudios publicados de proyectos en la zona. Si no hay: conteo propio de 3–7 días.
- **Enlace:** —
- **Verificación:** VERIFICAR — no se confirmó que existan conteos sistemáticos publicados para la red rural.
- **Alternativas:**
  - Conteo manual propio (formato de aforo clasificado) — — · _n/a_
- **Formato:** Tabla: carretera/estación, fecha, TPDA por tipo de vehículo · **Escala/resolución:** Por carretera o estación
- **Licencia / restricciones:** n/a
- **Notas:** En caminos rurales de bajo tránsito el TPDA es incierto; por eso el Banco Mundial propone el modelo RED en lugar de HDM-4.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Población en grilla (alternativa satelital al censo)

- **Alimenta:** `comunidades` · **Módulos:** impacto
- **Fuente oficial:** No aplica (productos internacionales)
- **Cómo obtenerlo:** Descarga directa. Convertir a puntos/zonas con scripts/raster_a_grilla.py o sumar dentro del área de influencia.
- **Enlace:** —
- **Verificación:** n/a
- **Alternativas:**
  - WorldPop Global Project R2025A v1 · población 2015-2030, 100 m, «constrained» (restringida a áreas de asentamiento y ajustada a las cifras nacionales) — <https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2025/HND/v1/100m/constrained/hnd_pop_2025_CN_100m_R2025A_v1.tif> · _encontrado_en_busqueda — descargado y leído el 1-dic-2026 (15 MB, sin cuenta; también está en Earth Engine como WorldPop/GP/100m/R2025A/v1/pop, que sí pide cuenta). Para Lepaterique 2025: ~27.600 personas en el municipio, ~910 a ≤1 km de LEP-031 y entre 46 y 152 alrededor de cada tramo de 500 m (la versión 2020 sin restricción daba ~680 y casi igual en todos los tramos). Por localidad (radio 500 m): Lepaterique ~775, La Mutuosa ~300, El Común ~240. ES UNA ESTIMACIÓN MODELADA, no un censo: no sustituye al INE y no está validada contra él. Licencia y cita: VERIFICAR_
  - WorldPop · Honduras 2020, 100 m (estimación modelada, no censo) — <https://data.worldpop.org/GIS/Population/Global_2000_2020/2020/HND/hnd_ppp_2020.tif> · _encontrado_en_busqueda — comprobado el 1-dic-2026: GeoTIFF de 64 MB, EPSG:4326, píxel de ~92 m. Alrededor de LEP-031 da ~680 personas a ≤1 km, casi igual en cada tramo de 500 m (se ve alisado): sirve para un orden de magnitud, no para distinguir tramos. VERIFICAR licencia y cita vigentes_
  - WorldPop (100 m, por país y año) — <https://hub.worldpop.org> · _conocimiento_general (confianza alta)_
  - Meta / Data for Good — High Resolution Population Density Maps (≈30 m), publicado en HDX — <https://data.humdata.org/group/hnd> · _conocimiento_general (confianza alta en que existe para Honduras; confirmar nombre del dataset)_
  - GHSL — Global Human Settlement Layer (GHS-POP, GHS-BUILT) — <https://human-settlement.emergency.copernicus.eu> · _conocimiento_general (confianza media en la URL actual; antes ghsl.jrc.ec.europa.eu)_
- **Formato:** GeoTIFF · **Escala/resolución:** 30–100 m
- **Licencia / restricciones:** CC BY 4.0 (WorldPop, Meta, GHSL) — confirmar en cada ficha
- **Notas:** Son modelos, no conteos. Útiles para área de influencia; no sustituyen el dato oficial por comunidad.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Puntos de interés de la zona: farmacias, clínicas privadas, mercados, centros de acopio y albergues

- **Alimenta:** `puntos_interes`, `otros_lugares` · **Módulos:** impacto
- **Fuente oficial:** Levantamiento propio con la municipalidad y la comunidad (GPS o imagen satelital). Registros oficiales de farmacias y clínicas privadas, de centros de acopio y de albergues de emergencia: institución por identificar
- **Cómo obtenerlo:** Visitar o consultar a la municipalidad y listar cada punto con su tipo y coordenadas. Para albergues, preguntar al comité de emergencia local.
- **Enlace:** —
- **Verificación:** VERIFICAR — no se buscó en esta sesión qué institución lleva cada registro; no se asume ninguna.
- **Alternativas:**
  - Overture Maps · tema Places (puntos de negocios y lugares; datos de Meta y otras fuentes), versión 2026-11-18.0 — <https://docs.overturemaps.org/guides/places/> · _encontrado_en_busqueda — descargado y leído el 1-dic-2026 (GeoParquet público en AWS, sin cuenta; con la herramienta `overturemaps` instalada en un entorno aparte, no es dependencia del proyecto). En el municipio de Lepaterique: 27 lugares, todos de la fuente Meta, con confianza entre 0,13 y 0,81 (13 por debajo de 0,5); casi todo son cerros, quebradas y negocios sueltos. Para servicios: 1 farmacia candidata (Farmacias Regis Honduras, confianza 0,66, en el barrio El Centro de Lepaterique), 0 centros de salud, 0 mercados, 0 acopios, 0 albergues. Las categorías son ruidosas (una empresa de telefonía sale como comida rápida y un río como servicio de agua). Un negocio de la zona dice en su dirección «frente a centro de salud»: una pista de que existe uno que OSM no tiene, sin comprobar. Sirve como pista para campo, no como dato cargable. Licencia (según recuerdo CDLA Permisiva 2.0, con atribución a Overture y a Meta): VERIFICAR_
  - OpenStreetMap (amenity=pharmacy|clinic|marketplace) — exportaciones HOT en HDX — <https://data.humdata.org/group/hnd> · _conocimiento_general (confianza media); la cobertura rural suele ser incompleta_
- **Formato:** Tabla con lat/lon o shapefile de puntos · **Escala/resolución:** Punto
- **Licencia / restricciones:** Según la fuente; OSM: ODbL
- **Notas:** Sirve para medir cuánta población queda lejos de cada servicio por la red real, no en línea recta.
- **Estado en el sistema:** sin maqueta (insumo externo o configuración)

#### Zonas cafetaleras y otros cultivos

- **Alimenta:** `zonas_productivas` · **Módulos:** impacto
- **Fuente oficial:** IHCAFE (café); ICF–SIGMOF (mapa nacional de uso de la tierra por café 2020); SAG / DICTA (otros cultivos)
- **Cómo obtenerlo:** Café: el ICF elaboró un mapa nacional de uso de la tierra por café 2020 con datos de afiliados de IHCAFE (el protocolo aclara que las ubicaciones de productores no son la ubicación exacta de las parcelas). Solicitar a IHCAFE datos por municipio/aldea. Otros cultivos: solicitar a SAG/DICTA.
- **Enlace:** <https://www.ihcafe.hn>
- **Verificación:** encontrado_en_busqueda — dominio ihcafe.hn y protocolo del mapa de café 2020 en SIGMOF confirmados. IHCAFE distingue seis regiones cafetaleras (Copán, Opalaca, Montecillos, Comayagua, El Paraíso, Agalta). Datos geoespaciales de SAG/DICTA: VERIFICAR (no se encontró nada).
- **Alternativas:**
  - ESA WorldCover clase 'cropland' + verificación de campo — <https://esa-worldcover.org> · _conocimiento_general (confianza alta); el café bajo sombra se confunde con bosque_
  - Digitalización propia sobre Sentinel-2 / levantamiento con productores — — · _n/a_
- **Formato:** Shapefile de polígonos o tabla por aldea · **Escala/resolución:** Parcela o aldea
- **Licencia / restricciones:** Según institución; datos de productores son sensibles
- **Notas:** Para priorizar interesa el área y, si se consigue, producción (qq/año) para estimar carga a transportar.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Climatología y proyecciones (CMIP6, escenarios SSP)

- **Alimenta:** `config_clima` · **Módulos:** clima
- **Fuente oficial:** SERNA (comunicaciones nacionales y NDC); no se identificó un producto nacional reducido de escala
- **Cómo obtenerlo:** Usar productos globales y extraer el cambio (%) de lluvia anual y extrema para la zona; escribirlo en config/clima.yaml.
- **Enlace:** —
- **Verificación:** VERIFICAR — existe una NDC 3.0 (2026) de SERNA en UNFCCC; no se confirmó un dataset nacional de proyecciones.
- **Alternativas:**
  - WorldClim v2.1 (climatología) y proyecciones CMIP6 por SSP y período — <https://www.worldclim.org> · _conocimiento_general (confianza alta)_
  - NASA NEX-GDDP-CMIP6 (diario, 0.25°) — — · _conocimiento_general (confianza alta en que existe; buscar el portal vigente)_
  - Atlas Interactivo del IPCC / Copernicus Climate Atlas — — · _conocimiento_general (confianza alta)_
- **Formato:** GeoTIFF / NetCDF · **Escala/resolución:** ≈1 km (WorldClim, interpolado) a 25 km
- **Licencia / restricciones:** Libre con atribución (confirmar en cada portal)
- **Notas:** Usar conjunto de modelos (mediana y rango), no un solo modelo. WorldClim no da extremos diarios.
- **Estado en el sistema:** sin maqueta (insumo externo o configuración)

#### Proyectos de inversión pública y contratos

- **Alimenta:** `proyectos` · **Módulos:** ciclo, costos
- **Fuente oficial:** SEFIN — Dirección General de Inversiones Públicas (SNIPH); ONCAE (HonduCompras / datos abiertos de contrataciones)
- **Cómo obtenerlo:** Consultar el portal de datos abiertos de ONCAE para pliegos y contratos de la SIT (red pavimentada y no pavimentada); informes de inversión de SEFIN.
- **Enlace:** <https://datosabiertos.oncae.gob.hn>
- **Verificación:** encontrado_en_busqueda — documentos de licitación SIT 2022–2023 de red no pavimentada alojados en datosabiertos.oncae.gob.hn; sefin.gob.hn aloja las Normas Técnicas de Inversión Pública (Acuerdo 345-2025). El 16-nov-2026 NO se aportaron ni se leyeron LPR-SIT-087-2022, LPR-SIT-017-2022 ni los anexos del pliego Lic. 1211 LPN-SIT-008-2023 (honducompras).
- **Alternativas:**
  - Portales de proyectos de BID, BCIE y Banco Mundial (documentos de proyectos viales en Honduras) — — · _conocimiento_general (confianza alta)_
- **Formato:** PDF / tablas · **Escala/resolución:** Proyecto
- **Licencia / restricciones:** Información pública
- **Notas:** Fuente principal para calibrar costos unitarios reales y plazos.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Imágenes Sentinel-2

- **Alimenta:** `contexto` · **Módulos:** ambiente, clima
- **Fuente oficial:** No aplica
- **Cómo obtenerlo:** Copernicus Data Space Ecosystem (navegador o API); también Google Earth Engine.
- **Enlace:** <https://dataspace.copernicus.eu>
- **Verificación:** conocimiento_general (confianza alta)
- **Alternativas:**
  - Landsat 8/9 (USGS EarthExplorer) — — · _conocimiento_general (confianza alta)_
- **Formato:** GeoTIFF / SAFE · **Escala/resolución:** 10 m
- **Licencia / restricciones:** Libre con atribución (Copernicus)
- **Notas:** Sirve para contexto, cobertura, detección de derrumbes grandes y cambios. 10 m NO alcanza para ver daños en la calzada.
- **Estado en el sistema:** sin maqueta (insumo externo o configuración)

#### HDX / OCHA — portal de datos humanitarios (Honduras)

- **Alimenta:** `limites_admin`, `comunidades`, `escuelas`, `centros_salud` · **Módulos:** impacto
- **Fuente oficial:** OCHA (Naciones Unidas)
- **Cómo obtenerlo:** Buscar por país; trae límites COD, población, exportaciones de OSM (HOT) de vías, educación y salud.
- **Enlace:** <https://data.humdata.org/group/hnd>
- **Verificación:** conocimiento_general (confianza alta)
- **Formato:** Shapefile / GeoPackage / CSV · **Escala/resolución:** Variable
- **Licencia / restricciones:** Cada dataset declara la suya
- **Notas:** Buen punto de partida mientras llegan las respuestas a las solicitudes formales.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Catastro y tenencia

- **Alimenta:** `contexto` · **Módulos:** ciclo, ambiente
- **Fuente oficial:** Instituto de la Propiedad (catastro nacional); catastros municipales
- **Cómo obtenerlo:** Solicitud formal por municipio. Útil para derecho de vía y afectaciones en mejoramientos.
- **Enlace:** —
- **Verificación:** VERIFICAR — no se buscó el procedimiento vigente.
- **Formato:** Shapefile de predios · **Escala/resolución:** Predio
- **Licencia / restricciones:** Restringida (datos personales)
- **Notas:** No es necesario para mantenimiento sobre vía existente; sí para ampliaciones o aperturas.
- **Estado en el sistema:** sin maqueta (insumo externo o configuración)

#### Matriz INFORM Honduras 2026 (298 municipios)

- **Alimenta:** `inform_municipal`, `anios_indicadores`, `indicadores_municipales` · **Módulos:** vulnerabilidad, clima
- **Fuente oficial:** UNICEF con las municipalidades (según la autora). VERIFICAR la institución, la fecha y los términos de uso.
- **Cómo obtenerlo:** Archivo Excel aportado por la autora (no se ubicó una publicación pública). Se importa con scripts/importar_inform_honduras.py. Pedir permiso por escrito a quien la elaboró antes de citarla o redistribuirla.
- **Enlace:** —
- **Verificación:** aportado_por_autora — leída en el entorno de desarrollo: 298 municipios, 55 indicadores con año (2002 a 2026), índices H, V, C y riesgo actual, ≈2050 y ≈2090 (optimista y pesimista) y un ranking (1 = más riesgo). Fuentes que cita: INE, PNUD, COPECO, SESAL, SEDUC, IHCIT-UNAH, DesInventar, CENAOS, ICF, SIASAR, SGID, SEPOL, entre otras. VERIFICAR: elaboración, licencia, y que el año de la pobreza NBI (2013) no coincide con la fuente que cita (EPHPM 2025).

- **Alternativas:**
  - INFORM Climate Change (JRC/CMCC), índice de riesgo a escala de país, 13 de octubre de 2022 — <https://drmkc.jrc.ec.europa.eu/inform-index> · _aportado_por_autora (hoja About del Excel global: licencia CC BY 4.0)_
- **Formato:** Excel (.xlsx) con varias hojas · **Escala/resolución:** Municipio
- **Licencia / restricciones:** DESCONOCIDA para la matriz de Honduras. El índice global de INFORM CC es CC BY 4.0.
- **Notas:** Mezcla años: solo 18 de sus 55 indicadores tienen 5 años o menos. Trae índices normalizados de 0 a 10 y pocos datos crudos útiles para este sistema (población, pobreza NBI y alfabetismo); NO trae tiempos de acceso ni estado de las vías.

- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### EPHPM — Encuesta Permanente de Hogares de Propósitos Múltiples (pobreza por ingreso, empleo)

- **Alimenta:** `indicadores_municipales` · **Módulos:** vulnerabilidad
- **Fuente oficial:** INE
- **Cómo obtenerlo:** Publicaciones y microdatos de la EPHPM en el sitio del INE.
- **Enlace:** <https://ine.gob.hn>
- **Verificación:** conocimiento_general (confianza alta en el nombre de la encuesta). No apareció en la búsqueda: VERIFICAR último año y acceso.
- **Formato:** Tabulados / microdatos · **Escala/resolución:** Nacional, urbano/rural y dominios; NO es representativa por municipio
- **Licencia / restricciones:** Estadística pública
- **Notas:** Como no es representativa por municipio, ingreso y desempleo municipales requieren estimación de áreas pequeñas o usar el dato departamental (decirlo explícitamente).
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### Índice de Pobreza Multidimensional de Honduras (IPM-HN)

- **Alimenta:** `indicadores_municipales` · **Módulos:** vulnerabilidad
- **Fuente oficial:** Gobierno de Honduras con apoyo de OPHI y PNUD; INE como fuente de datos
- **Cómo obtenerlo:** Síntesis del IPM-HN (serie 2012–2016) publicada en la red MPPN; buscar actualizaciones en INE/PNUD.
- **Enlace:** <https://mppn.org>
- **Verificación:** encontrado_en_busqueda — existe síntesis 2012–2016 con desagregación por departamento. Desagregación municipal: NO encontrada (VERIFICAR).
- **Formato:** PDF · **Escala/resolución:** Departamento (municipal no confirmado)
- **Licencia / restricciones:** Publicación abierta
- **Notas:** Si solo hay dato departamental, asignarlo a sus municipios y advertirlo.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

#### INFORM subnacional Honduras 2018 (índice de riesgo por municipio)

- **Alimenta:** `indicadores_municipales` · **Módulos:** vulnerabilidad
- **Fuente oficial:** Iniciativa INFORM (JRC, Comisión Europea) con socios nacionales
- **Cómo obtenerlo:** Descargar resultados y metodología desde la página de INFORM Subnational Honduras.
- **Enlace:** <https://drmkc.jrc.ec.europa.eu/inform-index/INFORM-Subnational-Risk/Honduras>
- **Verificación:** encontrado_en_busqueda — cubre los 298 municipios; tres dimensiones (amenaza y exposición, vulnerabilidad, falta de capacidad de respuesta); escala 0–10. No se abrió el archivo de datos.
- **Formato:** Excel / PDF · **Escala/resolución:** Municipio
- **Licencia / restricciones:** Abierta (citar)
- **Notas:** Sirve de referencia metodológica y para contrastar el ranking propio. Es de 2018.
- **Estado en el sistema:** MAQUETA (hay datos ficticios de ejemplo)

---

## C. Google Earth Engine (GEE)

GEE ya aloja casi todas las fuentes satelitales y climáticas de la parte B. **Hoy ningún script de este repositorio las consulta para estadísticas por tramo:** `scripts/gee_tramo_stats.py` (nunca corrido con credenciales) se retiró el 16-dic-2026 porque la lluvia es del entorno (la vía), no del tramo; la produce el adaptador `open_meteo_lluvia`.

**Cómo se genera hoy la lluvia (la app nunca llama a nada en vivo):**

```text
python scripts/adquirir.py --solo open_meteo_lluvia    → real/estadisticas_tramo/ (lluvia por vía)
```

Pendiente, bosque, agua, población y NDVI por tramo siguen sin productor: esperan un adaptador de Earth Engine (fase 3 de `docs/20_ARQUITECTURA_DE_DATOS.md`) y un proyecto de Google Cloud registrado como no comercial. **Las llamadas reales a GEE nunca se han probado con credenciales.**

**Licencia y costos.** Earth Engine es gratuito para uso no comercial e investigación, con proyecto de Google Cloud registrado. Desde el 27-abr-2026 los proyectos no comerciales tienen cuota mensual de cómputo (EECU-horas) por niveles: Community 150, Contributor 1,000 (pide cuenta de facturación activa, sin cobro), Partner 100,000 (por solicitud); se debe reverificar el estatus no comercial cada año. El uso COMERCIAL (p. ej. consultoría de pago) requiere proyecto comercial de pago; pasar un proyecto a comercial es irreversible.

_Verificación: encontrado_en_busqueda (guía 'noncommercial tiers' de Google). Precios comerciales NO consultados: VERIFICAR términos y cuotas vigentes antes de usarlo en consultoría._

| Colección (ID) | Tema | Para qué aquí | Banda | Resolución | Verificación |
|---|---|---|---|---|---|
| `UCSB-CHG/CHIRPS/DAILY` | Lluvia diaria (CHIRPS v2.0) | lluvia_anual_mm, lluvia_max_24h_mm | precipitation | ≈5.5 km | conocimiento_general (confianza alta). La búsqueda mostró además una versión 3 (UCSB-CHC/CHIRPS/V3/…): VERIFICAR cuál conviene. |
| `ECMWF/ERA5_LAND/MONTHLY_AGGR` | Clima histórico (ERA5-Land mensual) | temperatura, lluvia mensual, humedad de suelo | total_precipitation_sum, temperature_2m | ≈11 km | conocimiento_general (confianza media-alta); la búsqueda solo confirmó ECMWF/ERA5_LAND/HOURLY. VERIFICAR. |
| `NASA/GDDP-CMIP6` | Proyecciones climáticas reducidas de escala (NEX-GDDP-CMIP6) | cambio % de lluvia anual y extrema por SSP → config/clima.yaml | pr | ≈27 km | conocimiento_general (confianza alta). VERIFICAR. |
| `COPERNICUS/DEM/GLO30` | Relieve (Copernicus DEM 30 m) | pendiente_pct, pendiente_max_pct | DEM | 30 m | conocimiento_general (confianza alta). Es una ImageCollection: hay que hacer mosaic(). VERIFICAR. |
| `USGS/SRTMGL1_003` | Relieve (SRTM 30 m) | alternativa para pendiente | elevation | 30 m | conocimiento_general (confianza alta). VERIFICAR. |
| `ESA/WorldCover/v200` | Cobertura del suelo 2021 (10 m) | bosque_pct (clase 10 = árboles), cultivos (clase 40) | Map | 10 m | conocimiento_general (confianza alta). VERIFICAR. |
| `GOOGLE/DYNAMICWORLD/V1` | Cobertura casi en tiempo real (Dynamic World) | cambios de cobertura recientes | label | 10 m | conocimiento_general (confianza alta). VERIFICAR. |
| `UMD/hansen/global_forest_change_2024_v1_12` | Pérdida de bosque (Hansen) | perdida_bosque_pct | treecover2000, loss, lossyear | 30 m | encontrado_en_busqueda — el catálogo indica que v1_12 (2024) sustituye a las anteriores. Sale una versión nueva cada año. |
| `JRC/GSW1_4/GlobalSurfaceWater` | Agua superficial histórica (JRC) | agua_pct (ocurrencia de agua: indicio de zonas inundables) | occurrence, max_extent | 30 m | conocimiento_general (confianza alta). VERIFICAR versión. |
| `WorldPop/GP/100m/pop` | Población (WorldPop 100 m) | poblacion_buffer | population | 100 m | conocimiento_general (confianza alta); cubre hasta 2020. VERIFICAR. |
| `JRC/GHSL/P2023A/GHS_POP` | Población (GHSL) | alternativa para poblacion_buffer | population_count | 100 m | conocimiento_general (confianza media). VERIFICAR. |
| `WCMC/WDPA/current/polygons` | Áreas protegidas (WDPA) | cruce con áreas protegidas (no trae zonificación núcleo/amortiguamiento) | (vector) | vector | conocimiento_general (confianza alta). VERIFICAR. |
| `COPERNICUS/S2_SR_HARMONIZED` | Sentinel-2 reflectancia de superficie | ndvi, cambios de vegetación, cicatrices de deslizamiento, vegetación invadiendo la vía | B4, B8, SCL/QA60 | 10 m | conocimiento_general (confianza alta). VERIFICAR. |

**Límites de la imagen satelital.** Sentinel-2 (10 m por píxel) NO permite ver baches ni grietas (miden centímetros a pocos metros). Sí sirve para: erosión y deslizamientos grandes, vegetación sobre el derecho de vía, zonas inundadas y cambios de uso del suelo. Los daños de la superficie de rodadura se detectan con el modelo propio sobre fotos/video (ml/).
