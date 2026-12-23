import { describe, expect, it } from "vitest";
import { lempiras, nf } from "./format";

describe("nf", () => {
  it("da formato de Honduras con los decimales pedidos", () => {
    expect(nf(1234.5, 1)).toBe("1,234.5");
    expect(nf(24374)).toBe("24,374");
  });

  it("un valor ausente se muestra como guion, no como cero", () => {
    expect(nf(null)).toBe("—");
    expect(nf(undefined)).toBe("—");
    expect(nf(Number.NaN)).toBe("—");
  });

  it("el cero real sí se muestra como cero", () => {
    expect(nf(0)).toBe("0");
  });
});

describe("lempiras", () => {
  it("abrevia desde un millón y no por debajo", () => {
    expect(lempiras(18_021_125)).toBe("L 18.02 M");
    expect(lempiras(950_000)).toBe("L 950,000");
  });

  it("sin dato es guion; un cero real es L 0", () => {
    expect(lempiras(null)).toBe("—");
    expect(lempiras(0)).toBe("L 0");
  });
});
