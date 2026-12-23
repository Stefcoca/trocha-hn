# frontend/CLAUDE.md · Reglas del front

> Interfaz (React + TypeScript + Vite + Calcite de Esri; estilos en CSS Modules). Reemplazó a la interfaz anterior (`web/`, JS y CSS a mano), retirada al terminar
> la migración el 30-nov-2026. Contexto general del proyecto: `../CLAUDE.md`.
> Al terminar un cambio: `npm run check` debe pasar (tipos + código huérfano + tests).

## Reglas de la autora (no se rompen)

1. **Todo escalable y reciclable.**
2. **Ningún componente usa estilos propios.** Los estilos viven solo en `src/ui/`. Las pantallas (`src/features/`) solo
   componen piezas de `ui/`: no importan Calcite ni hojas de estilo y no usan `style=` ni `className=`. Cada pieza de `ui/` lleva sus estilos en un `Pieza.module.css` a su lado, con las variables de Calcite (`--calcite-color-*`, `--calcite-spacing-*`, `--calcite-font-size-*`…): sin valores sueltos si hay variable. Las **variantes van después de la clase base** que modifican (en CSS manda la regla que está más abajo, no el orden de `clases(...)`) y los `@media`, al final del archivo.
3. **Toda la app tiene la misma estructura de UI:** los mismos formularios, paneles y pantallas. Antes de crear algo,
   buscar en `src/ui/`; si ya existe algo parecido, se reutiliza o se amplía, no se duplica.
4. **Solo estilos que se usen. Nada de código ni componentes huérfanos.** No se agrega nada «por si acaso»: una pieza
   nueva entra a `ui/` cuando una pantalla la necesita. `knip` lo vigila (`npm run check`).

## Reglas heredadas del proyecto (valen igual en el front)

- **Datos de maqueta siempre a la vista:** el banner «DATOS DE MAQUETA» sale mientras `meta.es_maqueta` sea verdadero.
- **Siempre la fuente:** todo valor mostrado lleva de dónde sale; sin fuente se dice «sin fuente», no se oculta.
- **Honestidad ante todo:** un dato ausente se muestra «—», nunca 0 ni un valor inventado (`lib/format.ts`).
- **Estilo sobrio y plano, en la línea de Fluent (Microsoft empresarial):** sin degradados, casi sin bordes, un solo color de acento, Segoe UI.
- **Totalmente enterprise, nunca «interfaz de IA» ni genérica** (pedido explícito de la autora, 27-nov-2026). Lo que delata ese
  aspecto es el uso excesivo de colores, bordes y degradados, y no es parte de la idea. Por eso:
  - **Neutro por defecto.** El color solo aparece si dice algo: un estado que exige atención (alerta, error) o un dato en el mapa.
    No se usa para decorar, ni para distinguir cosas que ya se distinguen por su texto.
  - **Un solo acento** (el de la marca de Calcite, `--calcite-color-brand`) para lo accionable; el resto, grises del tema.
  - **Sin bordes de adorno ni rellenos de color en insignias o tarjetas:** las superficies se separan por tono de fondo y sombra mínima.
  - **Sobrio en el contenido:** sin emojis ni íconos de adorno; un ícono entra solo si reemplaza o refuerza un texto necesario.
  - Antes de agregar una pieza de `ui/` con color, preguntarse si funciona igual en gris.
- **Funciona sin internet:** sin CDN, ni fuentes, ni estilos o scripts de otros sitios.
- **Dos idiomas, español e inglés (pedido de la autora, 27-nov-2026):** ningún texto de pantalla se escribe a mano en el código. Todo sale de
  `src/i18n/es.json` y `en.json` con `t("clave")` (`i18next` + `react-i18next`); plurales con `_one`/`_other`. Un idioma nuevo = un JSON más.
  Tres tests lo vigilan (`textos.test.ts`): mismas claves en ambos idiomas, ninguna clave huérfana ni inexistente, y sin texto suelto en
  JSX. Los números siguen el idioma (`es-HN` / `en-US`). Código con nombres en español sin tildes.
  - **Límite conocido:** los textos que llegan de la API (nombres de tratamientos y daños, notas, supuestos, nombres de proyectos) están en
    español en el back y se muestran tal cual; las palabras con valor fijo (categorías, niveles, estados) sí se traducen (`termino.*`).
    Traducir lo demás exige que el back (`config/*.yaml`) entregue sus textos en ambos idiomas.
