# 15 · Dossier de revisión metodológica

> **Para quién:** colegas con experiencia en mantenimiento vial, gestión municipal, hidrología, GIS o economía del transporte que aceptaron revisar la metodología.
> **Tiempo estimado:** 25 a 40 minutos. Puede responderse por secciones: no hace falta leerlo todo.
> **Qué se pide:** en cada tabla hay una columna **«¿Qué opinas?»**. Basta con marcar ✔ razonable · ✎ ajustar (y a qué valor y con qué fuente) · ✘ quitar · ? no sé.
> **Fecha de los valores:** copiados de `config/*.yaml` el 1-dic-2026. La versión viva y su historial están en el repositorio; este documento puede quedar atrás de él.

## 0. Qué es y qué no es

**Es** una herramienta de apoyo a la decisión para **priorizar y planificar el mantenimiento de caminos rurales no pavimentados en Honduras**. Parte de la **condición observada de cada tramo de 500 m**
(video y GPS, revisados por una persona) y la combina con a quién sirve el camino, el relieve y la lluvia.

**No es** un diseño ni un presupuesto de obra, no sustituye al ingeniero responsable, no categoriza trámites ambientales ni clasifica legalmente un camino, y **no predice todavía** cuánto dura una solución
(el motor de escenarios aún no existe).

**Estado de los números:** el sistema corre hoy con datos ficticios. De sus **107 bloques de parámetros** (`docs/07`), **4 son decisiones de la autora, 15 están referenciados a una fuente, 88 son supuestos y 0 están verificados.**
Eso es lo que se quiere cambiar con esta revisión.

```
inspección (video + GPS, revisión visual)  →  índice de condición del tramo (0–100)
   →  tratamiento por reglas  →  costo  →  régimen y ciclo de mantenimiento
   →  prioridad multicriterio (condición + a quién sirve + riesgo)  →  escenarios «hoy vs. con tratamiento»
```

---

## 1. Índice de condición del tramo (no pavimentado)

**Fórmula (propia, simplificada):** deducción de cada daño = peso × factor de severidad × extensión (% del tramo afectado); **índice = máx(0, 100 − Σ deducciones)**.
**No es el URCI ni el PCI**: solo toma su lógica general (tipo de daño + severidad + extensión). La lista de daños sigue la del URCI (USACE TM 5-626); **los pesos son supuestos**.

| Daño | Peso | ¿Qué opinas? |
|---|---|---|
| Erosión / lavado de la calzada (cárcavas) | 0,90 | |
| Baches | 0,80 | |
| Ahuellamiento / roderas | 0,70 | |
| Drenaje lateral deficiente (cunetas) | 0,70 | |
| Pérdida de bombeo / sección transversal | 0,60 | |
| Pérdida de grava / agregado suelto | 0,60 | |
| Corrugaciones (calamina) | 0,40 | |
| Polvo | 0,10 | |

| Parámetro | Valor | Estado | ¿Qué opinas? |
|---|---|---|---|
| Factor de severidad: baja / media / alta | 0,4 / 0,7 / 1,0 | supuesto | |
| Categorías del índice: bueno ≥ 70 · regular ≥ 45 · malo ≥ 25 · muy malo < 25 | cortes | supuesto | |

**Preguntas al revisor**
1. ¿Falta algún deterioro que en Honduras sea determinante en caminos de tierra (p. ej. deslaves de talud, hundimientos, obstrucción de alcantarillas)?
2. ¿Los pesos relativos reflejan lo que más afecta la transitabilidad? ¿Hay un método estándar de calificación de caminos de tierra que debamos seguir en lugar de uno propio?
3. ¿La SIT usa una escala de condición propia que debamos adoptar?

---

## 2. Reglas de tratamiento (condición → qué hacer)

Se evalúan en orden y **gana la primera que se cumple**. **No es aprendizaje automático**; todos los umbrales son supuestos.

