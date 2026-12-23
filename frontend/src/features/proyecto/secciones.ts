import type { Panorama } from "../../api/types";

/** Secciones del panorama de un punto de estudio, en el orden en que se leen. Su rótulo está en los textos: `punto.seccion.<valor>`. */
export const SECCIONES = ["resumen", "ficha", "condicion", "tratamiento", "clima", "terreno", "vista", "evidencia", "beneficiarios", "prioridad", "mantenimiento", "criterios"] as const;

export type ValorSeccion = (typeof SECCIONES)[number];

export const esSeccion = (valor: string | undefined): valor is ValorSeccion => SECCIONES.some((s) => s === valor);

/** Lo que recibe cada sección: los datos del punto y cómo volver a pedirlos si la sección cambia algo. */
export interface PropsSeccion {
  d: Panorama;
  recargar: () => void;
}
