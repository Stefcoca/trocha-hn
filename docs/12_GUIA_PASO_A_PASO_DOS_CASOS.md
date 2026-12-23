# 12 · Guía paso a paso: dos casos funcionales, de principio a fin

> **Para qué sirve:** es la **secuencia de acciones** para pasar de la maqueta (datos ficticios) a **dos casos reales y funcionales**:
> dos caminos cortos de una misma zona, con su condición levantada en campo y su contexto cargado. Cada paso dice qué haces, cómo
> sabes que salió bien y qué hacer si falla.
>
> **Orden y cierre:** el orden de trabajo y los indicadores de cierre están en [05 · Plan maestro](05_PLAN_DE_TRABAJO.md). Las partes de esta guía se corresponden con sus etapas:
> A → E1 · B, C, D → E0 y E2 · E, F, G → E3 · H → E4 · I → controles de E3 y E4, cierre en E5 · J → E5 · K y L → E5 y E8. La lista de A1 es el indicador I5.1.
>
> **Cómo se relaciona con los otros documentos** (no los repite; los enlaza):
> - [11 · Manual de datos](11_MANUAL_DE_DATOS_CASO_REAL.md): **qué** datos conseguir, con sus columnas, formatos y fuentes. Aquí se enlaza por fase.
> - [Guía de campo (PDF)](13_GUIA_DE_CAMPO.pdf): **cómo** se recoge en campo, explicado con ejemplos sencillos. Aquí se ordena dentro de la secuencia.
> - [09 · Pendientes](09_PENDIENTES_Y_PASOS_PC.md) y [10 · Objetivo y escenarios](10_OBJETIVO_Y_ESCENARIOS.md): lo que falta y la idea madre.
>
> **Estado y honestidad (28-nov-2026).**
> - **Comprobado al escribir esta guía:** los comandos de instalación (`pip install`, `npm ci`, `npm run build` y `npm run check`: 125 pruebas del
>   front pasan), las rutas y los textos de pantalla (leídos del código), los nombres de carpetas y los parámetros de `config/evidencia.yaml`.
> - **NO comprobado:** el flujo de video con un **clip real de celular** (`docs/09`, T18), Earth Engine con credenciales reales, y la interfaz
>   vista en un navegador con datos reales. El primer recorrido real **es también la prueba**: por eso existe el paso «prueba de 2 km».
> - Las fuentes institucionales son pistas, no enlaces comprobados. Todo lo marcado `VERIFICAR` hay que confirmarlo en tu PC.
> - El alcance es **decidir, no dar seguimiento** (`frontend/CLAUDE.md`): estos casos sirven para entender un camino y comparar opciones, no para
>   controlar obras.

---

## Cómo leer cada paso

| Marca | Significa |
|---|---|
| **Haz** | la acción concreta |
| **Sabrás que salió bien** | una comprobación que puedes ver en pantalla o en un archivo |
| **Si falla** | la causa más probable y qué hacer |

Los comandos están pensados para **Windows (PowerShell)**, que es lo que sugieren los textos de la app («Copiar como ruta de acceso» del Explorador). En
Mac o Linux, cambia `.venv\Scripts\Activate.ps1` por `source .venv/bin/activate` y `copy` por `cp`.

---

# PARTE A · Decidir (antes de tocar nada)

## A1 · Qué es un «caso funcional» (la meta)

Un caso está **hecho** cuando se cumplen **todas** estas condiciones. Úsalas como lista de cierre al final (Parte I).

- [ ] **1.** Los datasets que usa el caso dicen **`REAL`** en *Red general → Datos* (ninguno en `MAQUETA`; ver la trampa en el paso C5).
- [ ] **2.** La **red vial** del caso está cargada, con sus tramos conectados al origen y **sin avisos de topología**.
- [ ] **3.** Al menos **el 80 % de los tramos** del caso tiene condición levantada (video revisado o CSV de inspección). Los demás figuran como **pendientes**, no rellenados.
- [ ] **4.** Cada tramo con video tiene **5 o más fotogramas revisados** (mínimo de la app; supuesto).
- [ ] **5.** La **ficha** del punto de estudio tiene completas todas las variables obligatorias.
- [ ] **6.** Hay **DEM real** (relieve) y **lluvia real**, o queda escrito que aún no.
- [ ] **7.** Hiciste el **control de calidad**: comparaste **5 tramos** contra tus notas de campo y **10 tramos** contra la tabla ambiental (paso I1 e I5).
- [ ] **8.** La **hoja de control de fuentes** está completa (fuente, institución, fecha de descarga, año del dato, licencia).
- [ ] **9.** Sabes y puedes decir **qué es supuesto**: costos, ciclos, severidades y umbrales.

**Lo que un caso funcional todavía NO da** (para no prometerlo): proyecciones del futuro (el motor de escenarios no existe, T20), detección
automática de daños (no hay modelo entrenado), costos reales (los de `config/tratamientos.yaml` son de relleno hasta conseguir precios).

## A2 · Elegir los dos caminos: un solo criterio

> **Este es el único criterio para elegir el sitio** (antes estaba repartido entre este documento, el manual 11 y los pendientes de 09). Tamaño: **dos caminos
> de 3 a 10 km en una misma zona**. Los puntajes y radios son **criterios de trabajo y supuestos**, no un método validado; los radios del sistema (2 000 m y 1 000 m) salen de
> `config/general.yaml` y también son supuestos. Qué entrega cada institución **hay que verificarlo** (`VERIFICAR`).

### A2.1 · Lo que necesito de un lugar (la lista completa)

Tres niveles. **A** sin esto no hay caso. **B** sin esto el caso es pobre. **C** enriquece, se puede dejar para después.

#### Nivel A · Imprescindible

| # | Qué necesito | Para qué sirve (en simple) | De dónde sale | Si no lo tengo |
|---|---|---|---|---|
| N-A1 | **El camino dibujado**: línea desde el origen hasta el final, con un código, si es de tierra o pavimentado | Es el camino «existe» en el sistema; de ahí salen los tramos de 500 m | OpenStreetMap, la SIT, o lo dibujo yo con un GPS | **No hay caso.** Sin esto la app usa la maqueta |
| N-A2 | **Condición real del camino** (qué daños tiene y qué tan graves) | Es el corazón: sin condición no hay tratamiento ni prioridad | Mi video + GPS revisado fotograma a fotograma, o mi inspección a pie | Los tramos quedan «pendientes»; el sistema **no inventa** un índice |
| N-A3 | **A quién sirve**: comunidades con su población, escuelas y centros de salud | La razón social de intervenir un camino | Censo (año 2013), Educación, Salud, o un listado que arme yo con la municipalidad | Prioridad por condición solamente, sin lo social |
| N-A4 | **Municipio y límites** | Saber en qué municipio cae y qué datos municipales aplican | Límites administrativos oficiales | El municipio sale vacío |
| N-A5 | **Punto de origen**: hacia dónde sale la gente y la producción (cabecera o mercado) | Mide qué tramos «aíslan» a los demás si se cortan | Lo decido yo | La red no se conecta |
| N-A6 | **Permiso y apoyo local** (municipalidad o patronato) | Acceso, seguridad, información propia | Una conversación y un correo o acta | Riesgo de no poder levantar o publicar |

