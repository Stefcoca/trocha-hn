import { t } from "i18next";
import type { Meta } from "../api/types";
import { nf } from "./format";
import { termino } from "./termino";

/** Categoría de condición (la escala la define la API) en palabras: «regular». Sin índice, «sin inspección». */
export function categoriaDeCondicion(indice: number | null, categorias: Meta["categorias_condicion"]): string {
  if (indice == null) return termino("sin_dato");
  const categoria = categorias.find((c) => indice >= c.min);
  return categoria ? termino(categoria.nombre) : nf(indice);
}

/** Etiqueta de la cifra de condición: lleva el índice, que sin la categoría no se entiende. */
export function etiquetaDeCondicion(indice: number | null): string {
  return indice == null ? t("condicion.etiqueta") : t("condicion.etiquetaConIndice", { n: nf(indice) });
}
