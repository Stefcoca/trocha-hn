import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { cambiar, deshabilitado, esperar, obtener, pulsar, rol } from "../../pruebas/calcite";
import { montar, panorama, porDefecto } from "../../pruebas/montar";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const escribir = (rotulo: RegExp, valor: string, tipo: "textbox" | "spinbutton" | "combobox" = "textbox") => cambiar(obtener(tipo, rotulo), valor);

describe("Evidencia: la sección", () => {
  it("resume los videos y deja acciones según su estado: solo con fotogramas se puede revisar", async () => {
    montar(porDefecto(), "/proyecto/P-001/evidencia");
    const tabla = await esperar("table", "Videos registrados");
    const v1 = obtener("row", /V-001/, tabla);
    const v2 = obtener("row", /V-002/, tabla);
    expect(obtener("link", "Revisar", v1).getAttribute("href")).toBe("/proyecto/P-001/evidencia/V-001/revisar");
    expect(obtener("link", "Volver a extraer", v1)).toBeTruthy();
    expect(obtener("link", "Extraer fotogramas", v2).getAttribute("href")).toBe("/proyecto/P-001/evidencia/V-002/extraer");
    expect(rol("link", "Revisar", v2)).toBeNull();
    expect(obtener("link", "Registrar video").getAttribute("href")).toBe("/proyecto/P-001/evidencia/registrar");
  });

  it("dice que no hay modelo de visión y que los videos no están difuminados", async () => {
    montar(porDefecto(), "/proyecto/P-001/evidencia");
    expect(await screen.findByText(/No hay un modelo de visión entrenado/)).toBeTruthy();
    expect(screen.getByText(/sin difuminar/)).toBeTruthy();
  });

  it("un video de otra persona sin consentimiento lo dice a la vista", async () => {
    montar(porDefecto(), "/proyecto/P-001/evidencia");
    expect(await screen.findByText(/Un vecino · de otra persona · consentimiento NO registrado/)).toBeTruthy();
    expect(screen.getByText("Ana · propio")).toBeTruthy();
  });

  it("sin videos explica cómo empezar y no deja una tabla vacía", async () => {
    const vacio = { ...panorama().evidencia, videos: [], n_videos: 0, fotogramas: 0, alerta_privacidad: null };
    montar({ ...porDefecto(), "/api/proyectos/P-001/dashboard": panorama({ evidencia: vacio }) }, "/proyecto/P-001/evidencia");
    expect(await screen.findByText(/Todavía no hay videos/)).toBeTruthy();
    expect(rol("table", "Videos registrados")).toBeNull();
  });
});

