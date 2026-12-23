import { useEffect, useRef, useState } from "react";

async function pedirJson<T>(ruta: string, opciones?: RequestInit): Promise<T> {
  const respuesta = await fetch(ruta, opciones);
  const cuerpo: unknown = await respuesta.json().catch(() => ({}));
  if (!respuesta.ok) {
    const detalle = (cuerpo as { detail?: unknown }).detail;
    throw new Error(typeof detalle === "string" ? detalle : `Error ${respuesta.status}`);
  }
  return cuerpo as T;
}

/** Envía datos al back (crear, validar, cambiar). Si el back responde con error, lanza con su mensaje. */
export function enviarJson<T>(ruta: string, metodo: "POST" | "PUT" | "DELETE", cuerpo?: unknown): Promise<T> {
  return pedirJson<T>(ruta, { method: metodo, headers: { "Content-Type": "application/json" }, body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo) });
}

export interface EstadoApi<T> {
  datos: T | null;
  error: string | null;
  cargando: boolean;
  /** Vuelve a pedir los datos (p. ej. después de guardar un cambio). */
  recargar: () => void;
}

/**
 * Lee un endpoint del back y devuelve su estado (cargando, error o datos). Con `null` no pide nada. Único punto de lectura de la API.
 * Con `conservar`, al cambiar la ruta se siguen mostrando los datos anteriores hasta que lleguen los nuevos (para controles que se ajustan sin parpadear).
 */
export function useApi<T>(ruta: string | null, conservar = false): EstadoApi<T> {
  const [vez, setVez] = useState(0);
  const [estado, setEstado] = useState<Omit<EstadoApi<T>, "recargar">>({ datos: null, error: null, cargando: ruta !== null });
  useEffect(() => {
    if (ruta === null) {
      setEstado({ datos: null, error: null, cargando: false });
      return;
    }
    let vigente = true;
    setEstado((previo) => ({ datos: vez > 0 || conservar ? previo.datos : null, error: null, cargando: true }));
    pedirJson<T>(ruta)
      .then((datos) => vigente && setEstado({ datos, error: null, cargando: false }))
      .catch((e: Error) => vigente && setEstado({ datos: null, error: e.message, cargando: false }));
    return () => {
      vigente = false;
    };
  }, [ruta, vez, conservar]);
  return { ...estado, recargar: () => setVez((n) => n + 1) };
}

/**
 * Como `useApi`, para un cálculo que se pide con un cuerpo (POST): priorización y vulnerabilidad con pesos propios. Mientras se
 * mueve un control espera `espera` ms desde el último cambio antes de pedir, y conserva el resultado anterior hasta que llega el nuevo.
 */
export function useApiPost<T>(ruta: string, cuerpo: object, espera = 250): EstadoApi<T> {
  const [vez, setVez] = useState(0);
  const [estado, setEstado] = useState<Omit<EstadoApi<T>, "recargar">>({ datos: null, error: null, cargando: true });
  const clave = JSON.stringify(cuerpo);
  const hayDatos = useRef(false);
  useEffect(() => {
    let vigente = true;
    setEstado((previo) => ({ ...previo, error: null, cargando: true }));
    const pedir = setTimeout(
      () =>
        enviarJson<T>(ruta, "POST", JSON.parse(clave))
          .then((datos) => {
            hayDatos.current = true;
            if (vigente) setEstado({ datos, error: null, cargando: false });
          })
          .catch((e: Error) => vigente && setEstado({ datos: null, error: e.message, cargando: false })),
      hayDatos.current ? espera : 0,
    );
    return () => {
      vigente = false;
      clearTimeout(pedir);
    };
  }, [ruta, clave, espera, vez]);
  return { ...estado, recargar: () => setVez((n) => n + 1) };
}
