<!-- GENERADO por scripts/render_docs.py — no editar a mano; editar el YAML y regenerar -->


# 03 · Normativas y metodologías

Marco normativo y metodológico aplicable, y **qué regla de la app se apoya en qué documento**. La versión máquina es `data/catalog/normativas.yaml`.

## Lo que hay que tener claro

1. **Ningún número de `config/` fue copiado de una norma.** La app cita en qué documento *debería* apoyarse cada regla; sustituir el valor exige leer el documento. Por eso casi todo figura como `supuesto`.
2. **No se leyó ningún documento completo.** Se confirmó su existencia por búsqueda web (títulos, extractos). La vigencia legal no se comprobó.
3. Estados posibles de un parámetro: `supuesto` (valor de relleno), `referenciado` (el concepto viene del documento citado, el valor no), `decision_usuaria` (no es técnico).

Resumen de `config/` hoy: **4** decision_usuaria, **17** referenciado, **102** supuesto.

## Documentos

### Honduras

#### Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos

- **Qué es:** Manual nacional de carreteras en 8 tomos (listado confirmado en la página de la biblioteca del TSC): 1 Información general, administración y contratos; 2 Reconocimiento y trazado de caminos (incluye un capítulo de geología y geotecnia de Honduras); 3 Instrucciones de diseño (incluye la clasificación legal de la red y rangos de tránsito); 4 Diseño de pavimentos y mantenimiento de caminos (incluye caminos no pavimentados); 5 Especificaciones generales para la construcción; 6 Drenaje y puentes; 7 Planos de obra tipo; 8 Guía ambiental para proyectos viales. Resumen de lo leído en docs/08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md.
- **Para qué se usa aquí:** Reglas condición→tratamiento y estabilización de suelos (Tomo 4), clasificación vial por tránsito (Tomo 3), ruta de trámite ambiental (Tomo 8), susceptibilidad geológica (Tomo 2, pendiente), integración con planos (Tomo 7).

- **Dónde conseguirlo:** Biblioteca virtual del Tribunal Superior de Cuentas: https://www.tsc.gob.hn/biblioteca/index.php/manuales/646-manual-de-carreteras
- **Estado de verificación:** encontrado_en_busqueda — LEÍDOS PARCIALMENTE: Tomo 4 (cap. caminos no pavimentados y anexo cal/cemento), Tomo 3 (clasificación y velocidades), Tomo 8 (índice y procedimiento de licencia) y Tomo 2 (índice y capítulo de geología, sin análisis). TAMBIÉN LEÍDOS PARCIALMENTE el 16-nov-2026 (PDF de la carpeta «Manual de carreteras» de la autora, fuera del repo): Tomo 5 (capítulo de especificaciones especiales de mantenimiento: conformación de superficies no pavimentadas, zonas inestables, balastado, limpieza y drenaje; secciones 307 y 308; subsección 703.04), Tomo 6 (sección 2, recurrencia de diseño; tipos de cunetas; partes del capítulo de alcantarillas; vados), Tomo 1 (solo índice y administración delegada) y Tomo 7 (índice y los planos 13 y 14: cunetas pavimentadas y vados). NO leído: el resto de esos cuatro tomos (en el Tomo 6, la hidráulica, los nomogramas de alcantarillas y los puentes). Los símbolos de desigualdad del escaneo salen como «#» o «$»: VERIFICAR donde importen. El capítulo de mantenimiento del Tomo 5 se declara «una guía para la redacción definitiva» de los pliegos. Detalle en docs/08, secciones 17 a 22. VIGENCIA: el pliego LPR-SIT-108-2022 (julio de 2022) rige la obra por las Especificaciones Generales del Tomo 5 (edición de diciembre de 1996, «hoy SIT») y cita el Manual de Carreteras de la SIT; falta confirmarlo para los tomos 3 y 4. VERIFICAR: símbolos de desigualdad, que el PDF escaneado muestra como '#'.
- **Parámetros de la app que lo citan:** `ambiente.tramites` (referenciado); `mantenimiento.sin_historial` (supuesto); `mantenimiento.tratamientos[pav_rutinario]` (supuesto); `mantenimiento.tratamientos[pav_sello_grietas]` (supuesto); `mantenimiento.tratamientos[pav_bacheo]` (supuesto); `mantenimiento.tratamientos[pav_recapeo]` (supuesto); `mantenimiento.tratamientos[pav_rehabilitacion]` (supuesto); `mantenimiento.tratamientos[pav_reconstruccion]` (supuesto); `mantenimiento.tratamientos[np_rutinario]` (supuesto); `mantenimiento.tratamientos[np_reconformacion]` (supuesto); `mantenimiento.tratamientos[np_regravado]` (supuesto); `mantenimiento.tratamientos[np_estabilizacion]` (supuesto); `mantenimiento.tratamientos[np_mejoramiento]` (supuesto); `criterios_normativos.balasto.perfiles.soptravi_tomo5_1996` (referenciado); `criterios_normativos.conformacion.perfiles.soptravi_tomo5_1996` (referenciado); `terreno.umbrales[acceso_vado]` (referenciado); `secciones_tipicas.secciones[penetracion]` (referenciado); `secciones_tipicas.secciones[vecinal]` (referenciado)
- **Id en el sistema:** `hn_manual_carreteras`

#### Ley de Vías de Comunicación Terrestre (Decreto 173)

- **Qué es:** Ley que regula planificación, construcción y conservación de vías y el derecho de vía. Citada como de 1959 en documentos de INVEST-H.
- **Para qué se usa aquí:** Derecho de vía en mejoramientos/ampliaciones; el corredor de 50 m del tamizaje NO es el derecho de vía legal.
- **Dónde conseguirlo:** Biblioteca virtual del TSC (leyes): https://www.tsc.gob.hn/biblioteca/index.php/leyes/84-ley-de-comunicacion-terrestre
- **Estado de verificación:** encontrado_en_busqueda — listada como Decreto 173 en la biblioteca del TSC. VERIFICAR año, reformas y anchos de derecho de vía.
- **Parámetros de la app que lo citan:** `clasificacion_vial.rangos_tpd` (referenciado)
- **Id en el sistema:** `hn_ley_vias`

#### Marco institucional vial: SIT (antes INSEP / SOPTRAVI); supresión del Fondo Vial e INVEST-H

- **Qué es:** La Secretaría de Infraestructura y Transporte (SIT) es el ente rector vial. Un acuerdo ejecutivo de la SIT de 2026 señala que el Fondo Vial fue suprimido, sus funciones de mantenimiento pasaron a INVEST-H y luego a la SIT.
- **Para qué se usa aquí:** Saber a quién pedir datos y con qué clasificación oficial alinear la red.
- **Dónde conseguirlo:** Acuerdo Ejecutivo SIT 0002-2026 (biblioteca TSC); sitio de la SIT (VERIFICAR URL).
- **Estado de verificación:** encontrado_en_busqueda — Acuerdo Ejecutivo SIT-0002-2026 en tsc.gob.hn. VERIFICAR decreto de creación de la SIT y estructura actual (hubo cambio de gobierno en 2026).
- **Id en el sistema:** `hn_sit_institucional`

