// Contrato con el back (app/api.py). Solo se declaran los campos que el front usa; se amplía al portar cada pantalla.
// El back también entrega ciclo de aprobaciones, presupuesto y seguimiento de avance; el front NO los muestra (ver CLAUDE.md).

interface ResumenRed {
  tramos: number;
  carreteras: number;
  km: number;
  km_pavimentada: number;
  km_no_pavimentada: number;
  sin_inspeccion: number;
  poblacion_en_influencia: number;
}

/** Una categoría de la escala de condición (de mayor a menor): vale desde `min` hacia arriba. */
interface CategoriaCondicion {
  nombre: string;
  min: number;
  color: string;
}

/** [[sur, oeste], [norte, este]] */
export type Limites = [[number, number], [number, number]];

/** GET /api/meta */
export interface Meta {
  es_maqueta: boolean;
  limites: Limites;
  resumen: ResumenRed;
  categorias_condicion: CategoriaCondicion[];
  categorias_riesgo: CategoriaCondicion[];
  escenarios: { id: string; nombre: string }[];
  origen: { nombre: string; lat: number; lon: number };
  avisos: string[];
  /** Datasets que no tienen datos cargados (ni reales ni de maqueta): sus capas salen apagadas. */
  datasets_faltantes: string[];
}

/** GET /api/tramos: la red completa; cada línea es [longitud, latitud] como en GeoJSON. Los riesgos vienen como `riesgo_<escenario>`. */
export interface Tramos {
  features: {
    properties: {
      tramo_id: string;
      carretera_id: string;
      nombre: string;
      superficie: string;
      jerarquia: string;
      indice_condicion: number | null;
      categoria_condicion: string | null;
      prioridad: number;
      posicion: number;
      nivel_ambiental: string;
      [riesgo: `riesgo_${string}`]: number;
    };
    geometry: { coordinates: [number, number][] };
  }[];
}

interface IndicadoresPunto {
  longitud_km: number;
  tramos_sin_inspeccion: number;
  indice_condicion_medio: number | null;
  costo_estimado_sistema: number;
  poblacion_directa: number;
  riesgo_climatico_max: number;
  nivel_ambiental: string;
}

/** Un punto de estudio (en la API se llama «proyecto»). */
export interface PuntoEstudio {
  id: string;
  nombre: string;
  descripcion?: string | null;
  ficha?: { lat?: number | null; lon?: number | null; responsable?: string | null; origen_datos?: string | null; observaciones?: string | null };
  carretera_id: string;
  km_ini: number;
  km_fin: number;
  ficticio?: boolean;
  tramos: string[];
  indicadores: IndicadoresPunto | null;
}

/** GET /api/proyectos */
export interface PuntosEstudio {
  proyectos: PuntoEstudio[];
}

/** De dónde sale un valor: su estado (supuesto, referenciado…) y el id de su fuente; sin fuente es null. */
export interface Origen {
  nombre?: string;
  estado: string | null;
  fuente: string | null;
}

interface TramoDelPunto {
  tramo_id: string;
  km_ini: number;
  km_fin: number;
  indice_condicion: number | null;
  categoria_condicion: string;
  tratamiento_nombre: string | null;
  costo_total: number | null;
  prioridad: number;
  posicion: number;
}

interface NodoCadena {
  id: string;
  nombre: string;
  valor: number | string | null;
  detalle: string | null;
  depende_de: string[];
  alimenta: string[];
  seccion: string;
  origen: Origen[];
}

