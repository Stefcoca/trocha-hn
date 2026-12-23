// Soportes del entorno de pruebas (jsdom). El test de reglas corre en Node, sin window: ahí no hace falta nada.
import { cambiarIdioma } from "./src/i18n";

// Las pruebas se escriben en español, sea cual sea el idioma del navegador de quien las corre.
cambiarIdioma("es");

if (typeof window !== "undefined") {
  // jsdom no trae ResizeObserver; los avisos de Fluent (MessageBar) lo usan para reajustarse al ancho.
  if (!window.ResizeObserver) {
    window.ResizeObserver = class {
      observe() {}
      unobserve() {}
      disconnect() {}
    };
  }

  // jsdom no dibuja en un lienzo (canvas): sin contexto, las escenas no pintan y el resto de la pantalla se prueba igual.
  HTMLCanvasElement.prototype.getContext = () => null;

  // jsdom no trae matchMedia; AppTheme lo usa para elegir el tema claro/oscuro del sistema.
  if (!window.matchMedia) {
    window.matchMedia = (consulta: string) =>
      ({
        matches: false,
        media: consulta,
        onchange: null,
        addEventListener() {},
        removeEventListener() {},
        addListener() {},
        removeListener() {},
        dispatchEvent: () => false,
      }) as MediaQueryList;
  }
}
