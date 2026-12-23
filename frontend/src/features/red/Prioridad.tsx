import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { useApi, useApiPost } from "../../api/client";
import { useMeta } from "../../api/meta";
import type { MantenimientoRed, Priorizacion } from "../../api/types";
import { lempiras, nf } from "../../lib/format";
import { termino } from "../../lib/termino";
import { Boton } from "../../ui/Boton";
import { CampoDeslizador, CampoLista } from "../../ui/Campos";
import { Cargando } from "../../ui/Cargando";
import { DataTable } from "../../ui/DataTable";
import { Desplegable } from "../../ui/Desplegable";
import { FilaDeCampos } from "../../ui/Formulario";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Panel } from "../../ui/Panel";
import { Procedencia } from "../../ui/Procedencia";
import { StatList } from "../../ui/StatList";

const METODOS = ["voraz_con_salto", "corte_estricto"] as const;
const MAX_FILAS = 50;
const MAX_PERIODICOS = 15;
const MILLON = 1_000_000;

const millones = (n: number) => lempiras(n);

/** Plan de conservación de la red: cuánto cubre un presupuesto de mantenimiento y qué tramos periódicos entran. */
function Conservacion() {
  const { t } = useTranslation();
  const [presupuesto, setPresupuesto] = useState<number | null>(null);
  const m = useApi<MantenimientoRed>(`/api/mantenimiento${presupuesto === null ? "" : `?presupuesto=${presupuesto}`}`, true);
  if (m.error) return <Notice intent="error">{t("prioridadRed.errorMantenimiento", { error: m.error })}</Notice>;
  if (!m.datos) return <Cargando />;
  const { plan, resumen_red: red } = m.datos;
  return (
    <Panel titulo={t("prioridadRed.mantenimiento.titulo")}>
      <Nota>{t("prioridadRed.mantenimiento.intro")}</Nota>
      <CampoDeslizador
        etiqueta={t("prioridadRed.mantenimiento.presupuesto")}
        texto={millones(plan.presupuesto)}
        valor={Math.round(plan.presupuesto / MILLON)}
        minimo={0}
        maximo={Math.max(1, Math.ceil(plan.necesidad_conservacion / MILLON))}
        paso={1}
        onCambio={(v) => setPresupuesto(v * MILLON)}
      />
      <StatList
        datos={[
          { etiqueta: t("prioridadRed.mantenimiento.cobertura"), valor: t("prioridadRed.porcentaje", { n: nf(plan.cobertura_pct) }) },
          { etiqueta: t("prioridadRed.mantenimiento.brecha"), valor: lempiras(plan.brecha) },
          { etiqueta: t("prioridadRed.mantenimiento.rutinario"), valor: t("prioridadRed.deTotal", { n: nf(plan.rutinario.financiados), total: nf(plan.rutinario.tramos) }) },
          { etiqueta: t("prioridadRed.mantenimiento.periodico"), valor: t("prioridadRed.deTotal", { n: nf(plan.periodico.financiados), total: nf(plan.periodico.tramos) }) },
          { etiqueta: t("prioridadRed.mantenimiento.anual"), valor: lempiras(red.conservacion_anual_equivalente) },
          { etiqueta: t("prioridadRed.mantenimiento.capital"), valor: lempiras(plan.capital_fuera_de_conservacion.costo) },
        ]}
      />
      <DataTable
        etiqueta={t("prioridadRed.mantenimiento.tabla")}
        filas={plan.periodico.lista.slice(0, MAX_PERIODICOS)}
        clave={(x) => x.tramo_id}
        columnas={[
          { titulo: t("prioridadRed.colTramo"), celda: (x) => x.tramo_id },
          { titulo: t("prioridadRed.colTratamiento"), celda: (x) => t("prioridadRed.mantenimiento.ciclo", { nombre: x.tratamiento_nombre, n: nf(x.ciclo_anios) }) },
          { titulo: t("prioridadRed.colCosto"), numerica: true, celda: (x) => nf(x.costo_total) },
          { titulo: t("prioridadRed.colEstado"), celda: (x) => (x.financiado ? t("prioridadRed.mantenimiento.incluido") : t("prioridadRed.mantenimiento.sinFondos")) },
        ]}
      />
      <Nota>
        {plan.periodico.lista.length > MAX_PERIODICOS && `${t("prioridadRed.mantenimiento.recorte", { n: nf(MAX_PERIODICOS), total: nf(plan.periodico.tramos) })} `}
        {t("prioridadRed.mantenimiento.supuestos")} {m.datos.sin_historial}
      </Nota>
    </Panel>
  );
}