#### Nivel B · Muy útil

| # | Qué necesito | Para qué sirve | De dónde sale | Si no lo tengo |
|---|---|---|---|---|
| N-B1 | **Relieve (DEM)** | Pendiente real y perfil del camino | Copernicus GLO-30 / SRTM (gratis) | Se usa un relieve ficticio y la sección Terreno lo avisa |
| N-B2 | **Lluvia** (media anual y máxima en 24 h) | Riesgo climático del tramo | CHIRPS u otra fuente (gratis) | Riesgo climático de maqueta |
| N-B3 | **Ríos y quebradas** | Dónde el camino cruza agua | OpenStreetMap, IGN u otra fuente nacional (**VERIFICAR**) | Cruces no detectados |
| N-B4 | **Zonas productivas** (cultivo, café, ganado) | Qué producción depende del camino | Mapas de uso del suelo, o lo levanto con la comunidad | Sin factor productivo |
| N-B5 | **Mediciones a mano**: ancho, espesor de balasto, cunetas, alcantarillas | Datos que la cámara no ve y que usará el motor de escenarios | Cinta, pala, formulario de campo | El caso funciona; el motor de escenarios no tendrá con qué calibrar |
| N-B6 | **Suelo** (descripción y, donde cambia, muestra a laboratorio) | El suelo decide qué tratamiento aguanta | Calicatas y laboratorio | **No se puede recomendar tratamiento por suelo**; solo reglas generales |
| N-B7 | **Historial de mantenimiento con fechas** (cuándo se pasó la motoniveladora, se balastó, se limpiaron cunetas) | Es el dato de oro para calibrar «cuánto dura una solución» | Municipalidad, SIT, vecinos, bitácoras | El caso funciona; no se podrá calibrar duración |
| N-B8 | **Tránsito** (conteos de vehículos) | Clasifica el camino y pesa en la prioridad | Conteo propio de 1 a 3 días | Se usa un valor supuesto |

#### Nivel C · Complementario

| # | Qué necesito | Para qué sirve |
|---|---|---|
| N-C1 | Amenazas (deslizamientos, inundación) | Riesgo del camino |
| N-C2 | Áreas protegidas y bosque | Alertas ambientales (no es trámite legal) |
| N-C3 | Albergues, farmacias, mercados, centros de acopio | Cobertura de servicios por comunidad (`zona`) |
| N-C4 | Costos reales (contratos, precios de la SIT) | Costos de tratamiento propios; hoy son de relleno |
| N-C5 | Vulnerabilidad municipal (INFORM y otros) | Contexto municipal (la matriz INFORM no se redistribuye) |
| N-C6 | Antecedentes de proyectos en el camino | Evitar repetir estudios, conseguir planos |

> **Resumen rápido:** con **Nivel A completo + N-B1 + N-B2** ya tienes un **caso defendible**. Con **N-B5 + N-B6 + N-B7** además puedes empezar el motor de escenarios. Todo lo demás enriquece.

---

### A2.2 · Qué mirar «alrededor» de un lugar candidato

Antes de decidir un sitio, haz un **inventario de lo que hay cerca**. Se hace en una sola sesión en el escritorio con QGIS, Google Earth u OpenStreetMap.

#### El inventario (por candidato)

| Pregunta | Cómo la respondo | Radio sugerido |
|---|---|---|
| ¿Qué comunidades dependen de este camino? ¿cuántas personas? | Cuento las comunidades pegadas al camino y sumo población | **2 000 m** (el del sistema; una comunidad se asigna al tramo más cercano si está a menos de esto) |
| ¿Hay escuelas y centros de salud sobre el camino? | Cuento puntos | **1 000 m** (el del sistema) |
| ¿Hay producción que sale por este camino? | Miro el uso de suelo y pregunto en la comunidad | el mismo radio de comunidades |
| ¿Hacia dónde sale la gente? ¿hasta dónde llega? | Sigo el camino hasta la cabecera o el mercado | el largo del camino |
| ¿Cruza quebradas o ríos? ¿cuántas veces? | Miro cauces y la imagen satelital | todo el camino |
| ¿Hay pendientes fuertes? | Lectura rápida del relieve | todo el camino |
| ¿Hay zonas de deslizamiento o inundación? | Amenazas disponibles, o la memoria de la gente | todo el camino |
| ¿Hay áreas protegidas o bosque? | Capas oficiales | 500 m a cada lado (sugerido, supuesto) |
| ¿Hay otros caminos que lo conectan? ¿tiene alternativa? | Miro la red a su alrededor | 5 km |
| ¿Hay obras previas o proyectos? | Pregunto a la municipalidad | el camino |

#### Los radios son supuestos

Los de 2 000 m y 1 000 m están en `config/general.yaml` como valores de trabajo. Si tu zona es muy dispersa o muy densa, **cámbialos allí** (no en el código) y anota por qué. El resultado de «a quién sirve» **depende de ellos**, así que declara el radio cuando muestres el caso.

---

### A2.3 · Cómo elegir: método, filtros y puntos

#### Método en cuatro pasos

1. **Lista larga (3 a 5 candidatos).** Caminos de 3 a 10 km que ya conozcas o de los que te hablen personas confiables. No hace falta saber mucho de cada uno todavía.
2. **Ficha de cada candidato** (la ficha de abajo): la llenas desde el escritorio con el inventario de A2.2, **sin ir a campo**.
3. **Puntaje** (los criterios de abajo): tabla de comparación, dos filtros eliminatorios y criterios con puntos.
4. **Reconocimiento (medio día)** de los dos o tres mejores: lo recorres, conoces a alguien de la comunidad y decides. **El puntaje ordena; la visita decide.**

#### Los criterios (filtros y puntos)

**Filtros eliminatorios** (si falla uno, descartas el candidato, aunque tenga buen puntaje):

| Filtro | Pregunta |
|---|---|
| **Seguridad** | ¿Puedo ir y volver con seguridad, varias veces, sin ir sola? (lo evalúas tú y con la gente local; no lo evalúo yo) |
| **Acceso en tiempo** | ¿Puedo llegar a él en un tiempo razonable de ida y vuelta, para repetir la visita? (la reinspección es lo más valioso) |
| **Permiso** | ¿Puedo hablar con la municipalidad o el patronato y tener su aprobación? |

**Criterios con puntos** (0 = no, 1 = en parte, 2 = sí). Los puntos máximos que propongo reflejan **qué hace al caso más defendible**; son tu decisión, cámbialos si piensas distinto:

| Criterio | Pregunta | Máx. |
|---|---|---|
| **Largo adecuado** | ¿Mide entre 3 y 10 km (se puede grabar en un día)? | 2 |
| **No pavimentado** | ¿Es de tierra o balasto (el foco del sistema)? | 2 |
| **Variedad de condición** | ¿Tiene tramos buenos y malos? Un camino todo igual enseña poco | 2 |
| **Gente que lo usa** | ¿Hay varias comunidades, escuela o centro de salud que dependen de él? | 2 |
| **Producción** | ¿Sale producción (café, granos, etc.) por ahí? | 1 |
| **Historial de mantenimiento con fechas** | ¿Alguien sabe cuándo fue la última intervención? (clave para calibrar) | 2 |
| **Datos cercanos** | ¿Hay comunidades, escuelas y límites ya disponibles o fáciles de armar? | 2 |
| **Cruces y relieve** | ¿Tiene cruces de quebrada, pendientes o puntos críticos que enseñen algo? | 1 |
| **Apoyo local** | ¿Hay alguien en la zona (líder, técnico municipal) que te acompañe? | 2 |
| **Se puede repetir en otra época** | ¿Puedo volver en seca y en lluvia? | 2 |

**Total máximo: 18.** Referencia de lectura: 14 o más = candidato fuerte; 9 a 13 = posible; menos de 9 = mejor otro. (Valores de trabajo: supuestos.)

#### Ficha de candidato (copiar una por camino)

```
Nombre del camino:                    Municipio:
Código propuesto (carretera_id):      Largo aproximado (km):
Punto de origen (cabecera o mercado):
Comunidades servidas (nombre y población aprox.):
Escuelas y centros de salud sobre el camino:
Producción que sale por ahí:
Cruces de quebrada o río (cuántos):   Pendientes fuertes (sí/no, dónde):
Última intervención conocida (fecha y qué se hizo):
Quién me la contó / de dónde sale ese dato:
Datos que ya existen (red, comunidades, escuelas, límites, DEM):
Contacto local (nombre y teléfono):
Seguridad (qué sé y de quién):
Tiempo de viaje desde mi casa (ida):
FILTROS: seguridad [ ]  acceso [ ]  permiso [ ]
PUNTAJE: ____ / 18
Observaciones:
```

#### Qué recomiendo mirar con más cuidado (mi criterio, no norma)

- **Un camino con historial fechado vale más que uno «bonito».** Si sabes que se pasó la motoniveladora en abril, esa fecha más una reinspección en octubre son la base de tu primera calibración de «cuánto dura».
- **Evita los extremos.** Un camino impecable o uno intransitable enseñan poco. Los mejores tienen de todo un poco.
- **Para el segundo caso**, busca un contraste a propósito: otra pendiente, otro suelo o más cruces de quebrada, pero **en la misma zona**, para reutilizar los datos de contexto.
- **No elijas por la disponibilidad de datos únicamente.** Si el camino tiene todos los datos pero nadie lo usa, el caso no cuenta una historia.

---

### A2.4 · Los dos caminos elegidos: A de referencia, B de contraste

**Recomendación: los dos casos, en la misma zona y con el mismo origen.** Así los datos de contexto (comunidades, escuelas, DEM, lluvia, límites)
se cargan **una sola vez** y sirven para ambos, y *Red general → Prioridad* puede comparar los dos caminos con sentido.

| Criterio | Caso A (el de referencia) | Caso B (el de contraste) |
|---|---|---|
| Largo | 3 a 10 km (suficiente para una demostración) | 3 a 10 km |
| Qué demuestra | que el ciclo completo funciona en un camino fácil de recorrer | que el sistema distingue condiciones distintas |
| Acceso | el más fácil de llegar y repetir | puede ser más difícil |
| Condición | variada (tramos buenos y malos) | diferente a A: p. ej. más pendiente, más cruces de quebrada o un suelo distinto |
| Superficie | no pavimentada | no pavimentada (o uno pavimentado si quieres probar los dos tipos) |

Llena esto **antes de seguir** (se usa en todo lo demás):

| | Caso A | Caso B |
|---|---|---|
| Nombre del camino | | |
| `carretera_id` (un código tuyo, sin espacios, p. ej. `RM-A`) | | |
| Municipio | | |
| Punto de origen (cabecera o mercado al que se dirige) | | |
| Largo aproximado (km) | | |
| Por qué lo elegí | | |

## A3 · Decisiones por escrito

- [ ] **Origen de la red** (cabecera o mercado). Se escribe en `config/general.yaml` (paso C2).
- [ ] **Qué se publica y qué no.** Regla del proyecto: los datos reales no se publican; solo agregados por tramo o comunidad.
- [ ] **Municipalidad.** Hablar con la municipalidad o el patronato: permiso para levantar, qué datos propios tienen, y qué se puede mostrar. Dejarlo por escrito.
- [ ] **Criterio de severidad** de los daños (baja, media, alta) **escrito antes de salir** y usado igual en todas las visitas. Punto de partida: los rangos de
  `ml/classes.yaml` (orientativos, no validados) y [08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md). Sin esto, dos días de campo no son comparables.
- [ ] **Fuente normativa activa** para balasto y conformación: hoy es `sieca_2023`, decisión **provisional** tuya del 16-nov-2026 (`config/criterios_normativos.yaml`);
  no la cambies sin decidirlo (`docs/09`, P6).
- [ ] **Solicitudes formales de datos** (SIT, INE, Educación, Salud, ICF, COPECO): **envíalas hoy**, porque son lo más lento. Mientras llegan, usa lo abierto y márcalo como
  preliminar ([11](11_MANUAL_DE_DATOS_CASO_REAL.md), Fase 1).

---

# PARTE B · Preparar tu PC

## B1 · Traer la última versión y comprobar que está sana

**Haz** (en PowerShell, dentro de la carpeta del proyecto):

```powershell
git checkout claude/dreamy-carson-hwdzny
git pull origin claude/dreamy-carson-hwdzny
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
pytest -q
```

**Sabrás que salió bien:** `pytest` termina con todas las pruebas en verde. Si falla **una** sola llamada `test_regenerar_el_dem_da_el_mismo_archivo`, no es tu culpa:
compara un GeoTIFF byte por byte y depende de la versión de las librerías geoespaciales; no impide usar la app.

**Si falla:**
- *PowerShell no deja activar el entorno* → ejecuta `Set-ExecutionPolicy -Scope Process Bypass` y repite la activación (solo afecta a esa ventana; **VERIFICAR** según tu equipo).
- *`pip install` falla con `geopandas`* → prueba con Python 3.12 (el proyecto se desarrolló con 3.13; otras versiones no se han probado).

## B2 · Construir la interfaz nueva

La interfaz está en `frontend/`. El back la sirve en la dirección principal **si ya la construiste**; si no, esa dirección te explica cómo construirla.