describe("Evidencia: registrar un video", () => {
  it("registra con lo escrito, recuerda a quien graba y sigue a extraer los fotogramas", async () => {
    const { llamadas } = montar(porDefecto(), "/proyecto/P-001/evidencia/registrar");
    await screen.findByRole("heading", { level: 1, name: "Registrar video de P-001" });
    escribir(/Ruta del video/, "C:\\Videos\\recorrido.mp4");
    escribir(/Ruta de la traza GPS/, "C:\\Videos\\recorrido.gpx");
    escribir(/Grabado por/, "Ana");
    const boton = obtener("button", "Registrar video");
    await waitFor(() => expect(deshabilitado(boton)).toBe(false));
    fireEvent.click(boton);
    expect(await screen.findByRole("heading", { level: 1, name: "Extraer fotogramas de V-009" })).toBeTruthy();
    const envio = llamadas.find((l) => l.clave === "POST /api/proyectos/P-001/videos");
    expect(envio?.cuerpo).toMatchObject({ ruta_video: "C:\\Videos\\recorrido.mp4", ruta_traza: "C:\\Videos\\recorrido.gpx", grabado_por: "Ana", origen: "propio", condiciones: null });
    expect(localStorage.getItem("inspector")).toBe("Ana");
  });

  it("muestra los errores del servidor sobre las rutas y no deja registrar", async () => {
    const respuestas = { ...porDefecto(), "POST /api/proyectos/P-001/videos/validar": { errores: ["No se encuentra el video «C:\\x.mp4»."], avisos: [], traza: null } };
    montar(respuestas, "/proyecto/P-001/evidencia/registrar");
    await screen.findByRole("heading", { level: 1, name: "Registrar video de P-001" });
    escribir(/Ruta del video/, "C:\\x.mp4");
    expect(await screen.findByText(/No se encuentra el video/)).toBeTruthy();
    expect(deshabilitado(obtener("button", "Registrar video"))).toBe(true);
  });

  it("al leer la traza dice cuántos puntos y cuántos metros tiene", async () => {
    const respuestas = { ...porDefecto(), "POST /api/proyectos/P-001/videos/validar": { errores: [], avisos: [], traza: { puntos: 300, longitud_m: 2500, duracion_s: 600 } } };
    montar(respuestas, "/proyecto/P-001/evidencia/registrar");
    expect(await screen.findByText("Traza leída: 300 puntos, 2,500 m, 600 s.")).toBeTruthy();
  });

  it("una traza sin hora se lee y lo dice, sin inventar una duración", async () => {
    const respuestas = {
      ...porDefecto(),
      "POST /api/proyectos/P-001/videos/validar": { errores: [], avisos: ["La traza no trae hora en sus puntos. Se SUPONE velocidad constante."], traza: { puntos: 40, longitud_m: 900, duracion_s: null, sin_hora: true } },
    };
    montar(respuestas, "/proyecto/P-001/evidencia/registrar");
    expect(await screen.findByText("Traza leída: 40 puntos, 900 m (sin hora).")).toBeTruthy();
    expect(screen.getByText(/Se SUPONE velocidad constante/)).toBeTruthy();
  });

  it("dice qué formatos de traza se aceptan", async () => {
    montar(porDefecto(), "/proyecto/P-001/evidencia/registrar");
    expect(await screen.findByText(/GPX, SRT, KML o KMZ \(Google Earth\), TCX \(Garmin\), GeoJSON o CSV/)).toBeTruthy();
  });

  it("el consentimiento solo se pide si el video es de otra persona", async () => {
    montar(porDefecto(), "/proyecto/P-001/evidencia/registrar");
    await screen.findByRole("heading", { level: 1, name: "Registrar video de P-001" });
    expect(rol("checkbox", /consentimiento/)).toBeNull();
    escribir(/Origen del video/, "otra_persona", "combobox");
    expect(await esperar("checkbox", /Tengo el consentimiento/)).toBeTruthy();
  });

  it("avisa que el video no está difuminado antes de registrarlo", async () => {
    montar(porDefecto(), "/proyecto/P-001/evidencia/registrar");
    expect(await screen.findByText(/entra sin difuminar/)).toBeTruthy();
  });
});

describe("Evidencia: extraer fotogramas", () => {
  it("envía la distancia y el desfase y ofrece revisar lo extraído", async () => {
    const { llamadas } = montar(porDefecto(), "/proyecto/P-001/evidencia/V-001/extraer");
    await screen.findByRole("heading", { level: 1, name: "Extraer fotogramas de V-001" });
    escribir(/Un fotograma cada/, "5", "spinbutton");
    pulsar(obtener("button", "Extraer fotogramas"));
    expect(await screen.findByText("12 fotogramas extraídos (2 sin tramo).")).toBeTruthy();
    expect(screen.getByText("El GPS perdió señal entre los 40 y los 60 m.")).toBeTruthy();
    expect(obtener("link", "Revisar fotogramas").getAttribute("href")).toBe("/proyecto/P-001/evidencia/V-001/revisar");
    expect(llamadas[0].cuerpo).toEqual({ desfase_s: 0, cada_m: 5 });
  });

  it("sin distancia escrita no envía ninguna: el servidor usa su valor de trabajo", async () => {
    const { llamadas } = montar(porDefecto(), "/proyecto/P-001/evidencia/V-001/extraer");
    await screen.findByRole("heading", { level: 1, name: "Extraer fotogramas de V-001" });
    pulsar(obtener("button", "Extraer fotogramas"));
    await screen.findByText(/fotogramas extraídos/);
    expect(llamadas[0].cuerpo).toEqual({ desfase_s: 0 });
  });

  it("si falla lo dice", async () => {
    const respuestas = { ...porDefecto(), "POST /api/proyectos/P-001/videos/V-001/fotogramas": { falla: "ffmpeg no está instalado" } };
    montar(respuestas, "/proyecto/P-001/evidencia/V-001/extraer");
    await screen.findByRole("heading", { level: 1, name: "Extraer fotogramas de V-001" });
    pulsar(obtener("button", "Extraer fotogramas"));
    expect(await screen.findByText(/No se pudieron extraer los fotogramas: ffmpeg no está instalado/)).toBeTruthy();
  });
});

