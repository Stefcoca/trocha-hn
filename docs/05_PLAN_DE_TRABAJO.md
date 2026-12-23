# 05 · Plan maestro: etapas e indicadores de cierre

> **Este es el único documento que dice en qué orden se trabaja y cuándo una etapa está terminada.** Los demás documentos explican *cómo* o
> *con qué datos*; ninguno define otro orden. Si encuentras un orden distinto en otro lado, manda este.
>
> **Estado:** BORRADOR del 1-dic-2026, propuesto para tu aprobación. Las etapas y sus indicadores son una propuesta ordenada a partir de lo que ya
> estaba escrito en 00, 05 (versión anterior), 09, 10, 11 y 12; **nada se validó por ti todavía**. Cámbialo aquí, no en otro documento.

## El objetivo, en una línea

Generar **escenarios simulados sobre una ubicación real** (si pasa esto, si aplico este criterio, cuánto dura, cuánta lluvia resiste), partiendo de
una visita de campo. **Regla de oro:** sin evidencia de un lugar real no hay proyección ([10](10_OBJETIVO_Y_ESCENARIOS.md)). El alcance es **decidir**,
no dar seguimiento a obras.

Por eso el orden es: base sana → elegir el sitio → cargar su contexto → **levantar la condición en campo** → relieve, clima y costos → cerrar un caso
funcional → **recién entonces** el motor de escenarios. La visión por computador y la publicación van en paralelo o al final.

## Cómo se cierra una etapa

1. Una etapa se **da por finalizada solo cuando todos sus indicadores están marcados** `[x]`.
2. Cada indicador se **puede comprobar** con un comando, una pantalla o un archivo (dice cuál). Si no se puede comprobar, no es un indicador.
3. Al marcar uno se anota **la fecha y dónde se comprobó** en el «Registro de cierre» (al final). Un indicador sin esa nota no cuenta.
4. **Solo tú cierras una etapa.** Claude puede dejar los indicadores listos y decir cuáles ya se cumplen, pero no marca nada como validado
   (el estado `verificado` nunca se escribe en los YAML: lo impide un test).
5. No se empieza la siguiente etapa mientras la anterior tenga indicadores abiertos, **salvo** los carriles marcados «en paralelo».

## Vista general

| Etapa | Nombre | Resultado | Estado (1-dic-2026) | Guía de cómo |
|---|---|---|---|---|
| **E0** | Base técnica sana | La maqueta corre y los tests pasan | Casi cerrada (1 indicador abierto) | `CLAUDE.md` |
| **E1** | Decidir y elegir el sitio | Zona, caminos A y B, origen, criterio de severidad, permisos | Sin empezar | 12 Parte A · 13 |
| **E2** | Caso A: contexto en datos reales | La red y su contexto dicen `REAL`; el punto de estudio existe | Sin empezar | 11 Fases 0–1 · 12 Partes B–D |
| **E3** | Campo y evidencia | Condición real de los tramos (el corazón del caso) | Sin empezar (la herramienta está hecha, sin probar con un clip real) | 11 Fase 2 · 12 Partes E–G · guía de campo |
| **E4** | Relieve, clima y costos con fuente | DEM y lluvia reales; costos y reglas con fuente | Sin empezar | 11 Fases 3–4 · 12 Parte H · 09 |
| **E5** | Caso funcional cerrado y contraste | A cerrado, B hecho, primera reinspección | Sin empezar | 12 Partes I–J |
| **E6** | Motor de escenarios v1 | Proyección anclada a un tramo real, con supuestos declarados | **No existe** | 10 · 11 Fase 6 · 09 T20 |
| **E7** | Visión por computador *(en paralelo desde E3)* | Modelo que sugiere; una persona confirma | Pipeline hecho; sin modelo entrenado | 04 · 06 |
| **E8** | Abrir al público *(al final)* | Licencia, historial limpio, privacidad, guía para municipalidades | Sin empezar | 06 · 09 sección 6 |

Carriles que **no bloquean** nada (se hacen cuando haya datos y tiempo): vulnerabilidad municipal e INFORM, Supabase/PostGIS, motor de decisión de
tratamiento (T1). Están al final de este documento.

---

## E0 · Base técnica sana

**Para qué:** que lo que construimos encima no se caiga.

- [ ] **I0.1** `pytest -q` completo en verde. *Comprobar:* correr el comando. **Hoy 495 de 496**: falla `test_ficha.py::test_crear_arma_un_proyecto_nuevo_sin_nada_dado_por_hecho`
  solo porque `data/local/proyectos.json` ya tiene un `P-006`. Pendiente: que el test no dependa de `data/local/` (o limpiar ese archivo). Mientras tanto, este indicador **sigue abierto**.
