import { describe, expect, it } from "vitest";
import { meta } from "../pruebas/montar";
import { categoriaDeCondicion, etiquetaDeCondicion } from "./condicion";
import { capitalizar, termino } from "./termino";

const categorias = meta().categorias_condicion;

describe("categoriaDeCondicion", () => {
  it("dice la categoría en palabras", () => {
    expect(categoriaDeCondicion(43.9, categorias)).toBe("malo");
    expect(categoriaDeCondicion(70, categorias)).toBe("bueno");
  });

  it("sin inspección no inventa un valor", () => {
    expect(categoriaDeCondicion(null, categorias)).toBe("sin inspección");
    expect(etiquetaDeCondicion(null)).toBe("Condición");
  });

  it("un cero real es muy malo, no ausente", () => {
    expect(categoriaDeCondicion(0, categorias)).toBe("muy malo");
    expect(etiquetaDeCondicion(0)).toBe("Condición (0 de 100)");
  });

  it("la etiqueta lleva el índice", () => {
    expect(etiquetaDeCondicion(43.9)).toBe("Condición (44 de 100)");
  });
});

describe("termino", () => {
  it("presenta las palabras de la API en el idioma activo", () => {
    expect(capitalizar(termino("muy_malo"))).toBe("Muy malo");
    expect(capitalizar(termino("sin_dato"))).toBe("Sin inspección");
  });

  it("una palabra que no conoce se muestra tal cual, sin guiones bajos", () => {
    expect(termino("categoria_nueva")).toBe("categoria nueva");
  });
});
