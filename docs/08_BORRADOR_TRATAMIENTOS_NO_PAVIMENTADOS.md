# 08 · Borrador: tratamientos para caminos no pavimentados (Manual de Carreteras, Tomo 4)

> **Estado: BORRADOR POR VALIDAR por la ingeniera responsable.** Es un extracto de lectura, no una norma
> aplicada. Todo lo de aquí sigue marcado `supuesto` en `config/` hasta que se valide.

## 1. Fuente y alcance de la lectura

- **Qué se leyó:** el **Tomo 4 – Diseño de Pavimentos y Mantenimiento de Caminos** (SOPTRAVI, Dirección General de
  Carreteras, **diciembre de 1996**), descargado de la biblioteca del Tribunal Superior de Cuentas. Se leyeron el
  capítulo *3 – Caminos no pavimentados*, su anexo (cal y cemento) y la sección de estabilizados; **no** se leyó el
  capítulo II (mantenimiento) completo. Los tomos 2, 3 y 8 se leyeron de forma parcial (sección 6); los tomos 1, 5, 6 y 7 no.
- **Vigencia:** el manual es de 1996. Las licitaciones recientes de la SIT lo citan como referencia (según resultados de
  búsqueda), pero **no se confirmó** una declaración oficial de que siga vigente para caminos de bajo tránsito.
- **Cuidado con la extracción:** el PDF viene de un escaneo con texto de dos columnas. Los símbolos de desigualdad
  (≤, ≥) salen como `#`. Donde importa, abajo se indica **"verificar en el PDF"**. Los números de página son los
  impresos en el manual (*Capítulo I – n*).

### Los 8 tomos (enlaces tomados de la página de la biblioteca del TSC)

Página: `https://www.tsc.gob.hn/biblioteca/index.php/manuales/646-manual-de-carreteras`
Base de descarga: `https://www.tsc.gob.hn/web/leyes/manual_de_carreteras/`

| Tomo | Título | Archivo | Leído |
|---|---|---|---|
| 1 | Información General, Administración y Contratos | `tomo1_Informacion_gral_admis_contratos.pdf` | no |
| 2 | Reconocimiento y Trazado de Caminos | `tomo2_Reconocimiento_y_trazado_de_caminos.pdf` | **parcial** (índice y capítulo de geología, sin análisis) |
| 3 | Instrucciones de Diseño | `tomo3_Instrucciones_de_diseño.pdf` | **parcial** (clasificación vial y velocidades) |
| 4 | Diseño de Pavimentos y Mantenimiento de Caminos | `tomo4_Diseno_de_pav_y_mantenimiento_de_caminos.pdf` | **parcial** |
| 5 | Especificaciones Generales para la Construcción | `tomo5_Espec_grales_para_la%20_onstruccion.pdf` | no |
| 6 | Drenaje y Puentes | `tomo6_Drenaje_y_puentes.pdf` | no |
| 7 | Planos de Obra Tipo | `tomo7_Planos_de_obra_tipo.pdf` | no |
| 8 | Guía Ambiental para Proyectos Viales | `Tomo8_Guia_ambiental_para_proyectos_viales.pdf` | **parcial** (índice, categorías y trámite) |

Relevancia para el sistema (los tomos 2, 3 y 8 se resumen en la sección 6): **5** (especificaciones de las capas y estabilizados), **6** (drenaje, alcantarillas),
**8** (tamizaje ambiental, módulo de clima y ambiente) y **3** (geometría de caminos de bajo costo).

## 2. Lo que dice el Tomo 4 sobre caminos no pavimentados

**Deterioros típicos de la calzada natural** (Cap. I – 402 a 403): ahuellamiento, baches, corrugaciones (crestas
perpendiculares al eje), erosión (surcos perpendiculares al eje) y colmatación de cunetas. Causas citadas: tránsito,
materiales de mala calidad, técnicas constructivas inadecuadas, falta de conservación o combinación de ellas.
→ Coincide con las clases definidas en `ml/classes.yaml` (bache, ahuellamiento, erosión, corrugación, drenaje).

**Construcción por etapas** (Cap. I – 404): se recomienda mejorar sin perder lo ya ejecutado. Ejemplo del manual para
suelos plásticos: 1) estabilizar o corregir con **cal**; 2) reciclar parte de la capa y añadir **arena** para aumentar la
capacidad portante; 3) cuando convenga, recubrir con **riego o sello asfáltico**. Se admite una sola trocha de ~4 m con
sobreanchos de cruce, ampliando cuando la demanda lo justifique.

**Mejoras progresivas** (Cap. I – 405 a 407), cuatro alternativas según condiciones locales:

| # | Alternativa | Idea y criterios citados por el manual | Verificar en el PDF |
|---|---|---|---|
| 1 | **Sand-clay** (arena-arcilla) | Mezcla de arena y arcilla sin revestimiento; capas de ≥ 20 cm; útil si faltan agregados gruesos. IP recomendado: 9–15 % en zonas secas, 4–8 % en medianamente húmedas, y un valor bajo (~3 %) en muy húmedas. | símbolo en zonas muy húmedas |
| 2 | **Estabilizado granulométrico** | Grava fina, arena gruesa o piedra triturada con mortero de suelo ligante, tamaño máx. ~1 pulgada. AASHTO M-147, gradaciones C, D, E y F para capa de rodadura. Citados: LL ≈ 35 %, 4 % ≤ IP ≤ 9 % y un mínimo de ~8 % pasando tamiz N° 200. | desigualdades |
| 3 | **Estabilización con cal** | Para suelos plásticos, expansivos y que forman barro. No busca cementar sino mejorar manejabilidad y capacidad. Bases granulares (fracción < N° 40 menor al 50 %): **2–4 % de cal**. Subrasante, subbase o capa de recubrimiento arcillosa: **2–8 %**. La dosis se fija con el **ábaco** del anexo (IP) y ensayos de pH y compresión. | dosis exacta por ábaco |
| 4 | **Estabilización con cemento** | Mezcla de suelo pulverizado, cemento y agua. El suelo debe poder pulverizarse (**≥ 80 % pasa el tamiz N° 4**); los arcillosos de difícil pulverización resultan antieconómicos. Ejemplo A-6: 3 % de cemento en volumen reduce a la mitad la plasticidad y 6 % la vuelve no plástica. Espesores de 10–12 cm de suelo-cemento pueden ser rentables en caminos de tránsito frecuente. Pérdida máxima de peso en durabilidad: 14 % (A-1, A-2-4, A-2-5, A-3), 10 % (A-2-6, A-2-7, A-4, A-5), 7 % (A-6, A-7). | pérdidas máximas |

**Qué estabilización corresponde a qué suelo** (Cap. I – 260, diagrama del *Bureau of Public Roads*, Fig. 84, en función
de IP y % que pasa N° 200):
- Suelos con buena combinación natural (*loams*, *sand-clays*): **no requieren tratamiento**.
- **Zona central:** estabilización con **cemento portland**; su límite de plasticidad práctico es del orden de IP
  **16–18 %**, por la dificultad de mezclado mecánico.
- **Resto del diagrama** (suelos finos y plásticos, de mala calidad): ámbito natural de la **cal**.
- Poco material fino y plasticidad casi nula: agente **bituminoso**.

**Mantenimiento** (capítulo II): las definiciones de conservación incluyen "reposición de material o **balastado**,
**perfilado o conformación** de la superficie", y el manual describe una *Unidad Ejecutora de Conservación de Caminos No
Pavimentados* dentro de SOPTRAVI. El detalle de esas actividades se lee en la sección 9 (solo definiciones).

## 3. Lo que el manual NO resuelve (y falta para el motor de decisión)

1. **"Conformación I y II":** estos términos **no aparecen** en lo leído del Tomo 4. Probablemente son terminología de las
   especificaciones actuales de conservación de la SIT. **La ingeniera debe definir qué incluye cada nivel.**
2. **Costos y rendimientos:** el manual no trae precios. Fuente propuesta: documentos de licitación de la SIT. El
   documento *LPR-SIT-108-2022* (red no pavimentada) está en `datosabiertos.oncae.gob.hn`, pero **el certificado de
   seguridad de ese sitio estaba vencido** al intentar descargarlo, y no se omitió la verificación. Descargarlo a mano
   (el navegador avisará) y revisarlo, o pasar el contenido relevante.
3. **Urgencia y capacidad económica:** son decisiones de política y de presupuesto, no vienen del manual. Se modelan en
   la priorización (`config/priorizacion.yaml`), no en las reglas de suelo.
4. **Datos de suelo por tramo:** IP, % que pasa N° 200 y clasificación AASHTO/SUCS requieren **calicatas y ensayos de
   laboratorio**. Los mapas globales de suelo sirven solo para una primera revisión.

## 4. Propuesta de lógica (borrador, a validar)

Tres filtros en este orden. Es una propuesta de estructura, **no** una regla de ingeniería ya aprobada.

