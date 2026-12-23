import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router-dom";
import { useApi } from "../../api/client";
import { EntornoVia } from "./EntornoVia";
import { useMeta } from "../../api/meta";
import type { CapaGeo, TramoDetalle, Tramos } from "../../api/types";
import { lempiras, nf } from "../../lib/format";
import { anillosDe, trazosDe } from "../../lib/geo";
import { termino } from "../../lib/termino";
import { Boton } from "../../ui/Boton";
import { CampoLista } from "../../ui/Campos";
import { ControlCapas, type GrupoControl } from "../../ui/ControlCapas";
import { Cargando } from "../../ui/Cargando";
import { DataTable } from "../../ui/DataTable";
import { Leyenda } from "../../ui/Leyenda";
import { LinkButton } from "../../ui/LinkButton";
import { type LineaMapa, MapView, type PoligonoMapa, type PuntoMapa } from "../../ui/MapView";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { TituloPanel } from "../../ui/Page";
import { PanelFlotante } from "../../ui/PanelFlotante";
import { Panel } from "../../ui/Panel";
import { Procedencia } from "../../ui/Procedencia";
import { COLOR_AMBIENTAL, RAMPA, colorRampa, useColorAgua } from "../../ui/serie";
import { useEstiloCapa } from "../../ui/simbologia";
import { Selector } from "../../ui/Selector";
import { SplitView } from "../../ui/SplitView";
import { StatList } from "../../ui/StatList";

const MODOS = ["prioridad", "condicion", "riesgo", "ambiental"] as const;
type Modo = (typeof MODOS)[number];
const SIN_DATO = "#8a8886";

/** Capas de contexto que se pueden poner bajo los tramos, por grupo. Cada una pide su GeoJSON solo cuando se enciende. */
const GRUPOS = ["poblacion", "territorio", "riesgo"] as const;
// Grosor de los cauces en el mapa (px): el río se distingue de la quebrada por el grosor, no solo por el nombre.
const GROSOR_RIO = 3.5;
const GROSOR_QUEBRADA = 1.5;

const CAPAS = [
  { id: "comunidades", tipo: "puntos", grupo: "poblacion", inicial: true },
  { id: "localidades", tipo: "puntos", grupo: "poblacion", inicial: true },
  { id: "escuelas", tipo: "puntos", grupo: "poblacion", inicial: true },
  { id: "centros_salud", tipo: "puntos", grupo: "poblacion", inicial: true },
  { id: "puntos_interes", tipo: "puntos", grupo: "poblacion", inicial: false },
  { id: "otros_lugares", tipo: "puntos", grupo: "poblacion", inicial: false },
  { id: "limites_admin", tipo: "superficies", grupo: "territorio", inicial: false },
  { id: "areas_protegidas", tipo: "superficies", grupo: "territorio", inicial: true },
  { id: "bosque", tipo: "superficies", grupo: "territorio", inicial: false },
  { id: "zonas_productivas", tipo: "superficies", grupo: "territorio", inicial: false },
  { id: "amenazas", tipo: "superficies", grupo: "riesgo", inicial: false },
  { id: "cauces", tipo: "lineas", grupo: "riesgo", inicial: true },
] as const;

const texto = (v: string | number | boolean | null | undefined) => (v === null || v === undefined ? "" : String(v));

