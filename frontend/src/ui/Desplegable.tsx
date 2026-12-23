import { type ReactNode, useRef, useState } from "react";
import { booleanos, useEventoCalcite } from "./calcite";
import estilos from "./Desplegable.module.css";

interface Elemento {
  id: string;
  titulo: string;
  contenido: ReactNode;
}

function Item({ elemento, abierto, onCambio }: { elemento: Elemento; abierto: boolean; onCambio: (id: string, abierto: boolean) => void }) {
  const ref = useRef<HTMLElement>(null);
  useEventoCalcite(ref, "calciteAccordionItemExpand", () => onCambio(elemento.id, true));
  useEventoCalcite(ref, "calciteAccordionItemCollapse", () => onCambio(elemento.id, false));
  // El contenido solo se dibuja abierto: los textos largos no cargan la pantalla hasta que se piden.
  return (
    <calcite-accordion-item ref={ref} heading={elemento.titulo} {...booleanos({ expanded: abierto })}>
      {abierto && <div className={estilos.contenido}>{elemento.contenido}</div>}
    </calcite-accordion-item>
  );
}

/** Lista de elementos con título y contenido que se abre al elegirlo: para textos largos que no deben ocupar la pantalla. */
export function Desplegable({ elementos }: { elementos: Elemento[] }) {
  const [abiertos, setAbiertos] = useState<Set<string>>(new Set());
  const cambiar = (id: string, abierto: boolean) =>
    setAbiertos((antes) => {
      const despues = new Set(antes);
      if (abierto) despues.add(id);
      else despues.delete(id);
      return despues;
    });
  return (
    <calcite-accordion selection-mode="multiple" appearance="transparent">
      {elementos.map((e) => (
        <Item key={e.id} elemento={e} abierto={abiertos.has(e.id)} onCambio={cambiar} />
      ))}
    </calcite-accordion>
  );
}
