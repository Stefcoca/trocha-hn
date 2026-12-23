import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { CapaGeo, Inventario, MantenimientoRed, Normativas, Priorizacion, TramoDetalle, Vulnerabilidad } from "../../api/types";
import { boton, cambiar, deshabilitado, esperar, estaDeshabilitado, estaMarcado, estaPlegado, interruptor, mover, obtener, panel, plegar, pulsar } from "../../pruebas/calcite";
import { meta, montar, porDefecto } from "../../pruebas/montar";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const punto = (nombre: string, lon: number, lat: number, extra: Record<string, string | number | boolean> = {}): CapaGeo["features"][number] => ({
  properties: { nombre, ...extra },
  geometry: { type: "Point", coordinates: [lon, lat] },
});

const cuadro = [
  [-88, 14],
  [-87.9, 14],
  [-87.9, 14.1],
  [-88, 14],
];

const capas = {
  "/api/capas/comunidades": { features: [punto("La Prueba", -87.9, 14.2, { poblacion: 300, en_area_influencia: true, tiempo_salud_min: 8, tiempo_escuela_min: 3 })] },
  "/api/capas/escuelas": { features: [punto("Escuela Demo", -87.9, 14.21, { nivel: "primaria" })] },
  "/api/capas/centros_salud": { features: [] },
  "/api/capas/areas_protegidas": { features: [{ properties: { nombre: "Reserva Demo", zona: "nucleo" }, geometry: { type: "Polygon", coordinates: [cuadro] } }] },
  "/api/capas/cauces": { features: [{ properties: { nombre: "Quebrada Demo" }, geometry: { type: "LineString", coordinates: [[-87.9, 14.2], [-87.89, 14.21]] } }] },
};

const tramo = (cambios: Partial<TramoDetalle> = {}): TramoDetalle => ({
  propiedades: {
    tramo_id: "T1", carretera_id: "TST-001", nombre: "Ramal Demo", km_ini: 0, km_fin: 0.5, longitud_m: 500, superficie: "no_pavimentada", municipio: "Municipio Demo",
    categoria_vial: "vecinal", categoria_vial_coincide: false, prioridad: 15.9, prioridad_base: 24.9, factor_necesidad: 0.63, posicion: 11,
    indice_condicion: 43.9, categoria_condicion: "malo", costo_total: 250_000, riesgo_climatico: 68.5, categoria_riesgo: "alto",
    poblacion_directa: 299, poblacion_acumulada: 3357, tratamiento_nombre: "Regravado", regimen_mantenimiento: "periodico", ciclo_anios: 4,
    beneficio_costo: 1.2, comunidades: 1, escuelas: 1, centros_salud: 0, area_productiva_ha: 120, area_cafe_ha: 80, ramales_conectados: 0,
    tramos_dependientes: 0, tiempo_salud_min: 8, tiempo_origen_min: 20, lluvia_max_24h_mm: 108, pendiente_pct: 6.6, cruces_cauce: 1,
  },
  inspeccion: { fecha: "2026-11-20", metodo: "visual_rapida", espesor_grava_cm: null },
  danos: [{ tipo: "bache", nombre: "Baches", severidad: "alta", extension_pct: 10.2, deduccion: 12 }],
  recomendacion: { principal: { regla: "NP3" } },
  costo: { partidas: [{ nombre: "Regravado", unidad: "km", cantidad: 0.5, costo_unitario: 500_000, costo: 250_000, regla: "NP3", estado_costo: "supuesto", fuente_costo: null }] },
  riesgo: { historico: { indice: 68.5, categoria: "alto" }, ssp585_2050: { indice: 72.3, categoria: "alto" } },
  escenarios: [{ id: "historico", nombre: "Clima histórico", estado: "supuesto", fuente: null }, { id: "ssp585_2050", nombre: "SSP5-8.5 hacia 2050", estado: "supuesto", fuente: null }],
  ambiental: { nivel: "medio", dictamen: "Alertas en el tamizaje", alertas: [{ nivel: "medio", mensaje: "Dentro de la zona de amortiguamiento" }], areas: [{ nombre: "Reserva Demo", zona: "amortiguamiento" }], bosque_pct: 12, sin_evaluar: [], tramite: { seccion: "5.1", formulario: "DECA-001-A", texto: "Ruta de mantenimiento." } },
  externas: null,
  procedencia_externas: null,
  desglose_prioridad: [{ criterio: "condicion", nombre: "Necesidad por condición", normalizado: 0.7, peso_pct: 30, aporte: 21.5, estado: "supuesto", fuente: null }],
  ramales: [],
  comunidades: [{ nombre: "La Prueba", poblacion: 299, dist_tramo_m: 120 }],
  ...cambios,
});

