<!-- GENERADO por scripts/render_docs.py — no editar a mano; editar el YAML y regenerar -->


# 07 · Preguntas abiertas para revisión profesional

Todo lo que el sistema **supone** hoy, redactado como preguntas para que ingenieros viales, economistas, ambientalistas, hidrólogos y técnicos municipales lo revisen. Se genera desde los campos `estado` de `config/*.yaml`: si una pregunta se responde, se cambia el YAML y esta lista se acorta sola.

Hoy hay **123** bloques por validar: 4 `decision_usuaria`, 17 `referenciado`, 102 `supuesto`.

## Cómo usar esta lista

- Enviar a cada revisor solo su sección. Pedir: valor recomendado, **fuente** y rango razonable.
- Registrar la respuesta en la `nota` del YAML (quién, cuándo, documento) y cambiar `estado`.
- Lo que nadie pueda fundamentar se queda como `supuesto` y **visible** en la app: es preferible a aparentar certeza.

## Preguntas de fondo (no salen de un número)

1. ¿El **tramo de 500 m** es la unidad adecuada para la gestión municipal, o conviene 1 km / tramos homogéneos?
2. ¿El índice de condición simplificado es aceptable como primer paso, o debe implementarse PCI (ASTM D6433) y URCI completos desde el inicio?
3. ¿Debe la priorización **multiplicar** por la necesidad (como hoy) o usar suma ponderada pura? ¿Debe incluir la relación beneficio/costo como criterio?
4. ¿Quién debe fijar los pesos: un panel técnico (AHP), la corporación municipal, o ambos?
5. ¿La vulnerabilidad municipal debe agregarse con media ponderada o geométrica? ¿Qué pasa con municipios sin dato?
6. ¿Qué tasa social de descuento y qué horizonte exige hoy la DGIP/SEFIN?
7. ¿Qué categoría ambiental asigna la Tabla de Categorización vigente al mantenimiento, la rehabilitación y el mejoramiento de caminos?
8. ¿Cómo debe tratarse un tramo **sin inspección**: excluirlo, o darle una necesidad intermedia (como hoy)?

## Red, áreas de influencia y velocidades

_Archivo: `config/general.yaml`_

- [ ] **red** — ¿son correctos estos valores y supuestos para Honduras?  
  `general.red` · estado: **decision_usuaria** · sin fuente  
  _Nota actual: 500 m es un compromiso entre detalle y ruido. Inspección por video en Japón y el PCI (ASTM D6433) trabajan con unidades de muestra más cortas; redes rurales suelen gestionarse por tramos de 0.5 a 1 km. Cambiar aquí y volver a arrancar: los tramos se recalculan solos._
- [ ] **impacto** — ¿son correctos estos valores y supuestos para Honduras?  
  `general.impacto` · estado: **supuesto** · sin fuente  
  _Nota actual: 2 km ≈ 30 min a pie. El indicador ODS 9.1.1 (Índice de Acceso Rural) usa 2 km a un camino transitable todo el año; se adopta ese orden de magnitud. Ajustar según criterio del estudio._
- [ ] **velocidades_kmh** — ¿son correctos estos valores y supuestos para Honduras?  
  `general.velocidades_kmh` · estado: **supuesto** · sin fuente  
  _Nota actual: Velocidades de operación ilustrativas por superficie y condición. Reemplazar con mediciones GPS propias._

## Índice de condición

_Archivo: `config/condicion.yaml`_

- [ ] **categorias_meta** — ¿son correctos estos valores y supuestos para Honduras?  
  `condicion.categorias_meta` · estado: **supuesto** · sin fuente  
  _Nota actual: Cortes ilustrativos. El PCI usa una escala de 7 clases; la SIT puede tener su propia escala (VERIFICAR)._
- [ ] **factor_severidad** — ¿son correctos estos valores y supuestos para Honduras?  
  `condicion.factor_severidad` · estado: **supuesto** · sin fuente  
  _Nota actual: Ponderación lineal simple de la severidad._
- [ ] **pavimentada** — ¿son correctos estos valores y supuestos para Honduras?  
  `condicion.pavimentada` · estado: **referenciado** · referencia: ASTM D6433 — Standard Practice for Roads and Parking Lots Pavement Condition Index (PCI) Surveys  
  _Nota actual: La lista de daños sigue la lógica del PCI y las clases del dataset RDD2022 (D00, D10, D20, D40). Los pesos son supuestos de la maqueta, no valores de la norma._
- [ ] **no_pavimentada** — ¿son correctos estos valores y supuestos para Honduras?  
  `condicion.no_pavimentada` · estado: **referenciado** · referencia: TM 5-626 Unsurfaced Road Maintenance Management (US Army, 1995) — índice URCI  
  _Nota actual: La lista de deterioros sigue la del URCI (sección transversal, drenaje lateral, corrugaciones, polvo, baches, ahuellamiento, agregado suelto) más erosión/lavado, frecuente en caminos de montaña. Los pesos son supuestos de la maqueta._
- [ ] **sin_inspeccion** — ¿son correctos estos valores y supuestos para Honduras?  
  `condicion.sin_inspeccion` · estado: **supuesto** · sin fuente  
  _Nota actual: Un tramo sin dato no debe quedar ni primero ni último; se marca y se pide inspeccionarlo._

## Tratamientos, reglas y costos

_Archivo: `config/tratamientos.yaml`_

- [ ] ¿Cuál es un costo unitario realista para **Mantenimiento rutinario** en Honduras hoy? La maqueta usa L 60,000 por km (inventado). ¿Varía por región o por acceso a bancos de material?  
  `tratamientos.tratamientos[pav_rutinario]` · estado: **supuesto** · sin fuente
- [ ] ¿Cuál es un costo unitario realista para **Sellado de grietas** en Honduras hoy? La maqueta usa L 180,000 por km (inventado). ¿Varía por región o por acceso a bancos de material?  
  `tratamientos.tratamientos[pav_sello_grietas]` · estado: **supuesto** · sin fuente
- [ ] ¿Cuál es un costo unitario realista para **Bacheo** en Honduras hoy? La maqueta usa L 650 por m2 (inventado). ¿Varía por región o por acceso a bancos de material?  
  `tratamientos.tratamientos[pav_bacheo]` · estado: **supuesto** · sin fuente
- [ ] ¿Cuál es un costo unitario realista para **Recapeo / sobrecarpeta asfáltica** en Honduras hoy? La maqueta usa L 4,500,000 por km (inventado). ¿Varía por región o por acceso a bancos de material?  
  `tratamientos.tratamientos[pav_recapeo]` · estado: **supuesto** · sin fuente
- [ ] ¿Cuál es un costo unitario realista para **Rehabilitación estructural** en Honduras hoy? La maqueta usa L 9,000,000 por km (inventado). ¿Varía por región o por acceso a bancos de material?  
  `tratamientos.tratamientos[pav_rehabilitacion]` · estado: **supuesto** · sin fuente
- [ ] ¿Cuál es un costo unitario realista para **Reconstrucción** en Honduras hoy? La maqueta usa L 16,000,000 por km (inventado). ¿Varía por región o por acceso a bancos de material?  
  `tratamientos.tratamientos[pav_reconstruccion]` · estado: **supuesto** · sin fuente
- [ ] ¿Cuál es un costo unitario realista para **Mantenimiento rutinario (chapeo, limpieza)** en Honduras hoy? La maqueta usa L 25,000 por km (inventado). ¿Varía por región o por acceso a bancos de material?  
  `tratamientos.tratamientos[np_rutinario]` · estado: **supuesto** · sin fuente
- [ ] ¿Cuál es un costo unitario realista para **Reconformación / perfilado con motoniveladora** en Honduras hoy? La maqueta usa L 60,000 por km (inventado). ¿Varía por región o por acceso a bancos de material?  
  `tratamientos.tratamientos[np_reconformacion]` · estado: **supuesto** · sin fuente  
  _Nota actual: SIT (LPR-SIT-108-2022) lo llama «conformación de carretera balastada»: se paga por km terminado e incluye escarificar hasta 10 cm, compactar al 95 % (AASHTO T-99), bombeo de 3 a 5 % y reconformar las cunetas. Solo aplica si queda material selecto remanente. No usa «conformación I y II»._
