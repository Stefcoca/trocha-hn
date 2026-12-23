import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { cambiar, deshabilitado, esperar, obtener, pulsar } from "../../pruebas/calcite";
import { montar, panorama, porDefecto, punto, puntos } from "../../pruebas/montar";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const escribir = (rotulo: RegExp, valor: string, tipo: "textbox" | "spinbutton" | "combobox" = "textbox") => cambiar(obtener(tipo, rotulo), valor);

const conPuntoCompleto = () => ({
  ...porDefecto(),
  "/api/proyectos": puntos([punto("P-001", { descripcion: "Camino de prueba", ficha: { lat: 14.2, lon: -87.9, responsable: "Ana", origen_datos: "propio", observaciones: null } })]),
  "/api/proyectos/P-007/dashboard": panorama({ proyecto: { ...panorama().proyecto, id: "P-007" } }),
});

describe("Formulario de la ficha: crear", () => {
  it("Puntos de estudio ofrece crear uno; el formulario no pide ni presupuesto ni tratamiento", async () => {
    montar();
    expect((await esperar("link", "Nuevo punto de estudio")).getAttribute("href")).toBe("/nuevo");
    cleanup();
    montar(porDefecto(), "/nuevo");
    expect(await screen.findByRole("heading", { level: 1, name: "Nuevo punto de estudio" })).toBeTruthy();
    expect(screen.queryByText(/presupuesto/i)).toBeNull();
    expect(screen.queryByText(/tratamiento/i)).toBeNull();
  });

  it("crea el punto con lo escrito y lo lleva a su ficha", async () => {
    const { llamadas } = montar(conPuntoCompleto(), "/nuevo");
    await screen.findByRole("heading", { level: 1, name: "Nuevo punto de estudio" });
    escribir(/Nombre/, "Camino Las Flores");
    escribir(/Carretera/, "RM05", "combobox");
    escribir(/Km inicial/, "0", "spinbutton");
    escribir(/Km final/, "2.5", "spinbutton");
    const boton = obtener("button", "Crear punto de estudio");
    await waitFor(() => expect(deshabilitado(boton)).toBe(false));
    fireEvent.click(boton);
    expect(await screen.findByRole("heading", { level: 1, name: "P-007 · Camino de P-001" })).toBeTruthy();
    const envio = llamadas.find((l) => l.clave === "POST /api/proyectos");
    expect(envio?.cuerpo).toMatchObject({ nombre: "Camino Las Flores", carretera_id: "RM05", km_ini: "0", km_fin: "2.5", origen_datos: "propio" });
    expect(Object.keys(envio?.cuerpo as object)).not.toContain("presupuesto");
  });

  it("muestra los errores del servidor mientras se escribe y no deja guardar", async () => {
    const respuestas = { ...porDefecto(), "POST /api/proyectos/validar": { ok: false, errores: ["El km inicial debe ser menor que el km final."], avisos: [] } };
    montar(respuestas, "/nuevo");
    await screen.findByRole("heading", { level: 1, name: "Nuevo punto de estudio" });
    escribir(/Nombre/, "Camino X");
    expect(await screen.findByText("El km inicial debe ser menor que el km final.")).toBeTruthy();
    expect(deshabilitado(obtener("button", "Crear punto de estudio"))).toBe(true);
  });

  it("muestra los avisos, que no impiden guardar", async () => {
    const respuestas = { ...porDefecto(), "POST /api/proyectos/validar": { ok: true, errores: [], avisos: ["El rango se traslapa con el proyecto P-002."] } };
    montar(respuestas, "/nuevo");
    expect(await screen.findByText("El rango se traslapa con el proyecto P-002.")).toBeTruthy();
    escribir(/Nombre/, "Camino X");
    await waitFor(() => expect(deshabilitado(obtener("button", "Crear punto de estudio"))).toBe(false));
  });

  it("si el servidor rechaza el guardado lo dice y deja corregir", async () => {
    const respuestas = { ...porDefecto(), "POST /api/proyectos": { falla: "Ya existe el proyecto P-002" } };
    montar(respuestas, "/nuevo");
    await screen.findByRole("heading", { level: 1, name: "Nuevo punto de estudio" });
    escribir(/Nombre/, "Camino X");
    pulsar(await esperar("button", "Crear punto de estudio"));
    expect(await screen.findByText(/No se pudo guardar: Ya existe el proyecto P-002/)).toBeTruthy();
    expect(deshabilitado(obtener("button", "Crear punto de estudio"))).toBe(false);
  });

  it("al escribir una coordenada dice en qué municipio cae y propone la carretera y el rango", async () => {
    const respuestas = {
      ...porDefecto(),
      "/api/ubicar?lat=14.2&lon=-87.9": {
        dentro_de_honduras: true,
        municipio: { municipio: "Municipio Demo", codigo: "9919", departamento: "Depto Demo" },
        tramo_cercano: { carretera_id: "RM05", km_ini: 0, km_fin: 0.5, distancia_m: 120 },
        propuesta: { carretera_id: "RM05", km_ini: 0, km_fin: 0.5 },
        aviso: null,
      },
    };
    montar(respuestas, "/nuevo");
    await screen.findByRole("heading", { level: 1, name: "Nuevo punto de estudio" });
    escribir(/Latitud/, "14.2", "spinbutton");
    escribir(/Longitud/, "-87.9", "spinbutton");
    expect(await screen.findByText(/Municipio Demo \(9919\) · Depto Demo/)).toBeTruthy();
    await waitFor(() => expect((obtener("combobox", /Carretera/) as HTMLSelectElement).value).toBe("RM05"));
  });
});

describe("Formulario de la ficha: editar", () => {
  it("abre con los datos del punto y guarda sin tocar presupuesto ni tratamiento", async () => {
    const { llamadas } = montar(conPuntoCompleto(), "/proyecto/P-001/editar");
    expect(await screen.findByRole("heading", { level: 1, name: "Editar ficha de P-001" })).toBeTruthy();
    expect((obtener("textbox", /Nombre/) as HTMLInputElement).value).toBe("Camino de P-001");
    expect((obtener("textbox", /Responsable/) as HTMLInputElement).value).toBe("Ana");
    escribir(/Responsable/, "Beatriz");
    pulsar(obtener("button", "Guardar cambios"));
    expect(await screen.findByRole("heading", { level: 1, name: "P-001 · Camino de P-001" })).toBeTruthy();
    const envio = llamadas.find((l) => l.clave === "PUT /api/proyectos/P-001/ficha");
    expect(envio?.cuerpo).toMatchObject({ id: "P-001", responsable: "Beatriz", nombre: "Camino de P-001" });
    expect(Object.keys(envio?.cuerpo as object)).not.toContain("presupuesto");
    expect(Object.keys(envio?.cuerpo as object)).not.toContain("tratamiento");
  });

  it("un punto que no existe lo dice", async () => {
    montar(conPuntoCompleto(), "/proyecto/P-404/editar");
    expect(await screen.findByText(/No se pudo preparar el formulario: P-404/)).toBeTruthy();
  });
});
