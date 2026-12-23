# 11 · Manual de datos para un caso real

> **Para qué sirve:** es la lista de **todo lo que hay que conseguir, y en qué orden**, para pasar de la maqueta (datos ficticios) a un
> **caso real**: un camino de Honduras con su condición levantada en campo, su contexto y su evidencia. Está pensado para ir marcando
> casillas conforme consigues cada dato, fase por fase.
>
> **Qué NO es:** no es el catálogo completo de fuentes (eso es [02](02_CATALOGO_DATOS.md), generado desde `data/catalog/datasets.yaml`) ni la
> hoja de ruta general ([05](05_PLAN_DE_TRABAJO.md), el plan maestro: **allí está el orden y los indicadores de cierre**). Las «fases» 0 a 6 de este manual son
> **solo agrupaciones de datos**; se corresponden con las etapas de 05 así: Fase 0 → E1, Fase 1 → E2, Fase 2 → E3, Fases 3 y 4 → E4, Fase 5 → carril de vulnerabilidad, Fase 6 → E6. Aquí se cruzan ambos con **lo que el sistema realmente exige hoy** (columnas,
> carpetas, formatos), y con el objetivo central ([10](10_OBJETIVO_Y_ESCENARIOS.md)): escenarios anclados a un lugar real.
>
> **Honestidad:** las fuentes institucionales son **pistas**, no enlaces comprobados. Cada una hay que abrirla desde tu PC y
> confirmar disponibilidad, formato y licencia antes de citarla (regla del catálogo). Lo que no consta se marca `VERIFICAR`.
> Las columnas y carpetas de este manual **sí** están leídas del código y del catálogo a la fecha de escritura (27-nov-2026).

---

## 0. Cómo se carga un dato real (léelo antes de empezar)

### 0.1 Dónde van los archivos

```
data/real/<dataset>/<archivo>     ← la app lo lee solo; esta carpeta NO se sube a git
```

Ejemplos: `data/real/red_vial/red_vial.shp`, `data/real/comunidades/comunidades.csv`, `data/real/inspecciones/inspecciones.csv`,
`data/real/proyectos/proyectos.json`, `data/real/dem/` (GeoTIFF del relieve).

- Formatos aceptados: shapefile completo, GeoPackage, GDB, GeoJSON, CSV, Excel.
- Si hay varios archivos en la carpeta, usa el que se llame igual que el dataset (`red_vial.*`); si no, el primero por orden alfabético.
- Si tus columnas no se llaman como pide el sistema, **no las renombres a mano**: descríbelas en `config/mapeo_columnas.yaml`
  (hay ejemplos comentados en el archivo).
- Sistema de coordenadas: lo normal es que el archivo traiga su `.prj`. Si no lo trae, declara `crs_origen` en el mapeo. CRS frecuentes
  en Honduras (cuál usa cada institución: **VERIFICAR** con el `.prj`): EPSG:4326, EPSG:32616 (UTM 16N), EPSG:32617, EPSG:26716 (NAD27, desfase de ~200 m si se confunde).
- Antes de cargar, prueba sin escribir nada:

```bash
python scripts/ingest.py --listar                                   # datasets y columnas que exige el sistema
python scripts/ingest.py red_vial mi_red.shp --solo-validar         # ¿valida? errores exactos si no
python scripts/ingest.py red_vial mi_red.shp --bbox lon0,lat0,lon1,lat1   # recortar a tu zona y dejar un archivo liviano
```

### 0.2 ⚠ La trampa: la app mezcla real con maqueta, dataset por dataset

Esto se verificó en `app/data/backends.py`: **para cada dataset, si hay un archivo real que valida, usa el real; si no existe o no valida,
cae silenciosamente a la maqueta ficticia.** Consecuencias para un caso real:

1. Si cargas solo la red vial real, las **comunidades, escuelas, amenazas, etc. seguirán siendo las ficticias** (en otra ubicación). Los
   indicadores de impacto de tu camino real saldrían de datos inventados o vacíos.
2. Un archivo real con errores **no da error**: la app lo ignora y muestra la maqueta. Hay que mirar el estado.
3. **Cómo comprobarlo:** abre **Red general → Datos**. Cada dataset debe decir `REAL`. Si dice `MAQUETA`, ese dato es ficticio; si trae
   errores de validación, ahí aparecen. **Un caso real no se da por bueno mientras algún dataset que use diga `MAQUETA`.**
