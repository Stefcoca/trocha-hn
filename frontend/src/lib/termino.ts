import { t } from "i18next";

/** Palabra de la API (categoría, nivel, severidad, estado de un valor) en el idioma activo; una que no conoce se muestra tal cual. */
export function termino(id: string): string {
  return t(`termino.${id}`, { defaultValue: id.replace(/_/g, " ") });
}

/** Primera letra en mayúscula, para usar el término como título o como celda. */
export function capitalizar(texto: string): string {
  return texto.charAt(0).toUpperCase() + texto.slice(1);
}
