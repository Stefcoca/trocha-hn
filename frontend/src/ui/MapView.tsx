import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { type ReactNode, useEffect, useMemo, useRef } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { AttributionControl, CircleMarker, MapContainer, Marker, Polygon, Polyline, TileLayer, Tooltip, useMap, useMapEvents } from "react-leaflet";
import type { Limites } from "../api/types";
import { useTema } from "./AppTheme";
import { clases } from "./clases";
import { Leyenda } from "./Leyenda";
import { Nota } from "./Nota";
import estilos from "./MapView.module.css";
import { type Forma, Simbolo } from "./Simbolo";

/** Un trazo es una lista de puntos [longitud, latitud], como en GeoJSON. */
type Trazo = [number, number][];

export interface LineaMapa {
  id: string;
  nombre: string;
  /** Rótulo corto que se dibuja sobre la línea (p. ej. P-001), para no depender solo del color. */
  rotulo: string;
  /** Sin color se dibuja en el gris neutro (p. ej. un tramo sin dato). */
  color?: string;
  estado: "normal" | "activo" | "atenuado" | "apagado";
  /** Una línea de contexto (un río): delgada y sin rótulo. */
  fina?: boolean;
  /** Grosor en píxeles de una línea de contexto: un río más grueso que una quebrada. Sin él, el de una línea fina. */
  grosor?: number;
  trazos: Trazo[];
}

export interface PuntoMapa {
  id: string;
  nombre: string;
  /** Líneas de texto bajo el nombre, en el rótulo que sale al pasar el cursor. */
  detalle?: string[];
  lat: number;
  lon: number;
  color: string;
  radio: number;
  /** Símbolo del punto; sin él, un círculo. */
  forma?: Forma;
}

/** Una superficie (municipio, área protegida, zona productiva…): uno o más anillos de puntos [longitud, latitud]. */
export interface PoligonoMapa {
  id: string;
  nombre: string;
  detalle?: string[];
  anillos: Trazo[];
  color: string;
  /** Opacidad del relleno, de 0 a 1; 0 deja solo el borde. */
  relleno: number;
  punteado?: boolean;
  /** Se puede elegir con un clic. */
  elegible?: boolean;
  elegido?: boolean;
}

interface Props {
  /** Qué muestra el mapa, para quien lo lee con lector de pantalla. */
  descripcion: string;
  limites: Limites;
  /** Resto de la red, en gris y sin interacción. */
  fondo: Trazo[];
  lineas: LineaMapa[];
  /** Superficies bajo las líneas y los puntos; se eligen con `onElegir` si son `elegible`. */
  poligonos?: PoligonoMapa[];
  /** Puntos sueltos (comunidades, servicios); se dibujan encima de las líneas y los últimos quedan arriba. */
  puntos?: PuntoMapa[];
  /** Línea a la que se acerca el mapa; sin ella se ve todo el territorio. */
  enfocar: string | null;
  onElegir?: (id: string) => void;
  onResaltar?: (id: string | null) => void;
  /** Si no hay línea elegida, acerca el mapa a todas las líneas en vez de al territorio completo. */
  ajustarALineas?: boolean;
  /** Alto del mapa; por defecto llena el espacio que le da quien lo contiene. */
  altura?: string;
  /** Punto marcado por la persona (p. ej. la ubicación de un punto de estudio). */
  marcador?: { lat: number; lon: number } | null;
  /** Si se pasa, un clic en el mapa llama a esta función con la coordenada tocada. */
  onMapaClic?: (lat: number, lon: number) => void;
  /** Punto [latitud, longitud] al que se acerca el mapa al abrirse, cuando no hay líneas que encuadrar. */
  centro?: [number, number];
  /** Puntos [latitud, longitud] que el mapa deja a la vista al abrirse (y cuando cambian de lugar), cuando no hay líneas que encuadrar: sin ellos se vería todo el país. */
  encuadrar?: [number, number][];
  /** Qué significa cada color de las líneas, cuando el color lleva información. */
  leyenda?: { etiqueta: string; color?: string }[];
  /** Controles que flotan arriba a la derecha del mapa (p. ej. las capas): no ocupan la columna lateral. */
  controles?: ReactNode;
  /** Lo que flota abajo a la izquierda (p. ej. cómo se colorean los tramos y su leyenda). */
  controlesAbajo?: ReactNode;
  pie: string;
}

