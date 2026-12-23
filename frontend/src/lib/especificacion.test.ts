import { describe, expect, it } from "vitest";
import { cambiarIdioma } from "../i18n";
import { textoDeEspecificacion } from "./especificacion";

describe("textoDeEspecificacion", () => {
  it("un valor se escribe tal cual", () => {
    expect(textoDeEspecificacion({ valor: 15 })).toBe("15");
    expect(textoDeEspecificacion({ valor: "km terminado" })).toBe("km terminado");
  });

  it("un rango dice si los límites se incluyen o no", () => {
    expect(textoDeEspecificacion({ min: 6, max: 12 })).toBe("≥ 6 y ≤ 12");
    expect(textoDeEspecificacion({ max: 18, incluye_max: false })).toBe("< 18");
    expect(textoDeEspecificacion({ min: 20, incluye_min: false })).toBe("> 20");
  });

  it("un cero es un límite real, no un dato ausente", () => {
    expect(textoDeEspecificacion({ min: 0 })).toBe("≥ 0");
  });

  it("un porcentaje dice de qué ensayo", () => {
    expect(textoDeEspecificacion({ pct: 95, ensayo: "AASHTO T-99" })).toBe("95 % del AASHTO T-99");
  });

  it("sigue el idioma activo", () => {
    cambiarIdioma("en");
    expect(textoDeEspecificacion({ min: 5, max: 11 })).toBe("≥ 5 and ≤ 11");
    expect(textoDeEspecificacion({ pct: 95, ensayo: "AASHTO T-99" })).toBe("95 % of AASHTO T-99");
    cambiarIdioma("es");
  });
});