**Haz:** instala Node.js (versión LTS actual; el proyecto se comprobó con Node 22: **VERIFICAR** la tuya con `node -v`) y luego:

```powershell
cd frontend
npm ci
npm run build
cd ..
```

**Sabrás que salió bien:** existe la carpeta `frontend\dist` con `index.html` dentro. Un aviso de «chunks larger than 500 kB» es normal.
**Si falla:** pega aquí el mensaje tal cual.

## B3 · Arrancar y mirar la maqueta

```powershell
uvicorn app.main:app --reload
```

Abre `http://localhost:8000`.

**Sabrás que salió bien:** ves la lista de puntos de estudio de la maqueta, con el banner **DATOS DE MAQUETA**.
**Si falla:** *ves una página que dice que la interfaz no está construida* → falta `frontend\dist` (repite B2). *Con `npm run dev` (puerto 5173) la pantalla sale sin datos* → primero
hay que tener `uvicorn` corriendo en el puerto 8000.

## B4 · Dónde vive cada cosa (para que sepas qué respaldar)

| Carpeta | Qué contiene | ¿Va a git? |
|---|---|---|
| `data/real/<dataset>/` | tus datos cargados a mano (red vial, comunidades, DEM...) | **No** |
| `data/local/` | **lo que crea la app**: tus puntos de estudio (`proyectos.json`) y su evidencia (fotogramas, marcas) en `data/local/proyectos/<ID>/evidencia/` | **No** |
| `data/real/documentos/` | PDF de la SIT y otros que bajas | **No** |
| `config/*.yaml` | parámetros del sistema (origen de la red, costos, umbrales) | Sí |

- [ ] **Respaldo.** Copia `data/real/` y `data/local/` a un disco externo o a tu nube **personal**, de forma periódica. Si se pierde `data/local/`, se pierden las marcas que hiciste fotograma por fotograma.
- [ ] **Videos originales:** guárdalos en una carpeta ignorada, p. ej. `data/real/videos/`. La app **no los copia ni los sube**: solo lee la ruta que le indiques.

> ⚠ **Cuidado con `proyectos.json`.** La app lee los puntos de estudio en este orden: `data/local/proyectos.json` (los que creas en pantalla), luego
> `data/real/proyectos/proyectos.json`, luego la maqueta. **Si aparece un `data/real/proyectos/proyectos.json` más nuevo que el local, la app borra el local.**
> Si ya creaste puntos de estudio en pantalla, **no copies un `proyectos.json` a `data/real/proyectos/`**; usa la pantalla.

## B5 · Abrir tu hoja de control (la usarás todo el tiempo)

Crea una hoja de cálculo (Excel o similar) fuera del repositorio con estas columnas, y llénala **cada vez que cargues un dato**:

`dataset | archivo | fuente | institución | fecha de descarga | año del dato | licencia | quién lo entregó | estado en la app (REAL / MAQUETA) | observaciones`

---

# PARTE C · Datos de oficina (se hacen una sola vez para los dos casos)

## C1 · La red vial

Es el dato que hace que tus caminos **existan** en el sistema. Columnas y reglas: [11](11_MANUAL_DE_DATOS_CASO_REAL.md), Fase 1.

**Haz:**
1. **Consigue las líneas** de tus dos caminos. Tres vías, de la más fácil a la más fiel:
   - *Abierta:* descarga de OpenStreetMap de la zona (**VERIFICAR** que tus caminos estén dibujados y con qué tipo de superficie).
   - *Oficial:* la red de la SIT, si ya te respondieron.
   - *Propia:* digitalízalas en QGIS sobre una imagen de fondo (o desde la traza GPS de tu primer recorrido).
2. **Deja una sola línea por carretera** y **dibújala desde el origen hacia el final** (km 0 en el origen). Si quedó al revés, invierte la línea (en QGIS, herramienta
   «Invertir línea» / *Reverse line*; **VERIFICAR** el nombre en tu versión). El sentido importa: los tramos se numeran desde el km 0 y las inspecciones se ubican por km.
3. **Ponle estas columnas a la capa:** `carretera_id` (único), `nombre`, `superficie` (`pavimentada` o `no_pavimentada`), `jerarquia` (`troncal` o `ramal`). Opcionales: `ancho_m`, `tpda`, `clasificacion`.
   Si tu capa dice «tierra» o «balasto», **tradúcelo en `config/mapeo_columnas.yaml`** (sección `valores`), no a mano; hay ejemplos comentados en el archivo.
4. **Copia el archivo** a `data/real/red_vial/` (el shapefile completo: `.shp`, `.dbf`, `.shx` y `.prj`) y **valida**:

```powershell
python scripts/ingest.py red_vial data\real\red_vial\mi_red.shp --solo-validar
```

**Sabrás que salió bien:** el comando no muestra errores, y en la app *Red general → Datos* el dataset `red_vial` dice **`REAL`** con el número de carreteras esperado. En *Red general → Mapa*
tus caminos aparecen **donde deben** (si los ves corridos unos 200 m, es un tema de sistema de coordenadas).

**Si falla:**
- *Dice `MAQUETA`* → el archivo no validó (la app **ignora en silencio** un archivo real con errores): corre el comando de arriba y lee el error exacto.
- *Los puntos caen corridos ~200 m* → el archivo está en NAD27 (EPSG:26716) y se leyó como WGS84; declara `crs_origen` en el mapeo.
- *Los km salen al revés* → la línea quedó dibujada del final al origen: inviértela.

## C2 · El origen de la red

**Haz:** abre `config/general.yaml` y reemplaza el bloque `red.origen` (hoy «Cabecera Demo (ficticia)») por el punto real: nombre, `lon` y `lat` de la cabecera o el mercado hacia donde sale
la producción de tus caminos.

**Sabrás que salió bien:** en *Red general → Mapa*, no hay avisos de «carreteras sin conexión con el origen». **Si falla:** si el origen queda lejos de las carreteras, la red no se conecta; las líneas
deben tocarse (dentro de la tolerancia) o llegar hasta el origen.

## C3 · Comunidades, escuelas, centros de salud y límites

Son los datos de «a quién sirve» el camino. Como son pocos para dos caminos cortos, **puedes empezar con una hoja que armes tú** y reemplazarla cuando lleguen los oficiales.

**Haz:**
1. Para cada dataset, crea el archivo con las columnas **obligatorias** de [11](11_MANUAL_DE_DATOS_CASO_REAL.md) (Fase 1). Mínimo útil:
   `comunidades` (`nombre`, `poblacion`, y la ubicación), `escuelas` (`nombre`), `centros_salud` (`nombre`).
2. Si es un CSV con coordenadas, indica las columnas de longitud y latitud en el mapeo (`col_lon` / `col_lat`).
3. **Anota el año** de cada dato en tu hoja de control (el censo de población es de 2013).
4. Copia a `data/real/<dataset>/` y valida con `python scripts/ingest.py <dataset> <archivo> --solo-validar`.