const conMapa = (extra: Record<string, unknown> = {}) => ({ ...porDefecto(), ...capas, "/api/tramos/T1": tramo(), ...extra });

describe("Red general: Mapa", () => {
  it("colorea por la capa elegida y explica qué significa cada color", async () => {
    montar(conMapa(), "/red/mapa");
    expect(await screen.findByText("Prioridad baja")).toBeTruthy();
    pulsar(obtener("tab", "Condición"));
    expect(screen.getByText("Sin inspección")).toBeTruthy();
    expect(screen.getByText("malo (desde 25)")).toBeTruthy();
    pulsar(obtener("tab", "Ambiental"));
    expect(screen.getByText("El tamizaje ambiental no es una categoría legal.")).toBeTruthy();
  });

  it("las capas de contexto se encienden y apagan desde la lista", async () => {
    montar(conMapa(), "/red/mapa");
    await screen.findByText("Prioridad baja");
    const rios = interruptor("Ríos (gruesos) y quebradas (finas)");
    expect(estaMarcado(rios)).toBe(true);
    expect(estaMarcado(interruptor("Bosque"))).toBe(false);
    mover(rios, false);
    await waitFor(() => expect(estaMarcado(interruptor("Ríos (gruesos) y quebradas (finas)"))).toBe(false));
  });

  it("una capa sin datos cargados sale apagada y dicho con palabras; no se pide ni se dibuja vacía", async () => {
    montar({ ...conMapa({ "/api/meta": { ...meta(), datasets_faltantes: ["centros_salud"] } }) }, "/red/mapa");
    await screen.findByText("Prioridad baja");
    expect(estaDeshabilitado(interruptor(/Centros de salud/))).toBe(true);
    expect(document.querySelector('calcite-list-item[label="Centros de salud"]')?.getAttribute("description")).toBe("sin datos");
  });

  it("«Ninguna» apaga todas las capas y «Todas» enciende las que tienen datos", async () => {
    montar(conMapa({ "/api/meta": { ...meta(), datasets_faltantes: ["centros_salud"] } }), "/red/mapa");
    await screen.findByText("Prioridad baja");
    fireEvent.click(boton("Ninguna")!);
    await waitFor(() => expect(estaMarcado(interruptor("Ríos (gruesos) y quebradas (finas)"))).toBe(false));
    fireEvent.click(boton("Todas")!);
    await waitFor(() => expect(estaMarcado(interruptor("Bosque"))).toBe(true));
    expect(estaMarcado(interruptor(/Centros de salud/))).toBe(false);
  });

  it("los controles del mapa se pliegan para dejar el mapa libre", async () => {
    montar(conMapa(), "/red/mapa");
    await screen.findByText("Prioridad baja");
    expect(estaPlegado(panel(/Capas del territorio/))).toBe(false);
    plegar(panel(/Capas del territorio/), true);
    await waitFor(() => expect(estaPlegado(panel(/Capas del territorio/))).toBe(true));
  });

  it("con un tramo elegido muestra su detalle y de dónde sale cada costo y cada peso", async () => {
    montar(conMapa(), "/red/mapa?tramo=T1");
    expect(await screen.findByText("T1 · Ramal Demo")).toBeTruthy();
    expect(screen.getByText("Condición y daños")).toBeTruthy();
    // Una partida y un criterio: ambos son supuestos sin fuente, y se dice.
    expect(screen.getAllByText("supuesto · fuente: sin fuente").length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText(/revisar/)).toBeTruthy();
    expect(screen.getByText(/no es una categorización legal/)).toBeTruthy();
  });

  it("sin datos de bosque lo dice junto al dictamen: no es 0 % ni «revisado»", async () => {
    const amb = { ...tramo().ambiental, nivel: "bajo", bosque_pct: null, sin_evaluar: ["bosque"] };
    montar(conMapa({ "/api/tramos/T1": tramo({ ambiental: amb }) }), "/red/mapa?tramo=T1");
    expect(await screen.findByText(/Sin evaluar por falta de datos: Bosque/)).toBeTruthy();
    expect(screen.getByText(/Bosque en el corredor: sin dato/)).toBeTruthy();
    expect(screen.getByText("bajo · incompleto")).toBeTruthy();
    expect(screen.queryByText(/Entorno de la vía/)).toBeNull();
  });

  it("arbolado y pérdida de copa se muestran como del entorno de la vía, con ancho, fuente y fecha", async () => {
    const p = { dataset: "cobertura_via", fuente: "Fuente de prueba", fecha_descarga: "2026-12-21", entorno_id: "TST-001", buffer_via_m: 250 };
    montar(conMapa({ "/api/tramos/T1": tramo({ externas: { bosque_pct: 55, perdida_bosque_pct: 7 }, procedencia_externas: { bosque_pct: p, perdida_bosque_pct: p } }) }), "/red/mapa?tramo=T1");
    expect(await screen.findByText("Entorno de la vía TST-001 (250 m a cada lado), no del tramo; no entra en el tamizaje.")).toBeTruthy();
    expect(screen.getByText("Arbolado en ese entorno: 55 %")).toBeTruthy();
    expect(screen.getByText(/Pérdida de copa arbórea en ese entorno: 7 %/)).toBeTruthy();
    expect(screen.getByText("Fuente: Fuente de prueba · descargado: 2026-12-21")).toBeTruthy();
    expect(screen.getByText(/Bosque en el corredor: 12 %/)).toBeTruthy();
  });

  it("un dato externo sin fuente se dice y no se presenta como del entorno de la vía", async () => {
    const p = { dataset: "estadisticas_tramo", fuente: "sin fuente", fecha_descarga: null };
    montar(conMapa({ "/api/tramos/T1": tramo({ externas: { bosque_pct: 42, perdida_bosque_pct: null }, procedencia_externas: { bosque_pct: p } }) }), "/red/mapa?tramo=T1");
    expect(await screen.findByText(/Dato externo de estadisticas_tramo/)).toBeTruthy();
    expect(screen.getByText("Fuente: sin fuente · descargado: fecha sin declarar")).toBeTruthy();
    expect(screen.queryByText(/Pérdida de copa/)).toBeNull();
  });

  it("desde el detalle de un tramo se llega a su sección típica", async () => {
    montar(conMapa(), "/red/mapa?tramo=T1");
    const enlace = await esperar("link", "Ver su sección típica");
    expect(enlace.getAttribute("href")).toContain("/red/secciones?tramo=T1");
  });

  it("un tramo sin inspección no recibe tratamiento ni un índice inventado", async () => {
    const sin = tramo({ inspeccion: null, danos: [], recomendacion: { principal: null }, costo: { partidas: [] } });
    montar(conMapa({ "/api/tramos/T1": sin }), "/red/mapa?tramo=T1");
    expect(await screen.findByText(/Tramo sin inspección: no se recomienda tratamiento/)).toBeTruthy();
    expect(screen.getByText("Sin recomendación.")).toBeTruthy();
  });

  it("un tramo se elige desde la lista, sin usar el mapa (vía con teclado)", async () => {
    montar(conMapa(), "/red/mapa");
    await screen.findByText("Prioridad baja");
    expect(screen.queryByText("Condición y daños")).toBeNull();
    cambiar(obtener("combobox", /^Tramo/), "T1");
    expect(await screen.findByText("T1 · Ramal Demo")).toBeTruthy();
    // Volver a «Elegir un tramo…» cierra el detalle.
    cambiar(obtener("combobox", /^Tramo/), "");
    await waitFor(() => expect(screen.queryByText("Condición y daños")).toBeNull());
  });

  it("se puede cerrar el detalle", async () => {
    montar(conMapa(), "/red/mapa?tramo=T1");
    pulsar(await esperar("button", "Cerrar el detalle"));
    expect(screen.queryByText("Condición y daños")).toBeNull();
  });

  it("si el detalle falla lo dice", async () => {
    montar(conMapa({ "/api/tramos/T1": { falla: "tramo no encontrado" } }), "/red/mapa?tramo=T1");
    expect(await screen.findByText(/No se pudo cargar el detalle del tramo: tramo no encontrado/)).toBeTruthy();
  });
});

