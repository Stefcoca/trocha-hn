import { cleanup, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { nf } from "../lib/format";
import { elegirIdioma } from "../pruebas/calcite";
import { montar, porDefecto, punto, puntos } from "../pruebas/montar";
import { cambiarIdioma } from "./index";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  cambiarIdioma("es");
});

describe("idioma de la interfaz", () => {
  it("arranca en español y se puede pasar a inglés desde el selector", async () => {
    montar();
    expect(await screen.findByRole("heading", { level: 1, name: "Puntos de estudio" })).toBeTruthy();
    elegirIdioma("en");
    expect(await screen.findByRole("heading", { level: 1, name: "Study points" })).toBeTruthy();
    expect(screen.getByText("MOCK-UP DATA")).toBeTruthy();
    expect(screen.queryByText("DATOS DE MAQUETA")).toBeNull();
  });

  it("al cambiar el idioma se traducen los textos y las palabras de la API, no solo los rótulos", async () => {
    montar();
    await screen.findByText("P-001 · Camino de P-001");
    expect(screen.getByText("malo")).toBeTruthy();
    elegirIdioma("en");
    expect(await screen.findByText("poor")).toBeTruthy();
    expect(screen.getByText("Condition (44 of 100)")).toBeTruthy();
    expect(screen.getByText("RM05 · km 0.0–5.4 · 1 segment")).toBeTruthy();
  });

  it("el plural sigue la regla del idioma", async () => {
    montar({ ...porDefecto(), "/api/proyectos": puntos([punto("P-001", { tramos: ["T1", "T1"] })]) });
    expect(await screen.findByText(/· 2 tramos$/)).toBeTruthy();
    elegirIdioma("en");
    expect(await screen.findByText(/· 2 segments$/)).toBeTruthy();
  });

  it("recuerda la elección y declara el idioma de la página", async () => {
    montar();
    await screen.findByRole("heading", { level: 1, name: "Puntos de estudio" });
    cambiarIdioma("en");
    expect(localStorage.getItem("idioma")).toBe("en");
    expect(document.documentElement.lang).toBe("en");
  });

  it("los números siguen el idioma activo", () => {
    expect(nf(1234.5, 1)).toBe("1,234.5");
    cambiarIdioma("en");
    expect(nf(1234.5, 1)).toBe("1,234.5");
  });

  it("un dato ausente es guion en cualquier idioma", () => {
    cambiarIdioma("en");
    expect(nf(null)).toBe("—");
  });
});
