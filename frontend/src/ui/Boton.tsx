import type { MouseEvent, ReactNode } from "react";
import { booleanos } from "./calcite";

interface Props {
  /** «primario» para la acción principal de la pantalla; «secundario» para el resto; «discreto» para lo accesorio. */
  tono?: "primario" | "secundario" | "discreto";
  /** «enviar» dentro de un formulario; «accion» para cualquier otro. */
  tipo?: "enviar" | "accion";
  deshabilitado?: boolean;
  onClick?: () => void;
  children: ReactNode;
}

const ESTILO = {
  primario: { appearance: "solid", kind: "brand" },
  secundario: { appearance: "outline-fill", kind: "neutral" },
  discreto: { appearance: "transparent", kind: "neutral" },
} as const;

/** Botón de acción. Para ir a otra pantalla se usa `LinkButton`, que es un enlace de verdad. */
export function Boton({ tono = "secundario", tipo = "accion", deshabilitado, onClick, children }: Props) {
  const alHacerClic = (e: MouseEvent<HTMLElement>) => {
    if (deshabilitado) return;
    if (tipo === "enviar") e.currentTarget.closest("form")?.requestSubmit();
    else onClick?.();
  };
  return (
    <calcite-button {...ESTILO[tono]} type="button" onClick={alHacerClic} {...booleanos({ disabled: deshabilitado })}>
      {children}
    </calcite-button>
  );
}