const prioridad = (): Priorizacion => ({
  criterios: [{ id: "condicion", nombre: "Necesidad por condición", peso: 30, peso_pct: 30, estado: "supuesto", fuente: null }],
  escenario: "historico",
  presupuesto: 5_000_000,
  metodo: "voraz_con_salto",
  resumen: { candidatos: 2, financiados: 1, costo_candidatos: 9_000_000, costo_financiado: 4_000_000, saldo: 1_000_000, km_financiados: 0.5 },
  rutinario: { tramos: 74, km: 37, costo_anual: 5_330_668 },
  sin_inspeccion: ["T9"],
  ranking: [
    { posicion: 1, tramo_id: "T1", nombre: "Ramal Demo", indice_condicion: 43.9, categoria_condicion: "malo", tratamiento_nombre: "Regravado", costo_total: 4_000_000, costo_acumulado: 4_000_000, financiado: true, puntaje: 35.2, poblacion_acumulada: 3357, nivel_ambiental: "alto", beneficio_costo: null },
    { posicion: 2, tramo_id: "T2", nombre: "Ramal Dos", indice_condicion: 30, categoria_condicion: "malo", tratamiento_nombre: "Rehabilitación", costo_total: 5_000_000, costo_acumulado: 9_000_000, financiado: false, puntaje: 30, poblacion_acumulada: 100, nivel_ambiental: "bajo", beneficio_costo: 0.8 },
  ],
});

