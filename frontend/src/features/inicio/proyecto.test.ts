import { describe, expect, it } from "vitest";
import { punto } from "../../pruebas/montar";
import { datosQueFaltan } from "./proyecto";

describe("datosQueFaltan", () => {
  it("un punto completo no tiene vacíos", () => {
    expect(datosQueFaltan(punto("P-001"))).toEqual([]);
  });

  it("avisa los tramos sin inspección", () => {
    const base = punto("P-001");
    const p = { ...base, indicadores: { ...base.indicadores!, tramos_sin_inspeccion: 1 } };
    expect(datosQueFaltan(p)).toEqual(["1 de 1 tramos sin inspección"]);
  });

  it("avisa cuando no hay tramos de la red en ese rango", () => {
    expect(datosQueFaltan(punto("P-001", { tramos: [], indicadores: null }))).toEqual(["no hay tramos de la red en este rango de kilómetros"]);
  });
});
