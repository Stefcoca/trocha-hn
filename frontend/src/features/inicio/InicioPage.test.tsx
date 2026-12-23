import { cleanup, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { esperar, obtener, pulsar, rol } from "../../pruebas/calcite";
import { montar, porDefecto, punto, puntos } from "../../pruebas/montar";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const con = (...lista: ReturnType<typeof punto>[]) => ({ ...porDefecto(), "/api/proyectos": puntos(lista) });
const TITULO_P1 = "P-001 · Camino de P-001";

describe("Inicio: puntos de estudio", () => {
  it("lista cada punto con su ubicación y sus cifras de decisión", async () => {
    montar(con(punto("P-001"), punto("P-004")));
    expect(await screen.findByText(TITULO_P1)).toBeTruthy();
    expect(screen.getByText("P-004 · Camino de P-004")).toBeTruthy();
    expect(screen.getAllByText("RM05 · km 0.0–5.4 · 1 tramo").length).toBe(2);
    expect(screen.getAllByText("malo").length).toBe(2);
    expect(screen.getAllByText("Condición (44 de 100)").length).toBe(2);
    expect(screen.getAllByText("Población directa").length).toBe(2);
  });

  it("no promete seguimiento de obra ni de inversión: ni aprobaciones, ni fases, ni presupuesto, ni avance", async () => {
    montar(con(punto("P-001")));
    pulsar(await esperar("button", new RegExp(TITULO_P1)));
    const texto = document.body.textContent ?? "";
    for (const prohibido of [/presupuesto/i, /avance (físico|financiero)/i, /sobrecosto/i, /aprobaci/i, /construcci/i, /cierre/i, /\bG[1-7]\b/]) {
      expect(texto).not.toMatch(prohibido);
    }
  });

  it("aclara que las cifras son estimaciones del sistema y no miden avance ni inversión", async () => {
    montar(con(punto("P-001")));
    expect(await screen.findByText(/estimaciones del sistema con supuestos sin validar, sin fuente verificada/)).toBeTruthy();
  });

  it("sin puntos de estudio no deja la lista vacía sin explicación", async () => {
    montar(con());
    expect(await screen.findByText("Todavía no hay puntos de estudio registrados.")).toBeTruthy();
  });

  it("al elegir un punto muestra su detalle y un enlace para verlo", async () => {
    montar(con(punto("P-001")));
    const tarjeta = await esperar("button", new RegExp(TITULO_P1));
    expect(rol("link", "Ver el punto de estudio")).toBeNull();
    pulsar(tarjeta);
    expect(obtener("link", "Ver el punto de estudio").getAttribute("href")).toBe("/proyecto/P-001");
    expect(screen.getByText("Datos de maqueta")).toBeTruthy();
  });

  it("un cero real de tramos sin inspección se muestra como 0 y no como dato ausente", async () => {
    montar(con(punto("P-001")));
    pulsar(await esperar("button", new RegExp(TITULO_P1)));
    expect(screen.getByText("Tramos sin inspección").previousElementSibling?.textContent).toBe("0");
  });

  it("dice qué datos faltan cuando hay tramos sin inspección", async () => {
    const base = punto("P-004");
    montar(con({ ...base, indicadores: { ...base.indicadores!, tramos_sin_inspeccion: 1 } }));
    pulsar(await esperar("button", /P-004/));
    expect(screen.getByRole("list", { name: "Datos que faltan en P-004" }).textContent).toContain("1 de 1 tramos sin inspección");
  });

  it("un punto sin tramos en la red no inventa cifras: las deja en guion y lo dice", async () => {
    montar(con(punto("P-009", { tramos: [], indicadores: null })));
    pulsar(await esperar("button", /P-009/));
    expect(screen.getByRole("list", { name: "Datos que faltan en P-009" }).textContent).toContain("no hay tramos de la red");
    expect(screen.getAllByText("—").length).toBeGreaterThanOrEqual(3);
  });

  it("si falla un dato lo dice, no deja el mapa vacío sin explicación", async () => {
    montar({ ...porDefecto(), "/api/tramos": { falla: "red no disponible" } });
    expect(await screen.findByText(/No se pudieron leer los puntos de estudio: red no disponible/)).toBeTruthy();
  });
});
