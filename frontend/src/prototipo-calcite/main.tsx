// PROTOTIPO (rama prototipo/calcite-mapa): la pantalla del mapa con el sistema de diseño Calcite de Esri, para compararla con la actual (Fluent).
// No es parte de la app: vive en su propia página (calcite.html), usa los mismos datos reales de la API y no toca nada de src/ui ni de las pantallas.
import "@esri/calcite-components/components/calcite-action";
import "@esri/calcite-components/components/calcite-action-bar";
import "@esri/calcite-components/components/calcite-action-group";
import "@esri/calcite-components/components/calcite-block";
import "@esri/calcite-components/components/calcite-chip";
import "@esri/calcite-components/components/calcite-list";
import "@esri/calcite-components/components/calcite-list-item";
import "@esri/calcite-components/components/calcite-navigation";
import "@esri/calcite-components/components/calcite-navigation-logo";
import "@esri/calcite-components/components/calcite-notice";
import "@esri/calcite-components/components/calcite-panel";
import "@esri/calcite-components/components/calcite-segmented-control";
import "@esri/calcite-components/components/calcite-segmented-control-item";
import "@esri/calcite-components/components/calcite-shell";
import "@esri/calcite-components/components/calcite-shell-panel";
import "@esri/calcite-components/components/calcite-switch";
import { setAssetPath } from "@esri/calcite-components";
import "@esri/calcite-components/main.css";
import "leaflet/dist/leaflet.css";
import L from "leaflet";
import { createElement, useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { MAPA_BASE } from "../ui/MapView";
import { COLOR_AGUA, COLOR_AMBIENTAL, RAMPA } from "../ui/serie";

setAssetPath(new URL("./calcite/", window.location.href).href); // íconos y textos de Calcite servidos desde aquí: la app funciona sin internet

type Modo = "prioridad" | "riesgo" | "ambiental";
interface Tramo {
  geometry: { coordinates: [number, number][] };
  properties: Record<string, string | number | null>;
}
interface Punto {
  geometry: { type: string; coordinates: [number, number] };
  properties: Record<string, string | number | null>;
}

// Las capas de contexto: un color y una forma fija por capa, como en la app actual.
const CAPAS = [
  { id: "comunidades", nombre: "Comunidades", color: "#7a4fb5", grupo: "Población y servicios", activa: true },
  { id: "escuelas", nombre: "Escuelas", color: "#038387", grupo: "Población y servicios", activa: true },
  { id: "otros_lugares", nombre: "Otros lugares (Overture, sin verificar)", color: "#5b5fc7", grupo: "Población y servicios", activa: false },
  { id: "cauces", nombre: "Ríos (gruesos) y quebradas (finas)", color: COLOR_AGUA.claro, grupo: "Riesgos y agua", activa: true },
] as const;

const color = (modo: Modo, p: Tramo["properties"]): string => {
  if (modo === "ambiental") return COLOR_AMBIENTAL[String(p.nivel_ambiental)] ?? "#9aa0a6";
  const v = Number(modo === "prioridad" ? p.prioridad : p.riesgo_climatico);
  return RAMPA[Math.max(0, Math.min(RAMPA.length - 1, Math.floor((v / 100) * RAMPA.length)))];
};

/** Escucha un evento de un componente de Calcite (React 18 no conecta los eventos personalizados por sí solo). */
function useEvento(ref: React.RefObject<HTMLElement | null>, evento: string, accion: (e: Event) => void) {
  useEffect(() => {
    const el = ref.current;
    el?.addEventListener(evento, accion);
    return () => el?.removeEventListener(evento, accion);
  });
}

function Interruptor({ activo, alCambiar }: { activo: boolean; alCambiar: (v: boolean) => void }) {
  const ref = useRef<HTMLElement>(null);
  useEvento(ref, "calciteSwitchChange", (e) => alCambiar((e.target as HTMLInputElement).checked));
  return createElement("calcite-switch", { ref, slot: "content-end", ...(activo ? { checked: "" } : {}) });
}

function Modos({ modo, alCambiar }: { modo: Modo; alCambiar: (m: Modo) => void }) {
  const ref = useRef<HTMLElement>(null);
  useEvento(ref, "calciteSegmentedControlChange", (e) => alCambiar((e.target as HTMLInputElement).value as Modo));
  return createElement(
    "calcite-segmented-control",
    { ref, scale: "s", width: "full" },
    ...(["prioridad", "riesgo", "ambiental"] as Modo[]).map((m) =>
      createElement("calcite-segmented-control-item", { key: m, value: m, ...(m === modo ? { checked: "" } : {}) }, { prioridad: "Prioridad", riesgo: "Riesgo", ambiental: "Ambiental" }[m]),
    ),
  );
}

function App() {
  const [modo, setModo] = useState<Modo>("prioridad");
  const [encendidas, setEncendidas] = useState<Record<string, boolean>>(Object.fromEntries(CAPAS.map((c) => [c.id, c.activa])));
  const [tramos, setTramos] = useState<Tramo[]>([]);
  const [elegido, setElegido] = useState<Tramo | null>(null);
  const [oscuro, setOscuro] = useState(false);
  const [panelIzq, setPanelIzq] = useState(true);
  const mapaRef = useRef<HTMLDivElement>(null);
  const mapa = useRef<L.Map | null>(null);
  const capaTramos = useRef<L.LayerGroup>(L.layerGroup());
  const capasContexto = useRef<Record<string, L.LayerGroup>>({});

  useEffect(() => {
    fetch("/api/tramos").then((r) => r.json()).then((d) => setTramos(d.features));
  }, []);
  useEffect(() => {
    // Calcite 5 cambia de modo con la propiedad CSS `color-scheme` (no con clases): en :root controla toda la pantalla.
    document.documentElement.style.colorScheme = oscuro ? "dark" : "light";
  }, [oscuro]);

  // El mapa ocupa todo el lienzo; los controles de Leaflet van abajo a la derecha (zonificación de Calcite).
  useEffect(() => {
    if (!mapaRef.current || mapa.current) return;
    const m = L.map(mapaRef.current, { zoomControl: false, zoomSnap: 0.25, attributionControl: false }).setView([14.07, -87.47], 11);
    L.tileLayer(MAPA_BASE, { maxZoom: 19 }).addTo(m);
    L.control.zoom({ position: "bottomright" }).addTo(m);
    L.control.scale({ position: "bottomleft", imperial: false }).addTo(m);
    capaTramos.current.addTo(m);
    mapa.current = m;
  }, []);

  const limites = useMemo(() => (tramos.length ? L.latLngBounds(tramos.flatMap((t) => t.geometry.coordinates.map(([lon, lat]) => [lat, lon] as [number, number]))) : null), [tramos]);
  useEffect(() => {
    if (limites && mapa.current) mapa.current.fitBounds(limites, { padding: [40, 40] });
  }, [limites]);

  useEffect(() => {
    capaTramos.current.clearLayers();
    tramos.forEach((t) => {
      const linea = L.polyline(t.geometry.coordinates.map(([lon, lat]) => [lat, lon] as [number, number]), { color: color(modo, t.properties), weight: elegido === t ? 8 : 5, opacity: 0.95 });
      linea.on("click", () => setElegido(t));
      linea.addTo(capaTramos.current);
    });
  }, [tramos, modo, elegido]);

  useEffect(() => {
    CAPAS.forEach((c) => {
      const grupo = (capasContexto.current[c.id] ??= L.layerGroup());
      if (!encendidas[c.id]) return void mapa.current?.removeLayer(grupo);
      if (grupo.getLayers().length === 0)
        fetch(`/api/capas/${c.id}`).then((r) => r.json()).then((d: { features: Punto[] }) => {
          d.features.forEach((f) => {
            const nombre = String(f.properties.nombre ?? c.nombre);
            if (f.geometry.type === "Point") L.circleMarker([f.geometry.coordinates[1], f.geometry.coordinates[0]], { radius: 6, color: "#fff", weight: 1.5, fillColor: c.color, fillOpacity: 0.95 }).bindTooltip(nombre).addTo(grupo);
            else L.geoJSON(f as never, { style: { color: c.color, weight: Number(f.properties.orden) === 1 ? 3.5 : 1.5 } }).bindTooltip(nombre).addTo(grupo);
          });
          if (encendidas[c.id]) grupo.addTo(mapa.current!);
        });
      else grupo.addTo(mapa.current!);
    });
  }, [encendidas]);

  useEffect(() => void setTimeout(() => mapa.current?.invalidateSize(), 250), [panelIzq, elegido]);

  const grupos = [...new Set(CAPAS.map((c) => c.grupo))];
  const leyenda = modo === "ambiental" ? Object.entries(COLOR_AMBIENTAL) : [["baja", RAMPA[0]], ["alta", RAMPA[RAMPA.length - 1]]];
  const p = elegido?.properties;

  return createElement(
    "calcite-shell",
    { style: { height: "100vh" }, "content-behind": "" },     // el mapa va detrás y los paneles flotan encima, como en los tutoriales de Esri
    createElement("calcite-navigation", { slot: "header" }, createElement("calcite-navigation-logo", { slot: "logo", heading: "Activos viales", description: "Red general · Lepaterique · prototipo con Calcite" })),

    createElement(
      "calcite-shell-panel",
      { slot: "panel-start", position: "start", ...(panelIzq ? {} : { collapsed: "" }), "display-mode": "float-content", resizable: "" },
      createElement(
        "calcite-action-bar",
        { slot: "action-bar" },
        createElement("calcite-action", { text: "Capas", icon: "layers", active: "", onClick: () => setPanelIzq(!panelIzq) }),
        createElement("calcite-action", { text: oscuro ? "Tema claro" : "Tema oscuro", icon: oscuro ? "brightness" : "moon", slot: "actions-end", onClick: () => setOscuro(!oscuro) }),
      ),
      createElement(
        "calcite-panel",
        { heading: "Mapa de la red", description: `${tramos.length} tramos` },
        createElement("calcite-block", { heading: "Colorear los tramos por", expanded: "", collapsible: "" }, createElement(Modos, { modo, alCambiar: setModo }),
          createElement("div", { style: { display: "flex", gap: 12, marginTop: 10, flexWrap: "wrap" } }, ...leyenda.map(([n, c]) => createElement("span", { key: n, style: { display: "inline-flex", alignItems: "center", gap: 6, fontSize: 12 } }, createElement("span", { style: { width: 14, height: 4, background: c, display: "inline-block", borderRadius: 2 } }), n))),
        ),
        ...grupos.map((g) =>
          createElement("calcite-block", { key: g, heading: g, expanded: "", collapsible: "" },
            createElement("calcite-list", { "selection-mode": "none" },
              ...CAPAS.filter((c) => c.grupo === g).map((c) =>
                createElement("calcite-list-item", { key: c.id, label: c.nombre, description: c.id === "otros_lugares" ? "sin verificar" : undefined },
                  createElement("span", { slot: "content-start", style: { width: 12, height: 12, borderRadius: c.id === "cauces" ? 2 : 6, background: c.color, display: "inline-block" } }),
                  createElement(Interruptor, { activo: encendidas[c.id], alCambiar: (v) => setEncendidas((e) => ({ ...e, [c.id]: v })) }),
                ),
              ),
            ),
          ),
        ),
      ),
    ),

    // El lienzo: el mapa ocupa todo el espacio que dejan los paneles.
    createElement("div", { ref: mapaRef, style: { width: "100%", height: "100%" } }),

    elegido && p
      ? createElement(
          "calcite-shell-panel",
          { slot: "panel-end", position: "end", "display-mode": "float" },
          createElement(
            "calcite-panel",
            { heading: String(p.tramo_id), description: String(p.nombre), closable: "", ref: (el: HTMLElement | null) => el?.addEventListener("calcitePanelClose", () => setElegido(null)) },
            createElement("calcite-block", { heading: "Datos del tramo", expanded: "" },
              ...[
                ["Superficie", String(p.superficie).replace("_", " ")],
                ["Jerarquía", String(p.jerarquia)],
                ["Longitud", `${Number(p.longitud_m).toFixed(0)} m`],
                ["Condición", p.indice_condicion === null ? "sin inspección" : String(p.indice_condicion)],
                ["Prioridad", `${Number(p.prioridad).toFixed(1)} (puesto ${p.posicion})`],
                ["Riesgo climático", String(p.riesgo_climatico)],
                ["Tamizaje ambiental", String(p.nivel_ambiental)],
              ].map(([k, v]) => createElement("div", { key: k, style: { display: "flex", justifyContent: "space-between", padding: "4px 0", fontSize: 13 } }, createElement("span", { style: { color: "var(--calcite-color-text-3)" } }, k), createElement("strong", null, v))),
            ),
            createElement("calcite-notice", { open: "", kind: "warning", scale: "s", style: { margin: 12 } }, createElement("div", { slot: "message" }, "Estimación del sistema con supuestos sin validar; no sustituye al ingeniero responsable.")),
          ),
        )
      : null,
  );
}

createRoot(document.getElementById("raiz")!).render(createElement(App));
