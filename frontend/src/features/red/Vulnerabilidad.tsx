import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useApiPost } from "../../api/client";
import { useMeta } from "../../api/meta";
import type { Limites, MunicipioVulnerable, Vulnerabilidad as Calculo } from "../../api/types";
import { nf } from "../../lib/format";
import { anillosDe, limitesDe } from "../../lib/geo";
import { capitalizar, termino } from "../../lib/termino";
import { Boton } from "../../ui/Boton";
import { CampoDeslizador, CampoLista } from "../../ui/Campos";
import { Cargando } from "../../ui/Cargando";
import { DataTable } from "../../ui/DataTable";
import { Desplegable } from "../../ui/Desplegable";
import { FilaDeCampos } from "../../ui/Formulario";
import { LinkButton } from "../../ui/LinkButton";
import { MapView, type PoligonoMapa } from "../../ui/MapView";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Panel } from "../../ui/Panel";
import { Procedencia } from "../../ui/Procedencia";
import { RAMPA, colorRampa } from "../../ui/serie";
import { SplitView } from "../../ui/SplitView";
import { StatList } from "../../ui/StatList";

const METODOS = ["media_ponderada", "geometrica"] as const;
const CANTIDADES = ["10", "25", "50", "100"];
const MODO_PRINCIPAL = "vulnerabilidad";

/** Valor de un municipio en la capa elegida: el índice, una dimensión, la prioridad vial o la estabilidad del ranking. */
const valorDe = (propiedades: Record<string, number | string | null>, modo: string): number | null => {
  const v = propiedades[modo];
  return typeof v === "number" ? v : null;
};

/** El año de un dato; sin año se dice, no se oculta. */
const anioTexto = (anio: number | null, sinAnio: string) => (anio === null ? sinAnio : String(anio));

