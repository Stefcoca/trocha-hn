import { COLOR_SECCION } from "./serie";
import estilos from "./SeccionTransversal.module.css";

type Punto = [number, number];

interface Props {
  /** Qué muestra el dibujo, para quien lo lee con lector de pantalla. */
  etiqueta: string;
  /** Terreno del DEM en el perfil perpendicular al camino: [distancia al eje, altura]. */
  terreno: Punto[];
  /** Perfil del movimiento de tierra: subrasante, cuneta y taludes. */
  movimiento: Punto[];
  /** Superficie terminada (calzada y hombros). */
  superficie: Punto[];
  zonas: { tipo: "corte" | "relleno"; anillo: Punto[] }[];
  /** Espesor de la capa de balasto en cm; 0 si la superficie es de tierra. */
  balastoCm: number;
}

const MARGEN_M = 3; // terreno que se muestra más allá de los pies de talud
const CUADRICULA_M = 5;

/** Interpola la altura del terreno en x. */
const alturaEn = (terreno: Punto[], x: number): number => {
  const i = terreno.findIndex(([px]) => px >= x);
  if (i <= 0) return terreno[Math.max(i, 0)][1];
  const [x0, z0] = terreno[i - 1];
  const [x1, z1] = terreno[i];
  return x1 === x0 ? z1 : z0 + ((z1 - z0) * (x - x0)) / (x1 - x0);
};

const multiplos = (desde: number, hasta: number): number[] => {
  const primero = Math.ceil(desde / CUADRICULA_M);
  return Array.from({ length: Math.max(0, Math.floor(hasta / CUADRICULA_M) - primero + 1) }, (_, i) => (primero + i) * CUADRICULA_M);
};

/**
 * Corte transversal de un camino sobre el terreno, dibujado A ESCALA (un metro mide lo mismo a lo ancho que a lo alto: sin exageración vertical, para que
 * el corte y el relleno se vean como son). Cuadrícula de 5 m. Es un dibujo vectorial sin librería; el valor de cada cifra lo da la API.
 */
export function SeccionTransversal({ etiqueta, terreno, movimiento, superficie, zonas, balastoCm }: Props) {
  const x0 = Math.max(terreno[0][0], movimiento[0][0] - MARGEN_M);
  const x1 = Math.min(terreno[terreno.length - 1][0], movimiento[movimiento.length - 1][0] + MARGEN_M);
  const visible: Punto[] = [[x0, alturaEn(terreno, x0)], ...terreno.filter(([x]) => x > x0 && x < x1), [x1, alturaEn(terreno, x1)]];
  const alturas = [...visible, ...movimiento, ...superficie].map(([, z]) => z);
  const zMin = Math.min(...alturas) - 1;
  const zMax = Math.max(...alturas) + 1;
  // Las coordenadas del dibujo son metros: x hacia la derecha y z hacia arriba (se invierte al dibujar).
  const punto = ([x, z]: Punto) => `${x.toFixed(3)},${(zMax - z).toFixed(3)}`;
  const lista = (pts: Punto[]) => pts.map(punto).join(" ");
  const espesor = balastoCm / 100;
  const capa = [...superficie, ...[...superficie].reverse().map(([x, z]): Punto => [x, z - espesor])];
  return (
    <svg className={estilos.dibujo} viewBox={`${x0} 0 ${x1 - x0} ${zMax - zMin}`} preserveAspectRatio="xMidYMid meet" role="img" aria-label={etiqueta}>
      {multiplos(x0, x1).map((x) => (
        <line key={`v${x}`} className={estilos.grilla} x1={x} x2={x} y1={0} y2={zMax - zMin} />
      ))}
      {multiplos(zMin, zMax).map((z) => (
        <line key={`h${z}`} className={estilos.grilla} x1={x0} x2={x1} y1={zMax - z} y2={zMax - z} />
      ))}
      {zonas.map((z, i) => (
        <polygon key={i} points={lista(z.anillo)} fill={COLOR_SECCION[z.tipo]} fillOpacity={0.45} />
      ))}
      {espesor > 0 && <polygon className={estilos.balasto} points={lista(capa)} />}
      <line className={estilos.eje} x1={0} x2={0} y1={0} y2={zMax - zMin} />
      <polyline className={estilos.terreno} points={lista(visible)} />
      <polyline className={estilos.movimiento} points={lista(movimiento)} />
      <polyline className={estilos.superficie} points={lista(superficie)} />
    </svg>
  );
}