**Sabrás que salió bien:** cada uno dice `REAL` en *Datos*, y en el mapa las comunidades y servicios caen donde están. En el panel del punto de estudio, **Beneficiarios** muestra población real.

**Si falla:** misma causa que en C1 (archivo que no valida = se usa la maqueta).

## C4 · Qué hacer con las demás capas

Quedan estas capas: `amenazas`, `cauces`, `areas_protegidas`, `bosque`, `zonas_productivas`. Para cada una, **decide por escrito** una de dos cosas:

| Opción | Cuándo | Qué haces |
|---|---|---|
| **Cargarla real** | tienes el dato (aunque sea preliminar) | igual que C3 |
| **Dejarla en maqueta y declararlo** | aún no tienes el dato | anótalo en tu hoja y **no afirmes nada** que dependa de esa capa |

**Cuidado:** la capa de maqueta cae en otra ubicación ficticia. **No se probó** qué muestra el sistema para tu camino cuando una capa de maqueta no cae en tu zona (`VERIFICAR`);
no interpretes ese resultado como «sin amenaza» o «sin áreas protegidas».

## C5 · La comprobación más importante de la Parte C

> ⚠ **La app mezcla real con maqueta, dataset por dataset.** Si un archivo real no existe o no valida, usa la maqueta **sin avisar con un error**.

**Haz:** abre *Red general → Datos* y revisa **cada dataset** que usa tu caso.
**Sabrás que salió bien:** los que tú cargaste dicen `REAL`, y tienes anotados los que siguen en `MAQUETA`. **Un caso no se da por bueno mientras un dataset que usa diga `MAQUETA`**
sin que lo hayas declarado. Copia el estado a tu hoja de control.

---

# PARTE D · Crear los dos puntos de estudio en la app

Un **punto de estudio** es el «expediente» de un camino o de un tramo que quieres estudiar (palabra elegida a propósito: el sistema sirve para decidir, no para seguir obras).

## D1 · Crear el del Caso A

**Haz:** en la pantalla de inicio, pulsa **«Nuevo punto de estudio»** (o abre `http://localhost:8000/#/nuevo`).
1. Llena **Nombre**, **Responsable**, **Origen de los datos** (propio o de otra persona) y la **Descripción** si quieres.
2. **Haz clic en el mapa** sobre tu camino: el sistema **propone la carretera y el km** a partir de la coordenada.
3. Confirma **Carretera**, **Km inicial** y **Km final**. Pon el tramo que vas a estudiar (el camino completo o un pedazo). El municipio lo calcula solo a partir de los límites.
4. Guarda.

**Sabrás que salió bien:** el punto aparece en la lista de inicio, y su ficha muestra «N de M variables completas». Las variables obligatorias que falten salen en «Datos obligatorios que faltan».

**Si falla:** *no propone la carretera* → la coordenada está lejos de la red cargada, o la red real no se cargó (vuelve a C1). *El municipio sale vacío* → faltan los `limites_admin` reales.

## D2 · Crear el del Caso B

Repite D1 con el segundo camino.

## D3 · Revisar el panorama de cada uno

**Haz:** abre cada punto y recorre sus secciones: **Resumen, Condición, Tratamiento y costo, Clima y ambiente, Beneficiarios y Prioridad, Terreno, Criterios y fuentes, Mantenimiento, Evidencia, Vista**.
**Sabrás que salió bien:** hasta ahora **Condición** sale **vacía o «pendiente»** (todavía no hay inspección): es lo correcto. El sistema no inventa un índice para un tramo sin inspección.

---

# PARTE E · Antes de salir a campo

La guía de campo en PDF ([13_GUIA_DE_CAMPO.pdf](13_GUIA_DE_CAMPO.pdf)) explica el **cómo**; aquí va el **orden** y los cierres con la app.

## E1 · Preparar el material

**Haz:** arma la mochila con la lista del Paso 2 de la guía de campo (celular con soporte fijo, app de GPS que **grabe la ruta en archivo GPX**, cinta métrica de 30 m, pala pequeña, bolsas y etiquetas para suelo,
hojas impresas, chaleco, agua). **Prueba tu app de GPS en casa:** que exporte `.gpx` **con hora** (la guía menciona OsmAnd y GPSLogger como ejemplos; **VERIFICAR** que tu teléfono exporte).

## E2 · Imprimir las hojas de campo

**Haz:** prepara dos hojas, que luego pasarás a hoja de cálculo:
- **Bitácora de recorrido:** `fecha, hora inicio, hora fin, carretera_id, km inicial, km final, clima de hoy, lluvia de los días previos (sí/no, cuánto), quién graba, equipo, altura del celular, observaciones`.
- **Mediciones a mano** ([11](11_MANUAL_DE_DATOS_CASO_REAL.md), 2.4): `carretera_id, km, fecha, medicion, valor, unidad, foto, lat, lon, observacion`. Mide **desde la primera visita**, aunque la app aún no las lea: volver a medir cuesta caro.

## E3 · Tener a mano el criterio de severidad

**Haz:** imprime tu criterio de severidad (A3) con un ejemplo de foto por cada daño. En la app, la pantalla de revisión trae «**Cómo distinguir cada daño**» (`evidencia.revisor.comoDistinguir`).

## E4 · La prueba de 2 km (no te la saltes)

La guía de campo lo dice y este manual también: **antes de gastar un día entero, graba solo 2 km y comprueba que todo el camino de la app funciona.**

**Haz:**
1. En un tramo corto de tu Caso A, graba **2 km** siguiendo el Paso 3 de la guía (celular horizontal y fijo, 1080p y 30 cuadros, **20 a 40 km/h**, entre 8:00 y 16:00, sin lluvia,
   GPS grabando desde antes de arrancar). **Al empezar, graba 3 segundos la pantalla del GPS mostrando la hora** (sirve para sincronizar video y GPS).
2. Copia el video y el `.gpx` a tu PC (`data/real/videos/`).
3. Sigue los pasos **G2 y G3** de esta guía con ese clip.
4. En el mapa, mira si los fotogramas caen **sobre tu camino**.

**Sabrás que salió bien:** la app lee la traza, extrae fotogramas, casi todos caen en un tramo (los «sin tramo» son pocos) y se ven sobre el camino.
**Si falla (esto es lo que se aprende gracias a la prueba):**

| Qué ves | Causa probable | Qué hacer |
|---|---|---|
| El video no abre o la extracción no avanza | formato o códec raro | convertir a `.mp4` (H.264) con un convertidor; **VERIFICAR** (la búsqueda de tiempo en H.264 puede ser imprecisa, `docs/09` T18) |
| Casi todos los fotogramas salen «sin tramo» | la traza no coincide con la red, o está en otro sistema de coordenadas, o más de 30 m del eje | revisa que la red de C1 esté bien; verifica que el GPX sea de ese recorrido |
| Los fotogramas están corridos adelante o atrás | el video y el GPS no empiezan a la vez | usa el **desfase** (G3) con el truco de los 3 segundos de la pantalla del GPS |
| «La traza no es de este lugar» | la traza está a más de 500 m del punto de estudio | revisa km inicial y final de la ficha, o que sea la traza correcta |
| La traza no trae hora | grabaste una línea, no un GPX con hora | el sistema supone **velocidad constante** y lo avisa; repite con un GPX con hora |

