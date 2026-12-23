import type { ReactNode } from "react";
import estilos from "./Columnas.module.css";

/** Dos bloques de contenido lado a lado (una escena y sus datos); uno bajo otro en pantalla angosta. */
export function Columnas({ izquierda, derecha }: { izquierda: ReactNode; derecha: ReactNode }) {
  return (
    <div className={estilos.columnas}>
      <div className={estilos.columna}>{izquierda}</div>
      <div className={estilos.columna}>{derecha}</div>
    </div>
  );
}
