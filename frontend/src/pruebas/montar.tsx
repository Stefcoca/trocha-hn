// Apoyo de las pruebas: la app completa con un servidor falso (una respuesta por ruta de la API).
import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { MetaProvider } from "../api/meta";
import type { ClasesDano, Fotograma, Meta, Panorama, PuntoEstudio, PuntosEstudio, Tramos, VistaCamino } from "../api/types";
import { App } from "../App";
import { AppTheme } from "../ui/AppTheme";

export const meta = (esMaqueta = true): Meta => ({
  es_maqueta: esMaqueta,
  limites: [
    [14.18, -88.02],
    [14.28, -87.83],
  ],
  resumen: { tramos: 107, carreteras: 12, km: 53.4, km_pavimentada: 20, km_no_pavimentada: 33.4, sin_inspeccion: 0, poblacion_en_influencia: 24374 },
  categorias_condicion: [
    { nombre: "bueno", min: 70, color: "#2e9e5b" },
    { nombre: "regular", min: 45, color: "#e6b800" },
    { nombre: "malo", min: 25, color: "#e8731a" },
    { nombre: "muy_malo", min: 0, color: "#c62828" },
  ],
  categorias_riesgo: [
    { nombre: "alto", min: 60, color: "#c62828" },
    { nombre: "medio", min: 35, color: "#e8731a" },
    { nombre: "bajo", min: 0, color: "#2e9e5b" },
  ],
  escenarios: [
    { id: "historico", nombre: "Clima histórico" },
    { id: "ssp585_2050", nombre: "SSP5-8.5 hacia 2050" },
  ],
  origen: { nombre: "Cabecera Demo", lat: 14.2, lon: -87.9 },
  avisos: [],
  datasets_faltantes: [],
});

export function punto(id: string, cambios: Partial<PuntoEstudio> = {}): PuntoEstudio {
  return {
    id,
    nombre: `Camino de ${id}`,
    carretera_id: "RM05",
    km_ini: 0,
    km_fin: 5.4,
    ficticio: true,
    tramos: ["T1"],
    indicadores: {
      longitud_km: 2.5,
      tramos_sin_inspeccion: 0,
      indice_condicion_medio: 43.9,
      costo_estimado_sistema: 18_021_125,
      poblacion_directa: 299,
      riesgo_climatico_max: 8.6,
      nivel_ambiental: "bajo",
    },
    ...cambios,
  };
}

export const puntos = (lista: PuntoEstudio[]): PuntosEstudio => ({ proyectos: lista });

const tramos: Tramos = {
  features: [
    {
      properties: {
        tramo_id: "T1",
        carretera_id: "RM05",
        nombre: "Ramal Demo",
        superficie: "no_pavimentada",
        jerarquia: "ramal",
        indice_condicion: 43.9,
        categoria_condicion: "malo",
        prioridad: 15.9,
        posicion: 11,
        nivel_ambiental: "medio",
        riesgo_historico: 68.5,
        riesgo_ssp585_2050: 72.3,
      },
      geometry: {
        coordinates: [
          [-87.9, 14.2],
          [-87.89, 14.21],
        ],
      },
    },
  ],
};

const origen = { nombre: "Cortes de la escala", estado: "supuesto", fuente: null };

