import { useCallback, useEffect, useRef, useState, type KeyboardEvent, type MouseEvent, type PointerEvent } from "react";
import { useTema } from "./AppTheme";
import estilos from "./CaminoComparado.module.css";

type Punto = [number, number];

export interface TramoEscena {
  id: string;
  /** Orden del tramo en el punto de estudio: es el número que se dibuja junto a él. */
  n: number;
  /** Puntos [x, y] en metros dentro del marco de la escena (el origen abajo a la izquierda). */
  geometria: Punto[];
  /** En el lado «con obra», se dibuja punteado. */
  conObra: boolean;
}

/** Cuadrícula de elevaciones (DEM) de la escena; `null` es una celda sin dato. */
export interface Relieve {
  nx: number;
  ny: number;
  dx_m: number;
  dy_m: number;
  z: (number | null)[];
}

export interface DatosEscena {
  marco: { ancho_m: number; alto_m: number };
  tramos: TramoEscena[];
  cauces: Punto[][];
  cruces: { x: number; y: number }[];
  relieve: Relieve | null;
}

/** Color de un tramo: un color propio (p. ej. el de una categoría), un número de 0 a 1 en la escala del tema, o `null` si falta el dato. */
export type ColorTramo = string | number | null;

interface Props {
  /** Qué muestra la escena, para quien la lee con lector de pantalla. */
  descripcion: string;
  datos: DatosEscena;
  color: (tramo: TramoEscena, conObra: boolean) => ColorTramo;
  elegido: string | null;
  onElegir: (id: string) => void;
  verRelieve: boolean;
  verCauces: boolean;
  /** Rótulos de cada lado y del deslizador. */
  etiquetaHoy: string;
  etiquetaConObra: string;
  etiquetaDeslizador: string;
  /** Rótulo de la regla de escala dado su largo, p. ej. «500 m». */
  rotuloEscala: (metros: number) => string;
}

const DIVISION_MIN = 0.02;
const DIVISION_MAX = 0.98;
const LARGOS_ESCALA_M = [100, 200, 500, 1000, 2000, 5000];

/**
 * Resuelve un color de Calcite (una `var(--…)`) a `rgb(…)` para el elemento, porque un lienzo no entiende variables CSS. Las variables de Calcite
 * se definen con `light-dark()`: leerlas con `getPropertyValue` devolvería ese texto sin resolver, así que se le pide el color calculado a un elemento de prueba.
 */
function resolver(el: Element, color: string, respaldo: string): string {
  const sonda = document.createElement("span");
  sonda.style.color = color;
  if (!sonda.style.color) return respaldo; // el navegador no entendió el valor
  el.appendChild(sonda);
  const valor = getComputedStyle(sonda).color;
  sonda.remove();
  return valor || respaldo;
}

function aRgb(valor: string, respaldo: [number, number, number] = [230, 233, 237]): [number, number, number] {
  const hex = /^#([0-9a-f]{6})$/i.exec(valor);
  if (hex) return [0, 2, 4].map((i) => parseInt(hex[1].slice(i, i + 2), 16)) as [number, number, number];
  const rgb = /rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)/.exec(valor);
  return rgb ? [Number(rgb[1]), Number(rgb[2]), Number(rgb[3])] : respaldo;
}

const mezcla = (a: [number, number, number], b: [number, number, number], f: number) => `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * f)).join(",")})`;

interface Paleta {
  fondo: string;
  borde: string;
  acento: string;
  acentoSuave: string;
  sinDato: string;
  texto: string;
  cruce: string;
}

function leerPaleta(el: Element): Paleta {
  return {
    fondo: resolver(el, "var(--calcite-color-surface-1)", "#e6e9ed"),
    borde: resolver(el, "var(--calcite-color-foreground-1)", "#ffffff"),
    acento: resolver(el, "var(--calcite-color-brand)", "#0f6cbd"),
    acentoSuave: resolver(el, "var(--calcite-color-surface-highlight)", "#cfe4fa"),
    sinDato: resolver(el, "var(--calcite-color-text-3)", "#8a8886"),
    texto: resolver(el, "var(--calcite-color-text-1)", "#242424"),
    cruce: resolver(el, "var(--calcite-color-status-warning)", "#e6b800"),
  };
}