4. Un dataset opcional sin dato real **no se debe dejar en maqueta en un caso real**: cárgalo vacío con las columnas correctas, o anota
   en el informe que ese análisis no aplica. `VERIFICAR` cómo se comporta la app con un archivo real vacío (no se probó).
5. El banner «DATOS DE MAQUETA» sigue visible mientras haya datos ficticios mezclados; no lo quites.

### 0.3 Identificadores que deben coincidir entre archivos

| Se usa | Debe coincidir con | Dónde falla si no |
|---|---|---|
| `carretera_id` (en `inspecciones`) | `carretera_id` de `red_vial` | la inspección no se asigna a ningún tramo |
| `inspeccion_id` (en `danos`) | `inspeccion_id` de `inspecciones` | el daño queda huérfano |
| `codigo` (en `indicadores_municipales`, `inform_municipal`) | `codigo` de `limites_admin` (4 dígitos: departamento + municipio) | el mapa de vulnerabilidad no se une |
| `tramo_id` (en `estadisticas_tramo`) | el que genera la app: carretera + abscisa en metros, p. ej. `RM02-06000` = km 6.0 | la estadística no se une al tramo |

Los **tramos** (500 m, `config/general.yaml: red.longitud_tramo_m`) los genera la app sola desde el eje de cada carretera, **de su
origen (km 0) hacia el final**. Por eso importa el **sentido de digitalización** de la línea.

---

## 1. Resumen: las seis fases

| Fase | Se consigue | Quién lo tiene | Esfuerzo | Sirve para |
|---|---|---|---|---|
| **0 · Decidir** | zona, camino, origen, permisos | tú | días | todo lo demás |
| **1 · Red y contexto** | red vial, comunidades, escuelas, salud, límites | abiertos + solicitudes | 1–3 semanas | que el camino exista en el sistema y tenga a quién servir |
| **2 · Campo** | video con GPS, inspección, daños, mediciones | **solo tú** | 1–3 días de campo + digitación | condición real del tramo (el corazón del caso) |
| **3 · Clima, relieve y ambiente** | DEM, lluvia, cauces, amenazas, áreas protegidas | abiertos + solicitudes | 1–3 semanas | riesgo climático, pendiente, tamizaje ambiental |
| **4 · Costos y mantenimiento** | precios reales, historial, tránsito | SIT / ONCAE / municipalidad | semanas (trámite) | costos con fuente, mantenimiento diferido |
| **5 · Vulnerabilidad municipal** | indicadores, INFORM | INE, PNUD, UNICEF… | semanas | contexto del municipio (opcional para un camino) |
| **6 · Escenarios** | reinspecciones, suelo, eventos de lluvia | **solo tú**, en el tiempo | meses | calibrar el motor de escenarios (**aún no existe**) |

**Caso mínimo creíble (lo que cubriría una primera versión):** Fase 0 + 1 + 2 + lo básico de la 3 (DEM y lluvia). Las fases 4–6 enriquecen,
pero un camino con condición real, comunidades reales y relieve real ya es un caso defendible. Lo que **no** se puede hacer sin la Fase 2 es
cualquier proyección: sin inspección no hay escenario (regla de oro, [10](10_OBJETIVO_Y_ESCENARIOS.md)).

---

## Fase 0 · Decidir y preparar (sin datos todavía)

Nada de esto se descarga: se decide. Solo tú puedes.

- [ ] **Elegir los dos caminos.** Con el **criterio único** de [12](12_GUIA_PASO_A_PASO_DOS_CASOS.md), Parte A2 (filtros eliminatorios, puntaje y ficha de candidato): dos caminos de 3 a 10 km en una misma zona. Este manual no define otro criterio.
- [ ] **Fijar el punto «origen»** (cabecera o mercado al que se dirige el camino) → `config/general.yaml`, bloque `red.origen` (nombre, lon, lat).
  Hoy es un punto ficticio. Define el árbol de dependencia de la red.
- [ ] **Hablar con la municipalidad (o el patronato) del lugar.** Para: permiso de levantar, saber qué datos propios tienen, y acordar
  **qué se publica y qué no**. Dejarlo por escrito.
- [ ] **Decidir qué se publica.** Regla del proyecto: los datos reales **no se publican**; solo agregados por tramo o comunidad. Nunca
  datos de hogares o personas.
- [ ] **Consentimiento para video.** Si un video lo graba otra persona, registrar su consentimiento (la app lo pide). Los videos entran
  «sin difuminar» (rostros y placas visibles) y **no se exportan** hasta que exista el paso de difuminado (`docs/09`, T7).