- [ ] ¿Cuál es un costo unitario realista para **Regravado / balastado (material selecto)** en Honduras hoy? La maqueta usa L 550,000 por km (inventado). ¿Varía por región o por acceso a bancos de material?  
  `tratamientos.tratamientos[np_regravado]` · estado: **supuesto** · sin fuente  
  _Nota actual: SIT (LPR-SIT-108-2022): «material selecto balastado» se paga por m3 de capa terminada (15 cm; mínimo 10 cm compactados) más «acarreo de material selecto» por m3-km (factor de abundamiento máximo 1.35). Tramos de balasto menores de 500 m se pagan como «material selecto bacheo». El costo por km depende del ancho y de la distancia de acarreo. Referencia regional (SIECA 2023, sección 203): el balasto lleva LL de 35 como máximo, IP de 5 a 11 y menos de 18 % que pasa el tamiz N° 200; no coincide con la SIT 2022 (IP de 6 a 12 y 5 a 15 % de finos). Falta decidir cuál rige (docs/09, T16). El Tomo 5 (1996) pide IP de 6 a 9 y CBR mayor de 25: son tres criterios distintos (docs/08 §17)._
- [ ] ¿Cuál es un costo unitario realista para **Estabilización de la capa de rodadura** en Honduras hoy? La maqueta usa L 1,800,000 por km (inventado). ¿Varía por región o por acceso a bancos de material?  
  `tratamientos.tratamientos[np_estabilizacion]` · estado: **supuesto** · sin fuente
- [ ] ¿Cuál es un costo unitario realista para **Mejoramiento integral (calzada + drenaje)** en Honduras hoy? La maqueta usa L 3,500,000 por km (inventado). ¿Varía por región o por acceso a bancos de material?  
  `tratamientos.tratamientos[np_mejoramiento]` · estado: **supuesto** · sin fuente
- [ ] ¿Cuál es un costo unitario realista para **Construcción / reconformación de cunetas** en Honduras hoy? La maqueta usa L 250,000 por km (inventado). ¿Varía por región o por acceso a bancos de material?  
  `tratamientos.tratamientos[cunetas]` · estado: **supuesto** · sin fuente
- [ ] ¿Cuál es un costo unitario realista para **Alcantarilla (tubería + cabezales)** en Honduras hoy? La maqueta usa L 180,000 por unidad (inventado). ¿Varía por región o por acceso a bancos de material?  
  `tratamientos.tratamientos[alcantarilla]` · estado: **supuesto** · sin fuente
- [ ] **reglas_principales** — ¿son correctos estos valores y supuestos para Honduras?  
  `tratamientos.reglas_principales` · estado: **supuesto** · referencia: Manual Centroamericano de Mantenimiento de Carreteras (SIECA; ediciones 2000 y 2010; versión con enfoque de reducción de riesgo de desastres, adaptación al cambio climático y seguridad vial aprobada por COMITRAN en dic-2023)  
  _Nota actual: Lógica general de mantenimiento vial (rutinario → periódico → rehabilitación → reconstrucción) descrita en manuales de mantenimiento; los umbrales numéricos son supuestos de la maqueta. Validar con el Manual Centroamericano de Mantenimiento de Carreteras y el Manual de Carreteras de Honduras (Tomo 4)._
- [ ] **reglas_complementarias** — ¿son correctos estos valores y supuestos para Honduras?  
  `tratamientos.reglas_complementarias` · estado: **supuesto** · referencia: Manual de consideraciones técnicas hidrológicas e hidráulicas para la infraestructura vial en Centroamérica (SIECA)  
  _Nota actual: El drenaje es la causa principal de deterioro en caminos no pavimentados; umbrales supuestos._
- [ ] **ancho_por_defecto_m** — ¿son correctos estos valores y supuestos para Honduras?  
  `tratamientos.ancho_por_defecto_m` · estado: **supuesto** · referencia: Manual Centroamericano de Normas para el Diseño Geométrico de Carreteras, con enfoque de gestión de riesgo y seguridad vial (SIECA, 3.ª ed., 2011)  
  _Nota actual: Solo se usa si la red no trae el ancho. Tomar el ancho real del inventario vial. Referencia: el pliego LPR-SIT-108-2022 fija el ancho de la superficie de rodadura del balasto entre 4.00 y 7.00 m (y por sus cantidades parece usar 6 m: es una inferencia, VERIFICAR); el valor de 5.0 m sigue siendo un supuesto dentro de ese rango._

## Priorización de tramos

_Archivo: `config/priorizacion.yaml`_

- [ ] ¿Es razonable que **Necesidad por condición** pese 30 de 100 al priorizar tramos? ¿Falta o sobra este criterio?  
  `priorizacion.criterios[condicion]` · estado: **supuesto** · sin fuente  
  _Nota actual: Peor condición = mayor prioridad._
- [ ] ¿Es razonable que **Población beneficiada (directa + dependiente)** pese 20 de 100 al priorizar tramos? ¿Falta o sobra este criterio?  
  `priorizacion.criterios[beneficiarios]` · estado: **supuesto** · referencia: Guía Metodológica General para la Formulación y Evaluación de Programas y Proyectos de Inversión Pública (SEFIN/DGIP, 2.ª ed., 2015) y Normas Técnicas de Inversión Pública (Acuerdo 345-2025)  
  _Nota actual: La guía de inversión pública pide identificar beneficiarios; el peso es supuesto._
- [ ] ¿Es razonable que **Acceso a escuelas y salud** pese 12 de 100 al priorizar tramos? ¿Falta o sobra este criterio?  
  `priorizacion.criterios[servicios]` · estado: **supuesto** · sin fuente  
  _Nota actual: El factor 2 para salud es un supuesto._
- [ ] ¿Es razonable que **Área productiva servida** pese 12 de 100 al priorizar tramos? ¿Falta o sobra este criterio?  
  `priorizacion.criterios[productivo]` · estado: **supuesto** · sin fuente  
  _Nota actual: Hectáreas de cultivo dentro del área de influencia del tramo y de los tramos que dependen de él._
- [ ] ¿Es razonable que **Conectividad (tramos que dependen de este)** pese 8 de 100 al priorizar tramos? ¿Falta o sobra este criterio?  
  `priorizacion.criterios[conectividad]` · estado: **supuesto** · sin fuente  
  _Nota actual: Si este tramo se corta, cuántos tramos quedan aislados del origen._
- [ ] ¿Es razonable que **Tránsito (TPDA)** pese 8 de 100 al priorizar tramos? ¿Falta o sobra este criterio?  
  `priorizacion.criterios[transito]` · estado: **supuesto** · sin fuente  
  _Nota actual: Requiere conteos; en la maqueta es un valor inventado por carretera._
- [ ] ¿Es razonable que **Riesgo climático (escenario de referencia)** pese 10 de 100 al priorizar tramos? ¿Falta o sobra este criterio?  
  `priorizacion.criterios[riesgo_climatico]` · estado: **supuesto** · referencia: Manual Centroamericano de Mantenimiento de Carreteras (SIECA; ediciones 2000 y 2010; versión con enfoque de reducción de riesgo de desastres, adaptación al cambio climático y seguridad vial aprobada por COMITRAN en dic-2023)  
  _Nota actual: Mayor riesgo = mayor urgencia de obras de drenaje/protección._
- [ ] **modulacion_necesidad** — ¿son correctos estos valores y supuestos para Honduras?  
  `priorizacion.modulacion_necesidad` · estado: **supuesto** · sin fuente  
  _Nota actual: Decisión de diseño de la maqueta. Un tramo perfecto conserva el 30 % de su puntaje (mantenimiento preventivo)._
- [ ] **presupuesto** — ¿son correctos estos valores y supuestos para Honduras?  
  `priorizacion.presupuesto` · estado: **decision_usuaria** · sin fuente  
  _Nota actual: Monto de ejemplo. 'voraz_con_salto' aprovecha saldo; 'corte_estricto' se detiene en el primero que no cabe._

## Riesgo climático

_Archivo: `config/clima.yaml`_

- [ ] Para **Clima histórico (línea base)**: ¿qué cambio (%) de lluvia extrema y anual corresponde a la zona de estudio según CMIP6? La maqueta usa +0 % y +0 % (ilustrativos).  
  `clima.escenarios[historico]` · estado: **referenciado** · referencia: CHIRPS — Climate Hazards Group InfraRed Precipitation with Station data  
  _Nota actual: Línea base = estadísticas de lluvia observada (en la maqueta, inventadas)._
