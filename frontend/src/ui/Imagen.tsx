import estilos from "./Imagen.module.css";

/** Fotografía que llena el espacio disponible sin deformarse. El texto alternativo es obligatorio: dice qué se ve. */
export function Imagen({ src, alt }: { src: string; alt: string }) {
  return <img className={estilos.imagen} src={src} alt={alt} />;
}