/** Panorama de un punto de estudio con un solo tramo (T1), lo justo para probar cada sección. */
export function panorama(cambios: Partial<Panorama> = {}): Panorama {
  return {
    proyecto: { id: "P-001", nombre: "Camino de P-001", carretera_id: "RM05", km_ini: 0, km_fin: 0.5, ficticio: true },
    metodo_agregacion: "Media ponderada por la longitud de cada tramo.",
    sin_tramos: false,
    tramos: [
      { tramo_id: "T1", km_ini: 0, km_fin: 0.5, indice_condicion: 43.9, categoria_condicion: "malo", tratamiento_nombre: "Regravado", costo_total: 250_000, prioridad: 15.9, posicion: 11 },
    ],
    resumen: {
      tramos: 1,
      longitud_km: 0.5,
      tramos_sin_inspeccion: [],
      indice_condicion_medio: 43.9,
      costo_estimado_sistema: 250_000,
      prioridad_media: 15.9,
      mejor_posicion_en_red: 11,
      tramos_en_la_red: 107,
      poblacion_directa: 299,
      riesgo_climatico_max: 68.5,
      nivel_ambiental_max: "medio",
    },
    cadena: [
      { id: "condicion", nombre: "Condición", valor: 43.9, detalle: null, depende_de: [], alimenta: ["tratamiento"], seccion: "condicion", origen: [origen] },
      { id: "tratamiento", nombre: "Tratamiento", valor: "Regravado", detalle: null, depende_de: ["condicion"], alimenta: ["ciclo"], seccion: "tratamiento", origen: [{ nombre: "Reglas", estado: "referenciado", fuente: "sieca" }] },
      { id: "ciclo", nombre: "Ciclo del proyecto", valor: "G2", detalle: null, depende_de: ["tratamiento"], alimenta: [], seccion: "ciclo", origen: [origen] },
    ],
    condicion: {
      indice_medio: 43.9,
      por_categoria: [{ categoria: "malo", tramos: 1, km: 0.5, porcentaje_km: 100 }],
      danos_frecuentes: [{ tipo: "bache", nombre: "Baches", tramos: 1, extension_media_pct: 10.2, severidad_maxima: "alta" }],
      origen: [origen],
    },
    tratamiento_costo: {
      por_tratamiento: [{ tratamiento: "np_regravado", nombre: "Regravado", tramos: 1, km: 0.5, costo: 250_000, estado: "supuesto", fuente: null }],
      partidas: [{ tratamiento: "np_regravado", nombre: "Regravado", unidad: "km", cantidad: 0.5, costo: 250_000, costo_unitario: 500_000, estado_costo: "supuesto", fuente_costo: null }],
      costo_estimado_sistema: 250_000,
      origen: [origen],
    },
    clima_ambiente: {
      escenarios_riesgo: [{ id: "historico", nombre: "Clima histórico", maximo: 68.5, medio: 35.3, estado: "referenciado", fuente: "chirps" }],
      nivel_ambiental_max: "medio",
      tramos_por_nivel: { bajo: 0, medio: 1, alto: 0 },
      sin_evaluar: [],
      alertas: [{ id: "A2", nivel: "medio", mensaje: "Dentro de zona de amortiguamiento", tramos: 1 }],
      nota_legal: "El tamizaje solo levanta alertas y NO es un trámite.",
      origen: [origen],
    },
    beneficiarios_territorio: {
      poblacion_directa: 299,
      poblacion_acumulada_max: 5225,
      viviendas: 60,
      comunidades: 2,
      escuelas: 1,
      centros_salud: 0,
      area_productiva_ha: 120,
      area_cafe_ha: 80,
      comunidades_principales: [{ nombre: "La Prueba", poblacion: 299, tiempo_escuela_min: 1.6, tiempo_salud_min: null }],
      municipios: [{ codigo: "9919", municipio: "Municipio Demo", departamento: "Depto Demo", km_en_proyecto: 0.5, vulnerabilidad: null }],
      origen: [origen],
    },
    prioridad: {
      valor: 15.9,
      puntaje_base: 24.9,
      factor_necesidad: 0.627,
      mejor_posicion_en_red: 11,
      tramos_en_la_red: 107,
      desglose: [{ criterio: "condicion", nombre: "Necesidad por condición", peso_pct: 30, estado: "supuesto", fuente: null, aporte: 14.02, normalizado: 0.467 }],
      formula: "Prioridad = suma de los aportes por criterio.",
      origen_modulacion: origen,
    },
    ficha: {
      variables: [
        { id: "nombre", nombre: "Nombre", grupo: "identificacion", origen: "declarada", unidad: null, obligatoria: true, estado: "completa", valor: "Camino de P-001", procedencia: "ficha" },
        { id: "responsable", nombre: "Responsable", grupo: "identificacion", origen: "declarada", unidad: null, obligatoria: true, estado: "pendiente", valor: null, procedencia: "ficha" },
        { id: "lat", nombre: "Latitud", grupo: "localizacion", origen: "declarada", unidad: "grados", obligatoria: true, estado: "pendiente", valor: null, procedencia: "ficha (clic en el mapa)" },
        { id: "superficie", nombre: "Superficie", grupo: "via", origen: "derivada", unidad: null, obligatoria: true, estado: "completa", valor: "no_pavimentada", procedencia: "red_vial" },
        { id: "tpda", nombre: "Tránsito diario (TPDA)", grupo: "via", origen: "derivada", unidad: "veh/día", obligatoria: false, estado: "completa", valor: 0, procedencia: "red_vial" },
        { id: "presupuesto", nombre: "Presupuesto", grupo: "gestion", origen: "declarada", unidad: "HNL", obligatoria: false, estado: "completa", valor: 5200000, procedencia: "ficha" },
        { id: "fase", nombre: "Fase del ciclo", grupo: "gestion", origen: "derivada", unidad: null, obligatoria: false, estado: "completa", valor: "Inicio (preinversión)", procedencia: "ciclo" },
      ],
      grupos: [
        { id: "identificacion", nombre: "Identificación" },
        { id: "localizacion", nombre: "Localización" },
        { id: "via", nombre: "Vía" },
        { id: "gestion", nombre: "Gestión" },
      ],
      resumen: { obligatorias_pendientes: ["responsable", "lat"] },
      coordenada_sugerida: { lat: 14.24, lon: -87.95 },
      origen: { nombre: "Catálogo de variables", estado: "supuesto", fuente: null },
    },
    terreno: {
      disponible: true,
      motivo: null,
      dem: { archivo: "dem_demo.tif", resolucion_m: 45, ficticio: true, estado: "MAQUETA" },
      perfil: { km_ini: 0, s: [0, 250, 500], z: [900, 880, 890], pendiente_pct: [0, -8, 4] },
      por_tramo: [{ tramo_id: "T1", s_ini: 0, s_fin: 250 }, { tramo_id: "T2", s_ini: 250, s_fin: 500 }],
      estadisticas: { longitud_m: 500, pct_sin_dato: 0, elevacion_min_m: 880, elevacion_max_m: 900, subida_m: 10, bajada_m: 20, pendiente_media_abs_pct: 4, pendiente_max_abs_pct: 8 },
      umbrales: [
        { id: "u0", nombre: "Emulsión y carrileras", pendiente_pct: 10, criterio: "mayor de", estado: "referenciado", fuente: "sieca", km_sobre: 0, n_tramos: 0, porcentaje_del_camino: 0 },
        { id: "u1", nombre: "Pendiente de acceso a un vado", pendiente_pct: 12, criterio: "máximo usual", estado: "referenciado", fuente: "sieca", km_sobre: 0, n_tramos: 0, porcentaje_del_camino: 0 },
      ],
      advertencias: [],
    },
    criterios: {
      aplica: true,
      perfil_activo: "sieca",
      decision: { estado: "decision_usuaria", nota: "DECISIÓN PROVISIONAL DE LA INGENIERA: no se contrastó con la práctica de la SIT." },
      bloques: [
        {
          bloque: "balasto",
          perfiles: [
            { id: "sit", nombre: "Balasto · SIT, pliego LPR-SIT-108-2022", estado: "referenciado", fuente: null, referencia: "Pliego LPR-SIT-108-2022, especificación 6", activo: false },
            { id: "sieca", nombre: "Balasto · SIECA, Manual Centroamericano 2023", estado: "referenciado", fuente: "sieca", referencia: null, activo: true },
          ],
          criterios: {
            ll: { sit: { dato: "exigido", spec: { max: 35 } }, sieca: { dato: "exigido", spec: { max: 35 } } },
            ip: { sit: { dato: "exigido", spec: { min: 6, max: 12 } }, sieca: { dato: "exigido", spec: { min: 5, max: 11 } } },
            cbr: { sit: { dato: "exigido", spec: { min: 20, incluye_min: false } }, sieca: { dato: "no_exigido", spec: null } },
            n4_pasa: { sit: { dato: "no_consta", spec: null }, sieca: { dato: "no_consta", spec: null } },
          },
        },
        {
          bloque: "conformacion",
          perfiles: [{ id: "sieca", nombre: "Conformación · SIECA, Manual Centroamericano 2023", estado: "referenciado", fuente: "sieca", referencia: "SIECA 203", activo: true }],
          criterios: { compactacion: { sieca: { dato: "exigido", spec: { pct: 95, ensayo: "AASHTO T-99" } } } },
        },
      ],
    },
    mantenimiento: {
      resumen: {
        por_regimen: {
          rutinario: { tramos: 1, km: 0.5, costo: 12_500 },
          periodico: { tramos: 0, km: 0, costo: 0 },
        },
        conservacion_ahora: 250_000,
        conservacion_anual_equivalente: 62_500,
        capital_pendiente: { tramos: 0, km: 0, costo: 0 },
        sin_tratamiento_o_costo: 0,
      },
      regimenes: [
        { tratamiento: "np_regravado", regimen: "periodico", ciclo_anios: 4, estado: "supuesto", fuente: null, nota: "Se trata como periódica por su costo. DECISIÓN PENDIENTE de la ingeniera." },
        { tratamiento: "np_rutinario", regimen: "rutinario", ciclo_anios: 1, estado: "supuesto", fuente: null, nota: null },
        { tratamiento: "np_otro", regimen: null, ciclo_anios: null, estado: null, fuente: null, nota: null },
      ],
      sin_historial: { nota: "No hay historial de mantenimiento por tramo. Se asume que TODO tratamiento recomendado hoy está VENCIDO.", estado: "supuesto", fuente: "sieca" },
    },
    evidencia: {
      videos: [
        { video_id: "V-001", nombre_original: "recorrido.mp4", fecha_captura: "2026-11-20", condiciones: "seco", grabado_por: "Ana", origen: "propio", consentimiento: false, traza: { longitud_m: 2500, puntos: 300 }, estado: "fotogramas_extraidos", fotogramas: 12 },
        { video_id: "V-002", nombre_original: "otro.mov", fecha_captura: "2026-11-21", condiciones: null, grabado_por: "Un vecino", origen: "otra_persona", consentimiento: false, traza: null, estado: "registrado", fotogramas: 0 },
      ],
      n_videos: 2,
      fotogramas: 12,
      marcados_con_dano: 3,
      marcados_sin_dano: 1,
      alerta_privacidad: "Los videos están «sin difuminar» (rostros y placas visibles): no los compartas ni los exportes todavía.",
      origen: [{ nombre: "Registro de videos", estado: "supuesto", fuente: null }],
    },
    sin_fuente: ["Condición · Cortes de la escala de condición"],
    fuentes: [
      { id: "chirps", nombre: "CHIRPS — Climate Hazards Group InfraRed Precipitation with Station data" },
      { id: "sieca", nombre: "Manual SIECA de mantenimiento (2023)", donde: "SIECA; ficha en CEPAL", verificacion: "aportado_por_autora — leído parcialmente" },
    ],
    ...cambios,
  };
}

