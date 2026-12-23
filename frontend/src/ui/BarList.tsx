import "./calcite";
import { Nota } from "./Nota";
import estilos from "./BarList.module.css";

interface Barra {
  etiqueta: string;
  /** Texto de la cifra, ya con su unidad (p. ej. «43 %»). */
  valor: string;
  /** De 0 a 1. */
  proporcion: number;
  detalle?: string;
}

/** Reparto de un total entre categorías: una barra por categoría, con su cifra. */
export function BarList({ barras, etiqueta }: { barras: Barra[]; etiqueta: string }) {
  return (
    <ul className={estilos.lista} aria-label={etiqueta}>
      {barras.map((b) => (
        <li key={b.etiqueta}>
          <div className={estilos.fila}>
            <span>{b.etiqueta}</span>
            <span>{b.valor}</span>
          </div>
          {/* calcite-progress mide de 0 a 100, no de 0 a 1. */}
          <calcite-progress value={Math.min(100, Math.max(0, b.proporcion * 100))} label={`${b.etiqueta}: ${b.valor}`} />
          {b.detalle && <Nota>{b.detalle}</Nota>}
        </li>
      ))}
    </ul>
  );
}