| Regla | Condición | Tratamiento | ¿Qué opinas? |
|---|---|---|---|
| N1 | índice ≤ 25 | Mejoramiento integral (calzada + drenaje) | |
| N2 | erosión alta en ≥ 15 % del tramo **o** índice ≤ 35 | Estabilización de la capa de rodadura | |
| N3 | espesor de grava < 5 cm **o** pérdida de grava (media o más) en ≥ 20 % **o** índice ≤ 50 | Regravado / balastado | |
| N4 | índice ≤ 75 **o** corrugación, sección transversal, baches o ahuellamiento en ≥ 10 % | Reconformación / perfilado con motoniveladora | |
| N5 | ninguna de las anteriores | Mantenimiento rutinario (chapeo, limpieza) | |
| C1 *(se suma)* | drenaje deficiente (media o más) en ≥ 10 % | Construcción / reconformación de cunetas | |
| C2 *(se suma)* | alcantarillas requeridas > 0 | Alcantarilla (tubería y cabezales) | |

**Preguntas al revisor**
4. ¿El orden y los umbrales de N1 a N5 son razonables? ¿Falta una rama por **tipo de suelo** (arcilla, limo, arena) o por **pendiente**? (Hoy el suelo no entra: solo se podrá usar con muestras de laboratorio.)
5. ¿Qué incluye exactamente una **conformación** y cuándo se justifica regravar? La SIT (LPR-SIT-108-2022) la define por km (escarificar hasta 10 cm, compactar al 95 % AASHTO T-99, bombeo de 3 a 5 %); el Tomo 5 (1996) usa otros valores.
6. **Balasto:** las fuentes no coinciden (SIT 2022: LL ≤ 35, IP 6–12, 5–15 % de finos · SIECA 2023: LL ≤ 35, IP 5–11, < 18 % de finos · Tomo 5: IP 6–9, CBR > 25). Hoy rige, **de forma provisional**, SIECA 2023. ¿Cuál se usa en la práctica en Honduras?

---

## 3. Régimen y ciclos de mantenimiento

Base conceptual: Manual de Carreteras de Honduras, Tomo 4, cap. II (rutinario = se repite una o más veces al año · periódico = cada «n» años · rehabilitación, reconstrucción y mejoramiento = obras de capital, no conservación). **Los ciclos en años son de relleno.**

| Tratamiento | Régimen asumido | Ciclo (años) | ¿Qué opinas? |
|---|---|---|---|
| Mantenimiento rutinario | rutinario | 1 | |
| Reconformación / perfilado | rutinario | 1 | |
| Regravado / balastado | periódico | 4 | |
| Estabilización | periódico | 8 | |
| Mejoramiento integral | mejoramiento (capital) | — | |

**Preguntas al revisor**
7. ¿Cada cuántos años se repite en la práctica la reconformación y el regravado en caminos rurales de tierra en Honduras, según tráfico, lluvia y suelo? (Los manuales no dan años: dejan la frecuencia al contratista.)
8. ¿La reposición de balasto es **rutinaria** (Tomo 4) o **periódica** (SIECA)? Hoy se trata como periódica.
9. **Sin historial:** el sistema supone que todo tratamiento recomendado hoy está **vencido** (mantenimiento diferido). ¿Es razonable como primera aproximación?

---

## 4. Prioridad de intervención (multicriterio)

**puntaje = 100 × Σ (peso × valor normalizado) / Σ pesos**; después se **modula por necesidad**: puntaje final = puntaje × (0,3 + 0,7 × necesidad por condición), para que un tramo en buen estado no encabece la lista solo por ser importante.

| Criterio | Qué mide | Peso | ¿Qué opinas? |
|---|---|---|---|
| Necesidad por condición | (100 − índice) / 100 | 30 | |
| Población beneficiada | personas directas + dependientes del tramo | 20 | |
| Acceso a escuelas y salud | escuelas + 2 × centros de salud que dependen del tramo | 12 | |
| Área productiva servida | hectáreas de cultivo en el área de influencia | 12 | |
| Conectividad | tramos que quedan aislados si este se corta | 8 | |
| Tránsito (TPDA) | requiere conteos | 8 | |
| Riesgo climático | índice 0–100 (sección 5) | 10 | |

