import type { ReactNode } from "react";
import estilos from "./Nota.module.css";

/** Aclaración breve al pie de una lista o un panel: de dónde sale lo que se ve y qué límites tiene. `titulo` es el texto que sale al pasar el cursor. */
export function Nota({ children, titulo }: { children: ReactNode; titulo?: string }) {
  return (
    <span className={estilos.texto} title={titulo}>
      {children}
    </span>
  );
}
