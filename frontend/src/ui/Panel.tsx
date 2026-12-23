import type { ReactNode } from "react";
import "./calcite";
import estilos from "./Panel.module.css";

interface Props {
  titulo: string;
  children: ReactNode;
}

/** Superficie con título: la unidad con la que se agrupa el contenido de cualquier pantalla. */
export function Panel({ titulo, children }: Props) {
  return (
    <calcite-panel class={estilos.superficie}>
      <h2 slot="header-content" className={estilos.titulo}>
        {titulo}
      </h2>
      <div className={estilos.cuerpo}>{children}</div>
    </calcite-panel>
  );
}