#### Guía Metodológica General para la Formulación y Evaluación de Programas y Proyectos de Inversión Pública (SEFIN/DGIP, 2.ª ed., 2015) y Normas Técnicas de Inversión Pública (Acuerdo 345-2025)

- **Qué es:** Instrumentos del Sistema Nacional de Inversión Pública de Honduras (SNIPH): ciclo del proyecto, contenido del perfil/prefactibilidad/factibilidad, evaluación económica, incorporación de gestión de riesgo ("blindaje de proyectos").
- **Para qué se usa aquí:** Estructura del ciclo y puertas; identificación de beneficiarios; tasa de descuento y B/C.
- **Dónde conseguirlo:** SEFIN: https://www.sefin.gob.hn (Normas Técnicas: /wp-content/uploads/2026/05/ACUERDO-345-2025-NORMAS-TECNICAS-DE-INVERSION-PUBLICA.pdf)
- **Estado de verificación:** encontrado_en_busqueda — ambos documentos aparecen (la guía 2015 en un repositorio del BCIE; las normas en sefin.gob.hn). No se leyeron: VERIFICAR nombres de etapas, requisitos y tasa social de descuento.
- **Parámetros de la app que lo citan:** `priorizacion.criterios[beneficiarios]` (supuesto); `economia` (supuesto); `ciclo` (referenciado); `vulnerabilidad.prioridad_vial` (supuesto)
- **Id en el sistema:** `sefin_guia_metodologica`

#### Ley General del Ambiente (Decreto 104-93) y Reglamento del SINEIA (Acuerdo Ejecutivo 008-2015, con reformas)

- **Qué es:** Marco del Sistema Nacional de Evaluación de Impacto Ambiental: licenciamiento, categorías, instrumentos.
- **Para qué se usa aquí:** Fundamenta que exista un tamizaje ambiental y una puerta de 'trámite ambiental resuelto'.
- **Dónde conseguirlo:** La Gaceta; copias en FAOLEX (faolex.fao.org) y biblioteca del TSC.
- **Estado de verificación:** encontrado_en_busqueda — Reglamento SINEIA 008-2015 (La Gaceta 14-sep-2015) con reformas confirmadas. El número de decreto de la Ley General del Ambiente es conocimiento general (confianza alta) no confirmado en la búsqueda. En 2025–2026 hubo propuestas de reforma al licenciamiento: VERIFICAR texto vigente.
- **Id en el sistema:** `hn_ley_ambiente`

#### Tabla de Categorización Ambiental (Acuerdo Ministerial 705-2021)

- **Qué es:** Lista de actividades y su categoría ambiental según impacto y riesgo potencial; determina el trámite de licencia.
- **Para qué se usa aquí:** Es el documento que decide la categoría real. El tamizaje de la app solo levanta alertas y remite a esta tabla.
- **Dónde conseguirlo:** https://www.tsc.gob.hn/web/leyes/Acuerdo-Ministerial-705-2021.pdf
- **Estado de verificación:** encontrado_en_busqueda — publicada en La Gaceta No. 35,595 el 10-may-2021 (88 páginas). LEÍDA PARCIALMENTE en el entorno de desarrollo: artículos 4 a 8 (cuatro categorías, 1 a 4; lo que quede por debajo de la categoría 1 es de «muy bajo impacto» y no entra al trámite de evaluación, aunque se puede pedir una constancia de no requerir licencia) y las filas de red vial del sector 10: 10A001 a 10A003 construcción de carreteras de tierra, material selecto y pavimentadas, 10A004 rehabilitación de red pavimentada y 10A005 «rehabilitación o mantenimiento de red vial de terracería (tierra y material selecto)», dimensionadas por KILÓMETROS DEL PROYECTO. Según la posición de las columnas, 10A005 solo aparece con «≥ 30 km» en la categoría 1. CONFIRMADO el 16-nov-2026 contra el PDF (pág. 72, fila 248; página renderizada y coordenadas de las palabras; el encabezado «Categoría 1 a 4» está en la pág. 9): «≥ 30 km» queda en la primera de las cuatro columnas y las otras tres están vacías. Lo que queda por debajo de 30 km es de «muy bajo impacto» y no entra al trámite de evaluación (art. 5, pág. 3). NO se confirmó vigencia posterior, el anexo 2 (áreas ambientalmente frágiles) ni el reglamento: VERIFICAR. Detalle en docs/08, sección 15.

- **Parámetros de la app que lo citan:** `ambiente.reglas` (referenciado)
- **Id en el sistema:** `sineia_tabla_categorizacion`

#### Ley Forestal, Áreas Protegidas y Vida Silvestre (Decreto 98-2007)

- **Qué es:** Crea el ICF y regula áreas protegidas (SINAPH), zonas núcleo/amortiguamiento y aprovechamiento forestal.
- **Para qué se usa aquí:** Alertas por zona núcleo, amortiguamiento y bosque.
- **Dónde conseguirlo:** ICF: https://icf.gob.hn
- **Estado de verificación:** conocimiento_general (confianza alta en nombre y decreto) — no confirmado en esta sesión: VERIFICAR.
- **Id en el sistema:** `hn_ley_forestal`

#### Ley del Sistema Nacional de Gestión de Riesgos — SINAGER (Decreto 151-2009) y su reglamento (Acuerdo Ejecutivo 032-2010)

- **Qué es:** Crea el SINAGER, coordinado por COPECO; establece la gestión de riesgo como política de Estado.
- **Para qué se usa aquí:** Fundamenta el módulo de riesgo y el uso de mapas de amenaza; COPECO tiene además un manual de evaluación de riesgo del emplazamiento.
- **Dónde conseguirlo:** FAOLEX: https://faolex.fao.org/docs/pdf/hon94938.pdf
- **Estado de verificación:** encontrado_en_busqueda — publicada el 26-dic-2009; reglamento 032-2010 citado.
- **Parámetros de la app que lo citan:** `vulnerabilidad.dimensiones[amenazas].indicadores[deslizamiento]` (supuesto); `vulnerabilidad.dimensiones[amenazas].indicadores[inundacion]` (supuesto)
- **Id en el sistema:** `hn_sinager`

#### SIT — Especificaciones Especiales de Conservación de Carreteras no Pavimentadas (pliego LPR-SIT-108-2022, julio de 2022)

- **Qué es:** Documento base de una licitación privada nacional de la SIT para reparar 10.45 km de la ruta CA-4 a La Fraternidad (Ocotepeque). Define los renglones de obra y sus especificaciones: limpieza del derecho de vía (km), limpieza de alcantarillas (ml), alcantarillas de tubo de concreto reforzado (ml), acarreo de tubería (ml-km), estructuras de mampostería (m3), conformación de carretera balastada (km), material selecto balastado de 15 cm (m3), acarreo de material selecto (m3-km), enchape de cunetas de 10 cm (m2) y administración delegada (10 %). Exige material de balasto con límite líquido máximo de 35, índice de plasticidad de 6 a 12, CBR mayor de 20, 5 a 15 % que pasa el tamiz N° 200 y 40 a 65 % retenido en el N° 4; capa compactada de al menos 10 cm, ancho de calzada de 4 a 7 m, compactación al 95 % (AASHTO T-99) y bombeo de 3 a 5 %.
- **Para qué se usa aquí:** Nombres y unidades reales de los renglones (base para reestructurar los costos por renglón de pago), criterios de calidad del balasto, espesores y anchos, y vigencia del Tomo 5 del Manual de Carreteras.