- [ ] Para **SSP2-4.5, hacia 2050**: ¿qué cambio (%) de lluvia extrema y anual corresponde a la zona de estudio según CMIP6? La maqueta usa +8 % y -5 % (ilustrativos).  
  `clima.escenarios[ssp245_2050]` · estado: **supuesto** · referencia: CMIP6 / escenarios SSP (IPCC AR6)  
  _Nota actual: Porcentajes ILUSTRATIVOS. La literatura para Centroamérica apunta a menos lluvia anual y eventos extremos más intensos, pero la magnitud varía por modelo y zona: sustituir por valores extraídos de CMIP6 (WorldClim / NEX-GDDP / Atlas del IPCC) para la zona de estudio._
- [ ] Para **SSP5-8.5, hacia 2050**: ¿qué cambio (%) de lluvia extrema y anual corresponde a la zona de estudio según CMIP6? La maqueta usa +15 % y -10 % (ilustrativos).  
  `clima.escenarios[ssp585_2050]` · estado: **supuesto** · referencia: CMIP6 / escenarios SSP (IPCC AR6)  
  _Nota actual: Porcentajes ILUSTRATIVOS (ver nota anterior)._
- [ ] **subindicadores** — ¿son correctos estos valores y supuestos para Honduras?  
  `clima.subindicadores` · estado: **supuesto** · referencia: Manual Centroamericano de Mantenimiento de Carreteras (SIECA; ediciones 2000 y 2010; versión con enfoque de reducción de riesgo de desastres, adaptación al cambio climático y seguridad vial aprobada por COMITRAN en dic-2023)  
  _Nota actual: Variables típicas de vulnerabilidad vial ante lluvia; escalas y pesos son supuestos._
- [ ] **categorias_meta** — ¿son correctos estos valores y supuestos para Honduras?  
  `clima.categorias_meta` · estado: **supuesto** · sin fuente  
  _Nota actual: Cortes ilustrativos._

## Tamizaje ambiental

_Archivo: `config/ambiente.yaml`_

- [ ] **ambiente** — ¿son correctos estos valores y supuestos para Honduras?  
  `ambiente` · estado: **supuesto** · sin fuente  
  _Nota actual: 50 m es un corredor de análisis, NO el derecho de vía legal (ver Ley de Vías de Comunicación Terrestre)._
- [ ] **reglas** — ¿son correctos estos valores y supuestos para Honduras?  
  `ambiente.reglas` · estado: **referenciado** · referencia: Tabla de Categorización Ambiental (Acuerdo Ministerial 705-2021)  
  _Nota actual: Las alertas siguen el principio general del SINEIA (más impacto/riesgo potencial = más requisitos) y de la Ley Forestal (zonas núcleo y de amortiguamiento). Los niveles de salida son de la maqueta, no categorías legales._
- [ ] ¿La ruta de trámite ambiental del Tomo 8 (mantenimiento vs. construcción/rehabilitación) sigue vigente con el SINEIA actual? ¿Qué actividades de camino no pavimentado (reconformación, regravado, estabilización) cuentan como mantenimiento?  
  `ambiente.tramites` · estado: **referenciado** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: La guía distingue proyectos de MANTENIMIENTO (obras menores y periódicas: limpieza de drenajes, reconformación de cunetas no revestidas, limpieza de servidumbre de vía) de proyectos de CONSTRUCCIÓN y REHABILITACIÓN. Es anterior al Reglamento SINEIA vigente y a la Tabla de Categorización actual: VERIFICAR vigencia de formularios, nombres de instituciones y criterios antes de usarla. No equivale a una categorización legal._

## Evaluación económica

_Archivo: `config/economia.yaml`_

- [ ] **economia** — ¿son correctos estos valores y supuestos para Honduras?  
  `economia` · estado: **supuesto** · referencia: Guía Metodológica General para la Formulación y Evaluación de Programas y Proyectos de Inversión Pública (SEFIN/DGIP, 2.ª ed., 2015) y Normas Técnicas de Inversión Pública (Acuerdo 345-2025)  
  _Nota actual: 12 % se usa en evaluaciones de proyectos en Honduras (p. ej. documentos del BID), pero la tasa social de descuento oficial debe tomarse de las Normas Técnicas de Inversión Pública / guía de SEFIN (VERIFICAR)._
- [ ] **costo_operacion_vehicular_hnl_por_veh_km** — ¿son correctos estos valores y supuestos para Honduras?  
  `economia.costo_operacion_vehicular_hnl_por_veh_km` · estado: **supuesto** · referencia: RED — Roads Economic Decision Model (Banco Mundial / SSATP, 2004) y HDM-4  
  _Nota actual: Valores ILUSTRATIVOS. Calcularlos con HDM-4/RED y la flota y precios de Honduras._
- [ ] **condicion_despues** — ¿son correctos estos valores y supuestos para Honduras?  
  `economia.condicion_despues` · estado: **supuesto** · sin fuente  
  _Nota actual: Simplificación; el mantenimiento rutinario apenas cambia la condición._

## Ciclo del proyecto

_Archivo: `config/ciclo.yaml`_

- [ ] **ciclo** — ¿son correctos estos valores y supuestos para Honduras?  
  `ciclo` · estado: **referenciado** · referencia: Guía Metodológica General para la Formulación y Evaluación de Programas y Proyectos de Inversión Pública (SEFIN/DGIP, 2.ª ed., 2015) y Normas Técnicas de Inversión Pública (Acuerdo 345-2025)  
  _Nota actual: Estructura inspirada en el ciclo de preinversión–inversión–operación del SNIPH (idea, perfil, prefactibilidad/ factibilidad) y en los grupos de procesos del PMBOK. Los nombres exactos de etapas y los requisitos que exige la DGIP deben tomarse de la Guía Metodológica General y de las Normas Técnicas de Inversión Pública (VERIFICAR)._
- [ ] **alertas** — ¿son correctos estos valores y supuestos para Honduras?  
  `ciclo.alertas` · estado: **supuesto** · referencia: Guía del PMBOK (PMI) y enfoque de marco lógico  
  _Nota actual: Umbrales de alerta ilustrativos; el valor ganado (CPI/SPI) se calcula según la práctica del PMBOK._

## Vulnerabilidad municipal

_Archivo: `config/vulnerabilidad.yaml`_

- [ ] **normalizacion** — ¿son correctos estos valores y supuestos para Honduras?  
  `vulnerabilidad.normalizacion` · estado: **supuesto** · referencia: INFORM — Índice de Gestión de Riesgos, modelo subnacional Honduras (2018)  
  _Nota actual: Recortar extremos evita que un solo municipio atípico aplaste a los demás. INFORM también fija mínimos y máximos por indicador; los percentiles 5–95 son un supuesto de la maqueta._
- [ ] **agregacion** — ¿son correctos estos valores y supuestos para Honduras?  
  `vulnerabilidad.agregacion` · estado: **supuesto** · referencia: INFORM — Índice de Gestión de Riesgos, modelo subnacional Honduras (2018)  
  _Nota actual: La media ponderada permite compensación entre dimensiones (mucha pobreza compensa poca amenaza). La geométrica castiga los desequilibrios: probar ambas es parte del análisis de sensibilidad. HALLAZGO EN LOS DATOS (matriz INFORM Honduras 2026, aportada por la autora): el riesgo INFORM de los 298 municipios coincide con la media GEOMÉTRICA SIN PESOS de sus tres dimensiones (peligro y exposición, vulnerabilidad, capacidad de respuesta): error medio 0,025 frente a 0,12 con media aritmética. Es decir, INFORM usa la geométrica con pesos iguales; este índice usa otra cosa por defecto (media ponderada con pesos propios). La elección sigue siendo un supuesto; ahora hay un motivo documentado para compararla._
- [ ] ¿La dimensión **Socioeconómica** debe pesar 35 de 100 en el índice de vulnerabilidad? ¿Sus indicadores son los correctos?  
  `vulnerabilidad.dimensiones[socioeconomica]` · estado: **supuesto** · referencia: Índice de Pobreza Multidimensional (método Alkire-Foster; IPM-HN)  
  _Nota actual: Peso supuesto. Si se consigue el IPM o el IDH municipal, pueden sustituir a los indicadores sueltos._