function Detalle({ m, calculo, nombre }: { m: MunicipioVulnerable; calculo: Calculo; nombre: (codigo: string) => string }) {
  const { t } = useTranslation();
  const red = calculo.enlace_red[m.codigo];
  const q = calculo.calidad_datos;
  return (
    <Panel titulo={`${m.municipio} · ${capitalizar(termino(m.categoria))}`}>
      <Nota>{t("vulnerabilidad.detalle.ubicacion", { departamento: m.departamento, n: nf(m.poblacion) })}</Nota>
      <StatList
        datos={[
          { etiqueta: t("vulnerabilidad.detalle.vulnerabilidad"), valor: t("vulnerabilidad.detalle.valorPosicion", { v: nf(m.vulnerabilidad, 1), n: nf(m.posicion) }) },
          { etiqueta: t("vulnerabilidad.detalle.prioridadVial"), valor: t("vulnerabilidad.detalle.valorPosicion", { v: nf(m.prioridad_vial, 1), n: nf(m.posicion_vial) }) },
          { etiqueta: t("vulnerabilidad.detalle.estabilidad"), valor: t("vulnerabilidad.detalle.enElTop", { n: nf(m.frecuencia_top_n * 100) }) },
          { etiqueta: t("vulnerabilidad.detalle.rango"), valor: `${nf(m.posicion_p05)}–${nf(m.posicion_p95)}` },
          ...(q.hay_tabla_de_anios ? [{ etiqueta: t("vulnerabilidad.detalle.confianza"), valor: t("vulnerabilidad.porcentaje", { n: nf(m.confianza_datos_pct) }) }] : []),
        ]}
      />
      <Nota>{t("vulnerabilidad.detalle.porQue")}</Nota>
      <DataTable
        etiqueta={t("vulnerabilidad.detalle.porQue")}
        filas={m.desglose}
        clave={(d) => d.dimension}
        columnas={[
          { titulo: t("vulnerabilidad.detalle.colDimension"), celda: (d) => d.nombre },
          { titulo: t("vulnerabilidad.detalle.colPeso"), numerica: true, celda: (d) => t("vulnerabilidad.porcentaje", { n: nf(d.peso_pct) }) },
          { titulo: t("vulnerabilidad.detalle.colPuntaje"), numerica: true, celda: (d) => nf(d.puntaje) },
          { titulo: t("vulnerabilidad.detalle.colAporte"), numerica: true, celda: (d) => `+${nf(d.aporte, 1)}` },
        ]}
      />
      <Desplegable
        elementos={m.desglose.map((d) => ({
          id: d.dimension,
          titulo: t("vulnerabilidad.detalle.indicadores", { nombre: d.nombre }),
          contenido: (
            <DataTable
              etiqueta={d.nombre}
              filas={d.indicadores}
              clave={(i) => i.id}
              columnas={[
                { titulo: t("vulnerabilidad.detalle.colIndicador"), celda: (i) => i.nombre },
                { titulo: t("vulnerabilidad.detalle.colAnio"), celda: (i) => (q.hay_tabla_de_anios ? anioTexto(i.anio, t("vulnerabilidad.sinAnio")) : "—") },
                { titulo: t("vulnerabilidad.detalle.colValor"), numerica: true, celda: (i) => `${nf(i.valor, 1)} (${nf(i.normalizado * 100)}/100)` },
              ]}
            />
          ),
        }))}
      />
      <StatList
        datos={[
          { etiqueta: t("vulnerabilidad.detalle.factorVuln"), valor: nf(m.factor_vulnerabilidad, 2) },
          { etiqueta: t("vulnerabilidad.detalle.factorBrecha"), valor: nf(m.factor_brecha, 2) },
          {
            etiqueta: m.costo_disponible ? t("vulnerabilidad.detalle.factorCosto", { n: nf(m.personas_por_millon_hnl) }) : t("vulnerabilidad.detalle.factorCostoSinDato"),
            valor: nf(m.factor_costo_eficiencia, 2),
          },
        ]}
      />
      {red ? (
        <>
          <Nota>{t("vulnerabilidad.detalle.red", { tramos: nf(red.tramos), km: nf(red.km, 1), condicion: nf(red.indice_condicion_medio, 1), costo: nf(red.costo_total) })}</Nota>
          <Nota>{t("vulnerabilidad.detalle.tramosPrioritarios")}</Nota>
          <DataTable
            etiqueta={t("vulnerabilidad.detalle.tramosPrioritarios")}
            filas={red.tramos_prioritarios}
            clave={(x) => x.tramo_id}
            columnas={[
              { titulo: t("vulnerabilidad.detalle.colTramo"), celda: (x) => <LinkButton to={`/red/mapa?tramo=${encodeURIComponent(x.tramo_id)}`} tono="discreto">{x.tramo_id}</LinkButton> },
              { titulo: t("vulnerabilidad.detalle.colTratamiento"), celda: (x) => x.tratamiento_nombre ?? t("vulnerabilidad.detalle.sinInspeccion") },
              { titulo: t("vulnerabilidad.detalle.colPrioridad"), numerica: true, celda: (x) => nf(x.prioridad, 1) },
            ]}
          />
        </>
      ) : (
        <Nota>{t("vulnerabilidad.detalle.sinRed", { nombre: nombre(m.codigo) })}</Nota>
      )}
    </Panel>
  );
}

