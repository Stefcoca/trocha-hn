import { useRef } from "react";
import { booleanos, useEventoCalcite } from "./calcite";

interface Props {
  etiqueta: string;
  opciones: { valor: string; etiqueta: string }[];
  valor: string;
  onCambio: (valor: string) => void;
}

function Opcion({ etiqueta, valor, elegida, onElegir }: { etiqueta: string; valor: string; elegida: boolean; onElegir: (valor: string) => void }) {
  const ref = useRef<HTMLElement>(null);
  useEventoCalcite(ref, "calciteTabsActivate", () => onElegir(valor));
  return (
    <calcite-tab-title ref={ref} {...booleanos({ selected: elegida })}>
      {etiqueta}
    </calcite-tab-title>
  );
}

/** Elige una opción entre pocas (qué capa mirar, qué tramo): pestañas planas que cambian algo en la misma pantalla, sin cambiar de dirección. */
export function Selector({ etiqueta, opciones, valor, onCambio }: Props) {
  return (
    <calcite-tabs layout="inline" scale="m">
      <calcite-tab-nav slot="title-group" label={etiqueta}>
        {opciones.map((o) => (
          <Opcion key={o.valor} etiqueta={o.etiqueta} valor={o.valor} elegida={o.valor === valor} onElegir={onCambio} />
        ))}
      </calcite-tab-nav>
    </calcite-tabs>
  );
}