- [ ] **PC lista:** `pip install -r requirements.txt`, `pytest -q` en verde, app abre en `http://localhost:8000`.
- [ ] **Carpeta de trabajo:** `data/real/` existe; confirma que sigue ignorada por git (`.gitignore`).

**Listo cuando:** tienes un nombre de camino, su `carretera_id`, el origen en el YAML y una nota firmada o escrita de la municipalidad.

---

## Fase 1 · Red vial y contexto base

> **Fuentes abiertas ya comprobadas (1-dic-2026, detalle y licencia en [02](02_CATALOGO_DATOS.md)).** Probado y descargado en la prueba de Lepaterique: **Overpass** (OSM) para la red,
> **Giga** para escuelas (67 filas en el municipio de Lepaterique; OSM daba 2), **GeoNames** para nombres de aldeas y caseríos (sin población) y **WorldPop** para una estimación de población (no es censo).
> Comprobado que existen, **sin descargar** porque HDX respondió con un desafío anti-robots: **HDX COD-AB** para `limites_admin` y **HeiGIT** (predicción de superficie de las vías).
> Si HDX bloquea, se descarga desde el navegador y se guarda en `data/real/documentos/`. Cada dataset que se carga lleva un `FUENTE.json` con fuente, fecha y licencia
> (lo exige `scripts/subir_a_supabase.py`). Las fuentes oficiales (SIT, INE, Salud) siguen siendo las que cierran el caso.

Es lo que hace que el camino exista y que haya «a quién servir». Casi todo se puede empezar con fuentes abiertas y refinar luego con
oficiales. Marca cada dato como `REAL` en **Red general → Datos**.

| Dataset (carpeta en `data/real/`) | Geometría | Columnas **obligatorias** | Opcionales | Pista de fuente (VERIFICAR) | Listo cuando |
|---|---|---|---|---|---|
| `red_vial` | Líneas | `carretera_id` (único), `nombre`, `superficie` (`pavimentada` / `no_pavimentada`), `jerarquia` (`troncal` / `ramal`) | `clasificacion`, `ancho_m`, `tpda` | OpenStreetMap (descarga regional); oficial: SIT | todas las carreteras conectan con el origen, sin aviso de topología |
| `comunidades` | Puntos | `nombre`, `poblacion` | `viviendas` | INE (censo 2013 por aldea/caserío); OSM/HDX como apoyo | cada comunidad que usa el camino está, con año del dato anotado |
| `escuelas` | Puntos | `nombre` | `nivel` | Secretaría de Educación (con coordenadas y matrícula); OSM/HDX preliminar | las de la zona, con su ubicación revisada |
| `centros_salud` | Puntos | `nombre` | `tipo` | Secretaría de Salud (establecimientos con tipo y coordenadas); healthsites/OSM preliminar | ídem |
| `limites_admin` | Polígonos | `codigo` (único, 4 dígitos), `municipio`, `departamento` | — | HDX (límites administrativos), geoportal UNAH, INE | el código coincide con el de la matriz INFORM si la vas a usar |
| `puntos_interes` *(opcional)* | Puntos | `nombre`, `tipo` (`farmacia`, `clinica`, `mercado`, `acopio`, `albergue`) | — | OSM, levantamiento propio, municipalidad | alimenta solo el análisis de la zona (`#/red/zona`) |

**Detalles que importan:**

- **`red_vial`:** una línea por carretera, **digitalizada de su origen hacia el final**. Si la dibujaron al revés, los km salen invertidos y
  las inspecciones no calzan. `superficie` y `jerarquia` aceptan solo esos valores; si tu capa dice «tierra», «balasto» o «asfalto», tradúcelo
  en el mapeo (`valores:`), no a mano. `ancho_m` y `tpda` son opcionales, pero **tpda cambia la clasificación vial** (rangos con límite inferior incluido).
- **Año de cada dato.** Anótalo desde ya (para `anios_indicadores`, Fase 5). El censo de población es 2013; declarar el año es parte de la honestidad del sistema.
- **No mezclar fuentes sin decir cuál es cuál.** Si la red es de OSM y las comunidades del INE, que conste.
- **Solicitudes formales (SIT, INE, SEDUC, SESAL): envíalas ya**, porque son lo más lento. Si no responden, el portal de transparencia (IAIP) es la vía.
  Mientras tanto usa lo abierto y márcalo como preliminar.

