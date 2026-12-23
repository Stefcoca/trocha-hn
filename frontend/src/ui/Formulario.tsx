import type { FormEvent, ReactNode } from "react";
import estilos from "./Formulario.module.css";

interface Props {
  onEnviar: () => void;
  /** Botones del formulario (guardar, cancelar), en el orden en que se leen. */
  acciones: ReactNode;
  children: ReactNode;
}

/** Estructura de todo formulario: campos en columna y las acciones al final. Enviar con Enter funciona como un clic en guardar. */
export function Formulario({ onEnviar, acciones, children }: Props) {
  const alEnviar = (e: FormEvent) => {
    e.preventDefault();
    onEnviar();
  };
  return (
    <form className={estilos.formulario} noValidate onSubmit={alEnviar}>
      {children}
      <div className={estilos.acciones}>{acciones}</div>
    </form>
  );
}

/** Campos que se leen en pareja (latitud y longitud, km inicial y final): lado a lado, y uno bajo otro en pantalla angosta. */
export function FilaDeCampos({ children }: { children: ReactNode }) {
  return <div className={estilos.fila}>{children}</div>;
}
