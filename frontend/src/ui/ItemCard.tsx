import { useEffect, useRef, type ReactNode } from "react";
import { booleanos, useEventoCalcite } from "./calcite";
import estilos from "./ItemCard.module.css";

interface Props {
  titulo: string;
  subtitulo?: string;
  /** Color con el que se identifica en el mapa. */
  color?: string;
  seleccionado: boolean;
  onSeleccionar: () => void;
  onResaltar?: (activo: boolean) => void;
  /** Siempre visible, bajo el título. */
  resumen?: ReactNode;
  /** Solo visible cuando está seleccionado. */
  detalle?: ReactNode;
}

/** Elemento de una lista que se elige para ver su detalle (y su lugar en el mapa). Se usa igual en toda la app. */
export function ItemCard({ titulo, subtitulo, color, seleccionado, onSeleccionar, onResaltar, resumen, detalle }: Props) {
  const ref = useRef<HTMLElement>(null);
  useEventoCalcite(ref, "calciteListItemSelect", () => onSeleccionar());

  // Si se elige desde el mapa, la lista lleva la tarjeta a la vista.
  useEffect(() => {
    if (seleccionado) ref.current?.scrollIntoView?.({ block: "nearest" });
  }, [seleccionado]);

  return (
    <calcite-list class={estilos.superficie} label={titulo} selection-mode="single-persist" selection-appearance="border" onMouseEnter={() => onResaltar?.(true)} onMouseLeave={() => onResaltar?.(false)}>
      <calcite-list-item ref={ref} label={titulo} {...booleanos({ selected: seleccionado })}>
        {color && <span slot="content-start" className={estilos.punto} style={{ backgroundColor: color }} aria-hidden="true" />}
        {/* El texto va en el DOM (ranura «content») y no solo en el atributo `label`: se lee igual y se puede buscar. */}
        <div slot="content" className={estilos.textos}>
          <span className={estilos.titulo}>{titulo}</span>
          {subtitulo && <span className={estilos.subtitulo}>{subtitulo}</span>}
        </div>
        <div slot="content-bottom" className={estilos.cuerpo}>
          {resumen}
          {seleccionado && detalle}
        </div>
      </calcite-list-item>
    </calcite-list>
  );
}
