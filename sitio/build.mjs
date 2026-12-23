// Genera el sitio estático en sitio/dist (sin dependencias, solo Node 18+).
//   node build.mjs            → construye
// En Cloudflare Pages: directorio raíz «sitio», comando «node build.mjs», salida «dist».
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { CONTENT, SITE } from './src/content.mjs';
import { render404, renderPage } from './src/template.mjs';

const root = dirname(fileURLToPath(import.meta.url));
const pub = join(root, 'public');
const dist = join(root, 'dist');
const HASHED = ['styles.css', 'theme.js', 'app.js'];

rmSync(dist, { recursive: true, force: true });
mkdirSync(join(dist, 'assets'), { recursive: true });
cpSync(pub, dist, { recursive: true, filter: (src) => !HASHED.some((f) => src === join(pub, f)) });

// Los archivos de código llevan huella en el nombre: caché de un año sin riesgo de servir uno viejo.
const assets = {};
// Retardos escalonados de las curvas de nivel (la CSP no admite style en línea, así que se generan como reglas).
const retardos = (() => {
  let css = '\n/* generado por build.mjs: la hoja se dibuja de la curva más baja a la más alta */\n@media (prefers-reduced-motion: no-preference) {\n';
  for (let i = 1; i <= 80; i++) css += `.js .sh-minor path:nth-child(${i}) { animation-delay: ${i * 22}ms; }\n`;
  for (let i = 1; i <= 30; i++) css += `.js .sh-index path:nth-child(${i}) { animation-delay: ${i * 110}ms; }\n`;
  return css + '}\n';
})();

for (const f of HASHED) {
  const body = f === 'styles.css' ? Buffer.concat([readFileSync(join(pub, f)), Buffer.from(retardos)]) : readFileSync(join(pub, f));
  const hash = createHash('sha1').update(body).digest('hex').slice(0, 8);
  const name = f.replace(/(\.[a-z]+)$/, `.${hash}$1`);
  writeFileSync(join(dist, 'assets', name), body);
  assets[f.split('.')[0] === 'styles' ? 'css' : f.split('.')[0]] = name;
}

const date = new Date();
const ctx = {
  assets, date,
  hasOg: existsSync(join(pub, 'img', 'og-cover.png')),
  hasTouch: existsSync(join(pub, 'apple-touch-icon.png'))
};

writeFileSync(join(dist, 'index.html'), renderPage(CONTENT.en, ctx));
mkdirSync(join(dist, 'es'), { recursive: true });
writeFileSync(join(dist, 'es', 'index.html'), renderPage(CONTENT.es, ctx));
writeFileSync(join(dist, '404.html'), render404(ctx));

const iso = date.toISOString().slice(0, 10);
const alt = `    <xhtml:link rel="alternate" hreflang="en" href="${SITE.url}/"/>\n    <xhtml:link rel="alternate" hreflang="es" href="${SITE.url}/es/"/>\n    <xhtml:link rel="alternate" hreflang="x-default" href="${SITE.url}/"/>`;
writeFileSync(join(dist, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
  <url>
    <loc>${SITE.url}/</loc>
    <lastmod>${iso}</lastmod>
${alt}
  </url>
  <url>
    <loc>${SITE.url}/es/</loc>
    <lastmod>${iso}</lastmod>
${alt}
  </url>
</urlset>
`);

console.log(`Sitio generado en ${dist}`);
console.log(`  og-cover: ${ctx.hasOg ? 'sí' : 'no'} · apple-touch-icon: ${ctx.hasTouch ? 'sí' : 'no'}`);