const mantenimiento = (): MantenimientoRed => ({
  resumen_red: { conservacion_anual_equivalente: 6_000_000 },
  plan: {
    presupuesto: 3_000_000, necesidad_conservacion: 10_000_000, cobertura_pct: 30, brecha: 7_000_000,
    rutinario: { tramos: 74, financiados: 74 },
    periodico: { tramos: 25, financiados: 1, lista: [{ tramo_id: "T5", tratamiento_nombre: "Recapeo", costo_total: 2_250_000, ciclo_anios: 8, financiado: true }] },
    capital_fuera_de_conservacion: { costo: 18_000_000 },
  },
  sin_historial: "No hay historial de mantenimiento por tramo.",
});

const conPrioridad = () => ({ ...conMapa(), "POST /api/priorizacion": prioridad(), "/api/mantenimiento": mantenimiento() });

describe("Red general: Prioridad", () => {
  it("dice qué tramos se atenderían y cuáles no, con palabras y no solo con color", async () => {
    montar(conPrioridad(), "/red/prioridad");
    expect(await screen.findByText("T1 · Ramal Demo")).toBeTruthy();
    expect(screen.getByText("con presupuesto")).toBeTruthy();
    expect(screen.getByText("sin presupuesto")).toBeTruthy();
    expect(screen.getByText("1 de 2")).toBeTruthy();
    expect(screen.getByText(/Fuera del ranking: 74 tramos \(37\.0 km\)/)).toBeTruthy();
    // La lista de tramos sin inspección va plegada: se ve el conteo, no los ids, hasta pedirlos.
    const lista = obtener("button", "1 tramo sin inspección: ver cuál");
    expect(screen.queryByText("T9")).toBeNull();
    pulsar(lista);
    expect(await screen.findByText("T9")).toBeTruthy();
  });

  it("sin tramos con tratamiento y costo dice por qué, no «0 de 0» ni una tabla vacía, y no vuelca los ids", async () => {
    const vacia: Priorizacion = {
      ...prioridad(),
      resumen: { candidatos: 0, financiados: 0, costo_candidatos: 0, costo_financiado: 0, saldo: 5_000_000, km_financiados: 0 },
      rutinario: { tramos: 0, km: 0, costo_anual: 0 },
      sin_inspeccion: ["T1", "T2", "T3"],
      ranking: [],
    };
    montar({ ...conPrioridad(), "POST /api/priorizacion": vacia }, "/red/prioridad");
    expect(await screen.findByText(/Todavía no hay nada que ordenar: ningún tramo tiene tratamiento ni costo, porque los 3 tramos/)).toBeTruthy();
    expect(screen.queryByText("0 de 0")).toBeNull();
    expect(screen.queryByText(/Fuera del ranking/)).toBeNull();
    expect(obtener("button", "3 tramos sin inspección: ver cuáles")).toBeTruthy();
    expect(screen.queryByText("T1, T2, T3")).toBeNull();
  });

  it("pone el nombre de la pantalla en el título de la pestaña", async () => {
    montar(conPrioridad(), "/red/prioridad");
    await screen.findByText("T1 · Ramal Demo");
    expect(document.title).toBe("Prioridad · Activos viales");
  });

  it("aclara que el presupuesto es un supuesto de escenario y que los pesos son supuestos sin fuente", async () => {
    montar(conPrioridad(), "/red/prioridad");
    expect(await screen.findByText(/el presupuesto es un supuesto que se mueve/)).toBeTruthy();
    expect(screen.getByText("supuesto · fuente: sin fuente")).toBeTruthy();
  });

  it("restablecer los pesos está deshabilitado mientras no se haya cambiado ninguno", async () => {
    montar(conPrioridad(), "/red/prioridad");
    const boton = await esperar("button", "Volver a los pesos por defecto");
    expect(deshabilitado(boton)).toBe(true);
  });

  it("muestra el plan de mantenimiento con sus ciclos como supuestos", async () => {
    montar(conPrioridad(), "/red/prioridad");
    expect(await screen.findByText("Recapeo · cada 8 años (supuesto)")).toBeTruthy();
    expect(screen.getByText(/Ciclos y regímenes supuestos\. No hay historial de mantenimiento por tramo\./)).toBeTruthy();
  });

  it("al elegir un tramo de la lista lleva al mapa con ese tramo abierto", async () => {
    montar(conPrioridad(), "/red/prioridad");
    fireEvent.click(await screen.findByText("T1 · Ramal Demo"));
    expect(await screen.findByText("Condición y daños")).toBeTruthy();
  });

  it("si el cálculo falla lo dice", async () => {
    montar({ ...conPrioridad(), "POST /api/priorizacion": { falla: "presupuesto inválido" } }, "/red/prioridad");
    expect(await screen.findByText(/No se pudo calcular la prioridad: presupuesto inválido/)).toBeTruthy();
  });
});