- [x] **I0.2** `npm run check` y `npm run build` en verde en `frontend/`. *Comprobado el 1-dic-2026:* 165 pruebas pasan; el build compila (aviso de bundle de 1 MB, no es error).
- [x] **I0.3** La interfaz anterior `web/` está retirada y solo existe `frontend/`. *Comprobado:* la carpeta `web/` no existe (commit `4b90798`, 30-nov-2026).
- [x] **I0.4** Los documentos generados (02, 03 y 07) están al día. *Comprobar:* `pytest tests/test_docs.py`.
- [x] **I0.5** Existen en código la ficha (A), el terreno (B) y la evidencia con inspección asistida (C).

**Se cierra cuando:** I0.1 a I0.5 comprobados. Hoy falta solo I0.1.

---

## E1 · Decidir y elegir el sitio

**Para qué:** todo lo siguiente (datos, campo, escenarios) se ancla a un lugar. Sin sitio no hay caso. El criterio para elegir (filtros, puntos y ficha de candidato) es **uno solo** y está en [12](12_GUIA_PASO_A_PASO_DOS_CASOS.md), Parte A2: dos caminos de 3 a 10 km en una misma zona.

- [ ] **I1.1** Los dos caminos se eligieron con el criterio de 12, A2 (3 filtros eliminatorios y puntaje sobre 18, con la **ficha de cada candidato** llena) y la tabla de 12, A2.4 está completa: nombre, `carretera_id`, municipio, origen, largo y por qué. *Comprobar:* las fichas y la tabla guardadas en tu hoja de control.
- [ ] **I1.2** El **origen de la red** está escrito en `config/general.yaml` (P8 resuelto: zona piloto elegida). *Comprobar:* el archivo.
- [ ] **I1.3** El **criterio de severidad** (baja, media, alta) está escrito y fechado **antes** de salir a campo. *Comprobar:* el documento existe y lleva fecha.
- [ ] **I1.4** Hay permiso o acuerdo **por escrito** con la municipalidad o el patronato (levantar datos, qué se puede mostrar).
- [ ] **I1.5** Las **solicitudes formales de datos** están enviadas (SIT, INE, Educación, Salud, ICF, COPECO) y cada una anotada con fecha en la hoja de control. Son lo más lento: envíalas primero.
- [ ] **I1.6** La **fuente normativa activa** (balasto y conformación) está confirmada o cambiada de forma consciente. Hoy es `sieca_2023`, decisión **provisional** del 16-nov-2026 (`config/criterios_normativos.yaml`, 09 P6).

**Se cierra cuando:** I1.1 a I1.6 marcados. *Nada de esto requiere programar.*

---

## E2 · Caso A: contexto en datos reales

**Para qué:** que el camino exista en el sistema con su red y a quién sirve. Detalle de columnas y carpetas: [11](11_MANUAL_DE_DATOS_CASO_REAL.md) Fases 0–1 y [12](12_GUIA_PASO_A_PASO_DOS_CASOS.md) Partes B–D.

> ⚠ La app mezcla real con maqueta dataset por dataset y **no avisa con error** si un archivo real no valida (12, C5). Por eso el indicador I2.1 es el más importante.

- [ ] **I2.1** Todos los datasets que usa el caso dicen **`REAL`** en *Red general → Datos*; los que siguen en `MAQUETA` están anotados y declarados.
- [ ] **I2.2** La **red vial** del caso está cargada, todas las carreteras conectan con el origen y **no hay avisos de topología**.
- [ ] **I2.3** Cargados y en `REAL`: `red_vial`, `limites_admin`, `comunidades`, `escuelas`, `centros_salud`.
- [ ] **I2.4** El **punto de estudio** del Caso A existe (`#/nuevo`) y su ficha tiene completas **todas las variables obligatorias** (la ficha muestra «N de M variables completas»).
- [ ] **I2.5** La **hoja de control de fuentes** tiene una fila por dataset (fuente, institución, fecha de descarga, año del dato, licencia).
- [ ] **I2.6** `pytest -q` sigue igual que en E0 con los datos reales presentes (los datos reales no deben romper ni entrar a git: `data/real/` está ignorado).

**Se cierra cuando:** I2.1 a I2.6 marcados.

---

## Estado al cierre del 1-dic-2026: qué se hizo y qué falta

