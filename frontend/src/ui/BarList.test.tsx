import { cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { BarList } from "./BarList";

afterEach(cleanup);

describe("BarList", () => {
  it("calcite-progress mide de 0 a 100: la proporción de 0 a 1 se convierte, con tope en los extremos", () => {
    const { container } = render(
      <BarList
        etiqueta="Reparto"
        barras={[
          { etiqueta: "A", valor: "43 %", proporcion: 0.43 },
          { etiqueta: "B", valor: "100 %", proporcion: 1 },
          { etiqueta: "C", valor: "fuera de rango", proporcion: 1.5 },
          { etiqueta: "D", valor: "negativo", proporcion: -0.2 },
        ]}
      />,
    );
    const valores = [...container.querySelectorAll("calcite-progress")].map((p) => Number(p.getAttribute("value")));
    expect(valores).toEqual([43, 100, 100, 0]);
  });
});
