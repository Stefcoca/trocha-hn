import { type Forma, Simbolo } from "./Simbolo";
import estilos from "./Leyenda.module.css";

interface Props {
  /** Qué significa cada color. Sin color se usa el gris neutro (un dato que falta). Con `forma`, el símbolo de una capa en vez del cuadro. */
  items: { etiqueta: string; color?: string; forma?: Forma }[];
}

const GRIS = "#8a8886";

/** Leyenda de colores de un mapa o un gráfico: un cuadro de color y su significado. */
export function Leyenda({ items }: Props) {
  return (
    <div className={estilos.leyenda}>
      {items.map((i) => (
        <span key={i.etiqueta} className={estilos.muestra}>
          {i.forma ? <Simbolo forma={i.forma} color={i.color ?? GRIS} tamano={12} /> : <span className={estilos.cuadro} style={{ backgroundColor: i.color ?? GRIS }} aria-hidden />}
          {i.etiqueta}
        </span>
      ))}
    </div>
  );
}