- **Dónde conseguirlo:** Aportado por la autora. Origen: https://datosabiertos.oncae.gob.hn (portal de ONCAE), documento LPR-SIT-108-2022-DocBase-LP RedNoPavimentada.pdf
- **Estado de verificación:** aportado_por_autora — LEÍDOS: sección V, la sección VI desde el inicio hasta las especificaciones 6 y 7 completas, y de forma parcial las especificaciones 1, 2, 8, 9, 10 y 11. El formulario de precios está EN BLANCO: NO trae precios unitarios. NO usa los términos «conformación I» ni «conformación II»: el renglón se llama «conformación de carretera balastada». VERIFICAR: vigencia posterior a julio de 2022 y si otros pliegos (LPR-SIT-087-2022 y otros) usan nombres distintos.

- **Parámetros de la app que lo citan:** `criterios_normativos.balasto.perfiles.sit_lpr_108_2022` (referenciado); `criterios_normativos.conformacion.perfiles.sit_lpr_108_2022` (referenciado)
- **Id en el sistema:** `sit_ete_conservacion_no_pav`

#### SERNA — Módulo de Adaptación, cadenas de riesgo climático (SNMCC); fuente: SERNA-BTR1 (2024), cap. 4

- **Qué es:** Marco oficial de cadenas de riesgo: señales climáticas → exposición → consecuencias intermedias → vulnerabilidad → riesgo climático, por sector. El sector «Infraestructura y desarrollo socioeconómico» incluye la infraestructura vial como elemento expuesto, los daños y obstrucciones del drenaje por lluvias intensas y deslizamientos como consecuencia, y la infraestructura en mal estado y la falta de actualización de documentos técnicos de diseño resiliente como vulnerabilidades.
- **Para qué se usa aquí:** Respaldo de la lógica del módulo de clima y riesgo (amenaza → exposición del tramo → vulnerabilidad) y de dar peso al drenaje.
- **Dónde conseguirlo:** https://snmcc.serna.gob.hn/cadenasderiesgo y https://snmcc.serna.gob.hn/infraestructura
- **Estado de verificación:** aportado_por_autora — leídas las dos páginas desde el entorno de desarrollo. No son una base de datos ni traen cifras; el documento de origen (BTR1, capítulo 4) no se leyó. VERIFICAR el documento y su fecha.

- **Id en el sistema:** `serna_cadenas_riesgo`

#### Método de Necesidades Básicas Insatisfechas (NBI) — INE Honduras, Censo 2013

- **Qué es:** Clasifica como pobre al hogar con al menos una necesidad básica insatisfecha (vivienda, saneamiento, agua, educación, capacidad de subsistencia).
- **Para qué se usa aquí:** Indicador de pobreza de la dimensión socioeconómica.
- **Dónde conseguirlo:** INE: https://ine.gob.hn
- **Estado de verificación:** encontrado_en_busqueda (definición citada por prensa con fuente INE). Tabla municipal: VERIFICAR.
- **Parámetros de la app que lo citan:** `vulnerabilidad.dimensiones[socioeconomica].indicadores[pobreza]` (supuesto); `vulnerabilidad.dimensiones[socioeconomica].indicadores[analfabetismo]` (supuesto)
- **Id en el sistema:** `ine_nbi`

#### EPHPM — Encuesta Permanente de Hogares de Propósitos Múltiples (INE)

- **Qué es:** Encuesta de hogares: pobreza por ingreso, empleo, ingresos. No es representativa por municipio.
- **Para qué se usa aquí:** Ingreso y desempleo (a nivel de dominio/departamento, o con estimación de áreas pequeñas).
- **Dónde conseguirlo:** INE: https://ine.gob.hn
- **Estado de verificación:** conocimiento_general (confianza alta); no confirmado en esta sesión: VERIFICAR.
- **Parámetros de la app que lo citan:** `vulnerabilidad.dimensiones[socioeconomica].indicadores[ingreso]` (supuesto); `vulnerabilidad.dimensiones[socioeconomica].indicadores[desempleo]` (supuesto); `vulnerabilidad.dimensiones[productiva].indicadores[empleo_agro]` (supuesto)
- **Id en el sistema:** `ephpm`

#### Índice de Desarrollo Humano municipal — Informe sobre Desarrollo Humano de Honduras 2022 (PNUD)

- **Qué es:** IDH (salud, educación, ingreso) calculado para los 298 municipios.
- **Para qué se usa aquí:** Contraste externo: el ranking de vulnerabilidad propio debería parecerse (a la inversa) al del IDH.
- **Dónde conseguirlo:** PNUD Honduras.
- **Estado de verificación:** encontrado_en_busqueda
- **Id en el sistema:** `idh_pnud`

### Centroamérica

#### Manual Centroamericano de Normas para el Diseño Geométrico de Carreteras, con enfoque de gestión de riesgo y seguridad vial (SIECA, 3.ª ed., 2011)

- **Qué es:** Norma regional de diseño geométrico (clasificación funcional, anchos, pendientes, radios).
- **Para qué se usa aquí:** Anchos por defecto y clasificación de la red; criterios para el sistema de planos.
- **Dónde conseguirlo:** Catálogo de manuales técnicos de SIECA: https://www.sieca.int (sección conectividad regional → manuales técnicos)
- **Estado de verificación:** encontrado_en_busqueda — título y edición confirmados en varias fuentes. No se pudo abrir sieca.int desde el entorno de trabajo.
- **Parámetros de la app que lo citan:** `tratamientos.ancho_por_defecto_m` (supuesto)
- **Id en el sistema:** `sieca_diseno_geometrico`

#### Manual Centroamericano de Mantenimiento de Carreteras (SIECA; ediciones 2000 y 2010; versión con enfoque de reducción de riesgo de desastres, adaptación al cambio climático y seguridad vial aprobada por COMITRAN en dic-2023)