**Radios de influencia:** una comunidad se asigna al tramo más cercano si está a menos de **2 000 m**; escuelas y centros de salud cuentan «sobre» el tramo a menos de **1 000 m** (supuestos).

**Preguntas al revisor**
10. ¿El peso de la condición (30) frente a lo social (población, servicios, producción: 44) refleja cómo se decide en la práctica municipal?
11. ¿Falta un criterio determinante (p. ej. emergencia, ruta de evacuación, aislamiento estacional, equidad territorial)? ¿Sobra alguno?
12. ¿Son defendibles los radios de 2 000 y 1 000 m para comunidades dispersas?
13. **Robustez:** el sistema permite mover los pesos y ver si el orden cambia. ¿Qué rango de variación de pesos conviene probar?

---

## 5. Riesgo climático por tramo

Índice **0–100 de exposición** (no un modelo predictivo): suma ponderada de siete subindicadores con escala fija.

| Subindicador | Escala | Peso | ¿Qué opinas? |
|---|---|---|---|
| Lluvia máxima en 24 h (mm) | 60 – 220 | 25 | |
| Amenaza por deslizamiento (0–3) | 0 – 3 | 20 | |
| Pendiente media del terreno (%) | 2 – 35 | 15 | |
| Amenaza por inundación (0–3) | 0 – 3 | 15 | |
| Cruces de cauce por km | 0 – 3 | 10 | |
| Drenaje deficiente observado | 0 – 1 | 10 | |
| Superficie no pavimentada | 0 – 1 | 5 | |

**Categorías:** alto ≥ 60 · medio ≥ 35 · bajo < 35 (supuestos).
**Escenarios:** histórico (lluvia observada, p. ej. CHIRPS) y dos escenarios futuros ilustrativos (SSP2-4.5 y SSP5-8.5 hacia 2050: lluvia extrema +8 % / +15 %, lluvia anual −5 % / −10 %), **valores de ejemplo, no extraídos de CMIP6 para la zona**.

**Preguntas al revisor**
14. ¿Qué variables determinan en la práctica el daño por lluvia en caminos de tierra (intensidad, duración, lluvia acumulada previa, suelo, bombeo, cunetas)? ¿Se sostiene medir la lluvia solo por su máximo en 24 h?
15. ¿Qué fuente recomiendas para los cambios de lluvia por escenario en Honduras?

---

## 6. Terreno y umbrales de pendiente

Perfil de elevación desde un DEM (hoy ficticio; en datos reales, p. ej. Copernicus de ~30 m: **grueso para un camino angosto, el perfil es indicativo**). Se muestrea cada 25 m con suavizado de 100 m.
Referencias (con fuente): pendiente **> 10 %** para pasar a emulsión o carrileras de concreto en caminos de tierra (SIECA 2023, secc. 209-210) · accesos a un vado **máximo usual 12 %** (Manual de Carreteras, Tomo 6).

16. ¿Son útiles estos umbrales o conviene otros (erosión por pendiente y suelo, longitud crítica de pendiente)?

---

## 7. Contexto social: vulnerabilidad municipal (opcional)

Índice por **municipio** (0–100) con cuatro dimensiones: socioeconómica (35), aislamiento (30), amenazas y clima (25) y dependencia productiva (10, opcional). Se normaliza por percentiles 5–95 y se prueba su
sensibilidad moviendo los pesos ±50 % mil veces. Se compara con INFORM (la matriz INFORM Honduras 2026 se agrega con la media **geométrica sin pesos**; este índice usa media ponderada por defecto).

17. ¿Es válido combinar una escala **municipal** con tramos de 500 m? ¿Conviene usar la vulnerabilidad solo como contexto y no como factor del tramo?

---

## 8. Evidencia en video e inspección asistida

La condición se levanta con **video de celular y traza GPS**. Un fotograma cada **10 m** de recorrido (parámetro ajustable); se asigna a un tramo si cae a menos de **30 m** del eje. **Una persona marca el daño y su severidad en cada fotograma**
(inspección asistida). **No hay modelo de visión entrenado todavía**; las marcas sirven también para entrenar uno más adelante (YOLO).

