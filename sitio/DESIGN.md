# Design system: sitio público de TrochaHN

## Mundo visual
Hoja topográfica («camino de verano»). La página es una hoja de mapa con márgenes: placa de título con doble filete, leyenda,
cuadrícula UTM, barra de escala, norte, cajetín en el pie. Se rechazó explícitamente la plantilla de startup (tarjetas con ícono,
ilustraciones genéricas, titulares-eslogan).

## Color (variables en `public/styles.css`)
| Rol | Claro (hoja de día) | Oscuro (hoja de noche) |
|---|---|---|
| paper | #f1efe6 | #161a17 |
| ink / ink-2 | #1c2420 / #47524b | #e8e5d8 / #a9b2a9 |
| contour / index | #b98a55 / #8f5f2c | #7d5c37 / #b98a55 |
| water | #2b78b0 | #4aa3dc |
| road (rojo) | #b3301f | #f0705a |

Regla: el rojo es solo para el camino de estudio y para lo que sigue abierto (no existe, en curso, siguiente). Nada decorativo.

## Tipografía
Sin fuentes externas (CSP `font-src 'self'`). Serif: Charter → Iowan Old Style → Palatino Linotype → Book Antiqua → Cambria → Georgia
(cifras alineadas). Sans solo para interfaz y marginalia: Segoe UI Variable / Segoe UI / Helvetica Neue / Arial.
Titulares 700, -0.012em, `text-wrap: balance`, máx. 24ch. Cuerpo 18/1.62, medida 60–62ch.

## Componentes
- **Placa**: borde 1px + contorno 1px a 3px de separación (doble filete), papel por fondo; cuelga sobre la hoja en la portada.
- **Leyenda**: muestras dibujadas con bordes CSS (discontinuo = camino no pavimentado, sólido = camino de todo tiempo).
- **Libro de objetivos / revisiones**: `<table>` real con marcas de estado cuadradas (lleno, medio, vacío, discontinuo). En móvil se apilan.
- **Detalles (A–D)**: capturas reales de la app con globo de letra; el clip usa `<picture>` con póster para `prefers-reduced-motion`.
- **Estaciones**: línea con marcas 0+000, 0+500, 1+000, 1+500; la última discontinua y roja porque no existe.
- **Regla de escala** en el borde superior de cada sección (marcas cada 20 px y 100 px).

## Movimiento
Un solo momento: al cargar, las curvas se dibujan de la más baja a la más alta, luego quebradas, caminos, el camino de estudio y las
marcas (≈3,5 s). Solo con `.js` y `prefers-reduced-motion: no-preference`. Los retardos se generan en `build.mjs` (la CSP no admite `style=`).

## Responsivo
≥1100 px: placa sobre la hoja y columna de leyenda/cifras. <1100: placa, hoja, leyenda en dos columnas. <900: menú desplegable, una columna.
<640: tablas apiladas y estaciones en vertical.

## Fuera de alcance a propósito
Sin redes sociales, sin nombre propio, sin colores de condición en la hoja (no hay inspecciones), sin vulnerabilidad/INFORM.

## Logo
Logo definitivo «Verde pino» (Figma, dic 2026): un pin verde con una T recortada cuyo tronco es un camino de tierra con línea discontinua ámbar, una elipse ámbar en la base y la palabra «Trocha HN» (Outfit, convertida a trazos). Fuente: `brand/trochahn-horizontal.svg`; `tools/make_logo.mjs` lo pasa a `src/logo.mjs` con clases (`lg-detail`, `lg-pin`, `lg-word`, `lg-hn`) para que tome los colores de cada tema desde las variables `--logo-*` de styles.css. Claro: verde pino #1E5B3C, ámbar tierra #B8720F, carbón #161A17. Oscuro: verde claro #5FB383, ámbar vial #F2A93B, arena #F4F1EA. Favicon: el pin simplificado (sin línea discontinua) en crema sobre un cuadro verde; apple-touch e íconos de la app: el ícono completo sobre verde. El rojo `--road` del sitio sigue siendo el acento de la hoja, no del logo.