// El mapa base es opcional: sin internet las líneas se ven igual sobre un fondo liso.
export const MAPA_BASE = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const MOSAICO_VACIO = "data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==";
// Se rotulan las líneas solo si son pocas: con muchas, los rótulos se pisan.
const MAX_ROTULOS = 12;

const GRIS_RED = "#8a8886";
const ESTILO_FONDO = { color: GRIS_RED, weight: 2, opacity: 0.5 };
const CONTORNO_PUNTO = "#ffffff";
const ESTILO_ROTULO = { opacity: 0, fillOpacity: 0 };
const ESTILO_MARCADOR = { color: "#0f6cbd", weight: 3, fillColor: "#0f6cbd", fillOpacity: 0.4 };
const GROSOR = { normal: 6, activo: 10, atenuado: 6, apagado: 6 };
const OPACIDAD = { normal: 1, activo: 1, atenuado: 0.45, apagado: 0.12 };

const aLatLng = (trazo: Trazo): [number, number][] => trazo.map(([lon, lat]) => [lat, lon]);

/** Acerca el mapa a la línea elegida; sin elección, al territorio completo. */
function Encuadre({ limites, lineas, enfocar, ajustarALineas, centro, encuadrar }: Pick<Props, "limites" | "lineas" | "enfocar" | "ajustarALineas" | "centro" | "encuadrar">) {
  const mapa = useMap();
  const lineasActuales = useRef(lineas);
  lineasActuales.current = lineas;
  // Solo se vuelve a encuadrar cuando los puntos cambian de lugar, no cada vez que se redibuja la lista (p. ej. al cambiar de modo).
  const puntosActuales = useRef(encuadrar);
  puntosActuales.current = encuadrar;
  const claveDePuntos = encuadrar?.length ? [Math.min(...encuadrar.map((p) => p[0])), Math.max(...encuadrar.map((p) => p[0])), Math.min(...encuadrar.map((p) => p[1])), Math.max(...encuadrar.map((p) => p[1]))].join(",") : "";
  useEffect(() => {
    const ajustar = () => {
      const linea = lineasActuales.current.find((l) => l.id === enfocar);
      const puntos = (linea ? linea.trazos : ajustarALineas ? lineasActuales.current.flatMap((l) => l.trazos) : []).flatMap(aLatLng);
      const aVer = puntosActuales.current ?? [];      if (puntos.length) mapa.fitBounds(L.latLngBounds(puntos), { padding: [60, 60], maxZoom: 14 });
      else if (aVer.length) mapa.fitBounds(L.latLngBounds(aVer), { padding: [40, 40], maxZoom: 14 });
      else if (centro) mapa.setView(centro, 13);
      else mapa.fitBounds(limites, { padding: [16, 16] });
    };
    ajustar();
    // Dentro de un panel de Calcite el contenedor puede no tener tamaño al montarse (el panel se acomoda después): Leaflet encuadraría con 0 px y el mapa
    // quedaría en el zoom máximo, sin nada a la vista. Cuando el contenedor por fin tiene tamaño se le avisa y se vuelve a encuadrar.
    if (typeof ResizeObserver === "undefined") return;
    let previo = mapa.getSize();
    const observador = new ResizeObserver(() => {
      mapa.invalidateSize({ animate: false });
      const ahora = mapa.getSize();
      if ((previo.x < 50 || previo.y < 50) && ahora.x >= 50 && ahora.y >= 50) ajustar();
      previo = ahora;
    });
    observador.observe(mapa.getContainer());
    return () => observador.disconnect();
  }, [mapa, limites, enfocar, ajustarALineas, centro, claveDePuntos]);
  return null;
}

/** Escala del mapa en metros, abajo a la izquierda: sin ella no se puede juzgar qué largo tiene un tramo. */
function Escala() {
  const mapa = useMap();
  useEffect(() => {
    const control = L.control.scale({ position: "bottomleft", imperial: false });
    control.addTo(mapa);
    return () => {
      control.remove();
    };
  }, [mapa]);
  return null;
}

