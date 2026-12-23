import { useRef } from "react";
import { useTranslation } from "react-i18next";
import { IDIOMAS, cambiarIdioma, type Idioma } from "../i18n";
import { booleanos, useEventoCalcite } from "./calcite";

/** Cambia el idioma de la interfaz. Cada opción se rotula con su propio idioma, para encontrarla aunque no se lea el actual. */
export function SelectorIdioma() {
  const { t, i18n } = useTranslation();
  const ref = useRef<HTMLElement>(null);
  useEventoCalcite(ref, "calciteSegmentedControlChange", (e) => cambiarIdioma((e.target as HTMLElement & { value: Idioma }).value));
  return (
    <calcite-segmented-control ref={ref} label={t("app.idioma")} scale="s">
      {IDIOMAS.map((idioma: Idioma) => (
        <calcite-segmented-control-item key={idioma} value={idioma} lang={idioma} {...booleanos({ checked: i18n.language === idioma })}>
          {idioma.toUpperCase()}
        </calcite-segmented-control-item>
      ))}
    </calcite-segmented-control>
  );
}
