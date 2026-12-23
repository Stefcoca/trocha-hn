import { describe, expect, it } from "vitest";
import { anillosDe, limitesDe, trazosDe } from "./geo";

const cuadro: [number, number][] = [
  [-88, 14],
  [-87, 14],
  [-87, 15],
  [-88, 14],
];

describe("anillosDe", () => {
  it("de un polígono toma el contorno exterior y deja los huecos", () => {
    const hueco = [
      [-87.6, 14.2],
      [-87.5, 14.2],
      [-87.6, 14.3],
    ];
    expect(anillosDe({ type: "Polygon", coordinates: [cuadro, hueco] })).toEqual([cuadro]);
  });

  it("de un multipolígono da un contorno por parte", () => {
    expect(anillosDe({ type: "MultiPolygon", coordinates: [[cuadro], [cuadro]] })).toHaveLength(2);
  });

  it("una geometría que no es superficie no da contornos", () => {
    expect(anillosDe({ type: "Point", coordinates: [-87, 14] })).toEqual([]);
    expect(anillosDe({ type: "Polygon", coordinates: [] })).toEqual([]);
  });
});

describe("limitesDe", () => {
  it("devuelve [[sur, oeste], [norte, este]]", () => {
    expect(limitesDe([cuadro])).toEqual([
      [14, -88],
      [15, -87],
    ]);
  });

  it("sin puntos no inventa límites", () => {
    expect(limitesDe([])).toBeNull();
  });
});

describe("trazosDe", () => {
  it("una línea da un trazo y varias líneas, uno por línea", () => {
    expect(trazosDe({ type: "LineString", coordinates: cuadro })).toEqual([cuadro]);
    expect(trazosDe({ type: "MultiLineString", coordinates: [cuadro, cuadro] })).toHaveLength(2);
  });

  it("una superficie no da trazos", () => {
    expect(trazosDe({ type: "Polygon", coordinates: [cuadro] })).toEqual([]);
  });
});
