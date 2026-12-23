import { cleanup, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { CapaPuntos, Zona } from "../../api/types";
import { cambiar, esperar, obtener, pulsar } from "../../pruebas/calcite";
import { montar, porDefecto } from "../../pruebas/montar";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const servicio = (id: string, nombre: string, extra: Partial<Zona["servicios"][number]> = {}): Zona["servicios"][number] => ({
  id,
  nombre,
  dataset: id === "escuela" ? "escuelas" : "puntos_interes",
  tipo: id === "escuela" ? null : id,
  umbral_tiempo_min: 10,
  n_puntos: 2,
  estado: "supuesto",
  fuente: null,
  estado_datos: "MAQUETA",
  disponible: true,
  comunidades_cubiertas: 1,
  comunidades_total: 2,
  pct_poblacion_cubierta: 62.5,
  tiempo_medio_ponderado_min: 8.4,
  ...extra,
});

/** Dos comunidades: La Prueba queda lejos de la escuela y Sin Camino no tiene acceso por la red. */
const zonaDeEjemplo = (): Zona => ({
  servicios: [servicio("escuela", "Escuelas"), servicio("albergue", "Albergues de emergencia", { disponible: false, n_puntos: 0, estado_datos: null })],
  comunidades: [
    { nombre: "Sin Camino", poblacion: 100, en_area_influencia: false, tiempos: { escuela: null }, estados: { escuela: "sin_acceso" }, brechas: ["escuela"] },
    { nombre: "La Prueba", poblacion: 300, en_area_influencia: true, tiempos: { escuela: 4 }, estados: { escuela: "cubierta" }, brechas: [] },
  ],
  resumen: { comunidades: 2, poblacion: 400, servicios_medidos: 1, comunidades_con_todo_cubierto: 1, brechas_totales: 1 },
  es_maqueta: true,
});

const punto = (nombre: string, lon: number, lat: number): CapaPuntos["features"][number] => ({
  properties: { nombre, ficticio: true },
  geometry: { coordinates: [lon, lat] },
});

const con = (zona: Zona = zonaDeEjemplo()) => ({
  ...porDefecto(),
  "/api/zona": zona,
  "/api/normativas": { normativas: [{ id: "sieca", nombre: "Manual SIECA de mantenimiento (2023)" }] },
  "/api/capas/comunidades": { features: [punto("La Prueba", -87.9, 14.2), punto("Sin Camino", -87.85, 14.25)] },
  "/api/capas/escuelas": { features: [punto("Escuela Demo", -87.9, 14.21)] },
  "/api/capas/centros_salud": { features: [] },
  "/api/capas/puntos_interes": { features: [] },
});

describe("Red general: Zona", () => {
  it("muestra las cifras de la zona y avisa que los puntos y los umbrales no son reales", async () => {
    montar(con(), "/red/zona");
    expect(await screen.findByText("Comunidades en el alcance")).toBeTruthy();
    expect(screen.getByText("1 de 2")).toBeTruthy();
    expect(screen.getByText(/son ficticios/)).toBeTruthy();
    expect(screen.getByText(/Los umbrales de cada servicio son supuestos/)).toBeTruthy();
  });

  it("cada umbral dice de dónde sale: sin fuente se muestra «sin fuente»", async () => {
    montar(con(), "/red/zona");
    // Los dos servicios del ejemplo (medido y sin puntos) declaran su umbral: ninguno oculta que es un supuesto sin fuente.
    expect((await screen.findAllByText("supuesto · fuente: sin fuente")).length).toBe(2);
  });

  it("un servicio sin puntos no se mide ni se da por faltante", async () => {
    montar(con(), "/red/zona");
    expect(await screen.findByText(/no se supone que falte el servicio/)).toBeTruthy();
    expect(screen.getByText("Servicios sin puntos cargados").previousElementSibling?.textContent).toBe("Albergues de emergencia");
  });

  it("lista las comunidades con brechas y dice cuando no tienen acceso por la red", async () => {
    montar(con(), "/red/zona");
    expect(await screen.findByText("Sin Camino · fuera de la red")).toBeTruthy();
    expect(screen.getByText("Escuelas: sin acceso")).toBeTruthy();
    expect(screen.queryByText("La Prueba")).toBeNull();
  });

  it("sin brechas lo dice en lugar de dejar la lista vacía", async () => {
    const z = zonaDeEjemplo();
    z.comunidades = [z.comunidades[1]];
    montar(con(z), "/red/zona");
    expect(await screen.findByText("Ninguna comunidad del alcance queda fuera del umbral.")).toBeTruthy();
  });

  it("al limitar el alcance a un punto de estudio pide el análisis de ese punto", async () => {
    const { peticiones } = montar({ ...con(), "/api/zona?proyecto=P-001": zonaDeEjemplo() }, "/red/zona");
    await screen.findByText("Comunidades en el alcance");
    cambiar(obtener("combobox", "Alcance del análisis"), "P-001");
    await vi.waitFor(() => expect(peticiones).toContain("/api/zona?proyecto=P-001"));
  });

  it("el mapa se puede mirar por servicio desde las pestañas", async () => {
    montar(con(), "/red/zona");
    pulsar(await esperar("tab", "Escuelas"));
    expect(await screen.findByText("Puntos de: Escuelas")).toBeTruthy();
    expect(screen.getByText("Dentro del umbral")).toBeTruthy();
  });

  it("dos comunidades con el mismo nombre no repiten clave en el mapa", async () => {
    const aviso = vi.spyOn(console, "error").mockImplementation(() => {});
    const z = zonaDeEjemplo();
    z.comunidades = [
      { nombre: "La Piña", poblacion: 129, en_area_influencia: true, tiempos: { escuela: 15 }, estados: { escuela: "lejos" }, brechas: ["escuela"] },
      { nombre: "La Piña", poblacion: 31, en_area_influencia: true, tiempos: { escuela: 4 }, estados: { escuela: "cubierta" }, brechas: [] },
    ];
    const comunidad = (nombre: string, poblacion: number, lon: number, lat: number): CapaPuntos["features"][number] => ({ ...punto(nombre, lon, lat), properties: { nombre, poblacion } });
    montar({ ...con(z), "/api/capas/comunidades": { features: [comunidad("La Piña", 31, -87.5025, 13.9736), comunidad("La Piña", 129, -87.5192, 13.9714)] } }, "/red/zona");
    expect(await screen.findByText("Comunidades en el alcance")).toBeTruthy();
    expect(aviso.mock.calls.filter(([m]) => String(m).includes("same key"))).toEqual([]);
    aviso.mockRestore();
  });

  it("si la API falla lo dice", async () => {
    montar({ ...con(), "/api/zona": { falla: "sin conexión con la base" } }, "/red/zona");
    expect(await screen.findByText(/No se pudo cargar el análisis de la zona: sin conexión con la base/)).toBeTruthy();
  });
});