/**
 * Los trazos de Leaflet (SVG) no tienen rol ni nombre: con el teclado el foco entraba en cientos de elementos mudos y Enter no hacía nada.
 * Se sacan del orden de Tab. Elegir un tramo con el teclado se hace desde la lista (la pantalla que lo permite la ofrece), no desde el dibujo.
 */
function SinFocoEnTrazos() {
  const mapa = useMap();
  useEffect(() => {
    const quitar = (capa: L.Layer) => (capa as L.Path).getElement?.()?.setAttribute("tabindex", "-1");
    mapa.eachLayer(quitar);
    const alAgregar = (e: L.LayerEvent) => quitar(e.layer);
    mapa.on("layeradd", alAgregar);
    return () => {
      mapa.off("layeradd", alAgregar);
    };
  }, [mapa]);
  return null;
}

/** Avisa dónde se tocó el mapa. */
function Clic({ alTocar }: { alTocar: (lat: number, lon: number) => void }) {
  useMapEvents({ click: (e) => alTocar(e.latlng.lat, e.latlng.lng) });
  return null;
}

function Linea({ linea, rotular, onElegir, onResaltar }: { linea: LineaMapa; rotular: boolean } & Pick<Props, "onElegir" | "onResaltar">) {
  const trazos = useRef<L.Polyline[]>([]);
  const posiciones = useMemo(() => linea.trazos.map(aLatLng), [linea.trazos]);
  const opciones = useMemo(
    () => ({ color: linea.color ?? GRIS_RED, weight: linea.fina ? (linea.grosor ?? 2) : GROSOR[linea.estado], opacity: OPACIDAD[linea.estado], lineCap: "butt" as const }),
    [linea.color, linea.estado, linea.fina, linea.grosor],
  );
  const eventos = useMemo(
    () => ({
      // Una línea de contexto (un río) no se elige: no es un tramo y su id no existe en la red.
      click: () => !linea.fina && onElegir?.(linea.id),
      mouseover: () => onResaltar?.(linea.id),
      mouseout: () => onResaltar?.(null),
    }),
    [linea.id, onElegir, onResaltar],
  );
  // La línea activa se dibuja encima de las demás.
  useEffect(() => {
    if (linea.estado === "activo") trazos.current.forEach((t) => t?.bringToFront());
  }, [linea.estado]);

  const medio = linea.trazos[Math.floor(linea.trazos.length / 2)];
  const centro = medio?.[Math.floor(medio.length / 2)];
  return (
    <>
      {posiciones.map((p, i) => (
        <Polyline
          key={i}
          ref={(p) => {
            if (p) trazos.current[i] = p;
          }}
          positions={p}
          pathOptions={opciones}
          eventHandlers={eventos}
        >
          <Tooltip sticky>{linea.nombre}</Tooltip>
        </Polyline>
      ))}
      {rotular && !linea.fina && linea.estado !== "apagado" && centro && (
        <CircleMarker center={[centro[1], centro[0]]} radius={1} interactive={false} pathOptions={ESTILO_ROTULO}>
          <Tooltip permanent direction="top" offset={[0, -6]} opacity={1}>
            {linea.rotulo}
          </Tooltip>
        </CircleMarker>
      )}
    </>
  );
}

/** Punto con un símbolo que no es un círculo (cuadrado, cruz, rombo): un marcador con el dibujo en SVG, sin imágenes externas. */
function PuntoConForma({ punto, forma }: { punto: PuntoMapa; forma: Forma }) {
  const pictograma = forma === "escuela" || forma === "comunidad"; // un pictograma necesita más lado que un punto para leerse
  const lado = Math.max(Math.round(punto.radio * 2 + 2), pictograma ? 20 : 0);
  const icono = useMemo(
    () => L.divIcon({ className: "", iconSize: [lado, lado], iconAnchor: [lado / 2, lado / 2], html: renderToStaticMarkup(<Simbolo forma={forma} color={punto.color} tamano={lado} contorno />) }),
    [forma, punto.color, lado],
  );
  return (
    <Marker position={[punto.lat, punto.lon]} icon={icono} keyboard={false}>
      <Tooltip sticky>
        <strong>{punto.nombre}</strong>
        {punto.detalle?.map((linea) => (
          <div key={linea}>{linea}</div>
        ))}
      </Tooltip>
    </Marker>
  );
}

