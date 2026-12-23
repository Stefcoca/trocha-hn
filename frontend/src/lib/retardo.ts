import { useEffect, useState } from "react";

/** El valor, pero solo después de que deja de cambiar durante `ms`: para no consultar al servidor en cada letra que se escribe. */
export function useRetardo<T>(valor: T, ms = 350): T {
  const [retardado, setRetardado] = useState(valor);
  useEffect(() => {
    const espera = setTimeout(() => setRetardado(valor), ms);
    return () => clearTimeout(espera);
  }, [valor, ms]);
  return retardado;
}