**Hecho hoy (todo sin commit; los datos de la prueba están en `data/real/lepaterique_prueba/`, ignorada por git):**
- **Orden:** este plan maestro, el criterio único para elegir sitio (`12`, Parte A2), `13` fusionado en `12`, guía de campo renombrada a `13_GUIA_DE_CAMPO.pdf`, dos PDFs sueltos retirados de la raíz.
- **Fallos del sistema corregidos, con tests:** una red vial real sin `ancho_m` y unas estadísticas con decimales sobre una grilla de enteros tumbaban toda la API (error 500).
- **Mapa:** la rueda del ratón siempre hace zoom; los ríos ya no se pintan con el color de los caminos.
- **Población estimada (decisión de la autora, 1-dic-2026: usar la estimación de WorldPop):** las 74 localidades de Lepaterique y 50 comunidades (las que tienen ≥1 persona estimada) cargan con población de WorldPop R2025A 2025, repartida a la localidad más cercana a ≤1,5 km (supuesto). Reparte ~13.800 de las ~27.600 personas del municipio; el resto es población dispersa o de caseríos que GeoNames no tiene (solo el 12 % de la gente vive a ≤500 m de una localidad de GeoNames). **Es una estimación modelada, no un censo**, y cada localidad lo dice (`poblacion_fuente`). Con eso `comunidades` pasa a REAL y los tramos tienen población acumulada (183 de 275 con valor).
- **Mapa sin maqueta cuando la red es real:** las capas de contexto no dibujan los puntos y áreas ficticios (se avisa cuántos se ocultan); con la red de maqueta todo se ve como antes.
- **Dataset nuevo `localidades`** (aldeas y caseríos con nombre y ubicación, población opcional; capa «Localidades» del mapa): la app no tenía dónde poner localidades sin población. En la prueba carga las 74 de GeoNames. `comunidades` sigue exigiendo población.
- **Código nuevo:** `scripts/open_meteo_lluvia.py` (lluvia por tramo; **retirado el 16-dic-2026**, lo reemplaza el adaptador `open_meteo_lluvia`, que calcula por vía), `scripts/subir_a_supabase.py` (ensayo; exige `FUENTE.json`), `app/terrain/hidrologia.py` (área aportante y HAND, umbral de cauce supuesto en `config/terreno.yaml`).
- **Migraciones BORRADOR sin aplicar:** `supabase/migrations/003_cerrar_permisos.sql` y `004_fuentes_datos.sql`.
- **Prueba con Lepaterique:** punto de estudio sobre toda la carretera LEP-031 (punto focal `LEP-031-04000`), con datos de OSM, Giga, GeoNames, WorldPop, Open-Meteo, Copernicus y WorldCover, cada uno con su fuente (catálogo `data/catalog/datasets.yaml` y `LEEME.txt` de la prueba).
- **Pruebas:** respaldo 515 pasan y 1 falla (la de siempre, I0.1); interfaz 166 pasan.

**Falta, en este orden:**
0. **HECHO el 2-dic-2026 (versión mínima, sin carpeta por área):** Lepaterique es ahora la app principal (datos copiados a `data/real/`, cabecera en `config/general.yaml`, único proyecto P-006) y con red real no se mezcla maqueta. Sigue pendiente, para T22, la carpeta por área (`data/areas/<área>/`) descrita abajo. Texto original: **un espacio de trabajo (workspace) de Lepaterique en vez de una copia de prueba.** Hoy se ve en una copia temporal (puerto 8001, `DATA_DIR` y `CONFIG_DIR` apuntando a una carpeta de sesión). Propuesta: una carpeta propia por área (por ejemplo `data/areas/lepaterique/` con sus `real/`, `local/` y el origen de la red) que la app elija con una variable, de modo que cambiar de área sea cambiar de carpeta; la maqueta queda como área de demostración. Es la base de T22 (analizar otra área). Los datos ya están guardados en `data/real/lepaterique_prueba/` y se reconstruyen con `COMO_RECONSTRUIR.txt`.
1. **Decisión suya:** largo del tramo (`config/general.yaml`, hoy 500 m), mapa por camino y lluvia por celda (275 filas para 4 valores).
2. **Descargas manuales suyas** (HDX bloqueó el acceso automático): límites COD-AB desde https://data.humdata.org/dataset/cod-ab-hnd, capas del SINIT (aldeas, caseríos, salud, red vial), zonificación de la Reserva Yerba Buena (ICF) y población por aldea (INE).
3. **Supabase:** su confirmación para aplicar 003 y 004, llaves en `.env` (las pone usted), y la primera subida.
4. **Funciones para analizar otra área** (T22): hoy todo lo de Lepaterique son pasos sueltos; falta un solo comando que, dado un municipio, prepare red, cauces, escuelas, aldeas, relieve, lluvia y suelo con su `FUENTE.json`.
5. **E0:** que el test de `I0.1` no dependa de `data/local/`.
6. **E1 formal:** Lepaterique fue exploración; elegir los dos caminos con el criterio de `12` A2, escribir el criterio de severidad y conseguir el permiso municipal siguen abiertos.
7. **E3 (campo):** video con GPS de LEP-031 y medir los cruces, empezando por el del km 4,0 a 4,5 y los tres que el DEM sugiere (ver la tabla de abajo).
8. **Comunidades reales** (población) y **centros de salud**: OSM no los tiene.
9. **Commit** de todo lo anterior (sin push).

## Hallazgos de la prueba con Lepaterique (1-dic-2026)