- **Qué es:** Define actividades de mantenimiento rutinario y periódico, evaluación de condición y gestión del mantenimiento.
- **Para qué se usa aquí:** Base conceptual de las reglas de tratamiento, del catálogo de tratamientos y de los subindicadores de riesgo.
- **Dónde conseguirlo:** SIECA; ficha de la versión 2023 en CEPAL: https://www.cepal.org/es/publicaciones/81101-manual-centroamericano-mantenimiento-carreteras-enfoque-reduccion-riesgo
- **Estado de verificación:** aportado_por_autora — LEÍDOS PARCIALMENTE (16-nov-2026) tres PDF de docs/Manuales/ (no se versionan): edición 2010 (334 págs.), edición 2023 de SIECA (304 págs.) y la edición CEPAL de 2024 (312 págs., LC/MEX/TS.2024/18). Edición 2023: definiciones de rutinario y periódico, listas de actividades, la sección 200 completa (caminos no pavimentados), extractos de la 800 (drenaje), anexos de alcantarillas y cunetas e indicador 200.03. Edición 2010: solo definiciones, listas y extractos de 201 a 203. CEPAL: 201, 202 y el cuadro 203-1. NO leídos: secciones 300 a 700 y 900 a 1350, gestión de riesgo, capítulo ambiental, el resto de anexos e indicadores. NO traen precios ni años de ciclo por tratamiento. VERIFICAR: cuál edición exige hoy la SIT (el pliego LPR-SIT-108-2022 es anterior a la de 2023); la tabla 207-1, el pH de la mezcla suelo-cal y el espesor de las carrileras, cuyo texto es contradictorio. Detalle en docs/08, secciones 12 a 14.

- **Parámetros de la app que lo citan:** `tratamientos.reglas_principales` (supuesto); `priorizacion.criterios[riesgo_climatico]` (supuesto); `clima.subindicadores` (supuesto); `criterios_normativos.balasto.perfiles.sieca_2023` (referenciado); `criterios_normativos.conformacion.perfiles.sieca_2023` (referenciado); `terreno.umbrales[emulsion_carrileras]` (referenciado)
- **Id en el sistema:** `sieca_mantenimiento`

#### Manual Centroamericano de Especificaciones para la Construcción de Carreteras y Puentes Regionales (SIECA, 2.ª ed., 2004)

- **Qué es:** Especificaciones técnicas de construcción (materiales, ejecución, medición y pago).
- **Para qué se usa aquí:** Definir partidas y unidades de pago del catálogo de tratamientos cuando se pase a costos reales.
- **Dónde conseguirlo:** Catálogo de SIECA.
- **Estado de verificación:** encontrado_en_busqueda — figura en el catálogo de SIECA como 2.ª edición 2004. VERIFICAR si hay edición posterior.
- **Id en el sistema:** `sieca_especificaciones`

#### Manual de consideraciones técnicas hidrológicas e hidráulicas para la infraestructura vial en Centroamérica (SIECA)

- **Qué es:** Criterios para estudios hidrológicos y diseño hidráulico de drenaje vial.
- **Para qué se usa aquí:** Reglas de drenaje (cunetas, alcantarillas), período de retorno de la lluvia de diseño.
- **Dónde conseguirlo:** SIECA: https://www.sieca.int/producto/manual-of-hydrological-and-hydraulic-technical-considerations-for-road-infrastructure-in-central-america
- **Estado de verificación:** encontrado_en_busqueda — existe ficha en sieca.int; también aparece un 'Manual Hidrológico e Hidráulico – Edición 2021'. VERIFICAR año y edición vigente.
- **Parámetros de la app que lo citan:** `tratamientos.reglas_complementarias` (supuesto)
- **Id en el sistema:** `sieca_hidrologia`

#### Otros manuales SIECA: seguridad vial (2009), normas ambientales para diseño/construcción/mantenimiento de carreteras, diseño de pavimentos, geotecnia y consideraciones sísmicas (taludes), gestión del riesgo en puentes (2010)

- **Qué es:** Serie de manuales regionales complementarios.
- **Para qué se usa aquí:** Referencia para ampliar reglas (seguridad vial, taludes) en fases posteriores.
- **Dónde conseguirlo:** Catálogo de SIECA.
- **Estado de verificación:** encontrado_en_busqueda — títulos citados en el catálogo de SIECA y en tesis universitarias; años VERIFICAR.
- **Id en el sistema:** `sieca_otros`

#### SIECA — Manual Centroamericano de Normas Ambientales para el Diseño, Construcción y Mantenimiento de Carreteras (noviembre de 2002)

- **Qué es:** Normas ambientales por etapa del ciclo vial (planificación, diseño, construcción, operación y mantenimiento), elaboradas para SIECA con financiamiento de USAID y revisadas por delegados de los ministerios de transporte de la región. La etapa de construcción incluye bancos de préstamo y canteras, obras de drenaje y botaderos. La sección E (mantenimiento) pide, entre otras cosas, mantener las obras ambientales con mantenimiento rutinario y periódico, limpiar los sedimentos de las estructuras de drenaje, depositar los sobrantes en sitios autorizados y no pagar el mantenimiento de taludes o cunetas naturales cuando se haga limpia a ras del suelo o quema, ni usar herbicidas en las obras de drenaje.
- **Para qué se usa aquí:** Respaldo de las alertas ambientales de mantenimiento y de los bancos de préstamo del balasto; complementa la Tabla de Categorización.
- **Dónde conseguirlo:** Aportado por la autora (PDF, 99 páginas). Publicado por SIECA.
- **Estado de verificación:** aportado_por_autora — LEÍDOS: portada, índice y la sección E (mantenimiento). NO leídos: la sección C.7 (bancos de préstamo y canteras) ni el resto de las etapas. VERIFICAR: si SIECA lo actualizó después de 2002 y su aplicación formal en Honduras.

- **Id en el sistema:** `sieca_normas_ambientales_2002`

### Internacional

#### ASTM D6433 — Standard Practice for Roads and Parking Lots Pavement Condition Index (PCI) Surveys

- **Qué es:** Método del PCI: inventario de daños por tipo, severidad y densidad en unidades de muestra; curvas de valor deducido; índice 0–100.
- **Para qué se usa aquí:** Inspira el índice de condición de pavimentos. La maqueta NO implementa las curvas de deducción.
- **Dónde conseguirlo:** ASTM International (de pago). El manual de daños de PAVER (USACE) es de acceso libre.
- **Estado de verificación:** conocimiento_general (confianza alta)
- **Parámetros de la app que lo citan:** `condicion.pavimentada` (referenciado)
- **Id en el sistema:** `astm_d6433`

#### TM 5-626 Unsurfaced Road Maintenance Management (US Army, 1995) — índice URCI

- **Qué es:** Método de condición para caminos no pavimentados (URCI 0–100): sección transversal inadecuada, drenaje lateral inadecuado, corrugaciones, polvo, baches, ahuellamiento, agregado suelto.
- **Para qué se usa aquí:** Inspira la lista de deterioros de caminos no pavimentados. La maqueta NO implementa sus curvas.
- **Dónde conseguirlo:** https://www.wbdg.org/FFC/ARMYCOE/COETM/tm_5_626.pdf (dominio público)
- **Estado de verificación:** encontrado_en_busqueda — leído en parte: URL confirmada y Apéndice B leído completo (30-nov-2026): los 7 daños (códigos 81 a 87), sus severidades y su unidad de medida. Las curvas de deducción (Apéndice C) son figuras y NO se leyeron; el cálculo del URCI no está implementado.
- **Parámetros de la app que lo citan:** `condicion.no_pavimentada` (referenciado)
- **Id en el sistema:** `usace_tm_5_626`

