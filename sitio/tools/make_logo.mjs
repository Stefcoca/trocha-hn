// Genera src/logo.mjs (logo en línea para cabecera y pie) a partir del
// logo definitivo «Verde pino» exportado de Figma: brand/trochahn-horizontal.svg.
// Cada trazo recibe una clase para que tome los colores del tema (styles.css):
//   lg-detail  elipse y línea discontinua del camino (ámbar)
//   lg-pin     pin con la T recortada (verde)
//   lg-word    «Trocha» (tinta)
//   lg-hn      «HN» (verde)
// Uso: node tools/make_logo.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const src = readFileSync(join(root, 'brand', 'trochahn-horizontal.svg'), 'utf8')
  .replace(/<metadata>[\s\S]*?<\/metadata>/g, '');
const viewBox = src.match(/viewBox="([^"]+)"/)[1];
const [, , w, h] = viewBox.split(/\s+/).map(Number);

let pinSeen = false;
const body = [...src.matchAll(/<path([^>]*)\/>/g)].map(([, a]) => {
  let cls;
  if (/stroke="#B8720F"/i.test(a)) cls = 'lg-detail';
  else if (/fill="#161A17"/i.test(a)) cls = 'lg-word';
  else if (/fill="#1E5B3C"/i.test(a)) { cls = pinSeen ? 'lg-hn' : 'lg-pin'; pinSeen = true; }
  else throw new Error('Trazo sin rol: ' + a.slice(0, 60));
  const d = a.match(/ d="([^"]+)"/)[1];
  const sw = a.match(/stroke-width="([^"]+)"/);
  return `<path class="${cls}"${sw ? ` stroke-width="${sw[1]}"` : ''} d="${d}"/>`;
}).join('');

const out = `// Generado por tools/make_logo.mjs desde brand/trochahn-horizontal.svg. No se edita a mano.
export const LOGO_VIEWBOX = ${JSON.stringify(viewBox)};
export const LOGO_RATIO = ${(w / h).toFixed(4)};
export const LOGO_BODY = ${JSON.stringify(body)};
`;
writeFileSync(join(root, 'src', 'logo.mjs'), out);
console.log('src/logo.mjs listo', viewBox);