/** GET /api/proyectos/{id}/dashboard (solo lo que el front usa; no se leen presupuesto, ciclo ni seguimiento). */
export interface Panorama {
  proyecto: { id: string; nombre: string; carretera_id: string; km_ini: number; km_fin: number; ficticio?: boolean };
  metodo_agregacion: string;
  sin_tramos: boolean;
  tramos: TramoDelPunto[];
  resumen: {
    tramos: number;
    longitud_km: number;
    tramos_sin_inspeccion: string[];
    indice_condicion_medio: number | null;
    costo_estimado_sistema: number;
    prioridad_media: number | null;
    mejor_posicion_en_red: number;
    tramos_en_la_red: number;
    poblacion_directa: number;
    riesgo_climatico_max: number;
    nivel_ambiental_max: string;
  };
  cadena: NodoCadena[];
  condicion: {
    indice_medio: number | null;
    por_categoria: { categoria: string; tramos: number; km: number; porcentaje_km: number }[];
    danos_frecuentes: { tipo: string; nombre: string; tramos: number; extension_media_pct: number; severidad_maxima: string }[];
    origen: Origen[];
  };
  tratamiento_costo: {
    por_tratamiento: { tratamiento: string; nombre: string; tramos: number; km: number; costo: number; estado: string | null; fuente: string | null }[];
    partidas: { tratamiento: string; nombre: string; unidad: string; cantidad: number; costo: number; costo_unitario: number; estado_costo: string | null; fuente_costo: string | null }[];
    costo_estimado_sistema: number;
    origen: Origen[];
  };
  clima_ambiente: {
    escenarios_riesgo: { id: string; nombre: string; maximo: number; medio: number; estado: string | null; fuente: string | null }[];
    nivel_ambiental_max: string;
    tramos_por_nivel: Record<string, number>;
    sin_evaluar: string[];
    alertas: { id: string; nivel: string; mensaje: string; tramos: number }[];
    nota_legal: string;
    origen: Origen[];
  };
  beneficiarios_territorio: {
    poblacion_directa: number;
    poblacion_acumulada_max: number;
    /** Un dato que no existe (dataset faltante o columna ausente) llega como null: se muestra «—», nunca 0. */
    viviendas: number | null;
    comunidades: number;
    escuelas: number | null;
    centros_salud: number | null;
    area_productiva_ha: number | null;
    area_cafe_ha: number | null;
    comunidades_principales: { nombre: string; poblacion: number; tiempo_escuela_min: number | null; tiempo_salud_min: number | null }[];
    municipios: {
      codigo: string;
      municipio: string;
      departamento: string;
      km_en_proyecto: number;
      vulnerabilidad: { indice: number; categoria: string; posicion: number; confianza_datos_pct: number } | null;
    }[];
    origen: Origen[];
  };
  prioridad: {
    valor: number | null;
    puntaje_base: number;
    factor_necesidad: number;
    mejor_posicion_en_red: number;
    tramos_en_la_red: number;
    desglose: { criterio: string; nombre: string; peso_pct: number; estado: string | null; fuente: string | null; aporte: number; normalizado: number }[];
    formula: string;
    origen_modulacion: Origen;
  };
  ficha: {
    variables: VariableFicha[];
    grupos: { id: string; nombre: string }[];
    resumen: { obligatorias_pendientes: string[] };
    coordenada_sugerida: { lat: number; lon: number } | null;
    origen: Origen;
  };
  terreno: Terreno;
  criterios: Criterios;
  mantenimiento: Mantenimiento;
  evidencia: Evidencia;
  sin_fuente: string[];
  fuentes: { id: string; nombre: string; donde?: string | null; verificacion?: string | null }[];
}

/** Una variable de la ficha de generalidades: declarada por una persona, derivada de las capas o medida en campo. */
export interface VariableFicha {
  id: string;
  nombre: string;
  grupo: string;
  origen: "declarada" | "derivada" | "medida";
  unidad: string | null;
  obligatoria: boolean;
  estado: "completa" | "pendiente" | "no_disponible";
  valor: number | string | null;
  procedencia: string | null;
}

/** GET /api/ubicar: qué hay en una coordenada. */
export interface Ubicacion {
  dentro_de_honduras: boolean;
  municipio: { municipio: string; codigo: string; departamento: string } | null;
  tramo_cercano: { carretera_id: string; km_ini: number; km_fin: number; distancia_m: number } | null;
  propuesta: { carretera_id: string; km_ini: number; km_fin: number } | null;
  aviso: string | null;
}

/** POST /api/proyectos/validar */
export interface Validacion {
  ok: boolean;
  errores: string[];
  avisos: string[];
}

/** POST /api/proyectos y PUT /api/proyectos/{id}/ficha */
export interface PuntoGuardado {
  proyecto: { id: string };
  avisos: string[];
}

