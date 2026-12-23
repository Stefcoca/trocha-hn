import { Icono } from "./Icono";

export type Forma = "escuela" | "comunidad" | "circulo" | "cuadrado" | "rombo" | "cruz" | "area" | "limite" | "linea";

interface Props {
  forma: Forma;
  color: string;
  /** Lado del dibujo en píxeles. */
  tamano?: number;
  /** Contorno blanco para que un punto se lea sobre el mapa. */
  contorno?: boolean;
}

/**
 * Símbolo de una capa del mapa. La forma dice qué es (pin = comunidad, libro = escuela, círculo = localidad, cruz = salud, rombo = otros servicios;
 * superficie = área, trazo punteado = límite, línea = río), de modo que nada dependa solo del color. Se usa en el mapa, en la leyenda y
 * en el control de capas, para que los tres muestren lo mismo.
 */
export function Simbolo({ forma, color, tamano = 14, contorno = false }: Props) {
  // Escuelas y comunidades son pictogramas (ISO 19117 separa el dato de su representación): un fondo claro los separa del mapa.
  if (forma === "escuela" || forma === "comunidad") {
    const dibujo = <Icono nombre={forma} tamano={contorno ? tamano - 2 : tamano} color={color} />;
    return contorno ? <span style={{ display: "inline-flex", background: "#ffffff", borderRadius: "50%", padding: 1 }}>{dibujo}</span> : dibujo;
  }
  const borde = contorno ? { stroke: "#ffffff", strokeWidth: 1.4 } : {};
  return (
    <svg width={tamano} height={tamano} viewBox="0 0 14 14" aria-hidden focusable="false">
      {forma === "circulo" && <circle cx="7" cy="7" r="5.2" fill={color} {...borde} />}
      {forma === "cuadrado" && <rect x="2" y="2" width="10" height="10" fill={color} {...borde} />}
      {forma === "rombo" && <polygon points="7,1 13,7 7,13 1,7" fill={color} {...borde} />}
      {forma === "cruz" && <path d="M5 1h4v4h4v4H9v4H5V9H1V5h4z" fill={color} {...borde} />}
      {forma === "area" && <rect x="1.5" y="3" width="11" height="8" fill={color} fillOpacity={0.3} stroke={color} strokeWidth={1.4} />}
      {forma === "limite" && <rect x="1.5" y="3" width="11" height="8" fill="none" stroke={color} strokeWidth={1.4} strokeDasharray="3 2" />}
      {forma === "linea" && <path d="M1 10 Q5 2 8 7 T13 4" fill="none" stroke={color} strokeWidth={2.2} strokeLinecap="round" />}
    </svg>
  );
}
