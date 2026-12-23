// API local de datos publicados de Trocha HN (Cloudflare Workers).
//
// D12 (15-dic-2026): por ahora NINGÚN dato es público. Este Worker no contiene datos: sirve lo que la puerta de
// publicación (scripts/publicar_api.py) dejó en public/data/ y que figura en public/data/publicado.json.
// Hoy ese registro está vacío, así que la API responde «no hay datos publicados».
//
// Reglas que no se rompen:
//  1. UNA SOLA PUERTA. Todo pasa por este Worker (wrangler.toml: run_worker_first). Un archivo que esté en la carpeta
//     pero no figure en publicado.json responde 404: estar en disco no basta para ser público.
//  2. Nunca se arma una ruta de disco con texto del visitante. Se busca el id (o la ruta) EXACTO en el registro y se
//     usa la ruta que el registro trae; si no coincide, 404.
//  3. Solo GET/HEAD/OPTIONS. Sin escritura, sin llamadas a Earth Engine ni a ningún servicio externo.
//  4. Siempre la fuente: cada dataset sale con su fuente, licencia, atribución y avisos de uso. Si falta, se dice.
//
// Diseñado a partir del prototipo «Datos Clima HN v0.2» (esqueleto de rutas, CORS y validación), sin sus datos de
// demostración ni sus capas de Earth Engine: esas esperan el proyecto de Google Cloud no comercial y la decisión D10/D11.

const REGISTRO = "/data/publicado.json";
const VERSION_REGISTRO = 1;
const ID = /^[a-z0-9_-]{1,60}\/[a-z0-9_.-]{1,80}$/;                 // «compartida/limites_admin_hn», «lepaterique/cauces»
const RUTA = /^[A-Za-z0-9_-]{1,60}\/[A-Za-z0-9_.-]{1,80}\/[A-Za-z0-9_.-]{1,120}$/;
const TIPOS = { json: "application/json", geojson: "application/geo+json", csv: "text/csv", txt: "text/plain",
  tif: "image/tiff", tiff: "image/tiff", gpkg: "application/geopackage+sqlite3" };

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") return conCors(new Response(null, { status: 204 }));
    if (request.method !== "GET" && request.method !== "HEAD") return error(405, "Solo se acepta GET.");
    try {
      return await ruta(new URL(request.url), request, env);
    } catch (e) {
      if (e instanceof ErrorRegistro) return error(500, "El registro de datos publicados no es válido; no se sirve nada. Vuelva a correr scripts/publicar_api.py --escribir.");
      return error(500, "Error interno.");
    }
  },
};

class ErrorRegistro extends Error {}

async function ruta(url, req, env) {
  let partes;
  try {
    partes = url.pathname.split("/").filter(Boolean).map(decodeURIComponent);
  } catch {
    return error(400, "Ruta mal escrita.");
  }
  if (partes.some((p) => p === "." || p === ".." || p.includes("\\") || p.includes("\0") || p.includes("/"))) {
    return error(400, "Ruta no válida.");
  }

  if (partes.length === 0 || (partes.length === 1 && partes[0] === "v1")) {
    return json(indice(url, await leerRegistro(env, req)));
  }

  if (partes[0] === "v1" && partes[1] === "datasets") {
    const reg = await leerRegistro(env, req);
    if (reg === null) return error(503, "Todavía no se ha generado el registro de datos publicados (scripts/publicar_api.py --escribir).");
    if (partes.length === 2) {
      return json({ n: reg.datasets.length, generado: reg.generado, datasets: reg.datasets.map((d) => resumen(d, url)),
        aviso: reg.datasets.length ? undefined : AVISO_VACIO });
    }
    if (partes.length === 4) {
      const d = reg.datasets.find((x) => x.id === `${partes[2]}/${partes[3]}`);
      return d ? json(resumen(d, url)) : error(404, "No existe ese dataset publicado. Mira /v1/datasets.");
    }
    return error(404, "Ruta no encontrada.");
  }

  if (partes[0] === "data") {
    const reg = await leerRegistro(env, req);
    if (reg === null) return error(404, "No hay datos publicados.");
    const pedida = partes.slice(1).join("/");
    if (pedida === "publicado.json") return json(reg);
    const d = reg.datasets.find((x) => x.ruta === pedida);
    if (!d) return error(404, "No hay datos publicados en esa ruta.");
    const r = await env.ASSETS.fetch(new Request(new URL(`/data/${d.ruta}`, req.url)));
    if (!r.ok) return error(r.status === 404 ? 404 : 502, "El registro lista este archivo pero no se pudo leer.");
    const ext = d.ruta.split(".").pop().toLowerCase();
    return conCors(new Response(r.body, { headers: { "content-type": TIPOS[ext] || "application/octet-stream",
      "cache-control": "public, max-age=300", "x-content-type-options": "nosniff" } }));
  }

  return error(404, "Ruta no encontrada. Mira /v1 para la lista.");
}

