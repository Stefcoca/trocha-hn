/** Une los nombres de clase que sí corresponden (los falsos, nulos o vacíos se omiten). El orden de las reglas lo da el archivo `.module.css`, no el de los argumentos. */
export function clases(...nombres: (string | false | null | undefined)[]): string {
  return nombres.filter(Boolean).join(" ");
}
