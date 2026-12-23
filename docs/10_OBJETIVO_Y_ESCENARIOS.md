# 10 · El objetivo central: escenarios sobre una ubicación real

> **Esta es la idea madre del proyecto, dicha por su autora.** Se guarda aquí para que no se pierda y para que quien trabaje en el
> repositorio (personas o Claude Code) la lea antes que nada. Fecha: noviembre de 2026.
>
> **Estado:** la idea está definida; **el motor de escenarios todavía NO existe**. Hoy el sistema tiene solo la parte de
> diagnóstico y priorización (qué tramo atender primero). Lo que sigue es lo que la autora considera su verdadero objetivo.

## En palabras de la autora (resumido)
Generar la **visita de campo**, **levantar la información** para conocer la **condición de los tramos** y, a partir de ahí, generar
**escenarios simulados**: *si pasa esto, si pasa lo otro, si aplico este criterio técnico para mejorar la condición de este tramo*,
**más o menos cuánto duraría la solución si se hace en verano** y **cuánta lluvia resistirá**.

> **Regla de oro: los escenarios siempre se basan en una ubicación real**, con inspección, videos, modelos de análisis y demás
> evidencia, y **nunca en un tramo inventado**.

## El ciclo completo

```
 1. VISITA DE CAMPO        → inspección en sitio, fotos y videos con GPS, muestras de suelo
 2. LEVANTAR LA INFORMACIÓN → condición del tramo: daños, drenaje, espesor de balasto, ancho, tránsito
 3. DIAGNÓSTICO            → índice de condición, tratamiento posible, costo, personas servidas, riesgo
 4. ESCENARIOS SIMULADOS   → «si pasa esto / si pasa lo otro / si aplico este criterio técnico»
 5. RESULTADO              → cuánto duraría la solución y cuánta lluvia resistiría, con su incertidumbre
 6. DECISIÓN               → qué conviene hacer y cuándo
 7. VOLVER A MEDIR         → la siguiente inspección del mismo tramo calibra el modelo
```

Los pasos 1 a 3 **ya tienen base** en el sistema (inspecciones, índice de condición, costos, beneficiarios, riesgo). **Los pasos 4 y 5 son lo que
falta**; el paso 7 es lo que lo hará creíble con el tiempo.

## Dónde encaja con lo que ya existe en el repositorio
Desde el escritorio ya se construyeron piezas que cubren los pasos 1 a 3 y la parte visual del 5. Ver `docs/09`:
- **Etapa B, perfil del terreno (T17):** pendiente del camino a partir de un DEM (hoy con un DEM sintético).
- **Etapa C, evidencia en video e inspección asistida (T18):** registrar un video con su traza, extraer fotogramas georreferenciados, marcarlos
  y agregarlos a la condición del tramo. Falta probarlo con un clip real de celular.
- **T19, vista «hoy vs con tratamiento»:** maqueta aparte con un deslizador y datos ficticios. Su propio texto dice que el sistema **no modela** el
  efecto del tratamiento sobre el riesgo ni sobre la duración.

**El motor de escenarios (T20) es la pieza que falta entre ellas:** toma la condición levantada en B y C, proyecta qué pasa con cada decisión y
alimenta el deslizador de T19 para que lo que se vea no sea una maqueta inventada sino una proyección anclada a un lugar real.

## Preguntas que un escenario debe poder contestar
- Si **no se hace nada**, ¿cómo estaría este tramo dentro de 1, 3 o 5 años?
- Si se aplica **tal criterio técnico** (conformación, balastado, estabilización con cal, cunetas, alcantarilla...), ¿**cuánto duraría**?
- ¿Cambia la duración si la obra se ejecuta en **verano** o al **inicio de las lluvias**?
- ¿**Cuánta lluvia** resistiría antes de volver a dañarse?
- Si llueve **más de lo normal** (escenarios climáticos), ¿cómo cambia?
- ¿Qué pasa si el **tránsito** aumenta, si el **drenaje** falla o si el **presupuesto** se recorta?
- ¿Cuánto cuesta **mantener** frente a **reconstruir** si se deja deteriorar?

## Principios (para no engañarse)
1. **Anclado a un lugar real.** Todo escenario parte de un tramo con ubicación, una inspección con fecha y, si existe, un video analizado. Se
   muestra en pantalla **en qué evidencia se apoya**: fecha de la inspección, método, y cuántas imágenes la respaldan.
2. **Sin evidencia, no hay proyección.** Un tramo sin inspección no recibe escenario; se le pide la visita de campo (igual que hoy no se le inventa un índice).
3. **Los parámetros del modelo son supuestos hasta calibrarse.** Cada uno (cuánto se degrada por año, cuánta lluvia resiste, cuánto dura según la
   estación) se declara con su `estado` y su `fuente`, como el resto de `config/`. **Nunca se presenta como una predicción exacta**: se presenta
   como «si los supuestos son estos, el resultado sería este», con un rango.