---

## Fase 2 · Levantamiento de campo (lo que nadie más tiene)

Esta es la fase que cambia todo: convierte un camino en un **caso real**. Es también lo que financiaría el kit de captura.
La guía operativa es [`13_GUIA_DE_CAMPO.pdf`](13_GUIA_DE_CAMPO.pdf); aquí va **qué datos salen** y **cómo deben quedar** para entrar al sistema.

### 2.1 Qué llevar y qué registrar en cada visita

| Registro | Detalle | Para qué |
|---|---|---|
| **Fecha, hora, condición** | seco / húmedo / lluvia / noche / contraluz (valores que acepta la app) | interpretar el video y el estado de la superficie |
| **Clima del día y de los días previos** | lluvia reciente, sí/no y cuánto (observación o estación cercana) | ligar daños a lluvia (base del futuro modelo) |
| **Quién graba** | tú (`propio`) u otra persona (`otra_persona`, con consentimiento) | trazabilidad y privacidad |
| **Equipo y ajustes** | cámara, receptor GNSS, altura de montaje, resolución | repetir el método y estimar error |

### 2.2 Video con traza GPS (evidencia)

- **Formatos que acepta la app hoy** (lista en `config/evidencia.yaml`): video `.mp4`, `.mov`, `.m4v`, `.avi`, `.mkv`, `.webm`, `.wmv`, `.mts`, `.m2ts`, `.3gp`, `.mpg`,
  `.mpeg` (los lee OpenCV; si alguno no abre, se avisa); traza `.gpx`, `.srt` (telemetría incrustada), `.kml`/`.kmz` (Google Earth), `.tcx` (Garmin), `.geojson` o `.csv`
  (columnas de latitud y longitud; opcional, la hora).
- **La hora de cada punto importa.** Con hora (GPX, SRT, TCX, `gx:Track` de KML, CSV con hora) cada fotograma se ubica en el instante exacto. Una línea dibujada (KML,
  GeoJSON, CSV o GPX sin hora) **no trae hora**: la app lo acepta, pero **supone velocidad constante a lo largo de todo el video** y lo avisa. Si hubo paradas, o el video no
  empieza y termina justo en los extremos de la línea, los fotogramas quedan mal ubicados. Para el caso real conviene una traza con hora.
- **Un video con traza por camino o por tramo recorrido.** Debe estar a menos de 500 m del proyecto, o la app avisa que «no es de este lugar».
- **Error de posición:** el GPS de un celular tiene 5–10 m de error; con ese error, un fotograma de borde de tramo puede caer en el tramo vecino.
  Un receptor GNSS externo de respaldo (`.gpx` continuo) mejora el control y sirve para comprobar el recorrido.
- **Qué hace la app:** extrae un fotograma cada ~10 m (supuesto, ajustable: `config/evidencia.yaml`), lo asigna al tramo si cae a menos de 30 m del eje,
  y **una persona marca el daño en cada fotograma** (inspección asistida). **No hay modelo de visión entrenado**: nada se detecta solo.
- **Mínimo para que un tramo cuente:** 5 fotogramas revisados (supuesto). Con menos, el tramo queda **pendiente**; no se inventa un índice.
- **Cuidado:** lo grabado desde el parabrisas puede mostrar rostros y placas. No compartir.
- **Prueba de humo pendiente:** el módulo de video **no se ha probado con un clip real** (`docs/09`, T18). El primer recorrido real sirve también de prueba. `VERIFICAR` en un tramo corto antes de grabar 7 km.

### 2.3 Inspección visual: los dos CSV que lee el sistema

Son los datos que alimentan el índice de condición. Si el sistema tiene video marcado **y** CSV para el mismo tramo, se suman (`metodo` distingue).

**`data/real/inspecciones/inspecciones.csv`** (una fila por rango inspeccionado)

| Columna | Obligatoria | Qué poner |
|---|---|---|
| `inspeccion_id` | sí, única | un código tuyo, p. ej. `INS-2026-RM02-00000` |
| `carretera_id` | sí | exactamente el de `red_vial` |
| `km_ini`, `km_fin` | sí | abscisas en km **desde el origen** de esa carretera |
| `fecha` | sí | `AAAA-MM-DD` |
| `superficie` | sí | `pavimentada` o `no_pavimentada` |
| `metodo` | sí | `visual`, `modelo_vision` o `mixto` (hoy: `visual`) |
| `espesor_grava_cm` | no | solo no pavimentada; **medido**, no estimado |
| `alcantarillas_requeridas` | no | número de alcantarillas nuevas o a reemplazar |