> **Es una prueba, no un caso.** Se hizo con datos de OpenStreetMap, Open-Meteo y un DEM Copernicus, mezclados con datos de maqueta, en una copia aparte
> de la app (los datos están en `data/real/lepaterique_prueba/`, ignorada por git). Sirve para aprender qué trae cada fuente antes de gastar tiempo de campo.
> **Punto focal elegido por la autora: tramo `LEP-031-04000`** (carretera LEP-031, km 4,0 a 4,5; en OSM, `way/1282378466`). **El espacio de trabajo cubre toda la carretera LEP-031 (km 0,0 a 7,0, 14 tramos de 500 m dentro del proyecto), no solo ese tramo:** la división en 500 m es interna del estudio, no su extensión. Contexto de toda la vía: ~41 % (2,9 km, desde ~km 3,0) dentro del polígono de la Reserva Yerba Buena según OSM, un solo cruce de cauce mapeado, pendiente media 8,9 % y máxima 32 % (DEM de 30 m).

| Qué se probó | Qué salió | Qué significa para las etapas |
|---|---|---|
| OSM por Overpass, municipio completo | 230 vías (~252 km), pero solo 2 escuelas, 0 centros de salud y 2 poblados; 220 de 230 vías sin nombre; 121 km sin superficie declarada | **E2:** OSM da un borrador de la red, no el contexto social. Comunidades, salud y escuelas deben venir de INE, Salud y Educación (solicitudes de E1). |
| Cargar la red real a la app | Dos fallos del sistema (columna opcional `ancho_m` ausente; estadísticas con decimales sobre una grilla de enteros) tumbaban toda la API con error 500. **Corregidos, con tests.** | **E2/E4:** la primera carga real ya no debería fallar por estas dos causas. |
| Tramos de 500 m | 34 líneas de OSM se vuelven 275 tramos; la lluvia se guardaba una fila por tramo para 4 valores | Decisión pendiente de la autora: largo del tramo (`config/general.yaml`), mapa por camino, lluvia por celda. |
| Lluvia por Open-Meteo (ERA5) | ~2.000 mm al año en Lepaterique (1995-2024), máximo diario ~92 mm; 4 celdas de ~25 km para 275 tramos | **E4 (I4.2):** sirve para el régimen de la zona, no para distinguir tramos cercanos. |
| Relieve Copernicus 30 m (espejo público) | LEP-031-04000 baja de 1.361 m a 1.320 m en 500 m; pendiente media 11 % y máxima 23 %. La «pendiente de 37 %» anterior era de la maqueta | **E4 (I4.1):** hay una ruta de DEM real sin cuenta de Earth Engine. Es un modelo de superficie (incluye copas) y es grueso para un camino angosto. |
| Quebrada y zona protegida en el punto focal | El tramo cruza una quebrada sin nombre y, según OSM, está dentro de la Reserva Biológica Yerba Buena (clase 1a) | **E2/E4:** falta la zonificación oficial del ICF (núcleo o amortiguamiento) y el tamizaje ambiental real (I4.6). No se cargó `areas_protegidas` porque el esquema pide una zona que OSM no da. |
| Área aportante y HAND con el DEM de 30 m (`app/terrain/hidrologia.py`; umbral de cauce 0,1 km², **supuesto**) | El DEM calcula cruces con área aportante grande en el km 1,0 a 1,5 (1,9 km²), 4,0 a 4,5 (3,9 km²), 5,5 a 6,0 (4,9 km²) y 6,0 a 6,5 (0,5 km²); **OSM solo mapeó el del km 4,0 a 4,5**. El cauce que calcula el DEM queda a ~100 m del cruce mapeado. HAND en el cruce: 0 m (esperable con píxeles de 30 m: no sirve para medir el calado de una alcantarilla) | **E3:** verificar en campo los tres cruces no mapeados. **E6:** el área aportante es el insumo de la escorrentía. Un área grande puede estar subestimada si la cuenca sale de la ventana de ~10 km del DEM |
| Tramo focal sin inspección | Sin índice de condición ni tratamiento (correcto: el sistema no inventa) | **E3:** lo siguiente que falta es un video con GPS de ese kilómetro y medir el cruce de la quebrada. |

**Qué conviene recolectar para el punto focal, en este orden:** (1) video con GPS de LEP-031 km 4,0-4,5; (2) zonificación de Yerba Buena (ICF); (3) límites municipales oficiales y comunidades (INE); (4) medidas del cruce de la quebrada (ancho, alcantarilla o vado).

---

## E3 · Campo y evidencia (el corazón del caso)

**Para qué:** conseguir la **condición real** de los tramos. Sin esto no se puede hacer ninguna proyección. Cómo: [11](11_MANUAL_DE_DATOS_CASO_REAL.md) Fase 2, [12](12_GUIA_PASO_A_PASO_DOS_CASOS.md) Partes E–G y la [guía de campo](13_GUIA_DE_CAMPO.pdf).

