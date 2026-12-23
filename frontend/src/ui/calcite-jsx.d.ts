import "react";

// Los elementos de Calcite como JSX. Se tipan sin sus atributos (los booleanos van por `booleanos()` en calcite.ts): lo que se pasa es texto.
type ElementoCalcite = import("react").DetailedHTMLProps<import("react").HTMLAttributes<HTMLElement>, HTMLElement> & { [atributo: string]: unknown };

declare module "react" {
  namespace JSX {
    interface IntrinsicElements {
      "calcite-action": ElementoCalcite;
      "calcite-button": ElementoCalcite;
      "calcite-list": ElementoCalcite;
      "calcite-link": ElementoCalcite;
      "calcite-list-item": ElementoCalcite;
      "calcite-loader": ElementoCalcite;
      "calcite-menu": ElementoCalcite;
      "calcite-menu-item": ElementoCalcite;
      "calcite-navigation": ElementoCalcite;
      "calcite-navigation-logo": ElementoCalcite;
      "calcite-panel": ElementoCalcite;
      "calcite-popover": ElementoCalcite;
      "calcite-progress": ElementoCalcite;
      "calcite-segmented-control": ElementoCalcite;
      "calcite-segmented-control-item": ElementoCalcite;
      "calcite-checkbox": ElementoCalcite;
      "calcite-input-date-picker": ElementoCalcite;
      "calcite-input-message": ElementoCalcite;
      "calcite-input-number": ElementoCalcite;
      "calcite-input-text": ElementoCalcite;
      "calcite-label": ElementoCalcite;
      "calcite-option": ElementoCalcite;
      "calcite-select": ElementoCalcite;
      "calcite-slider": ElementoCalcite;
      "calcite-tab-nav": ElementoCalcite;
      "calcite-tab-title": ElementoCalcite;
      "calcite-tabs": ElementoCalcite;
      "calcite-text-area": ElementoCalcite;
      "calcite-notice": ElementoCalcite;
      "calcite-table": ElementoCalcite;
      "calcite-table-row": ElementoCalcite;
      "calcite-table-header": ElementoCalcite;
      "calcite-table-cell": ElementoCalcite;
      "calcite-accordion": ElementoCalcite;
      "calcite-accordion-item": ElementoCalcite;
      "calcite-shell": ElementoCalcite;
      "calcite-switch": ElementoCalcite;
    }
  }
}