**`data/real/danos/danos.csv`** (una fila por daño dentro de una inspección)

| Columna | Obligatoria | Qué poner |
|---|---|---|
| `inspeccion_id` | sí | el de la fila de `inspecciones` |
| `tipo` | sí | uno de los tipos de `config/condicion.yaml` (abajo) |
| `severidad` | sí | `baja`, `media` o `alta` |
| `extension_pct` | sí | % de la longitud inspeccionada afectada (0–100) |

Tipos de daño aceptados hoy:
- **No pavimentada:** `bache`, `ahuellamiento`, `erosion`, `corrugacion`, `seccion_transversal` (pérdida de bombeo), `drenaje_deficiente`, `perdida_grava`, `polvo`.
- **Pavimentada:** `grieta_longitudinal`, `grieta_transversal`, `piel_cocodrilo`, `bache`, `ahuellamiento`, `desprendimiento`, `parche_deteriorado`.

> Los rangos de severidad de `ml/classes.yaml` son **orientativos** y hay que confirmarlos con el manual antes de usarlos en campo
> (`docs/08`). Define tu criterio de severidad por escrito **antes** de salir, y úsalo igual en todas las visitas.

> **Captura en el celular:** estos dos CSV (y las mediciones de §2.4) se pueden levantar con QField y un formulario ya armado; ver [`17_FLUJO_CAMPO_QFIELD.md`](17_FLUJO_CAMPO_QFIELD.md) (probado en QGIS, **sin probar en celular**).

**Recomendaciones para que entre bien:**
- **Alinea los rangos a múltiplos de 500 m** (0.0–0.5, 0.5–1.0…), que es la longitud de tramo. La maqueta usa rangos de 1 km; cómo reparte la app un rango que cruza dos tramos **no se probó**. `VERIFICAR` con un caso corto.
- **Una inspección por tramo y fecha.** La repetición con otra fecha es una reinspección (valiosa para la Fase 6), no un error.
- **Sin inspección no hay índice.** Un tramo que no visites queda «pendiente»; no hay que rellenarlo.

### 2.4 Mediciones de campo que **aún no lee la app** pero que el motor de escenarios va a necesitar

Anótalas **desde la primera visita**, aunque hoy no tengan columna: re-visitar solo para medir esto cuesta caro. Guárdalas en una hoja aparte
con `carretera_id`, `km`, `fecha`.

| Medición | Cómo | Por qué importa |
|---|---|---|
| Ancho real de la calzada | cinta o medidor láser, cada ~100–200 m | capacidad y volumen de material |
| Espesor de capa de rodadura / balasto | calicatas o puntos de prueba | duración de la solución |
| Pendiente transversal (bombeo) | nivel de mano | drenaje superficial |
| Estado de cunetas y salidas de agua | foto + descripción | principal causa de daño por lluvia |
| Alcantarillas: cantidad, diámetro, estado, obstrucción | conteo y foto | cruces de cauce y riesgo |
| Cruces de quebrada (vados, badenes) | foto + coordenada | ligado a la capa de cauces |
| Evidencia de erosión, cárcavas, taludes inestables | foto + coordenada + extensión | cuánta lluvia resiste el tramo |
| Material superficial y suelo | clasificación visual; muestras si se puede | duración y tratamiento |
| Puntos de deslave o corte anteriores | testimonio local + coordenada + fecha | historial de eventos (base del modelo) |

### 2.5 Datos complementarios del tramo

| Dato | Detalle | Cuándo |
|---|---|---|
| **Conteo de tránsito** | 3–7 días en 3–5 puntos; por tipo de vehículo | si no, `tpda` queda vacío y la clasificación vial se hace sin él |
| **Suelo (D5)** | AASHTO o SUCS, IP, % que pasa el tamiz N.º 200, CBR si hay | calicatas y laboratorio; **hoy no entra al sistema** (falta dataset, `docs/09` T1) |
| **Registro de eventos** | cortes, derrumbes, lavados: fecha, tramo, lluvia asociada | **base del futuro modelo predictivo**; empezar a llevarlo ya |
| **Testimonios de la comunidad** | cuándo se corta el paso, cuánto dura, qué se pierde | contexto y validación; sin datos personales |