- [ ] **I3.1** **Prueba de 2 km** hecha con un clip **real de celular** (mp4/H.264) y su GPX: casi todos los fotogramas caen en un tramo y se ven sobre el camino. Esto cierra de paso el pendiente de 09 T18 (hasta hoy solo se probó con un video sintético).
- [ ] **I3.2** Recorrido completo del Caso A grabado, con GPX con hora y la pantalla del GPS grabada al inicio (para sincronizar).
- [ ] **I3.3** **Al menos el 80 %** de los tramos del caso tiene condición levantada (video revisado o CSV de inspección). Los demás figuran como **pendientes**, no rellenados.
- [ ] **I3.4** Cada tramo con video tiene **5 o más fotogramas revisados** (mínimo de `config/evidencia.yaml`; es un supuesto).
- [ ] **I3.5** Las **mediciones a mano** (ancho, espesor de balasto, pendiente transversal, drenaje) están pasadas a la hoja ([11](11_MANUAL_DE_DATOS_CASO_REAL.md) 2.4: la app **aún no las lee**, pero el motor de escenarios las va a necesitar).
- [ ] **I3.6 Control 1:** comparaste **5 tramos** (uno muy bueno, uno muy malo, dos intermedios, uno con cruce de quebrada) contra tus notas y fotos; el orden coincide, o la diferencia quedó anotada **sin ajustar el número** (12, I1).
- [ ] **I3.7** Los videos están **solo en `data/real/`**, sin difuminar y sin compartir ni exportar (privacidad, 09 T7).

**Se cierra cuando:** I3.1 a I3.7 marcados.

---

## E4 · Relieve, clima y costos con fuente

**Para qué:** que el riesgo, la pendiente y los costos dejen de ser relleno. Es donde baja el conteo de supuestos. Detalle: [11](11_MANUAL_DE_DATOS_CASO_REAL.md) Fases 3–4, [12](12_GUIA_PASO_A_PASO_DOS_CASOS.md) Parte H y [09](09_PENDIENTES_Y_PASOS_PC.md) (P, D, R).

- [ ] **I4.1** **DEM real** en `data/real/dem/` (o descargado con `scripts/adquirir.py --solo copernicus_dem`), y la sección «Terreno» del punto lo usa. Si aún no, queda escrito que no. (09 T17: `scripts/gee_dem.py`, que bajaba el DEM con Earth Engine, nunca se ejecutó y se retiró el 16-dic-2026; el adaptador `copernicus_dem` lo reemplaza.)
- [ ] **I4.2** **Lluvia real** del sitio (`estadisticas_tramo` o `clima_grilla`) en `REAL`, o declarado que aún no. Ruta disponible sin cuenta: `scripts/open_meteo_lluvia.py` (Open-Meteo/ERA5, celdas de ~25 km: da el régimen de la zona, no distingue entre tramos cercanos; solo uso no comercial; la autora confirmó el 1-dic-2026 que el proyecto no cobra). Probada con Lepaterique (OSM) en una copia aparte; falta repetirla con la red y los tramos del caso real.
- [ ] **I4.3** Resueltas **P1 a P4** (conformación I y II, escalera de tratamientos y criterios de suelo, ciclo y vida útil, régimen). Cada una queda en el YAML como `decision_usuaria` o `referenciado`, con fuente.
- [ ] **I4.4** **Costos reales:** conseguido el pliego de la SIT (D1) y los precios de conservación (D8); **al menos 6 tratamientos** de `config/tratamientos.yaml` en estado `referenciado`, con contrato citado.
- [ ] **I4.5** El **conteo de supuestos baja** respecto de la línea base (77 supuestos, 13 referenciados, 4 decisiones, 0 verificados al escribir `CLAUDE.md`). *Comprobar:* encabezado de `docs/07_PREGUNTAS_ABIERTAS.md` tras `python scripts/render_docs.py`.
- [ ] **I4.6 Control 2:** **10 tramos** revisados a mano contra la Tabla de Categorización Ambiental 705-2021 (el tamizaje solo levanta alertas, no es categorización legal; 09 T14 sigue pendiente).
- [ ] **I4.7** **Prioridad revisada:** un ingeniero ajeno al proyecto revisa el top 20 y no encuentra absurdos; moviste los pesos y anotaste cuánto cambia el orden.

**Se cierra cuando:** I4.1 a I4.7 marcados. (I4.1 e I4.2 pueden cerrarse como «declarado que aún no», pero entonces **E6 no puede usar lluvia real**.)

---

## E5 · Caso funcional cerrado y contraste

**Para qué:** demostrar que el ciclo completo funciona en un camino y que distingue entre dos. Esta es la lista de cierre de [12](12_GUIA_PASO_A_PASO_DOS_CASOS.md) A1, aquí ya como etapa.