- Un tramo solo recibe índice si se revisaron **≥ 5 fotogramas** suyos; si no, queda «pendiente» y no se inventa un valor.
- **Extensión de cada daño** = % de fotogramas revisados donde se marcó (un proxy, no metros). **Severidad del tramo** = la más alta marcada (criterio conservador).
- Límites conocidos: el GPS de celular tiene 5 a 10 m de error; la cámara **no ve** el suelo, el espesor real del balasto ni el drenaje interno.

18. ¿Es suficiente un fotograma cada 10 m y un mínimo de 5 por tramo? ¿Qué mediciones a mano deben acompañar siempre a la inspección visual (ancho, espesor de grava, estado de cunetas y alcantarillas, suelo)?
19. ¿Hay un criterio de severidad (baja, media, alta) por tipo de daño que ya se use en Honduras y que debamos adoptar?

---

## 9. Lo que falta (para que nadie lo dé por hecho)

- **Costos** de tratamientos: de relleno; falta usar precios del pliego y de contratos de la SIT.
- **Motor de escenarios** («si aplico este tratamiento, ¿cuánto dura y cuánta lluvia resiste?»): **no existe**. Se construirá con reinspecciones del mismo tramo en distintas fechas y lluvia acumulada entre visitas.
- **Suelo:** sin laboratorio no hay dato; hoy no entra en las reglas.
- **Caminos pavimentados:** el sistema tiene su lista de daños, pero las reglas y la validación se concentran en los no pavimentados.
- **Datos reales:** ninguno cargado; el primer caso se levantará en campo.
- **Tamizaje ambiental:** solo levanta alertas; **no** es una categorización legal ni un trámite.

---

## 10. Las 8 preguntas que más ayudarían

Si solo tienes tiempo para unas pocas, estas son las de mayor efecto en los resultados:

| # | Pregunta | Sección |
|---|---|---|
| 1 | ¿Qué deterioros faltan o sobran, y los pesos relativos son razonables? | 1 |
| 5 | ¿Qué incluye una conformación y cuándo se justifica regravar? | 2 |
| 6 | ¿Qué norma de balasto rige en la práctica en Honduras? | 2 |
| 7 | ¿Cada cuántos años se repite cada intervención? | 3 |
| 10 | ¿Los pesos de la prioridad reflejan cómo se decide? | 4 |
| 11 | ¿Qué criterio falta o sobra en la prioridad? | 4 |
| 14 | ¿Qué determina el daño por lluvia y cómo medirlo? | 5 |
| 18 | ¿Qué debe medirse siempre a mano en campo? | 8 |

**Cómo responder:** en este mismo documento, en un correo o en una llamada de 30 minutos. Toda respuesta se registra con su **fuente**, el nombre de quien la dio (si lo autoriza) y la fecha, y solo entonces
el parámetro pasa de «supuesto» a «referenciado» o «decisión de la autora». **Ningún valor se marca como «verificado» sin una persona responsable que lo valide.**

## 11. Fuentes principales

Manual de Carreteras de Honduras (SOPTRAVI, 1996: Tomos 2, 3, 4, 5, 6 y 8, leídos en parte) · SIECA, Manual Centroamericano de Mantenimiento de Carreteras (2010 y 2023) ·
SIT, pliego LPR-SIT-108-2022 (red no pavimentada) · ASTM D6433 (PCI) y USACE TM 5-626 (URCI) como referencia de lógica de calificación · RDD2022 (dataset de daños) ·
INFORM Honduras 2026 (UNICEF y municipalidades; condiciones de uso pendientes: **no se redistribuye**). El detalle por parámetro está en `docs/03` y `docs/07`.

---
*Dossier preparado por la autora del proyecto para revisión técnica. Herramienta de apoyo a la decisión; no sustituye al ingeniero responsable. Los datos reales que se levanten serán de quien los levante y no se publican.*