/** Perfil del terreno desde un modelo digital de elevación (DEM). Sin DEM, `disponible` es falso y `motivo` dice por qué. */
interface Terreno {
  disponible: boolean;
  motivo: string | null;
  dem: { archivo: string; resolucion_m: number; ficticio: boolean; estado: string; fuente?: string; experimental?: boolean } | null;
  perfil: { km_ini: number; s: number[]; z: (number | null)[]; pendiente_pct: (number | null)[] } | null;
  por_tramo: { tramo_id: string; s_ini: number; s_fin: number }[];
  estadisticas: {
    longitud_m: number;
    pct_sin_dato: number;
    elevacion_min_m: number;
    elevacion_max_m: number;
    subida_m: number;
    bajada_m: number;
    pendiente_media_abs_pct: number;
    pendiente_max_abs_pct: number;
  } | null;
  umbrales: { id: string; nombre: string; pendiente_pct: number; criterio: string; estado: string | null; fuente: string | null; km_sobre: number; n_tramos: number; porcentaje_del_camino: number }[];
  advertencias: string[];
}

/** Lo que una fuente exige de un material o de un trabajo: un valor, un rango, un porcentaje de un ensayo. */
export interface Especificacion {
  valor?: string | number;
  min?: number;
  max?: number;
  incluye_min?: boolean;
  incluye_max?: boolean;
  pct?: number;
  ensayo?: string;
  equivale?: string;
}

interface PerfilCriterio {
  id: string;
  nombre: string;
  estado: string | null;
  fuente: string | null;
  referencia: string | null;
  activo: boolean;
}

interface CriterioPorFuente {
  dato: "exigido" | "no_exigido" | "no_consta";
  spec: Especificacion | null;
}

/** Criterios de balasto y de conformación según cada fuente. Los valores varían entre fuentes: se muestran lado a lado, sin mezclarlos. */
interface Criterios {
  aplica: boolean;
  perfil_activo: string | null;
  decision: { estado: string | null; nota: string } | null;
  bloques: { bloque: string; perfiles: PerfilCriterio[]; criterios: Record<string, Record<string, CriterioPorFuente>> }[];
}

interface CostoPorRegimen {
  tramos: number;
  km: number;
  costo: number;
}

/** Qué régimen de conservación pide cada tratamiento, cada cuánto y cuánto costaría. Sin historial de intervenciones: es una estimación. */
interface Mantenimiento {
  resumen: {
    por_regimen: Record<string, CostoPorRegimen>;
    conservacion_ahora: number;
    conservacion_anual_equivalente: number;
    capital_pendiente: CostoPorRegimen;
    sin_tratamiento_o_costo: number;
  };
  regimenes: { tratamiento: string; regimen: string | null; ciclo_anios: number | null; estado: string | null; fuente: string | null; nota: string | null }[];
  sin_historial: { nota: string; estado: string | null; fuente: string | null };
}

/** Un video del recorrido de un punto de estudio, ya copiado a la carpeta local. */
export interface VideoRegistrado {
  video_id: string;
  nombre_original: string;
  fecha_captura: string;
  condiciones: string | null;
  grabado_por: string;
  origen: string;
  consentimiento: boolean;
  traza: { longitud_m: number; puntos: number } | null;
  estado: string;
  fotogramas: number;
}

/** Videos, fotogramas y revisiones de un punto de estudio. No hay modelo de visión: una persona revisa cada fotograma. */
interface Evidencia {
  videos: VideoRegistrado[];
  n_videos: number;
  fotogramas: number;
  marcados_con_dano: number;
  marcados_sin_dano: number;
  alerta_privacidad: string | null;
  error?: string;
  origen: Origen[];
}

/** POST /api/proyectos/{id}/videos/validar */
export interface ValidacionVideo {
  errores: string[];
  avisos: string[];
  traza: { puntos: number; longitud_m: number; duracion_s: number | null; sin_hora: boolean } | null;
}

/** POST .../videos/{vid}/fotogramas */
export interface ResultadoExtraccion {
  fotogramas: number;
  sin_tramo: number;
  avisos: string[];
}

/** Una revisión hecha por una persona sobre un fotograma: qué daños vio y quién lo revisó. Sin daños = «revisado, sin daño». */
export interface MarcaFotograma {
  danos: { tipo: string; severidad: string }[];
  inspector: string;
  nota: string | null;
  revisado_en: string;
}

/** Un fotograma del recorrido, ubicado con la traza GPS en un tramo (o sin tramo si cae lejos del camino). */
export interface Fotograma {
  frame_id: string;
  dist_m: number;
  t_video_s: number;
  lat: number;
  lon: number;
  tramo_id: string | null;
  distancia_a_via_m: number | null;
  superficie: string | null;
  marca: MarcaFotograma | null;
}

