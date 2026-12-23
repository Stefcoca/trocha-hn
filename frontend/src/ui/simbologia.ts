import { useTema } from "./AppTheme";
import { COLOR_AGUA } from "./serie";
import type { Forma } from "./Simbolo";

// Simbología de las capas de contexto del mapa: cada capa tiene SIEMPRE el mismo símbolo y el mismo color, en toda la app (antes el color
// salía de la posición en la lista y cambiaba al encender otra capa). Va a la vista porque el color dice algo, no adorna: servicios en
// tonos distintos, ambiente en verdes, amenazas en marrón, agua en azul. Dos paletas (clara y oscura) para que se lean en ambos temas.
// Ninguno se parece a la rampa naranja y roja con que se pintan los tramos ni al azul del agua.
interface Estilo {
  forma: Forma;
  claro: string;
  oscuro: string;
}

const ESTILOS: Record<string, Estilo> = {
  comunidades: { forma: "comunidad", claro: "#7a4fb5", oscuro: "#b49be0" },
  localidades: { forma: "circulo", claro: "#69797e", oscuro: "#a9b6ba" },
  escuelas: { forma: "escuela", claro: "#038387", oscuro: "#4fc3c7" },
  centros_salud: { forma: "cruz", claro: "#c239b3", oscuro: "#e07fd6" },
  otros_lugares: { forma: "cuadrado", claro: "#5b5fc7", oscuro: "#9ea3f0" },
  puntos_interes: { forma: "rombo", claro: "#986f0b", oscuro: "#d9a93a" },
  areas_protegidas: { forma: "area", claro: "#107c10", oscuro: "#54b054" },
  bosque: { forma: "area", claro: "#6b8e23", oscuro: "#a3c35a" },
  zonas_productivas: { forma: "area", claro: "#b58900", oscuro: "#f0c93b" },
  amenazas: { forma: "area", claro: "#8e562e", oscuro: "#c9926a" },
  limites_admin: { forma: "limite", claro: "#605e5c", oscuro: "#c8c6c4" },
  cauces: { forma: "linea", claro: COLOR_AGUA.claro, oscuro: COLOR_AGUA.oscuro },
};

/** Símbolo y color de una capa en el tema activo. */
export function useEstiloCapa(): (capa: string) => { forma: Forma; color: string } {
  const { modo } = useTema();
  return (capa) => {
    const e = ESTILOS[capa];
    return { forma: e.forma, color: modo === "oscuro" ? e.oscuro : e.claro };
  };
}

export const CAPAS_CON_ESTILO = Object.keys(ESTILOS);
export const COLORES_DE_CAPAS = Object.entries(ESTILOS).flatMap(([capa, e]) => [{ capa, color: e.claro }, { capa, color: e.oscuro }]);
