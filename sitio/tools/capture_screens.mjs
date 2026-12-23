// Captura pantallas de la app (Chrome sin cabeza + protocolo de depuración), sin datos personales.
//   node sitio/tools/capture_screens.mjs <en|es> <carpeta_de_salida> [pantalla ...]
// Pantallas: condition (mapa recoloreado por condición), sections (secciones típicas del tramo de estudio).
// Requiere la app corriendo en http://127.0.0.1:8000 y Chrome instalado. Salen PNG de 1600 x 1000; se pasan a WebP aparte.
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const lang = process.argv[2] === 'es' ? 'es' : 'en';
const out = process.argv[3];
const quiero = process.argv.slice(4);
mkdirSync(out, { recursive: true });
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const PORT = 9334;
const W = 1600, H = 1000;
const TRAMO = 'LEP-031-04000'; // punto de estudio de la prueba
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const chrome = spawn(CHROME, ['--headless=new', '--disable-gpu', `--remote-debugging-port=${PORT}`, `--window-size=${W},${H}`, `--user-data-dir=${join(out, 'perfil')}`, 'about:blank'], { stdio: 'ignore' });
let ws, id = 0;
const pend = new Map();
const send = (method, params = {}) => new Promise((res, rej) => { const i = ++id; pend.set(i, { res, rej }); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = (expression) => send('Runtime.evaluate', { expression, returnByValue: true });

const pantallas = {
  condition: async () => {
    await ev(`location.hash='#/red/mapa'; 1`);
    await sleep(6000);
    await ev(`(()=>{const t=['condition','condición'];const el=[...document.querySelectorAll('calcite-tab-title')].find(e=>t.includes((e.textContent||'').trim().toLowerCase()));if(el)el.click();return !!el})()`);
    await sleep(2500);
  },
  sections: async () => {
    await ev(`location.hash='#/red/secciones?tramo=${TRAMO}'; 1`);
    await sleep(7000);
  }
};

try {
  let tgt;
  for (let k = 0; k < 40 && !tgt; k++) {
    try { tgt = (await (await fetch(`http://127.0.0.1:${PORT}/json`)).json()).find((t) => t.type === 'page'); } catch { await sleep(300); }
  }
  ws = new WebSocket(tgt.webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { const p = pend.get(d.id); pend.delete(d.id); d.error ? p.rej(new Error(d.error.message)) : p.res(d.result); } };
  await send('Page.enable'); await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url: 'http://127.0.0.1:8000/' });
  await sleep(2500);
  await ev(`localStorage.setItem('idioma','${lang}'); localStorage.setItem('theme','dark'); location.reload(); 1`);
  await sleep(5000);
  for (const nombre of (quiero.length ? quiero : Object.keys(pantallas))) {
    await pantallas[nombre]();
    const r = await send('Page.captureScreenshot', { format: 'png' });
    writeFileSync(join(out, `${nombre}-${lang}.png`), Buffer.from(r.data, 'base64'));
    console.log(`${nombre}-${lang}.png`);
  }
} finally {
  try { ws && ws.close(); } catch {}
  chrome.kill();
}
