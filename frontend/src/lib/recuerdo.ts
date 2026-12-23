/** Un dato de comodidad que se recuerda entre visitas (p. ej. quién inspecciona). Sin almacenamiento disponible no pasa nada: solo no se recuerda. */
export function leerRecuerdo(clave: string): string {
  try {
    return localStorage.getItem(clave) ?? "";
  } catch {
    return "";
  }
}

export function guardarRecuerdo(clave: string, valor: string) {
  try {
    localStorage.setItem(clave, valor);
  } catch {
    /* sin almacenamiento: solo dura esta visita */
  }
}
