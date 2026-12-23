import type { MouseEvent } from "react";
import estilos from "./LineChart.module.css";

interface Props {
  /** Qué muestra el gráfico, para quien lo lee con lector de pantalla. */
  etiqueta: string;
  x: number[];
  /** Un valor por punto; `null` es un dato que falta y deja un corte en la línea (no se inventa). */
  y: (number | null)[];
  /** Cómo se escribe un número en el eje (con su unidad y su formato). */
  formatoX: (n: number) => string;
  formatoY: (n: number) => string;
  tituloX: string;
  tituloY: string;
  /** Clase (0, 1, 2…) de cada punto: la línea cambia de color donde cambia la clase. Colores en `COLORES_CLASE`. */
  clases?: (number | null)[];
  /** Franja resaltada sobre el eje x, p. ej. el tramo elegido. */
  banda?: { desde: number; hasta: number } | null;
  /** Si se pasa, un clic en el gráfico avisa en qué valor de x se tocó. */
  onElegirX?: (x: number) => void;
}

/** Colores de las clases de un gráfico, de menos a más preocupante: acento, advertencia, peligro. */
export const COLORES_CLASE = ["var(--calcite-color-brand)", "var(--calcite-color-status-warning)", "var(--calcite-color-status-danger)"];

const ANCHO = 640;
const ALTO = 240;
const MARGEN = { izq: 64, der: 16, arriba: 12, abajo: 44 };

/** Línea de una serie, con sus ejes rotulados en los extremos. Sin librería de gráficos: es un dibujo vectorial. */
export function LineChart({ etiqueta, x, y, formatoX, formatoY, tituloX, tituloY, clases, banda, onElegirX }: Props) {
  const validos = y.filter((v): v is number => v !== null);
  const xMin = Math.min(...x);
  const xMax = Math.max(...x);
  const yMin = Math.min(...validos);
  const yMax = Math.max(...validos);
  const rango = (min: number, max: number) => (max - min === 0 ? 1 : max - min);
  const px = (v: number) => MARGEN.izq + ((v - xMin) / rango(xMin, xMax)) * (ANCHO - MARGEN.izq - MARGEN.der);
  const py = (v: number) => ALTO - MARGEN.abajo - ((v - yMin) / rango(yMin, yMax)) * (ALTO - MARGEN.abajo - MARGEN.arriba);
  const base = ALTO - MARGEN.abajo;

  // Se parte la serie en tramos continuos de una misma clase; un dato que falta corta la línea.
  const trazos: { clase: number; puntos: string[] }[] = [];
  let actual: { clase: number; puntos: string[] } | null = null;
  y.forEach((v, i) => {
    if (v === null) {
      actual = null;
      return;
    }
    const clase = clases?.[i] ?? 0;
    const punto = `${px(x[i]).toFixed(1)},${py(v).toFixed(1)}`;
    if (!actual || actual.clase !== clase) {
      const previo: string | undefined = actual?.puntos[actual.puntos.length - 1];
      actual = { clase, puntos: previo ? [previo, punto] : [punto] };
      trazos.push(actual);
    } else actual.puntos.push(punto);
  });

  const alTocar = (e: MouseEvent<SVGSVGElement>) => {
    if (!onElegirX) return;
    const caja = e.currentTarget.getBoundingClientRect();
    if (!caja.width) return;
    const enViewBox = ((e.clientX - caja.left) / caja.width) * ANCHO;
    onElegirX(xMin + ((enViewBox - MARGEN.izq) / (ANCHO - MARGEN.izq - MARGEN.der)) * rango(xMin, xMax));
  };

  return (
    <svg className={estilos.grafico} viewBox={`0 0 ${ANCHO} ${ALTO}`} role="img" aria-label={etiqueta} onClick={alTocar}>
      {banda && <rect className={estilos.banda} x={px(banda.desde)} y={MARGEN.arriba} width={Math.max(2, px(banda.hasta) - px(banda.desde))} height={base - MARGEN.arriba} />}
      <line className={estilos.eje} x1={MARGEN.izq} y1={MARGEN.arriba} x2={MARGEN.izq} y2={base} />
      <line className={estilos.eje} x1={MARGEN.izq} y1={base} x2={ANCHO - MARGEN.der} y2={base} />
      {trazos.map((t, i) => (
        <polyline key={i} className={estilos.linea} style={{ stroke: COLORES_CLASE[t.clase] ?? COLORES_CLASE[0] }} points={t.puntos.join(" ")} />
      ))}
      <text className={estilos.texto} x={MARGEN.izq - 6} y={MARGEN.arriba + 8} textAnchor="end">
        {formatoY(yMax)}
      </text>
      <text className={estilos.texto} x={MARGEN.izq - 6} y={base} textAnchor="end">
        {formatoY(yMin)}
      </text>
      <text className={estilos.texto} x={MARGEN.izq} y={base + 16} textAnchor="start">
        {formatoX(xMin)}
      </text>
      <text className={estilos.texto} x={ANCHO - MARGEN.der} y={base + 16} textAnchor="end">
        {formatoX(xMax)}
      </text>
      <text className={estilos.texto} x={(MARGEN.izq + ANCHO - MARGEN.der) / 2} y={ALTO - 6} textAnchor="middle">
        {tituloX}
      </text>
      <text className={estilos.texto} x={12} y={(MARGEN.arriba + base) / 2} textAnchor="middle" transform={`rotate(-90 12 ${(MARGEN.arriba + base) / 2})`}>
        {tituloY}
      </text>
    </svg>
  );
}
