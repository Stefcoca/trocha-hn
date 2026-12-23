import { type ReactNode, useRef } from "react";
import { booleanos, useEventoCalcite, useSincronizar } from "./calcite";

interface Base {
  etiqueta: string;
  valor: string;
  onCambio: (valor: string) => void;
  obligatorio?: boolean;
  /** Explicación breve bajo el campo. */
  ayuda?: string;
}

const conMarca = (etiqueta: string, obligatorio?: boolean) => (obligatorio ? `${etiqueta} *` : etiqueta);

/** Etiqueta sobre el campo y, debajo, su ayuda. */
function Rotulo({ etiqueta, obligatorio, ayuda, children }: { etiqueta: string; obligatorio?: boolean; ayuda?: string; children: ReactNode }) {
  return (
    <calcite-label>
      {conMarca(etiqueta, obligatorio)}
      {children}
      {ayuda && <calcite-input-message>{ayuda}</calcite-input-message>}
    </calcite-label>
  );
}

type ConValor = HTMLElement & { value: string };

/** Campos de formulario: los mismos en toda la app, con su etiqueta, su ayuda y la marca de obligatorio. */
export function CampoTexto({ etiqueta, valor, onCambio, obligatorio, ayuda, largoMaximo, tipo = "texto", maximo, marcador }: Base & { largoMaximo?: number; tipo?: "texto" | "fecha"; maximo?: string; marcador?: string }) {
  const texto = useRef<HTMLElement>(null);
  const fecha = useRef<HTMLElement>(null);
  useEventoCalcite(texto, "calciteInputTextInput", (e) => onCambio((e.target as ConValor).value));
  useEventoCalcite(fecha, "calciteInputDatePickerChange", (e) => onCambio((e.target as ConValor).value));
  useSincronizar(texto, "value", valor);
  useSincronizar(fecha, "value", valor);
  return (
    <Rotulo etiqueta={etiqueta} obligatorio={obligatorio} ayuda={ayuda}>
      {tipo === "fecha" ? (
        <calcite-input-date-picker ref={fecha} label={etiqueta} value={valor} max={maximo} overlay-positioning="fixed" />
      ) : (
        <calcite-input-text ref={texto} label={etiqueta} value={valor} placeholder={marcador} maxlength={largoMaximo} autocomplete="off" />
      )}
    </Rotulo>
  );
}

export function CampoTextoLargo({ etiqueta, valor, onCambio, obligatorio, ayuda }: Base) {
  const ref = useRef<HTMLElement>(null);
  useEventoCalcite(ref, "calciteTextAreaInput", (e) => onCambio((e.target as ConValor).value));
  useSincronizar(ref, "value", valor);
  return (
    <Rotulo etiqueta={etiqueta} obligatorio={obligatorio} ayuda={ayuda}>
      <calcite-text-area ref={ref} label={etiqueta} value={valor} rows="3" />
    </Rotulo>
  );
}

/** Número: se guarda como texto mientras se escribe, para no perder «5.» ni «-» a medias. */
export function CampoNumero({ etiqueta, valor, onCambio, obligatorio, ayuda, paso, minimo, maximo }: Base & { paso: number; minimo?: number; maximo?: number }) {
  const ref = useRef<HTMLElement>(null);
  useEventoCalcite(ref, "calciteInputNumberInput", (e) => onCambio((e.target as ConValor).value));
  useSincronizar(ref, "value", valor);
  return (
    <Rotulo etiqueta={etiqueta} obligatorio={obligatorio} ayuda={ayuda}>
      <calcite-input-number ref={ref} label={etiqueta} value={valor} step={paso} min={minimo} max={maximo} number-button-type="none" />
    </Rotulo>
  );
}

export function CampoLista({
  etiqueta,
  valor,
  onCambio,
  obligatorio,
  ayuda,
  opciones,
  vacio,
  deshabilitado,
}: Base & { opciones: { valor: string; etiqueta: string }[]; vacio?: string; deshabilitado?: boolean }) {
  const ref = useRef<HTMLElement>(null);
  useEventoCalcite(ref, "calciteSelectChange", (e) => onCambio((e.target as ConValor).value));
  useSincronizar(ref, "value", valor);
  return (
    <Rotulo etiqueta={etiqueta} obligatorio={obligatorio} ayuda={ayuda}>
      <calcite-select ref={ref} label={etiqueta} {...booleanos({ disabled: deshabilitado })}>
        {vacio !== undefined && <calcite-option value="" {...booleanos({ selected: valor === "" })}>{vacio}</calcite-option>}
        {opciones.map((o) => (
          <calcite-option key={o.valor} value={o.valor} {...booleanos({ selected: o.valor === valor })}>
            {o.etiqueta}
          </calcite-option>
        ))}
      </calcite-select>
    </Rotulo>
  );
}

/** Casilla de sí o no, con su texto al lado. */
export function CampoCasilla({ etiqueta, marcada, onCambio }: { etiqueta: string; marcada: boolean; onCambio: (marcada: boolean) => void }) {
  const ref = useRef<HTMLElement>(null);
  useEventoCalcite(ref, "calciteCheckboxChange", (e) => onCambio((e.target as HTMLElement & { checked: boolean }).checked));
  useSincronizar(ref, "checked", marcada);
  return (
    <calcite-label layout="inline">
      <calcite-checkbox ref={ref} label={etiqueta} {...booleanos({ checked: marcada })} />
      {etiqueta}
    </calcite-label>
  );
}

/** Deslizador de un número con su valor a la vista (`texto`, ya formateado): para pesos y presupuestos que se ajustan probando. */
export function CampoDeslizador({
  etiqueta,
  valor,
  texto,
  minimo,
  maximo,
  paso,
  onCambio,
  ayuda,
}: {
  etiqueta: string;
  valor: number;
  texto: string;
  minimo: number;
  maximo: number;
  paso: number;
  onCambio: (valor: number) => void;
  ayuda?: string;
}) {
  const ref = useRef<HTMLElement>(null);
  useEventoCalcite(ref, "calciteSliderInput", (e) => onCambio(Number((e.target as ConValor).value)));
  useSincronizar(ref, "value", valor);
  return (
    <Rotulo etiqueta={`${etiqueta}: ${texto}`} ayuda={ayuda}>
      <calcite-slider ref={ref} label={`${etiqueta}: ${texto}`} min={minimo} max={maximo} step={paso} value={valor} />
    </Rotulo>
  );
}
