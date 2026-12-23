// Apoyo de las pruebas para los componentes de Calcite. En jsdom no se cargan (ver calcite-stub.ts): son etiquetas con atributos, sin rol ni
// comportamiento. Estas funciones los buscan por lo que la interfaz les pone (su texto o rótulo) y simulan el evento que Calcite emitiría.
import { fireEvent } from "@testing-library/react";

type Texto = string | RegExp;

function buscar(etiqueta: string, atributo: string, valor: Texto): HTMLElement | null {
  const coincide = (a: string) => (typeof valor === "string" ? a === valor : valor.test(a));
  return [...document.querySelectorAll<HTMLElement>(etiqueta)].find((e) => coincide(e.getAttribute(atributo) ?? "")) ?? null;
}

/** Opción del menú de secciones (lo que antes era una pestaña). */
export const opcionMenu = (texto: Texto) => buscar("calcite-menu-item", "text", texto);
export const estaActiva = (el: HTMLElement | null) => el?.hasAttribute("active") === true;

/** Interruptor de una capa. */
export const interruptor = (rotulo: Texto) => buscar("calcite-switch", "label", rotulo);
export const estaMarcado = (el: HTMLElement | null) => el?.hasAttribute("checked") === true;
export const estaDeshabilitado = (el: HTMLElement | null) => el?.hasAttribute("disabled") === true;
export function mover(el: HTMLElement | null, marcado: boolean) {
  if (!el) throw new Error("interruptor no encontrado");
  Object.assign(el, { checked: marcado });
  fireEvent(el, new Event("calciteSwitchChange", { bubbles: true }));
}

/** Botón de Calcite por su texto. */
export const boton = (texto: Texto) =>
  [...document.querySelectorAll<HTMLElement>("calcite-button")].find((e) => (typeof texto === "string" ? e.textContent?.trim() === texto : texto.test(e.textContent ?? ""))) ?? null;

/** Panel flotante por su título, y su plegado. */
export const panel = (titulo: Texto) => buscar("calcite-panel", "heading", titulo);
export const estaPlegado = (el: HTMLElement | null) => el?.hasAttribute("collapsed") === true;
export function plegar(el: HTMLElement | null, plegado: boolean) {
  if (!el) throw new Error("panel no encontrado");
  Object.assign(el, { collapsed: plegado });
  fireEvent(el, new Event("calcitePanelToggle", { bubbles: true }));
}

/** Opción del selector de idioma; elegirla emite el cambio del control. */
export function elegirIdioma(codigo: string) {
  const control = document.querySelector<HTMLElement>("calcite-segmented-control");
  if (!control) throw new Error("selector de idioma no encontrado");
  Object.assign(control, { value: codigo });
  fireEvent(control, new Event("calciteSegmentedControlChange", { bubbles: true }));
}

/** Descripción bajo el nombre de la app (el resumen de la red). */
export const descripcionMarca = () => document.querySelector("calcite-navigation-logo")?.getAttribute("description") ?? null;

// ── Consulta por rol, valiendo para Fluent (rol nativo) y para Calcite (sin rol en jsdom) ──────────────────────────────────────────────────
// Mientras la interfaz mezcla las dos librerías, los tests piden «un botón llamado X» sin saber cuál lo dibuja: primero se busca el rol nativo y,
// si no hay, el elemento de Calcite que haría ese papel. Cuando se retire Fluent, los tests siguen valiendo.
import { queryAllByRole, waitFor } from "@testing-library/react";

const EQUIVALENTE: Record<string, string> = {
  button: "calcite-button:not([href]), calcite-list-item, calcite-accordion-item",
  link: "calcite-button[href], calcite-link[href]",
  textbox: "calcite-input-text, calcite-text-area, calcite-input-date-picker",
  spinbutton: "calcite-input-number",
  combobox: "calcite-select",
  slider: "calcite-slider",
  tab: "calcite-tab-title",
  checkbox: "calcite-checkbox",
  table: "calcite-table",
  row: "calcite-table-row",
};

const nombresDe = (el: Element) => [el.getAttribute("aria-label"), el.getAttribute("label"), el.getAttribute("text"), el.getAttribute("heading"), el.getAttribute("caption"), el.textContent?.trim()].filter((n): n is string => !!n);

