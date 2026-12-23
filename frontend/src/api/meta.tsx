import { createContext, useContext, type ReactNode } from "react";
import { useApi, type EstadoApi } from "./client";
import type { Meta } from "./types";

const MetaContext = createContext<EstadoApi<Meta> | null>(null);

/** Carga /api/meta una sola vez y la comparte con toda la app (banner de maqueta, resumen de la red). */
export function MetaProvider({ children }: { children: ReactNode }) {
  const estado = useApi<Meta>("/api/meta");
  return <MetaContext.Provider value={estado}>{children}</MetaContext.Provider>;
}

export function useMeta(): EstadoApi<Meta> {
  const contexto = useContext(MetaContext);
  if (!contexto) throw new Error("useMeta se usa dentro de <MetaProvider>");
  return contexto;
}
