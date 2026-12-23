import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import "./base.css";

type ModoTema = "claro" | "oscuro";

// Misma clave que la interfaz anterior: quien ya eligió tema lo conserva.
const CLAVE_TEMA = "tema";

function leerGuardado(): ModoTema | null {
  try {
    const guardado = localStorage.getItem(CLAVE_TEMA);
    return guardado === "claro" || guardado === "oscuro" ? guardado : null;
  } catch {
    return null; // sin almacenamiento (ventana privada): se usa el tema del sistema
  }
}

function guardar(modo: ModoTema) {
  try {
    localStorage.setItem(CLAVE_TEMA, modo);
  } catch {
    /* sin almacenamiento: el tema vale solo para esta sesión */
  }
}

function modoInicial(): ModoTema {
  return leerGuardado() ?? (window.matchMedia("(prefers-color-scheme: dark)").matches ? "oscuro" : "claro");
}

interface ContextoTema {
  modo: ModoTema;
  alternar: () => void;
}

const TemaContext = createContext<ContextoTema | null>(null);

export function AppTheme({ children }: { children: ReactNode }) {
  const [modo, setModo] = useState<ModoTema>(modoInicial);
  // Calcite cambia de modo con la propiedad CSS color-scheme, puesta en la raíz.
  useEffect(() => {
    document.documentElement.style.colorScheme = modo === "oscuro" ? "dark" : "light";
  }, [modo]);
  const valor = useMemo<ContextoTema>(
    () => ({
      modo,
      alternar: () => {
        const nuevo: ModoTema = modo === "oscuro" ? "claro" : "oscuro";
        setModo(nuevo);
        guardar(nuevo);
      },
    }),
    [modo],
  );
  return <TemaContext.Provider value={valor}>{children}</TemaContext.Provider>;
}

export function useTema(): ContextoTema {
  const contexto = useContext(TemaContext);
  if (!contexto) throw new Error("useTema se usa dentro de <AppTheme>");
  return contexto;
}