/** GET /api/clases-dano/{superficie} */
export interface ClasesDano {
  clases: { tipo: string; definicion: string; severidad: Record<string, string> }[];
}

/** GET /api/proyectos/{id}/vista?presupuesto=&escenario= : el camino sobre el relieve, hoy y en un escenario con obra. */
export interface VistaCamino {
  disponible: boolean;
  motivo: string | null;
  es_maqueta: boolean;
  escenario: string;
  escenarios: { id: string; nombre: string }[];
  marco: { ancho_m: number; alto_m: number };
  tramos: TramoDeVista[];
  cauces: [number, number][][];
  cruces: { tramo_id: string; x: number; y: number }[];
  relieve: { nx: number; ny: number; dx_m: number; dy_m: number; z: (number | null)[] } | null;
  relieve_motivo: string | null;
  presupuesto: { valor: number; por_defecto: number; saldo: number };
  resumen: {
    tramos: number;
    financiado: number;
    costo_financiado_proyecto: number;
    costo_obras_proyecto: number;
    km: { hoy: Record<string, number>; despues: Record<string, number> };
  };
  limites: string[];
  origen: Origen[];
}

export interface TramoDeVista {
  n: number;
  tramo_id: string;
  km_ini: number;
  km_fin: number;
  geometria: [number, number][];
  indice_condicion: number | null;
  categoria_condicion: string | null;
  categoria_despues: string | null;
  tratamiento_nombre: string | null;
  costo_total: number | null;
  estado_obra: string;
  posicion_en_ranking: number | null;
  prioridad: number | null;
  posicion_red: number | null;
  riesgo: Record<string, number | null>;
  amenaza_deslizamiento: number | null;
  amenaza_inundacion: number | null;
  cruces_cauce: number;
  poblacion_directa: number | null;
  poblacion_acumulada: number | null;
  area_cafe_ha: number | null;
  pendiente_pct: number | null;
}

/** Cobertura de una comunidad respecto de un servicio: dentro del umbral de tiempo, fuera de él, o sin camino por la red hasta el servicio. */
export type EstadoCobertura = "cubierta" | "lejos" | "sin_acceso";

/** Un servicio medido en la zona (escuelas, salud, farmacias…). Sin puntos cargados (`disponible` falso) no se mide: no se supone que falte. */
export interface ServicioZona {
  id: string;
  nombre: string;
  dataset: string;
  tipo: string | null;
  umbral_tiempo_min: number;
  n_puntos: number;
  estado: string;
  fuente: string | null;
  estado_datos: string | null;
  disponible: boolean;
  comunidades_cubiertas?: number;
  comunidades_total?: number;
  pct_poblacion_cubierta?: number | null;
  tiempo_medio_ponderado_min?: number | null;
}

export interface ComunidadZona {
  nombre: string;
  poblacion: number;
  en_area_influencia: boolean;
  /** Minutos por la red hasta el servicio más cercano; null si no hay acceso. Solo trae los servicios medidos. */
  tiempos: Record<string, number | null>;
  estados: Record<string, EstadoCobertura>;
  /** Ids de los servicios que quedan fuera del umbral. */
  brechas: string[];
}

/** GET /api/zona[?proyecto=ID] */
export interface Zona {
  servicios: ServicioZona[];
  comunidades: ComunidadZona[];
  resumen: {
    comunidades: number;
    poblacion: number;
    servicios_medidos: number;
    comunidades_con_todo_cubierto: number;
    brechas_totales: number;
  };
  es_maqueta: boolean;
}

/** GET /api/capas/{comunidades,escuelas,centros_salud,puntos_interes}: puntos en [longitud, latitud]. */
export interface CapaPuntos {
  features: {
    /** `poblacion` solo la traen las comunidades; con el nombre distingue a las que se llaman igual. */
    properties: { nombre: string; poblacion?: number; tipo?: string | null; ficticio?: boolean };
    geometry: { coordinates: [number, number] };
  }[];
}

/** GET /api/normativas: los documentos de apoyo y la trazabilidad (regla → fuente) de cada valor de `config/`. */
export interface Normativas {
  normativas: { id: string; nombre: string; ambito: string; que_es: string; uso_en_sistema: string; donde: string; verificacion: string; refleja?: string[] }[];
  trazabilidad: { ruta: string; elemento: string; estado: string; nota: string; fuente_nombre: string | null }[];
  resumen: { supuesto: number; referenciado: number; decision_usuaria: number };
}