Solo cuando la prueba de 2 km sale bien, **sales a hacer el recorrido completo**.

---

# PARTE F · El día de campo

Sigue la guía de campo (Pasos 3 a 5). Esta es la secuencia, para que no se te pase nada.

## F1 · Antes de arrancar cada recorrido

- [ ] Batería y espacio libres en el celular; vidrio limpio; celular fijo, horizontal, centrado, **a la misma altura de siempre** (anótala).
- [ ] App de GPS **grabando** (ya con hora y en archivo GPX).
- [ ] **3 segundos de video de la pantalla del GPS** con la hora visible.
- [ ] Bitácora: fecha, hora, camino, km inicial, clima, quién graba.
- [ ] Si grabas tú mismo desde el carro, **otra persona maneja** o no grabas: no es seguro manejar y operar el celular.

## F2 · Durante el recorrido

- [ ] Velocidad **constante** y baja, **más despacio en los tramos malos**. La guía propone 20 a 40 km/h (punto de partida, no validado).
- [ ] Sin lluvia ni neblina; sin sol de frente. En la **primera campaña**, camino **seco**.
- [ ] **No pares el video** en medio del recorrido salvo necesidad (si paras, anota el km y la hora).
- [ ] En cada **alcantarilla, cruce de quebrada, cuneta rota, cárcava, punto de deslave**: foto con coordenada y descripción en la hoja de mediciones.

## F3 · En puntos de medición (la hoja a mano)

- [ ] **Ancho de calzada** cada ~100 a 200 m (cinta).
- [ ] **Espesor de balasto** en puntos de prueba (piocha o pala). Este dato **sí** entra a la app (`espesor_grava_cm` de la inspección).
- [ ] **Estado de cunetas** y salidas de agua: foto y descripción.
- [ ] **Alcantarillas:** cantidad, diámetro, estado, si están obstruidas.
- [ ] **Suelo:** descripción a mano («la prueba de la cinta»: piedritas = grava, raspa = arena, suave como talco = limo, forma cinta larga = arcilla) y, **donde cambia el suelo**, una **calicata con muestra en bolsa
  etiquetada** (número, tramo, lat/lon, profundidad, fecha, calzada o costado). La guía recomienda una muestra por cambio visible de suelo, no una cada 500 m. **La cámara no ve el suelo**: sin laboratorio no hay dato de suelo.

## F4 · Al terminar, en el mismo día

- [ ] **Respalda** el video, el GPX y las hojas (foto de la hoja, copia del video en otra memoria o nube **personal**).
- [ ] Anota **lluvia** de ese día y de los previos.
- [ ] Si grabó **otra persona**, anota su nombre y su **consentimiento**.
- [ ] **Privacidad:** el video muestra rostros y placas. No lo compartas ni lo subas a ningún sitio.

---

# PARTE G · Después del campo: cargar y revisar la evidencia

## G1 · Poner los archivos en orden

**Haz:** copia a `data/real/videos/` el video y su traza con un nombre que diga todo: `A_2026-12-05_01.mp4` y `A_2026-12-05_01.gpx` (caso, fecha, número de video). Pasa tus hojas de campo a la hoja de cálculo.

## G2 · Registrar el video

**Haz:** abre el punto de estudio → sección **Evidencia** → **«Registrar video»** (`#/proyecto/ID/evidencia/registrar`). Llena:

| Campo en pantalla | Qué poner |
|---|---|
| **Ruta del video** | la ruta completa del archivo. Truco: en el Explorador, clic derecho → **«Copiar como ruta de acceso»** y pegar |
| **Ruta de la traza GPS** | la ruta del `.gpx` (o `.srt`, `.kml`, `.tcx`...). Con hora, cada fotograma queda en su instante exacto |
| **Fecha de captura** | la del recorrido |
| **Condiciones** | Seco, Húmedo, Lluvia, Noche o Contraluz. Con lluvia, noche o contraluz la inspección es menos confiable |
| **Grabado por** | persona o institución |
| **Origen del video** | «Propio (de mi equipo)» o «De otra persona (me lo enviaron)». Si es de otra persona, marca el **consentimiento** |
| **Notas** | altura del celular, equipo, algo raro |

Pulsa **«Registrar video»**.

**Sabrás que salió bien:** aparece «**Traza leída: N puntos, X m, Y s**» (con hora) y el video queda en la lista con el estado **«Registrado»**. La app recuerda en pantalla que el video entra **sin difuminar**: no lo compartas.
**Si falla:** *«traza leída (sin hora)»* → supondrá velocidad constante; mejor repetir con un GPX con hora. *Aviso de que la traza «no es de este lugar»* → está a más de 500 m del punto de estudio.

## G3 · Extraer los fotogramas

**Haz:** en la lista de videos, pulsa **«Extraer fotogramas»** y completa:
- **Un fotograma cada (m):** déjalo vacío (se usa 10 m, supuesto). Más pequeño = más fotogramas y más trabajo de revisión. La app acepta de 2 a 100 m y un máximo de 2,000 fotogramas por video.
- **Desfase video ↔ GPS (s):** si no sabes, déjalo en 0. Si grabaste la pantalla del GPS al inicio, ahí se ve la diferencia: positivo = el video empezó **después** que el GPS.

Para tener idea de la carga: **distancia ÷ 10 m = número de fotogramas** (5 km → unos 500; 10 km → unos 1,000). Si son demasiados, sube el intervalo.

**Sabrás que salió bien:** «**N fotogramas extraídos (M sin tramo)**», con M pequeño. El video pasa a **«Fotogramas listos»**.
**Si falla:** *M grande* → mira la tabla de E4 (traza, desfase, más de 30 m del eje). *Tarda mucho* → «puede tardar»: es normal con videos largos; no cierres la ventana.

## G4 · Revisar los fotogramas (la inspección asistida)

Aquí **eres tú el modelo**: no hay detección automática. Tus marcas son también las «lecciones» con las que algún día se podrá entrenar uno.

**Haz:** pulsa **«Revisar»** en el video. Para cada fotograma:
1. Mira la imagen y el recuadro «Tramo … a … m del eje».
2. En «**¿Qué daños ves?**», marca cada daño y su **severidad** (baja, media, alta), con **tu criterio escrito** de A3.
3. Escribe quién revisa en **Inspector** (queda registrado con cada marca).
4. Pulsa **«Guardar y seguir»**. Si **no ves ningún daño, guárdalo sin marcar nada**: queda como «revisado, sin daño» (también cuenta).
5. Muévete con las flechas **← →**. «**Quitar revisión**» deshace uno.

