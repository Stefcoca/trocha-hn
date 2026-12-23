import { localeActual } from "../i18n";

const SIN_DATO = "—";

/** Número con el formato del idioma activo. Un valor ausente se muestra como «—», nunca como 0 (no se inventan datos). */
export function nf(valor: number | null | undefined, decimales = 0): string {
  if (valor == null || Number.isNaN(valor)) return SIN_DATO;
  return valor.toLocaleString(localeActual(), { minimumFractionDigits: decimales, maximumFractionDigits: decimales });
}

/** Lempiras: «L 18.02 M» desde un millón, «L 12,345» por debajo. Un valor ausente es «—». */
export function lempiras(valor: number | null | undefined): string {
  if (valor == null || Number.isNaN(valor)) return SIN_DATO;
  return valor >= 1_000_000 ? `L ${nf(valor / 1_000_000, 2)} M` : `L ${nf(valor)}`;
}