function DetalleTramo({ d, alCerrar }: { d: TramoDetalle; alCerrar: () => void }) {
  const { t } = useTranslation();
  const p = d.propiedades;
  const amb = d.ambiental;
  return (
    <>
      <Panel titulo={`${p.tramo_id} · ${p.nombre}`}>
        <Nota>
          {t("mapa.detalle.ubicacion", { ini: nf(p.km_ini, 1), fin: nf(p.km_fin, 1), m: nf(p.longitud_m), superficie: termino(p.superficie), municipio: p.municipio ?? "—" })}
        </Nota>
        {p.categoria_vial && (
          <Nota>
            {t("mapa.detalle.categoriaVial", { categoria: termino(p.categoria_vial) })}
            {p.categoria_vial_coincide === false ? ` · ${t("mapa.detalle.revisar")}` : ""}
          </Nota>
        )}
        <StatList
          datos={[
            { etiqueta: t("mapa.detalle.prioridad"), valor: t("mapa.detalle.valorPosicion", { v: nf(p.prioridad, 1), n: nf(p.posicion) }) },
            { etiqueta: t("mapa.detalle.condicion"), valor: `${nf(p.indice_condicion, 1)} · ${termino(p.categoria_condicion ?? "sin_dato")}` },
            { etiqueta: t("mapa.detalle.costo"), valor: lempiras(p.costo_total) },
            { etiqueta: t("mapa.detalle.riesgo"), valor: `${nf(p.riesgo_climatico, 1)} · ${termino(p.categoria_riesgo)}` },
            { etiqueta: t("mapa.detalle.beneficiarios"), valor: `${nf(p.poblacion_directa)} / ${nf(p.poblacion_acumulada)}` },
            { etiqueta: t("mapa.detalle.ambiental"), valor: amb.sin_evaluar.length && amb.nivel !== "sin_evaluar" ? `${termino(amb.nivel)} · ${t("comun.incompleto")}` : termino(amb.nivel) },
          ]}
        />
        <div>
          <Boton onClick={alCerrar}>{t("mapa.detalle.cerrar")}</Boton>
          <LinkButton tono="discreto" to={`/red/secciones?tramo=${encodeURIComponent(p.tramo_id)}`}>
            {t("mapa.detalle.verSeccion")}
          </LinkButton>
        </div>
      </Panel>

      <Panel titulo={t("mapa.detalle.panelCondicion")}>
        {d.inspeccion ? (
          <>
            <Nota>
              {t("mapa.detalle.inspeccion", { fecha: d.inspeccion.fecha, metodo: d.inspeccion.metodo.replace("_", " ") })}
              {d.inspeccion.espesor_grava_cm !== null ? ` · ${t("mapa.detalle.grava", { n: nf(d.inspeccion.espesor_grava_cm, 1) })}` : ""}
            </Nota>
            <DataTable
              etiqueta={t("mapa.detalle.panelCondicion")}
              filas={d.danos}
              clave={(x) => `${x.tipo}-${x.severidad}`}
              columnas={[
                { titulo: t("mapa.detalle.colDano"), celda: (x) => x.nombre ?? x.tipo },
                { titulo: t("mapa.detalle.colSeveridad"), celda: (x) => termino(x.severidad) },
                { titulo: t("mapa.detalle.colExtension"), numerica: true, celda: (x) => t("mapa.detalle.porcentaje", { n: nf(x.extension_pct, 1) }) },
                { titulo: t("mapa.detalle.colDeduccion"), numerica: true, celda: (x) => `−${nf(x.deduccion, 1)}` },
              ]}
            />
          </>
        ) : (
          <Notice intent="warning">{t("mapa.detalle.sinInspeccion")}</Notice>
        )}
      </Panel>

      <Panel titulo={t("mapa.detalle.panelTratamiento")}>
        {d.recomendacion.principal ? (
          <>
            <Nota>{t("mapa.detalle.tratamiento", { nombre: p.tratamiento_nombre ?? "—", regla: d.recomendacion.principal.regla })}</Nota>
            <DataTable
              etiqueta={t("mapa.detalle.panelTratamiento")}
              filas={d.costo.partidas}
              clave={(x) => x.nombre}
              columnas={[
                { titulo: t("mapa.detalle.colPartida"), celda: (x) => x.nombre },
                { titulo: t("mapa.detalle.colCantidad"), celda: (x) => t("mapa.detalle.cantidad", { n: nf(x.cantidad, 2), unidad: x.unidad, unitario: lempiras(x.costo_unitario) }) },
                { titulo: t("mapa.detalle.colCosto"), numerica: true, celda: (x) => lempiras(x.costo) },
                { titulo: t("mapa.detalle.colOrigen"), celda: (x) => <Procedencia estado={x.estado_costo} fuente={x.fuente_costo} /> },
              ]}
            />
            <Nota>
              {p.regimen_mantenimiento
                ? p.ciclo_anios
                  ? t("mapa.detalle.regimenCiclo", { regimen: termino(p.regimen_mantenimiento), n: nf(p.ciclo_anios) })
                  : t("mapa.detalle.regimenCapital", { regimen: termino(p.regimen_mantenimiento) })
                : ""}{" "}
              {t("mapa.detalle.beneficioCosto", { n: nf(p.beneficio_costo, 2) })}
            </Nota>
          </>
        ) : (
          <Nota>{t("mapa.detalle.sinRecomendacion")}</Nota>
        )}
      </Panel>

      <Panel titulo={t("mapa.detalle.panelImpacto")}>
        <StatList
          datos={[
            { etiqueta: t("mapa.detalle.comunidades"), valor: nf(p.comunidades) },
            { etiqueta: t("mapa.detalle.servicios"), valor: `${nf(p.escuelas)} / ${nf(p.centros_salud)}` },
            { etiqueta: t("mapa.detalle.productiva"), valor: t("mapa.detalle.productivaValor", { a: nf(p.area_productiva_ha), b: nf(p.area_cafe_ha) }) },
            { etiqueta: t("mapa.detalle.ramales"), valor: `${nf(p.ramales_conectados)}${d.ramales.length ? ` · ${d.ramales.join(", ")}` : ""}` },
            { etiqueta: t("mapa.detalle.dependientes"), valor: nf(p.tramos_dependientes) },
            { etiqueta: t("mapa.detalle.tiempos"), valor: t("mapa.detalle.tiemposValor", { a: nf(p.tiempo_salud_min), b: nf(p.tiempo_origen_min) }) },
          ]}
        />
        <Nota>{t("mapa.detalle.comunidadesCercanas")}</Nota>
        <DataTable
          etiqueta={t("mapa.detalle.comunidadesCercanas")}
          filas={d.comunidades}
          clave={(c) => c.nombre}
          columnas={[
            { titulo: t("mapa.detalle.colComunidad"), celda: (c) => c.nombre },
            { titulo: t("mapa.detalle.colHabitantes"), numerica: true, celda: (c) => nf(c.poblacion) },
            { titulo: t("mapa.detalle.colDistancia"), numerica: true, celda: (c) => t("mapa.detalle.metros", { n: nf(c.dist_tramo_m) }) },
          ]}
        />
      </Panel>

      <Panel titulo={t("mapa.detalle.panelRiesgo")}>
        <DataTable
          etiqueta={t("mapa.detalle.panelRiesgo")}
          filas={d.escenarios}
          clave={(e) => e.id}
          columnas={[
            { titulo: t("mapa.detalle.colEscenario"), celda: (e) => e.nombre },
            { titulo: t("mapa.detalle.colIndice"), numerica: true, celda: (e) => nf(d.riesgo[e.id]?.indice, 1) },
            { titulo: t("mapa.detalle.colCategoria"), celda: (e) => termino(d.riesgo[e.id]?.categoria ?? "sin_dato") },
            { titulo: t("mapa.detalle.colOrigen"), celda: (e) => <Procedencia estado={e.estado} fuente={e.fuente} /> },
          ]}
        />
        <Nota>{t("mapa.detalle.riesgoNota", { via: p.carretera_id, lluvia: nf(p.lluvia_max_24h_mm), pendiente: nf(p.pendiente_pct, 1), cruces: nf(p.cruces_cauce) })}</Nota>
      </Panel>

      <Panel titulo={t("mapa.detalle.panelAmbiental")}>
        <Notice intent={amb.nivel === "bajo" ? "info" : "warning"}>{amb.dictamen}</Notice>
        {amb.sin_evaluar.length > 0 && <Notice intent="warning">{t("comun.sinEvaluar", { capas: amb.sin_evaluar.map((c) => t(`mapa.capas.${c}`)).join(", ") })}</Notice>}
        {amb.tramite && <Nota>{t("mapa.detalle.tramite", { seccion: amb.tramite.seccion, formulario: amb.tramite.formulario, texto: amb.tramite.texto })}</Nota>}
        {amb.alertas.map((a) => (
          <Notice key={a.mensaje} intent="warning">
            {a.mensaje}
          </Notice>
        ))}
        <Nota>
          {amb.bosque_pct == null ? t("mapa.detalle.bosqueSinDato") : t("mapa.detalle.bosque", { n: nf(amb.bosque_pct) })}
          {amb.areas.length > 0 ? ` · ${amb.areas.map((a) => `${a.nombre} (${a.zona})`).join(", ")}` : ""}. {t("mapa.detalle.noEsLegal")}
        </Nota>
        <EntornoVia d={d} />
      </Panel>

      <Panel titulo={t("mapa.detalle.panelPrioridad")}>
        <DataTable
          etiqueta={t("mapa.detalle.panelPrioridad")}
          filas={d.desglose_prioridad}
          clave={(c) => c.criterio}
          columnas={[
            { titulo: t("mapa.detalle.colCriterio"), celda: (c) => c.nombre },
            { titulo: t("mapa.detalle.colPeso"), numerica: true, celda: (c) => t("mapa.detalle.porcentaje", { n: nf(c.peso_pct) }) },
            { titulo: t("mapa.detalle.colAporte"), numerica: true, celda: (c) => `+${nf(c.aporte, 1)}` },
            { titulo: t("mapa.detalle.colOrigen"), celda: (c) => <Procedencia estado={c.estado} fuente={c.fuente} /> },
          ]}
        />
        <Nota>{t("mapa.detalle.formula", { base: nf(p.prioridad_base, 1), factor: nf(p.factor_necesidad, 2), total: nf(p.prioridad, 1) })}</Nota>
      </Panel>
    </>
  );
}

