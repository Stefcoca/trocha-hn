import { useRef } from "react";
import { booleanos, useEventoCalcite } from "./calcite";
import { PanelFlotante } from "./PanelFlotante";
import { type Forma, Simbolo } from "./Simbolo";
import estilos from "./ControlCapas.module.css";

interface CapaControl {
  id: string;
  etiqueta: string;
  marcada: boolean;
  forma: Forma;
  color: string;
  /** La capa existe pero no hay datos cargados: se muestra apagada y dicho con palabras, no desaparece. */
  sinDatos?: boolean;
}

export interface GrupoControl {
  titulo: string;
  capas: CapaControl[];
}

interface Props {
  titulo: string;
  grupos: GrupoControl[];
  /** «sin datos» en el idioma activo. */
  textoSinDatos: string;
  textoTodas: string;
  textoNinguna: string;
  onCambio: (id: string, marcada: boolean) => void;
  onTodas: (marcada: boolean) => void;
}

function Interruptor({ etiqueta, marcada, deshabilitada, onCambio }: { etiqueta: string; marcada: boolean; deshabilitada: boolean; onCambio: (marcada: boolean) => void }) {
  const ref = useRef<HTMLElement>(null);
  useEventoCalcite(ref, "calciteSwitchChange", (e) => onCambio((e.target as HTMLElement & { checked: boolean }).checked));
  return <calcite-switch ref={ref} slot="content-end" label={etiqueta} {...booleanos({ checked: marcada, disabled: deshabilitada })} />;
}

/** Enciende y apaga las capas de contexto sobre el mapa, por grupos y con el mismo símbolo que luego se ve dibujado. */
export function ControlCapas({ titulo, grupos, textoSinDatos, textoTodas, textoNinguna, onCambio, onTodas }: Props) {
  return (
    <PanelFlotante titulo={titulo}>
      <div className={estilos.acciones}>
        <calcite-button appearance="transparent" scale="s" onClick={() => onTodas(true)}>
          {textoTodas}
        </calcite-button>
        <calcite-button appearance="transparent" scale="s" onClick={() => onTodas(false)}>
          {textoNinguna}
        </calcite-button>
      </div>
      {grupos.map((g) => (
        <div key={g.titulo}>
          <h3 className={estilos.grupo}>{g.titulo}</h3>
          <calcite-list label={g.titulo}>
            {g.capas.map((c) => (
              <calcite-list-item key={c.id} label={c.etiqueta} description={c.sinDatos ? textoSinDatos : undefined}>
                <span slot="content-start">
                  <Simbolo forma={c.forma} color={c.color} />
                </span>
                <Interruptor etiqueta={c.etiqueta} marcada={c.marcada} deshabilitada={c.sinDatos === true} onCambio={(m) => onCambio(c.id, m)} />
              </calcite-list-item>
            ))}
          </calcite-list>
        </div>
      ))}
    </PanelFlotante>
  );
}