#### IRI — Índice de Rugosidad Internacional (Banco Mundial, Technical Paper 46; ASTM E1926)

- **Qué es:** Medida estándar de regularidad superficial (m/km). Se puede estimar con acelerómetros de teléfono (p. ej. RoadLab, RoadRoid) con calibración.
- **Para qué se usa aquí:** No se usa en la maqueta. Punto de ampliación: columna iri en inspecciones y entrada a HDM-4/RED.
- **Dónde conseguirlo:** Banco Mundial (Sayers et al., 1986).
- **Estado de verificación:** conocimiento_general (confianza alta); nombres de apps VERIFICAR disponibilidad.
- **Id en el sistema:** `iri`

#### RED — Roads Economic Decision Model (Banco Mundial / SSATP, 2004) y HDM-4

- **Qué es:** RED: evaluación económica de caminos de bajo tránsito (≈50–200 veh/día) con enfoque de excedente del consumidor, en Excel. HDM-4: modelo completo de deterioro y costos de usuarios.
- **Para qué se usa aquí:** La B/C simplificada imita la idea; para decisiones reales exportar los tramos a RED.
- **Dónde conseguirlo:** https://www.ssatp.org/publication/roads-economic-decision-model-red-economic-evaluation-low-volume-roads-0
- **Estado de verificación:** encontrado_en_busqueda — SSATP Working Paper 78 (2004).
- **Parámetros de la app que lo citan:** `economia.costo_operacion_vehicular_hnl_por_veh_km` (supuesto)
- **Id en el sistema:** `banco_mundial_red`

#### ROCKS — Road Costs Knowledge System (Banco Mundial)

- **Qué es:** Base de costos unitarios históricos de obras viales en países en desarrollo, por tipo de obra, en USD.
- **Para qué se usa aquí:** Solo como orden de magnitud para revisar costos; no sustituye contratos hondureños.
- **Dónde conseguirlo:** https://datacatalog.worldbank.org/search/dataset/0065670/road-costs-knowledge-system-rocks
- **Estado de verificación:** encontrado_en_busqueda — última actualización de la base: 2008.
- **Id en el sistema:** `banco_mundial_rocks`

#### Guía del PMBOK (PMI) y enfoque de marco lógico

- **Qué es:** Buenas prácticas de dirección de proyectos (ciclo de vida, líneas base, valor ganado) y matriz de marco lógico para formulación.
- **Para qué se usa aquí:** Indicadores de seguimiento (CPI, SPI), fases y lecciones aprendidas.
- **Dónde conseguirlo:** PMI (de pago); marco lógico: manuales de CEPAL/ILPES (libres).
- **Estado de verificación:** conocimiento_general (confianza alta)
- **Parámetros de la app que lo citan:** `ciclo.alertas` (supuesto)
- **Id en el sistema:** `pmbok`

#### Evaluación multicriterio (suma ponderada; AHP para derivar pesos)

- **Qué es:** Combinar criterios heterogéneos normalizados con pesos explícitos. AHP (Saaty) permite derivar pesos por comparación por pares con un panel.
- **Para qué se usa aquí:** Método de priorización. Los pesos actuales son supuestos; se recomienda un taller AHP con actores locales.
- **Dónde conseguirlo:** Literatura general.
- **Estado de verificación:** conocimiento_general (confianza alta)
- **Id en el sistema:** `mcda`

#### Índice de Acceso Rural (RAI) — indicador ODS 9.1.1

- **Qué es:** Proporción de población rural que vive a menos de 2 km de un camino transitable todo el año.
- **Para qué se usa aquí:** Justifica el radio de influencia de 2 km.
- **Dónde conseguirlo:** Banco Mundial.
- **Estado de verificación:** conocimiento_general (confianza alta)
- **Parámetros de la app que lo citan:** `vulnerabilidad.dimensiones[aislamiento]` (supuesto)
- **Id en el sistema:** `rai`

#### CHIRPS — Climate Hazards Group InfraRed Precipitation with Station data

- **Qué es:** Lluvia diaria en grilla (~5.5 km) desde 1981.
- **Para qué se usa aquí:** Línea base de lluvia.
- **Dónde conseguirlo:** https://www.chc.ucsb.edu/data/chirps
- **Estado de verificación:** conocimiento_general (confianza alta)
- **Parámetros de la app que lo citan:** `clima.escenarios[historico]` (referenciado); `vulnerabilidad.dimensiones[amenazas].indicadores[lluvia_extrema]` (supuesto)
- **Id en el sistema:** `chirps`

#### CMIP6 / escenarios SSP (IPCC AR6)

- **Qué es:** Proyecciones de modelos climáticos globales bajo trayectorias socioeconómicas compartidas (SSP1-2.6, SSP2-4.5, SSP3-7.0, SSP5-8.5).
- **Para qué se usa aquí:** Porcentajes de cambio de lluvia por escenario (hoy ilustrativos).
- **Dónde conseguirlo:** WorldClim, NASA NEX-GDDP-CMIP6, Atlas del IPCC.
- **Estado de verificación:** conocimiento_general (confianza alta)
- **Parámetros de la app que lo citan:** `clima.escenarios[ssp245_2050]` (supuesto); `clima.escenarios[ssp585_2050]` (supuesto)
- **Id en el sistema:** `cmip6`

#### INFORM Climate Change (JRC de la Comisión Europea y CMCC), octubre de 2022

- **Qué es:** Extensión del índice INFORM de riesgo que proyecta cómo cambia el riesgo de crisis humanitaria con el cambio climático, combinando trayectorias de concentración (RCP4.5 y RCP8.5) con trayectorias socioeconómicas (SSP) en los horizontes 2022, 2050 y 2080. Solo modifica la dimensión de peligro y exposición. Publicado bajo licencia CC BY 4.0 (doi:10.2760/383939, JRC130772).
- **Para qué se usa aquí:** Referencia conceptual de los escenarios de config/clima.yaml (histórico, SSP2-4.5 y SSP5-8.5 a 2050) y de la idea de «brecha de vulnerabilidad».
- **Dónde conseguirlo:** https://drmkc.jrc.ec.europa.eu/inform-index
- **Estado de verificación:** aportado_por_autora — leídas las páginas 1 a 5 del folleto y la hoja About del Excel global (versión del 13 de octubre de 2022, CC BY 4.0). VERIFICAR: el folleto habla de horizontes 2050 y 2080 y la matriz de Honduras de 2050 y 2090; y que la correspondencia con los escenarios del sistema (SSP2-4.5 y SSP5-8.5) sea exacta.

- **Id en el sistema:** `inform_cc_2022`

### Honduras / Internacional

#### INFORM — Índice de Gestión de Riesgos, modelo subnacional Honduras (2018)