/** Mapa de Honduras con la red de fondo y líneas elegibles encima (un proyecto, una zona…). Único lugar que usa Leaflet. */
export function MapView({ descripcion, limites, fondo, lineas, puntos, poligonos, enfocar, onElegir, onResaltar, ajustarALineas, marcador, onMapaClic, centro, encuadrar, altura = "100%", leyenda, controles, controlesAbajo, pie }: Props) {
  const { modo } = useTema();
  const posicionesFondo = useMemo(() => fondo.map(aLatLng), [fondo]);
  return (
    <div className={estilos.marco} style={{ height: altura }}>
      <div className={clases(estilos.mapa, modo === "oscuro" ? estilos.baseOscura : estilos.baseClara)} role="region" aria-label={descripcion}>
        {/* Pedido de la autora (1-dic-2026): el mapa siempre responde a la rueda del ratón. */}
        <MapContainer bounds={limites} zoomSnap={0.25} zoomControl scrollWheelZoom attributionControl={false} style={{ height: "100%", width: "100%" }}>
          <TileLayer url={MAPA_BASE} maxZoom={19} attribution="© OpenStreetMap" errorTileUrl={MOSAICO_VACIO} />
          <AttributionControl prefix={false} />
          <Escala />
          <SinFocoEnTrazos />
          {poligonos?.flatMap((g) =>
            g.anillos.map((anillo, i) => (
              <Polygon
                key={`${g.id}-${i}`}
                positions={aLatLng(anillo)}
                pathOptions={{ color: g.elegido ? "#111111" : g.color, weight: g.elegido ? 3 : 1.2, dashArray: g.punteado ? "5 4" : undefined, fillColor: g.color, fillOpacity: g.relleno }}
                eventHandlers={g.elegible ? { click: () => onElegir?.(g.id) } : undefined}
              >
                <Tooltip sticky>
                  <strong>{g.nombre}</strong>
                  {g.detalle?.map((linea) => (
                    <div key={linea}>{linea}</div>
                  ))}
                </Tooltip>
              </Polygon>
            )),
          )}
          {posicionesFondo.map((p, i) => (
            <Polyline key={i} positions={p} pathOptions={ESTILO_FONDO} interactive={false} />
          ))}
          {lineas.map((l) => (
            <Linea key={l.id} linea={l} rotular={lineas.filter((l) => !l.fina).length <= MAX_ROTULOS} onElegir={onElegir} onResaltar={onResaltar} />
          ))}
          {puntos?.map((p) =>
            p.forma && p.forma !== "circulo" ? (
              <PuntoConForma key={p.id} punto={p} forma={p.forma} />
            ) : (
            <CircleMarker key={p.id} center={[p.lat, p.lon]} radius={p.radio} pathOptions={{ color: CONTORNO_PUNTO, weight: 1.5, fillColor: p.color, fillOpacity: 0.9 }}>
              <Tooltip sticky>
                <strong>{p.nombre}</strong>
                {p.detalle?.map((linea) => (
                  <div key={linea}>{linea}</div>
                ))}
              </Tooltip>
            </CircleMarker>
            ),
          )}
          {marcador && <CircleMarker center={[marcador.lat, marcador.lon]} radius={9} pathOptions={ESTILO_MARCADOR} interactive={false} />}
          {onMapaClic && <Clic alTocar={onMapaClic} />}
          <Encuadre limites={limites} lineas={lineas} enfocar={enfocar} ajustarALineas={ajustarALineas} centro={centro} encuadrar={encuadrar} />
        </MapContainer>
        {controles && <div className={estilos.controles}>{controles}</div>}
        {controlesAbajo && <div className={estilos.controlesAbajo}>{controlesAbajo}</div>}
      </div>
      {leyenda && <Leyenda items={leyenda} />}
      <Nota>{pie}</Nota>
    </div>
  );
}