/** Vista «Vulnerabilidad» de la red general: qué municipios son más vulnerables, qué tan firme es ese ranking y qué priorizar en vías. */
export function Vulnerabilidad() {
  const { t } = useTranslation();
  const meta = useMeta();
  const [pesos, setPesos] = useState<Record<string, number> | null>(null);
  const [escenario, setEscenario] = useState<string | null>(null);
  const [metodo, setMetodo] = useState<string | null>(null);
  const [referencia, setReferencia] = useState<string | null>(null);
  const [modo, setModo] = useState(MODO_PRINCIPAL);
  const [cantidad, setCantidad] = useState("10");
  const [elegido, setElegido] = useState<string | null>(null);
  const v = useApiPost<Calculo>("/api/vulnerabilidad", { pesos: pesos ?? undefined, escenario: escenario ?? undefined, metodo: metodo ?? undefined, referencia: referencia ?? undefined }, 300);
  // El mapa se encuadra una sola vez: al mover un peso los municipios no cambian de lugar y no debe saltar la vista.
  const limites = useRef<Limites | null>(null);

  if (v.error) {
    // Con datos municipales sin cargar el error es esperable, no una falla: se dice qué falta y se lleva a donde se ve (Datos), en vez de mostrar el mensaje técnico.
    if (!meta.datos && !meta.error) return <Cargando />;
    const faltan = ["indicadores_municipales", "limites_admin"].filter((id) => meta.datos?.datasets_faltantes?.includes(id));
    if (faltan.length)
      return (
        <>
          <Notice intent="warning">{t("vulnerabilidad.sinDatos", { faltan: faltan.map((id) => t(`vulnerabilidad.dato.${id}`)).join(t("vulnerabilidad.y")) })}</Notice>
          <div>
            <LinkButton to="/red/datos">{t("vulnerabilidad.verDatos")}</LinkButton>
          </div>
        </>
      );
    return <Notice intent="error">{t("vulnerabilidad.error", { error: v.error })}</Notice>;
  }
  if (!v.datos || !meta.datos) return <Cargando />;
  const c = v.datos;
  const poligonosBase = c.geojson.features.map((f) => ({ f, anillos: anillosDe(f.geometry) }));
  limites.current ??= limitesDe(poligonosBase.flatMap((x) => x.anillos)) ?? meta.datos.limites;

  const vial = modo === "prioridad_vial";
  const nombre = (codigo: string) => c.municipios.find((m) => m.codigo === codigo)?.municipio ?? codigo;
  const lista = (codigos: string[]) => (codigos.length ? codigos.map(nombre).join(", ") : t("vulnerabilidad.ninguno"));
  const modos = [
    { valor: MODO_PRINCIPAL, etiqueta: t("vulnerabilidad.modos.vulnerabilidad") },
    ...c.dimensiones.map((d) => ({ valor: `dim_${d.id}`, etiqueta: d.nombre })),
    { valor: "prioridad_vial", etiqueta: t("vulnerabilidad.modos.prioridad_vial") },
    { valor: "frecuencia_top_n", etiqueta: t("vulnerabilidad.modos.frecuencia_top_n", { n: nf(c.sensibilidad.top_n) }) },
  ];
  const sinDato = "#8a8886";
  const colorDe = (x: number | null) => {
    if (x === null) return sinDato;
    if (modo === MODO_PRINCIPAL) return c.categorias.find((k) => x >= k.min)?.color ?? sinDato;
    return colorRampa(modo === "frecuencia_top_n" ? x * 0.999 : x / 100.001);
  };

  const poligonos: PoligonoMapa[] = poligonosBase.map(({ f, anillos }) => {
    const p = f.properties;
    return {
      id: p.codigo,
      nombre: String(p.municipio),
      detalle: [
        t("vulnerabilidad.mapa.vulnerabilidad", { v: nf(Number(p.vulnerabilidad), 1), n: nf(Number(p.posicion)) }),
        t("vulnerabilidad.mapa.prioridadVial", { v: nf(Number(p.prioridad_vial), 1), n: nf(Number(p.posicion_vial)) }),
      ],
      anillos,
      color: colorDe(valorDe(p, modo)),
      relleno: 0.82,
      elegible: true,
      elegido: p.codigo === elegido,
    };
  });
  const leyenda =
    modo === MODO_PRINCIPAL
      ? c.categorias.map((k) => ({ etiqueta: t("vulnerabilidad.leyendaCategoria", { nombre: termino(k.nombre), min: nf(k.min) }), color: k.color }))
      : [
          { etiqueta: modo === "frecuencia_top_n" ? t("vulnerabilidad.leyendaNunca") : t("vulnerabilidad.leyendaCero"), color: RAMPA[0] },
          { etiqueta: modo === "frecuencia_top_n" ? t("vulnerabilidad.leyendaSiempre") : t("vulnerabilidad.leyendaCien"), color: RAMPA[RAMPA.length - 1] },
          { etiqueta: t("vulnerabilidad.leyendaSinDato") },
        ];

  const orden = [...c.municipios].sort((a, b) => (vial ? a.posicion_vial - b.posicion_vial : a.posicion - b.posicion)).slice(0, Number(cantidad));
  const seleccionado = c.municipios.find((m) => m.codigo === elegido) ?? null;
  const valores = Object.fromEntries(c.dimensiones.map((d) => [d.id, pesos?.[d.id] ?? d.peso]));
  const q = c.calidad_datos;
  const inf = c.comparacion_inform;

  return (
    <>
      <Notice intent="info">{t("vulnerabilidad.nota")}</Notice>
      {c.avisos.map((a) => (
        <Notice key={a} intent="warning">
          {a}
        </Notice>
      ))}

      <Panel titulo={t("vulnerabilidad.panelParametros")}>
        <FilaDeCampos>
          <CampoLista etiqueta={t("vulnerabilidad.escenario")} valor={escenario ?? c.escenario} onCambio={setEscenario} opciones={meta.datos.escenarios.map((e) => ({ valor: e.id, etiqueta: e.nombre }))} />
          <CampoLista etiqueta={t("vulnerabilidad.metodo")} valor={metodo ?? c.metodo} onCambio={setMetodo} opciones={METODOS.map((m) => ({ valor: m, etiqueta: t(`vulnerabilidad.metodos.${m}`) }))} />
        </FilaDeCampos>
        <StatList
          datos={[
            { etiqueta: t("vulnerabilidad.kpiMunicipios"), valor: nf(c.resumen.municipios) },
            { etiqueta: t("vulnerabilidad.kpiAltos"), valor: nf(c.resumen.poblacion_muy_alta_o_alta) },
            { etiqueta: t("vulnerabilidad.kpiConRed"), valor: nf(c.resumen.municipios_con_red_inventariada) },
          ]}
        />
      </Panel>

      <Panel titulo={t("vulnerabilidad.panelPesos")}>
        <Nota>{t("vulnerabilidad.pesosIntro")}</Nota>
        {c.dimensiones.map((d) => (
          <div key={d.id}>
            <CampoDeslizador
              etiqueta={d.nombre}
              texto={nf(valores[d.id])}
              valor={valores[d.id]}
              minimo={0}
              maximo={80}
              paso={1}
              onCambio={(x) => setPesos({ ...valores, [d.id]: x })}
            />
            <Procedencia estado={d.estado} fuente={d.fuente} />
            <Nota>{d.indicadores.map((i) => i.nombre).join(" · ")}</Nota>
          </div>
        ))}
        <div>
          <Boton onClick={() => setPesos(null)} deshabilitado={pesos === null}>
            {t("vulnerabilidad.restablecer")}
          </Boton>
        </div>
      </Panel>

      <SplitView
        lateral={
          <>
            <Panel titulo={vial ? t("vulnerabilidad.rankingVial") : t("vulnerabilidad.rankingVuln")}>
              <CampoLista etiqueta={t("vulnerabilidad.capa")} valor={modo} onCambio={setModo} opciones={modos} />
              <CampoLista etiqueta={t("vulnerabilidad.cuantos")} valor={cantidad} onCambio={setCantidad} opciones={CANTIDADES.map((n) => ({ valor: n, etiqueta: n }))} />
              <DataTable
                etiqueta={t("vulnerabilidad.tabla")}
                filas={orden}
                clave={(m) => m.codigo}
                elegida={elegido}
                onElegir={setElegido}
                columnas={[
                  { titulo: t("vulnerabilidad.colPosicion"), numerica: true, celda: (m) => nf(vial ? m.posicion_vial : m.posicion) },
                  {
                    titulo: t("vulnerabilidad.colMunicipio"),
                    celda: (m) => `${m.municipio} · ${m.departamento} · ${t("vulnerabilidad.habitantes", { n: nf(m.poblacion) })}${m.tramos_en_sistema ? ` · ${t("vulnerabilidad.redInventariada")}` : ""}`,
                  },
                  { titulo: t("vulnerabilidad.colValor"), numerica: true, celda: (m) => nf(vial ? m.prioridad_vial : m.vulnerabilidad, 1) },
                  { titulo: t("vulnerabilidad.colEstabilidad"), celda: (m) => (vial ? t("vulnerabilidad.vulnNum", { n: nf(m.posicion) }) : t("vulnerabilidad.pctTop", { n: nf(m.frecuencia_top_n * 100) })) },
                  { titulo: t("vulnerabilidad.colRango"), celda: (m) => `${nf(m.posicion_p05)}–${nf(m.posicion_p95)}` },
                ]}
              />
              <Nota>{t("vulnerabilidad.rangoNota")}</Nota>
            </Panel>
            {seleccionado && <Detalle m={seleccionado} calculo={c} nombre={nombre} />}
          </>
        }
        principal={
          <MapView
            descripcion={t("vulnerabilidad.mapaDescripcion")}
            limites={limites.current}
            fondo={[]}
            lineas={[]}
            poligonos={poligonos}
            enfocar={null}
            onElegir={setElegido}
            leyenda={leyenda}
            pie={t("vulnerabilidad.mapaPie")}
          />
        }
      />

      <Panel titulo={t("vulnerabilidad.sensibilidad.titulo")}>
        <Nota>{t("vulnerabilidad.sensibilidad.intro", { n: nf(c.sensibilidad.simulaciones), pct: nf(c.sensibilidad.variacion_pesos * 100) })}</Nota>
        <StatList
          datos={[
            { etiqueta: t("vulnerabilidad.sensibilidad.solapamiento", { n: nf(c.sensibilidad.top_n) }), valor: t("vulnerabilidad.porcentaje", { n: nf(c.sensibilidad.solapamiento_top_n_medio * 100) }) },
            { etiqueta: t("vulnerabilidad.sensibilidad.correlacion"), valor: nf(c.sensibilidad.correlacion_rangos_media, 2) },
            {
              etiqueta: t("vulnerabilidad.sensibilidad.alterno", { metodo: c.sensibilidad.metodo_alterno.replace("_", " ") }),
              valor: t("vulnerabilidad.porcentaje", { n: nf(c.sensibilidad.solapamiento_top_n_metodo_alterno * 100) }),
            },
          ]}
        />
        <Nota>{t("vulnerabilidad.sensibilidad.robustos", { n: nf(c.sensibilidad.top_n), lista: lista(c.sensibilidad.robustos_top_n) })}</Nota>
        <Nota>{t("vulnerabilidad.sensibilidad.inestables", { lista: lista(c.sensibilidad.inestables_top_n) })}</Nota>
      </Panel>

      <Panel titulo={t("vulnerabilidad.calidad.titulo")}>
        {q.hay_tabla_de_anios ? (
          <>
            <Nota>{t("vulnerabilidad.calidad.intro", { max: nf(q.antiguedad_max_anios), anio: String(q.anio_actual) })}</Nota>
            <StatList
              datos={[
                { etiqueta: t("vulnerabilidad.calidad.confianza"), valor: t("vulnerabilidad.porcentaje", { n: nf(q.confianza_media_pct) }) },
                { etiqueta: t("vulnerabilidad.calidad.recientes"), valor: t("vulnerabilidad.deTotal", { n: nf(q.indicadores_recientes), total: nf(q.indicadores_configurados) }) },
                { etiqueta: t("vulnerabilidad.calidad.masAntiguo"), valor: q.anio_mas_antiguo === null ? "—" : String(q.anio_mas_antiguo) },
              ]}
            />
            <Desplegable
              elementos={[
                {
                  id: "anios",
                  titulo: t("vulnerabilidad.calidad.anioDeCada"),
                  contenido: (
                    <DataTable
                      etiqueta={t("vulnerabilidad.calidad.anioDeCada")}
                      filas={q.por_indicador}
                      clave={(i) => i.campo}
                      columnas={[
                        { titulo: t("vulnerabilidad.detalle.colIndicador"), celda: (i) => `${i.nombre}${i.nota ? ` · ${i.nota}` : ""}` },
                        {
                          titulo: t("vulnerabilidad.detalle.colAnio"),
                          celda: (i) => (i.municipios_con_dato ? `${anioTexto(i.anio, t("vulnerabilidad.sinAnio"))}${i.reciente ? "" : ` · ${t("vulnerabilidad.calidad.antiguo")}`}` : t("vulnerabilidad.calidad.sinDato")),
                        },
                      ]}
                    />
                  ),
                },
              ]}
            />
          </>
        ) : (
          <Notice intent="warning">{t("vulnerabilidad.calidad.sinTabla")}</Notice>
        )}
      </Panel>

      <Panel titulo={t("vulnerabilidad.inform.titulo")}>
        {!inf.disponible ? (
          <Notice intent="info">{inf.motivo}</Notice>
        ) : (
          <>
            <Notice intent={inf.estado_datos === "REAL" ? "info" : "warning"}>{inf.estado_datos === "REAL" ? t("vulnerabilidad.inform.real") : t("vulnerabilidad.inform.maqueta")}</Notice>
            <CampoLista
              etiqueta={t("vulnerabilidad.inform.referencia")}
              valor={referencia ?? inf.referencia}
              onCambio={setReferencia}
              opciones={Object.entries(inf.referencias).map(([k, n]) => ({ valor: k, etiqueta: n }))}
            />
            <StatList
              datos={[
                { etiqueta: t("vulnerabilidad.inform.correlacion"), valor: nf(inf.correlacion_rangos, 2) },
                { etiqueta: t("vulnerabilidad.inform.coincide", { n: nf(inf.top_n) }), valor: t("vulnerabilidad.porcentaje", { n: nf(inf.solapamiento_top_n * 100) }) },
                { etiqueta: t("vulnerabilidad.inform.comparados"), valor: nf(inf.n_comun) },
              ]}
            />
            <Nota>{inf.lectura}</Nota>
            {(inf.sin_pareja_nuestra > 0 || inf.sin_pareja_inform > 0) && (
              <Notice intent="warning">{t("vulnerabilidad.inform.sinPareja", { a: nf(inf.sin_pareja_nuestra), b: nf(inf.sin_pareja_inform) })}</Notice>
            )}
            <Nota>{t("vulnerabilidad.inform.ambos", { n: nf(inf.top_n), lista: lista(inf.coinciden_top_n) })}</Nota>
            <Nota>{t("vulnerabilidad.inform.soloNuestro", { lista: lista(inf.solo_nuestro) })}</Nota>
            <Nota>{t("vulnerabilidad.inform.soloInform", { lista: lista(inf.solo_inform) })}</Nota>
            <Nota>{t("vulnerabilidad.inform.diferencias")}</Nota>
            <DataTable
              etiqueta={t("vulnerabilidad.inform.diferencias")}
              filas={inf.mayores_diferencias}
              clave={(m) => m.codigo}
              columnas={[
                { titulo: t("vulnerabilidad.colMunicipio"), celda: (m) => m.municipio },
                { titulo: t("vulnerabilidad.inform.colNuestro"), numerica: true, celda: (m) => `#${nf(m.pos_nuestra)}` },
                { titulo: t("vulnerabilidad.inform.colInform"), numerica: true, celda: (m) => `#${nf(m.pos_inform)}` },
              ]}
            />
          </>
        )}
      </Panel>
    </>
  );
}
