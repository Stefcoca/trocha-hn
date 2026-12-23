// @vitest-environment node
/**
 * Reglas de la autora hechas ejecutable (ver frontend/CLAUDE.md). Si una falla, no se «arregla» el test: se corrige el código.
 */
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const SRC = fileURLToPath(new URL(".", import.meta.url));
const INDEX_HTML = join(SRC, "..", "index.html");

function archivos(carpeta: string): string[] {
  return readdirSync(carpeta, { withFileTypes: true }).flatMap((e) => {
    const ruta = join(carpeta, e.name);
    return e.isDirectory() ? archivos(ruta) : [ruta];
  });
}

const codigo = archivos(SRC).filter((r) => /\.(ts|tsx)$/.test(r) && !/\.test\.(ts|tsx)$/.test(r));
const enUi = (r: string) => r.startsWith(join(SRC, "ui"));
const enFeatures = (r: string) => r.startsWith(join(SRC, "features"));
const leer = (r: string) => readFileSync(r, "utf-8");

describe("reglas del front", () => {
  it("hay código que revisar (la prueba no es vacía)", () => {
    expect(codigo.length).toBeGreaterThan(5);
    expect(codigo.some(enUi) && codigo.some(enFeatures)).toBe(true);
  });

  it("los estilos viven solo en ui/: nada fuera de ui/ define estilos propios ni importa hojas de estilo", () => {
    const infractores = codigo.filter((r) => !enUi(r) && /style=|className=|import\s[^;]*["']\.{1,2}\/[^"']+\.css["']|import\s+["']\.{1,2}\/[^"']+\.css["']/.test(leer(r)));
    expect(infractores).toEqual([]);
    // Las hojas de estilo tampoco se escriben fuera de ui/.
    expect(archivos(SRC).filter((r) => r.endsWith(".css") && !enUi(r))).toEqual([]);
  });

  it("features/ solo compone piezas de ui/: no importa la librería de componentes directamente", () => {
    const infractores = codigo.filter((r) => enFeatures(r) && /@esri\/calcite-components|@carbon\/|leaflet/.test(leer(r)));
    expect(infractores).toEqual([]);
  });

  it("Fluent se retiró (corte 5 de la migración a Calcite): no queda en el código ni en las dependencias", () => {
    expect(codigo.filter((r) => /@fluentui|makeStyles|makeStaticStyles|mergeClasses/.test(leer(r)))).toEqual([]);
    expect(readFileSync(join(SRC, "..", "package.json"), "utf-8")).not.toMatch(/@fluentui/);
  });

  it("sin diálogos del navegador (alert, confirm, prompt): bloquean la pantalla y no se pueden traducir", () => {
    const infractores = codigo.filter((r) => /\b(?:window\.)?(?:alert|confirm|prompt)\(/.test(leer(r)));
    expect(infractores).toEqual([]);
  });

  it("estilo plano: sin degradados", () => {
    const infractores = [...codigo, INDEX_HTML].filter((r) => /gradient/i.test(leer(r)));
    expect(infractores).toEqual([]);
  });

  it("funciona sin internet: ni fuentes, ni estilos, ni scripts de otros sitios", () => {
    // Única excepción: el mapa base de OpenStreetMap, que es opcional (sin internet el mapa se ve igual, sobre fondo liso).
    const MAPA_BASE = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
    const infractores = [...codigo, INDEX_HTML].filter((r) => /https?:\/\//i.test(leer(r).replace(MAPA_BASE, "")));
    expect(infractores).toEqual([]);
    expect(codigo.filter((r) => leer(r).includes(MAPA_BASE))).toEqual([join(SRC, "ui", "MapView.tsx")]);
  });
});
