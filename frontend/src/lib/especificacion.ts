import { t } from "i18next";
import type { Especificacion } from "../api/types";
import { nf } from "./format";

/** Una especificación escrita para leerse: «≥ 6 y ≤ 12», «> 20», «95 % del AASHTO T-99», «15». */
export function textoDeEspecificacion(s: Especificacion): string {
  if (s.valor !== undefined) return String(s.valor);
  if (s.pct !== undefined) return t("criterios.pctDe", { pct: nf(s.pct), ensayo: s.ensayo ?? "" });
  const partes: string[] = [];
  if (s.min !== undefined) partes.push(`${s.incluye_min === false ? ">" : "≥"} ${nf(s.min, Number.isInteger(s.min) ? 0 : 1)}`);
  if (s.max !== undefined) partes.push(`${s.incluye_max === false ? "<" : "≤"} ${nf(s.max, Number.isInteger(s.max) ? 0 : 1)}`);
  return partes.join(` ${t("criterios.y")} `);
}