/** Una partida de costo de un tratamiento: la cantidad, el costo unitario y de dónde sale ese costo. */
interface PartidaTramo {
  nombre: string;
  unidad: string;
  cantidad: number;
  costo_unitario: number;
  costo: number;
  regla: string;
  estado_costo: string | null;
  fuente_costo: string | null;
}

/** Cómo contribuye un criterio a la prioridad de un tramo. */
interface AporteCriterio {
  criterio: string;
  nombre: string;
  normalizado: number;
  peso_pct: number;
  aporte: number;
  estado: string | null;
  fuente: string | null;
}

/** GET /api/tramos/{id}: todo lo que se sabe de un tramo (solo lo que el front muestra). */
export interface TramoDetalle {
  propiedades: {
    tramo_id: string;
    carretera_id: string;
    nombre: string;
    km_ini: number;
    km_fin: number;
    longitud_m: number;
    superficie: string;
    municipio: string | null;
    categoria_vial: string | null;
    categoria_vial_coincide: boolean | null;
    prioridad: number;
    prioridad_base: number;
    factor_necesidad: number;
    posicion: number;
    indice_condicion: number | null;
    categoria_condicion: string | null;
    costo_total: number | null;
    riesgo_climatico: number;
    categoria_riesgo: string;
    poblacion_directa: number;
    poblacion_acumulada: number;
    tratamiento_nombre: string | null;
    regimen_mantenimiento: string | null;
    ciclo_anios: number | null;
    beneficio_costo: number | null;
    comunidades: number;
    escuelas: number;
    centros_salud: number;
    area_productiva_ha: number;
    area_cafe_ha: number;
    ramales_conectados: number;
    tramos_dependientes: number;
    tiempo_salud_min: number | null;
    tiempo_origen_min: number | null;
    lluvia_max_24h_mm: number | null;
    pendiente_pct: number | null;
    cruces_cauce: number | null;
  };
  inspeccion: { fecha: string; metodo: string; espesor_grava_cm: number | null } | null;
  danos: { tipo: string; nombre: string | null; severidad: string; extension_pct: number; deduccion: number }[];
  recomendacion: { principal: { regla: string } | null };
  costo: { partidas: PartidaTramo[] };
  riesgo: Record<string, { indice: number; categoria: string }>;
  escenarios: { id: string; nombre: string; estado: string | null; fuente: string | null }[];
  ambiental: {
    nivel: string;
    dictamen: string;
    alertas: { nivel: string; mensaje: string }[];
    areas: { nombre: string; zona: string }[];
    /** null = no hay datos de bosque: no es 0 %. */
    bosque_pct: number | null;
    /** Capas sin datos cuya regla no se evaluó (p. ej. «bosque»). */
    sin_evaluar: string[];
    tramite: { seccion: string; formulario: string; texto: string } | null;
  };
  /** Datos del entorno que no entran en alertas, prioridad ni índices; cada columna con su procedencia. */
  externas: { bosque_pct?: number | null; perdida_bosque_pct?: number | null } | null;
  procedencia_externas: Partial<Record<"bosque_pct" | "perdida_bosque_pct", ProcedenciaExterna>> | null;
  desglose_prioridad: AporteCriterio[];
  ramales: string[];
  comunidades: { nombre: string; poblacion: number; dist_tramo_m: number }[];
}

interface ProcedenciaExterna {
  dataset: string;
  fuente: string;
  fecha_descarga: string | null;
  /** Solo en `cobertura_via`: la vía de la que sale el valor y el ancho a cada lado de su eje. */
  entorno_id?: string;
  buffer_via_m?: number | null;
}

/** Un criterio de la priorización con el peso que se usa y de dónde sale. */
interface CriterioPeso {
  id: string;
  nombre: string;
  peso: number;
  peso_pct: number;
  estado: string | null;
  fuente: string | null;
}

