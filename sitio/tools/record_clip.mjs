// Graba un clip corto de la app en uso (Chrome sin cabeza + protocolo de depuración). Sin audio, sin datos personales.
//   node sitio/tools/record_clip.mjs <en|es> <carpeta_de_salida>
// Requiere la app corriendo en http://127.0.0.1:8000 y Chrome instalado. Los fotogramas se ensamblan después (assemble_clip.py).
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const lang = process.argv[2] === 'es' ? 'es' : 'en';
const out = process.argv[3];
mkdirSync(out, { recursive: true });
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const PORT = 9333;
const W = 1280, H = 800;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const chrome = spawn(CHROME, ['--headless=new', '--disable-gpu', `--remote-debugging-port=${PORT}`, `--window-size=${W},${H}`, `--user-data-dir=${join(out, 'perfil')}`, 'about:blank'], { stdio: 'ignore' });
let ws, id = 0;
const pend = new Map();
const send = (method, params = {}) => new Promise((res, rej) => { const i = ++id; pend.set(i, { res, rej }); ws.send(JSON.stringify({ id: i, method, params })); });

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
  await send('Runtime.evaluate', { expression: `localStorage.setItem('idioma','${lang}'); localStorage.setItem('theme','dark'); location.hash='#/red/mapa'; location.reload();` });
  await sleep(6000);

  let n = 0;
  const frame = async () => {
    const r = await send('Page.captureScreenshot', { format: 'png' });
    writeFileSync(join(out, `f${String(n++).padStart(3, '0')}.png`), Buffer.from(r.data, 'base64'));
  };
  const hold = async (k, gap = 90) => { for (let i = 0; i < k; i++) { await frame(); await sleep(gap); } };
  const clickText = (sel, texts) => send('Runtime.evaluate', { expression: `(()=>{const t=${JSON.stringify(texts)};const el=[...document.querySelectorAll(${JSON.stringify(sel)})].find(e=>t.some(x=>(e.textContent||'').trim().toLowerCase()===x));if(el){el.click();return true}return false})()` });
  const wheel = (x, y, dy) => send('Input.dispatchMouseEvent', { type: 'mouseWheel', x, y, deltaX: 0, deltaY: dy });

  await hold(8);
  for (const names of [['condition', 'condición'], ['risk', 'riesgo'], ['environmental', 'ambiental'], ['priority', 'prioridad']]) {
    await clickText('calcite-tab-title', names);
    await hold(8);
  }
  // acercar el mapa sobre la red y volver
  for (let i = 0; i < 3; i++) { await wheel(560, 300, -100); await hold(4); }
  await hold(6);
  for (let i = 0; i < 3; i++) { await wheel(560, 300, 100); await hold(3); }
  await hold(6);
  console.log(`fotogramas: ${n}`);
} finally {
  try { ws && ws.close(); } catch {}
  chrome.kill();
}