/** Vista «Mapa» de la red general: todos los tramos coloreados por prioridad, condición, riesgo o tamizaje, con capas de contexto y el detalle de cada tramo. */
export function Mapa() {
  const { t } = useTranslation();
  const meta = useMeta();
  const estilo = useEstiloCapa();
  const agua = useColorAgua();
  const [parametros, setParametros] = useSearchParams();
  const elegido = parametros.get("tramo");
  const [modo, setModo] = useState<Modo>("prioridad");
  const [escenario, setEscenario] = useState<string | null>(null);
  const [activas, setActivas] = useState<ReadonlySet<string>>(new Set(CAPAS.filter((c) => c.inicial).map((c) => c.id)));
  const red = useApi<Tramos>("/api/tramos");
  const detalle = useApi<TramoDetalle>(elegido ? `/api/tramos/${encodeURIComponent(elegido)}` : null);
  // Una llamada por capa, siempre en el mismo orden; sin encender no pide nada.
  // Una capa sin datos cargados (p. ej. centros de salud) se muestra apagada y dicho con palabras; no se pide ni se dibuja vacía.
  const sinDatos = new Set(meta.datos?.datasets_faltantes ?? []);
  const encendida = (id: string) => activas.has(id) && !sinDatos.has(id);
  const capas = CAPAS.map((c) => useApi<CapaGeo>(encendida(c.id) ? `/api/capas/${c.id}` : null));

  const maximo = useMemo(() => Math.max(1, ...(red.datos?.features ?? []).map((f) => f.properties.prioridad)), [red.datos]);

  const error = meta.error ?? red.error;
  if (error) return <Notice intent="error">{t("mapa.error", { error })}</Notice>;
  if (!red.datos || !meta.datos) return <Cargando />;
  const m = meta.datos;
  const esc = escenario ?? m.escenarios[0]?.id ?? "";

  const colorDe = (p: Tramos["features"][number]["properties"]): string => {
    if (modo === "prioridad") return colorRampa(p.prioridad / maximo);
    if (modo === "condicion") return m.categorias_condicion.find((c) => c.nombre === p.categoria_condicion)?.color ?? SIN_DATO;
    if (modo === "riesgo") {
      const v = p[`riesgo_${esc}`];
      return m.categorias_riesgo.find((c) => v >= c.min)?.color ?? SIN_DATO;
    }
    return COLOR_AMBIENTAL[p.nivel_ambiental] ?? SIN_DATO;
  };

  const tramos: LineaMapa[] = red.datos.features.map((f) => ({
    id: f.properties.tramo_id,
    nombre: t("mapa.tooltip", { id: f.properties.tramo_id, nombre: f.properties.nombre, p: nf(f.properties.prioridad, 1), n: nf(f.properties.posicion) }),
    rotulo: f.properties.tramo_id,
    color: colorDe(f.properties),
    estado: f.properties.tramo_id === elegido ? "activo" : "normal",
    trazos: [f.geometry.coordinates],
  }));

  /** Atributos que se muestran al pasar el cursor por un elemento de cada capa. */
  const detalleDe = (capa: string, p: Record<string, string | number | boolean | null>): string[] => {
    if (capa === "comunidades") {
      const base = [t("mapa.capaHabitantes", { n: nf(Number(p.poblacion)) })];
      return p.en_area_influencia
        ? [...base, t("mapa.capaTiempos", { salud: nf(Number(p.tiempo_salud_min)), escuela: nf(Number(p.tiempo_escuela_min)) })]
        : [...base, t("mapa.capaFueraDeInfluencia")];
    }
    if (capa === "localidades") {
      return p.poblacion === null || p.poblacion === undefined
        ? [t("mapa.capaLocalidadSinPoblacion")]
        : [t("mapa.capaLocalidadPoblacion", { n: nf(Number(p.poblacion)), fuente: texto(p.poblacion_fuente) || t("procedencia.sinFuente") })];
    }
    if (capa === "otros_lugares") return [t("mapa.capaOtroLugar", { categoria: texto(p.categoria), confianza: nf(Number(p.confianza), 2) })];
    if (capa === "areas_protegidas") return [t("mapa.capaZona", { zona: texto(p.zona) })];
    if (capa === "amenazas") return [t("mapa.capaAmenaza", { tipo: texto(p.tipo), nivel: texto(p.nivel) })];
    if (capa === "zonas_productivas") return [texto(p.cultivo)].filter(Boolean);
    return [texto(p.nivel || p.tipo)].filter(Boolean);
  };

  const puntos: PuntoMapa[] = [];
  const superficies: PoligonoMapa[] = [];
  const rios: LineaMapa[] = [];
  CAPAS.forEach((c, i) => {
    const datos = capas[i].datos;
    if (!datos || !encendida(c.id)) return;
    datos.features.forEach((f, j) => {
      const id = `${c.id}-${j}`;
      const nombre = texto(f.properties.nombre) || t(`mapa.capas.${c.id}`);
      if (c.tipo === "puntos" && f.geometry.type === "Point") {
        const [lon, lat] = f.geometry.coordinates as [number, number];
        const { forma, color } = estilo(c.id);
        puntos.push({ id, nombre, detalle: detalleDe(c.id, f.properties), lat, lon, color, forma, radio: c.id === "comunidades" ? Math.max(3.5, Math.sqrt(Number(f.properties.poblacion)) / 5.5) : 5 });
      } else if (c.tipo === "superficies") {
        superficies.push({ id, nombre, detalle: detalleDe(c.id, f.properties), anillos: anillosDe(f.geometry), color: estilo(c.id).color, relleno: c.id === "limites_admin" ? 0 : 0.2, punteado: c.id === "limites_admin" || f.properties.zona !== "nucleo" });
      } else if (c.tipo === "lineas") {
        // El `orden` de los cauces es un supuesto (1 = río, 2 = quebrada; no es el orden hidrológico): solo decide el grosor.
        rios.push({ id, nombre, rotulo: nombre, color: agua, estado: "normal", fina: true, grosor: Number(f.properties.orden) === 1 ? GROSOR_RIO : GROSOR_QUEBRADA, trazos: trazosDe(f.geometry) });
      }
    });
  });

  const leyendaModo =
    modo === "prioridad"
      ? [
          { etiqueta: t("mapa.leyenda.prioridadBaja"), color: RAMPA[0] },
          { etiqueta: t("mapa.leyenda.prioridadAlta"), color: RAMPA[RAMPA.length - 1] },
        ]
      : modo === "condicion"
        ? [...m.categorias_condicion.map((c) => ({ etiqueta: t("mapa.leyenda.desde", { nombre: termino(c.nombre), min: nf(c.min) }), color: c.color })), { etiqueta: t("mapa.leyenda.sinInspeccion") }]
        : modo === "riesgo"
          ? m.categorias_riesgo.map((c) => ({ etiqueta: t("mapa.leyenda.desde", { nombre: termino(c.nombre), min: nf(c.min) }), color: c.color }))
          : [...Object.entries(COLOR_AMBIENTAL).map(([nivel, c]) => ({ etiqueta: termino(nivel), color: c })), { etiqueta: termino("sin_evaluar") }];
  const cerrar = () => setParametros({}, { replace: true });

  const grupos: GrupoControl[] = GRUPOS.map((g) => ({
    titulo: t(`mapa.grupos.${g}`),
    capas: CAPAS.filter((c) => c.grupo === g).map((c) => ({ id: c.id, etiqueta: t(`mapa.capas.${c.id}`), marcada: encendida(c.id), sinDatos: sinDatos.has(c.id), ...estilo(c.id) })),
  }));
  const cambiarCapa = (id: string, marcada: boolean) => setActivas((antes) => new Set(marcada ? [...antes, id] : [...antes].filter((x) => x !== id)));
  const controles = (
    <>
      <TituloPanel />
      <ControlCapas
      titulo={t("mapa.panelCapas")}
      grupos={grupos}
      textoSinDatos={t("mapa.control.sinDatos")}
      textoTodas={t("mapa.control.todas")}
      textoNinguna={t("mapa.control.ninguna")}
      onCambio={cambiarCapa}
      onTodas={(marcada) => setActivas(new Set(marcada ? CAPAS.filter((c) => !sinDatos.has(c.id)).map((c) => c.id) : []))}
    />
    </>
  );
  // La lista es la vía con teclado para elegir un tramo: el mapa nunca es la única forma de hacerlo.
  const elegirTramo = (id: string) => (id ? setParametros({ tramo: id }, { replace: true }) : cerrar());
  const controlesAbajo = (
    <>
      <PanelFlotante titulo={t("mapa.panelTramo")} abierto={false}>
        <CampoLista
          etiqueta={t("mapa.tramo")}
          vacio={t("mapa.tramoVacio")}
          valor={elegido ?? ""}
          onCambio={elegirTramo}
          opciones={tramos.map((x) => ({ valor: x.id, etiqueta: x.nombre }))}
        />
      </PanelFlotante>
    <PanelFlotante titulo={t("mapa.panelColor")}>
      <Selector etiqueta={t("mapa.colorear")} valor={modo} onCambio={(v) => setModo(v as Modo)} opciones={MODOS.map((x) => ({ valor: x, etiqueta: t(`mapa.modos.${x}`) }))} />
      {modo === "riesgo" && <CampoLista etiqueta={t("mapa.escenario")} valor={esc} onCambio={setEscenario} opciones={m.escenarios.map((e) => ({ valor: e.id, etiqueta: e.nombre }))} />}
      <Leyenda items={leyendaModo} />
      {modo === "ambiental" && <Nota>{t("mapa.leyenda.noEsLegal")}</Nota>}
    </PanelFlotante>
    </>
  );

  return (
    <SplitView
      lateral={
        elegido ? (
          <>
            {capas.some((c) => c.error) && <Notice intent="warning">{t("mapa.errorCapas")}</Notice>}
            {detalle.error && <Notice intent="error">{t("mapa.errorTramo", { error: detalle.error })}</Notice>}
            {!detalle.datos && !detalle.error && <Cargando />}
            {detalle.datos && <DetalleTramo d={detalle.datos} alCerrar={cerrar} />}
          </>
        ) : undefined
      }
      principal={
        <MapView
          descripcion={t("mapa.descripcion")}
          limites={m.limites}
          fondo={[]}
          lineas={[...rios, ...tramos]}
          puntos={puntos}
          poligonos={superficies}
          enfocar={elegido}
          onElegir={(id) => setParametros({ tramo: id }, { replace: true })}
          marcador={{ lat: m.origen.lat, lon: m.origen.lon }}
          controles={controles}
          controlesAbajo={controlesAbajo}
          pie={t("mapa.pie", { origen: m.origen.nombre })}
        />
      }
    />
  );
}