/** La vista del camino de P-001: dos tramos, uno con obra en el escenario y otro al que no le alcanza. */
export const vistaDeEjemplo = (cambios: Partial<VistaCamino> = {}): VistaCamino => ({
  disponible: true,
  motivo: null,
  es_maqueta: true,
  escenario: "historico",
  escenarios: [
    { id: "historico", nombre: "Clima histórico" },
    { id: "ssp585_2050", nombre: "SSP5-8.5 hacia 2050" },
  ],
  marco: { ancho_m: 1000, alto_m: 1000 },
  tramos: [
    {
      n: 1, tramo_id: "T1", km_ini: 0, km_fin: 0.5, geometria: [[100, 100], [200, 200]], indice_condicion: 43.9, categoria_condicion: "malo", categoria_despues: "regular",
      tratamiento_nombre: "Regravado", costo_total: 250_000, estado_obra: "financiado", posicion_en_ranking: 3, prioridad: 15.9, posicion_red: 11, riesgo: { historico: 68.5, ssp585_2050: 72.3 },
      amenaza_deslizamiento: 1, amenaza_inundacion: 0, cruces_cauce: 1, poblacion_directa: 299, poblacion_acumulada: 3357, area_cafe_ha: 12.5, pendiente_pct: 6.6,
    },
    {
      n: 2, tramo_id: "T2", km_ini: 0.5, km_fin: 1, geometria: [[200, 200], [400, 300]], indice_condicion: 80, categoria_condicion: "bueno", categoria_despues: "bueno", tratamiento_nombre: null,
      costo_total: null, estado_obra: "no_alcanza", posicion_en_ranking: null, prioridad: 9.5, posicion_red: 67, riesgo: { historico: 20, ssp585_2050: 25 },
      amenaza_deslizamiento: 0, amenaza_inundacion: 0, cruces_cauce: 0, poblacion_directa: 0, poblacion_acumulada: 3357, area_cafe_ha: null, pendiente_pct: null,
    },
  ],
  cauces: [[[0, 500], [1000, 500]]],
  cruces: [{ tramo_id: "T1", x: 150, y: 150 }],
  relieve: { nx: 2, ny: 2, dx_m: 500, dy_m: 500, z: [10, 20, 30, 40] },
  relieve_motivo: null,
  presupuesto: { valor: 25_000_000, por_defecto: 25_000_000, saldo: 13_325 },
  resumen: {
    tramos: 2, financiado: 1, costo_financiado_proyecto: 580_000, costo_obras_proyecto: 5_897_500,
    km: { hoy: { bueno: 0.5, regular: 0, malo: 0.5, muy_malo: 0 }, despues: { bueno: 0.5, regular: 0.5, malo: 0, muy_malo: 0 } },
  },
  limites: ["El «después» es una categoría de condición supuesta por tipo de obra, no un cálculo del efecto de la obra.", "El relieve es un DEM de decenas de metros."],
  origen: [{ nombre: "Condición", estado: "supuesto", fuente: null }],
  ...cambios,
});