/** POST /api/priorizacion */
export interface Priorizacion {
  criterios: CriterioPeso[];
  escenario: string;
  presupuesto: number;
  metodo: string;
  resumen: { candidatos: number; financiados: number; costo_candidatos: number; costo_financiado: number; saldo: number; km_financiados: number };
  rutinario: { tramos: number; km: number; costo_anual: number };
  sin_inspeccion: string[];
  ranking: {
    posicion: number;
    tramo_id: string;
    nombre: string;
    indice_condicion: number | null;
    categoria_condicion: string | null;
    tratamiento_nombre: string | null;
    costo_total: number;
    costo_acumulado: number;
    financiado: boolean;
    puntaje: number;
    poblacion_acumulada: number;
    nivel_ambiental: string;
    beneficio_costo: number | null;
  }[];
}

/** GET /api/mantenimiento: el plan de conservación de toda la red. */
export interface MantenimientoRed {
  resumen_red: { conservacion_anual_equivalente: number };
  plan: {
    presupuesto: number;
    necesidad_conservacion: number;
    cobertura_pct: number;
    brecha: number;
    rutinario: { tramos: number; financiados: number };
    periodico: {
      tramos: number;
      financiados: number;
      lista: { tramo_id: string; tratamiento_nombre: string; costo_total: number; ciclo_anios: number; financiado: boolean }[];
    };
    capital_fuera_de_conservacion: { costo: number };
  };
  sin_historial: string;
}

interface IndicadorMunicipio {
  id: string;
  nombre: string;
  valor: number;
  normalizado: number;
  anio: number | null;
}

/** Un municipio en el cálculo de vulnerabilidad. */
export interface MunicipioVulnerable {
  codigo: string;
  municipio: string;
  departamento: string;
  poblacion: number;
  vulnerabilidad: number;
  categoria: string;
  posicion: number;
  posicion_p05: number;
  posicion_p95: number;
  frecuencia_top_n: number;
  prioridad_vial: number;
  posicion_vial: number;
  factor_vulnerabilidad: number;
  factor_brecha: number;
  factor_costo_eficiencia: number;
  costo_disponible: boolean;
  personas_por_millon_hnl: number | null;
  confianza_datos_pct: number | null;
  tramos_en_sistema: number;
  desglose: { dimension: string; nombre: string; puntaje: number; peso_pct: number; aporte: number; indicadores: IndicadorMunicipio[] }[];
}

/** POST /api/vulnerabilidad */
export interface Vulnerabilidad {
  escenario: string;
  metodo: string;
  dimensiones: { id: string; nombre: string; peso: number; estado: string | null; fuente: string | null; indicadores: { nombre: string }[] }[];
  categorias: { nombre: string; min: number; color: string }[];
  sensibilidad: {
    simulaciones: number;
    variacion_pesos: number;
    top_n: number;
    solapamiento_top_n_medio: number;
    correlacion_rangos_media: number;
    robustos_top_n: string[];
    inestables_top_n: string[];
    metodo_alterno: string;
    solapamiento_top_n_metodo_alterno: number;
  };
  avisos: string[];
  calidad_datos: {
    anio_actual: number;
    antiguedad_max_anios: number;
    indicadores_configurados: number;
    indicadores_recientes: number;
    anio_mas_antiguo: number | null;
    confianza_media_pct: number | null;
    hay_tabla_de_anios: boolean;
    por_indicador: { campo: string; nombre: string; anio: number | null; reciente: boolean; municipios_con_dato: number; nota: string | null }[];
  };
  comparacion_inform:
    | { disponible: false; motivo: string }
    | {
        disponible: true;
        referencia: string;
        referencias: Record<string, string>;
        n_comun: number;
        sin_pareja_nuestra: number;
        sin_pareja_inform: number;
        correlacion_rangos: number;
        top_n: number;
        solapamiento_top_n: number;
        coinciden_top_n: string[];
        solo_nuestro: string[];
        solo_inform: string[];
        mayores_diferencias: { codigo: string; municipio: string; pos_nuestra: number; pos_inform: number }[];
        lectura: string;
        estado_datos: string;
      };
  resumen: { municipios: number; poblacion_muy_alta_o_alta: number; municipios_con_red_inventariada: number };
  municipios: MunicipioVulnerable[];
  enlace_red: Record<
    string,
    { tramos: number; km: number; costo_total: number; indice_condicion_medio: number | null; tramos_prioritarios: { tramo_id: string; tratamiento_nombre: string | null; prioridad: number }[] }
  >;
  geojson: { features: { properties: Record<string, number | string | null> & { codigo: string }; geometry: { type: string; coordinates: unknown } }[] };
}

