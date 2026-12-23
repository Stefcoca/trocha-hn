// En las pruebas (jsdom) Calcite no se carga: sus componentes lanzan errores al crearse sin un navegador real. Los elementos quedan como etiquetas
// desconocidas, con sus atributos y su texto a la vista; el comportamiento y el aspecto reales se revisan en el navegador.
export const setAssetPath = () => {};
