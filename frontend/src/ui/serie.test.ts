import { describe, expect, it } from "vitest";
import { COLOR_AGUA, COLOR_AMBIENTAL, COLOR_BRECHAS, COLOR_COBERTURA, RAMPA } from "./serie";

describe("color del agua en el mapa", () => {
  it("no se parece a ningún color con el que se pintan los caminos (rampa de prioridad, tamizaje, cobertura y brechas)", () => {
    const caminos = new Set([...RAMPA, ...Object.values(COLOR_AMBIENTAL), ...Object.values(COLOR_COBERTURA), ...Object.values(COLOR_BRECHAS)].map((c) => c.toLowerCase()));
    for (const agua of Object.values(COLOR_AGUA)) expect(caminos.has(agua.toLowerCase())).toBe(false);
  });
});