const municipio = (codigo: string, nombre: string, posicion: number, cambios: Partial<Vulnerabilidad["municipios"][number]> = {}): Vulnerabilidad["municipios"][number] => ({
  codigo, municipio: nombre, departamento: "Depto Demo", poblacion: 9000, vulnerabilidad: 70.8, categoria: "muy_alta", posicion, posicion_p05: posicion, posicion_p95: posicion + 2,
  frecuencia_top_n: 0.98, prioridad_vial: 43.8, posicion_vial: posicion, factor_vulnerabilidad: 0.7, factor_brecha: 0.9, factor_costo_eficiencia: 0.5, costo_disponible: false,
  personas_por_millon_hnl: null, confianza_datos_pct: 60, tramos_en_sistema: 0,
  desglose: [{ dimension: "socioeconomica", nombre: "Socioeconómica", puntaje: 85.7, peso_pct: 35, aporte: 30, indicadores: [{ id: "pobreza", nombre: "Pobreza (NBI)", valor: 89.9, normalizado: 1, anio: 2013 }] }],
  ...cambios,
});

const vulnerabilidad = (cambios: Partial<Vulnerabilidad> = {}): Vulnerabilidad => ({
  escenario: "historico", metodo: "media_ponderada",
  dimensiones: [{ id: "socioeconomica", nombre: "Socioeconómica", peso: 35, estado: "supuesto", fuente: null, indicadores: [{ nombre: "Pobreza (NBI)" }] }],
  categorias: [{ nombre: "muy_alta", min: 70, color: "#c62828" }, { nombre: "baja", min: 0, color: "#2e9e5b" }],
  sensibilidad: { simulaciones: 200, variacion_pesos: 0.2, top_n: 10, solapamiento_top_n_medio: 0.9, correlacion_rangos_media: 0.95, robustos_top_n: ["9901"], inestables_top_n: ["9902"], metodo_alterno: "geometrica", solapamiento_top_n_metodo_alterno: 0.8 },
  avisos: [],
  calidad_datos: { anio_actual: 2026, antiguedad_max_anios: 10, indicadores_configurados: 1, indicadores_recientes: 0, anio_mas_antiguo: 2013, confianza_media_pct: 60, hay_tabla_de_anios: true, por_indicador: [{ campo: "pobreza_nbi_pct", nombre: "Pobreza (NBI)", anio: 2013, reciente: false, municipios_con_dato: 2, nota: null }] },
  comparacion_inform: { disponible: false, motivo: "No hay matriz INFORM cargada." },
  resumen: { municipios: 2, poblacion_muy_alta_o_alta: 18000, municipios_con_red_inventariada: 1 },
  municipios: [
    municipio("9901", "Municipio Demo 01", 1, { tramos_en_sistema: 3 }),
    municipio("9902", "Municipio Demo 02", 2),
  ],
  enlace_red: { "9901": { tramos: 3, km: 1.5, costo_total: 5_000_000, indice_condicion_medio: 55, tramos_prioritarios: [{ tramo_id: "T1", tratamiento_nombre: "Regravado", prioridad: 15.9 }] } },
  geojson: {
    features: [
      { properties: { codigo: "9901", municipio: "Municipio Demo 01", vulnerabilidad: 70.8, posicion: 1, prioridad_vial: 43.8, posicion_vial: 1, frecuencia_top_n: 0.98 }, geometry: { type: "Polygon", coordinates: [cuadro] } },
      { properties: { codigo: "9902", municipio: "Municipio Demo 02", vulnerabilidad: 60, posicion: 2, prioridad_vial: 40, posicion_vial: 2, frecuencia_top_n: 0.5 }, geometry: { type: "Polygon", coordinates: [cuadro] } },
    ],
  },
  ...cambios,
});

