import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { encabezado, esperar, obtener, opcionMenu, pulsar } from "../../pruebas/calcite";
import { montar, panorama, porDefecto } from "../../pruebas/montar";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const abrir = (ruta = "/proyecto/P-001", cambios = {}) => montar({ ...porDefecto(), "/api/proyectos/P-001/dashboard": panorama(cambios) }, ruta);
const TITULO = "P-001 · Camino de P-001";

describe("Punto de estudio: panorama", () => {
  it("abre en el resumen, con su ubicación y un enlace para volver", async () => {
    abrir();
    expect(await screen.findByRole("heading", { level: 1, name: TITULO })).toBeTruthy();
    expect(screen.getByText("RM05 · km 0.0–0.5")).toBeTruthy();
    expect(await screen.findByText("Costo estimado por el sistema")).toBeTruthy();
    expect(obtener("link", /Puntos de estudio/).getAttribute("href")).toBe("/");
  });

  it("no muestra seguimiento: ni presupuesto, ni avance, ni aprobaciones, ni el factor «ciclo»", async () => {
    abrir();
    await screen.findByRole("heading", { level: 1, name: TITULO });
    const texto = document.body.textContent ?? "";
    for (const prohibido of [/presupuesto/i, /avance (físico|financiero)/i, /sobrecosto/i, /aprobaci/i, /ciclo del proyecto/i, /\bG[1-7]\b/]) {
      expect(texto).not.toMatch(prohibido);
    }
  });

  it("cada sección tiene su pestaña y su dirección propia", async () => {
    abrir("/proyecto/P-001/prioridad");
    expect(await screen.findByText("Qué pesa en la prioridad")).toBeTruthy();
    fireEvent.click(opcionMenu("Condición")!);
    expect(await screen.findByText("Daños más frecuentes")).toBeTruthy();
    expect(screen.getByText("Baches")).toBeTruthy();
  });

  it("una sección que no existe vuelve al resumen", async () => {
    abrir("/proyecto/P-001/inventada");
    expect(await screen.findByText("Costo estimado por el sistema")).toBeTruthy();
  });

  it("elegir un factor de la cadena lleva a su sección", async () => {
    abrir();
    const tabla = await esperar("table", "Factores del punto de estudio");
    fireEvent.click(obtener("row", /Regravado/, tabla));
    expect(await screen.findByText("Tratamiento sugerido")).toBeTruthy();
  });

  it("siempre la fuente: dice cuáles valores no tienen y nombra la fuente cuando la hay", async () => {
    abrir();
    expect(await screen.findByText("Valores sin fuente")).toBeTruthy();
    fireEvent.click(opcionMenu("Clima y ambiente")!);
    expect(await screen.findByText(/referenciado · fuente: CHIRPS/)).toBeTruthy();
    expect(screen.getAllByText(/supuesto · fuente: sin fuente/).length).toBeGreaterThan(0);
  });

  it("un dato ausente se muestra como guion y un cero real como 0", async () => {
    abrir("/proyecto/P-001/beneficiarios");
    expect(await screen.findByText("La Prueba")).toBeTruthy();
    expect(screen.getAllByText("—").length).toBeGreaterThan(0);
    expect(screen.getByText("Centros de salud").previousElementSibling?.textContent).toBe("0");
  });

  it("aclara que no hay datos de hogares ni de personas", async () => {
    abrir("/proyecto/P-001/beneficiarios");
    expect(await screen.findByText(/No se muestran datos de hogares ni de personas/)).toBeTruthy();
  });

  it("avisa qué tramos faltan de inspeccionar", async () => {
    const base = panorama();
    abrir("/proyecto/P-001", { resumen: { ...base.resumen, tramos_sin_inspeccion: ["T9"] } });
    expect(await screen.findByText(/1 tramo sin inspección: T9/)).toBeTruthy();
  });

  it("un punto sin tramos en la red lo dice y no inventa variables", async () => {
    abrir("/proyecto/P-001", { sin_tramos: true });
    expect(await screen.findByText(/no tiene tramos de la red/)).toBeTruthy();
    expect(opcionMenu("Condición")).toBeNull();
  });

  it("si el punto no existe lo dice y deja volver", async () => {
    montar({ ...porDefecto(), "/api/proyectos/P-999/dashboard": { falla: "No existe el proyecto P-999" } }, "/proyecto/P-999");
    expect(await screen.findByText("No existe el proyecto P-999")).toBeTruthy();
    expect(obtener("link", /Puntos de estudio/)).toBeTruthy();
  });
});