- **Íconos:** solo desde `ui/Icono.tsx` (IBM Carbon, trazo sobrio). Las pantallas piden el ícono por su significado, no por su dibujo.
- **El front no calcula ingeniería:** muestra lo que devuelve la API. Reglas, umbrales y costos viven en `../config/*.yaml`.

## Migración a Calcite (Esri), a prueba desde el 3-dic-2026

Decisión de la autora, provisional: «por ahora usemos Calcite»; puede que lo que se comparta sea el procesamiento y no la interfaz. **Calcite no es código abierto**
(ver `docs/09`, L1). Se migra por cortes, con `npm run check` en verde en cada uno; **la migración terminó el 9-dic-2026 (corte 5): Fluent ya no está en el proyecto** (un test lo vigila). Calcite solo se importa desde `ui/calcite.ts`; las pantallas no lo tocan.

- **Corte 1 (hecho, visto en Chrome):** marco de la app (`AppShell`: navegación, idioma, tema), `SectionTabs` (menú), `SelectorIdioma`, `PanelFlotante` y `ControlCapas` (interruptores).
- **Corte 2 (hecho, visto en Chrome):** `Boton` y `LinkButton`, los campos de `Campos` (texto, fecha, área de texto, número, lista, casilla, deslizador) y `Selector` (pestañas de la misma pantalla). `Formulario` no cambió: Enter envía el formulario con los campos de Calcite; el botón «enviar» pide el envío con `requestSubmit`. Los enlaces (`LinkButton`, `SectionTabs`) navegan por el router (`ui/enlace.ts`) y conservan su `href`.
- **Corte 3 (hecho, visto en Chrome):** `Notice` (`calcite-notice`; el informativo en gris, advertencia y error con color), `Panel` (`calcite-panel`, título en el DOM), `DataTable` (`calcite-table`; los encabezados de columna son atributo `heading`, no texto: en tests se buscan con `encabezado()`), `ItemCard` (`calcite-list-item`, texto en la ranura `content`) y `Desplegable` (`calcite-accordion`; solo dibuja el contenido abierto).
- **Corte 4 (hecho 9-dic-2026, visto en Chrome):** ya no queda ningún componente de Fluent en la interfaz. Los textos (`Nota`, `Etiqueta`, `Procedencia`, `StatList`, `Leyenda`, `Page`) son elementos simples con las variables de texto de Calcite (`--calcite-font-size-sm` = 12 px, `-relative-base` = 14 px, `-md` = 16 px, `-xl` = 20 px; `--calcite-color-text-1/2/3`); `Procedencia` reutiliza `Nota`. `Cargando` = `calcite-loader`, `EnlaceExterno` = `calcite-link` (en tests cuenta como rol «link») y `BarList` = `calcite-progress`: **su `value` va de 0 a 100, no de 0 a 1** (con 0–1 todas las barras salen casi vacías; un test lo vigila).
- **Corte 5 (hecho 9-dic-2026, visto en Chrome, claro y oscuro):** `makeStyles`/`tokens` pasaron a **CSS Modules** (`ui/*.module.css`, 24 hojas) con variables de Calcite; `FluentProvider` salió de `AppTheme` y su fuente (Segoe UI), color y fondo base están en `ui/base.css`; `@fluentui/react-components` se desinstaló. `clases()` (`ui/clases.ts`) reemplaza a `mergeClasses`. Trampas: las variables de Calcite se definen con `light-dark()`, así que un lienzo no puede leerlas con `getPropertyValue` (`CaminoComparado.resolver` le pide el color calculado a un elemento de prueba); las sombras de Calcite (`--calcite-shadow-sm/md`) son más marcadas que las de Fluent; y un mapa dentro de un panel de Calcite puede montarse sin tamaño, por eso `MapView` reencuadra cuando su contenedor lo obtiene.
- **Trampas de Calcite en React 18:** los atributos booleanos van con `booleanos()` (solo los verdaderos, como atributo vacío); los eventos con `useEventoCalcite`;
  el modo oscuro es la propiedad CSS `color-scheme` en la raíz (`AppTheme`); `build.cssTarget: "chrome123"` evita que `light-dark()` se reescriba mal;
  los recursos (íconos, textos) se copian con `npm run calcite:assets` (corre solo antes de `dev` y `build`).
