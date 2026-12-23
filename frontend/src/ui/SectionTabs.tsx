import type { MouseEvent } from "react";
import { booleanos } from "./calcite";
import { useAlHacerClicEnlace } from "./enlace";

export interface ItemNav {
  valor: string;
  etiqueta: string;
  ruta: string;
}

interface Props {
  items: ItemNav[];
  activo: string | undefined;
  etiqueta: string;
  /** Ranura del contenedor Calcite en que va (p. ej. «content-start» dentro de la navegación del encabezado). */
  ranura?: string;
}

/**
 * Menú de secciones que cambia de dirección: sirve para las de la app y para las de una pantalla. Cada opción es un enlace (`#/ruta`, la app usa
 * HashRouter), así que también abre en otra pestaña y el router cambia la pantalla sin código aparte.
 */
export function SectionTabs({ items, activo, etiqueta, ranura }: Props) {
  const alHacerClic = useAlHacerClicEnlace();
  return (
    <calcite-menu label={etiqueta} slot={ranura}>
      {items.map((i) => (
        <calcite-menu-item key={i.valor} text={i.etiqueta} href={`#${i.ruta}`} onClick={(e: MouseEvent) => alHacerClic(e, i.ruta)} {...booleanos({ active: i.valor === activo })} />
      ))}
    </calcite-menu>
  );
}
