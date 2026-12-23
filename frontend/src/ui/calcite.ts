// Único lugar que conoce la librería Calcite (sistema de diseño de Esri; decisión de la autora del 3-dic-2026, a prueba): las piezas de `ui/` la usan
// desde aquí y las pantallas nunca la tocan. Cambiar de librería es cambiar `ui/`, no las pantallas.
// LICENCIA: Calcite no es código abierto; se usa bajo el contrato de Esri (Master License Agreement). Ver docs/09, ítem L1, antes de publicar el repositorio.
import "@esri/calcite-components/components/calcite-accordion";
import "@esri/calcite-components/components/calcite-accordion-item";
import "@esri/calcite-components/components/calcite-action";
import "@esri/calcite-components/components/calcite-button";
import "@esri/calcite-components/components/calcite-checkbox";
import "@esri/calcite-components/components/calcite-input-date-picker";
import "@esri/calcite-components/components/calcite-input-message";
import "@esri/calcite-components/components/calcite-input-number";
import "@esri/calcite-components/components/calcite-input-text";
import "@esri/calcite-components/components/calcite-label";
import "@esri/calcite-components/components/calcite-list";
import "@esri/calcite-components/components/calcite-link";
import "@esri/calcite-components/components/calcite-list-item";
import "@esri/calcite-components/components/calcite-loader";
import "@esri/calcite-components/components/calcite-menu";
import "@esri/calcite-components/components/calcite-menu-item";
import "@esri/calcite-components/components/calcite-navigation";
import "@esri/calcite-components/components/calcite-navigation-logo";
import "@esri/calcite-components/components/calcite-notice";
import "@esri/calcite-components/components/calcite-option";
import "@esri/calcite-components/components/calcite-panel";
import "@esri/calcite-components/components/calcite-popover";
import "@esri/calcite-components/components/calcite-progress";
import "@esri/calcite-components/components/calcite-segmented-control";
import "@esri/calcite-components/components/calcite-segmented-control-item";
import "@esri/calcite-components/components/calcite-select";
import "@esri/calcite-components/components/calcite-shell";
import "@esri/calcite-components/components/calcite-slider";
import "@esri/calcite-components/components/calcite-switch";
import "@esri/calcite-components/components/calcite-tab-nav";
import "@esri/calcite-components/components/calcite-tab-title";
import "@esri/calcite-components/components/calcite-table";
import "@esri/calcite-components/components/calcite-table-cell";
import "@esri/calcite-components/components/calcite-table-header";
import "@esri/calcite-components/components/calcite-table-row";
import "@esri/calcite-components/components/calcite-tabs";
import "@esri/calcite-components/components/calcite-text-area";
import { setAssetPath } from "@esri/calcite-components";
import "@esri/calcite-components/main.css";
import { type RefObject, useEffect, useRef } from "react";

// Íconos y textos de Calcite servidos desde la propia app (`npm run calcite:assets` los copia de node_modules): funciona sin internet.
setAssetPath(new URL("./calcite/", document.baseURI).href);

/**
 * React 18 no entiende los atributos booleanos de los elementos personalizados: `checked={false}` escribe checked="false", que Calcite lee como verdadero.
 * Esto deja solo los verdaderos, como atributo vacío (`checked=""`).
 */
export const booleanos = (valores: Record<string, boolean | undefined>): Record<string, string> =>
  Object.fromEntries(Object.entries(valores).filter(([, v]) => v).map(([k]) => [k, ""]));

/** Escucha un evento de un componente de Calcite (React 18 no conecta los eventos personalizados por sí solo). */
export function useEventoCalcite(ref: RefObject<HTMLElement | null>, evento: string, accion: (e: Event) => void) {
  const ultima = useRef(accion);
  ultima.current = accion;
  useEffect(() => {
    const el = ref.current;
    const alOcurrir = (e: Event) => ultima.current(e);
    el?.addEventListener(evento, alOcurrir);
    return () => el?.removeEventListener(evento, alOcurrir);
  }, [ref, evento]);
}

/** Mantiene una propiedad de un componente de Calcite igual al valor que manda React (Calcite guarda su propio valor al escribir; así el campo sigue siendo controlado). */
export function useSincronizar(ref: RefObject<HTMLElement | null>, propiedad: "value" | "checked", valor: string | number | boolean) {
  useEffect(() => {
    const el = ref.current as (HTMLElement & Record<string, unknown>) | null;
    if (el && el[propiedad] !== valor) el[propiedad] = valor;
  }, [ref, propiedad, valor]);
}
