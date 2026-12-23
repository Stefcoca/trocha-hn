import type { ReactNode } from "react";
import { useCabeceraFlotante } from "./Page";
import estilos from "./SplitView.module.css";
import { clases } from "./clases";

/** Pantalla en dos: una columna lateral (lista, formulario) y lo principal al otro lado (mapa, imagen), que acompaña al desplazarse. Sin `lateral`, lo principal ocupa todo el ancho. */
export function SplitView({ lateral, principal }: { lateral?: ReactNode; principal: ReactNode }) {
  const sinFila = useCabeceraFlotante();
  return (
    <div className={clases(estilos.rejilla, lateral ? undefined : estilos.sola)}>
      {lateral && <div className={estilos.lista}>{lateral}</div>}
      <div className={clases(estilos.mapa, lateral ? undefined : estilos.mapaSolo, sinFila && (lateral ? estilos.mapaConLateralSinFila : estilos.mapaSoloSinFila))}>{principal}</div>
    </div>
  );
}