1. **Condición** (qué daños tiene) → qué intervención hace falta.
2. **Suelo** (qué es viable) → qué tratamientos admite el material existente:

   | Suelo (IP, % N° 200) | Tratamiento candidato | Base |
   |---|---|---|
   | Buena combinación natural (*loam*, *sand-clay*) | Perfilado/conformación y reposición de material | Fig. 84, Cap. I – 260 |
   | Arcilloso, plástico, expansivo, forma barro | Corrección o estabilización con **cal** (2–8 %) | Cap. I – 406 y anexo |
   | Zona central del diagrama, IP bajo ~16–18 %, pulverizable | Estabilización con **cemento** | Cap. I – 260 y 407 |
   | Faltan agregados gruesos, arena y arcilla disponibles | **Sand-clay** | Cap. I – 405 |
   | Hay grava fina y ligante adecuado | **Estabilizado granulométrico** (AASHTO M-147) | Cap. I – 405 a 406 |

3. **Urgencia y capacidad económica** → elegir entre lo viable: opción recomendada, alternativa económica y alternativa
   más duradera, con **costo por año de vida útil**.

## 5. Preguntas para la ingeniera

1. ¿Qué incluye y cómo se diferencian **conformación I y II** en la práctica de la SIT?
2. ¿Qué niveles intermedios usa (balastado, regravado, estabilización) y con qué criterio de suelo los elige?
3. ¿Cuál es la vida útil esperada de cada tratamiento en lluvia y con tránsito agrícola pesado?
4. ¿Los criterios del Tomo 4 (1996) siguen siendo los que se aplican, o hay una especificación de conservación más
   reciente que los sustituye?

## 6. Lo leído de los tomos 3, 8 y 2 (lectura parcial)

### Tomo 3 · Clasificación de la red (Cap. I, pp. 27 a 29)
Cita la Ley de Vías de Comunicación Terrestre (Decreto 173, arts. 1 a 6): carreteras especiales, principales o troncales,
secundarias, caminos vecinales y caminos de penetración. Las clasifica por el **tránsito mixto proyectado a 10 años**:

| Categoría | Vehículos diarios |
|---|---|
| Especiales | más de 15,000 |
| Principales o troncales | 5,000 a 15,000 |
| Secundarias | 1,000 a 5,000 |
| Vecinales | 150 a 1,000 |
| Penetración | 1 a 150 |

El manual no dice en qué extremo se incluye el límite. Además trae la tabla 3-I-17 de **velocidades directrices** (km/h)
por categoría y topografía (llana / ondulada / montañosa): especial 100/80/60, principal 80/60/50, secundaria 60/50/40,
vecinal 50/40/30 y penetración 40/30/20. Aún no se usa en el sistema. **No se leyó** el resto del Tomo 3 (intersecciones,
secciones típicas, cunetas).

### Tomo 8 · Guía ambiental (SOPTRAVI, elaborada con Louis Berger Group)
- **Mantenimiento rutinario:** obras menores y periódicas (limpieza de drenajes, reconformación de cunetas no
  revestidas, limpieza de servidumbre de vía) se tramitan con el formulario **DECA-001-A** (§5.1), seguido de
  categorización y dictamen ambiental.
- **Construcción y rehabilitación:** formulario **DECA-001-B** y categorización (§5.2). **Categoría I:** no requiere EIA,
  pero sí un Plan de Manejo Ambiental. **Categoría II:** requiere EIA con términos de referencia propios.
- Incluye el contenido de la EIA, el Plan de Manejo Ambiental y la revisión y otorgamiento de la licencia.
- **Cuidado:** la guía nombra a SOPTRAVI, SERNA y DECA y es anterior al Reglamento SINEIA vigente. No se leyeron los
  criterios que determinan cada categoría ni las fichas ambientales por actividad (anexo 6).

### Tomo 2 · Reconocimiento, trazado y geología
El capítulo II es de **geología y geotecnia de Honduras**: formaciones regionales (grupos Valle de Ángeles, Yojoa,
Padre Miguel, entre otros), comportamiento geotécnico de las rocas, tramos carreteros con problemas geológicos y
**estabilidad de laderas** (tipos y causas de deslizamientos, prevención y corrección). Es la fuente natural para
proponer un factor de susceptibilidad por geología en el riesgo por tramo. **No se analizó** a fondo; traducirlo a un
valor por tramo es una decisión de ingeniería pendiente.

## 7. Qué cambió en el sistema con esta lectura

1. **Clasificación vial legal** (`config/clasificacion_vial.yaml`, `app/network/clasificacion.py`): cada tramo trae su
   categoría y se compara la declarada con la que correspondería a su TPDA. Si no coinciden, aparece un aviso (uno por
   carretera) y una etiqueta "revisar" en el detalle del tramo. Es una alerta de consistencia, no una reclasificación.
   La convención en los límites (inferior incluido, superior excluido) es de la maqueta.
2. **Ruta de trámite ambiental** (`config/ambiente.yaml`, bloque `tramites`): según el tipo de obra propuesta, el
   tamizaje indica la ruta del Tomo 8 (DECA-001-A o DECA-001-B). Es una orientación, no una categorización legal, y se
   advierte que hay que confirmar si la actividad califica como mantenimiento.
3. **Datos de maqueta:** tres ramales con 110, 70 y 45 veh/día estaban rotulados "vecinal"; ahora son "penetración".
4. Los valores de los puntos 1 y 2 están marcados `referenciado` (fuente: Tomo 3 / Tomo 8), no `verificado`.
5. **Mantenimiento como ciclo** (`config/mantenimiento.yaml`, `app/maintenance/plan.py`, `GET /api/mantenimiento`): cada
   tramo tiene régimen (rutinario, periódico o capital) y ciclo en años; la pestaña **Prioridad** muestra un Plan Anual
   de Mantenimiento con presupuesto propio. **Los ciclos son valores de relleno** y la clasificación de varios
   tratamientos es provisional; se resuelven en [09](09_PENDIENTES_Y_PASOS_PC.md), pasos P1 a P4.

## 8. Qué sigue pendiente
- Todo lo de la sección 5 (conformación I y II, vida útil, vigencia de los criterios).
- Decidir cómo usar la geología del Tomo 2 en el riesgo por tramo.
- Leer los tomos 5 (especificaciones) y 6 (drenaje) antes de fijar costos y obras de drenaje.

## 9. Mantenimiento: definiciones del Tomo 4, capítulo II (Cap. II – 4 a 7; solo definiciones)

Este capítulo estructura la **conservación vial** y es la base para modelar mantenimiento como ciclo y no como una
intervención suelta. Lo leído:

| Concepto del manual | Qué dice | Relevancia para el sistema |
|---|---|---|
| **Mantenimiento rutinario** | Trabajos continuos que se repiten **una o más veces cada año**; parte se ejecuta tras inspección y parte tiene periodicidad previsible. Incluye limpieza y conservación de drenajes, hombros y taludes, corte de maleza, remoción de derrumbes y también, para la calzada, bacheo, relleno de ahuellamiento, **reposición de material o balastado, perfilado o conformación de la superficie de rodamiento**. | El sistema hoy trata el mantenimiento como una obra puntual por tramo; falta el **ciclo anual**. |
| **Mantenimiento periódico** | Operaciones que se repiten **una vez cada "n" años**: riegos y sellos asfálticos, tratamientos superficiales, **reconstrucción de la superficie de rodamiento, escarificado, remoción y perfilado**, reconstrucción de hombros, reparación de puentes. | Falta el parámetro **"cada cuántos años"** de cada tratamiento (pregunta 3 de la sección 5). |
| **Rehabilitación** | Reparación selectiva y refuerzo, previa demolición parcial; restablece solidez estructural y calidad de rodadura; puede incluir mejoras de drenaje. | Ya existe como tipo de obra. |
| **Reconstrucción / Restauración** | Renovación completa de la estructura cuando la rehabilitación ya no es posible; causada por mala construcción o por falta de un esquema sano de conservación. | Ya existe como tipo de obra. |
| **Mejoramiento** | Cambios de ancho, alineamiento, curvatura o pendiente. **No se considera conservación.** | Ya existe; conviene separarlo del presupuesto de conservación. |
| **Mantenimiento diferido** | Acciones que según criterio técnico debieron ejecutarse antes y no se hicieron. | Idea clave para municipios: acumulado de **conservación pendiente** por tramo y por red. |
| **Plan Anual de Mantenimiento (PAM)** | Cantidades de trabajo anuales por actividad y camino, preparadas por la supervisión y ejecutadas por el contratista cumpliendo una meta de inversión anual. | Es la salida natural del sistema para mantenimiento. |
| **Nivel de Inversión por Concepto** | Techo de inversión estimado por tipo de obra y por kilómetro, según la categoría del camino. | Conecta con la **capacidad económica** y con la categoría vial del Tomo 3. |
| **Meta de Inversión Anual / Sector** | Inversión programada por año y porción de la red atendida por contrato. | Equivale al presupuesto disponible del selector de la app. |

