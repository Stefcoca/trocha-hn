import { cleanup, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { descripcionMarca } from "./pruebas/calcite";
import { meta, montar, porDefecto } from "./pruebas/montar";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("App", () => {
  it("con datos de maqueta muestra siempre el banner", async () => {
    montar();
    expect(await screen.findByText("DATOS DE MAQUETA")).toBeTruthy();
  });

  it("con datos reales no muestra el banner de maqueta", async () => {
    montar({ ...porDefecto(), "/api/meta": meta(false) });
    await screen.findByRole("heading", { level: 1, name: "Puntos de estudio" });
    expect(screen.queryByText("DATOS DE MAQUETA")).toBeNull();
  });

  it("resume la red en el encabezado con formato de Honduras", async () => {
    montar();
    await screen.findByRole("heading", { level: 1, name: "Puntos de estudio" });
    expect(descripcionMarca()).toBe("53.4 km · 107 tramos · 24,374 hab.");
  });

  it("si la API falla lo dice, no deja la pantalla vacía", async () => {
    montar({ ...porDefecto(), "/api/meta": { falla: "sin datos" } });
    expect(await screen.findByText(/No se pudieron leer los puntos de estudio: sin datos/)).toBeTruthy();
  });

  it("una vista de Red general desconocida vuelve al mapa", async () => {
    montar(porDefecto(), "/red/inventada");
    expect(await screen.findByRole("heading", { level: 1, name: "Mapa" })).toBeTruthy();
  });
});
