import type { ReactNode } from "react";
import { booleanos } from "./calcite";
import estilos from "./Notice.module.css";

interface Props {
  intent: "info" | "warning" | "error";
  titulo?: string;
  children: ReactNode;
}

const KIND = { info: "info", warning: "warning", error: "danger" } as const;

/** Aviso en una franja: datos de maqueta, errores de carga, notas. El ícono acompaña al texto: el estado no se entiende solo por el color. */
export function Notice({ intent, titulo, children }: Props) {
  const neutro = intent === "info";
  return (
    <calcite-notice
      class={neutro ? estilos.neutro : undefined}
      kind={KIND[intent]}
      appearance={neutro ? "outline-fill" : undefined}
      scale="s"
      width="full"
      {...booleanos({ open: true, icon: true })}
    >
      {titulo && <div slot="title">{titulo}</div>}
      <div slot="message">{children}</div>
    </calcite-notice>
  );
}