- [ ] **I5.1** Caso A cumple **las 9 condiciones** de 12, A1 (datasets `REAL`, red sin avisos, ≥ 80 % de tramos con condición, ≥ 5 fotogramas, ficha completa, DEM y lluvia reales o declarados, los dos controles, hoja de fuentes completa, supuestos nombrados).
- [ ] **I5.2** **Caso B** hecho (12, J1): *Red general → Prioridad* ordena tramos de **ambos** caminos y la **Vista** de cada uno cuenta una historia distinta.
- [ ] **I5.3** **Primera reinspección** del mismo tramo del Caso A (mismo carro, misma altura del celular, mismo criterio), con **las dos inspecciones guardadas con su fecha** y la lluvia acumulada entre ambas (12, J2).
- [ ] **I5.4** Sabes qué hace hoy el sistema con **dos inspecciones del mismo tramo** (¿usa la más reciente?, ¿las suma?). Hoy **no está probado**; se prueba con un test y se documenta. Es requisito para calibrar.
- [ ] **I5.5** Hay un **resumen honesto** del caso: qué es dato real, qué es supuesto y qué no se puede decir todavía (12, Parte K).

**Se cierra cuando:** I5.1 a I5.5 marcados.

---

## E6 · Motor de escenarios v1 (T20)

**Para qué:** es el objetivo central. **Hoy no existe.** Se construye solo con E3 cerrada (condición real) y, para ser creíble, con E4 y E5 (clima y reinspección). Idea y principios: [10](10_OBJETIVO_Y_ESCENARIOS.md).

**Antes de escribir código** hay que tener tus respuestas a las 5 preguntas de [10](10_OBJETIVO_Y_ESCENARIOS.md) (unidad de lluvia, qué es «resistir», diferencias verano/lluvias, las 3 a 5 variables que más mueven la duración, qué reinspecciones sirven para calibrar).

- [ ] **I6.0** Las **5 preguntas** de 10 están respondidas por escrito por la ingeniera.
- [ ] **I6.1** Los **parámetros** (deterioro por año, duración por tratamiento, efecto de la estación, lluvia que resiste) están en YAML en `config/`, cada uno con `estado` y `fuente` (el test que impide `verificado` los cubre).
- [ ] **I6.2** **Un tramo sin inspección no recibe escenario** y se le pide la visita (test).
- [ ] **I6.3** El motor compara, para un tramo real: **no hacer nada** contra **un criterio técnico**, con la **estación** (verano o lluvias) y el **escenario de lluvia** como variables. Resultado: condición proyectada por año, duración esperada y lluvia que resistiría, **con rango**, nunca un número exacto.
- [ ] **I6.4** La pantalla muestra **en qué evidencia se apoya** (fecha de la inspección, método, cuántas imágenes) y **la lista de supuestos usados**.
- [ ] **I6.5** Alimenta la vista «hoy vs con obra» (T19), que deja de ser una categoría supuesta sin fuente.
- [ ] **I6.6** Tests nuevos para los casos límite (sin inspección, lluvia 0, tramo ya en buen estado) y `pytest -q` y `npm run check` en verde.
- [ ] **I6.7** **Primera calibración:** una proyección comparada con la reinspección real del mismo tramo; el error queda anotado, sea cual sea.

**Se cierra cuando:** I6.0 a I6.7 marcados. Aun cerrada, el motor sigue siendo «si los supuestos son estos, el resultado sería este»: se llama predicción solo después de varias calibraciones.

---

## E7 · Visión por computador *(en paralelo; empieza cuando E3 produce marcas)*

**Para qué:** abaratar el levantamiento. Las marcas que tú haces en E3 son las etiquetas del modelo. Es la «etapa D» del plan anterior. Guía: [04](04_GUIA_ENTRENAMIENTO_MODELO.md) y [06](06_PILOTOS_Y_VALIDACION.md).

- [ ] **I7.1** Las marcas por fotograma se **exportan como etiquetas YOLO** (`ml/prepare_dataset.py yolo`). *Comprobar:* archivo generado y revisado a mano en 10 fotogramas.
- [ ] **I7.2** **Licencias verificadas** antes de entrenar o publicar: RDD2022 y Ultralytics (AGPL) (09 T9).
- [ ] **I7.3** Dataset propio con **≥ 800 imágenes de camino no pavimentado** etiquetadas y reglas escritas (la meta de pavimentadas, ≥ 500, solo si las usas).
- [ ] **I7.4** Modelo entrenado con **métricas registradas** (entrenar solo con CPU: 04, sección correspondiente).
- [ ] **I7.5** **Validación a nivel tramo** contra tu inspección de campo, **publicada con sus errores** (06).
- [ ] **I7.6** El modelo entra como **sugerencia**: una persona confirma cada marca. Si corre con `--stub`, se rotula **SIMULADO**.