describe("Evidencia: revisar fotogramas", () => {
  const abrirRevisor = () => montar(porDefecto(), "/proyecto/P-001/evidencia/V-001/revisar");

  it("empieza en el primer fotograma sin revisar y dice cuántos van", async () => {
    abrirRevisor();
    expect(await screen.findByText("Fotograma 1 de 3 · revisados 1 (1 con daño). Usa ← → para moverte.")).toBeTruthy();
    expect(screen.getByRole("img", { name: "Fotograma F-001, a 0 m del inicio del recorrido" })).toBeTruthy();
  });

  it("guarda lo marcado con su severidad y quién revisa, y recuerda al inspector", async () => {
    const { llamadas } = abrirRevisor();
    pulsar(await esperar("checkbox", "Bache"));
    expect(await esperar("combobox", /Severidad de bache/)).toBeTruthy();
    escribir(/Inspector/, "Luis");
    pulsar(obtener("button", "Guardar y seguir"));
    expect(await screen.findByText("Ya revisaste todos los fotogramas de este video.")).toBeTruthy();
    expect(llamadas[0]).toEqual({ clave: "PUT /api/proyectos/P-001/fotogramas/F-001/marca", cuerpo: { danos: [{ tipo: "bache", severidad: "media" }], inspector: "Luis", nota: "" } });
    expect(localStorage.getItem("inspector")).toBe("Luis");
  });

  it("guardar sin marcar nada es «revisado, sin daño»", async () => {
    const { llamadas } = abrirRevisor();
    await esperar("checkbox", "Bache");
    escribir(/Inspector/, "Luis");
    pulsar(obtener("button", "Guardar y seguir"));
    await waitFor(() => expect(llamadas.length).toBe(1));
    expect((llamadas[0].cuerpo as { danos: unknown[] }).danos).toEqual([]);
  });

  it("no guarda sin saber quién revisa", async () => {
    const { llamadas } = abrirRevisor();
    await esperar("checkbox", "Bache");
    localStorage.removeItem("inspector");
    escribir(/Inspector/, "");
    pulsar(obtener("button", "Guardar y seguir"));
    expect(await screen.findByText("Indica quién revisa el fotograma.")).toBeTruthy();
    expect(llamadas.length).toBe(0);
  });

  it("un fotograma ya revisado muestra quién y cuándo, y permite quitar la revisión", async () => {
    const { llamadas } = abrirRevisor();
    await esperar("checkbox", "Bache");
    pulsar(obtener("button", "Siguiente →"));
    expect(await screen.findByText("Revisado por Ana el 2026-11-21")).toBeTruthy();
    pulsar(obtener("button", "Quitar revisión"));
    await waitFor(() => expect(llamadas.some((l) => l.clave === "DELETE /api/proyectos/P-001/fotogramas/F-002/marca")).toBe(true));
    await waitFor(() => expect(screen.queryByText(/Revisado por Ana/)).toBeNull());
  });

  it("un fotograma sin tramo se puede ver pero no se le asigna daño", async () => {
    abrirRevisor();
    await esperar("checkbox", "Bache");
    pulsar(obtener("button", "Siguiente →"));
    pulsar(obtener("button", "Siguiente →"));
    expect(await screen.findByText(/no se le asigna daño/)).toBeTruthy();
    expect(rol("checkbox", "Bache")).toBeNull();
    expect(deshabilitado(obtener("button", "Siguiente →"))).toBe(true);
  });

  it("las flechas del teclado recorren los fotogramas", async () => {
    abrirRevisor();
    await screen.findByText(/Fotograma 1 de 3/);
    fireEvent.keyDown(window, { key: "ArrowRight" });
    expect(await screen.findByText(/Fotograma 2 de 3/)).toBeTruthy();
    fireEvent.keyDown(window, { key: "ArrowLeft" });
    expect(await screen.findByText(/Fotograma 1 de 3/)).toBeTruthy();
  });

  it("explica cómo distinguir cada daño sin ocupar la pantalla", async () => {
    abrirRevisor();
    await esperar("checkbox", "Bache");
    expect(screen.queryByText("Hueco en la superficie.")).toBeNull();
    pulsar(obtener("button", "Bache"));
    expect(await screen.findByText("Hueco en la superficie.")).toBeTruthy();
  });

  it("aclara que la extensión del daño es un proxy, no metros medidos", async () => {
    abrirRevisor();
    expect(await screen.findByText(/es un proxy, no metros medidos/)).toBeTruthy();
  });

  it("un video sin fotogramas lo dice", async () => {
    montar({ ...porDefecto(), "/api/proyectos/P-001/videos/V-001/fotogramas": [] }, "/proyecto/P-001/evidencia/V-001/revisar");
    expect(await screen.findByText("Este video aún no tiene fotogramas: extráelos primero.")).toBeTruthy();
  });
});
