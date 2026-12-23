import { t } from "i18next";
import type { PuntoEstudio } from "../../api/types";
import { nf } from "../../lib/format";

/** Vacíos de información que pesan en una decisión: dónde falta inspección o red. */
export function datosQueFaltan(p: PuntoEstudio): string[] {
  const faltan: string[] = [];
  if (!p.tramos.length) faltan.push(t("inicio.faltan.sinTramos"));
  else if (p.indicadores?.tramos_sin_inspeccion) {
    faltan.push(t("inicio.faltan.sinInspeccion", { n: nf(p.indicadores.tramos_sin_inspeccion), total: nf(p.tramos.length) }));
  }
  return faltan;
}
