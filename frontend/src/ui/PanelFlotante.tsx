import { type ReactNode, useRef, useState } from "react";
import { booleanos, useEventoCalcite } from "./calcite";
import estilos from "./PanelFlotante.module.css";

interface Props {
  titulo: string;
  /** Si arranca desplegado. */
  abierto?: boolean;
  children: ReactNode;
}

/** En un teléfono los paneles que flotan sobre el mapa arrancan plegados: abiertos tapan casi todo el mapa (el encabezado sigue a la vista para desplegarlos). */
const esAngosta = () => typeof window.matchMedia === "function" && window.matchMedia("(max-width: 700px)").matches;

/** Cuadro que flota sobre el mapa y se pliega a su encabezado: los controles y la leyenda viven aquí, no en la columna lateral. */
export function PanelFlotante({ titulo, abierto = true, children }: Props) {
  const ref = useRef<HTMLElement>(null);
  const [desplegado, setDesplegado] = useState(abierto && !esAngosta());
  useEventoCalcite(ref, "calcitePanelToggle", (e) => setDesplegado(!(e.target as HTMLElement & { collapsed: boolean }).collapsed));
  return (
    <calcite-panel ref={ref} class={estilos.caja} heading={titulo} {...booleanos({ collapsible: true, collapsed: !desplegado })}>
      <div className={estilos.cuerpo}>{children}</div>
    </calcite-panel>
  );
}
