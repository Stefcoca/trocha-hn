import { useCallback, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { useApi } from "../../api/client";
import { useMeta } from "../../api/meta";
import type { TramoDeVista, VistaCamino } from "../../api/types";
import { lempiras, nf } from "../../lib/format";
import { useRetardo } from "../../lib/retardo";
import { capitalizar, termino } from "../../lib/termino";
import { type ColorTramo, type DatosEscena, CaminoComparado, type TramoEscena } from "../../ui/CaminoComparado";
import { CampoCasilla, CampoLista, CampoNumero } from "../../ui/Campos";
import { Cargando } from "../../ui/Cargando";
import { Columnas } from "../../ui/Columnas";
import { DataTable } from "../../ui/DataTable";
import { FilaDeCampos } from "../../ui/Formulario";
import { Leyenda } from "../../ui/Leyenda";
import { COLORES_CLASE, LineChart } from "../../ui/LineChart";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Panel } from "../../ui/Panel";
import { ListaOrigenes } from "../../ui/Procedencia";
import { Selector } from "../../ui/Selector";
import { StatList } from "../../ui/StatList";
import type { PropsSeccion } from "./secciones";

const CAPAS = ["condicion", "riesgo", "prioridad", "poblacion", "costo"] as const;
type Capa = (typeof CAPAS)[number];

/** De dónde se lee el valor de las capas numéricas. */
const VALOR_DE_CAPA: Record<"prioridad" | "poblacion" | "costo", (t: TramoDeVista) => number | null> = {
  prioridad: (t) => t.prioridad,
  poblacion: (t) => t.poblacion_acumulada,
  costo: (t) => t.costo_total,
};

const esNumero = (v: string) => v.trim() !== "" && Number.isFinite(Number(v));