- [ ] ¿**Hogares con necesidades básicas insatisfechas (%)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (40 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[socioeconomica].indicadores[pobreza]` · estado: **supuesto** · referencia: Método de Necesidades Básicas Insatisfechas (NBI) — INE Honduras, Censo 2013
- [ ] ¿**Analfabetismo (%)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (20 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[socioeconomica].indicadores[analfabetismo]` · estado: **supuesto** · referencia: Método de Necesidades Básicas Insatisfechas (NBI) — INE Honduras, Censo 2013
- [ ] ¿**Ingreso per cápita mensual (HNL)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (25 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[socioeconomica].indicadores[ingreso]` · estado: **supuesto** · referencia: EPHPM — Encuesta Permanente de Hogares de Propósitos Múltiples (INE)
- [ ] ¿**Desempleo / subempleo (%)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (15 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[socioeconomica].indicadores[desempleo]` · estado: **supuesto** · referencia: EPHPM — Encuesta Permanente de Hogares de Propósitos Múltiples (INE)
- [ ] ¿La dimensión **Aislamiento / accesibilidad** debe pesar 30 de 100 en el índice de vulnerabilidad? ¿Sus indicadores son los correctos?  
  `vulnerabilidad.dimensiones[aislamiento]` · estado: **supuesto** · referencia: Índice de Acceso Rural (RAI) — indicador ODS 9.1.1  
  _Nota actual: Es la dimensión que una inversión vial SÍ puede cambiar; por eso también se usa como 'brecha de accesibilidad'._
- [ ] ¿**Tiempo de viaje al centro de salud (min)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (25 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[aislamiento].indicadores[t_salud]` · estado: **supuesto** · sin fuente
- [ ] ¿**Tiempo de viaje a educación media (min)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (20 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[aislamiento].indicadores[t_escuela]` · estado: **supuesto** · sin fuente
- [ ] ¿**Tiempo de viaje a la cabecera / mercado (min)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (20 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[aislamiento].indicadores[t_cabecera]` · estado: **supuesto** · sin fuente
- [ ] ¿**Red vial no pavimentada (%)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (15 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[aislamiento].indicadores[no_pav]` · estado: **supuesto** · sin fuente
- [ ] ¿**Red vial en mal o muy mal estado (%)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (20 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[aislamiento].indicadores[mal_estado]` · estado: **supuesto** · sin fuente
- [ ] ¿La dimensión **Exposición a amenazas y clima** debe pesar 25 de 100 en el índice de vulnerabilidad? ¿Sus indicadores son los correctos?  
  `vulnerabilidad.dimensiones[amenazas]` · estado: **supuesto** · referencia: INFORM — Índice de Gestión de Riesgos, modelo subnacional Honduras (2018)  
  _Nota actual: Peso supuesto. La lluvia extrema se ajusta con el escenario climático elegido (config/clima.yaml)._
- [ ] ¿**Superficie con amenaza de deslizamiento (%)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (30 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[amenazas].indicadores[deslizamiento]` · estado: **supuesto** · referencia: Ley del Sistema Nacional de Gestión de Riesgos — SINAGER (Decreto 151-2009) y su reglamento (Acuerdo Ejecutivo 032-2010)
- [ ] ¿**Superficie con amenaza de inundación (%)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (25 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[amenazas].indicadores[inundacion]` · estado: **supuesto** · referencia: Ley del Sistema Nacional de Gestión de Riesgos — SINAGER (Decreto 151-2009) y su reglamento (Acuerdo Ejecutivo 032-2010)
- [ ] ¿**Índice de sequía (0–1)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (20 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[amenazas].indicadores[sequia]` · estado: **supuesto** · sin fuente
- [ ] ¿**Lluvia máxima diaria (mm)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (25 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[amenazas].indicadores[lluvia_extrema]` · estado: **supuesto** · referencia: CHIRPS — Climate Hazards Group InfraRed Precipitation with Station data
- [ ] ¿La dimensión **Dependencia productiva** debe pesar 10 de 100 en el índice de vulnerabilidad? ¿Sus indicadores son los correctos?  
  `vulnerabilidad.dimensiones[productiva]` · estado: **supuesto** · sin fuente  
  _Nota actual: Opcional. Un municipio que vive de un solo cultivo que sale por un solo camino es más frágil._
- [ ] ¿**Superficie dedicada a café (%)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (60 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[productiva].indicadores[cafe]` · estado: **supuesto** · sin fuente
- [ ] ¿**Población ocupada en agricultura (%)** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso (40 dentro de su dimensión)?  
  `vulnerabilidad.dimensiones[productiva].indicadores[empleo_agro]` · estado: **supuesto** · referencia: EPHPM — Encuesta Permanente de Hogares de Propósitos Múltiples (INE)
- [ ] **categorias_meta** — ¿son correctos estos valores y supuestos para Honduras?  
  `vulnerabilidad.categorias_meta` · estado: **supuesto** · sin fuente  
  _Nota actual: Cortes ilustrativos. Como la normalización es relativa, las categorías comparan municipios entre sí, no contra un estándar._
- [ ] **sensibilidad** — ¿son correctos estos valores y supuestos para Honduras?  
  `vulnerabilidad.sensibilidad` · estado: **supuesto** · sin fuente  
  _Nota actual: ±50 % es una variación amplia a propósito. Se varían pesos de dimensiones y de indicadores a la vez._
- [ ] **prioridad_vial** — ¿son correctos estos valores y supuestos para Honduras?  
  `vulnerabilidad.prioridad_vial` · estado: **supuesto** · referencia: Guía Metodológica General para la Formulación y Evaluación de Programas y Proyectos de Inversión Pública (SEFIN/DGIP, 2.ª ed., 2015) y Normas Técnicas de Inversión Pública (Acuerdo 345-2025)  
  _Nota actual: Forma multiplicativa: un municipio muy vulnerable pero ya bien conectado, o donde cerrar la brecha es carísimo por persona, baja en prioridad vial (probablemente necesita otro tipo de inversión). Exponentes supuestos. El costo de la brecha sale de la red inventariada (km en mal estado × costo unitario)._
- [ ] **calidad_datos** — ¿son correctos estos valores y supuestos para Honduras?  
  `vulnerabilidad.calidad_datos` · estado: **supuesto** · sin fuente  
  _Nota actual: Supuesto de la maqueta. Un censo (cada ~10 años) y una encuesta anual no envejecen igual: quizá el umbral deba variar por indicador. La confianza de un municipio es el % de los indicadores configurados con dato y año reciente; un indicador sin dato o sin año conocido no suma. PENDIENTE: validar con la autora y con revisores._

## Clasificación de la red vial

_Archivo: `config/clasificacion_vial.yaml`_

- [ ] ¿Siguen vigentes los rangos de vehículos diarios por categoría vial del Decreto 173 / Tomo 3 (1996)? ¿Se aplican al TPDA actual o al proyectado a 10 años? ¿Cómo se trata el valor exacto en el límite entre dos categorías?  
  `clasificacion_vial.rangos_tpd` · estado: **referenciado** · referencia: Ley de Vías de Comunicación Terrestre (Decreto 173)  
  _Nota actual: Tomo 3, Cap. I, pp. 27-29. Convención de la maqueta: límite inferior incluido, superior excluido._
- [ ] **alias** — ¿son correctos estos valores y supuestos para Honduras?  
  `clasificacion_vial.alias` · estado: **supuesto** · sin fuente  
  _Nota actual: Nombres alternativos que podrían traer los shapefiles oficiales; ajustar según los datos reales._

## Mantenimiento (régimen y ciclos)

_Archivo: `config/mantenimiento.yaml`_

- [ ] **presupuesto** — ¿son correctos estos valores y supuestos para Honduras?  
  `mantenimiento.presupuesto` · estado: **decision_usuaria** · sin fuente  
  _Nota actual: Monto de ejemplo para el plan anual de conservación. Es independiente del presupuesto de inversión de priorizacion.yaml._
- [ ] **sin_historial** — ¿son correctos estos valores y supuestos para Honduras?  
  `mantenimiento.sin_historial` · estado: **supuesto** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: No hay historial de mantenimiento por tramo. Se asume que TODO tratamiento recomendado hoy está VENCIDO este año (mantenimiento diferido). Con historial real (fecha de la última intervención) se podría calcular cuándo toca cada tramo. PENDIENTE: dataset de historial de mantenimiento (docs/09, paso D4)._
- [ ] ¿Qué régimen (rutinario, periódico o capital) y qué ciclo corresponden a **pav_rutinario** en la práctica de la SIT y de las municipalidades? La maqueta usa cada 1 año(s) (valor de relleno). ¿Cuál es la vida útil real con lluvia y tránsito agrícola pesado?  
  `mantenimiento.tratamientos[pav_rutinario]` · estado: **supuesto** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: Régimen según Tomo 4 cap. II. Ciclo: relleno._
- [ ] ¿Qué régimen (rutinario, periódico o capital) y qué ciclo corresponden a **pav_sello_grietas** en la práctica de la SIT y de las municipalidades? La maqueta usa cada 2 año(s) (valor de relleno). ¿Cuál es la vida útil real con lluvia y tránsito agrícola pesado?  
  `mantenimiento.tratamientos[pav_sello_grietas]` · estado: **supuesto** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: El manual lista el sellado de fisuras y grietas entre las tareas de rutina. Ciclo: relleno. PENDIENTE: ciclo real._
- [ ] ¿Qué régimen (rutinario, periódico o capital) y qué ciclo corresponden a **pav_bacheo** en la práctica de la SIT y de las municipalidades? La maqueta usa cada 1 año(s) (valor de relleno). ¿Cuál es la vida útil real con lluvia y tránsito agrícola pesado?  
  `mantenimiento.tratamientos[pav_bacheo]` · estado: **supuesto** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: El manual lista el bacheo superficial y profundo entre las tareas de rutina. Ciclo: relleno._
- [ ] ¿Qué régimen (rutinario, periódico o capital) y qué ciclo corresponden a **pav_recapeo** en la práctica de la SIT y de las municipalidades? La maqueta usa cada 8 año(s) (valor de relleno). ¿Cuál es la vida útil real con lluvia y tránsito agrícola pesado?  
  `mantenimiento.tratamientos[pav_recapeo]` · estado: **supuesto** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: Riegos, sellos y tratamientos bituminosos son periódicos según el manual. Ciclo: relleno. PENDIENTE: ciclo real y si una sobrecarpeta se considera periódica o rehabilitación._
- [ ] ¿Qué régimen (rutinario, periódico o capital) y qué ciclo corresponden a **pav_rehabilitacion** en la práctica de la SIT y de las municipalidades? La maqueta lo trata como obra de capital, fuera de la conservación.  
  `mantenimiento.tratamientos[pav_rehabilitacion]` · estado: **supuesto** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: Obra de capital (Tomo 4 cap. II: rehabilitación)._
- [ ] ¿Qué régimen (rutinario, periódico o capital) y qué ciclo corresponden a **pav_reconstruccion** en la práctica de la SIT y de las municipalidades? La maqueta lo trata como obra de capital, fuera de la conservación.  
  `mantenimiento.tratamientos[pav_reconstruccion]` · estado: **supuesto** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: Obra de capital (Tomo 4 cap. II: reconstrucción)._
- [ ] ¿Qué régimen (rutinario, periódico o capital) y qué ciclo corresponden a **np_rutinario** en la práctica de la SIT y de las municipalidades? La maqueta usa cada 1 año(s) (valor de relleno). ¿Cuál es la vida útil real con lluvia y tránsito agrícola pesado?  
  `mantenimiento.tratamientos[np_rutinario]` · estado: **supuesto** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: Chapeo y limpieza de drenajes y servidumbre. Ciclo: relleno._
- [ ] ¿Qué régimen (rutinario, periódico o capital) y qué ciclo corresponden a **np_reconformacion** en la práctica de la SIT y de las municipalidades? La maqueta usa cada 1 año(s) (valor de relleno). ¿Cuál es la vida útil real con lluvia y tránsito agrícola pesado?  
  `mantenimiento.tratamientos[np_reconformacion]` · estado: **supuesto** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: El manual lista el 'perfilado o conformación de la superficie de rodamiento' entre las tareas de rutina, y 'escarificado, remoción y perfilado' entre las periódicas. PENDIENTE: definir qué incluyen conformación I y II y si cada una es rutinaria o periódica. SIECA (2010 y 2023) pone el «reperfilado en carreteras de tierra» entre las tareas rutinarias; el ciclo sigue siendo relleno. El Tomo 5 (1996) la llama «conformación de superficies no pavimentadas» (por km; escarificar 15 cm; bombeo de 3 a 6 %; 100 % del T-99) y no la clasifica por régimen (docs/08 §17)._
- [ ] ¿Qué régimen (rutinario, periódico o capital) y qué ciclo corresponden a **np_regravado** en la práctica de la SIT y de las municipalidades? La maqueta usa cada 4 año(s) (valor de relleno). ¿Cuál es la vida útil real con lluvia y tránsito agrícola pesado?  
  `mantenimiento.tratamientos[np_regravado]` · estado: **supuesto** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: El manual lista la 'reposición de material o balastado' entre las tareas de rutina; aquí se trata como periódica por su costo y frecuencia. DECISIÓN PENDIENTE de la ingeniera. Ciclo: relleno. CONTRASTE: SIECA (2010 y 2023) pone la «reposición de balasto en carreteras no pavimentadas» entre las obras PERIÓDICAS; las dos fuentes se contradicen y el estado sigue siendo supuesto. El «balastado» del Tomo 5 (por m3; IP de 6 a 9, CBR mayor de 25) tampoco trae régimen (docs/08 §17)._
- [ ] ¿Qué régimen (rutinario, periódico o capital) y qué ciclo corresponden a **np_estabilizacion** en la práctica de la SIT y de las municipalidades? La maqueta usa cada 8 año(s) (valor de relleno). ¿Cuál es la vida útil real con lluvia y tránsito agrícola pesado?  
  `mantenimiento.tratamientos[np_estabilizacion]` · estado: **supuesto** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: Tratada como periódica por ser mejora progresiva de la superficie (Tomo 4 cap. I). Podría considerarse rehabilitación. Ciclo: relleno. PENDIENTE: vida útil real._
- [ ] ¿Qué régimen (rutinario, periódico o capital) y qué ciclo corresponden a **np_mejoramiento** en la práctica de la SIT y de las municipalidades? La maqueta lo trata como obra de capital, fuera de la conservación.  
  `mantenimiento.tratamientos[np_mejoramiento]` · estado: **supuesto** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: El manual no considera el mejoramiento como conservación._

## Criterios que varían según la fuente (balasto y conformación)

_Archivo: `config/criterios_normativos.yaml`_

- [ ] Por ahora la app usa la fuente **sieca_2023** para el balasto y la conformación (decisión provisional de la ingeniera, no validada). ¿Es esa la especificación que aplica hoy la SIT a los caminos no pavimentados, o rige el pliego de 2022 o el Tomo 5 de 1996? Las otras fuentes se siguen mostrando como contraste.  
  `criterios_normativos.perfil_activo` · estado: **decision_usuaria** · sin fuente  
  _Nota actual: DECISIÓN PROVISIONAL DE LA INGENIERA (16-nov-2026, conversación de trabajo): «por ahora manejemos SIECA». Es una elección de trabajo, NO una validación: no se contrastó con la práctica de la SIT (docs/09, P6 y T16). Las otras fuentes (sit_lpr_108_2022, soptravi_tomo5_1996) se siguen mostrando como contraste. Para cambiarla, editar `valor`; para volver a no declarar ninguna ganadora, ponerlo en null._
- [ ] ¿Los valores de **Balasto · SIT, pliego LPR-SIT-108-2022 (jul-2022)** coinciden con el documento original y es esa la especificación vigente? Cuando las fuentes discrepan (índice de plasticidad, CBR, finos, densidad, bombeo), ¿cuál debe regir?  
  `criterios_normativos.balasto.perfiles.sit_lpr_108_2022` · estado: **referenciado** · referencia: SIT — Especificaciones Especiales de Conservación de Carreteras no Pavimentadas (pliego LPR-SIT-108-2022, julio de 2022)  
  _Nota actual: Especificación «material selecto balastado» (renglón 7), leída completa (docs/08, sección 10). El pliego admite hasta 2 puntos por encima en los límites marcados con asterisco si un tramo de prueba de unos 100 m demuestra que funciona: esa tolerancia NO se aplica aquí. No trae límite de desgaste de Los Ángeles (null)._
- [ ] ¿Los valores de **Balasto · Manual de Carreteras, Tomo 5 (SOPTRAVI, dic-1996), especificación «Balastado»** coinciden con el documento original y es esa la especificación vigente? Cuando las fuentes discrepan (índice de plasticidad, CBR, finos, densidad, bombeo), ¿cuál debe regir?  
  `criterios_normativos.balasto.perfiles.soptravi_tomo5_1996` · estado: **referenciado** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: Capítulo de especificaciones especiales de mantenimiento, págs. 48 y 49 (PDF 491 y 492); valores verificados en la imagen de la página (docs/08, sección 17). El capítulo se declara «una guía para la redacción definitiva» de los pliegos, no una norma que obligue por sí sola. Tamaño máximo 2" y peso unitario mayor de 1,200 kg/m3 no se evalúan._
- [ ] ¿Los valores de **Balasto · SIECA, Manual Centroamericano de Mantenimiento, ed. 2023 (sección 203)** coinciden con el documento original y es esa la especificación vigente? Cuando las fuentes discrepan (índice de plasticidad, CBR, finos, densidad, bombeo), ¿cuál debe regir?  
  `criterios_normativos.balasto.perfiles.sieca_2023` · estado: **referenciado** · referencia: Manual Centroamericano de Mantenimiento de Carreteras (SIECA; ediciones 2000 y 2010; versión con enfoque de reducción de riesgo de desastres, adaptación al cambio climático y seguridad vial aprobada por COMITRAN en dic-2023)  
  _Nota actual: Sección 203.02 y cuadro 203-1 (págs. 76 y 78 impresas), leídos en la imagen de la página y contrastados con la edición CEPAL (docs/08, secciones 12 y 13). Es un manual REGIONAL; la edición 2010 trae otros valores (docs/08, sección 14). No exige CBR ni desgaste (null). Peso unitario suelto de al menos 1,470 kg/m3 (T-19) y tamaño máximo de 2/3 del espesor no se evalúan._
- [ ] ¿Los valores de **Conformación · SIT, pliego LPR-SIT-108-2022, «conformación de carretera balastada»** coinciden con el documento original y es esa la especificación vigente? Cuando las fuentes discrepan (índice de plasticidad, CBR, finos, densidad, bombeo), ¿cuál debe regir?  
  `criterios_normativos.conformacion.perfiles.sit_lpr_108_2022` · estado: **referenciado** · referencia: SIT — Especificaciones Especiales de Conservación de Carreteras no Pavimentadas (pliego LPR-SIT-108-2022, julio de 2022)  
  _Nota actual: Renglón 6, por km terminado; solo aplica cuando queda material selecto remanente. Incluye reconformar las cunetas (docs/08, sección 10)._
- [ ] ¿Los valores de **Conformación · Manual de Carreteras, Tomo 5 (dic-1996), «conformación de superficies no pavimentadas»** coinciden con el documento original y es esa la especificación vigente? Cuando las fuentes discrepan (índice de plasticidad, CBR, finos, densidad, bombeo), ¿cuál debe regir?  
  `criterios_normativos.conformacion.perfiles.soptravi_tomo5_1996` · estado: **referenciado** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: Págs. 44 a 46 del capítulo de mantenimiento (docs/08, sección 17). En caminos revestidos con material selecto la escarificación se limita al espesor remanente de ese material. «Guía para la redacción» de pliegos, no norma que obligue por sí sola._
- [ ] ¿Los valores de **Conformación · SIECA ed. 2023, sección 201 (conformación de carreteras de tierra)** coinciden con el documento original y es esa la especificación vigente? Cuando las fuentes discrepan (índice de plasticidad, CBR, finos, densidad, bombeo), ¿cuál debe regir?  
  `criterios_normativos.conformacion.perfiles.sieca_2023` · estado: **referenciado** · referencia: Manual Centroamericano de Mantenimiento de Carreteras (SIECA; ediciones 2000 y 2010; versión con enfoque de reducción de riesgo de desastres, adaptación al cambio climático y seguridad vial aprobada por COMITRAN en dic-2023)  
  _Nota actual: Sección 201 (pág. 73 impresa). El texto dice «espesor mínimo de 15 cm» (no usa el verbo escarificar). La densidad es una RECOMENDACIÓN («se recomienda alcanzar»). Bombeo de 3 a 4 %, y hasta 5 % en casos especiales. La sección 202 (camino balastado) usa otros valores: bombeo de 2 a 4 % y 97 % del T-180 (docs/08, sección 12)._

## Variables de un punto de estudio (ficha de generalidades)

_Archivo: `config/variables_proyecto.yaml`_

- [ ] ¿Es correcta esta lista de variables por punto de estudio (identificación, localización, vía, terreno, clima y ambiente, beneficiarios, condición y gestión)? ¿Cuáles deben ser obligatorias, cuáles faltan y cuáles sobran? ¿Qué variables debe llenar una persona y cuáles deben salir solas de la geometría o del video?  
  `variables_proyecto` · estado: **supuesto** · sin fuente  
  _Nota actual: Lista propuesta de variables por punto de estudio (16-nov-2026). Falta validarla con quien gestiona proyectos viales: cuáles son obligatorias, cuáles faltan y cuáles sobran._

## Perfil del terreno (muestreo del DEM y umbrales de pendiente)

_Archivo: `config/terreno.yaml`_

- [ ] El perfil del terreno se muestrea cada 25 m, se suaviza con una ventana de 100 m y se ignoran variaciones menores de 3 m al sumar el desnivel (valores de trabajo). ¿Son adecuados para el DEM que se va a usar (resolución y error vertical) y para caminos rurales angostos?  
  `terreno.muestreo` · estado: **supuesto** · sin fuente  
  _Nota actual: Valores de trabajo, NO tomados de ningún documento: se muestrea cada 25 m, se suaviza con una ventana de 100 m para quitar el ruido del DEM y se ignoran variaciones de menos de 3 m al sumar el desnivel. Hay que ajustarlos a la resolución del DEM real que se use (con un DEM de 30 m, una ventana de 100 a 150 m es razonable)._
- [ ] **dem** — ¿son correctos estos valores y supuestos para Honduras?  
  `terreno.dem` · estado: **supuesto** · sin fuente  
  _Nota actual: Qué DEM se lee, en orden: `gem15_dtm` = real/dem_gem15/dem_dtm.tif (GEM-15 v1.1, terreno, 15 m, EXPERIMENTAL; lo escribe `scripts/adquirir.py --solo gem15_dem`) y `dem` = el primer GeoTIFF de real/dem/ (Copernicus GLO-30, superficie con copas de árboles, 30 m). Se usa el primero que exista, ENTERO: no se mezclan los dos dentro de un perfil ni se rellena un hueco de uno con el otro (donde el DEM no tiene dato queda «sin dato»). Quitar `gem15_dtm` de la lista devuelve la app a GLO-30. Si no hay ninguno se usa el DEM sintético de la maqueta. Licencia y datum de GEM-15 siguen en VERIFICAR (ver su FUENTE.json). Origen del orden: la autora pidió el 17-dic-2026 usar el DTM para alturas y secciones, tras validarlo contra ICESat-2 ATL08 en Lepaterique (sesgo +0,4 m y error medio 2,3 m, frente a +3,9 m y 5,4 m de GLO-30; 5 813 segmentos con filtros supuestos). Aplicarlo también a la pendiente es criterio mío: la pendiente casi no cambia entre los dos modelos (mediana 1,0 pp por tramo) y el DTM la acierta algo mejor (acuerdo con ICESat-2 en el umbral de 10 %: 91,4 % frente a 88,2 %)._
- [ ] **discrepancia** — ¿son correctos estos valores y supuestos para Honduras?  
  `terreno.discrepancia` · estado: **supuesto** · sin fuente  
  _Nota actual: Cuánto pueden diferir en pendiente los dos modelos de elevación (GEM-15 DTM y Copernicus GLO-30) antes de marcar un tramo «revisar en campo». Valores de trabajo, NO tomados de ningún documento: la pendiente se mide entre puntos separados `ventana_m` (90 m, la escala con que se validó contra ICESat-2) sobre el eje del tramo, muestreado cada `paso_m`; la discrepancia del tramo es la media de |pendiente DTM − pendiente GLO-30| en sus ventanas, en puntos porcentuales (pp). Pasa `tolerancia_pp` (3 pp) → «revisar en campo». Un tramo más corto que la ventana se mide de punta a punta; y uno más corto que `largo_minimo_m` (50 m, unos 3 píxeles de 15 m) se mide pero NO se marca: sale «tramo muy corto», porque con tan pocos píxeles la diferencia es ruido del modelo y no una pendiente distinta. La marca NO dice cuál modelo acierta: dice que los dos no coinciden y que la verdad la da una nivelación o el GPS en el sitio. No hay verdad de campo: la tolerancia hay que ajustarla con las primeras mediciones. Lo calcula app/terrain/discrepancia.py (API /api/terreno/discrepancia)._
- [ ] **hidrologia** — ¿son correctos estos valores y supuestos para Honduras?  
  `terreno.hidrologia` · estado: **supuesto** · sin fuente  
  _Nota actual: Valor de trabajo, NO tomado de ningún documento: una celda se considera cauce si recibe agua de 0,1 km² (10 ha) o más. Con un DEM de 30 m, umbrales de 0,1 a 1 km² son los usuales para empezar el cauce; uno menor llena el mapa de cauces falsos y uno mayor deja fuera quebradas pequeñas como las que cruzan un camino rural. Hay que ajustarlo comparando con los cauces mapeados en campo. Lo usa app/terrain/hidrologia.py (área aportante y altura sobre el drenaje, HAND)._
- [ ] ¿Es correcto usar una pendiente de 10 % como referencia para «Emulsión asfáltica y carrileras de concreto en caminos de tierra»? Se tomó del manual citado; ¿es lo que aplica la práctica de la SIT en caminos no pavimentados? Se muestra solo como referencia: no decide por sí sola un tratamiento.  
  `terreno.umbrales[emulsion_carrileras]` · estado: **referenciado** · referencia: Manual Centroamericano de Mantenimiento de Carreteras (SIECA; ediciones 2000 y 2010; versión con enfoque de reducción de riesgo de desastres, adaptación al cambio climático y seguridad vial aprobada por COMITRAN en dic-2023)  
  _Nota actual: Es el umbral que usa el manual regional para pasar de la conformación común a emulsión o a carrileras de concreto. La edición de 2010 no se leyó para este punto._
- [ ] ¿Es correcto usar una pendiente de 12 % como referencia para «Pendiente de los accesos a un vado»? Se tomó del manual citado; ¿es lo que aplica la práctica de la SIT en caminos no pavimentados? Se muestra solo como referencia: no decide por sí sola un tratamiento.  
  `terreno.umbrales[acceso_vado]` · estado: **referenciado** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: Aplica a los accesos de un cruce de bajo calado, no a todo el camino. Se incluye como referencia para detectar tramos muy empinados._

## Evidencia en video (registro y extracción de fotogramas)

_Archivo: `config/evidencia.yaml`_

- [ ] Se extrae un fotograma cada 10 m de recorrido y se asigna a un tramo solo si cae a menos de 30 m del eje (valores de trabajo). ¿Qué separación entre fotogramas y qué tolerancia son razonables con GPS de celular (5 a 10 m de error) y para detectar baches, ahuellamiento y erosión?  
  `evidencia.extraccion` · estado: **supuesto** · sin fuente  
  _Nota actual: Valores de trabajo, NO tomados de ningún documento: un fotograma cada 10 m de recorrido, y un fotograma se asigna a un tramo solo si cae a menos de 30 m del eje (más lejos queda «sin tramo»). Hay que ajustarlos con un recorrido real. Con GPS de celular (5 a 10 m de error) un fotograma de borde de tramo puede asignarse al vecino._
- [ ] ¿Qué datos de procedencia debe exigir el registro de un video (quién lo grabó, fecha, condiciones, consentimiento si es de otra persona)? Se avisa si la traza queda a más de 500 m del proyecto. ¿Es razonable ese límite?  
  `evidencia.registro` · estado: **supuesto** · sin fuente  
  _Nota actual: Un video de otra persona exige que se registre su consentimiento. Todo video entra marcado «sin difuminar» (rostros y placas visibles) y no se comparte ni se exporta hasta que exista un paso de difuminado (docs/09, T7). La distancia máxima entre la traza del video y el proyecto (500 m) es un valor de trabajo para avisar de un video que no es de este lugar._
- [ ] Un tramo recibe inspección por fotogramas solo si una persona revisó al menos 5 de sus fotogramas; la extensión de cada daño se estima como el % de fotogramas revisados donde se marcó y la severidad del tramo es la «maxima» marcada. ¿Son razonables el mínimo, ese proxy de extensión y esa regla de severidad frente a una inspección de campo?  
  `evidencia.inspeccion_asistida` · estado: **supuesto** · sin fuente  
  _Nota actual: Valores de trabajo, NO tomados de ningún documento. Un tramo solo recibe inspección si una persona revisó al menos 5 de sus fotogramas (con menos, se informa como pendiente y no se inventa un índice). La extensión de cada daño se estima como el porcentaje de fotogramas REVISADOS del tramo donde se marcó (como hace ml/aggregate.py con las detecciones del modelo): es un proxy, no una medición en metros. La severidad del tramo es la MÁS ALTA marcada en sus fotogramas («maxima», conservador; la otra opción es «mediana»). Los tipos de daño y sus severidades salen de ml/classes.yaml, cuyos rangos son orientativos y hay que confirmarlos contra el manual antes de usarlos en campo._

## Análisis de la zona (servicios y tiempos máximos por la red)

_Archivo: `config/servicios_zona.yaml`_

- [ ] ¿Es razonable que **Escuelas** quede a no más de 10 minutos por la red desde cada comunidad? El valor es de maqueta, sin referencia: ¿qué tiempo máximo aplica SEDUC, SESAL, la municipalidad o la propia comunidad para este servicio en caminos rurales, y debe medirse en condiciones normales o con lluvia?  
  `servicios_zona.servicios[escuela]` · estado: **supuesto** · sin fuente  
  _Nota actual: Valor de maqueta, sin referencia. Los niños suelen ir a pie: la red solo mide el tramo que se recorre por el camino. Validar con SEDUC y con la comunidad._
- [ ] ¿Es razonable que **Centros de salud (públicos)** quede a no más de 15 minutos por la red desde cada comunidad? El valor es de maqueta, sin referencia: ¿qué tiempo máximo aplica SEDUC, SESAL, la municipalidad o la propia comunidad para este servicio en caminos rurales, y debe medirse en condiciones normales o con lluvia?  
  `servicios_zona.servicios[salud]` · estado: **supuesto** · sin fuente  
  _Nota actual: Valor de maqueta, sin referencia. Para una emergencia obstétrica o un accidente el tiempo razonable puede ser menor; fijarlo con SESAL._
- [ ] ¿Es razonable que **Clínicas privadas** quede a no más de 20 minutos por la red desde cada comunidad? El valor es de maqueta, sin referencia: ¿qué tiempo máximo aplica SEDUC, SESAL, la municipalidad o la propia comunidad para este servicio en caminos rurales, y debe medirse en condiciones normales o con lluvia?  
  `servicios_zona.servicios[clinica]` · estado: **supuesto** · sin fuente  
  _Nota actual: Valor de maqueta, sin referencia. Es un servicio complementario al público; no sustituye la cobertura de salud._
- [ ] ¿Es razonable que **Farmacias** quede a no más de 10 minutos por la red desde cada comunidad? El valor es de maqueta, sin referencia: ¿qué tiempo máximo aplica SEDUC, SESAL, la municipalidad o la propia comunidad para este servicio en caminos rurales, y debe medirse en condiciones normales o con lluvia?  
  `servicios_zona.servicios[farmacia]` · estado: **supuesto** · sin fuente  
  _Nota actual: Valor de maqueta, sin referencia._
- [ ] ¿Es razonable que **Mercados** quede a no más de 20 minutos por la red desde cada comunidad? El valor es de maqueta, sin referencia: ¿qué tiempo máximo aplica SEDUC, SESAL, la municipalidad o la propia comunidad para este servicio en caminos rurales, y debe medirse en condiciones normales o con lluvia?  
  `servicios_zona.servicios[mercado]` · estado: **supuesto** · sin fuente  
  _Nota actual: Valor de maqueta, sin referencia: se va menos veces que a la escuela o a la farmacia, por eso el umbral es mayor._
- [ ] ¿Es razonable que **Centros de acopio de café** quede a no más de 15 minutos por la red desde cada comunidad? El valor es de maqueta, sin referencia: ¿qué tiempo máximo aplica SEDUC, SESAL, la municipalidad o la propia comunidad para este servicio en caminos rurales, y debe medirse en condiciones normales o con lluvia?  
  `servicios_zona.servicios[acopio]` · estado: **supuesto** · sin fuente  
  _Nota actual: Valor de maqueta, sin referencia. El café recién cortado (cereza) tolera menos tiempo que el café seco; definirlo con quien conoce la cosecha._
- [ ] ¿Es razonable que **Albergues de emergencia** quede a no más de 15 minutos por la red desde cada comunidad? El valor es de maqueta, sin referencia: ¿qué tiempo máximo aplica SEDUC, SESAL, la municipalidad o la propia comunidad para este servicio en caminos rurales, y debe medirse en condiciones normales o con lluvia?  
  `servicios_zona.servicios[albergue]` · estado: **supuesto** · sin fuente  
  _Nota actual: Valor de maqueta, sin referencia. En una emergencia (deslizamiento, inundación) la ruta puede estar cortada: el tiempo calculado es en condiciones normales._

## Secciones típicas del camino sobre el terreno (medidas del Manual y supuestos de cuneta y taludes)

_Archivo: `config/secciones_tipicas.yaml`_

- [ ] **Acceso o penetración (balastro o tierra)** — ¿son correctos estos valores y supuestos para Honduras?  
  `secciones_tipicas.secciones[penetracion]` · estado: **referenciado** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: Qué mide exactamente el «2.00» de la cuneta (ancho total o de fondo) POR CONFIRMAR en la imagen; aquí se toma como ancho total de la franja de cuneta. Manual de 1996: confirmar vigencia._
- [ ] **Vecinal (balastro)** — ¿son correctos estos valores y supuestos para Honduras?  
  `secciones_tipicas.secciones[vecinal]` · estado: **referenciado** · referencia: Manual de Carreteras de Honduras (SOPTRAVI, diciembre 1996), 8 tomos  
  _Nota actual: Misma observación sobre el «2.00» de la cuneta. El Manual (Tomo 3, pág. PDF 46) clasifica como vecinal a los caminos de 150 a 1,000 vehículos por día; sin conteo de tránsito, qué sección corresponde a cada tramo es decisión de la ingeniera._
- [ ] **Acceso o penetración, de tierra** — ¿son correctos estos valores y supuestos para Honduras?  
  `secciones_tipicas.escenarios[penetracion_tierra]` · estado: **supuesto** · sin fuente  
  _Nota actual: Combinación elegida para comparar; el Manual admite «balastro o tierra» en esta sección._
- [ ] **Acceso o penetración, con balasto** — ¿son correctos estos valores y supuestos para Honduras?  
  `secciones_tipicas.escenarios[penetracion_balasto]` · estado: **supuesto** · sin fuente  
  _Nota actual: Capa de balasto de 15 cm: es el espesor con que la SIT paga el «material selecto balastado» (mínimo 10 cm compactados), según las notas de config/tratamientos.yaml (np_regravado). No viene de este manual._
- [ ] **Vecinal, con balasto** — ¿son correctos estos valores y supuestos para Honduras?  
  `secciones_tipicas.escenarios[vecinal_balasto]` · estado: **supuesto** · sin fuente  
  _Nota actual: Misma capa de 15 cm sobre la sección vecinal, más ancha._
- [ ] **bombeo_pct** — ¿son correctos estos valores y supuestos para Honduras?  
  `secciones_tipicas.supuestos.bombeo_pct` · estado: **supuesto** · sin fuente  
  _Nota actual: Dentro del rango de 4 a 5 % que da el gráfico 3-I-11 para estos carriles; el valor exacto es una elección. La SIT habla de bombeo de 3 a 5 % en la conformación (config/tratamientos.yaml)._
- [ ] **cuneta** — ¿son correctos estos valores y supuestos para Honduras?  
  `secciones_tipicas.supuestos.cuneta` · estado: **supuesto** · sin fuente  
  _Nota actual: Forma tomada de la lámina de cuneta del Tomo 7 (hoja 13/62, pág. PDF 17): profundidad de 30 a 50 cm, lado de la vía a 3 horizontal : 1 vertical, lado del corte a 1 : 2. Esa lámina es de cuneta REVESTIDA; aquí se usa solo como referencia de forma para una cuneta de tierra. La profundidad de 0.40 m es una elección dentro del rango. El Manual pide (Tomo 3, pág. 88) que las paredes no pasen de 1:4._
- [ ] **taludes** — ¿son correctos estos valores y supuestos para Honduras?  
  `secciones_tipicas.supuestos.taludes` · estado: **supuesto** · sin fuente  
  _Nota actual: Horizontal por vertical. El corte a 0.5:1 (1:2) repite el lado del corte de la cuneta del Tomo 7; el relleno a 1.5:1 es un valor de uso común. Los gráficos del Manual (Tomo 3, págs. PDF 47–48) dicen que los taludes de corte y relleno deben confirmarse con estudio de suelos, geológico y respuesta ambiental: ESTOS NO SON ESE ESTUDIO. Un talud de corte en suelo blando o roca fracturada es otro._
- [ ] **rasante** — ¿son correctos estos valores y supuestos para Honduras?  
  `secciones_tipicas.supuestos.rasante` · estado: **supuesto** · sin fuente  
  _Nota actual: La superficie terminada se pone a la altura del terreno en el eje de cada estación (movimiento de tierra mínimo en la sección). La rasante real la fija el diseño longitudinal, con la pendiente del camino y el drenaje, que aquí no se modelan._
- [ ] **cuneta_por_lado** — ¿son correctos estos valores y supuestos para Honduras?  
  `secciones_tipicas.supuestos.cuneta_por_lado` · estado: **supuesto** · sin fuente  
  _Nota actual: La cuneta se pone en el lado donde el camino queda en corte (el terreno queda más alto que el borde del hombro); en el lado en relleno no hay cuneta._
- [ ] **muestreo** — ¿son correctos estos valores y supuestos para Honduras?  
  `secciones_tipicas.supuestos.muestreo` · estado: **supuesto** · sin fuente  
  _Nota actual: Se toma el perfil del terreno 25 m a cada lado del eje, cada 2.5 m, y una estación cada 50 m a lo largo del tramo para estimar el volumen. Con un DEM de 31 m son pocos puntos independientes: el resultado es indicativo._

## Capas de Earth Engine (cobertura del suelo y pérdida de bosque)

_Archivo: `config/fuentes_ee.yaml`_

- [ ] Para la capa de Earth Engine **worldcover_v200** (`ESA/WorldCover/v200`): ¿es la fuente adecuada para caminos rurales de Honduras, sigue vigente esa versión y qué licencia y atribución exige para publicar un derivado? Verificar contra el catálogo de Earth Engine antes de pasar de `supuesto`.  
  `fuentes_ee.capas.worldcover_v200` · estado: **supuesto** · sin fuente  
  _Nota actual: El ID y la banda se confirmaron contra el catálogo de Earth Engine el 18-dic-2026. Es una clasificación de 2021 a 10 m: una sola fecha, sin cambio en el tiempo. Tiende a subestimar el cultivo de pequeños productores (parcelas menores que el píxel o bajo copa), así que «cultivo» y «pastizal» se leen con cautela. Licencia y atribución exactas: VERIFICAR contra el catálogo antes de publicar nada._
- [ ] Para la capa de Earth Engine **hansen_perdida_forestal** (`UMD/hansen/global_forest_change_2025_v1_13`): ¿es la fuente adecuada para caminos rurales de Honduras, sigue vigente esa versión y qué licencia y atribución exige para publicar un derivado? Verificar contra el catálogo de Earth Engine antes de pasar de `supuesto`.  
  `fuentes_ee.capas.hansen_perdida_forestal` · estado: **supuesto** · sin fuente  
  _Nota actual: Es la versión vigente (la 2024_v1_12 aparece deprecada en el catálogo). `lossyear` va de 1 a 25 (2001–2025) y 0 = sin pérdida. La pérdida es de COBERTURA ARBÓREA en general (tala, incendio, plaga, cultivo, derrumbe): el dato no dice la causa. Un pico en un año es un hecho a explicar con trabajo de campo, no una conclusión. Licencia y atribución exactas: VERIFICAR contra el catálogo antes de publicar nada._
