import { Asleep, ChevronDown, ChevronUp, Education, ErrorFilled, InformationFilled, Layers, Light, Location, LocationFilled, Network_3, WarningAltFilled } from "@carbon/icons-react";

// Único lugar que conoce la librería de íconos (IBM Carbon, trazo sobrio de software empresarial). Las pantallas piden un
// ícono por lo que significa, no por su dibujo: cambiar de librería es cambiar este archivo.
const ICONOS = {
  puntoDeEstudio: Location,
  redGeneral: Network_3,
  temaOscuro: Asleep,
  temaClaro: Light,
  aviso: WarningAltFilled,
  informacion: InformationFilled,
  error: ErrorFilled,
  capas: Layers,
  plegar: ChevronUp,
  desplegar: ChevronDown,
  escuela: Education,
  comunidad: LocationFilled,
} as const;

export type NombreIcono = keyof typeof ICONOS;

/** Ícono decorativo: acompaña a un texto, nunca lo reemplaza (por eso se oculta a los lectores de pantalla). */
export function Icono({ nombre, tamano = 20, color }: { nombre: NombreIcono; tamano?: number; color?: string }) {
  const Dibujo = ICONOS[nombre];
  return <Dibujo size={tamano} fill={color} aria-hidden />;
}