const AVISO_VACIO = "Por ahora ningún dato es público (decisión D12 de la autora). Esta API existe y se prueba en local; "
  + "marcar un dataset como publicable es una decisión posterior, dataset por dataset.";

function indice(url, reg) {
  const o = url.origin;
  const n = reg ? reg.datasets.length : 0;
  return {
    nombre: "Trocha HN: API local de datos publicados",
    version: "0.1",
    estado: reg === null ? "sin_generar" : n === 0 ? "sin_datos_publicados" : "con_datos",
    n_datasets: n,
    aviso: reg === null ? "Todavía no se ha corrido scripts/publicar_api.py --escribir." : n === 0 ? AVISO_VACIO : undefined,
    despliegue: "Solo local: no está desplegada en ningún servicio.",
    rutas: [`${o}/v1/datasets`, `${o}/v1/datasets/{carpeta}/{dataset}`, `${o}/data/publicado.json`, `${o}/data/{carpeta}/{dataset}/{archivo}`],
    nota: "Cada dataset lleva su fuente, licencia, atribución y avisos de uso: respétalos al reutilizarlo.",
  };
}

function resumen(d, url) {
  return { id: d.id, fuente: d.fuente ?? "sin fuente", institucion: d.institucion ?? null, fecha_descarga: d.fecha_descarga ?? null,
    licencia: d.licencia ?? "sin licencia declarada", licencia_salida: d.licencia_salida ?? null, redistribucion: d.redistribucion ?? null,
    atribucion: d.atribucion ?? null, uso: d.uso ?? null, avisos: d.avisos ?? [], bytes: d.bytes, sha256: d.sha256,
    descarga: `${url.origin}/data/${d.ruta}` };
}

// Lee y VALIDA el registro. null = aún no existe. Cualquier irregularidad = ErrorRegistro: es mejor no servir nada.
async function leerRegistro(env, req) {
  const r = await env.ASSETS.fetch(new Request(new URL(REGISTRO, req.url)));
  if (r.status === 404) return null;
  if (!r.ok) throw new ErrorRegistro("no se pudo leer");
  let reg;
  try { reg = await r.json(); } catch { throw new ErrorRegistro("no es JSON"); }
  if (!reg || reg.version !== VERSION_REGISTRO || !Array.isArray(reg.datasets)) throw new ErrorRegistro("forma desconocida");
  const vistos = new Set();
  for (const d of reg.datasets) {
    if (!d || typeof d.id !== "string" || !ID.test(d.id) || typeof d.ruta !== "string" || !RUTA.test(d.ruta)
      || !d.ruta.startsWith(d.id + "/") || d.ruta.includes("..") || vistos.has(d.id)) {
      throw new ErrorRegistro("entrada inválida");
    }
    vistos.add(d.id);
  }
  return reg;
}

function json(obj) {
  return conCors(new Response(JSON.stringify(obj), {
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "public, max-age=60", "x-content-type-options": "nosniff" } }));
}

function error(status, mensaje) {
  return conCors(new Response(JSON.stringify({ error: mensaje }), {
    status, headers: { "content-type": "application/json; charset=utf-8", "x-content-type-options": "nosniff" } }));
}

function conCors(r) {
  r.headers.set("access-control-allow-origin", "*");
  r.headers.set("access-control-allow-methods", "GET, HEAD, OPTIONS");
  return r;
}