export function Vista({ d }: PropsSeccion) {
  const { t } = useTranslation();
  const { datos: meta } = useMeta();
  const id = d.proyecto.id;
  const [capa, setCapa] = useState<Capa>("condicion");
  const [escenario, setEscenario] = useState("");
  const [presupuesto, setPresupuesto] = useState("");
  const [verRelieve, setVerRelieve] = useState(true);
  const [verCauces, setVerCauces] = useState(true);
  const [elegido, setElegido] = useState<string | null>(null);

  // Cambiar el presupuesto o el escenario vuelve a pedir la vista; mientras llega, se sigue mostrando la anterior.
  const presupuestoPedido = useRetardo(presupuesto);
  const consulta = new URLSearchParams();
  if (esNumero(presupuestoPedido)) consulta.set("presupuesto", presupuestoPedido);
  if (escenario) consulta.set("escenario", escenario);
  const { datos: v, error } = useApi<VistaCamino>(`/api/proyectos/${encodeURIComponent(id)}/vista${consulta.size ? `?${consulta}` : ""}`, true);

  const escena = useMemo<DatosEscena | null>(
    () =>
      v?.disponible
        ? {
            marco: v.marco,
            tramos: v.tramos.map((x) => ({ id: x.tramo_id, n: x.n, geometria: x.geometria, conObra: x.estado_obra === "financiado" })),
            cauces: v.cauces,
            cruces: v.cruces,
            relieve: v.relieve,
          }
        : null,
    [v],
  );

  const color = useCallback(
    (tr: TramoEscena, conObra: boolean): ColorTramo => {
      if (!v || !meta) return null;
      const x = v.tramos.find((q) => q.tramo_id === tr.id);
      if (!x) return null;
      if (capa === "condicion") {
        const categoria = conObra ? x.categoria_despues : x.categoria_condicion;
        return meta.categorias_condicion.find((c) => c.nombre === categoria)?.color ?? null;
      }
      if (capa === "riesgo") {
        const r = x.riesgo[v.escenario];
        return r == null ? null : ([...meta.categorias_riesgo].sort((a, b) => b.min - a.min).find((c) => r >= c.min)?.color ?? null);
      }
      const valores = v.tramos.map(VALOR_DE_CAPA[capa]).filter((n): n is number => n !== null);
      const valor = VALOR_DE_CAPA[capa](x);
      if (valor === null || !valores.length) return null;
      const [min, max] = [Math.min(...valores), Math.max(...valores)];
      return max > min ? (valor - min) / (max - min) : 1;
    },
    [capa, meta, v],
  );

  if (error && !v) return <Notice intent="error">{t("vista.error", { error })}</Notice>;
  if (!v || !meta || !escena) return v && !v.disponible ? <Notice intent="info">{v.motivo}</Notice> : <Cargando />;

  const tramo = v.tramos.find((x) => x.tramo_id === elegido) ?? v.tramos.find((x) => x.estado_obra === "financiado") ?? v.tramos[0];
  const categoria = (c: string | null) => (c ? capitalizar(termino(c)) : capitalizar(termino("sin_dato")));
  const malo = (km: Record<string, number>) => (km.malo ?? 0) + (km.muy_malo ?? 0);
  const escenarioActual = v.escenarios.find((e) => e.id === v.escenario);
  const riesgo = tramo.riesgo[v.escenario];
  const tramoTe = d.terreno.por_tramo.find((x) => x.tramo_id === tramo.tramo_id);
  const te = d.terreno;

  const leyendaCapa =
    capa === "condicion"
      ? [...meta.categorias_condicion.map((c) => ({ etiqueta: categoria(c.nombre), color: c.color })), { etiqueta: t("vista.leyendaSinInspeccion") }]
      : capa === "riesgo"
        ? [...meta.categorias_riesgo].reverse().map((c) => ({ etiqueta: capitalizar(termino(c.nombre)), color: c.color }))
        : [];
  const valoresNumericos = capa === "condicion" || capa === "riesgo" ? [] : v.tramos.map(VALOR_DE_CAPA[capa]).filter((n): n is number => n !== null);
  const formatoCapa = (n: number) => (capa === "costo" ? lempiras(n) : nf(n, capa === "prioridad" ? 1 : 0));

  const filas: { clave: string; dato: string; valor: string; nota?: string }[] = [
    {
      clave: "hoy",
      dato: t("vista.condicionHoy"),
      valor: tramo.indice_condicion === null ? categoria(null) : t("vista.condicionConIndice", { indice: nf(tramo.indice_condicion), categoria: categoria(tramo.categoria_condicion) }),
    },
    {
      clave: "despues",
      dato: t("vista.escenarioConObra"),
      valor: tramo.estado_obra === "financiado" || tramo.estado_obra === "sin_inspeccion" ? categoria(tramo.categoria_despues) : t("vista.sinCambio", { categoria: categoria(tramo.categoria_despues) }),
      nota: tramo.estado_obra === "financiado" ? t("vista.categoriaSupuesta") : undefined,
    },
    {
      clave: "obra",
      dato: t("vista.queObra"),
      valor: t(`vista.obra.${tramo.estado_obra}`, { defaultValue: tramo.estado_obra }),
      nota: tramo.posicion_en_ranking ? t("vista.puestoRanking", { n: nf(tramo.posicion_en_ranking) }) : undefined,
    },
    { clave: "tratamiento", dato: t("vista.tratamiento"), valor: tramo.tratamiento_nombre ?? t("comun.pendiente") },
    { clave: "costo", dato: t("vista.costo"), valor: lempiras(tramo.costo_total), nota: t("vista.costoNota") },
    { clave: "riesgo", dato: t("vista.riesgo"), valor: nf(riesgo ?? null, 1), nota: t("vista.riesgoNota", { escenario: escenarioActual?.nombre ?? v.escenario }) },
    { clave: "amenazas", dato: t("vista.amenazas"), valor: t("vista.amenazasValor", { a: nf(tramo.amenaza_deslizamiento), b: nf(tramo.amenaza_inundacion) }) },
    { clave: "cruces", dato: t("vista.cruces"), valor: nf(tramo.cruces_cauce) },
    { clave: "pendiente", dato: t("vista.pendiente"), valor: tramo.pendiente_pct === null ? "—" : t("terreno.porcentaje", { n: nf(tramo.pendiente_pct, 1) }) },
    { clave: "poblacion", dato: t("vista.poblacion"), valor: t("vista.poblacionValor", { a: nf(tramo.poblacion_directa), b: nf(tramo.poblacion_acumulada) }) },
    { clave: "cafe", dato: t("vista.cafe"), valor: tramo.area_cafe_ha === null ? "—" : t("vista.ha", { n: nf(tramo.area_cafe_ha, 1) }) },
    { clave: "prioridad", dato: t("vista.prioridad"), valor: nf(tramo.prioridad, 1), nota: t("vista.prioridadNota", { n: nf(tramo.posicion_red) }) },
  ];

  const u0 = te.umbrales[0]?.pendiente_pct ?? 0;
  const u1 = te.umbrales[1]?.pendiente_pct ?? u0;
  const clasePendiente = (p: number | null) => (p === null ? null : Math.abs(p) < u0 ? 0 : Math.abs(p) < u1 ? 1 : 2);

  return (
    <>
      <Panel titulo={t("vista.panel")}>
        <Nota>{t("vista.intro")}</Nota>
        <Selector etiqueta={t("vista.capa")} valor={capa} onCambio={(c) => setCapa(c as Capa)} opciones={CAPAS.map((c) => ({ valor: c, etiqueta: t(`vista.capas.${c}`) }))} />
        <FilaDeCampos>
          <CampoLista etiqueta={t("vista.escenario")} valor={escenario || v.escenario} onCambio={setEscenario} opciones={v.escenarios.map((e) => ({ valor: e.id, etiqueta: e.nombre }))} />
          <CampoNumero
            etiqueta={t("vista.presupuesto")}
            ayuda={t("vista.presupuestoAyuda")}
            paso={500000}
            minimo={0}
            valor={presupuesto !== "" ? presupuesto : String(v.presupuesto.valor)}
            onCambio={setPresupuesto}
          />
        </FilaDeCampos>
        {v.relieve ? <CampoCasilla etiqueta={t("vista.relieve")} marcada={verRelieve} onCambio={setVerRelieve} /> : <Notice intent="info">{v.relieve_motivo}</Notice>}
        <CampoCasilla etiqueta={t("vista.cauces")} marcada={verCauces} onCambio={setVerCauces} />
        <StatList
          datos={[
            { etiqueta: t("vista.kpiObras"), valor: t("vista.kpiObrasValor", { n: nf(v.resumen.financiado), total: nf(v.resumen.tramos) }) },
            { etiqueta: t("vista.kpiCosto"), valor: t("vista.kpiCostoValor", { a: lempiras(v.resumen.costo_financiado_proyecto), b: lempiras(v.resumen.costo_obras_proyecto) }) },
            { etiqueta: t("vista.kpiKm"), valor: t("vista.kpiKmValor", { hoy: nf(malo(v.resumen.km.hoy), 1), despues: nf(malo(v.resumen.km.despues), 1) }) },
            { etiqueta: t("vista.kpiPresupuesto"), valor: lempiras(v.presupuesto.valor) },
            { etiqueta: t("vista.kpiSaldo"), valor: lempiras(v.presupuesto.saldo) },
          ]}
        />
        <Columnas
          izquierda={
            <>
              <CaminoComparado
                descripcion={t("vista.escenaDescripcion")}
                datos={escena}
                color={color}
                elegido={tramo.tramo_id}
                onElegir={setElegido}
                verRelieve={verRelieve && v.relieve !== null}
                verCauces={verCauces}
                etiquetaHoy={t("vista.hoy")}
                etiquetaConObra={t("vista.conObra")}
                etiquetaDeslizador={t("vista.deslizador")}
                rotuloEscala={(m) => (m >= 1000 ? t("vista.escala.km", { n: nf(m / 1000) }) : t("vista.escala.m", { n: nf(m) }))}
              />
              {leyendaCapa.length > 0 && <Leyenda items={leyendaCapa} />}
              {capa === "riesgo" && <Nota>{t("vista.leyendaRiesgo")}</Nota>}
              {valoresNumericos.length > 0 && <Nota>{t("vista.leyendaEscala", { min: formatoCapa(Math.min(...valoresNumericos)), max: formatoCapa(Math.max(...valoresNumericos)) })}</Nota>}
              <Nota>
                {t("vista.leyendaCruce")} · {t("vista.leyendaPunteada")}
              </Nota>
              {capa !== "condicion" && capa !== "costo" && <Notice intent="info">{t("vista.mismoEnAmbos", { que: t(`vista.igual.${capa}`) })}</Notice>}
            </>
          }
          derecha={
            <>
              <Selector
                etiqueta={t("vista.elegirTramo")}
                valor={tramo.tramo_id}
                onCambio={setElegido}
                opciones={v.tramos.map((x) => ({ valor: x.tramo_id, etiqueta: String(x.n) }))}
              />
              <Nota>{t("vista.tramoTitulo", { id: tramo.tramo_id, n: nf(tramo.n), ini: nf(tramo.km_ini, 1), fin: nf(tramo.km_fin, 1) })}</Nota>
              <DataTable
                etiqueta={t("vista.tablaTramo", { id: tramo.tramo_id })}
                filas={filas}
                clave={(f) => f.clave}
                columnas={[
                  { titulo: t("vista.colDato"), celda: (f) => f.dato },
                  { titulo: t("vista.colValor"), celda: (f) => f.valor },
                  { titulo: t("vista.colNota"), celda: (f) => f.nota ?? "—" },
                ]}
              />
            </>
          }
        />
      </Panel>

      <Panel titulo={t("vista.perfil")}>
        {te.disponible && te.perfil ? (
          <>
            <LineChart
              etiqueta={t("vista.perfilDescripcion")}
              x={te.perfil.s}
              y={te.perfil.z}
              clases={te.perfil.pendiente_pct.map(clasePendiente)}
              banda={tramoTe ? { desde: tramoTe.s_ini, hasta: tramoTe.s_fin } : null}
              onElegirX={(s) => setElegido(te.por_tramo.find((x) => s >= x.s_ini && s <= x.s_fin)?.tramo_id ?? null)}
              formatoX={(n) => nf((te.perfil?.km_ini ?? 0) + n / 1000, 1)}
              formatoY={(n) => nf(n)}
              tituloX={t("vista.kmEje")}
              tituloY={t("terreno.ejeY")}
            />
            <Leyenda
              items={[
                { etiqueta: t("vista.pendienteMenor", { u: nf(u0) }), color: COLORES_CLASE[0] },
                { etiqueta: t("vista.pendienteEntre", { a: nf(u0), b: nf(u1) }), color: COLORES_CLASE[1] },
                { etiqueta: t("vista.pendienteMayor", { u: nf(u1) }), color: COLORES_CLASE[2] },
              ]}
            />
            <Nota>{t("vista.perfilNota")}</Nota>
          </>
        ) : (
          <Notice intent="info">{te.motivo ?? t("vista.sinPerfil")}</Notice>
        )}
      </Panel>

      <Panel titulo={t("vista.limites")}>
        {v.limites.map((l) => (
          <Nota key={l}>{l}</Nota>
        ))}
      </Panel>
      <Panel titulo={t("comun.deDondeSale")}>
        <ListaOrigenes origenes={v.origen} />
      </Panel>
    </>
  );
}
