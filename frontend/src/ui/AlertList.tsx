import { Icono } from "./Icono";
import estilos from "./AlertList.module.css";

/** Cosas que requieren atención, una por línea (el ícono acompaña al texto: no se depende solo del color). */
export function AlertList({ alertas, etiqueta }: { alertas: string[]; etiqueta: string }) {
  return (
    <ul className={estilos.lista} aria-label={etiqueta}>
      {alertas.map((a) => (
        <li key={a} className={estilos.fila}>
          <span className={estilos.icono}>
            <Icono nombre="aviso" tamano={16} />
          </span>
          <span className={estilos.texto}>{a}</span>
        </li>
      ))}
    </ul>
  );
}