- **Pruebas:** en jsdom Calcite no se carga (`src/pruebas/calcite-stub.ts`): sus elementos son etiquetas sin rol ni comportamiento. Los tests los buscan con
  `src/pruebas/calcite.ts` (por texto o rótulo) y simulan el evento; **el aspecto y el comportamiento reales se revisan en el navegador**.
  Para consultar por rol (`obtener`, `esperar`, `rol`) y operar (`cambiar`, `pulsar`) hay helpers que valen para elementos nativos y para los de Calcite.

## Alcance: decidir, no dar seguimiento (pedido de la autora, 27-nov-2026)

El sistema **no registra avance ni inversión** y hoy **no puede prometer seguimiento de proyectos**. Su objetivo es dar un panorama amplio
de una ubicación, con muchas variables, para partir de ahí y **tomar decisiones** (dónde y cómo intervenir). Por eso el front:

- Llama a cada elemento **«punto de estudio»**, no «proyecto en ejecución».
- **No muestra** presupuesto, avance físico/financiero, sobrecosto, fases de ejecución o cierre, ni el recorrido de aprobaciones (G1…G7),
  aunque la API todavía los entregue: son del back y de una etapa anterior. Un test de Inicio falla si reaparecen.
- Presenta las cifras (condición, costo, riesgo) como **estimaciones del sistema con supuestos sin validar**, y lo dice en pantalla.
- Se muestran los **vacíos de datos** (tramos sin inspección, sin red en el rango): para decidir importa saber qué no se sabe.
- Si algún día el alcance incluye seguimiento, lo decide la autora; no se adelanta en la interfaz.

## Criterios de UX (público: técnicos municipales, comunidades y financiadores; no son expertos en GIS)