const conVuln = (v: Vulnerabilidad = vulnerabilidad()) => ({ ...conMapa(), "POST /api/vulnerabilidad": v });

describe("Red general: Vulnerabilidad", () => {
  it("sin indicadores municipales cargados lo dice con palabras y lleva a ver qué datos faltan, sin mostrar el mensaje técnico", async () => {
    montar({ ...conVuln(), "/api/meta": { ...meta(), datasets_faltantes: ["indicadores_municipales"] }, "POST /api/vulnerabilidad": { falla: "No hay indicadores municipales ni límites reales cargados (docs/11)" } }, "/red/vulnerabilidad");
    expect(await screen.findByText(/falta cargar los indicadores municipales/)).toBeTruthy();
    expect(screen.queryByText(/docs\/11/)).toBeNull();
    expect((await esperar("link", "Ver qué datos faltan")).getAttribute("href")).toBe("/red/datos");
  });

  it("si el cálculo falla por otra causa muestra el error tal cual", async () => {
    montar({ ...conVuln(), "POST /api/vulnerabilidad": { falla: "escenario desconocido" } }, "/red/vulnerabilidad");
    expect(await screen.findByText(/No se pudo calcular la vulnerabilidad: escenario desconocido/)).toBeTruthy();
  });

  it("lista los municipios con su posición, su estabilidad y qué tan firme es el ranking", async () => {
    montar(conVuln(), "/red/vulnerabilidad");
    expect(await screen.findByText(/Municipio Demo 01 · Depto Demo · 9,?000 hab\. · red inventariada/)).toBeTruthy();
    expect(screen.getByText("Robustos (en el top 10 en al menos 90 % de los casos): Municipio Demo 01.")).toBeTruthy();
    expect(screen.getByText("Dependen de los pesos: Municipio Demo 02.")).toBeTruthy();
    expect(screen.getByText("200 simulaciones variando cada peso ±20 %.")).toBeTruthy();
  });

  it("al elegir un municipio con red inventariada ofrece ir a sus tramos", async () => {
    montar(conVuln(), "/red/vulnerabilidad");
    fireEvent.click(await screen.findByText(/Municipio Demo 01 · Depto Demo/));
    const enlace = await esperar("link", "T1");
    expect(enlace.getAttribute("href")).toBe("/red/mapa?tramo=T1");
    expect(screen.getByText("Por qué sale vulnerable")).toBeTruthy();
  });

  it("un municipio sin tramos dice que es un hueco de cobertura y no ausencia de necesidad", async () => {
    montar(conVuln(), "/red/vulnerabilidad");
    fireEvent.click(await screen.findByText(/Municipio Demo 02 · Depto Demo/));
    expect(await screen.findByText(/Es un hueco de cobertura, no ausencia de necesidad/)).toBeTruthy();
  });

  it("sin matriz INFORM dice por qué no hay comparación", async () => {
    montar(conVuln(), "/red/vulnerabilidad");
    expect(await screen.findByText("No hay matriz INFORM cargada.")).toBeTruthy();
  });

  it("con INFORM de maqueta avisa que solo ilustra", async () => {
    const inform = {
      disponible: true as const, referencia: "riesgo_actual", referencias: { riesgo_actual: "Riesgo actual" }, n_comun: 2, sin_pareja_nuestra: 0, sin_pareja_inform: 0,
      correlacion_rangos: 0.7, top_n: 10, solapamiento_top_n: 0.6, coinciden_top_n: ["9901"], solo_nuestro: [], solo_inform: ["9902"],
      mayores_diferencias: [{ codigo: "9902", municipio: "Municipio Demo 02", pos_nuestra: 2, pos_inform: 40 }], lectura: "Concordancia moderada.", estado_datos: "MAQUETA",
    };
    montar(conVuln(vulnerabilidad({ comparacion_inform: inform })), "/red/vulnerabilidad");
    expect(await screen.findByText(/la comparación solo ilustra cómo se vería/)).toBeTruthy();
    expect(screen.getByText("Concordancia moderada.")).toBeTruthy();
    expect(screen.getByText("#40")).toBeTruthy();
  });

  it("sin tabla de años dice que no se puede medir la antigüedad de los datos", async () => {
    const q = vulnerabilidad().calidad_datos;
    montar(conVuln(vulnerabilidad({ calidad_datos: { ...q, hay_tabla_de_anios: false } })), "/red/vulnerabilidad");
    expect(await screen.findByText(/No hay tabla de años de referencia/)).toBeTruthy();
  });

  it("los pesos de las dimensiones muestran su origen", async () => {
    montar(conVuln(), "/red/vulnerabilidad");
    expect(await screen.findByText("supuesto · fuente: sin fuente")).toBeTruthy();
  });
});