**Reglas que conviene cumplir:**
- **Mínimo 5 fotogramas revisados por tramo** (supuesto de `config/evidencia.yaml`). Con menos, el tramo queda **pendiente** y no recibe índice. Revisa más de 5 si puedes.
- **Mismo criterio todo el tiempo.** Si un día cambias de criterio, anótalo.
- La **severidad del tramo es la más alta** que marcaste en sus fotogramas (decisión conservadora) y la **extensión de cada daño** se estima como el **% de fotogramas revisados** donde lo marcaste. **No es una medición en metros.**

**Sabrás que salió bien:** arriba ves «Fotograma i de n · revisados r (c con daño)». Al terminar: «Ya revisaste todos los fotogramas de este video».

## G5 · Ver la condición resultante

**Haz:** vuelve al punto de estudio y abre **Condición** y **Tratamiento y costo**.
**Sabrás que salió bien:** los tramos con ≥ 5 fotogramas revisados tienen **índice de condición** y su categoría (bueno, regular, malo, muy malo); los demás dicen **pendiente**. La ficha muestra «Fotogramas inspeccionados», «Videos registrados» y «Fecha de la última captura».
**Importante:** el **tratamiento propuesto y su costo** salen de reglas y costos **de relleno** (supuestos). Preséntalos así.

## G6 · Completar con inspección en CSV (si hay tramos sin video)

Si algún tramo no tiene video (no se pudo, o quieres complementar con tu inspección a pie), usa los dos CSV de [11](11_MANUAL_DE_DATOS_CASO_REAL.md), 2.3 (`inspecciones.csv` y `danos.csv`, con plantillas en el Anexo D).
Puntos clave: rangos **alineados a múltiplos de 500 m**, `carretera_id` **idéntico** al de la red, `km` **desde el origen**, el único campo medido que lee la app es `espesor_grava_cm`.
Copia a `data/real/inspecciones/` y `data/real/danos/`, valida con `ingest.py ... --solo-validar` y comprueba `REAL` en *Datos*.

## G7 · Pasar las mediciones a mano a la hoja

**Haz:** transcribe tus hojas de mediciones. **Hoy la app no las lee** (excepto el espesor de grava, si lo pusiste en el CSV), pero son la materia prima del motor de escenarios.

---

# PARTE H · Relieve y lluvia

Con esto el sistema calcula pendiente y riesgo climático **reales**. Detalle y fuentes: [11](11_MANUAL_DE_DATOS_CASO_REAL.md), Fase 3. Hay dos rutas: con Google Earth Engine, o a mano.

## H1 · El relieve (DEM)

**Ruta sin cuenta** (la que se usó para Lepaterique; Copernicus DEM GLO-30 desde el espejo público de AWS):

```powershell
python scripts/adquirir.py --solo copernicus_dem --dry-run   # qué haría, sin descargar
python scripts/adquirir.py --solo copernicus_dem             # descarga las teselas de 1° que cubren el municipio y las une
```
Deja el GeoTIFF en `real/dem/` del municipio. `scripts/gee_dem.py` (la ruta con Earth Engine, que nunca se probó con credenciales) se retiró el 16-dic-2026.

**Ruta a mano:** descarga un DEM (Copernicus GLO-30 o SRTM, p. ej. de OpenTopography) que cubra tu zona y **cópialo como GeoTIFF a `data/real/dem/`**.

**Sabrás que salió bien:** en el punto de estudio, la sección **Terreno** deja de decir que usa el DEM sintético y muestra elevación mínima y máxima y desnivel **plausibles**. Compáralos con la altitud conocida de un par de lugares (en Google Earth, por ejemplo).
**Cuidado:** un DEM de ~30 m es **grueso para un camino angosto**; el perfil es **indicativo**, no sustituye una nivelación.

## H2 · La lluvia

**Ruta con Open-Meteo (la lluvia es del entorno, la vía):**
```powershell
python scripts/adquirir.py --solo open_meteo_lluvia --dry-run   # qué haría, sin escribir
python scripts/adquirir.py --solo open_meteo_lluvia
```
Escribe `real/estadisticas_tramo/`: lluvia anual y máxima en 24 h por vía (ERA5, celdas de ~25 km). Sirve para comparar vías, **no para dimensionar obras**.

**Ruta local:** prepara fuera del script los rásteres de lluvia (media anual y máximo diario anual, de CHIRPS) y usa `scripts/raster_a_grilla.py --lluvia-anual ... --lluvia-max24h ... --dem ... --paso 1000`. Ver `docs/02`.

**Sabrás que salió bien:** *Datos* muestra `estadisticas_tramo` o `clima_grilla` en **`REAL`**, y **Clima y ambiente** del punto de estudio muestra valores de lluvia reales. Los escenarios climáticos futuros siguen siendo **supuestos** (cambios % puestos a mano en `config/clima.yaml`).

---

# PARTE I · Leer los resultados y controlarlos

## I1 · Control 1: ¿el sistema coincide con lo que viste?

**Haz:** elige **5 tramos** distintos (uno que viste muy bueno, uno muy malo, dos intermedios y uno con alcantarilla o cruce de quebrada). Para cada uno compara el **índice y la categoría** de la app con tus notas y fotos de campo.
**Sabrás que salió bien:** el orden general coincide (el que viste peor sale peor).
**Si no coincide:** **no ajustes el número**. Averigua la causa: ¿fotogramas mal asignados al tramo? ¿severidad con criterio distinto? ¿menos de 5 revisados? Anótalo en la hoja: es información de calibración.

## I2 · Costos y tratamiento

Se leen como **estimaciones con supuestos sin validar** (costos de relleno hasta conseguir precios reales del pliego, `docs/09` D8). La app lo dice en pantalla; no los presentes como presupuesto.

## I3 · Prioridad y comparación A contra B

**Haz:** en **Red general → Prioridad**, mira cómo quedan los tramos de A y B juntos y mueve el presupuesto de ejemplo.
**Sabrás que salió bien:** el ranking tiene sentido con lo que viste y se explica por criterio (condición, personas servidas, riesgo). Los pesos son **supuestos**: la prueba de que la prioridad es robusta es mover los pesos y ver si el orden cambia mucho.

## I4 · La vista del camino («hoy» y «escenario con obra»)

**Haz:** en el punto de estudio, abre **Vista**. Es el camino sobre el relieve, en dos mitades que comparas con un deslizador.
**Cuidado:** es una **simulación para decidir**, no un plan de obra ni una predicción; el «después» sale como una **categoría supuesta por tipo de obra**, sin fuente, y así se rotula. **No modela** cuánto durará la solución ni cuánta lluvia resistirá: eso es el motor de escenarios (T20), que aún no existe.