- **Qué es:** Índice compuesto de riesgo por municipio (298) con tres dimensiones: amenaza y exposición, vulnerabilidad (socioeconómica y grupos vulnerables) y falta de capacidad de respuesta (institucional e infraestructura, que incluye acceso). Escala 0–10.
- **Para qué se usa aquí:** Referencia de estructura (dimensiones → categorías → indicadores), de normalización con mínimos/máximos y de la idea de separar amenaza de vulnerabilidad.
- **Dónde conseguirlo:** https://drmkc.jrc.ec.europa.eu/inform-index/INFORM-Subnational-Risk/Honduras
- **Estado de verificación:** encontrado_en_busqueda — estructura, cobertura y clases 2018 confirmadas en extractos; no se leyó el documento metodológico completo (pesos y fórmulas: VERIFICAR).
- **Parámetros de la app que lo citan:** `vulnerabilidad.normalizacion` (supuesto); `vulnerabilidad.agregacion` (supuesto); `vulnerabilidad.dimensiones[amenazas]` (supuesto)
- **Id en el sistema:** `inform_subnacional`

#### Índice de Pobreza Multidimensional (método Alkire-Foster; IPM-HN)

- **Qué es:** Mide privaciones simultáneas de los hogares en varias dimensiones (salud, educación, trabajo, vivienda). El IPM-HN es la versión nacional.
- **Para qué se usa aquí:** Referencia para la dimensión socioeconómica; si se obtiene por municipio puede sustituir a los indicadores sueltos.
- **Dónde conseguirlo:** MPPN (mppn.org), OPHI, PNUD Honduras.
- **Estado de verificación:** encontrado_en_busqueda — síntesis IPM-HN 2012–2016 localizada. Dato municipal no encontrado: VERIFICAR.
- **Parámetros de la app que lo citan:** `vulnerabilidad.dimensiones[socioeconomica]` (supuesto)
- **Id en el sistema:** `ipm_hn`

## Tabla de trazabilidad (regla → fuente)

Cada fila es un bloque de `config/`. Es la misma tabla que muestra la app en *Datos y normativas*.