describe("Punto de estudio: ficha y terreno", () => {
  it("la ficha agrupa las variables, marca las obligatorias y dice cuántas faltan", async () => {
    abrir("/proyecto/P-001/ficha");
    expect(await screen.findByText("3 de 5 variables completas")).toBeTruthy();
    expect(screen.getByText(/Faltan datos obligatorios: Responsable, Latitud\./)).toBeTruthy();
    expect(screen.getByText("Nombre *")).toBeTruthy();
    expect(screen.getByText("No pavimentada")).toBeTruthy();
    expect(obtener("link", "Editar ficha").getAttribute("href")).toBe("/proyecto/P-001/editar");
  });

  it("la ficha no muestra la gestión: ni presupuesto, ni fase del ciclo", async () => {
    abrir("/proyecto/P-001/ficha");
    await screen.findByText("Nombre *");
    const texto = document.body.textContent ?? "";
    expect(texto).not.toMatch(/presupuesto/i);
    expect(texto).not.toMatch(/5,200,000/);
    expect(texto).not.toMatch(/fase del ciclo/i);
  });

  it("un valor ausente es «pendiente» y un cero real se muestra como 0", async () => {
    abrir("/proyecto/P-001/ficha");
    await screen.findByText("Nombre *");
    expect(screen.getAllByText("pendiente").length).toBe(2);
    expect(screen.getByText("0 veh/día")).toBeTruthy();
  });

  it("si el punto no tiene coordenada ofrece usar el centro de su camino", async () => {
    const { llamadas } = abrir("/proyecto/P-001/ficha");
    pulsar(await esperar("button", "Usarla como coordenada"));
    await waitFor(() => expect(llamadas.some((l) => l.clave === "PUT /api/proyectos/P-001/ficha")).toBe(true));
    expect(llamadas[0].cuerpo).toEqual({ lat: 14.24, lon: -87.95 });
  });

  it("el terreno muestra sus cifras, el perfil y de dónde sale cada pendiente de referencia", async () => {
    abrir("/proyecto/P-001/terreno");
    expect(await screen.findByText("Elevación mínima")).toBeTruthy();
    expect(screen.getByRole("img", { name: /Elevación del terreno a lo largo del camino/ })).toBeTruthy();
    expect(screen.getByText(/máximo usual 12 %/)).toBeTruthy();
    expect(screen.getByText(/Es un modelo ficticio de la maqueta/)).toBeTruthy();
  });

  it("con el DTM experimental de GEM-15 avisa que es experimental y muestra su fuente", async () => {
    const dem = { archivo: "dem_dtm.tif", resolucion_m: 15, ficticio: false, estado: "REAL", fuente: "GEM-15 v1.1 DTM (Google, experimental)", experimental: true };
    abrir("/proyecto/P-001/terreno", { terreno: { ...panorama().terreno, dem } });
    expect(await screen.findByText(/dem_dtm\.tif · resolución 15 m · fuente: GEM-15 v1\.1 DTM/)).toBeTruthy();
    expect(screen.getByText(/El modelo de elevación es experimental/)).toBeTruthy();
    expect(screen.queryByText(/Es un modelo ficticio de la maqueta/)).toBeNull();
  });

  it("sin modelo de elevación lo dice y no inventa un perfil", async () => {
    abrir("/proyecto/P-001/terreno", { terreno: { ...panorama().terreno, disponible: false, motivo: "No hay DEM en data/real/dem/.", perfil: null, estadisticas: null } });
    expect(await screen.findByText("No hay DEM en data/real/dem/.")).toBeTruthy();
    expect(screen.queryByRole("img")).toBeNull();
  });
});