/** Relieve sombreado: la luz viene del noroeste; el resultado se guarda en un lienzo aparte y se reutiliza mientras no cambien los datos ni el tema. */
function sombrear(r: Relieve, fondo: string): HTMLCanvasElement | null {
  const cv = document.createElement("canvas");
  cv.width = r.nx;
  cv.height = r.ny;
  const g = cv.getContext("2d");
  if (!g) return null;
  const im = g.createImageData(r.nx, r.ny);
  const base = aRgb(fondo);
  const validos = r.z.filter((v): v is number => v !== null);
  if (!validos.length) return null;
  const zmin = Math.min(...validos);
  const zmax = Math.max(...validos);
  const en = (i: number, j: number, defecto: number) => {
    const v = r.z[Math.min(r.ny - 1, Math.max(0, j)) * r.nx + Math.min(r.nx - 1, Math.max(0, i))];
    return v == null ? defecto : v;
  };
  for (let j = 0; j < r.ny; j++) {
    for (let i = 0; i < r.nx; i++) {
      const c = r.z[j * r.nx + i];
      const o = (j * r.nx + i) * 4;
      if (c == null) continue;
      const dzx = (en(i + 1, j, c) - en(i - 1, j, c)) / (2 * r.dx_m);
      const dzy = (en(i, j + 1, c) - en(i, j - 1, c)) / (2 * r.dy_m);
      const t = Math.max(0, Math.min(1, 0.5 + 2.5 * (dzx + dzy) + ((c - zmin) / (zmax - zmin || 1) - 0.5) * 0.25));
      const f = 0.74 + 0.4 * t;
      im.data[o] = Math.min(255, base[0] * f);
      im.data[o + 1] = Math.min(255, base[1] * f);
      im.data[o + 2] = Math.min(255, base[2] * f);
      im.data[o + 3] = 255;
    }
  }
  g.putImageData(im, 0, 0);
  return cv;
}

/**
 * El camino sobre el relieve, en dos mitades que se comparan con una línea que se desliza: a la izquierda lo de hoy, a la derecha el escenario
 * con obra. Todo se dibuja en un lienzo; el color de cada tramo lo decide quien usa la pieza (`color`).
 */