const inventario = (): Inventario => ({
  internos: [
    { id: "red_vial", nombre: "Red vial", modulos: ["network"], opcional: false, estado: "MAQUETA", registros: 107, errores_real: [], archivo_real_rechazado: null, carpeta_real: "data/real/red_vial", geometria: "linea", columnas: [{ nombre: "carretera_id", descripcion: "Código único" }], nota: null, fuentes: [{ id: "red_oficial", nombre: "Red vial oficial" }] },
    { id: "clima_grilla", nombre: "Clima", modulos: ["climate"], opcional: true, estado: "FALTANTE", registros: 0, errores_real: ["Falta la columna lluvia"], archivo_real_rechazado: "data/real/clima/archivo.csv", carpeta_real: "data/real/clima", geometria: null, columnas: [], nota: null, fuentes: [] },
  ],
  fuentes: [{ id: "red_oficial", nombre: "Red vial oficial", prioridad: "imprescindible", oficial: { institucion: "SIT", como: "Solicitud formal", url: null, verificacion: "conocimiento_general" }, alternativas: [], formato: "shp", escala: "1:50 000", licencia: "por confirmar", notas: "—" }],
  gee: { licencia: "Uso no comercial", verificacion_licencia: "Confirmar antes de publicar.", limites: "Cuotas por proyecto.", colecciones: [{ id: "CHIRPS", tema: "Lluvia", resolucion: "5 km", uso: "Riesgo", verificacion: "conocimiento_general" }] },
  resumen: { REAL: 0, MAQUETA: 1, FALTANTE: 1 },
});

