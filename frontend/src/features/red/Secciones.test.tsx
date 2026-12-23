import { cleanup, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { SeccionTramo, SeccionesDisponibles } from "../../api/types";
import { cambiar, esperar, estaActiva, obtener, opcionMenu, pulsar } from "../../pruebas/calcite";
import { montar, porDefecto } from "../../pruebas/montar";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const disponibles = (extra: Partial<SeccionesDisponibles> = {}): SeccionesDisponibles => ({
  disponible: true,
  total_tramos: 412,
  dem: { archivo: "dem.tif", resolucion_m: 31, estado: "REAL" },
  tramos: [
    { tramo_id: "T1", nombre: "Ramal Demo", carretera_id: "C1", km_ini: 4, km_fin: 4.5 },
    { tramo_id: "T2", nombre: "Otro ramal", carretera_id: "C1", km_ini: 4.5, km_fin: 5 },
  ],
  ...extra,
});

const manual = (id: string, nombre: string, carril: number, hombro: number) => ({
  id,
  nombre,
  carriles: 2,
  carril_m: carril,
  hombro_m: hombro,
  bombeo_pct_rango: [4, 5] as [number, number],
  pendiente_hombro_pct: 5,
  cuneta_ancho_m: 2,
  retiro_m: 1,
  estado: "referenciado",
  fuente: "hn_manual_carreteras",
  nota: "El «2.00» de la cuneta por confirmar.",
  referencia: "Manual de Carreteras, Tomo 3, gráfico 3-I-11, pág. PDF 48",
});

const supuesto = (extra: Record<string, number> = {}) => ({ estado: "supuesto", fuente: null, nota: "Elegido por el sistema, sin validar.", ...extra });

const estacion = (corte: number, relleno: number, balasto: number) => ({
  superficie: [[-2.7, 100], [-2, 100.1], [0, 100.2], [2, 100.1], [2.7, 100]] as [number, number][],
  movimiento: [[-6, 101], [-4, 99.6], [-2.7, 99.9], [0, 100.1], [2.7, 99.9], [5, 99.2]] as [number, number][],
  zonas: [
    { tipo: "corte" as const, anillo: [[2.7, 99.9], [5, 99.2], [5, 101], [2.7, 101], [2.7, 99.9]] as [number, number][], area_m2: corte },
    { tipo: "relleno" as const, anillo: [[-6, 101], [-2.7, 99.9], [-2.7, 100.5], [-6, 101]] as [number, number][], area_m2: relleno },
  ],
  balasto_cm: balasto,
  corte_m2: corte,
  relleno_m2: relleno,
  huella_m: 11.4,
  ancho_franja_m: 13.4,
  ancho_corona_m: 5.4,
  lados: [
    { lado: "izquierdo" as const, tipo: "relleno" as const, cuneta: false, pie_m: 6.1, truncado: false },
    { lado: "derecho" as const, tipo: "corte" as const, cuneta: true, pie_m: 5.3, truncado: false },
  ],
  avisos: [],
});

const seccion = (extra: Partial<SeccionTramo> = {}): SeccionTramo => ({
  tramo_id: "T1",
  disponible: true,
  secciones: [manual("penetracion", "Acceso o penetración (balastro o tierra)", 2, 0.7), manual("vecinal", "Vecinal (balastro)", 2.75, 0.75)],
  supuestos: {
    bombeo_pct: supuesto({ valor: 4.5 }),
    cuneta: supuesto({ profundidad_m: 0.4, talud_lado_via_hv: 3 }),
    taludes: supuesto({ corte_hv: 0.5, relleno_hv: 1.5 }),
    rasante: supuesto(),
    cuneta_por_lado: supuesto(),
    muestreo: supuesto({ semiancho_m: 25, estacion_cada_m: 50 }),
  },
  dem: { archivo: "dem.tif", resolucion_m: 31, estado: "REAL" },
  largo_m: 500,
  pos_m: 250,
  terreno: [[-25, 98], [-10, 99], [0, 100.2], [10, 101.4], [25, 103]],
  pendiente_transversal_pct: 10,
  estaciones_sin_dato: 0,
  avisos: ["El DEM tiene píxeles de decenas de metros y la sección mide menos de 20 m.", "No usa la pendiente longitudinal."],
  escenarios: [
    { id: "penetracion_tierra", nombre: "Acceso o penetración, de tierra", seccion_id: "penetracion", seccion_nombre: "Acceso o penetración (balastro o tierra)", estado: "supuesto", fuente: null, nota: "Combinación elegida para comparar.", estacion: estacion(4.3, 0.8, 0), tramo: { largo_cubierto_m: 500, estaciones: 11, estaciones_truncadas: 0, corte_m3: 2558, relleno_m3: 1577, balasto_m3: 0, huella_max_m: 27.7, franja_max_m: 29.7 } },
    { id: "vecinal_balasto", nombre: "Vecinal, con balasto", seccion_id: "vecinal", seccion_nombre: "Vecinal (balastro)", estado: "supuesto", fuente: null, nota: "Misma capa de 15 cm, sección más ancha.", estacion: estacion(7.1, 0.7, 15), tramo: { largo_cubierto_m: 500, estaciones: 11, estaciones_truncadas: 0, corte_m3: 4031, relleno_m3: 1932, balasto_m3: 525, huella_max_m: 29.7, franja_max_m: 31.7 } },
  ],
  ...extra,
});

const con = (extra: Record<string, unknown> = {}) => ({ ...porDefecto(), "/api/secciones": disponibles(), "/api/tramos/T1/seccion?pos=0.5": seccion(), ...extra });

describe("Red general: Secciones", () => {
  it("dibuja la sección sobre el terreno y da las cifras de cada escenario", async () => {
    montar(con(), "/red/secciones");
    expect(await screen.findByRole("img", { name: /Sección transversal del tramo T1 a 250 m del inicio/ })).toBeTruthy();
    expect(screen.getByText("Corte (se excava)")).toBeTruthy();
    expect(screen.getByText("Relleno (se agrega)")).toBeTruthy();
    expect(screen.getByText("4.3 m²")).toBeTruthy();
    expect(screen.getByText(/el terreno sube 10 % hacia la derecha/)).toBeTruthy();
    // El lado en corte lleva cuneta y el lado en relleno no.
    expect(screen.getByText("Corte, con cuneta")).toBeTruthy();
    expect(screen.getByText("Relleno, sin cuneta")).toBeTruthy();
  });

  it("cambia de escenario y las cifras cambian con él", async () => {
    montar(con(), "/red/secciones");
    await screen.findByText("4.3 m²");
    pulsar(obtener("tab", "Vecinal, con balasto"));
    expect(screen.getByText("7.1 m²")).toBeTruthy();
    expect(screen.getByText("15 cm")).toBeTruthy();
    expect(screen.getByText("De dónde sale cada medida: Vecinal (balastro)")).toBeTruthy();
  });

  it("compara los escenarios sobre todo el tramo y dice que son órdenes de magnitud, sin costos", async () => {
    montar(con(), "/red/secciones");
    const tabla = await esperar("table", "Los tres escenarios sobre todo el tramo");
    expect(within(tabla).getByText("2,558")).toBeTruthy();
    expect(within(tabla).getByText("4,031")).toBeTruthy();
    expect(screen.getByText(/órdenes de magnitud, no cantidades de obra, y no incluyen costos/)).toBeTruthy();
  });

  it("cada medida dice su procedencia: las del Manual con su fuente y lo elegido como supuesto sin fuente", async () => {
    montar(con(), "/red/secciones");
    const tabla = await esperar("table", /De dónde sale cada medida/);
    expect(within(tabla).getAllByText(/referenciado · fuente:/).length).toBeGreaterThanOrEqual(4);
    expect(within(tabla).getAllByText("supuesto · fuente: sin fuente").length).toBeGreaterThanOrEqual(5);
    expect(within(tabla).getByText("4.5 % (el Manual da de 4 a 5 %)")).toBeTruthy();
    expect(screen.getByText(/gráfico 3-I-11, pág. PDF 48/)).toBeTruthy();   // la referencia del Manual va una vez, bajo la tabla
  });

  it("avisa de los límites del DEM y de lo que el cálculo no hace", async () => {
    montar(con(), "/red/secciones");
    expect(await screen.findByText(/píxeles de decenas de metros/)).toBeTruthy();
    expect(screen.getByText(/No usa la pendiente longitudinal/)).toBeTruthy();
  });

  it("al mover el punto pide la sección de ahí, sin pedir en cada paso del deslizador", async () => {
    const { peticiones } = montar(con({ "/api/tramos/T1/seccion?pos=0.1": seccion({ pos_m: 50 }) }), "/red/secciones");
    cambiar(await esperar("slider", /Punto/), 10);
    await waitFor(() => expect(peticiones).toContain("/api/tramos/T1/seccion?pos=0.1"));
    expect(peticiones).not.toContain("/api/tramos/T1/seccion?pos=0.3");
  });

  it("solo ofrece los tramos que tienen terreno y dice cuántos son", async () => {
    montar(con(), "/red/secciones");
    expect(await screen.findByText(/para 2 de los 412 tramos de la red; el resto no se puede dibujar/)).toBeTruthy();
    const lista = obtener("combobox", "Tramo");
    expect([...lista.querySelectorAll("calcite-option")].map((o) => o.textContent)).toEqual(["T1 · Ramal Demo", "T2 · Otro ramal"]);
  });

  it("un tramo que el DEM no cubre dice por qué y no dibuja nada", async () => {
    montar(con({ "/api/tramos/T1/seccion?pos=0.5": seccion({ disponible: false, motivo: "El DEM no cubre este tramo.", terreno: undefined, escenarios: undefined }) }), "/red/secciones");
    expect(await screen.findByText("El DEM no cubre este tramo.")).toBeTruthy();
    expect(screen.queryByRole("img", { name: /Sección transversal/ })).toBeNull();
  });

  it("si el DEM es el experimental de GEM-15 lo avisa y dice su fuente", async () => {
    const dem = { archivo: "dem_dtm.tif", resolucion_m: 15, estado: "REAL", fuente: "GEM-15 v1.1 DTM (Google, experimental)", experimental: true };
    montar(con({ "/api/secciones": disponibles({ dem }) }), "/red/secciones");
    expect(await screen.findByText(/El modelo de elevación es experimental \(GEM-15 v1\.1 DTM/)).toBeTruthy();
  });

  it("sin DEM cargado lo dice en vez de mostrar una pantalla vacía", async () => {
    montar(con({ "/api/secciones": disponibles({ disponible: false, motivo: "No hay un DEM cargado (va en data/real/dem/).", tramos: [] }) }), "/red/secciones");
    expect(await screen.findByText(/No hay un DEM cargado/)).toBeTruthy();
  });

  it("si falla la lista o el cálculo, lo dice", async () => {
    montar(con({ "/api/secciones": { falla: "sin conexión" } }), "/red/secciones");
    expect(await screen.findByText(/No se pudo cargar el terreno de los tramos: sin conexión/)).toBeTruthy();
    cleanup();
    montar(con({ "/api/tramos/T1/seccion?pos=0.5": { falla: "DEM ilegible" } }), "/red/secciones");
    expect(await screen.findByText(/No se pudo calcular la sección: DEM ilegible/)).toBeTruthy();
  });

  it("es una pestaña de Red general", async () => {
    montar(con(), "/red/secciones");
    await screen.findByRole("heading", { level: 1 });
    expect(estaActiva(opcionMenu("Secciones"))).toBe(true);
  });
});