**Se cierra cuando:** I7.1 a I7.6 marcados. No bloquea E6: el motor funciona con condición levantada a mano.

---

## E8 · Abrir al público *(al final)*

**Para qué:** liberar el **código y la metodología**; los datos reales son tuyos y no se publican. Detalle: [06](06_PILOTOS_Y_VALIDACION.md), [09](09_PENDIENTES_Y_PASOS_PC.md) sección 6.

- [x] **I8.1** **L1:** licencia elegida (14-dic-2026): Apache-2.0 para el código y CC BY 4.0 para la documentación; `LICENSE`, `LICENSE-docs.md` y `NOTICE` añadidos.
- [ ] **I8.2** **L2:** repositorio publicado desde un historial limpio (este repo nace sin el historial anterior).
- [ ] **I8.3** **T7:** difuminado de rostros y placas antes de compartir cualquier video o foto.
- [ ] **I8.4** **L5:** condiciones de cada fuente de terceros revisadas (OpenStreetMap, ODbL; matriz INFORM, que **no se redistribuye**).
- [ ] **I8.5** Revisión de seguridad (fuera del repositorio) revisada: lo que falta antes de exponer la app o la base.
- [ ] **I8.6** `CONTRIBUTING.md` y una guía corta para municipalidades.
- [ ] **I8.7** Presentación pública acorde a lo hecho: **prototipo con datos de maqueta** hasta que E5 esté cerrada; con resultados reales, incluidos los errores, después (06, 09 L6 y L7).

**Se cierra cuando:** I8.1 a I8.7 marcados.

---

## Orden del código (no es una etapa ni cambia E0–E8)

Solo mover y dividir: ningún cálculo, valor ni pantalla cambia. Un commit por fase, con pruebas en verde.
Base del 23-dic-2026: 762 pruebas de Python y 197 del front.

- Hecho: mapa por zonas (`01`), reglas por zona (`CLAUDE.md`) y agente `back`.
- Pendiente: respaldo en GitHub privado; dividir `app/api.py`; agrupar análisis y datos (falta decidir dónde van
  `network`, `lifecycle`, `vision`, `integrations` y `norms`); ordenar `docs/`, donde hay dos con el número 15.

## Carriles que no bloquean (se retoman cuando haya datos)

| Carril | Qué es | Dónde está el detalle |
|---|---|---|
| Vulnerabilidad municipal | Índice por municipio, calidad de datos, comparación con INFORM; opcional para un solo camino | [11](11_MANUAL_DE_DATOS_CASO_REAL.md) Fase 5 · 09 D7, T11–T13 |
| Motor de decisión de tratamiento (T1) | Opción recomendada, económica y duradera por suelo, urgencia y capacidad económica | 09 T1 (depende de P1–P5, D3, D5) |
| Tiempos de viaje con OpenRouteService (T21) | Tiempo desde cada comunidad a escuela, salud y cabecera, e isócronas; **decidido construirlo el 1-dic-2026**, se hace cuando E2 tenga red y comunidades reales | 09 T21 |
| Costos por renglón de la SIT y criterios del balasto | Reestructurar los costos (T15) y el criterio de aceptación del banco (T16) | 09 T15, T16 |
| Multiusuario | Supabase/PostGIS (migración `002` ya aplicada en Supabase; falta cargar datos, probar el backend y definir políticas RLS). **Confirmar antes de cualquier cambio.** | 09 T5 |
| Historial de mantenimiento | Diferido real por tramo y por red | 09 D4, T4 |
| Lectura del Manual de Carreteras | Tomos pendientes (R1 a R7) | 09 sección 4 |

---

## Qué documento abrir para qué

| Necesito... | Abro |
|---|---|
| saber **en qué orden trabajar y cuándo termino una etapa** | **este (05)** |
| entender la idea madre | [10](10_OBJETIVO_Y_ESCENARIOS.md) |
| el detalle de un pendiente por su código (P, D, R, T, L) | [09](09_PENDIENTES_Y_PASOS_PC.md) |
| **qué dato** conseguir, con qué columnas y de dónde | [11](11_MANUAL_DE_DATOS_CASO_REAL.md) |
| la **secuencia de acciones** paso a paso | [12](12_GUIA_PASO_A_PASO_DOS_CASOS.md) |
| elegir el camino y ver la lista de lo que necesito de un lugar | [12](12_GUIA_PASO_A_PASO_DOS_CASOS.md), Parte A2 |
| **cómo grabar y medir** en campo | [Guía de campo (PDF)](13_GUIA_DE_CAMPO.pdf) y [hoja de campo](15_HOJA_DE_CAMPO_ENTRENAMIENTO.html) |
| etiquetar y entrenar el modelo | [04](04_GUIA_ENTRENAMIENTO_MODELO.md), [16](16_LISTA_DE_ETIQUETAS.md), [06](06_PILOTOS_Y_VALIDACION.md) |
| daños y tratamientos de caminos no pavimentados | [08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md) |
| cómo está hecho el sistema | [01](01_ARQUITECTURA.md) |
| todos los supuestos como preguntas · catálogo de datos · normativas | [07](07_PREGUNTAS_ABIERTAS.md) · [02](02_CATALOGO_DATOS.md) · [03](03_NORMATIVAS_Y_METODOLOGIAS.md) *(generados: no se editan a mano)* |