**Listo cuando:** `inspecciones` y `danos` dicen `REAL` en **Red general → Datos**, cubren ≥ 80 % de los tramos del caso, y al menos un tramo
tiene video con ≥ 5 fotogramas revisados.

---

## Fase 3 · Clima, relieve y ambiente

Con esto el sistema calcula riesgo climático, pendiente y tamizaje ambiental. Casi todo es abierto y se calcula en tu PC o en Earth Engine (la app **nunca** llama a Earth Engine en vivo).

| Dato | Dataset / ruta | Columnas / formato | Pista de fuente (VERIFICAR) | Nota |
|---|---|---|---|---|
| **Relieve (DEM)** | GeoTIFF en `data/real/dem/` | ráster | Copernicus GLO-30 (~30 m); `scripts/adquirir.py --solo copernicus_dem` lo baja | **el perfil del terreno solo es indicativo**: pixel de unas decenas de metros y error vertical. No sustituye una nivelación topográfica |
| **Lluvia observada** | `clima_grilla` (puntos) **o** `estadisticas_tramo` (por tramo) | `lluvia_anual_mm`, `lluvia_max_24h_mm`, `pendiente_pct` | CHIRPS (dominio público), ERA5; estaciones CENAOS | se genera con `scripts/raster_a_grilla.py` o, para la lluvia por vía, con `python scripts/adquirir.py --solo open_meteo_lluvia` |
| **Estadísticas por tramo** | `estadisticas_tramo` | `tramo_id`, + `lluvia_*`, `pendiente_*`, `bosque_pct`, `perdida_bosque_pct`, `agua_pct`, `poblacion_buffer`, `ndvi` (todas opcionales salvo el id) | script de Earth Engine propio del repo | sustituye a la grilla cuando existe |
| **Cauces** | `cauces` | `nombre?`, `orden?` | HydroSHEDS, hidrografía oficial, OSM | marca los **cruces de cauce** en el camino |
| **Amenazas** | `amenazas` | `tipo` (`inundacion` / `deslizamiento`), `nivel` (`baja` / `media` / `alta`) | COPECO, plan municipal de gestión de riesgo | si el mapa trae «muy alta», tradúcela a `alta` en el mapeo |
| **Áreas protegidas** | `areas_protegidas` | `nombre`, `zona` (`nucleo` / `amortiguamiento`), `categoria?` | ICF (zonificación); WDPA como referencia | si no trae zonificación, cargar todo como `amortiguamiento` y pedir la zonificación al ICF |
| **Bosque** | `bosque` | `tipo?` | Global Forest Watch / WorldCover (verificar licencia); mapa forestal ICF | informativo para el tamizaje |
| **Zonas productivas** | `zonas_productivas` | `cultivo`, `nombre?` | IHCAFE / SAG; datos de productores son **sensibles** | solo agregados por zona, nunca fincas individuales |
| **Clima futuro** | `config/clima.yaml` | cambios % de CMIP6 (SSP2-4.5, SSP5-8.5) | portales CMIP6 / Climate Change Knowledge Portal | hoy son **supuestos**; declarar el modelo y el periodo |

**Listo cuando:** DEM real cargado, lluvia real por tramo, y `cauces` y `amenazas` en `REAL`. El tamizaje ambiental solo levanta **alertas**:
no es un trámite ni una categorización legal (la categoría la decide la Tabla de Categorización Ambiental vigente).
Revisa a mano ≥ 10 tramos contra esa tabla antes de confiar en las alertas.

---

## Fase 4 · Costos y mantenimiento

Hoy los 13 costos de `config/tratamientos.yaml` son **de relleno**. Un costo real exige **fuente y fecha**.

| Dato | Qué extraer | Dónde buscarlo (VERIFICAR) | Dónde queda |
|---|---|---|---|
| **Precios unitarios** | por km de conformación, m³ de material selecto balastado, m³-km de acarreo, m² de enchape de cunetas, ml de alcantarilla y limpieza, % de administración delegada | contrato o acta de adjudicación de procesos de red no pavimentada de la SIT en HonduCompras y ONCAE (LPR-SIT-108-2022 y otros) | `config/tratamientos.yaml` con `estado: referenciado` y `fuente` (D1, D2, D8) |
| **Historial de mantenimiento** | por carretera y km: fecha de la última intervención, tipo de actividad, costo | SIT, municipalidad, patronato | **falta el dataset** (`docs/09`, D4 / T4); sin él el sistema asume que todo está vencido |
| **Ciclos y vida útil** | cada cuántos años se repite cada tratamiento | tu experiencia + SIECA 2023 (**no trae años ni precios**) | `config/ciclo.yaml` (P3) |
| **Capacidad económica del municipio** | presupuesto de inversión vial anual | municipalidad, inversión pública | `config/priorizacion.yaml` |

