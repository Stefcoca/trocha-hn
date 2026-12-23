import estilos from "./Etiqueta.module.css";

/** Rótulo corto de estado (fase de un proyecto…): texto simple, sin color ni recuadro. */
export function Etiqueta({ texto }: { texto: string }) {
  return <span className={estilos.texto}>{texto}</span>;
}