/** GET /api/inventario */
export interface Inventario {
  internos: {
    id: string;
    nombre: string;
    modulos: string[];
    opcional: boolean;
    estado: string;
    registros: number;
    errores_real: string[];
    archivo_real_rechazado: string | null;
    carpeta_real: string;
    geometria: string | null;
    columnas: { nombre: string; descripcion?: string; requerido?: boolean; valores?: string[] }[];
    nota: string | null;
    fuentes: { id: string; nombre: string }[];
  }[];
  fuentes: {
    id: string;
    nombre: string;
    prioridad: string;
    oficial: { institucion: string; como: string; url: string | null; verificacion: string };
    alternativas: { nombre: string; url: string | null; verificacion: string }[];
    formato: string;
    escala: string;
    licencia: string;
    notas: string;
  }[];
  gee: { licencia: string; verificacion_licencia: string; limites: string; colecciones: { id: string; tema: string; resolucion: string; uso: string; verificacion: string }[] };
  resumen: { REAL: number; MAQUETA: number; FALTANTE: number };
}

/** GET /api/capas/{nombre}: una capa de contexto del territorio (puntos, líneas o superficies) con sus atributos. */
export interface CapaGeo {
  features: { properties: Record<string, string | number | boolean | null>; geometry: { type: string; coordinates: unknown } }[];
}

type Punto2D = [number, number];

/** Una medida o supuesto con su procedencia. */
interface ConOrigen {
  estado: string;
  fuente: string | null;
  nota: string;
}

/** GET /api/secciones: los tramos que tienen terreno (DEM) para dibujar su sección. */
export interface SeccionesDisponibles {
  disponible: boolean;
  motivo?: string;
  total_tramos: number;
  dem?: { archivo: string; resolucion_m: number; estado: string; fuente?: string; experimental?: boolean };
  tramos: { tramo_id: string; nombre: string; carretera_id: string; km_ini: number; km_fin: number }[];
}

/** Una sección típica del Manual (medidas en metros). */
interface SeccionDelManual extends ConOrigen {
  id: string;
  nombre: string;
  carriles: number;
  carril_m: number;
  hombro_m: number;
  bombeo_pct_rango: [number, number];
  pendiente_hombro_pct: number;
  cuneta_ancho_m: number;
  retiro_m: number;
  referencia: string;
}

/** Lo que se calcula de una sección puesta sobre el terreno en un punto del tramo. */
interface EstacionSeccion {
  superficie: Punto2D[];
  movimiento: Punto2D[];
  zonas: { tipo: "corte" | "relleno"; anillo: Punto2D[]; area_m2: number }[];
  balasto_cm: number;
  corte_m2: number;
  relleno_m2: number;
  huella_m: number;
  ancho_franja_m: number;
  ancho_corona_m: number;
  lados: { lado: "izquierdo" | "derecho"; tipo: "corte" | "relleno"; cuneta: boolean; pie_m: number; truncado: boolean }[];
  avisos: string[];
}

/** GET /api/tramos/{id}/seccion?pos=: la sección de cada escenario sobre el terreno del DEM, y el movimiento de tierra estimado del tramo. */
export interface SeccionTramo {
  tramo_id: string;
  disponible: boolean;
  motivo?: string;
  secciones: SeccionDelManual[];
  supuestos: Record<string, ConOrigen & { valor?: number; profundidad_m?: number; talud_lado_via_hv?: number; corte_hv?: number; relleno_hv?: number; semiancho_m?: number; estacion_cada_m?: number }>;
  dem?: { archivo: string; resolucion_m: number; estado: string; fuente?: string; experimental?: boolean };
  largo_m?: number;
  pos_m?: number;
  terreno?: Punto2D[];
  pendiente_transversal_pct?: number;
  estaciones_sin_dato?: number;
  avisos?: string[];
  escenarios?: {
    id: string;
    nombre: string;
    seccion_id: string;
    seccion_nombre: string;
    estado: string;
    fuente: string | null;
    nota: string;
    estacion: EstacionSeccion;
    tramo: { largo_cubierto_m: number; estaciones: number; estaciones_truncadas: number; corte_m3: number; relleno_m3: number; balasto_m3: number; huella_max_m: number; franja_max_m: number };
  }[];
}
