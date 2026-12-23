// Pruebas del Worker sin Cloudflare: simulan env.ASSETS leyendo una carpeta local. Todo con datos SINTÉTICOS (nunca data/real).
//   cd api && node --test test/worker.test.mjs
// Con API_DATA_DIR=<carpeta que dejó scripts/publicar_api.py> también corre la prueba de punta a punta (tests/test_api_worker.py la lanza).
import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdtemp, mkdir, writeFile, readFile, readdir } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import api from "../src/index.js";

// env.ASSETS falso: /data/x → <dir>/x. Como Cloudflare, responde 404 si no existe.
function entorno(dir) {
  return { ASSETS: { async fetch(req) {
    const rel = decodeURIComponent(new URL(req.url).pathname).replace(/^\/data\//, "");
    try { return new Response(await readFile(path.join(dir, rel)), { status: 200 }); } catch { return new Response("no", { status: 404 }); }
  } } };
}
const pedir = (env, p, init) => api.fetch(new Request("https://prueba.local" + p, init), env);
const sha = (txt) => createHash("sha256").update(txt).digest("hex");

async function carpeta(datasets = null, extras = {}) {
  const dir = await mkdtemp(path.join(tmpdir(), "trocha-api-"));
  const poner = async (rel, txt) => { await mkdir(path.dirname(path.join(dir, rel)), { recursive: true }); await writeFile(path.join(dir, rel), txt); };
  if (datasets !== null) {
    const entradas = [];
    for (const d of datasets) {
      await poner(d.ruta, d.contenido);
      entradas.push({ id: d.id, ruta: d.ruta, bytes: d.contenido.length, sha256: sha(d.contenido), fuente: "Fuente de prueba", institucion: "Institución de prueba",
        fecha_descarga: "2026-12-01", licencia: "CC BY 4.0", licencia_salida: "CC BY 4.0", redistribucion: "con_atribucion", atribucion: "Atribución de prueba",
        uso: "no_comercial", avisos: ["uso gratuito solo no comercial"] });
    }
    await poner("publicado.json", JSON.stringify({ version: 1, generado: "2026-12-16T00:00:00+00:00", datasets: entradas }));
  }
  for (const [rel, txt] of Object.entries(extras)) await poner(rel, txt);
  return dir;
}
const CAUCES = { id: "muni/cauces", ruta: "muni/cauces/cauces.geojson", contenido: '{"type":"FeatureCollection","features":[]}' };

// ---------- D12: nada público ----------
test("sin registro generado: el índice lo dice y no se sirve ningún dato", async () => {
  const env = entorno(await carpeta(null, { "muni/cauces/cauces.geojson": "{}" }));
  let r = await pedir(env, "/v1"); const j = await r.json();
  assert.equal(r.status, 200); assert.equal(j.estado, "sin_generar"); assert.equal(j.n_datasets, 0);
  assert.equal((await pedir(env, "/v1/datasets")).status, 503);
  assert.equal((await pedir(env, "/data/muni/cauces/cauces.geojson")).status, 404);
});

test("registro vacío (D12): cero datasets, lo dice con claridad y no sale ni un archivo", async () => {
  const env = entorno(await carpeta([]));
  let r = await pedir(env, "/v1"); let j = await r.json();
  assert.equal(j.estado, "sin_datos_publicados"); assert.equal(j.n_datasets, 0); assert.match(j.aviso, /D12/);
  r = await pedir(env, "/v1/datasets"); j = await r.json();
  assert.equal(j.n, 0); assert.deepEqual(j.datasets, []);
  r = await pedir(env, "/data/publicado.json"); j = await r.json();
  assert.deepEqual(j.datasets, []);
});

test("un archivo que está en disco pero NO figura en el registro no sale (aunque esté al lado de uno publicado)", async () => {
  const dir = await carpeta([CAUCES], { "muni/cauces/FUENTE.json": '{"privado":true}', "muni/proyectos/proyectos.json": "[]", "muni/inform/matriz.csv": "a,b" });
  const env = entorno(dir);
  for (const p of ["/data/muni/cauces/FUENTE.json", "/data/muni/proyectos/proyectos.json", "/data/muni/inform/matriz.csv",
    "/v1/datasets/muni/proyectos", "/v1/datasets/muni/inform"]) {
    assert.equal((await pedir(env, p)).status, 404, p);
  }
  const lista = await (await pedir(env, "/v1/datasets")).json();
  assert.deepEqual(lista.datasets.map((d) => d.id), ["muni/cauces"]);
});

// ---------- lo que sí está publicado ----------
test("un dataset publicado sale con su fuente, licencia, atribución y avisos, y su archivo es idéntico", async () => {
  const env = entorno(await carpeta([CAUCES]));
  let r = await pedir(env, "/v1/datasets/muni/cauces"); let j = await r.json();
  assert.equal(r.status, 200);
  assert.equal(j.fuente, "Fuente de prueba"); assert.equal(j.licencia, "CC BY 4.0"); assert.equal(j.atribucion, "Atribución de prueba");
  assert.deepEqual(j.avisos, ["uso gratuito solo no comercial"]); assert.equal(j.sha256, sha(CAUCES.contenido));
  assert.equal(j.descarga, "https://prueba.local/data/muni/cauces/cauces.geojson");
  r = await pedir(env, "/data/muni/cauces/cauces.geojson");
  assert.equal(r.status, 200); assert.equal(await r.text(), CAUCES.contenido);
  assert.equal(r.headers.get("content-type"), "application/geo+json"); assert.equal(r.headers.get("x-content-type-options"), "nosniff");
  assert.equal(r.headers.get("access-control-allow-origin"), "*");
});

test("lo que el registro no declara se dice, no se inventa (sin fuente, sin licencia)", async () => {
  const dir = await carpeta([]);
  await writeFile(path.join(dir, "publicado.json"), JSON.stringify({ version: 1, datasets: [{ id: "muni/cauces", ruta: "muni/cauces/c.json", bytes: 2, sha256: "x" }] }));
  const j = await (await pedir(entorno(dir), "/v1/datasets/muni/cauces")).json();
  assert.equal(j.fuente, "sin fuente"); assert.equal(j.licencia, "sin licencia declarada");
});

// ---------- seguridad ----------
test("rutas con .. o barras raras nunca devuelven datos", async () => {
  const env = entorno(await carpeta([CAUCES], { "secreto.txt": "no" }));
  for (const p of ["/data/../secreto.txt", "/data/%2e%2e/secreto.txt", "/data/muni/cauces/..%2f..%2fsecreto.txt", "/data/muni%2fcauces%2fcauces.geojson",
    "/data/muni/cauces/cauces.geojson%00", "/v1/datasets/..%2f..%2fsecreto/txt", "/v1/datasets/muni%5Ccauces", "/data//muni/cauces/..//cauces.geojson"]) {
    const r = await pedir(env, p);
    assert.ok(r.status >= 400, `${p} → ${r.status}`);
  }
});

test("solo GET/HEAD/OPTIONS", async () => {
  const env = entorno(await carpeta([CAUCES]));
  for (const m of ["POST", "PUT", "DELETE", "PATCH"]) assert.equal((await pedir(env, "/v1/datasets", { method: m })).status, 405, m);
  const r = await pedir(env, "/v1/datasets", { method: "OPTIONS" });
  assert.equal(r.status, 204); assert.match(r.headers.get("access-control-allow-methods"), /GET/);
});

test("un registro dañado o con rutas sospechosas no sirve NADA (error 500 sin detalles)", async () => {
  const malos = [
    { version: 2, datasets: [] },                                                                                  // versión desconocida
    { version: 1, datasets: [{ id: "muni/cauces", ruta: "../secreto.txt" }] },                                     // fuera de la carpeta
    { version: 1, datasets: [{ id: "muni/cauces", ruta: "otra/carpeta/x.json" }] },                               // la ruta no cuelga del id
    { version: 1, datasets: [{ id: "muni/cauces", ruta: "muni/cauces/..%2fx.json" }] },
    { version: 1, datasets: [{ id: "Muni/Cauces", ruta: "Muni/Cauces/x.json" }] },                                // id mal formado
    { version: 1, datasets: [{ id: "muni/cauces", ruta: "muni/cauces/a.json" }, { id: "muni/cauces", ruta: "muni/cauces/b.json" }] }, // id repetido
    { version: 1 },
  ];
  for (const reg of malos) {
    const dir = await carpeta(null, { "secreto.txt": "no", "muni/cauces/a.json": "{}" });
    await writeFile(path.join(dir, "publicado.json"), JSON.stringify(reg));
    const env = entorno(dir);
    for (const p of ["/v1", "/v1/datasets", "/data/muni/cauces/a.json", "/data/publicado.json"]) {
      const r = await pedir(env, p); const t = await r.text();
      assert.equal(r.status, 500, `${JSON.stringify(reg)} ${p}`); assert.doesNotMatch(t, /secreto|\.\./);
    }
  }
  const dir = await carpeta(null); await writeFile(path.join(dir, "publicado.json"), "{no es json");
  assert.equal((await pedir(entorno(dir), "/v1/datasets")).status, 500);
});

test("rutas desconocidas = 404", async () => {
  const env = entorno(await carpeta([CAUCES]));
  for (const p of ["/v1/no-existe", "/v1/datasets/muni", "/v1/datasets/muni/cauces/extra", "/otra", "/index.html"]) assert.equal((await pedir(env, p)).status, 404, p);
});

// ---------- de punta a punta con lo que dejó la puerta de Python (solo si API_DATA_DIR) ----------
test("con la carpeta real de la puerta: lista exactamente el registro, cada archivo coincide con su sha256 y nada más sale", { skip: !process.env.API_DATA_DIR }, async () => {
  const dir = process.env.API_DATA_DIR, env = entorno(dir);
  const reg = JSON.parse(await readFile(path.join(dir, "publicado.json"), "utf8"));
  const lista = await (await pedir(env, "/v1/datasets")).json();
  assert.deepEqual(lista.datasets.map((d) => d.id).sort(), reg.datasets.map((d) => d.id).sort());
  for (const d of reg.datasets) {
    const r = await pedir(env, `/data/${d.ruta}`);
    assert.equal(r.status, 200, d.ruta);
    assert.equal(createHash("sha256").update(Buffer.from(await r.arrayBuffer())).digest("hex"), d.sha256);
  }
  // todo lo demás que haya en la carpeta (incluido lo que no sea del registro) debe dar 404
  const registrados = new Set(reg.datasets.map((d) => d.ruta));
  const todos = (await readdir(dir, { recursive: true, withFileTypes: true })).filter((e) => e.isFile())
    .map((e) => path.relative(dir, path.join(e.parentPath, e.name)).split(path.sep).join("/"));
  for (const rel of todos) {
    if (rel === "publicado.json" || registrados.has(rel)) continue;
    assert.equal((await pedir(env, `/data/${rel}`)).status, 404, rel);
  }
  if (process.env.API_ESPERA_N !== undefined) assert.equal(reg.datasets.length, Number(process.env.API_ESPERA_N));
});