---

## Registro de cierre

Una fila por etapa. Se llena al cerrarla; sin fecha y sin quién comprobó, no está cerrada.

| Etapa | Cerrada el | Comprobó | Indicadores abiertos / notas |
|---|---|---|---|
| E0 | | | I0.1 abierto (test dependiente de `data/local/`) |
| E1 | | | |
| E2 | | | |
| E3 | | | |
| E4 | | | |
| E5 | | | |
| E6 | | | |
| E7 | | | |
| E8 | | | |

---

## Anexo A · Checklist: qué datos conseguir primero

Orden por **valor ÷ esfuerzo**. Detalle de cada fuente en [02](02_CATALOGO_DATOS.md) y por columnas en [11](11_MANUAL_DE_DATOS_CASO_REAL.md). Las fuentes institucionales son pistas: confirma disponibilidad y licencia desde tu PC.

### Descarga directa, sin trámite (alimenta E2 y E4)

- [ ] **Red vial** de la zona: OpenStreetMap vía Geofabrik → `red_vial`
- [ ] **Límites municipales** con código: HDX (COD-AB) o geoportal UNAH → `limites_admin`
- [ ] **Áreas protegidas**: geoportal del ICF (o WDPA) → `areas_protegidas`
- [ ] **Escuelas y salud** preliminares: exportaciones de OSM en HDX / healthsites.io → `escuelas`, `centros_salud`
- [ ] **Lluvia, pendiente, bosque, población**: Google Earth Engine → `estadisticas_tramo`
- [ ] **RDD2022** para el modelo de pavimento (E7)
- [ ] **INFORM Honduras 2018** e **IDH municipal (PNUD 2022)** → `indicadores_municipales` (carril de vulnerabilidad)

### Solicitudes formales (se envían en E1; tardan)

- [ ] **SIT**: red vial oficial con códigos, clasificación, superficie; conteos de tránsito; fichas de costos
- [ ] **INE**: población por aldea/caserío (censo 2013 y, cuando exista, 2026); NBI y analfabetismo por municipio
- [ ] **Secretaría de Educación**: centros educativos con coordenadas y matrícula
- [ ] **Secretaría de Salud**: establecimientos con tipo y coordenadas
- [ ] **ICF**: zonificación (núcleo/amortiguamiento) de las áreas de la zona; mapa forestal vigente
- [ ] **COPECO / municipalidad**: mapas de amenaza por inundación y deslizamiento; plan municipal de gestión de riesgo
- [ ] **IHCAFE / SAG**: zonas y producción de café y otros cultivos
- [ ] **CENAOS**: series de lluvia de estaciones cercanas

### Levantamiento propio (nadie más lo tiene; E3 y E5)

- [ ] **Inspección de condición** de la zona piloto
- [ ] **Video con GPS** de los mismos tramos
- [ ] **Costos unitarios** extraídos de contratos recientes (ONCAE)
- [ ] **Conteos de tránsito** de 3–7 días en 3–5 puntos
- [ ] **Registro de eventos** (cortes, derrumbes, lavados) con fecha y tramo: es la base del futuro modelo predictivo

## Anexo B · Riesgos del plan

| Riesgo | Mitigación |
|---|---|
| Las instituciones no responden | Empezar con fuentes abiertas; documentar cada solicitud; usar el portal de transparencia (IAIP) |
| Dato de población de 2013 | Declarar el año; usar grilla de población como contraste; actualizar con el censo 2026 |
| El modelo de visión no generaliza | Dataset variado; municipio de reserva; validación a nivel tramo antes de usarlo |
| Costos irreales distorsionan todo | Cerrar I4.4 pronto; análisis de sensibilidad de costos |
| Se interpreta la maqueta como resultado | Banner permanente; `es_maqueta` en la API; descargo en cada reporte |
| Se interpreta una proyección como predicción | Rango siempre visible, lista de supuestos en pantalla, regla «sin evidencia no hay proyección» (E6) |
| Pesos discutidos políticamente | Sensibilidad visible; taller de pesos documentado; pesos en `config/` con autor y fecha |
| El primer clip real revela problemas (H.264, sincronía video-GPS) | Por eso existe la prueba de 2 km (I3.1) antes del recorrido completo |
| Dependencia de una sola persona | Código abierto, documentación, tests |
