import { createContext, useContext, type ReactNode } from "react";

const FuentesContext = createContext<Map<string, string> | null>(null);

/** Nombres de las fuentes de una pantalla (id → nombre completo), tal como los entrega la API junto a los datos. */
export function FuentesProvider({ fuentes, children }: { fuentes: { id: string; nombre: string }[]; children: ReactNode }) {
  return <FuentesContext.Provider value={new Map(fuentes.map((f) => [f.id, f.nombre]))}>{children}</FuentesContext.Provider>;
}

/** Nombre completo de una fuente; null si no se conoce (quien lo muestra dice «sin fuente», no lo oculta). */
export function useFuente(id: string | null | undefined): string | null {
  const nombres = useContext(FuentesContext);
  if (!nombres) throw new Error("useFuente se usa dentro de <FuentesProvider>");
  return id ? (nombres.get(id) ?? null) : null;
}
