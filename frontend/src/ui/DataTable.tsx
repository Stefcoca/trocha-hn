import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { booleanos } from "./calcite";
import { Nota } from "./Nota";
import estilos from "./DataTable.module.css";

interface Columna<T> {
  titulo: string;
  /** Las cifras van a la derecha. */
  numerica?: boolean;
  celda: (fila: T) => ReactNode;
}

interface Props<T> {
  etiqueta: string;
  columnas: Columna<T>[];
  filas: T[];
  clave: (fila: T) => string;
  /** Si se pasa `onElegir`, cada fila se puede elegir (con clic o teclado) y la elegida se resalta. */
  elegida?: string | null;
  onElegir?: (clave: string) => void;
}

/** Tabla de datos: la misma para toda lista de filas con columnas. Sin filas lo dice, no deja un hueco. */
export function DataTable<T>({ etiqueta, columnas, filas, clave, elegida, onElegir }: Props<T>) {
  const { t } = useTranslation();
  if (!filas.length) return <Nota>{t("comun.tablaVacia", { nombre: etiqueta })}</Nota>;
  return (
    <div className={estilos.contenedor}>
      <calcite-table caption={etiqueta} scale="s" interaction-mode={onElegir ? "interactive" : "static"}>
        <calcite-table-row slot="table-header">
          {columnas.map((c) => (
            <calcite-table-header key={c.titulo} heading={c.titulo} alignment={c.numerica ? "end" : "start"} />
          ))}
        </calcite-table-row>
        {filas.map((f) => {
          const k = clave(f);
          return (
            <calcite-table-row key={k} onClick={onElegir && (() => onElegir(k))} {...booleanos({ selected: elegida === k })}>
              {columnas.map((c) => (
                <calcite-table-cell key={c.titulo} alignment={c.numerica ? "end" : "start"}>
                  {c.celda(f)}
                </calcite-table-cell>
              ))}
            </calcite-table-row>
          );
        })}
      </calcite-table>
    </div>
  );
}
