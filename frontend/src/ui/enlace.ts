import type { MouseEvent } from "react";
import { useNavigate } from "react-router-dom";

/**
 * Para los enlaces de Calcite (`href`): un clic normal navega por el router; con Ctrl, Mayús o botón del medio se deja al navegador abrir el enlace
 * en otra pestaña. Así el enlace sirve con `HashRouter` en la app y con `MemoryRouter` en las pruebas.
 */
export function useAlHacerClicEnlace() {
  const navegar = useNavigate();
  return (e: MouseEvent, ruta: string) => {
    if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    navegar(ruta);
  };
}