- Lenguaje llano: categorías en palabras («malo (44 de 100)»), no solo números; siglas con su significado a la mano.
- Nada se entiende solo por color: cada estado lleva forma, ícono o texto (`Steps`, `AlertList`, rótulos sobre el mapa).
- Todo lo que se hace con el mapa se puede hacer desde la lista (el mapa nunca es la única vía); la lista se opera con teclado.
- Cada pantalla explica en una frase qué es y qué se hace en ella (tras el ícono de información junto al título, `ui/Page`: abre al pulsarlo, para no gastar alto fijo). En las pantallas con mapa el título **no es una franja**: `Page cabecera="flotante"` + `TituloPanel` lo ponen en un contenedor pequeño delante de los paneles (mapa de Red general: sobre «Capas»; Inicio: con el botón «Nuevo punto de estudio» en la misma línea), y `SplitView` le da ese alto al mapa; los estados vacíos, de carga y de error se dicen.
- **Con una red vial REAL no se mezcla la maqueta** (2-dic-2026): la API no rellena ningún dataset con datos ficticios; lo que no se cargó queda `FALTANTE` y el mapa lo muestra como una capa apagada que dice «sin datos» (`meta.datasets_faltantes`), nunca vacía ni con 0.
- **Controles del mapa flotan sobre el mapa, no en la columna lateral** (pedido de la autora, 2-dic-2026: los paneles estaban muy llenos). Capas arriba a la derecha (`ui/ControlCapas`), cómo se colorean los tramos y su leyenda abajo a la izquierda (`ui/PanelFlotante`); ambos se pliegan. La columna lateral del mapa solo aparece cuando hay un tramo elegido (`SplitView` sin `lateral` ocupa todo el ancho).
- **Simbología fija por capa** (`ui/simbologia.ts`, `ui/Simbolo.tsx`): cada capa tiene siempre la misma forma y el mismo color en el mapa, la leyenda y el control (círculo = comunidades, cuadrado = escuelas, cruz = salud, rombo = otros servicios, superficie = áreas, trazo punteado = límites, línea = ríos). Un test vigila que ninguna se pinte con un color de los caminos y que solo los ríos usen el azul del agua.
- **El mapa siempre responde a la rueda del ratón** (pedido de la autora, 1-dic-2026), también los mapas incrustados en una página.
- **Teclado en el mapa** (auditoría UX del 9-dic-2026): los trazos SVG de Leaflet no tienen rol ni nombre, así que `MapView` los saca del orden de Tab (`SinFocoEnTrazos`, `tabindex=-1`; jsdom no dibuja el mapa, se revisó en Chrome). La vía con teclado para elegir un tramo es la lista: en Red general › Mapa, el panel «Elegir un tramo» (lista con escritura rápida de la selección). Una línea de contexto (un río) no se elige con un clic: no es un tramo.
- **Auditoría UX del 9-dic-2026 (reglas que salieron de ahí):**
  - **Anchos:** solo las vistas con mapa y panel lateral ocupan todo el ancho (`ANCHO_COMPLETO` en `RedPage`: Mapa y Vulnerabilidad); el resto (tablas, formularios, aunque lleven un mapa, como Zona) usa el ancho de lectura de `Page`.
  - **Texto:** `Nota` es de 14 px (`--calcite-font-size-relative-base`); 12 px (`-sm`) queda para etiquetas cortas, fuentes y leyendas. Las pestañas de `Selector` son de tamaño medio.
  - **Pantalla angosta (≤ 700 px):** los paneles flotantes del mapa (`PanelFlotante`) arrancan plegados; la navegación del encabezado se desliza de lado (≤ 900 px, `AppShell.module.css`) porque no cabe. jsdom no mide pantallas: se revisó en Chrome con iframes de 390 px, no en un teléfono real.
  - **Título de la pestaña:** lo pone `Page` («Pantalla · Activos viales»); toda pantalla nueva lo hereda al usar `Page`.
  - **Un dato que falta no se muestra como error técnico:** se dice qué falta, con palabras, y se lleva a Datos (ejemplo: Vulnerabilidad sin indicadores municipales). Con cero candidatos no se muestran «0 de 0» ni tablas vacías: se explica por qué (ejemplo: Prioridad sin inspecciones). Las listas largas de ids van plegadas (`Desplegable`) con el conteo a la vista.
  - **Los mapas se encuadran a lo que muestran** (`MapView` › `encuadrar`: puntos que deben quedar a la vista; sin ellos Zona se veía de todo el país).
- **Un río nunca se pinta con el color de un camino:** el agua usa `COLOR_AGUA` (`ui/serie.ts`); un test lo vigila.
- El mapa usa Leaflet solo desde `ui/MapView.tsx`; el mapa base de OpenStreetMap es opcional (única URL externa permitida).
- **El mapa base va en gris y el color queda para los datos** (9-dic-2026): `MapView` aplica un filtro en escala de grises solo a las teselas (claro y oscuro), así los tramos, ríos y servicios destacan. Lleva **escala en metros** abajo a la izquierda; los paneles flotantes de abajo (`controlesAbajo`) quedan 44 px sobre el borde para no taparla.

## Estructura

```
src/
  ui/          sistema de diseño: único lugar con estilos, en `Pieza.module.css` (AppShell, Page, Panel, StatList, Notice, Icono, ...)
  i18n/        idiomas: es.json, en.json y el arranque de i18next
  features/    pantallas por área (inicio, proyecto, red): solo componen ui/
  api/         cliente de la API (useApi) y tipos del contrato; solo campos que el front usa
  lib/         utilidades puras (formato)
```

Rutas con `#/` (HashRouter) para que los enlaces ya compartidos (`#/proyecto/P-002`, `#/red/zona`) sigan valiendo.

## Comandos

```bash
npm install
npm run dev      # http://localhost:5173 (reenvía /api al back en :8000; levantar antes: uvicorn app.main:app)
npm run check    # tsc + knip + vitest: debe pasar siempre
npm run build    # genera dist/; el back lo sirve en «/» (sin dist, «/» explica cómo construirla)
```

