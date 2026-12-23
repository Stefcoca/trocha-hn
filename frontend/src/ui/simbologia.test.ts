import { describe, expect, it } from "vitest";
import { COLOR_AGUA, COLOR_AMBIENTAL, COLOR_BRECHAS, COLOR_COBERTURA, RAMPA } from "./serie";
import { CAPAS_CON_ESTILO, COLORES_DE_CAPAS } from "./simbologia";

describe("simbología de las capas del mapa", () => {
  it("toda capa que el mapa puede dibujar tiene símbolo y color propios", () => {
    expect(CAPAS_CON_ESTILO.sort()).toEqual(
      ["amenazas", "areas_protegidas", "bosque", "cauces", "centros_salud", "comunidades", "escuelas", "limites_admin", "localidades", "otros_lugares", "puntos_interes", "zonas_productivas"].sort(),
    );
  });

  it("ninguna capa usa un color con el que se pintan los caminos, y solo los ríos usan el azul del agua", () => {
    const caminos = new Set([...RAMPA, ...Object.values(COLOR_AMBIENTAL), ...Object.values(COLOR_COBERTURA), ...Object.values(COLOR_BRECHAS)].map((c) => c.toLowerCase()));
    const agua = new Set(Object.values(COLOR_AGUA).map((c) => c.toLowerCase()));
    for (const { capa, color } of COLORES_DE_CAPAS) {
      expect(caminos.has(color.toLowerCase()), `${capa} ${color}`).toBe(false);
      expect(agua.has(color.toLowerCase()), `${capa} ${color}`).toBe(capa === "cauces");
    }
  });

  it("dos capas del mismo tema no comparten color (la forma y el color juntos las distinguen)", () => {
    const claros = COLORES_DE_CAPAS.filter((_, i) => i % 2 === 0).map((c) => c.color.toLowerCase());
    expect(new Set(claros).size).toBe(claros.length);
  });
});