4. **Se comparan escenarios, no se adivina el futuro.** Lo más valioso es ver cuánto **cambia** el resultado entre una decisión y otra.
5. **Se calibra con datos reales.** Cada reinspección del mismo tramo es un punto de calibración. El proyecto debe guardar el historial.
6. **La ingeniera decide.** El escenario es una ayuda; no sustituye al ingeniero responsable.

## Qué necesita el motor (y de dónde sale)

| Necesita | Hoy | Falta / de dónde sale |
|---|---|---|
| Condición actual del tramo | Sí (inspecciones y daños; inspección asistida por fotogramas, T18) | Visitas de campo reales y un clip real de prueba; modelo de visión para abaratar el levantamiento |
| Tratamientos y su costo | Sí, con costos de relleno | Precios del pliego de la SIT (`docs/09`, D8) |
| Clima y escenarios de lluvia | Sí, 3 escenarios | Datos de lluvia reales por tramo (CHIRPS, ERA5; `docs/02`) |
| **Cuánto se degrada un tramo por año** | **No existe** | Modelo de deterioro; calibrar con reinspecciones. **Supuestos al inicio** |
| **Cuánto dura un tratamiento** | Solo un ciclo supuesto | Experiencia de la autora; manual de mantenimiento de SIECA 2023 |
| **Efecto de la estación al construir** (verano / lluvias) | **No existe** | Criterio de ingeniería de la autora; humedad óptima de compactación |
| **Cuánta lluvia resiste** | **No existe** | Umbral de erosión por intensidad de lluvia, pendiente y suelo |
| Pendiente y terreno | Sí, con un DEM sintético (T17) | DEM real (Copernicus GLO-30) |
| Suelo del tramo | No | Calicatas y ensayos (`docs/09`, D5) |
| Historial de mantenimiento | No | SIT o municipalidades (`docs/09`, D4) |

## Primera versión sugerida (a validar con la autora)
- **Una ubicación a la vez**: un tramo (o un camino corto) con inspección real, no toda la red.
- **Tres variables al inicio**: el **criterio técnico aplicado**, la **estación en que se ejecuta** y el **escenario de lluvia**.
- **Resultado**: condición proyectada por año, **duración esperada de la solución** y **lluvia que resistiría**, con un rango y con la lista de
  supuestos usados, junto a la comparación con «no hacer nada».
- **Todo con los parámetros visibles y editables** en `config/`, para que la ingeniera los ajuste con su experiencia.

## Preguntas abiertas para la autora
1. ¿Qué **unidad de lluvia** le resulta natural: lluvia diaria máxima (mm), acumulada de la temporada, o número de eventos fuertes?
2. ¿Qué entiende por «**resistir** lluvia»? ¿Que no aparezca erosión, que no se corten las cunetas, que siga transitable?
3. ¿Qué **diferencias entre verano y lluvias** debe capturar el modelo (compactación, curado de cal o cemento, riesgo de lavado antes de que asiente)?
4. ¿Cuáles son las **tres a cinco variables** que más mueven la duración de una solución en su experiencia?
5. ¿Con qué **inspecciones repetidas** del mismo tramo se podría empezar a calibrar?

## Referencia visual y cadena de cálculo (1-dic-2026)

La autora señaló como «algo así lo que imaginaba» el tablero público *banjar-flood-screening* (cribado de inundación de parte de Banjar City, Indonesia, con HAND sobre Copernicus DEM, OSM y WorldPop;
repositorio `Arda161199/banjar-flood-screening`; **sin licencia visible: se toma la idea, no el código ni los datos**). Lo que hace y lo que no:

- **Sí hace:** un visor 2D y 3D con una subida hipotética del agua por etapas (HAND: altura sobre la red de drenaje conectada), comparación antes y después, y tablas de exposición.
- **No simula la lluvia.** Los botones «RAIN ON» y «FLOW ON» son partículas animadas (la lluvia y la escorrentía se dibujan); la «densidad» no está ligada a milímetros. El nivel del agua lo elige quien mira. El propio sitio dice que no es una simulación hidrodinámica ni un pronóstico, y advierte que, a 0,1 m, 4,5 de 5,2 km² salen de depresiones rellenadas del terreno.

**Qué haría falta para que la lluvia sí produzca un nivel (propuesta, todo supuesto declarado hasta calibrarse):**
`lluvia (mm, intensidad)` → `escorrentía` (área aportante desde el DEM × coeficiente según cobertura del suelo) → `caudal` → `nivel en el cruce` (geometría del cauce y de la alcantarilla, medidas en campo) → `comparación con la altura del camino sobre el cauce (HAND)`.
Los métodos exactos (racional, número de curva u otro) y sus coeficientes son decisión de la autora y hay que contrastarlos con el Manual de Carreteras (VERIFICAR).
Ya recolectados para el punto focal LEP-031 (prueba de Lepaterique): DEM de 30 m, lluvia diaria ERA5 de 30 años, cobertura del suelo (80 % árboles a 500 m); falta la geometría del cruce, que solo sale de campo.