## I5 · Control 2: el tamizaje ambiental contra la tabla vigente

**Haz:** revisa a mano **10 tramos** contra la Tabla de Categorización Ambiental (Acuerdo Ministerial 705-2021). El tamizaje de la app **solo levanta alertas**; **no** es una categorización legal, y la tabla dimensiona las obras viales **por kilómetros del proyecto**, no por tramo (`docs/09`, T14, pendiente).

## I6 · Cierre: la lista de la Parte A1

Vuelve a A1 y marca cada condición. Lo que no marques es tu lista de pendientes del caso.

---

# PARTE J · El Caso B y la reinspección

## J1 · El Caso B

**Haz:** repite **D1** (crear el punto), **E4** (prueba de 2 km, si es otro tipo de camino o de condiciones), **F** (campo), **G** (cargar y revisar) y **H** solo para lo que cambie (si está en la misma zona, el DEM y la lluvia ya cubren ambos).
**Sabrás que salió bien:** *Red general → Prioridad* ordena tramos de **ambos** caminos, y la **Vista** de cada uno cuenta una historia distinta.

## J2 · Reinspección: el primer paso de calibración

Lo que el motor de escenarios necesita (y que nadie más tiene) es **cómo cambia un tramo con el tiempo**. Para empezar:
- [ ] Repite el recorrido del Caso A **en el mismo tramo, con el mismo carro, la misma altura del celular, el mismo criterio de severidad y, si puedes, a la misma hora**, por ejemplo **antes y después de la temporada de lluvias**.
- [ ] Registra la **lluvia acumulada** entre una visita y otra (CHIRPS, ERA5 o estación cercana).
- [ ] Guarda **las dos inspecciones con su fecha**: la segunda no reemplaza a la primera.
- [ ] **VERIFICAR** qué hace hoy el sistema con dos inspecciones del mismo tramo en fechas distintas (si usa la más reciente, si las promedia, o si las suma): no se probó. Pruébalo con un tramo corto antes de depender de ello.

---

# PARTE K · Documentar y mostrar sin publicar datos

## K1 · Qué se puede mostrar

- Capturas de pantalla **con el banner** y la etiqueta de «supuesto» a la vista.
- Resultados **agregados por tramo o comunidad**, **acordados con la municipalidad**.
- El **método**, el código y las plantillas de campo (no los datos).

## K2 · Qué NO se publica

Videos y fotogramas sin difuminar, ubicaciones de viviendas o fincas individuales, datos de hogares o personas, la matriz INFORM (condiciones de uso pendientes), `data/real/` y `data/local/`.

## K3 · Cómo contarlo con honestidad

> «Prototipo metodológico probado con **dos caminos de una zona de Honduras**. La condición se levantó en campo con video y revisión visual; los costos, ciclos y umbrales son **supuestos** que
> invito a revisar. No proyecta el futuro todavía: eso viene después de reinspeccionar.»

Eso es lo que sí puedes afirmar. **No afirmes** que predice la duración de una obra, que detecta daños sola, que los costos son reales o que sustituye al ingeniero responsable.

---

# PARTE L · Si algo sale mal

| Qué ves | Causa probable | Qué hacer |
|---|---|---|
| Un dataset dice `MAQUETA` aunque copiaste el archivo | no validó (o está en la carpeta o con el nombre equivocados) | `python scripts/ingest.py <dataset> <archivo> --solo-validar`; corrige en `config/mapeo_columnas.yaml` |
| Los tramos salen con los km al revés | la línea está dibujada del final al origen | invierte la línea en QGIS y recarga |
| Todo aparece corrido unos 200 m | archivo en NAD27 leído como WGS84 | declara `crs_origen` en el mapeo |
| Cambié un archivo o un YAML y la pantalla sigue igual | la app guarda cálculos | recarga la página; si sigue, reinicia `uvicorn` (`POST /api/recargar` también existe) |
| Aparece una página que dice que falta construir la interfaz | no existe `frontend\dist` | `cd frontend; npm run build` |
| `npm run dev` no muestra datos | el back no está corriendo | arranca `uvicorn app.main:app` en el puerto 8000 primero |
| «La traza no es de este lugar» | traza a más de 500 m del punto de estudio | revisa km inicial y final o el archivo |
| Muchos fotogramas «sin tramo» | traza lejos del eje (más de 30 m), desfase o red mal ubicada | tabla de E4 |
| Un tramo dice «pendiente» aunque tiene video | menos de 5 fotogramas revisados | revisa más fotogramas de ese tramo |
| Perdí los puntos de estudio que había creado | copié un `proyectos.json` más nuevo a `data/real/proyectos/` | se descarta el local (ver el aviso de B4); restaura desde tu respaldo de `data/local/` |
| Una prueba (`pytest`) falla con el DEM | depende de la versión de las librerías | solo ese caso no impide usar la app |

---

# Anexo 1 · Hoja de control de fuentes (columnas)

`dataset | archivo | fuente | institución | fecha de descarga | año del dato | licencia | quién lo entregó | estado en la app | observaciones`

# Anexo 2 · Qué documento abrir para qué

| Necesito... | Abro |
|---|---|
| saber **qué dato** conseguir y con qué columnas | [11](11_MANUAL_DE_DATOS_CASO_REAL.md) |
| saber **cómo grabar y medir** en campo | [Guía de campo (PDF)](13_GUIA_DE_CAMPO.pdf) |
| saber **en qué etapa estoy** y cuándo termina | [05](05_PLAN_DE_TRABAJO.md) |
| saber **qué falta** del proyecto, por código | [09](09_PENDIENTES_Y_PASOS_PC.md) |
| recordar **la idea madre** | [10](10_OBJETIVO_Y_ESCENARIOS.md) |
| entender los daños y tratamientos de caminos no pavimentados | [08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md) |
| entrenar un modelo con mis marcas más adelante | [04](04_GUIA_ENTRENAMIENTO_MODELO.md) |
| ver **todos los supuestos** como preguntas para revisores | [07](07_PREGUNTAS_ABIERTAS.md) |

# Anexo 3 · Resumen de una página: «mi paquete mínimo para un caso real»

```
[ ] N-A1  Camino dibujado, con carretera_id, de origen a final
[ ] N-A2  Condición real levantada (video revisado o inspección a pie)
[ ] N-A3  Comunidades (con población), escuelas, centros de salud
[ ] N-A4  Límites administrativos
[ ] N-A5  Punto de origen definido
[ ] N-A6  Permiso y apoyo de la municipalidad
[ ] N-B1  Relieve (DEM)
[ ] N-B2  Lluvia
[ ] N-B5  Mediciones a mano (desde la primera visita)
[ ] N-B7  Historial de mantenimiento con fechas
[ ] Hoja de control de fuentes (fuente, fecha, año, licencia)
[ ] Criterio de severidad escrito antes de salir
[ ] Todos los datasets que uso dicen REAL en «Red general → Datos»
```
