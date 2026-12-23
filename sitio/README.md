# Sitio público de TrochaHN (trochahn.com)

Sitio estático bilingüe: **inglés en `/` (principal)** y **español en `/es/`**. Sin librerías, sin base de datos y sin pasos
raros: un script de Node genera el HTML. Es independiente de la app (`app/`, `frontend/`); Cloudflare Pages solo sirve
archivos estáticos y el backend FastAPI no corre ahí.

Rama de trabajo: `sitio/trochahn-web`. Nada de esto está confirmado en git ni publicado todavía.

## Idea de diseño (rediseño del 10-dic-2026)

El sitio es **una hoja topográfica de Lepaterique** («camino de verano»: el camino que solo sirve en seco). La hoja de la
portada se dibuja con datos reales (curvas del DEM Copernicus, quebradas y caminos de OpenStreetMap, nombres de GeoNames) y
marca los tramos de la app (de 500 m en la prueba); en rojo va el camino del punto de estudio P-006. El rojo se reserva para lo que sigue
abierto (el camino de estudio y lo que no existe o está en curso). Claro = hoja de día, oscuro = hoja de noche.

Qué hay en la página: portada (placa de título + hoja + leyenda y cifras de la prueba) → por qué existe (la historia y los factores) → qué lo distingue → libro de objetivos con
su estado real (hecho / en parte / no existe) → **producto** con capturas reales de la app (Detalles A a E: mapa, prioridad, condición, zona y secciones típicas) y un clip corto
(F) → estaciones del método → notas generales (qué es real y qué no) → revisiones (ruta) → qué necesitamos y cómo ayudar (recomendaciones y donaciones; sin página de pago, por correo) → contacto → preguntas → cajetín.
Sin tarjetas con ícono, sin ilustraciones genéricas y sin redes sociales.

SEO: `title`/`description` por idioma, canonical, `hreflang` (en, es, x-default), Open Graph y Twitter, JSON-LD
(Organization, WebSite, WebPage, FAQPage), `sitemap.xml` con `lastmod`, `robots.txt`, `manifest`, 404 con `noindex`,
un solo `h1`, imágenes con `alt`, cabeceras de seguridad con CSP estricta (`_headers`: sin `style=` ni `on*=` en el HTML).

## Estructura

```text
sitio/
  build.mjs              genera dist/ (hash en los nombres de css/js, retardos de la animación, sitemap, páginas)
  serve.mjs              vista previa local con las mismas cabeceras (CSP) que Cloudflare
  src/content.mjs        TODO el texto, en inglés y español   ← aquí se edita el contenido
  src/template.mjs       plantilla HTML
  src/sheet.svg          la hoja (generada; se incrusta en la página)
  tools/make_sheet.py    dibuja la hoja desde data/real/ (ver abajo)
  tools/record_clip.mjs  graba el clip de la app en uso (Chrome + protocolo de depuración)
  tools/make_logo.mjs      pasa el logo «Verde pino» (brand/trochahn-horizontal.svg, exportado de Figma) a src/logo.mjs
  brand/                 SVG maestros del logo (no se publican)
  tools/capture_screens.mjs  captura las pantallas de condición y de secciones típicas (1600×1000)
  public/                se copia a dist/: styles.css, app.js, theme.js, img/, logo.svg, favicon.svg, manifest, robots.txt, _headers
  dist/                  salida (no se versiona)
```

## Usarlo en local

```bash
cd sitio
node build.mjs          # genera dist/
node serve.mjs          # http://127.0.0.1:8765/   (y /es/)
```

Requiere Node 18 o superior (hay 22). No hay `npm install`.

## Regenerar el material real (necesita la app corriendo y `data/real/`)

```bash
# 1) app en local:  .venv/Scripts/python.exe -m uvicorn app.main:app --port 8000
# 2) tramos de la app:   curl http://127.0.0.1:8000/api/tramos -o tramos.json
.venv/Scripts/python.exe -X utf8 sitio/tools/make_sheet.py tramos.json          # → sitio/src/sheet.svg
node sitio/tools/record_clip.mjs en  <carpeta>   &&   node sitio/tools/record_clip.mjs es <carpeta>
# capturas: Chrome sin cabeza a 1600×1000 de #/red/mapa, #/red/prioridad, #/red/zona → WebP en public/img/app-{map,priority,zone}-{en,es}.webp
node sitio/tools/capture_screens.mjs en <carpeta>  &&  node sitio/tools/capture_screens.mjs es <carpeta>   # condition-*.png y sections-*.png → app-{condition,sections}-{en,es}.webp (Pillow, calidad 80)
```