El capítulo menciona órdenes de costo por kilómetro **de 1996** (p. ej., rehabilitación de caminos sin pavimentar por debajo
de 30,000 dólares por km). No sirven como costos actuales.

**No se leyó** el resto del capítulo II: clasificación del estado de los caminos, medición de rugosidad (IRI/Merlin),
sistema de gestión de pavimentos, programa indicativo de obras ni la organización de conservación de SOPTRAVI.

### Documento de licitación de la SIT (pendiente)
Se pidió revisar los anexos del pliego **Lic. 1211 LPN-SIT-008-2023** (`h1.honducompras.gob.hn`). **No se pudo
descargar**: el servidor reinicia la conexión inmediatamente después del saludo TLS, antes de responder, incluso con el
dominio ya permitido en la red de la sesión. Probablemente restringe el acceso desde fuera. Alternativa: descargarlo
desde un equipo en Honduras y pasar el archivo. Cuando se tenga, buscar en él: actividades de conservación con su
**nombre exacto** (¿conformación I y II?), **unidad de medida**, rendimientos por km, **precios unitarios** y
frecuencias.

## 10. Lo que dice el pliego de la SIT de 2022 (LPR-SIT-108-2022)

> **Fuente:** documento base de una licitación privada nacional de la SIT, julio de 2022: «Reparación de la red vial no pavimentada,
> tramo ruta CA-4 – La Fraternidad, Ocotepeque, longitud aproximada 10.45 km». Lo aportó la autora (el sitio de ONCAE tiene el certificado
> vencido y no se descargó desde el entorno de desarrollo). **Leído:** la sección V, la sección VI hasta las especificaciones 6 y 7
> completas, y de forma parcial las especificaciones 1, 2, 8, 9, 10 y 11.

### Vigencia
El pliego rige la obra por las **Especificaciones Generales del Tomo 5 del Manual de Carreteras (edición de diciembre de 1996, «hoy SIT»)**
y cita el Manual de Carreteras de la SIT. Es decir, en 2022 la SIT todavía usaba esas especificaciones. No confirma el Tomo 4.

### Los renglones de obra (nombres y unidades reales)

| # | Renglón | Unidad de pago | Cantidad en esta licitación |
|---|---|---|---|
| 1 | Limpieza del derecho de vía | km | 4.00 |
| 2 | Limpieza de alcantarillas y otras estructuras de drenaje | ml | 96.00 |
| 3 | Alcantarillas de tubo de concreto reforzado de 30" | ml | 48.00 |
| 4 | Acarreo de tubería de concreto reforzado | ml-km | 4,896.00 |
| 5 | Estructuras de mampostería | m3 | 96.00 |
| 6 | **Conformación de carretera balastada** | km | 2.00 |
| 7 | **Material selecto balastado de 15 cm** | m3 | 1,800.00 |
| 8 | Acarreo de material selecto | m3-km | 29,160.00 |
| 9 | Enchape de cunetas, e = 10 cm | m2 | 800.00 |
| 10 | Administración delegada (10 % del subtotal) | % | 10 % |

**Dos inferencias aritméticas mías (VERIFICAR):** 1,800 m3 ÷ (2 km × 0.15 m) = **6.0 m** de ancho, y 29,160 m3-km = 1,800 m3 × 1.35 × **12 km**
de distancia de acarreo. Ambas coinciden exactamente, pero el documento no las declara.

### Conformación de carretera balastada (renglón 6)
- Solo aplica **cuando queda material selecto remanente**.
- Incluye escarificar, homogeneizar, humedecer, conformar, compactar y afinar la superficie, y **conformar o reconstruir las cunetas**.
- Escarificar hasta **10 cm** si el balasto existente tiene ese espesor o más; si tiene menos de 10 cm y quedan hasta 7 cm, el supervisor puede
  ordenar completar el espesor con material.