/** Vista «Prioridad» de la red general: qué tramos se atenderían con un presupuesto, y cómo cambia si cambian los pesos. */
export function Prioridad() {
  const { t } = useTranslation();
  const navegar = useNavigate();
  const meta = useMeta();
  const [presupuesto, setPresupuesto] = useState<number | null>(null);
  const [metodo, setMetodo] = useState<string | null>(null);
  const [escenario, setEscenario] = useState<string | null>(null);
  const [pesos, setPesos] = useState<Record<string, number> | null>(null);
  const p = useApiPost<Priorizacion>("/api/priorizacion", {
    presupuesto: presupuesto ?? undefined,
    metodo: metodo ?? undefined,
    escenario: escenario ?? undefined,
    pesos: pesos ?? undefined,
  });

  if (p.error) return <Notice intent="error">{t("prioridadRed.error", { error: p.error })}</Notice>;
  if (!p.datos || !meta.datos) return <Cargando />;
  const d = p.datos;
  const r = d.resumen;

  const valores = Object.fromEntries(d.criterios.map((c) => [c.id, pesos?.[c.id] ?? c.peso]));
  const suma = Object.values(valores).reduce((a, b) => a + b, 0) || 1;
  const cambiarPeso = (id: string, v: number) => setPesos({ ...valores, [id]: v });

  return (
    <>
      <Notice intent="info">{t("prioridadRed.nota")}</Notice>
      <Panel titulo={t("prioridadRed.panelParametros")}>
        <CampoDeslizador
          etiqueta={t("prioridadRed.presupuesto")}
          ayuda={t("prioridadRed.presupuestoAyuda")}
          texto={millones(d.presupuesto)}
          valor={Math.round(d.presupuesto / MILLON)}
          minimo={0}
          maximo={Math.max(1, Math.ceil(r.costo_candidatos / MILLON), Math.round(d.presupuesto / MILLON))}
          paso={1}
          onCambio={(v) => setPresupuesto(v * MILLON)}
        />
        <FilaDeCampos>
          <CampoLista
            etiqueta={t("prioridadRed.metodo")}
            valor={metodo ?? d.metodo}
            onCambio={setMetodo}
            opciones={METODOS.map((m) => ({ valor: m, etiqueta: t(`prioridadRed.metodos.${m}`) }))}
          />
          <CampoLista etiqueta={t("prioridadRed.escenario")} valor={escenario ?? d.escenario} onCambio={setEscenario} opciones={meta.datos.escenarios.map((e) => ({ valor: e.id, etiqueta: e.nombre }))} />
        </FilaDeCampos>
      </Panel>

      <Panel titulo={t("prioridadRed.panelResultado")}>
        {/* Sin tramos con tratamiento y costo no hay nada que ordenar: se dice por qué, en vez de mostrar «0 de 0», «L 0» y una tabla vacía. */}
        {r.candidatos === 0 && <Notice intent="warning">{d.sin_inspeccion.length > 0 ? t("prioridadRed.sinCandidatosInspeccion", { n: nf(d.sin_inspeccion.length) }) : t("prioridadRed.sinCandidatos")}</Notice>}
        {r.candidatos > 0 && (
        <>
        <StatList
          datos={[
            { etiqueta: t("prioridadRed.atendidos"), valor: t("prioridadRed.deTotal", { n: nf(r.financiados), total: nf(r.candidatos) }) },
            { etiqueta: t("prioridadRed.costo"), valor: lempiras(r.costo_financiado) },
            { etiqueta: t("prioridadRed.necesarios"), valor: lempiras(r.costo_candidatos) },
            { etiqueta: t("prioridadRed.km"), valor: t("prioridadRed.kmValor", { n: nf(r.km_financiados, 1) }) },
            { etiqueta: t("prioridadRed.saldo"), valor: lempiras(r.saldo) },
          ]}
        />
        <DataTable
          etiqueta={t("prioridadRed.tabla")}
          filas={d.ranking.slice(0, MAX_FILAS)}
          clave={(x) => x.tramo_id}
          onElegir={(id) => navegar(`/red/mapa?tramo=${encodeURIComponent(id)}`)}
          columnas={[
            { titulo: t("prioridadRed.colPosicion"), numerica: true, celda: (x) => nf(x.posicion) },
            { titulo: t("prioridadRed.colTramo"), celda: (x) => `${x.tramo_id} · ${x.nombre}` },
            { titulo: t("prioridadRed.colCondicion"), celda: (x) => `${nf(x.indice_condicion)} · ${termino(x.categoria_condicion ?? "sin_dato")}` },
            { titulo: t("prioridadRed.colTratamiento"), celda: (x) => `${x.tratamiento_nombre ?? "—"}${x.nivel_ambiental === "alto" ? ` · ${t("prioridadRed.ambientalAlto")}` : ""}` },
            { titulo: t("prioridadRed.colCosto"), numerica: true, celda: (x) => nf(x.costo_total) },
            { titulo: t("prioridadRed.colAcumulado"), numerica: true, celda: (x) => (x.financiado ? nf(x.costo_acumulado) : "—") },
            { titulo: t("prioridadRed.colPuntaje"), numerica: true, celda: (x) => nf(x.puntaje, 1) },
            { titulo: t("prioridadRed.colEstado"), celda: (x) => (x.financiado ? t("prioridadRed.conPresupuesto") : t("prioridadRed.sinPresupuesto")) },
            { titulo: t("prioridadRed.colBeneficiarios"), numerica: true, celda: (x) => nf(x.poblacion_acumulada) },
            { titulo: t("prioridadRed.colBC"), numerica: true, celda: (x) => nf(x.beneficio_costo, 2) },
          ]}
        />
        </>
        )}
        <Nota>
          {d.ranking.length > MAX_FILAS && `${t("prioridadRed.recorte", { n: nf(MAX_FILAS), total: nf(d.ranking.length) })} `}
          {d.rutinario.tramos > 0 && t("prioridadRed.fueraDelRanking", { tramos: nf(d.rutinario.tramos), km: nf(d.rutinario.km, 1), costo: lempiras(d.rutinario.costo_anual) })}
        </Nota>
        {/* La lista de tramos sin inspección puede tener cientos de ids: se pliega, con el conteo a la vista. */}
        {d.sin_inspeccion.length > 0 && (
          <Desplegable
            elementos={[
              {
                id: "sin-inspeccion",
                titulo: t("prioridadRed.sinInspeccion", { count: d.sin_inspeccion.length, n: nf(d.sin_inspeccion.length) }),
                contenido: <Nota>{d.sin_inspeccion.join(", ")}</Nota>,
              },
            ]}
          />
        )}
      </Panel>

      <Panel titulo={t("prioridadRed.panelPesos")}>
        <Nota>{t("prioridadRed.pesosIntro")}</Nota>
        {d.criterios.map((c) => (
          <div key={c.id}>
            <CampoDeslizador
              etiqueta={c.nombre}
              texto={t("prioridadRed.pesoValor", { peso: nf(valores[c.id]), pct: nf((100 * valores[c.id]) / suma) })}
              valor={valores[c.id]}
              minimo={0}
              maximo={60}
              paso={1}
              onCambio={(v) => cambiarPeso(c.id, v)}
            />
            <Procedencia estado={c.estado} fuente={c.fuente} />
          </div>
        ))}
        <div>
          <Boton onClick={() => setPesos(null)} deshabilitado={pesos === null}>
            {t("prioridadRed.restablecer")}
          </Boton>
        </div>
      </Panel>

      <Conservacion />
    </>
  );
}
