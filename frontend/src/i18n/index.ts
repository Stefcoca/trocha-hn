import i18next from "i18next";
import { initReactI18next } from "react-i18next";
import en from "./en.json";
import es from "./es.json";

export const IDIOMAS = ["es", "en"] as const;
export type Idioma = (typeof IDIOMAS)[number];

const CLAVE_IDIOMA = "idioma";

const esIdioma = (valor: string | null): valor is Idioma => IDIOMAS.some((i) => i === valor);

function guardado(): Idioma | null {
  try {
    const valor = localStorage.getItem(CLAVE_IDIOMA);
    return esIdioma(valor) ? valor : null;
  } catch {
    return null; // sin almacenamiento (ventana privada): se usa el idioma del navegador
  }
}

/** El que eligió la persona; si nunca eligió, el del navegador (inglés si es inglés; en cualquier otro caso, español). */
function idiomaInicial(): Idioma {
  const delNavegador = typeof navigator === "undefined" ? "es" : navigator.language.toLowerCase();
  return guardado() ?? (delNavegador.startsWith("en") ? "en" : "es");
}

function aplicar(idioma: Idioma) {
  if (typeof document !== "undefined") document.documentElement.lang = idioma;
}

void i18next.use(initReactI18next).init({
  resources: { es: { translation: es }, en: { translation: en } },
  lng: idiomaInicial(),
  fallbackLng: "es",
  supportedLngs: IDIOMAS,
  interpolation: { escapeValue: false }, // React ya escapa el texto
  initAsync: false, // los textos van incluidos: la app arranca ya traducida
});
aplicar(i18next.language as Idioma);

/** Cambia el idioma de toda la interfaz y lo recuerda para la próxima vez. */
export function cambiarIdioma(idioma: Idioma) {
  try {
    localStorage.setItem(CLAVE_IDIOMA, idioma);
  } catch {
    /* sin almacenamiento: el idioma vale solo para esta sesión */
  }
  void i18next.changeLanguage(idioma);
  aplicar(idioma);
}

/** Idioma que usan los números y las fechas: es-HN para español, en-US para inglés. */
export function localeActual(): string {
  return i18next.language === "en" ? "en-US" : "es-HN";
}