- Partículas mayores de **75 mm (3")** se retiran o se trituran. Bombeo de **3 a 5 %**. Compactación al **95 % de la densidad máxima**
  (AASHTO T-99, Próctor estándar), con humedad de ±2 % de la óptima y ensayo cada 500 m.
- Se mide y se paga **por km terminado**; el material adicional se paga por hora-máquina.

### Material selecto balastado (renglón 7)
| Requisito del material | Valor |
|---|---|
| Peso unitario (Próctor estándar) | mayor de 1,750 kg/m3 |
| Tamaño máximo | 2½" |
| Retenido en el tamiz N° 4 | 40 a 65 % |
| Pasa el tamiz N° 40: límite líquido | no mayor de **35** |
| Pasa el tamiz N° 40: índice de plasticidad | entre **6 y 12** |
| CBR | mayor de **20** |
| Pasa el tamiz N° 200 | **5 a 15 %** |

Se admite hasta **2 puntos** por encima en los límites marcados con asterisco si un **tramo de prueba de unos 100 m** demuestra que funciona.
Además: capa compactada de **al menos 10 cm**, por capas de **hasta 15 cm**; ancho de rodadura **entre 4.00 y 7.00 m**; tramos parciales de balasto de
**500 m o más** (si son menores, se pagan como **«material selecto bacheo»**); no dejar la subrasante acondicionada sin cubrir en más de **2 km**; subrasante
blanda o esponjosa se retira y se repone por administración delegada. Se mide en **m3 terminados**, incluyendo el derrame 3:1. El acarreo usa un factor de
abundamiento de **hasta 1.35**.

Estos valores se parecen a los del Tomo 4 para el estabilizado granulométrico (límite líquido cercano a 35, índice de plasticidad de 4 a 9), pero **no son
iguales**: la SIT de 2022 pide un índice de plasticidad de 6 a 12 y 5 a 15 % de finos.

### Lo que el pliego NO trae
- **No trae precios.** El formulario de oferta está en blanco; hace falta el contrato o el acta de adjudicación (ver `docs/09`, D8).
- **No usa «conformación I y II».** Usa «conformación de carretera balastada». ¿«I y II» sale de otro pliego o de la práctica? (`docs/09`, P1).
- **No trae criterios de cal, cemento ni otras estabilizaciones**, que son tus tratamientos por suelo. Solo menciona las normas de ensayo de
  suelo-cal y suelo-cemento en el resumen de normas (AASHTO T 220, ASTM D 1632 y D 1633).
- **No clasifica los renglones** como mantenimiento rutinario o periódico. La administración delegada habla de «trabajos de Mantenimiento
  Periódico o Rutinario» en general.

### Qué cambia en el sistema
1. El costo de caminos no pavimentados debería armarse **por renglón de pago** (conformación por km, balasto por m3 según ancho y espesor, acarreo por
   m3-km según distancia). Hoy el regravado se costea por km. Pendiente **T15** en `docs/09`.
2. Los requisitos del balasto sirven como **regla de aceptación del banco de préstamo** (pendiente **T16**).
3. El ancho por defecto de 5.0 m queda dentro del rango del pliego (4 a 7 m), pero sigue siendo un supuesto.

## 11. Manual Centroamericano de Normas Ambientales (SIECA, noviembre de 2002)

Lo aportó la autora (99 páginas). **Leído:** portada, índice y la **sección E (mantenimiento)**. Pide, entre otras cosas: mantener con rutinario y periódico
las obras ambientales; limpiar los sedimentos de las estructuras de drenaje y depositarlos en sitios autorizados; **no pagar el mantenimiento de taludes o cunetas
naturales cuando se hace limpia a ras del suelo o quema**; no usar herbicidas en las obras de drenaje; y monitorear las obras de bioingeniería. **No leído:**
la sección C.7 (bancos de préstamo y canteras), la C.15 (drenaje) y las demás etapas. Es de 2002: verificar si se actualizó.

## 12. Manual Centroamericano de Mantenimiento de Carreteras, edición 2023 (SIECA)

> **Fuente:** `docs/Manuales/Manual+Mantenimiento+Carreteras+2023.pdf` (304 páginas de PDF; «Con enfoque de reducción de riesgo de desastres, adaptación
> sostenible e incluyente al cambio climático y seguridad vial», portada «Edición 2023»). La carpeta `docs/Manuales/` **no se versiona**. Cito la
> **página impresa** y, entre paréntesis, la del PDF (la impresa es la del PDF menos 2).
>
> **Leído:** el índice; la sección 10.01 (definiciones); la sección 11, partes de rutinario, periódico y emergencia (págs. 16 a 19); **la sección 200
> completa, caminos no pavimentados (201 a 210, págs. 73 a 93)**; de la sección 800, la 801 y la 802 completas y de la 804 a la 806 los renglones de pago
> (págs. 168 a 176); en los anexos, las tareas y frecuencias de alcantarillas y cunetas (págs. 233 a 236) y el anexo 1404 (págs. 242 y 243); en el capítulo 3, el
> indicador 200.03 de caminos no pavimentados (pág. 247); y el inicio del catálogo de daños J (págs. 294 y 295).
> **NO leído:** las secciones 300 a 700 y 900 a 1350, los capítulos de gestión de riesgo (sección 50) y ambiental (sección 60), el resto de los anexos y de los
> indicadores, y los capítulos 2, 3 y 4 de la parte final. Dos tablas se verificaron mirando la página renderizada (ver «Qué es ambiguo» más abajo).

### Definiciones de régimen (pág. 7 (PDF 9), sección 10.01; y págs. 16 a 18 (PDF 18 a 20), sección 11)
- **Rutinario:** «actividades requeridas para conservar una vía en buen estado, las cuales **se repiten una o más veces al año**».
- **Periódico:** «obras de conservación vial que se realizan en períodos programados, **generalmente de más de un año de intervalo**, para elevar la vía a un
  nivel de servicio bueno o muy bueno».
- **Rutinario, lista del manual (págs. 16 y 17):** incluye «desmonte del derecho de vía», «limpieza de cunetas de tierra», «limpieza de alcantarillas»,
  **«reperfilado en carreteras de tierra»**, «conservación de alcantarillas» y «limpieza de la superficie de rodadura».
- **Periódico, lista del manual (pág. 18):** abre con **«reposición de balasto en carreteras no pavimentadas»**, seguida de sellos, lechada asfáltica,
  recarpeteo y reciclaje de pavimentos.
- **Frecuencia (pág. 17):** «la frecuencia con que deben ejecutar las labores de conservación dependerá de múltiples factores, entre los cuales el tránsito y el
  clima son relevantes. **Las estimaciones serán propias del contratista**». **El manual no da años por tratamiento.**
- **Cuidado:** la pág. 37 (PDF 39) dice que los contratos por niveles de servicio duran «entre 2 y 5 años». Es la duración del **contrato**, no un ciclo de tratamiento.
  La única cifra en años que encontré es el dragado de cauces de lagunas, «cada 5 años como máximo» (pág. 238), que no aplica a tus tratamientos.

### Renglones de pago de la sección 200 y de drenaje (nombre y unidad, tal como los escribe el manual)
| Renglón | Nombre | Unidad(es) de medida | Pág. (PDF) |
|---|---|---|---|
| 201.05 | Conformación de carreteras de tierra | m, m² o km | 73 (75) |
| 202.05 | Conformación de carreteras balastadas **sin reposición** de balasto | m, m² o km | 75 (77) |
| 203.05 | Capa de balasto (reposición) | m³ colocado y compactado; m³ acarreado (suelto) | 78 (80) |
| 204.05 | Reparación de zonas inestables | m³ compactado | 79 (81) |
| 205.05 | Bacheo menor (baches aislados de menos de 1 m de diámetro promedio) | m³ | 80 (82) |
| 206.08 | Pavimento unicapa de alto desempeño (PUAD, suelo-cemento) | m³ compactado | 84 (86) |
| 207.04 | Estabilización de suelos con cal o cal y cemento | m³ compactado | 88 (90) |
| 208.05 | Tratamiento de suelos con estabilizadores orgánicos (enzimas) | m² | 90 (92) |
| 209.05 | Estabilización de suelos con emulsión asfáltica | m² | 91 (93) |
| 210.05 | Carrileras (huellas) de concreto hidráulico | m o m² | 93 (95) |
| 801.06 | Alcantarilla de tubo (diámetro y clase) | ml | 170 (172) |
| 802.05 | Limpieza de alcantarillas y otras estructuras de drenaje | unidad, suma global y ml (VERIFICAR cuál renglón es cuál) | 172 (174) |
| 804.04 | Cunetas revestidas | ml, m² o m³ | 175 (177) |
| 805.05 | Reconformación de cunetas sin revestir | ml o km | 175 (177) |
| 806.05 | Limpieza de cunetas en carreteras no pavimentadas | ml | 176 (178) |

### Lo que dicen sobre conformación, balasto y estabilizados (para P1, P2, R2)
- **201 Conformación de tierra (pág. 73):** escarificar, homogeneizar, humedecer, conformar, compactar y afinar superficie, hombros y cunetas; espesor mínimo **15 cm**;
  bombeo **3 a 4 %** (hasta 5 % en casos especiales); partículas de **75 mm** o menos; humedad óptima **±2 %**; se **recomienda** llegar a una densidad seca de
  **95 % del Próctor estándar (AASHTO T-99)**. No requiere materiales.
- **202 Conformación de camino balastado, sin reposición (págs. 73 a 75):** igual, más conformar o reconstruir cunetas y botar el sobrante en botaderos autorizados.
  Escarificar hasta **15 cm** si el balasto existente tiene ese espesor o más; bombeo **2 a 4 %** (hasta 5 %); se **recomienda 97 % del Próctor modificado (AASHTO T-180)**.
  No se escarifica donde la superficie es muy deficiente (exceso de finos bajo el tamiz N° 200 o **IP mayor de 12**) ni con pendientes excesivas.
- **203 Reposición de balasto (págs. 75 a 78):** peso unitario suelto de al menos **1,470 kg/m³** (AASHTO T-19); tamaño máximo de **2/3 del espesor y nunca más de 75 mm**;
  fracción que pasa el tamiz N° 40 con **límite líquido ≤ 35** e **índice de plasticidad de 5 a 11**; granulometría (cuadro 203-1, leído en la página renderizada):
  **75 mm: 100 %; 50 mm: 90 a 100 %; N° 4: 25 a 65 %; N° 200: menos de 18 %**; capa de **15 cm**; compactación al **95 % del Próctor modificado (T-180)**
  (el texto recomienda 97 %); control de densidad **cada 400 m²**; no dejar la subrasante sin cubrir en más de **2 km**; banco de préstamo autorizado y limpiado.
- **204 Zonas inestables (págs. 78 y 79):** se excava hasta la capa rígida, se compacta el fondo, se rellena con material de la sección 203; para **zonas de inundación recomienda
  reforzar las capas granulares con óxido de calcio**.
- **206 PUAD (págs. 80 a 84):** suelo del lugar con **IP ≤ 25**, **≤ 30 % pasa el tamiz N° 200**, ≥ 2 % retenido en el N° 4 y partículas de hasta 5 cm; **resistencia a
  compresión de 70 kg/cm² a los 28 días**; desgaste de Los Ángeles de 50 % como máximo; mezclar y compactar en **2 horas**; compactación de **97 %** (T-180) y aceptación
  desde **95 %**, con factor de pago de 1.00 / 0.85 / 0.50 según el grado (tabla 206-1). El diseño de la mezcla lo da el contratante.
- **207 Cal o cal con cemento (págs. 84 a 89):** capa a tratar de **al menos 20 cm**; cal usual de **3 a 10 % en peso**; son susceptibles los suelos **AASHTO A-5, A-6, A-7** y
  muchos **A-2-6 y A-2-7**; resistencia a compresión de **7 kg/cm² a los 7 días** (ASTM D-5102); curado de **al menos 7 días**; tramo de prueba obligatorio; diseño de la
  mezcla **30 días antes**. Tabla 207-1 (suelos a estabilizar; ver ambigüedades): con cal, IP ≥ 10, pasa N° 200 > 25 %, arcilla > 10 %, materia orgánica ≤ 1.5 %.
- **208 Enzimas (págs. 89 y 90):** para caminos de tierra con **IP de 6 o más**; 1 galón por **120 m³** de material con IP de 6 a 12, y 1 galón por **92 m³** con IP de 12 a 15;
  se escarifican **20 cm**; densidad mínima de 97 %.
- **209 Emulsión (págs. 90 a 91):** para **pendientes mayores de 10 %**; escarificar 15 cm; emulsión catiónica **CSS-1H**, **2 %** de cemento asfáltico en peso; compactar al 95 %.
- **210 Carrileras (págs. 92 y 93):** losas de **75 cm** de ancho mínimo y **15 cm** de espesor (la sección dice 13 cm en un párrafo posterior: **VERIFICAR**), separación de 1 m, para
  **pendientes mayores de 10 %**.

### Drenaje (para R3)
- **801 Alcantarillas (pág. 168 (PDF 170)):** **diámetro mínimo de 120 cm**, «para facilitar las labores de mantenimiento y proveer el gasto adecuado para avenidas máximas de
  eventos extremos del cambio climático». Zanja con ancho igual al diámetro externo más 50 cm a cada lado; relleno compactado al **100 %** del Próctor modificado. Es un criterio de **mantenimiento**
  del manual regional; **no** lo trates como criterio de diseño hidráulico ni como el del Tomo 6 (sin leer).
- **802 Limpieza (pág. 171 (PDF 173)):** hacerla en la estación seca, **antes de las lluvias**, y continuarla **cada mes o cada dos meses**; incluye hasta **50 m** de cauce aguas arriba y abajo.
- **Anexo, alcantarillas y cunetas (págs. 233 a 236):** las frecuencias son cualitativas: antes de la temporada lluviosa, después de lluvias de recurrencia mayor a dos años y «según necesidad».
  Un dispositivo de sedimentos se limpia cuando llega al **50 %** de su capacidad (pág. 234).

### Indicador de nivel de servicio para no pavimentadas (pág. 247 (PDF 249), 200.03)
Sin baches, erosiones, corrugaciones ni desprendimientos; **deformación longitudinal no mayor de 2.5 cm** (regla de 1 m); bombeo **3 a 4 %** (hasta 5 %); cunetas bien conformadas.

### Qué es ambiguo o contradictorio (VERIFICAR)
- **Cuadro 203-1:** la extracción de texto sale desalineada. Lo leí en la **imagen de la página** y coincide con el cuadro de la edición CEPAL (sección 13).
- **Tabla 207-1, fila «cal y/o cemento»:** muestra «pasa N° 200 < 10 %» y «arcilla ≤ 15 %», que no parecen coherentes con la fila de cal (> 25 % y > 10 %). Puede ser una errata del original: no la uses sin consultar.
- **pH de la mezcla suelo-cal:** el texto dice «debe ser -12.4» (símbolo perdido; probablemente «≥ 12.4») y la tabla 207-3 da **12.3** como valor mínimo. **VERIFICAR.**
- **202 «sin reposición»:** el mismo párrafo manda «reponer hasta completar un espesor uniforme de 15 cm» cuando el balasto es más delgado, aunque dice que no se suministra material. Es contradictorio
  en el manual (la edición CEPAL repite el texto).
- **Densidades:** el 201 dice 95 % del T-99; el 202, 97 % del T-180; el 203, 95 % del T-180 «y se recomienda 97 %». No son comparables entre sí sin decidir cuál rige.

### Lo que este manual NO trae
- **No trae precios** (busqué «precio», «Lps», «US$», «lempira»: solo aparece «precio unitario» como modalidad de pago).
- **No usa «conformación I» ni «conformación II».** Tiene **dos renglones de conformación**: 201 (camino de tierra) y 202 (camino balastado). **Es una hipótesis mía, sin evidencia,**
  que «I y II» sea eso; la ingeniera tendrá que confirmarlo (`docs/09`, P1).
- **No da años de ciclo por tratamiento** (P3).

---

## 13. Edición CEPAL del manual 2023 (LC/MEX/TS.2024/18)

> **Fuente:** `docs/Manuales/S2401216_es.pdf` (312 páginas de PDF). Publicación de la CEPAL (México, 2024) de Ileana Holt y Juan Fernando Mendoza, con el mismo título
> «Manual centroamericano de mantenimiento de carreteras con enfoque de reducción de riesgo de desastres, adaptación sostenible e incluyente al cambio climático y seguridad vial». La
> página impresa es la del PDF menos 2.
>
> **Leído:** portada y ficha; sección 201 completa (pág. 81 (PDF 83)); la sección 202 (págs. 82 y 83); y de la 203 la parte de materiales con el cuadro 203-1 (pág. 84 (PDF 86)).
> **NO leído:** el resto. **No comparé línea por línea** con la edición de SIECA: solo estas secciones, y en ellas los valores **coinciden** (bombeo, 15 cm, 95 % y 97 %, LL ≤ 35, IP de 5 a 11).

- **Para qué sirvió:** el cuadro 203-1 sale bien alineado y confirma la granulometría del balasto: **75 mm 100 %; 50 mm 90 a 100 %; N° 4 25 a 65 %; N° 200 menos de 18 %** (pág. 84).
- El texto de 202 repite la contradicción de «sin reposición» frente a «reponer hasta completar 15 cm» (pág. 82).
- Esta edición reescribe el formato (cuadros, «Fuente: elaboración propia»). No encontré en las secciones leídas diferencias de valores con la edición de SIECA.

---

## 14. Manual Centroamericano de Mantenimiento de Carreteras, edición 2010 (SIECA)

> **Fuente:** `docs/Manuales/Manual Centroamericano de Mantenimiento de Carreteras.pdf` (334 páginas de PDF; portada «Edición 2010», «con enfoque de gestión de riesgo y seguridad vial»).
> Cito la página **del PDF** (la impresa es aproximadamente la del PDF menos 2).
>
> **Leído:** las definiciones de rutinario y periódico (PDF 13), las listas de actividades rutinarias (PDF 21) y periódicas (PDF 23), y de la sección 200 solo lo que cito abajo
> (PDF 77 a 82, con búsqueda de texto y la lectura completa del PDF 80). **NO leído:** el resto, incluido el catálogo completo de renglones y todas las demás secciones.

- **Las definiciones son las mismas que en 2023:** rutinario = «se repiten una o más veces al año»; periódico = «generalmente de más de un año de intervalo» (PDF 13). Entre las rutinarias figura
  **«reperfilado en carreteras de tierra»** (PDF 21) y entre las periódicas **«reposición de balasto en carreteras no pavimentadas»** (PDF 23). Es decir, **las dos ediciones coinciden en esta clasificación.**
- **Los renglones 201, 202 y 203 existen con los mismos nombres** (PDF 77, 78 y 80).
- **Valores que cambian respecto de 2023** (por eso conviene saber cuál edición exige la SIT, P6):
  | Dato | 2010 | 2023 |
  |---|---|---|
  | Compactación en 201 (camino de tierra) | densidad mínima **90 %** del T-99 (PDF 77) | **95 %** del T-99, «se recomienda» (pág. 73) |
  | Compactación en 202 (balastado) | **95 %** del T-180 (PDF 79) | **97 %** del T-180 (pág. 74) |
  | Granulometría del balasto (tabla 203-1), pasa N° 200 | la extracción muestra «**30-70**» y otra fila «**8-20**» (PDF 80): **VERIFICAR**, el texto sale desalineado | **menos de 18 %** (pág. 76) |
  | Límite líquido e IP del balasto | LL ≤ 35, **IP 5 a 11** (PDF 80) | LL ≤ 35, **IP 5 a 11** (pág. 76), sin cambio |
- **Pendiente:** si la tabla 203-1 de 2010 cambió de verdad o solo se ve desalineada, hay que abrir la página y mirarla.

---

## 15. Acuerdo Ministerial 705-2021, fila 10A005 (verificación de R7)

> **Fuente:** `https://www.tsc.gob.hn/web/leyes/Acuerdo-Ministerial-705-2021.pdf` (La Gaceta No. 35,595, 10 de mayo de 2021; PDF de 88 páginas). **No estaba en `docs/Manuales/`:** lo bajé desde el
> enlace de `docs/09` con la verificación de certificado normal y lo dejé en una carpeta temporal, **fuera del repo**. **Leído en el PDF:** el artículo 5 (pág. 3), el encabezado del anexo 3
> (pág. 9) y las páginas 71 y 72 del anexo 3 (sector 10, infraestructura). **NO leído:** el anexo 2 (áreas ambientalmente frágiles), el resto de la tabla y el reglamento.

**Resultado: CONFIRMADO.** En la **pág. 72**, fila **248**, código **10A005**, actividad «**Rehabilitación o mantenimiento de red vial de terracería (tierra y material selecto)**»,
código CIIU «SC» (sin código), figura **«≥ 30 km»** en la **primera** de las cuatro columnas de categoría, o sea la **categoría 1**. Las otras tres columnas están **vacías**.
- **Cómo lo comprobé:** miré la página renderizada y medí la posición de las palabras. El «≥ 30 km» queda en la misma columna donde la fila vecina 10A004 pone «≥ 1 - 20 km» (categoría 1) y
  esta pone «> 20 - 50 km» y «> 50 km» en las categorías 2 y 3.
- **Salvedad:** la pág. 72 no repite el encabezado «Categoría 1, 2, 3, 4»; ese encabezado está en la **pág. 9** (inicio del anexo 3). Asigno la columna por la cuadrícula, que es de cuatro columnas
  en todas las páginas que vi.
- **Qué significa (art. 5, pág. 3):** lo que queda **por debajo de la categoría 1** se considera de «muy bajo impacto ambiental potencial» y **no es objeto de trámite de evaluación de impacto ambiental**
  (aunque se puede pedir una «Constancia de No Requerir Licencia Ambiental»). Entonces el mantenimiento de terracería **menor de 30 km no tiene trámite de evaluación; desde 30 km es categoría 1**, y
  **no existe categoría 2, 3 ni 4 para esta actividad**.
- **Contexto de las filas vecinas (pág. 71 y 72), por kilómetros:** 10A001 a 10A003 (construcción de carreteras de tierra, de material selecto y pavimentadas): cat. 1 de 5 a 10 km, cat. 2 de más de 10 a 20,
  cat. 3 de más de 20 a 100 y cat. 4 de más de 100 km. 10A004 (rehabilitación de red pavimentada): cat. 1 de 1 a 20 km, cat. 2 de más de 20 a 50 y cat. 3 de más de 50 km.
- **Sigue sin confirmar:** vigencia posterior a 2021 y si «kilómetros del proyecto» suma los tramos de una misma obra (lo da el sentido de la tabla, pero no leí la definición de «proyecto»).

---

## 16. Qué quedó resuelto, qué no, y qué documentos no estaban

**No encontré ni en `docs/Manuales/` ni en esa carpeta local** (siguen sin leerse): los anexos del pliego Lic. 1211 LPN-SIT-008-2023 y los pliegos LPR-SIT-087-2022 y LPR-SIT-017-2022.
Los **tomos 1, 5, 6 y 7** del Manual de Carreteras de Honduras **sí estaban** en una carpeta local de la autora (fuera del repo) y los leí en una segunda pasada: **secciones 17 a 20**.
`docs/Manuales/` tiene 5 PDF: el pliego LPR-SIT-108-2022 y el manual ambiental de SIECA 2002 (ya leídos antes, no los repetí) y los tres de las secciones 12 a 14.

| Pendiente | Qué aportan estos documentos | Estado |
|---|---|---|
| P1 conformación I y II | Ni SIECA (2010, 2023) ni el Tomo 5 (1996) usan «I» ni «II». SIECA tiene dos renglones de conformación (201 y 202); el Tomo 5 tiene uno solo (superficies no pavimentadas) más el balastado. Hipótesis sin confirmar | **Abierto** |
| P3 ciclos | **Ninguna cifra de años** por tratamiento, ni en SIECA ni en el Tomo 5; las frecuencias son cualitativas (antes de las lluvias, tras lluvias fuertes, según necesidad) | **Abierto** |
| P4 régimen | El manual regional (2010 y 2023) pone «reperfilado en carreteras de tierra» en **rutinario** y «reposición de balasto» en **periódico**. El Tomo 4 (1996) pone el balastado entre las rutinas. El Tomo 5 no clasifica por régimen. **Las fuentes se contradicen** | **Abierto: decisión de la ingeniera** |
| D3 y D8 precios | **Ninguno trae precios** | **Abierto** |
| R2 | Leída la sección 200 del manual **regional** y, del Tomo 5, el capítulo de mantenimiento, las secciones 307 (cal) y 308 (cemento) y la subsección 703.04 (secciones 12 y 17). Ninguno da el porcentaje de cal o cemento de la mezcla (lo deja al diseño de laboratorio); el regional da 3 a 10 % de cal como cantidad usual | **Parcial**: falta el resto del Tomo 5 |
| R3 | Leída la sección 800 del manual regional (extractos) y, del Tomo 6, la recurrencia de diseño, los tipos de cunetas, partes del capítulo de alcantarillas y los vados (secciones 12, 18 y 21). **No encontré un diámetro mínimo de alcantarilla** en lo leído; faltan la hidráulica de canales, los nomogramas y los puentes | **Parcial** |
| T15 | Nombres y unidades de renglón del manual regional (tabla de arriba) para contrastar con los de la SIT | Avanza, falta D8 |
| T16 | Balasto: **tres fuentes que no coinciden** en IP (6 a 9, 6 a 12 y 5 a 11), CBR (más de 25, más de 20 y sin exigirlo) y finos; tabla en la sección 17 | **Hay que decidir cuál criterio usar** |
| R7 | **Confirmado** en el PDF (sección 15) | **Resuelto**; T14 queda desbloqueado, falta el anexo 2 y el reglamento |

---

## 17. Manual de Carreteras de Honduras, Tomo 5: Especificaciones Generales para la Construcción (SOPTRAVI, diciembre de 1996)

> **Fuente:** `Tomo5.pdf` (516 páginas de PDF, con capa de texto), de una carpeta local de la autora (**fuera del repo**). Tiene dos partes que cito distinto:
> el **cuerpo** (Capítulo II, secciones 200 a 700; pie «Capítulo II - N») y, al final, un **capítulo de «Especificaciones Especiales para el Mantenimiento de Carreteras»** (PDF 444 a 516;
> pie «Especificaciones Especiales - N»; ahí la página impresa es la del PDF menos 443). Cito «pág. N (PDF M)».
>
> **Leído:** el índice; **del capítulo de mantenimiento:** limpieza del derecho de vía y cunetas, limpieza de alcantarillas, **conformación de superficies no pavimentadas, reparación de zonas inestables,
> balastado** (págs. 44 a 50), y la introducción y las tareas/frecuencias de «mantenimiento de estructuras de drenaje» (págs. 62 a 64); **del cuerpo:** las secciones **307** (cal) y **308** (cemento)
> (págs. 30 a 33), y la subsección **703.04** (agregados para base, subbase y capa de superficie, págs. 327 y 328). **NO leído:** el resto de las 516 páginas (movimiento de tierra, pavimentos,
> estructuras, señalamiento, el resto de materiales y las demás especificaciones de mantenimiento: bacheo, sellos, fabricación de concreto asfáltico, puentes, taludes, señalamiento).
> Los símbolos de desigualdad salen como «#» o «$» en el texto del escaneo: donde los necesito, lo digo.

### Vigencia y naturaleza del capítulo de mantenimiento (pág. 1 (PDF 444))
El capítulo abre diciendo que sus especificaciones se presentan «en formatos de especificación técnica contractual» porque el mantenimiento se ejecuta contratando empresas privadas, y que
**«el propósito de la inclusión de las presentes normas es de que las mismas puedan constituir una guía para la redacción definitiva de las especificaciones»** de los pliegos. Es decir, **son modelos para
redactar pliegos, no una norma que obligue por sí sola.** Para P6: el pliego LPR-SIT-108-2022 sí cita el Tomo 5 como rige de la obra.

### Los renglones de mantenimiento no pavimentado (para P1, P2, T15)
| Especificación | Qué dice | Unidad de pago | Pág. (PDF) |
|---|---|---|---|
| **Conformación de superficies no pavimentadas** | Reacondicionar la sección transversal y longitudinal de la rodadura y **restituir las cunetas**; **escarificar 15 cm** (en caminos revestidos con material selecto, solo hasta el espesor remanente de ese material); retirar partículas **mayores de 3"**; bombeo de **3 a 6 %**; compactar al **100 % del Próctor estándar (AASHTO T-99)**; empezar por las cunetas; no requiere materiales | **km terminado** de superficie conformada | 44 a 46 (487 a 489) |
| **Reparación de zonas inestables en caminos no pavimentados** | Excavar el material inestable hasta una capa rígida, compactar el fondo, **prueba de carga con camión cargado**, rellenar con **material selecto** de banco de préstamo; drenar si la causa es agua | **m³** | 46 y 47 (489 y 490) |
| **Balastado** | Reponer como rodadura el material perdido por desgaste o erosión, en los espesores que fije la unidad ejecutora; incluye adquirir, cortar, cargar, acarrear, escarificar, colocar, conformar, afinar y compactar; **compactar al 100 % del Próctor modificado (T-180)**; seguir el procedimiento de la conformación | **m³ colocado y compactado**; **no se paga** el derecho de explotación, limpieza ni chapeo del banco ni sus accesos | 48 a 50 (491 a 493) |
| **Limpieza del derecho de vía y cunetas** | Cortar maleza (**altura máxima de 15 cm**), retirar basura, limpiar cunetas y contracunetas **a mano**; incluye remover derrumbes **menores de 20 m³**; no se permite quemar | **km** de derecho de vía limpiado | 1 y 2 (444 y 445) |
| **Limpieza de alcantarillas, cajas y canales de alivio** | Limpiar la estructura y los canales de entrada y salida, a mano | **unidad limpiada** (el conjunto del punto, sin importar el diámetro) | 2 y 3 (445 y 446) |

**Calidad del material de balastado (pág. 48 (PDF 491); verificado en la imagen de la página, porque el texto sale en dos columnas):** granulometría con **tamaño máximo 2"**, **pasa el tamiz N° 4: 30 a 70 %**, **pasa el N° 200: 10 a 15 %**;
fracción que pasa el N° 40 con **índice de plasticidad de 6 a 9**, **límite líquido menor de 35**; **CBR mayor de 25**; **peso unitario volumétrico mayor de 1,200 kg/m³**; **desgaste de Los Ángeles menor de 40 %**.

### Lo que NO dice (importante para tus pendientes)
- **No usa «conformación I» ni «conformación II».** La búsqueda de texto en todo el tomo no encuentra esos términos. Tiene una sola especificación de conformación (la de superficies no pavimentadas) más el balastado (P1).
- **No clasifica en rutinario o periódico.** El capítulo agrupa las actividades por tipo de obra, sin régimen (P4).
- **No da años de ciclo.** Las frecuencias de drenaje son cualitativas, y son la **misma redacción** que reaparece en el anexo del manual regional SIECA 2023: «(1) antes de la temporada lluviosa (preventivo); (2) después de eventos de considerable
  magnitud (lluvias de recurrencia superior a dos años) (curativo/correctivo); (3) según necesidad (mejorativo)» (pág. 64 (PDF 507)). Cuadrilla de inspección rutinaria: 1 capataz, 2 motoristas y 4 peones, con retroexcavadora pequeña y camión (P3).
- **No trae precios** (D3, D8).

### Cal y cemento: construcción (cuerpo del tomo, para P2 y R2)
- **Sección 307, capas tratadas con cal (págs. 30 a 33 (PDF 60 a 63)):** tres clases. **Clase 1**: cal en dos incrementos con curado entre ambos; **Clase 2**: una aplicación, mezclado inicial, curado y mezclado final; **Clase 3**: una aplicación, mezclado y compactación.
  **El porcentaje de cal no está en la especificación**: se determina por ensayos de laboratorio. Tolerancia de cal aplicada: **±5 %** de lo ordenado. Humedad: óptima más **3 puntos** al mezclar (clases 1 y 2); **±2 %** en la clase 3. Curado de **3 a 21 días** en clases 1 y 2.
  Compactar a **no menos de 95 % del T-99** dentro de las **12 horas** del mezclado final; **7 días sin tránsito**; tolerancia de superficie de **12 mm**; riego asfáltico de curado de **0.7 a 1.3 l/m²** cuando se especifique. **Pago:** la cal por tonelada de cal útil vial y la ejecución por **m² o km**.
- **Sección 308, capa de base tratada con cemento (págs. 33 a 34 (PDF 63 a 64)):** mezcla de cemento y suelo (o suelo y agregado), por planta ambulante o fija; cemento aplicado con tolerancia de **±5 %**; compactar a **no menos de 95 %** de la densidad máxima del T-134; mezcla sin compactar no más de **30 minutos**.
  **Tampoco da el porcentaje de cemento** (lo fija el diseño). **Pago:** capa por m², cemento y agregados por tonelada y m³.
- **No encontré en estas dos secciones** los criterios de **qué suelo** se puede estabilizar con cal o con cemento (IP, % de finos): para eso sigue siendo útil el Tomo 4, anexo, ya leído, y el manual regional (sección 12).

### Material de rodadura sin recubrimiento (subsección 703.04, pág. 328 (PDF 358))
Para una **capa de superficie que deba permanecer varios años sin recubrimiento**, el tomo pide: granulometría **tipo C, D, E o F**; **un mínimo de 8 % pasando el tamiz N° 200** (en tipos C, D o E); **límite líquido de 35 % (símbolo ilegible, probablemente «máximo»)**;
**índice de plasticidad entre 6 y 9 %**; **desgaste de Los Ángeles de 40 % (símbolo ilegible, probablemente «máximo»)**; y un **CBR embebido orientativo de 40 % (símbolo ilegible) para capa de rodamiento**, 80 % para base y 20 a 40 % para subbase. **VERIFICAR los símbolos.**
Solo anoto el último valor de cada fila de la tabla de granulometrías (el que pasa el tamiz N° 200), extraído del texto y **sin verificar en imagen**: tipo C de 5 a 15 %, tipo D de 5 a 20 %, tipo E de 6 a 20 %, tipo F de 8 a 25 %. **No transcribo los demás tamices porque las columnas salen desalineadas en el texto: VERIFICAR mirando la página.**

### Tres fuentes, tres criterios para el balasto (para T16 y P6)
| Criterio | Tomo 5 (1996), balastado | Pliego SIT LPR-SIT-108-2022 | SIECA 2023 (secc. 203) |
|---|---|---|---|
| Límite líquido | menor de 35 | máximo 35 | máximo 35 |
| Índice de plasticidad | **6 a 9** | **6 a 12** | **5 a 11** |
| CBR | **mayor de 25** | **mayor de 20** | no lo exige |
| Pasa el N° 200 | **10 a 15 %** | **5 a 15 %** | **menos de 18 %** |
| Granulometría gruesa | pasa N° 4: **30 a 70 %**; tamaño máximo 2" | retenido en N° 4: **40 a 65 %** | pasa N° 4: **25 a 65 %**; pasa 50 mm: 90 a 100 % |
| Compactación | **100 % del T-180** | (conformación: 95 % del T-99) | **95 % del T-180**, se recomienda 97 % |
| Conformación: escarificar / bombeo / densidad | **15 cm / 3 a 6 % / 100 % del T-99** | **10 cm / 3 a 5 % / 95 % del T-99** | **15 cm / 3 a 4 % (hasta 5) / 95 % del T-99** |

**No coinciden en ninguna fila numérica.** Elegir cuál rige para tu sistema es decisión tuya (y tiene que ver con P6: qué especificación aplica hoy la SIT).

---

## 18. Manual de Carreteras de Honduras, Tomo 6: Drenaje y Puentes (SOPTRAVI, diciembre de 1996)

> **Fuente:** `tomo6_Drenaje_y_puentes.pdf` (559 páginas de PDF, con capa de texto). Cito «Capítulo I, pág. N (PDF M)»; la página impresa es la del PDF menos 10 en el capítulo I.
> **Leído:** el índice; la sección 2 (recurrencia de diseño, págs. 25 a 33 (PDF 35 a 42)); y el inicio de la sección 4, **tipos de cunetas** (págs. 92 y 93 (PDF 102 y 103)).
> **NO leído:** el resto, incluyendo la hidrología (sección 1), los métodos de caudales (sección 3), la hidráulica de canales y el dimensionamiento de cunetas típicas, **los puentes** y, del capítulo de alcantarillas, lo que no figura en la sección 21 (leído después).
> La búsqueda de texto no encontró un «diámetro mínimo de alcantarilla»; el capítulo se leyó en parte (sección 21).

### Recurrencia de diseño (tabla 2.1, pág. 25 (PDF 35))
Valores «típicos» que el tomo **reproduce del «Highway Engineering Handbook» (Woods, McGraw-Hill)**; **no son una norma hondureña**:
| Obra | Período de retorno |
|---|---|
| Puentes en caminos principales donde el remanso puede dañar propiedad privada o causar la pérdida del puente | 50 a 100 años |
| Puentes en caminos secundarios, o alcantarillas en caminos principales | 25 años |
| **Alcantarillas en caminos secundarios, colectores pluviales o cunetas laterales** | **5 a 10 años** |
| Tragantes, bordillos, conductos | 1 a 2 años (puede tolerarse la anegación por períodos cortos) |

El tomo advierte (pág. 31 (PDF 41)) que las conclusiones de su ejemplo «deben confirmarse a la luz de la experiencia local» y recomienda incorporarla. Tabla 2.3 (pág. 32 (PDF 42)): crecida **ordinaria** de 2 a 5 años, **extraordinaria** de 10 a 25 y **excepcional** de más de 50.
Esto es una **referencia de diseño**, no un parámetro de mantenimiento; no lo uses en `config/` sin decidir si aplica a caminos rurales no pavimentados.

### Cunetas (págs. 92 y 93 (PDF 102 y 103))
- **Cuneta en terraplén** (a menudo es préstamo lateral, no necesidad hidráulica): sección trapecial, **ancho de base mínimo absoluto de 0.50 m, preferible 1 m** para poder trabajar con equipo mecánico; altura mínima entre rasante y fondo de cuneta **1.2 m**.
- **Cuneta en corte:** por seguridad suele ser **triangular con talud 3:1**; su **profundidad no será inferior a 0.30 m** respecto del nivel mínimo de la estructura del pavimento; conviene **revestirla** (suelos expansivos, erosión); puede sustituirse por una **media caña de concreto de 0.40 m de diámetro**.
- **En zonas onduladas o montañosas** conviene verificar la **velocidad** por erosión (el cálculo de velocidades admisibles está en la hidráulica de canales, **no leída**).
- **Bordillos en terraplenes de más de 3 m de altura** sobre suelos erosionables: se colecta el agua cada **60 a 100 m** y se baja por una rápida.

---

## 19. Manual de Carreteras de Honduras, Tomo 1: Información general, administración y contratos

> **Fuente:** `tomo1_Informacion_gral_admis_contratos.pdf` (132 páginas de PDF). **Leído:** el índice y las partes citadas por búsqueda de texto («administración delegada»). **NO leído:** el resto (organización de la secretaría, modalidades de contrato, modelos de contrato tipo).
- **No define «mantenimiento rutinario» ni «periódico»** ni da ciclos: la búsqueda de esos términos no devuelve nada en este tomo.
- **Administración delegada (PDF 19, modalidad 4-B):** pago por **«costo más porcentaje»** para **trabajos contingentes no cubiertos por precios unitarios**; el porcentaje queda **en blanco** en el texto del tomo («( %)»). El **10 %** que aparece en el pliego de 2022 viene del pliego, no del Tomo 1.
- Sirve para P4 y T15 solo como contexto: la administración delegada **no es un renglón de tratamiento**, es una modalidad de pago de imprevistos.

---

## 20. Manual de Carreteras de Honduras, Tomo 7: Planos de obra tipo

> **Fuente:** `tomo7_Planos_de_obra_tipo.pdf` (66 páginas de PDF; son **dibujos**, sin texto salvo el índice). **Leído:** el índice y, después, los planos 13 y 14 (sección 22). **NO interpreté los demás planos.**
- El índice lista, entre otros, **cunetas pavimentadas (plano 13), vados (14), drenes (12), cabezales y muros frontales de alcantarillas de tubo (27 a 29), cajas de mampostería y de concreto (30 a 47)** y tipos de apoyo para tubos (26).
- **Para el sistema:** sirve como referencia para el paquete de integración con planos (`app/integrations`); no aporta datos para los pendientes P, D o R. Los planos de cunetas pavimentadas y de vados ya están leídos (sección 22).

---

## 21. Tomo 6, capítulo de alcantarillas (sección 5) y vados (ampliación de la sección 18)

> **Fuente:** `tomo6_Drenaje_y_puentes.pdf`, la misma de la sección 18. La página impresa del capítulo I es la del PDF menos 10. **Leído en esta pasada:** de la sección 5 (alcantarillas, PDF 159 a 235) la
> hidráulica general y el borde libre (págs. 162), el predimensionamiento y las **alcantarillas de paso para accesos** (págs. 163 a 167), el **control de sedimentos y los lineamientos para elegir la estructura** (págs. 211 a 216);
> y la sección de **vados** (págs. 314 a 316, PDF 324 a 326). **NO leído:** el resto de la sección 5 (clasificación de cauces, nomogramas de control de entrada y salida, control de arrastre, dispositivos para pendientes fuertes), la sección 3 (caudales),
> la hidráulica de canales y todo lo de puentes salvo los vados. Los nomogramas del Bureau of Public Roads están en **unidades inglesas** (lo dice el propio tomo).

### Alcantarillas
- **No encontré un diámetro mínimo de alcantarilla** en lo que leí; la búsqueda de texto en todo el capítulo tampoco lo devuelve. El tomo dimensiona por caudal y no fija un mínimo (a diferencia del manual regional SIECA 2023, que pide **120 cm**; sección 12). **VERIFICAR** en las tablas del Capítulo III (estructuras menores), que no leí.
- **Borde libre (pág. 162 (PDF 172)):** «un criterio comúnmente adoptado» es que el nivel máximo del agua deje un **borde libre mínimo de 0.40 m** hasta la subrasante.
- **Alcantarilla de paso para acceso a propiedad (págs. 163 a 167):** debe tener una capacidad **igual o ligeramente mayor que la de la cuneta**; la tabla 5.6 equivale una cuneta trapezoidal (n = 0.030) a uno o dos tubos, con una **profundidad máxima de flujo del 95 % del diámetro**. Dos tubos en tándem sirven para bajar la altura del terraplén.
- **Tipo de estructura (págs. 215 y 216 (PDF 225 y 226)):** el tomo reconoce dos tipos comerciales de tubo, **metal corrugado** y **concreto**. El metal corrugado se recomienda en **pendientes fuertes** (rugosidad mayor, reduce la velocidad de salida) y en suelos inestables (es flexible); el límite es la durabilidad frente a aguas o suelos agresivos.
  Los tubos de concreto se prefabrican **hasta 1.60 m de diámetro**, lo que los limita a caudales de **unos 5 m³/s** («sin que exista una regla fija»). Las secciones rectangulares (de caja o de losa con muros de mampostería) se usan con caudales grandes o poco remanso, con **cubiertas de 0.60 m como mínimo** y «alrededor de 12» como máximo (el texto no pone la unidad).
  **En regímenes torrenciales o con arrastre de troncos se desaconseja** interponer baterías de tubos o tabiques.
- **Sedimentos y escombros (pág. 211 (PDF 221)):** «no conviene que éstos pasen por las alcantarillas» por el impacto en las paredes; se usan interceptores y deflectores (figuras 5.40 a 5.42, **sin leer**).
- **Mano de obra:** el tomo observa que en Honduras la prefabricación tiene menos ventaja relativa «dado lo barato de la mano de obra», y que eso podría cambiar (pág. 216).

### Vados (págs. 314 a 316 (PDF 324 a 326))
- Para «caminos que por sus niveles de tráfico no justifican la construcción de un puente» o como **obra temporal** cuando cae un puente. Son **obras de bajo calado** que las aguas superan **permanente o temporalmente, interrumpiendo el tránsito**: vados **sin tubos** (siempre sumergibles) y **venteados** (con tubos, que evacuan los caudales bajos).
- **Criterio de diseño:** los vados con tubos se diseñan, «en general», con una **probabilidad de excedencia anual del 10 %**, que el tomo traduce en que las aguas superan el coronamiento **unos 37 días al año**.
- **Acceso:** los cortes de acceso al cruce tienen **pendiente longitudinal usualmente de 12 % como máximo**, con curvas verticales en los empalmes.
- **Materiales:** núcleo de tierra, arena, grava, enrocado o concreto; protección contra erosión con enrocado, colchonetas de gaviones, suelo-cemento o concreto. **Gaviones** recomendados por flexibilidad y facilidad de reemplazo; la mampostería y el concreto se usan en los muros laterales, con el riesgo de la rigidez ante socavación.
  El enrocado ligado con lechada de cemento **no se recomienda** (falla por socavación). Se prefiere un lecho estable.

### Para el sistema
- El modelo solo conoce `alcantarillas_requeridas` (config/tratamientos.yaml, regla C2). Los **vados** no existen como elemento: son cruces donde el camino **se interrumpe con la crecida**, relevantes para el aislamiento de comunidades en invierno (P5). **Es una idea mía, no un pendiente tuyo:** tratarlos como atributo del tramo, si quieres.
- La recurrencia de 5 a 10 años para alcantarillas (sección 18) y el 10 % anual de los vados **coinciden** en el orden de magnitud, pero ambos son criterios de **diseño** tomados de manuales extranjeros, no de mantenimiento.

---

## 22. Tomo 7, planos 13 (cunetas pavimentadas) y 14 (vados)

> **Fuente:** `tomo7_Planos_de_obra_tipo.pdf`. Son dibujos **sin escala** («SIN ESCALA»), hechos por el Consorcio Louis Berger International y Gabinete Técnico, S.A. de C.V., fechados **diciembre de 1996**, **hojas 13/62 y 14/62** (PDF 17 y 18). Los leí en imagen
> (el plano 14 girándolo 90° para poder leer las notas). **Solo leí estas dos hojas;** las otras 60 no. Las cotas son lo que se ve en el dibujo: **VERIFICAR** cualquier medida antes de usarla, porque sin escala no se puede comprobar contra el dibujo.

### Hoja 13/62: cunetas pavimentadas (dimensiones en centímetros, según la nota del plano)
- Cuatro detalles: **cuneta de concreto** (concreto tipo «B»; nota: el precio unitario por m² debe incluir la excavación necesaria), **cuneta de mampostería de piedra**, **cuneta de mampostería de piedra tipo trapecial** y un **bordo** (concreto tipo «B»; pendiente máxima 8 % indicada).
- **Mampostería de piedra:** piedras de **15 a 20 cm**, **lecho de 10 cm** de piedra partida o grava, **10 cm de mortero** del tope hacia abajo, piedras colocadas con la cara plana hacia arriba y el lado mayor paralelo a la carretera; las cotas visibles en la trapecial son **150 a 220, 90 a 150, 45, 15 a 25 y 30 a 50**, pero **no identifico a qué elemento corresponde cada una: VERIFICAR** con el plano original.

### Hoja 14/62: vados (tres tipos)
- **Vado sin tubos, de concreto y gaviones:** losa de concreto de **20 cm** de espesor y **5.00 m** de ancho, sobre **20 cm de grava seleccionada de 1½" compactada**; **colchonetas de gaviones** de 2.00 m aguas arriba y abajo; muros guía; **juntas de expansión cada 10 m** y **postes guía cada 10 m**; nivel máximo del agua **+0.30 m** sobre la calzada; **pendiente i ≤ 5 %**; concreto clase «B».
- **Vado con tubos:** pavimento de concreto hasta **0.30 m sobre el nivel de aguas máximas** sobre base de material granular (**tamaño máximo 4", medio 1½"**), muros de gaviones o concreto o mampostería y revestimiento de piedra grande aguas abajo; **letreros** de color rojo («no entrar»), verde («solamente camiones») y blanco («entrada permitida»).
- **Vado simple de piedra, sin tubos:** **bolones de 50 a 70 cm** con agregado de **8 a 20 cm**, ancho de calzada de **4.0 m**, **10 a 15 m** de longitud, para cauce de pendiente fuerte; para pendiente suave, rocas de **20 a 50 cm** y **3.00 m**.
- **Notas del plano (transcritas en resumen):** (1) se recomiendan los vados en caminos de **costo moderado** y donde las condiciones locales faciliten su construcción y conservación; (2) si el cauce tiene **aguas permanentes**, colocar alcantarilla (vado con tubos); (3) en crecidas el agua pasa sobre la calzada de concreto, construida sobre base granular;
  (4) los muros laterales se fundan sobre terreno firme para protegerlos de la socavación; (5) aguas abajo del muro, revestimiento de bolones sueltos contra la erosión; (6) postes guía con indicación de altura, **pintados al mismo nivel**; (7) la calzada tiene **pendiente única, igual a la del cauce, sin pasar de 5 %**; (8) si el cauce **no conduce aguas permanentes**, se puede suprimir la alcantarilla y cruzar a nivel con el cauce, con las precauciones contra la socavación.