/** El elemento que cumple el rol y el nombre (texto exacto o expresión), o null. */
export function rol(nombreRol: string, nombre: Texto, dentro: HTMLElement = document.body): HTMLElement | null {
  const coincide = (n: string) => (typeof nombre === "string" ? n === nombre : nombre.test(n));
  const nativo = queryAllByRole(dentro, nombreRol, { name: nombre })[0];
  if (nativo) return nativo;
  const selector = EQUIVALENTE[nombreRol];
  if (!selector) return null;
  return [...dentro.querySelectorAll<HTMLElement>(selector)].find((e) => nombresDe(e).some(coincide)) ?? null;
}

export function obtener(nombreRol: string, nombre: Texto, dentro?: HTMLElement): HTMLElement {
  const el = rol(nombreRol, nombre, dentro);
  if (!el) throw new Error(`No hay ${nombreRol} llamado ${String(nombre)}`);
  return el;
}

/** Espera a que aparezca (las pantallas cargan datos de la API). */
export const esperar = (nombreRol: string, nombre: Texto, dentro?: HTMLElement) => waitFor(() => obtener(nombreRol, nombre, dentro));

export const deshabilitado = (el: HTMLElement) => el.hasAttribute("disabled") || (el as HTMLButtonElement).disabled === true;
const marcado = (el: HTMLElement) => el.hasAttribute("checked") || (el as HTMLInputElement).checked === true;

const EVENTO_CAMBIO: Record<string, string> = {
  "calcite-input-text": "calciteInputTextInput",
  "calcite-input-number": "calciteInputNumberInput",
  "calcite-text-area": "calciteTextAreaInput",
  "calcite-input-date-picker": "calciteInputDatePickerChange",
  "calcite-select": "calciteSelectChange",
  "calcite-slider": "calciteSliderInput",
};

/** Escribe o elige un valor en un campo, como lo haría la persona; en Calcite emite el evento del componente. */
export function cambiar(el: HTMLElement, valor: string | number) {
  const evento = EVENTO_CAMBIO[el.tagName.toLowerCase()];
  if (!evento) {
    fireEvent.change(el, { target: { value: String(valor) } });
    return;
  }
  Object.assign(el, { value: typeof valor === "number" ? valor : String(valor) });
  fireEvent(el, new Event(evento, { bubbles: true }));
}

/** Pulsa un elemento como lo haría la persona: una casilla, una pestaña, una tarjeta o un desplegable de Calcite emiten su evento; lo demás recibe un clic. */
export function pulsar(el: HTMLElement) {
  const etiqueta = el.tagName.toLowerCase();
  if (etiqueta === "calcite-checkbox") {
    Object.assign(el, { checked: !marcado(el) });
    fireEvent(el, new Event("calciteCheckboxChange", { bubbles: true }));
  } else if (etiqueta === "calcite-tab-title") {
    fireEvent(el, new Event("calciteTabsActivate", { bubbles: true }));
  } else if (etiqueta === "calcite-list-item") {
    fireEvent(el, new Event("calciteListItemSelect", { bubbles: true }));
  } else if (etiqueta === "calcite-accordion-item") {
    const abierto = el.hasAttribute("expanded");
    Object.assign(el, { expanded: !abierto });
    fireEvent(el, new Event(abierto ? "calciteAccordionItemCollapse" : "calciteAccordionItemExpand", { bubbles: true }));
  } else {
    fireEvent.click(el);
  }
}

/** Encabezado de columna de una tabla de Calcite: su texto es un atributo (`heading`), no texto del DOM. */
export const encabezado = (tabla: HTMLElement, texto: Texto) => buscarEn(tabla, "calcite-table-header", "heading", texto);

function buscarEn(dentro: HTMLElement, etiqueta: string, atributo: string, valor: Texto): HTMLElement | null {
  const coincide = (a: string) => (typeof valor === "string" ? a === valor : valor.test(a));
  return [...dentro.querySelectorAll<HTMLElement>(etiqueta)].find((e) => coincide(e.getAttribute(atributo) ?? "")) ?? null;
}