describe("Punto de estudio: criterios y fuentes", () => {
  it("pone las fuentes lado a lado, sin mezclarlas, y marca la activa", async () => {
    abrir("/proyecto/P-001/criterios");
    expect(await screen.findByText("Balasto (material de rodadura)")).toBeTruthy();
    const tabla = obtener("table", "Criterios de «Balasto (material de rodadura)» por fuente");
    expect(encabezado(tabla, /SIECA, Manual Centroamericano 2023 · activa/)).toBeTruthy();
    expect(encabezado(tabla, "SIT, pliego LPR-SIT-108-2022")).toBeTruthy();
    expect(within(tabla).getByText("≥ 6 y ≤ 12")).toBeTruthy();
    expect(within(tabla).getByText("> 20")).toBeTruthy();
  });

  it("distingue «no lo exige» de «no consta»: no es lo mismo y no se inventa", async () => {
    abrir("/proyecto/P-001/criterios");
    const tabla = await esperar("table", /Criterios de «Balasto/);
    expect(within(tabla).getByText("no lo exige")).toBeTruthy();
    expect(within(tabla).getAllByText("no consta").length).toBe(2);
  });

  it("la fuente activa se presenta como decisión provisional, con su nota completa", async () => {
    abrir("/proyecto/P-001/criterios");
    expect(await screen.findByText(/Fuente activa: SIECA, Manual Centroamericano 2023 \(decisión de la usuaria\)/)).toBeTruthy();
    expect(screen.getByText(/DECISIÓN PROVISIONAL DE LA INGENIERA/)).toBeTruthy();
  });

  it("dice de dónde sale cada columna y si una no tiene referencia", async () => {
    abrir("/proyecto/P-001/criterios");
    await screen.findByText("Balasto (material de rodadura)");
    expect(screen.getByText("Pliego LPR-SIT-108-2022, especificación 6")).toBeTruthy();
    expect(screen.getByText("sin referencia")).toBeTruthy();
    expect(screen.getAllByText(/referenciado · fuente: Manual SIECA de mantenimiento/).length).toBeGreaterThan(0);
  });

  it("lista las fuentes citadas y despliega dónde están y qué se verificó", async () => {
    abrir("/proyecto/P-001/criterios");
    const fuente = await esperar("button", /Manual SIECA de mantenimiento \(2023\)/);
    pulsar(fuente);
    expect(await screen.findByText(/Dónde está: SIECA; ficha en CEPAL/)).toBeTruthy();
    expect(screen.getByText(/Qué se verificó: aportado_por_autora/)).toBeTruthy();
  });

  it("si el punto no usa estos criterios lo dice con una frase propia", async () => {
    abrir("/proyecto/P-001/criterios", { criterios: { aplica: false, perfil_activo: null, decision: null, bloques: [] } });
    expect(await screen.findByText(/no usa criterios de balasto ni de conformación/)).toBeTruthy();
    expect(screen.queryByText(/tratamiento del proyecto/i)).toBeNull();
  });

  it("sin fuente activa dice que no declara ganadora", async () => {
    const base = panorama().criterios;
    abrir("/proyecto/P-001/criterios", { criterios: { ...base, perfil_activo: null, decision: null } });
    expect(await screen.findByText(/No hay una fuente activa/)).toBeTruthy();
  });
});

describe("Punto de estudio: mantenimiento", () => {
  it("dice cuánto costaría conservar y que son estimaciones, no presupuesto ni plan de obra", async () => {
    abrir("/proyecto/P-001/mantenimiento");
    expect(await screen.findByText("Conservación si se hace ahora")).toBeTruthy();
    expect(screen.getByText("Conservación si se hace ahora").previousElementSibling?.textContent).toBe("L 250,000");
    expect(screen.getByText("Equivalente anual").previousElementSibling?.textContent).toBe("L 62,500");
    expect(screen.getByText(/no como presupuesto ni como plan de obra/)).toBeTruthy();
  });

  it("avisa que no hay historial y que se asume todo vencido, con su fuente", async () => {
    abrir("/proyecto/P-001/mantenimiento");
    expect(await screen.findByText("Sin historial de mantenimiento")).toBeTruthy();
    expect(screen.getByText(/Se asume que TODO tratamiento recomendado hoy está VENCIDO/)).toBeTruthy();
    expect(screen.getByText(/supuesto · fuente: Manual SIECA de mantenimiento/)).toBeTruthy();
  });

  it("un régimen sin tramos muestra 0, no un hueco", async () => {
    abrir("/proyecto/P-001/mantenimiento");
    const tabla = await esperar("table", "Costo de conservación por régimen");
    const fila = obtener("row", /Periódico/, tabla);
    expect(within(fila).getByText("L 0")).toBeTruthy();
  });

  it("el ciclo sigue el plural y un tratamiento sin régimen ni ciclo lo dice, sin inventarlos", async () => {
    abrir("/proyecto/P-001/mantenimiento");
    const tabla = await esperar("table", "Régimen y ciclo por tratamiento");
    expect(within(tabla).getByText("cada 4 años")).toBeTruthy();
    expect(within(tabla).getByText("cada 1 año")).toBeTruthy();
    const sinRegimen = obtener("row", /np_otro/, tabla);
    expect(within(sinRegimen).getByText("sin régimen")).toBeTruthy();
    expect(within(sinRegimen).getByText("—")).toBeTruthy();
  });

  it("las notas largas de cada tratamiento van en un desplegable y se abren al elegirlas", async () => {
    abrir("/proyecto/P-001/mantenimiento");
    await screen.findByText("Notas de cada tratamiento");
    expect(screen.queryByText(/DECISIÓN PENDIENTE de la ingeniera/)).toBeNull();
    pulsar(obtener("button", "Regravado"));
    expect(await screen.findByText(/DECISIÓN PENDIENTE de la ingeniera/)).toBeTruthy();
  });
});