/** Tres fotogramas: uno por revisar, uno ya revisado con un bache y uno que cayó lejos del camino (sin tramo). */
const fotogramasDeEjemplo = (): Fotograma[] => [
  { frame_id: "F-001", dist_m: 0, t_video_s: 0, lat: 14.2, lon: -87.9, tramo_id: "T1", distancia_a_via_m: 3, superficie: "no_pavimentada", marca: null },
  {
    frame_id: "F-002", dist_m: 10, t_video_s: 2, lat: 14.2001, lon: -87.9001, tramo_id: "T1", distancia_a_via_m: 4, superficie: "no_pavimentada",
    marca: { danos: [{ tipo: "bache", severidad: "alta" }], inspector: "Ana", nota: null, revisado_en: "2026-11-21T10:00:00" },
  },
  { frame_id: "F-003", dist_m: 20, t_video_s: 4, lat: 14.5, lon: -87.5, tramo_id: null, distancia_a_via_m: null, superficie: null, marca: null },
];

const clasesDeEjemplo: ClasesDano = {
  clases: [
    { tipo: "bache", definicion: "Hueco en la superficie.", severidad: { baja: "Poco profundo", media: "Medio", alta: "Profundo" } },
    { tipo: "erosion", definicion: "Surcos por el agua.", severidad: { baja: "Leve", media: "Moderada", alta: "Severa" } },
  ],
};