## Estado de la migración

- **Fase 0 (hecha):** esqueleto, tema claro/oscuro, banner de maqueta, navegación, cliente de la API, reglas como tests.
- **Fase 1 (hecha, vista en navegador):** Inicio = puntos de estudio + mapa (`features/inicio`) y botón «Nuevo punto de estudio».
- **Fase 2a (hecha):** panorama del punto de estudio (`features/proyecto`): Resumen, Condición, Tratamiento y costo, Clima y ambiente,
  Beneficiarios y Prioridad, en `#/proyecto/ID/seccion`.
- **Fase 2b-1 (hecha):** **Ficha** (ver; crear en `#/nuevo`; editar en `#/proyecto/ID/editar`, con mapa, validación en vivo y propuesta de
  carretera y km desde la coordenada) y **Terreno** (perfil de elevación, pendientes de referencia). El formulario NO maneja presupuesto ni
  tratamiento propuesto: el back conserva los que ya tenga el punto. El grupo «Gestión» de la ficha no se muestra.
- **Fase 2b-2 (hecha):** **Criterios y fuentes** (fuentes lado a lado por criterio, fuente activa como decisión provisional, fuentes citadas en
  desplegable), **Mantenimiento** (costo de conservar, régimen y ciclo por tratamiento; sin historial, todo se asume vencido) y **Evidencia**
  (registrar video desde una ruta de la PC, extraer fotogramas, revisarlos y marcar el daño: `features/evidencia`, rutas
  `#/proyecto/ID/evidencia/registrar` y `.../VIDEO/extraer|revisar`). El video no se sube por el navegador. No hay modelo de visión.
- **Fase 2c (hecha): Vista del camino** (`#/proyecto/ID/vista`): el camino sobre el relieve en dos mitades que se comparan con un deslizador, «hoy» y
  «escenario con obra». Es una **simulación para decidir**, no un plan de obra ni seguimiento: el presupuesto es un supuesto del escenario de la
  red (no el del punto de estudio) y el «después» es una categoría supuesta por tipo de obra, sin fuente; se rotula así en pantalla. La escena se
  dibuja en un lienzo (`ui/CaminoComparado.tsx`); en las pruebas no se dibuja (jsdom no tiene lienzo), así que **su aspecto se revisa en el navegador**.
  **Con esto la Fase 2 está completa.**
- **Fase 3 (hecha): Red general.** `features/red`: **Mapa** (tramos coloreados por prioridad, condición, riesgo o tamizaje; capas de contexto; detalle de cada
  tramo en `#/red/mapa?tramo=ID`), **Prioridad** (ranking por presupuesto de escenario, pesos ajustables, plan de conservación), **Vulnerabilidad** (mapa de
  municipios, ranking, sensibilidad, calidad de datos, comparación con INFORM), **Secciones** (sección típica transversal sobre el DEM, por escenario: corte, relleno, huella y volumen del tramo; `#/red/secciones?tramo=ID`, enlazada desde el detalle del tramo; solo los tramos que el DEM cubre; dibujo SVG a escala en `ui/SeccionTransversal.tsx`), **Zona** (cobertura de servicios) y **Datos** (inventario, fuentes, Earth Engine,
  normativas, supuestos). Los cálculos con pesos propios van por POST (`useApiPost`) y son exploratorios: no tocan `config/`. Los nombres de las fuentes se piden una
  vez en `RedPage`. Probadas con el servidor falso; **su aspecto en el navegador conviene revisarlo** (jsdom no dibuja el mapa).
- **Fase 4 (hecha):** la intención de los tests de Python que leían `web/` (`test_dashboard`, `test_ficha`, `test_vista`, `test_criterios`, `test_api`) pasó a
  los del front (`rules.test.ts`, `App.test.tsx`, `Vista.test.tsx`, `FichaPage.test.tsx`, `Red.test.tsx`); se retiraron `web/`, `/legacy/` y `PorPortar`.
  **La migración terminó.**
