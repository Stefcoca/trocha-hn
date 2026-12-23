import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { cambiar, esperar, obtener, pulsar, rol } from "../../pruebas/calcite";
import { montar, panorama, porDefecto, vistaDeEjemplo } from "../../pruebas/montar";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const abrir = (respuestas = porDefecto()) => montar(respuestas, "/proyecto/P-001/vista");
const TABLA_T1 = "Datos del tramo T1";

describe("Vista del camino", () => {
  it("se presenta como una simulación para decidir, no como plan de obra ni seguimiento", async () => {
    abrir();
    expect(await screen.findByText(/Es una simulación para decidir: no es un plan de obra ni un seguimiento/)).toBeTruthy();
    expect(screen.getByRole("group", { name: "Mapa del camino con comparación entre hoy y el escenario con obra" })).toBeTruthy();
  });

  it("el presupuesto se rotula como un supuesto del escenario y no como el de este punto de estudio", async () => {
    abrir();
    expect(await screen.findByText(/Es un supuesto: define qué obras entran en el escenario. No es el presupuesto de este punto de estudio/)).toBeTruthy();
    expect(screen.getByText("Presupuesto de la red (supuesto)")).toBeTruthy();
  });

  it("resume cuántas obras entran y cómo cambian los kilómetros en mal estado", async () => {
    abrir();
    expect((await screen.findByText("Tramos con obra en el escenario")).previousElementSibling?.textContent).toBe("1 de 2");
    expect(screen.getByText("Km en estado malo o muy malo").previousElementSibling?.textContent).toBe("0.5 → 0.0 km");
    expect(screen.getByText("Costo de esas obras en este punto").previousElementSibling?.textContent).toBe("L 580,000 de L 5.90 M recomendado");
  });

  it("cambiar el presupuesto pide de nuevo la vista con ese valor, sin vaciar la pantalla mientras llega", async () => {
    const respuestas = { ...porDefecto(), "/api/proyectos/P-001/vista?presupuesto=1000000": vistaDeEjemplo({ presupuesto: { valor: 1_000_000, por_defecto: 25_000_000, saldo: 0 } }) };
    const { peticiones } = abrir(respuestas);
    const campo = await esperar("spinbutton", /Presupuesto de la red para el escenario/);
    cambiar(campo, "1000000");
    expect(screen.getByText("Tramos con obra en el escenario")).toBeTruthy();
    await waitFor(() => expect(peticiones).toContain("/api/proyectos/P-001/vista?presupuesto=1000000"));
    expect(await screen.findByText("Saldo del escenario")).toBeTruthy();
  });

  it("cambiar el escenario climático pide la vista de ese escenario", async () => {
    const respuestas = { ...porDefecto(), "/api/proyectos/P-001/vista?escenario=ssp585_2050": vistaDeEjemplo({ escenario: "ssp585_2050" }) };
    const { peticiones } = abrir(respuestas);
    cambiar(await esperar("combobox", "Escenario climático"), "ssp585_2050");
    await waitFor(() => expect(peticiones).toContain("/api/proyectos/P-001/vista?escenario=ssp585_2050"));
  });

  it("el tramo con obra se abre primero y muestra su estado de hoy y el del escenario, con lo supuesto a la vista", async () => {
    abrir();
    const tabla = await esperar("table", TABLA_T1);
    expect(within(tabla).getByText("44 de 100 · Malo")).toBeTruthy();
    expect(within(tabla).getByText("Regular")).toBeTruthy();
    expect(within(tabla).getByText("categoría supuesta por tipo de obra (sin fuente)")).toBeTruthy();
    expect(within(tabla).getByText("Con obra: alcanza el presupuesto del escenario")).toBeTruthy();
    expect(within(tabla).getByText("puesto 3 del ranking de la red")).toBeTruthy();
  });

  it("elegir otro tramo muestra que no le alcanza y que su estado no cambia; los datos que faltan van en guion", async () => {
    abrir();
    await esperar("table", TABLA_T1);
    pulsar(obtener("tab", "2"));
    const tabla = await esperar("table", "Datos del tramo T2");
    expect(within(tabla).getByText("Obra recomendada, pero no alcanza el presupuesto del escenario")).toBeTruthy();
    expect(within(tabla).getByText("Bueno (sin cambio)")).toBeTruthy();
    expect(within(tabla).getAllByText("—").length).toBeGreaterThanOrEqual(3);
  });

  it("en las capas que la obra no cambia avisa que los dos lados se ven igual", async () => {
    abrir();
    await esperar("table", TABLA_T1);
    expect(screen.queryByText(/los dos lados se ven igual/)).toBeNull();
    pulsar(obtener("tab", "Riesgo climático"));
    expect(await screen.findByText("En esta capa los dos lados se ven igual: el sistema no calcula cómo cambia el riesgo climático con la obra.")).toBeTruthy();
    pulsar(obtener("tab", "Costo de la obra"));
    await waitFor(() => expect(screen.queryByText(/los dos lados se ven igual/)).toBeNull());
  });

  it("explica la escala de las capas numéricas", async () => {
    abrir();
    await esperar("table", TABLA_T1);
    pulsar(obtener("tab", "Población servida"));
    expect(await screen.findByText(/Más oscuro = mayor valor \(menor: 3,357, mayor: 3,357\)/)).toBeTruthy();
  });

  it("el deslizador de comparación se maneja con el teclado y dice su posición", async () => {
    abrir();
    const asa = await esperar("slider", "Comparar hoy y escenario con obra");
    expect(asa.getAttribute("aria-valuenow")).toBe("50");
    fireEvent.keyDown(asa, { key: "ArrowLeft" });
    expect(screen.getByRole("slider").getAttribute("aria-valuenow")).toBe("45");
    fireEvent.keyDown(asa, { key: "ArrowRight" });
    fireEvent.keyDown(asa, { key: "ArrowRight" });
    expect(screen.getByRole("slider").getAttribute("aria-valuenow")).toBe("55");
  });

  it("muestra completos los límites de la vista y de dónde sale cada valor", async () => {
    abrir();
    expect(await screen.findByText(/no un cálculo del efecto de la obra/)).toBeTruthy();
    expect(screen.getByText("El relieve es un DEM de decenas de metros.")).toBeTruthy();
    expect(screen.getByText("supuesto · fuente: sin fuente")).toBeTruthy();
  });

  it("dibuja el perfil con sus tres clases de pendiente", async () => {
    abrir();
    expect(await screen.findByRole("img", { name: "Perfil de elevación del camino, coloreado por pendiente" })).toBeTruthy();
    expect(screen.getByText("Pendiente menor de 10 %")).toBeTruthy();
    expect(screen.getByText("De 10 a 12 %")).toBeTruthy();
    expect(screen.getByText("12 % o más")).toBeTruthy();
  });

  it("sin modelo de elevación explica por qué no hay relieve ni perfil y no los inventa", async () => {
    const respuestas = {
      ...porDefecto(),
      "/api/proyectos/P-001/vista": vistaDeEjemplo({ relieve: null, relieve_motivo: "No hay DEM para el relieve." }),
      "/api/proyectos/P-001/dashboard": panorama({ terreno: { ...panorama().terreno, disponible: false, motivo: "No hay DEM en data/real/dem/.", perfil: null, estadisticas: null } }),
    };
    abrir(respuestas);
    expect(await screen.findByText("No hay DEM para el relieve.")).toBeTruthy();
    expect(rol("checkbox", "Relieve (DEM)")).toBeNull();
    expect(screen.getByText("No hay DEM en data/real/dem/.")).toBeTruthy();
    expect(screen.queryByRole("img", { name: /Perfil de elevación/ })).toBeNull();
  });

  it("si la vista no está disponible dice el motivo", async () => {
    abrir({ ...porDefecto(), "/api/proyectos/P-001/vista": vistaDeEjemplo({ disponible: false, motivo: "El punto de estudio no tiene tramos." }) });
    expect(await screen.findByText("El punto de estudio no tiene tramos.")).toBeTruthy();
  });

  it("si falla la lectura lo dice", async () => {
    abrir({ ...porDefecto(), "/api/proyectos/P-001/vista": { falla: "sin priorización" } });
    expect(await screen.findByText(/No se pudo leer la vista del camino: sin priorización/)).toBeTruthy();
  });
});