/** Respuestas del servidor falso por ruta; cada prueba cambia solo lo que le importa. */
export type Respuestas = Record<string, unknown>;

export function porDefecto(): Respuestas {
  return {
    "/api/meta": meta(),
    "/api/proyectos": puntos([punto("P-001")]),
    "/api/tramos": tramos,
    "/api/proyectos/P-001/dashboard": panorama(),
    "/api/proyectos/P-001/vista": vistaDeEjemplo(),
    "POST /api/proyectos/validar": { ok: true, errores: [], avisos: [] },
    "POST /api/proyectos/P-001/videos/validar": { errores: [], avisos: [], traza: null },
    "POST /api/proyectos/P-001/videos": { video_id: "V-009" },
    "POST /api/proyectos/P-001/videos/V-001/fotogramas": { fotogramas: 12, sin_tramo: 2, avisos: ["El GPS perdió señal entre los 40 y los 60 m."] },
    "/api/proyectos/P-001/videos/V-001/fotogramas": fotogramasDeEjemplo(),
    "/api/clases-dano/no_pavimentada": clasesDeEjemplo,
    "/api/clases-dano/pavimentada": { clases: [] },
    "PUT /api/proyectos/P-001/fotogramas/F-001/marca": { danos: [{ tipo: "bache", severidad: "media" }], inspector: "Luis", nota: "", revisado_en: "2026-11-27T09:00:00" },
    "DELETE /api/proyectos/P-001/fotogramas/F-002/marca": { quitada: true },
    "POST /api/proyectos": { proyecto: { id: "P-007" }, avisos: [] },
    "PUT /api/proyectos/P-001/ficha": { proyecto: { id: "P-001" }, avisos: [] },
  };
}

/**
 * Monta la app en `ruta` con un servidor falso. Una respuesta `{ falla: texto }` simula un error del servidor. Los envíos (POST, PUT) se
 * buscan como «POST /ruta»; `llamadas` guarda lo que la app envió, para comprobarlo.
 */
export function montar(respuestas: Respuestas = porDefecto(), ruta = "/") {
  const llamadas: { clave: string; cuerpo: unknown }[] = [];
  const peticiones: string[] = [];
  const servidor = async (url: string, opciones?: RequestInit) => {
    const metodo = opciones?.method ?? "GET";
    const clave = metodo === "GET" ? url : `${metodo} ${url}`;
    peticiones.push(clave);
    if (metodo !== "GET") llamadas.push({ clave, cuerpo: JSON.parse(String(opciones?.body ?? "null")) });
    const cuerpo = respuestas[clave] as { falla?: string } | undefined;
    if (cuerpo === undefined) return { ok: false, status: 404, json: async () => ({ detail: `ruta sin respuesta: ${clave}` }) };
    if (cuerpo.falla) return { ok: false, status: 500, json: async () => ({ detail: cuerpo.falla }) };
    return { ok: true, status: 200, json: async () => cuerpo };
  };
  vi.stubGlobal("fetch", vi.fn(servidor));
  const resultado = render(
    <AppTheme>
      <MetaProvider>
        <MemoryRouter initialEntries={[ruta]}>
          <App />
        </MemoryRouter>
      </MetaProvider>
    </AppTheme>,
  );
  return { ...resultado, llamadas, peticiones };
}
