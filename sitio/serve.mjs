// Vista previa local de sitio/dist (aplica las mismas cabeceras de seguridad que Cloudflare, para ver si la CSP bloquea algo).
//   node build.mjs && node serve.mjs [puerto]
import { createServer } from 'node:http';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { dirname, extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';

const dist = join(dirname(fileURLToPath(import.meta.url)), 'dist');
const port = Number(process.argv[2] || 8765);
const embed = process.argv.includes('--embed'); // solo pruebas: permite ver el sitio dentro de un iframe de ancho fijo en /__vista?w=375
const TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.svg': 'image/svg+xml', '.txt': 'text/plain; charset=utf-8', '.xml': 'application/xml', '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.jpg': 'image/jpeg', '.png': 'image/png', '.mp4': 'video/mp4', '.webm': 'video/webm' };

const headers = {};
const hf = join(dist, '_headers');
if (existsSync(hf)) {
  let inAll = false;
  for (const line of readFileSync(hf, 'utf8').split(/\r?\n/)) {
    if (/^\S/.test(line)) { inAll = line.trim() === '/*'; continue; }
    const m = inAll && line.match(/^\s+([^:]+):\s*(.+)$/);
    if (m) headers[m[1]] = m[2];
  }
}

if (embed) { delete headers['X-Frame-Options']; headers['Content-Security-Policy'] = headers['Content-Security-Policy'].replace("frame-ancestors 'none'", "frame-ancestors 'self'"); }

createServer((req, res) => {
  if (embed && req.url.startsWith('/__vista')) {
    const q = new URL(req.url, 'http://x').searchParams, w = Number(q.get('w') || 375), src = (q.get('src') || '/').replace(/[^a-z0-9/_#.-]/gi, '');
    res.writeHead(200, { 'Content-Type': TYPES['.html'] }).end('<!doctype html><body style="margin:0;background:#888"><iframe src="' + src + '" style="width:' + w + 'px;height:100vh;border:0;display:block;margin:0 auto;background:#fff"></iframe>');
    return;
  }
  let p = decodeURIComponent(req.url.split('?')[0]);
  if (p.endsWith('/')) p += 'index.html';
  let file = normalize(join(dist, p));
  if (!file.startsWith(dist)) { res.writeHead(403).end(); return; }
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, 'index.html');
  if (!existsSync(file)) {
    res.writeHead(404, { 'Content-Type': TYPES['.html'], ...headers }).end(readFileSync(join(dist, '404.html')));
    return;
  }
  res.writeHead(200, { 'Content-Type': TYPES[extname(file)] || 'application/octet-stream', ...headers }).end(readFileSync(file));
}).listen(port, '127.0.0.1', () => console.log(`http://127.0.0.1:${port}/  (Ctrl+C para detener)`));