La hoja **no** dibuja comunidades por hogar, escuelas, la matriz INFORM ni el mapa de vulnerabilidad, y no colorea tramos por
condición porque ninguno está inspeccionado (la captura C de la app lo muestra: todo en gris, «No inspeccionado»). Las capturas excluyen Vulnerabilidad (INFORM). Los datos de la hoja y de las
capturas son derivados de datos abiertos de `data/real/`; **antes de confirmar en git, decide si esas imágenes derivadas
pueden vivir en el repositorio** (regla 3 de CLAUDE.md).

**Decisión de la autora (14-dic-2026): esas derivadas NO van en el repositorio** (`src/sheet.svg`, `public/img/app-*.webp` y `public/img/og-cover.png` están en `.gitignore`).
Consecuencia: **en un clon limpio, `node build.mjs` falla** (`ENOENT … src/sheet.svg`) hasta generarlas con los comandos de arriba desde la carpeta de datos del municipio
(`DATOS_DIR`/`MUNICIPIO`, ver `docs/19_DATOS_POR_MUNICIPIO.md`). Quien no tenga datos reales no puede reconstruir el sitio tal como está publicado; el código de
la plantilla sí es público.

## Publicar en Cloudflare (Worker con archivos estáticos)

Publicado el 10-dic-2026 como el Worker `trochahn`, conectado a `trochahn.com` y `www.trochahn.com`. Se subió **sin commit ni push**:
`sitio/deploy/` (`wrangler.jsonc`) apunta a `sitio/dist`; solo sirve archivos (con `_headers`, la 404 y `/es/`).

```bash
cd sitio/deploy
npm install && npm install-scripts approve esbuild workerd && npm rebuild esbuild workerd   # una vez
npx wrangler login                 # una vez; abre el navegador (Wrangler no reusa la sesión de la CLI cf)
npm run deploy                     # reconstruye con build.mjs y publica
```

Wrangler está fijado a 4.50.0 porque el Node local es 22.14 y las versiones nuevas piden 22.19. `cf deploy` (CLI beta) falló en
Windows con `spawn EFTYPE`, por eso se usa Wrangler. Tras cada cambio de contenido hay que volver a ejecutar `npm run deploy`.
Pendiente: redirigir `www` → `trochahn.com` (hoy ambos responden; el canónico es el apex).

## Google Search Console

1. Propiedad **Dominio** `trochahn.com`, verificada con el registro **TXT** en el DNS de Cloudflare.
2. Enviar `https://trochahn.com/sitemap.xml`.
3. Pedir la indexación de `https://trochahn.com/` y `https://trochahn.com/es/`.
4. Probar una URL con la *Prueba de resultados enriquecidos* para ver el JSON-LD.

## Pendientes tuyos (marcados a propósito)

- **Logo:** definitivo «Verde pino» desde dic 2026 (favicon.svg, favicon-32.png, logo.svg, apple-touch-icon.png, icon-192/512, img/og-cover.png). Para cambiarlo: reemplazar brand/trochahn-horizontal.svg y correr `node tools/make_logo.mjs`.
- **Tipografías:** el sitio usa pilas del sistema (serif tipo Charter/Palatino/Cambria) porque la CSP solo admite el mismo
  origen y no se descargó ninguna fuente. Si eliges una con licencia abierta, se aloja en `public/` y se enlaza con `@font-face`.
- **Atribuciones:** Copernicus DEM pide un texto de atribución vigente (`data/real/dem/FUENTE.json` dice VERIFICAR). Ajustar
  `hero.sources` en `src/content.mjs` cuando lo confirmes.
- **Correo:** `contact@trochahn.com` debe existir (Cloudflare Email Routing, reenviando a tu correo).
- **Clip real de campo:** el clip D es la app en uso, no material de campo. Cuando haya video de campo (con rostros y placas
  difuminados), se suma aparte.
- **Repositorio:** el sitio ya declara las licencias, pero no enlaza al repositorio; agregar el enlace cuando sea público.
- **Sin redes sociales ni nombre propio** a propósito. La pregunta «¿Quién está detrás?» es genérica.
- **Si cambia el estado del proyecto**, actualizar `aims.items`, `roadmap.items` y `hero.facts` en `src/content.mjs`
  (hoy: 412 tramos, 178 km, 0 inspeccionados, 0 parámetros verificados, 0 modelos entrenados). El sitio solo debe decir
  lo que el proyecto ya tiene (CLAUDE.md, «Estado real»).