> Los precios de 1996 que cita el Manual de Carreteras **no sirven**. Los manuales leídos (SIECA 2010 y 2023) **no traen precios**.
> Si el formulario de precios del pliego viene en blanco (como el de LPR-SIT-108-2022), hay que buscar el contrato.

**Listo cuando:** ≥ 6 tratamientos con costo `referenciado` y contrato citado.

---

## Fase 5 · Vulnerabilidad municipal (opcional para un solo camino)

Aporta contexto del municipio al que pertenece el camino. Para un caso de un solo camino no es indispensable.

| Dato | Dataset | Columnas obligatorias | Fuente (VERIFICAR) |
|---|---|---|---|
| Indicadores del municipio | `indicadores_municipales` | `codigo`, `poblacion` (el resto opcional: NBI, analfabetismo, ingreso, desempleo, tiempos de viaje, % red sin pavimentar, amenazas, café…) | INE, PNUD (IDH municipal 2022), SEDUC, SESAL |
| Año de cada indicador | `anios_indicadores` | `campo`, `anio` | tú, al cargar cada indicador |
| INFORM municipal | `inform_municipal` | `codigo`, `riesgo_actual` | matriz INFORM Honduras (UNICEF + municipalidades) |

**Reglas con la matriz INFORM:** las condiciones de uso están **pendientes**; **no se sube ni se redistribuye**, vive en `data/real/`. Pide permiso
por escrito a quien la elaboró. Se importa con `python scripts/importar_inform_honduras.py <matriz.xlsx> --solo-validar` primero.
Verifica el sentido de «Capacidad de respuesta» (¿más alto = más capacidad o más carencia?) y revisa los años de NBI y alfabetismo, que no coinciden con su fuente citada.

---

## Fase 6 · Datos para el motor de escenarios (aún no existe)

El motor de escenarios (T20) **no está construido**. Lo que sigue es lo que hay que **empezar a reunir ya**, porque el tiempo es lo único
que no se puede comprar: cada reinspección calibra el modelo.

| Dato | Cómo se obtiene | Por qué |
|---|---|---|
| **Reinspecciones del mismo tramo** | repetir la Fase 2 en el mismo tramo, p. ej. antes y después de la temporada de lluvias | es **el** dato de calibración: cuánto se degrada por año y por lluvia |
| **Lluvia entre inspecciones** | CHIRPS / ERA5 / estación cercana, por tramo y fecha | ligar deterioro a lluvia acumulada y a eventos fuertes |
| **Fecha y estación de cada obra** | acta de obra, municipalidad | efecto de ejecutar en verano o al inicio de lluvias |
| **Tratamiento aplicado y su calidad** | qué se hizo, con qué material, cómo se compactó | duración de la solución |
| **Tránsito (cambios)** | conteos repetidos | efecto de más carga |
| **Suelo por tramo** | calicatas y ensayos (D5) | resistencia a la erosión |

Tres preguntas que **solo tú** puedes responder para diseñar el motor (están también en [10](10_OBJETIVO_Y_ESCENARIOS.md)): qué unidad de lluvia
te resulta natural, qué significa «resistir» lluvia, y cuáles son las 3–5 variables que más mueven la duración de una solución en tu experiencia.

---

## Anexo A · Tabla maestra de datasets

`oblig.`: ¿el sistema lo exige para funcionar con sentido en un caso real? (`Sí`, `Recomendado`, `Opcional`). Estado a marcar tú.