const normativas = (): Normativas => ({
  normativas: [{ id: "sieca", nombre: "Manual SIECA (2023)", ambito: "regional", que_es: "Manual de mantenimiento.", uso_en_sistema: "Reglas de tratamiento", donde: "SIECA", verificacion: "leído parcialmente", refleja: ["config/tratamientos.yaml"] }],
  trazabilidad: [{ ruta: "costos.regravado", elemento: "Costo de regravado", estado: "supuesto", nota: "", fuente_nombre: null }],
  resumen: { supuesto: 77, referenciado: 13, decision_usuaria: 4 },
});

const conDatos = () => ({ ...porDefecto(), "/api/inventario": inventario(), "/api/normativas": normativas() });

describe("Red general: Datos", () => {
  it("cuenta lo real, lo de maqueta y lo que falta, y dice por qué se rechazó un archivo real", async () => {
    montar(conDatos(), "/red/datos");
    expect(await screen.findByText("Datasets reales")).toBeTruthy();
    expect(screen.getByText("De maqueta (ficticios)").previousElementSibling?.textContent).toBe("1");
    pulsar(obtener("button", /Clima · sin cargar/));
    expect(await screen.findByText(/Real file rejected|Archivo real rechazado \(archivo\.csv\)/)).toBeTruthy();
    expect(screen.getByText(/Falta la columna lluvia/)).toBeTruthy();
  });

  it("las fuentes dicen qué se verificó y cuando no hay enlace lo dicen", async () => {
    montar(conDatos(), "/red/datos");
    pulsar(await esperar("tab", "Fuentes"));
    pulsar(await esperar("button", /Red vial oficial · imprescindible/));
    expect(await screen.findByText("sin enlace")).toBeTruthy();
    expect(screen.getByText("Verificación: conocimiento_general")).toBeTruthy();
  });

  it("Earth Engine aclara que la app no lo llama en vivo y muestra su licencia", async () => {
    montar(conDatos(), "/red/datos");
    pulsar(await esperar("tab", "Earth Engine"));
    expect(await screen.findByText(/La app no llama a Earth Engine en vivo/)).toBeTruthy();
    expect(screen.getByText(/Uso no comercial/)).toBeTruthy();
  });

  it("los supuestos no figuran como validados y cada uno dice su fuente (o que no la tiene)", async () => {
    montar(conDatos(), "/red/datos");
    pulsar(await esperar("tab", "Supuestos"));
    expect(await screen.findByText(/Nada figura como validado/)).toBeTruthy();
    const fila = screen.getByText("Costo de regravado").closest("tr, calcite-table-row") as HTMLElement;
    expect(within(fila).getByText("supuesto")).toBeTruthy();
    expect(within(fila).getByText("sin fuente")).toBeTruthy();
    expect(screen.getByText("77")).toBeTruthy();
  });

  it("si la API falla lo dice", async () => {
    montar({ ...conDatos(), "/api/inventario": { falla: "base no disponible" } }, "/red/datos");
    expect(await screen.findByText(/No se pudieron cargar los datos: base no disponible/)).toBeTruthy();
  });
});
