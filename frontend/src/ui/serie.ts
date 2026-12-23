import { useTema } from "./AppTheme";

// Colores para distinguir elementos de una misma lista en el mapa (un proyecto = un color). Valores hexadecimales porque el
// mapa los escribe en atributos SVG, que no aceptan variables CSS; hay una paleta por tema para que se lean en ambos.
const CLARA = ["#0f6cbd", "#bc4b09", "#8764b8", "#107c10", "#a4262c", "#986f0b", "#038387", "#c239b3"];
const OSCURA = ["#479ef5", "#f7924a", "#b49be0", "#54b054", "#e87a84", "#d9a93a", "#4fc3c7", "#e07fd6"];

/** Color de la serie número `indice` (se repite si hay más de ocho) para el tema activo. */
export function useColorSerie(): (indice: number) => string {
  const { modo } = useTema();
  const paleta = modo === "oscuro" ? OSCURA : CLARA;
  return (indice) => paleta[indice % paleta.length];
}

// Agua en el mapa (ríos y quebradas): azul claro, distinto de la rampa naranja y roja de los tramos y de los colores de las demás capas, para que un río
// no se confunda con un camino. El nombre y la leyenda lo dicen también con palabras.
export const COLOR_AGUA = { claro: "#1a8fe3", oscuro: "#66c0ff" };
export function useColorAgua(): string {
  const { modo } = useTema();
  return modo === "oscuro" ? COLOR_AGUA.oscuro : COLOR_AGUA.claro;
}

// Colores de la cobertura de servicios en el mapa (verde = dentro del umbral). Dicen algo: no son decoración; la leyenda y el texto de cada
// círculo repiten el estado, para que no dependa solo del color.
export const COLOR_COBERTURA = { cubierta: "#2e9e5b", lejos: "#e8731a", sin_acceso: "#8a8886" };
export const COLOR_BRECHAS = { ninguna: "#2e9e5b", algunas: "#e8731a", muchas: "#c62828" };

// Rampa de intensidad (de baja a alta) para valores continuos en el mapa: prioridad, puntajes, frecuencia.
export const RAMPA = ["#fde9c9", "#fbc77d", "#f59e3b", "#e0641a", "#b3300f", "#7a1010"];
/** Color de la rampa para una fracción de 0 a 1 (lo que sale de ese rango se acota). */
export const colorRampa = (fraccion: number): string => RAMPA[Math.max(0, Math.min(RAMPA.length - 1, Math.floor(fraccion * RAMPA.length)))];

// Tamizaje ambiental del tramo en el mapa: verde bajo, naranja medio, rojo alto (la leyenda lo dice con palabras; no es una categoría legal).
export const COLOR_AMBIENTAL: Record<string, string> = { bajo: "#2e9e5b", medio: "#e8731a", alto: "#c62828" };

// Sección transversal: lo que se excava (corte) y lo que se agrega (relleno). Dicen algo y la leyenda lo repite con palabras.
export const COLOR_SECCION = { corte: "#e8731a", relleno: "#8764b8" };
