// @vitest-environment node
/**
 * Los textos de la interfaz viven en src/i18n/es.json y en.json (ver frontend/CLAUDE.md). Si una prueba falla, se corrigen los textos
 * o el código; no se relaja la prueba.
 */
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import en from "./i18n/en.json";
import es from "./i18n/es.json";

const SRC = fileURLToPath(new URL(".", import.meta.url));

function archivos(carpeta: string): string[] {
  return readdirSync(carpeta, { withFileTypes: true }).flatMap((e) => {
    const ruta = join(carpeta, e.name);
    return e.isDirectory() ? archivos(ruta) : [ruta];
  });
}

const codigo = archivos(SRC).filter((r) => /\.(ts|tsx)$/.test(r) && !/\.test\.(ts|tsx)$/.test(r));
const leer = (r: string) => readFileSync(r, "utf-8");

/** Claves hoja de un JSON anidado: {a:{b:"x"}} → ["a.b"]. */
function claves(objeto: object, prefijo = ""): string[] {
  return Object.entries(objeto).flatMap(([k, v]) => (typeof v === "object" && v !== null ? claves(v, `${prefijo}${k}.`) : [`${prefijo}${k}`]));
}
/** Las formas de plural (_one, _other) son una misma clave para quien la usa. */
const sinPlural = (clave: string) => clave.replace(/_(zero|one|two|few|many|other)$/, "");

const clavesEs = claves(es);
const clavesEn = claves(en);
const textoCodigo = codigo.map(leer).join("\n");
const usadasLiterales = new Set([...textoCodigo.matchAll(/\bt\(\s*"([\w.]+)"/g)].map((m) => m[1]));
const prefijosDinamicos = [...textoCodigo.matchAll(/\bt\(\s*`([\w.]+)\$\{/g)].map((m) => m[1]);

describe("textos de la interfaz", () => {
  it("español e inglés tienen exactamente las mismas claves (no queda nada sin traducir)", () => {
    expect([...clavesEn].sort()).toEqual([...clavesEs].sort());
  });

  it("ningún texto está vacío", () => {
    const vacios = [...clavesEs, ...clavesEn].filter((k) => k.length === 0);
    expect(vacios).toEqual([]);
    for (const idioma of [es, en]) {
      for (const clave of claves(idioma)) {
        const valor = clave.split(".").reduce<unknown>((o, k) => (o as Record<string, unknown>)[k], idioma);
        expect(String(valor).trim(), clave).not.toBe("");
      }
    }
  });

  it("toda clave que el código pide existe", () => {
    const existentes = new Set(clavesEs.map(sinPlural));
    const faltan = [...usadasLiterales].filter((k) => !existentes.has(k));
    expect(faltan).toEqual([]);
  });

  it("no hay textos huérfanos: cada texto lo usa el código", () => {
    const huerfanas = [...new Set(clavesEs.map(sinPlural))].filter((k) => !usadasLiterales.has(k) && !prefijosDinamicos.some((p) => k.startsWith(p)));
    expect(huerfanas).toEqual([]);
  });

  it("las pantallas no escriben texto a mano: todo sale de los archivos de idioma", () => {
    // Texto suelto entre etiquetas JSX («<b>Hola</b>») o en propiedades que se leen en pantalla («titulo="Hola"»).
    const entreEtiquetas = />\s*[^<>{}\s=;()&|][^<>{}=;]*[A-Za-zÁ-ú]{3}[^<>{}=;]*<\//;
    const propiedades = /\b(aria-label|title|titulo|descripcion|etiqueta|texto|pie|vista|placeholder|alt|label)="[^"{]*[A-Za-zÁ-ú]/;
    const infractores = codigo.filter((r) => r.endsWith(".tsx") && (entreEtiquetas.test(leer(r)) || propiedades.test(leer(r))));
    expect(infractores).toEqual([]);
  });
});