| Parámetro (`archivo.ruta`) | Elemento | Estado | Fuente |
|---|---|---|---|
| `general.red` | red | decision_usuaria | — (sin fuente) |
| `general.impacto` | impacto | supuesto | — (sin fuente) |
| `general.velocidades_kmh` | velocidades_kmh | supuesto | — (sin fuente) |
| `condicion.categorias_meta` | categorias_meta | supuesto | — (sin fuente) |
| `condicion.factor_severidad` | factor_severidad | supuesto | — (sin fuente) |
| `condicion.pavimentada` | pavimentada | referenciado | ASTM D6433 — Standard Practice for Roads and Parking Lots Pavement Condition Index (PCI) Surveys |
| `condicion.no_pavimentada` | no_pavimentada | referenciado | TM 5-626 Unsurfaced Road Maintenance Management (US Army, 1995) — índice URCI |
| `condicion.sin_inspeccion` | sin_inspeccion | supuesto | — (sin fuente) |
| `tratamientos.tratamientos[pav_rutinario]` | Mantenimiento rutinario | supuesto | — (sin fuente) |
| `tratamientos.tratamientos[pav_sello_grietas]` | Sellado de grietas | supuesto | — (sin fuente) |
| `tratamientos.tratamientos[pav_bacheo]` | Bacheo | supuesto | — (sin fuente) |
| `tratamientos.tratamientos[pav_recapeo]` | Recapeo / sobrecarpeta asfáltica | supuesto | — (sin fuente) |
| `tratamientos.tratamientos[pav_rehabilitacion]` | Rehabilitación estructural | supuesto | — (sin fuente) |
| `tratamientos.tratamientos[pav_reconstruccion]` | Reconstrucción | supuesto | — (sin fuente) |
| `tratamientos.tratamientos[np_rutinario]` | Mantenimiento rutinario (chapeo, limpieza) | supuesto | — (sin fuente) |
| `tratamientos.tratamientos[np_reconformacion]` | Reconformación / perfilado con motoniveladora | supuesto | — (sin fuente) |
| `tratamientos.tratamientos[np_regravado]` | Regravado / balastado (material selecto) | supuesto | — (sin fuente) |
| `tratamientos.tratamientos[np_estabilizacion]` | Estabilización de la capa de rodadura | supuesto | — (sin fuente) |
| `tratamientos.tratamientos[np_mejoramiento]` | Mejoramiento integral (calzada + drenaje) | supuesto | — (sin fuente) |
| `tratamientos.tratamientos[cunetas]` | Construcción / reconformación de cunetas | supuesto | — (sin fuente) |
| `tratamientos.tratamientos[alcantarilla]` | Alcantarilla (tubería + cabezales) | supuesto | — (sin fuente) |
| `tratamientos.reglas_principales` | reglas_principales | supuesto | Manual Centroamericano de Mantenimiento de Carreteras (SIECA; ediciones 2000 y 2010; versión con enfoque de reducción de riesgo de desastres, adaptación al cambio climático y seguridad vial aprobada por COMITRAN en dic-2023) |
| `tratamientos.reglas_complementarias` | reglas_complementarias | supuesto | Manual de consideraciones técnicas hidrológicas e hidráulicas para la infraestructura vial en Centroamérica (SIECA) |
| `tratamientos.ancho_por_defecto_m` | ancho_por_defecto_m | supuesto | Manual Centroamericano de Normas para el Diseño Geométrico de Carreteras, con enfoque de gestión de riesgo y seguridad vial (SIECA, 3.ª ed., 2011) |
| `priorizacion.criterios[condicion]` | Necesidad por condición | supuesto | — (sin fuente) |
| `priorizacion.criterios[beneficiarios]` | Población beneficiada (directa + dependiente) | supuesto | Guía Metodológica General para la Formulación y Evaluación de Programas y Proyectos de Inversión Pública (SEFIN/DGIP, 2.ª ed., 2015) y Normas Técnicas de Inversión Pública (Acuerdo 345-2025) |
| `priorizacion.criterios[servicios]` | Acceso a escuelas y salud | supuesto | — (sin fuente) |
| `priorizacion.criterios[productivo]` | Área productiva servida | supuesto | — (sin fuente) |
| `priorizacion.criterios[conectividad]` | Conectividad (tramos que dependen de este) | supuesto | — (sin fuente) |
| `priorizacion.criterios[transito]` | Tránsito (TPDA) | supuesto | — (sin fuente) |
| `priorizacion.criterios[riesgo_climatico]` | Riesgo climático (escenario de referencia) | supuesto | Manual Centroamericano de Mantenimiento de Carreteras (SIECA; ediciones 2000 y 2010; versión con enfoque de reducción de riesgo de desastres, adaptación al cambio climático y seguridad vial aprobada por COMITRAN en dic-2023) |
| `priorizacion.modulacion_necesidad` | modulacion_necesidad | supuesto | — (sin fuente) |
| `priorizacion.presupuesto` | presupuesto | decision_usuaria | — (sin fuente) |
| `clima.escenarios[historico]` | Clima histórico (línea base) | referenciado | CHIRPS — Climate Hazards Group InfraRed Precipitation with Station data |
| `clima.escenarios[ssp245_2050]` | SSP2-4.5, hacia 2050 | supuesto | CMIP6 / escenarios SSP (IPCC AR6) |
| `clima.escenarios[ssp585_2050]` | SSP5-8.5, hacia 2050 | supuesto | CMIP6 / escenarios SSP (IPCC AR6) |
| `clima.subindicadores` | subindicadores | supuesto | Manual Centroamericano de Mantenimiento de Carreteras (SIECA; ediciones 2000 y 2010; versión con enfoque de reducción de riesgo de desastres, adaptación al cambio climático y seguridad vial aprobada por COMITRAN en dic-2023) |
| `clima.categorias_meta` | categorias_meta | supuesto | — (sin fuente) |
| `ambiente` | ambiente | supuesto | — (sin fuente) |
| `ambiente.reglas` | reglas | referenciado | Tabla de Categorización Ambiental (Acuerdo Ministerial 705-2021) |
| `ambiente.tramites` | tramites | referenciado | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `economia` | economia | supuesto | Guía Metodológica General para la Formulación y Evaluación de Programas y Proyectos de Inversión Pública (SEFIN/DGIP, 2.ª ed., 2015) y Normas Técnicas de Inversión Pública (Acuerdo 345-2025) |
| `economia.costo_operacion_vehicular_hnl_por_veh_km` | costo_operacion_vehicular_hnl_por_veh_km | supuesto | RED — Roads Economic Decision Model (Banco Mundial / SSATP, 2004) y HDM-4 |
| `economia.condicion_despues` | condicion_despues | supuesto | — (sin fuente) |
| `ciclo` | ciclo | referenciado | Guía Metodológica General para la Formulación y Evaluación de Programas y Proyectos de Inversión Pública (SEFIN/DGIP, 2.ª ed., 2015) y Normas Técnicas de Inversión Pública (Acuerdo 345-2025) |
| `ciclo.alertas` | alertas | supuesto | Guía del PMBOK (PMI) y enfoque de marco lógico |
| `vulnerabilidad.normalizacion` | normalizacion | supuesto | INFORM — Índice de Gestión de Riesgos, modelo subnacional Honduras (2018) |
| `vulnerabilidad.agregacion` | agregacion | supuesto | INFORM — Índice de Gestión de Riesgos, modelo subnacional Honduras (2018) |
| `vulnerabilidad.dimensiones[socioeconomica]` | Socioeconómica | supuesto | Índice de Pobreza Multidimensional (método Alkire-Foster; IPM-HN) |
| `vulnerabilidad.dimensiones[socioeconomica].indicadores[pobreza]` | Hogares con necesidades básicas insatisfechas (%) | supuesto | Método de Necesidades Básicas Insatisfechas (NBI) — INE Honduras, Censo 2013 |
| `vulnerabilidad.dimensiones[socioeconomica].indicadores[analfabetismo]` | Analfabetismo (%) | supuesto | Método de Necesidades Básicas Insatisfechas (NBI) — INE Honduras, Censo 2013 |
| `vulnerabilidad.dimensiones[socioeconomica].indicadores[ingreso]` | Ingreso per cápita mensual (HNL) | supuesto | EPHPM — Encuesta Permanente de Hogares de Propósitos Múltiples (INE) |
| `vulnerabilidad.dimensiones[socioeconomica].indicadores[desempleo]` | Desempleo / subempleo (%) | supuesto | EPHPM — Encuesta Permanente de Hogares de Propósitos Múltiples (INE) |
| `vulnerabilidad.dimensiones[aislamiento]` | Aislamiento / accesibilidad | supuesto | Índice de Acceso Rural (RAI) — indicador ODS 9.1.1 |
| `vulnerabilidad.dimensiones[aislamiento].indicadores[t_salud]` | Tiempo de viaje al centro de salud (min) | supuesto | — (sin fuente) |
| `vulnerabilidad.dimensiones[aislamiento].indicadores[t_escuela]` | Tiempo de viaje a educación media (min) | supuesto | — (sin fuente) |
| `vulnerabilidad.dimensiones[aislamiento].indicadores[t_cabecera]` | Tiempo de viaje a la cabecera / mercado (min) | supuesto | — (sin fuente) |
| `vulnerabilidad.dimensiones[aislamiento].indicadores[no_pav]` | Red vial no pavimentada (%) | supuesto | — (sin fuente) |
| `vulnerabilidad.dimensiones[aislamiento].indicadores[mal_estado]` | Red vial en mal o muy mal estado (%) | supuesto | — (sin fuente) |
| `vulnerabilidad.dimensiones[amenazas]` | Exposición a amenazas y clima | supuesto | INFORM — Índice de Gestión de Riesgos, modelo subnacional Honduras (2018) |
| `vulnerabilidad.dimensiones[amenazas].indicadores[deslizamiento]` | Superficie con amenaza de deslizamiento (%) | supuesto | Ley del Sistema Nacional de Gestión de Riesgos — SINAGER (Decreto 151-2009) y su reglamento (Acuerdo Ejecutivo 032-2010) |
| `vulnerabilidad.dimensiones[amenazas].indicadores[inundacion]` | Superficie con amenaza de inundación (%) | supuesto | Ley del Sistema Nacional de Gestión de Riesgos — SINAGER (Decreto 151-2009) y su reglamento (Acuerdo Ejecutivo 032-2010) |
| `vulnerabilidad.dimensiones[amenazas].indicadores[sequia]` | Índice de sequía (0–1) | supuesto | — (sin fuente) |
| `vulnerabilidad.dimensiones[amenazas].indicadores[lluvia_extrema]` | Lluvia máxima diaria (mm) | supuesto | CHIRPS — Climate Hazards Group InfraRed Precipitation with Station data |
| `vulnerabilidad.dimensiones[productiva]` | Dependencia productiva | supuesto | — (sin fuente) |
| `vulnerabilidad.dimensiones[productiva].indicadores[cafe]` | Superficie dedicada a café (%) | supuesto | — (sin fuente) |
| `vulnerabilidad.dimensiones[productiva].indicadores[empleo_agro]` | Población ocupada en agricultura (%) | supuesto | EPHPM — Encuesta Permanente de Hogares de Propósitos Múltiples (INE) |
| `vulnerabilidad.categorias_meta` | categorias_meta | supuesto | — (sin fuente) |
| `vulnerabilidad.sensibilidad` | sensibilidad | supuesto | — (sin fuente) |
| `vulnerabilidad.prioridad_vial` | prioridad_vial | supuesto | Guía Metodológica General para la Formulación y Evaluación de Programas y Proyectos de Inversión Pública (SEFIN/DGIP, 2.ª ed., 2015) y Normas Técnicas de Inversión Pública (Acuerdo 345-2025) |
| `vulnerabilidad.calidad_datos` | calidad_datos | supuesto | — (sin fuente) |
| `clasificacion_vial.rangos_tpd` | rangos_tpd | referenciado | Ley de Vías de Comunicación Terrestre (Decreto 173) |
| `clasificacion_vial.alias` | alias | supuesto | — (sin fuente) |
| `mantenimiento.presupuesto` | presupuesto | decision_usuaria | — (sin fuente) |
| `mantenimiento.sin_historial` | sin_historial | supuesto | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `mantenimiento.tratamientos[pav_rutinario]` | pav_rutinario | supuesto | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `mantenimiento.tratamientos[pav_sello_grietas]` | pav_sello_grietas | supuesto | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `mantenimiento.tratamientos[pav_bacheo]` | pav_bacheo | supuesto | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `mantenimiento.tratamientos[pav_recapeo]` | pav_recapeo | supuesto | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `mantenimiento.tratamientos[pav_rehabilitacion]` | pav_rehabilitacion | supuesto | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `mantenimiento.tratamientos[pav_reconstruccion]` | pav_reconstruccion | supuesto | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `mantenimiento.tratamientos[np_rutinario]` | np_rutinario | supuesto | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `mantenimiento.tratamientos[np_reconformacion]` | np_reconformacion | supuesto | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `mantenimiento.tratamientos[np_regravado]` | np_regravado | supuesto | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `mantenimiento.tratamientos[np_estabilizacion]` | np_estabilizacion | supuesto | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `mantenimiento.tratamientos[np_mejoramiento]` | np_mejoramiento | supuesto | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `criterios_normativos.perfil_activo` | Fuente normativa activa para los criterios de balasto y conformación | decision_usuaria | — (sin fuente) |
| `criterios_normativos.balasto.perfiles.sit_lpr_108_2022` | Balasto · SIT, pliego LPR-SIT-108-2022 (jul-2022) | referenciado | SIT — Especificaciones Especiales de Conservación de Carreteras no Pavimentadas (pliego LPR-SIT-108-2022, julio de 2022) |
| `criterios_normativos.balasto.perfiles.soptravi_tomo5_1996` | Balasto · Manual de Carreteras, Tomo 5 (SOPTRAVI, dic-1996), especificación «Balastado» | referenciado | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `criterios_normativos.balasto.perfiles.sieca_2023` | Balasto · SIECA, Manual Centroamericano de Mantenimiento, ed. 2023 (sección 203) | referenciado | Manual Centroamericano de Mantenimiento de Carreteras (SIECA; ediciones 2000 y 2010; versión con enfoque de reducción de riesgo de desastres, adaptación al cambio climático y seguridad vial aprobada por COMITRAN en dic-2023) |
| `criterios_normativos.conformacion.perfiles.sit_lpr_108_2022` | Conformación · SIT, pliego LPR-SIT-108-2022, «conformación de carretera balastada» | referenciado | SIT — Especificaciones Especiales de Conservación de Carreteras no Pavimentadas (pliego LPR-SIT-108-2022, julio de 2022) |
| `criterios_normativos.conformacion.perfiles.soptravi_tomo5_1996` | Conformación · Manual de Carreteras, Tomo 5 (dic-1996), «conformación de superficies no pavimentadas» | referenciado | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `criterios_normativos.conformacion.perfiles.sieca_2023` | Conformación · SIECA ed. 2023, sección 201 (conformación de carreteras de tierra) | referenciado | Manual Centroamericano de Mantenimiento de Carreteras (SIECA; ediciones 2000 y 2010; versión con enfoque de reducción de riesgo de desastres, adaptación al cambio climático y seguridad vial aprobada por COMITRAN en dic-2023) |
| `variables_proyecto` | variables_proyecto | supuesto | — (sin fuente) |
| `terreno.muestreo` | muestreo | supuesto | — (sin fuente) |
| `terreno.dem` | dem | supuesto | — (sin fuente) |
| `terreno.discrepancia` | discrepancia | supuesto | — (sin fuente) |
| `terreno.hidrologia` | hidrologia | supuesto | — (sin fuente) |
| `terreno.umbrales[emulsion_carrileras]` | Emulsión asfáltica y carrileras de concreto en caminos de tierra | referenciado | Manual Centroamericano de Mantenimiento de Carreteras (SIECA; ediciones 2000 y 2010; versión con enfoque de reducción de riesgo de desastres, adaptación al cambio climático y seguridad vial aprobada por COMITRAN en dic-2023) |
| `terreno.umbrales[acceso_vado]` | Pendiente de los accesos a un vado | referenciado | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `evidencia.extraccion` | extraccion | supuesto | — (sin fuente) |
| `evidencia.registro` | registro | supuesto | — (sin fuente) |
| `evidencia.inspeccion_asistida` | inspeccion_asistida | supuesto | — (sin fuente) |
| `servicios_zona.servicios[escuela]` | Escuelas | supuesto | — (sin fuente) |
| `servicios_zona.servicios[salud]` | Centros de salud (públicos) | supuesto | — (sin fuente) |
| `servicios_zona.servicios[clinica]` | Clínicas privadas | supuesto | — (sin fuente) |
| `servicios_zona.servicios[farmacia]` | Farmacias | supuesto | — (sin fuente) |
| `servicios_zona.servicios[mercado]` | Mercados | supuesto | — (sin fuente) |
| `servicios_zona.servicios[acopio]` | Centros de acopio de café | supuesto | — (sin fuente) |
| `servicios_zona.servicios[albergue]` | Albergues de emergencia | supuesto | — (sin fuente) |
| `secciones_tipicas.secciones[penetracion]` | Acceso o penetración (balastro o tierra) | referenciado | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `secciones_tipicas.secciones[vecinal]` | Vecinal (balastro) | referenciado | Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos |
| `secciones_tipicas.escenarios[penetracion_tierra]` | Acceso o penetración, de tierra | supuesto | — (sin fuente) |
| `secciones_tipicas.escenarios[penetracion_balasto]` | Acceso o penetración, con balasto | supuesto | — (sin fuente) |
| `secciones_tipicas.escenarios[vecinal_balasto]` | Vecinal, con balasto | supuesto | — (sin fuente) |
| `secciones_tipicas.supuestos.bombeo_pct` | bombeo_pct | supuesto | — (sin fuente) |
| `secciones_tipicas.supuestos.cuneta` | cuneta | supuesto | — (sin fuente) |
| `secciones_tipicas.supuestos.taludes` | taludes | supuesto | — (sin fuente) |
| `secciones_tipicas.supuestos.rasante` | rasante | supuesto | — (sin fuente) |
| `secciones_tipicas.supuestos.cuneta_por_lado` | cuneta_por_lado | supuesto | — (sin fuente) |
| `secciones_tipicas.supuestos.muestreo` | muestreo | supuesto | — (sin fuente) |
| `fuentes_ee.capas.worldcover_v200` | worldcover_v200 | supuesto | — (sin fuente) |
| `fuentes_ee.capas.hansen_perdida_forestal` | hansen_perdida_forestal | supuesto | — (sin fuente) |

## Cómo pasar un parámetro de «supuesto» a fundamentado

1. Conseguir y leer el documento (columna *Dónde conseguirlo*).
2. Editar el valor en `config/<archivo>.yaml`, poner `estado: referenciado`, `fuente: <id>` y en `nota` la página o tabla exacta.
3. `python scripts/render_docs.py` y `pytest` (hay un test que falla si una fuente citada no existe).
4. Si el valor viene de un taller o decisión institucional, dejar `estado: decision_usuaria` y anotar quién y cuándo.