export function CaminoComparado({ descripcion, datos, color, elegido, onElegir, verRelieve, verCauces, etiquetaHoy, etiquetaConObra, etiquetaDeslizador, rotuloEscala }: Props) {
  const { modo } = useTema();
  const escena = useRef<HTMLDivElement>(null);
  const hoy = useRef<HTMLCanvasElement>(null);
  const conObra = useRef<HTMLCanvasElement>(null);
  const [division, setDivision] = useState(0.5);
  const [ancho, setAncho] = useState(0);
  const [escalaM, setEscalaM] = useState(0);
  const { marco } = datos;
  const proporcion = marco.ancho_m / marco.alto_m;

  // El relieve sombreado se calcula una vez y se reutiliza mientras no cambien ni la cuadrícula ni el color de fondo (el tema).
  const sombra = useRef<{ relieve: Relieve; fondo: string; lienzo: HTMLCanvasElement | null } | null>(null);

  const dibujar = useCallback(() => {
    const el = escena.current;
    if (!el || !el.clientWidth) return;
    const paleta = leerPaleta(el);
    if (datos.relieve && (sombra.current?.relieve !== datos.relieve || sombra.current.fondo !== paleta.fondo)) {
      sombra.current = { relieve: datos.relieve, fondo: paleta.fondo, lienzo: sombrear(datos.relieve, paleta.fondo) };
    }
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const w = Math.round(el.clientWidth * dpr);
    const h = Math.round((w * marco.alto_m) / marco.ancho_m);
    const k = w / marco.ancho_m;
    const X = (x: number) => x * k;
    const Y = (y: number) => (marco.alto_m - y) * k;
    const claro = aRgb(paleta.acentoSuave);
    const oscuro = aRgb(paleta.acento);

    const pintar = (cv: HTMLCanvasElement | null, despues: boolean) => {
      const g = cv?.getContext("2d");
      if (!cv || !g) return;
      cv.width = w;
      cv.height = h;
      g.fillStyle = paleta.fondo;
      g.fillRect(0, 0, w, h);
      if (verRelieve && sombra.current?.lienzo) {
        g.imageSmoothingEnabled = true;
        g.drawImage(sombra.current.lienzo, 0, 0, w, h);
      }
      g.lineCap = "round";
      g.lineJoin = "round";
      if (verCauces) {
        g.strokeStyle = paleta.acento;
        g.globalAlpha = 0.55;
        g.lineWidth = 2 * dpr;
        datos.cauces.forEach((l) => {
          g.beginPath();
          l.forEach(([x, y], i) => (i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y))));
          g.stroke();
        });
        g.globalAlpha = 1;
      }
      const trazo = (tr: TramoEscena) => {
        g.beginPath();
        tr.geometria.forEach(([x, y], i) => (i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y))));
      };
      const elegidoTr = datos.tramos.find((tr) => tr.id === elegido);
      if (elegidoTr) {
        trazo(elegidoTr);
        g.strokeStyle = paleta.acento;
        g.globalAlpha = 0.35;
        g.lineWidth = 17 * dpr;
        g.stroke();
        g.globalAlpha = 1;
      }
      datos.tramos.forEach((tr) => {
        const c = color(tr, despues);
        trazo(tr);
        g.strokeStyle = paleta.borde;
        g.lineWidth = 10 * dpr;
        g.stroke();
        trazo(tr);
        g.strokeStyle = c === null ? paleta.sinDato : typeof c === "number" ? mezcla(claro, oscuro, c) : c;
        g.lineWidth = 6 * dpr;
        g.stroke();
        if (despues && tr.conObra) {
          trazo(tr);
          g.strokeStyle = paleta.borde;
          g.globalAlpha = 0.95;
          g.lineWidth = 1.5 * dpr;
          g.setLineDash([4 * dpr, 5 * dpr]);
          g.stroke();
          g.setLineDash([]);
          g.globalAlpha = 1;
        }
      });
      datos.cruces.forEach((c) => {
        g.beginPath();
        g.arc(X(c.x), Y(c.y), 7 * dpr, 0, 7);
        g.fillStyle = paleta.cruce;
        g.fill();
        g.lineWidth = 2 * dpr;
        g.strokeStyle = paleta.borde;
        g.stroke();
        g.fillStyle = "#242424";
        g.font = `700 ${11 * dpr}px "Segoe UI",system-ui,sans-serif`;
        g.textAlign = "center";
        g.textBaseline = "middle";
        g.fillText("!", X(c.x), Y(c.y) + 0.5 * dpr);
      });
      g.font = `600 ${11 * dpr}px "Segoe UI",system-ui,sans-serif`;
      g.textAlign = "center";
      g.textBaseline = "middle";
      datos.tramos.forEach((tr) => {
        const q = Math.floor(tr.geometria.length / 2);
        const a = tr.geometria[Math.max(0, q - 1)];
        const b = tr.geometria[Math.min(tr.geometria.length - 1, q + 1)];
        const dx = X(b[0]) - X(a[0]);
        const dy = Y(b[1]) - Y(a[1]);
        const l = Math.hypot(dx, dy) || 1;
        let nx = dy / l;
        let ny = -dx / l;
        if (ny > 0) {
          nx = -nx;
          ny = -ny;
        }
        const [px, py] = tr.geometria[q];
        const bx = X(px) + nx * 20 * dpr;
        const by = Y(py) + ny * 20 * dpr;
        const texto = String(tr.n);
        const ancho = g.measureText(texto).width + 10 * dpr;
        const sel = tr.id === elegido;
        g.fillStyle = sel ? paleta.acento : paleta.borde;
        g.fillRect(bx - ancho / 2, by - 9 * dpr, ancho, 18 * dpr);
        g.fillStyle = sel ? "#ffffff" : paleta.texto;
        g.fillText(texto, bx, by + 0.5 * dpr);
      });
    };
    pintar(hoy.current, false);
    pintar(conObra.current, true);
    setEscalaM(LARGOS_ESCALA_M.filter((m) => (m / marco.ancho_m) * el.clientWidth <= el.clientWidth * 0.3).pop() ?? LARGOS_ESCALA_M[0]);
  }, [color, datos, elegido, marco, verCauces, verRelieve]);

  // Se redibuja al cambiar los datos, el color o el tamaño de la escena.
  useEffect(() => {
    dibujar();
  }, [dibujar, ancho, modo]);
  useEffect(() => {
    const el = escena.current;
    if (!el) return;
    setAncho(el.clientWidth);
    const observador = new ResizeObserver(() => setAncho(el.clientWidth));
    observador.observe(el);
    return () => observador.disconnect();
  }, []);

  const mover = (e: PointerEvent<HTMLDivElement>) => {
    const caja = escena.current?.getBoundingClientRect();
    if (caja?.width && e.currentTarget.hasPointerCapture(e.pointerId)) setDivision(Math.max(DIVISION_MIN, Math.min(DIVISION_MAX, (e.clientX - caja.left) / caja.width)));
  };
  const teclas = (e: KeyboardEvent<HTMLDivElement>) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    setDivision((d) => Math.max(DIVISION_MIN, Math.min(DIVISION_MAX, d + (e.key === "ArrowLeft" ? -0.05 : 0.05))));
  };

  // Un clic en la escena elige el tramo más cercano (a menos de 16 px de su línea).
  const tocar = (e: MouseEvent<HTMLDivElement>) => {
    const caja = e.currentTarget.getBoundingClientRect();
    if (!caja.width) return;
    const mPorPx = marco.ancho_m / caja.width;
    const x = (e.clientX - caja.left) * mPorPx;
    const y = marco.alto_m - (e.clientY - caja.top) * mPorPx;
    let mejor: string | null = null;
    let dmin = (16 * mPorPx) ** 2;
    datos.tramos.forEach((tr) =>
      tr.geometria.slice(1).forEach((q, i) => {
        const p = tr.geometria[i];
        const dx = q[0] - p[0];
        const dy = q[1] - p[1];
        const u = Math.max(0, Math.min(1, ((x - p[0]) * dx + (y - p[1]) * dy) / (dx * dx + dy * dy || 1)));
        const d2 = (p[0] + u * dx - x) ** 2 + (p[1] + u * dy - y) ** 2;
        if (d2 < dmin) {
          dmin = d2;
          mejor = tr.id;
        }
      }),
    );
    if (mejor) onElegir(mejor);
  };

  const anchoRegla = escalaM && ancho ? (escalaM / marco.ancho_m) * ancho : 0;
  return (
    <div
      ref={escena}
      className={estilos.escena}
      style={{ aspectRatio: String(proporcion), width: `min(100%, calc(68vh * ${proporcion.toFixed(4)}))` }}
      role="group"
      aria-label={descripcion}
      onClick={tocar}
    >
      <canvas ref={hoy} className={estilos.lienzo} aria-hidden />
      <canvas ref={conObra} className={estilos.lienzo} style={{ clipPath: `inset(0 0 0 ${(division * 100).toFixed(2)}%)` }} aria-hidden />
      <span className={estilos.rotulo} style={{ left: "var(--calcite-spacing-sm)" }}>
        {etiquetaHoy}
      </span>
      <span className={estilos.rotulo} style={{ right: "var(--calcite-spacing-sm)" }}>
        {etiquetaConObra}
      </span>
      <div
        className={estilos.asa}
        style={{ left: `${(division * 100).toFixed(2)}%` }}
        role="slider"
        tabIndex={0}
        aria-label={etiquetaDeslizador}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(division * 100)}
        onClick={(e) => e.stopPropagation()}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          e.preventDefault();
        }}
        onPointerMove={mover}
        onKeyDown={teclas}
      >
        <span className={estilos.perilla} aria-hidden>
          ◂▸
        </span>
      </div>
      {anchoRegla > 0 && (
        <div className={estilos.escala}>
          <i className={estilos.regla} style={{ width: anchoRegla }} />
          <span>{rotuloEscala(escalaM)}</span>
        </div>
      )}
    </div>
  );
}