| Dataset | Fase | Oblig. | Geometría | Estado |
|---|---|---|---|---|
| `red_vial` | 1 | Sí | Líneas | ☐ |
| `comunidades` | 1 | Sí | Puntos | ☐ |
| `escuelas` | 1 | Recomendado | Puntos | ☐ |
| `centros_salud` | 1 | Recomendado | Puntos | ☐ |
| `limites_admin` | 1 | Recomendado | Polígonos | ☐ |
| `puntos_interes` | 1 | Opcional | Puntos | ☐ |
| `inspecciones` | 2 | Sí | tabla | ☐ |
| `danos` | 2 | Sí | tabla | ☐ |
| video + traza (en el proyecto) | 2 | Recomendado | `.mp4` + `.gpx`/`.srt` | ☐ |
| `dem` | 3 | Recomendado | ráster | ☐ |
| `clima_grilla` o `estadisticas_tramo` | 3 | Recomendado | puntos / tabla | ☐ |
| `cauces` | 3 | Recomendado | Líneas | ☐ |
| `amenazas` | 3 | Recomendado | Polígonos | ☐ |
| `areas_protegidas` | 3 | Recomendado | Polígonos | ☐ |
| `bosque` | 3 | Opcional | Polígonos | ☐ |
| `zonas_productivas` | 3 | Opcional | Polígonos | ☐ |
| `tratamientos.yaml` (costos) | 4 | Recomendado | YAML | ☐ |
| `indicadores_municipales` | 5 | Opcional | tabla | ☐ |
| `anios_indicadores` | 5 | Opcional | tabla | ☐ |
| `inform_municipal` | 5 | Opcional | tabla | ☐ |
| `proyectos` | — | Sí | JSON | ☐ |

`proyectos` (`data/real/proyectos/proyectos.json`): los proyectos reales con su `carretera_id`, `km_ini`, `km_fin`, `tratamiento` y presupuesto;
sigue la estructura de `data/sample/proyectos.json`. Cada proyecto tiene además una **ficha de generalidades** que se completa desde la app.

---

## Anexo B · Pasos para cargar y comprobar un dato

1. Copia el archivo a `data/real/<dataset>/`.
2. `python scripts/ingest.py <dataset> <archivo> --solo-validar` → corrige errores en `config/mapeo_columnas.yaml`.
3. Cuando valida, repite sin `--solo-validar` (deja un GeoJSON/CSV normalizado) o deja el archivo tal cual: la app lo lee igual.
4. Abre **Red general → Datos**: el dataset debe decir `REAL` y mostrar el número de registros esperado.
5. Revisa en el **mapa** que el dato cae donde debe (un shapefile en NAD27 tomado como WGS84 se corre ~200 m).
6. `pytest -q` completo: los datos reales no deben romper nada.
7. Anota en una hoja: dataset, fuente, institución, fecha de descarga, **año del dato**, licencia, quién lo entregó.

## Anexo C · Qué NO subir a git ni publicar

- Cualquier cosa de `data/real/` (red oficial, matrices, videos, fotogramas, inspecciones propias).
- La **matriz INFORM Honduras** (condiciones de uso pendientes).
- Datos de hogares o personas; ubicaciones de viviendas o fincas individuales.
- Videos sin difuminar; credenciales, `.env`; pesos de modelos entrenados.

Lo que sí se publica: código, metodología, plantillas de campo y resultados **agregados** acordados con la municipalidad.

## Anexo D · Plantillas de arranque (ejemplos, **no son datos reales**)

`inspecciones.csv`
```csv
inspeccion_id,carretera_id,km_ini,km_fin,fecha,superficie,metodo,espesor_grava_cm,alcantarillas_requeridas
INS-AAAA-<CARRETERA>-00000,<CARRETERA>,0.0,0.5,AAAA-MM-DD,no_pavimentada,visual,<cm medido>,<n>
```

`danos.csv`
```csv
inspeccion_id,tipo,severidad,extension_pct
INS-AAAA-<CARRETERA>-00000,erosion,media,<0-100>
INS-AAAA-<CARRETERA>-00000,drenaje_deficiente,alta,<0-100>
```

Hoja de mediciones de campo (Fase 2.4) — columnas sugeridas: `carretera_id, km, fecha, medicion, valor, unidad, foto, lat, lon, observacion`.

---

## Anexo E · Qué se espera de la autora en cada fase (resumen)

- **Fase 0:** decidir zona, origen, qué se publica; hablar con la municipalidad.
- **Fase 1:** enviar solicitudes formales; descargar lo abierto; revisar sentido y códigos.
- **Fase 2:** definir criterio de severidad por escrito; levantar; marcar fotogramas; digitar CSV.
- **Fase 3:** revisar 10 tramos contra la tabla ambiental; validar que el DEM sea el adecuado.
- **Fase 4:** conseguir contratos; decidir ciclos (P3) y régimen (P4).
- **Fase 5:** pedir permiso por escrito para la matriz INFORM.
- **Fase 6:** reinspeccionar en el tiempo; responder las preguntas del motor.

> Todo parámetro que cargues en `config/` declara `estado` y `fuente`; **nunca `verificado`**: solo una persona responsable valida.
