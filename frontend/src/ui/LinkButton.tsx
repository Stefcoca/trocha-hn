import type { MouseEvent, ReactNode } from "react";
import { useHref } from "react-router-dom";
import { useAlHacerClicEnlace } from "./enlace";

interface Props {
  to: string;
  /** «primario» para la acción principal; «discreto» para volver o navegar sin llamar la atención. */
  tono?: "primario" | "discreto";
  children: ReactNode;
}

/** Botón que es un enlace (se puede abrir en otra pestaña y lo lee bien un lector de pantalla). */
export function LinkButton({ to, tono = "primario", children }: Props) {
  const alHacerClic = useAlHacerClicEnlace();
  const href = useHref(to);
  return (
    <calcite-button href={href} appearance={tono === "primario" ? "solid" : "transparent"} kind={tono === "primario" ? "brand" : "neutral"} onClick={(e: MouseEvent) => alHacerClic(e, to)}>
      {children}
    </calcite-button>
  );
}
