import { useTranslation } from "react-i18next";
import type { PropsSeccion } from "./secciones";
import { nf } from "../../lib/format";
import { capitalizar, termino } from "../../lib/termino";
import { AlertList } from "../../ui/AlertList";
import { DataTable } from "../../ui/DataTable";
import { Notice } from "../../ui/Notice";
import { Panel } from "../../ui/Panel";
import { ListaOrigenes, Procedencia } from "../../ui/Procedencia";
import { StatList } from "../../ui/StatList";

export function Clima({ d }: PropsSeccion) {
  const { t } = useTranslation();
  const c = d.clima_ambiente;
  return (
    <>
      <Panel titulo={t("clima.panelRiesgo")}>
        <DataTable
          etiqueta={t("clima.panelRiesgo")}
          filas={c.escenarios_riesgo}
          clave={(e) => e.id}
          columnas={[
            { titulo: t("clima.colEscenario"), celda: (e) => e.nombre },
            { titulo: t("clima.colMaximo"), numerica: true, celda: (e) => nf(e.maximo, 1) },
            { titulo: t("clima.colMedio"), numerica: true, celda: (e) => nf(e.medio, 1) },
            { titulo: t("clima.colOrigen"), celda: (e) => <Procedencia estado={e.estado} fuente={e.fuente} /> },
          ]}
        />
      </Panel>
      <Panel titulo={t("clima.panelTamizaje")}>
        <StatList
          datos={[
            { etiqueta: t("clima.nivelMaximo"), valor: capitalizar(termino(c.nivel_ambiental_max)) },
            ...Object.entries(c.tramos_por_nivel).map(([nivel, tramos]) => ({ etiqueta: t("clima.tramosConNivel", { nivel: termino(nivel) }), valor: nf(tramos) })),
          ]}
        />
        {c.sin_evaluar.length > 0 && <Notice intent="warning">{t("comun.sinEvaluar", { capas: c.sin_evaluar.map((x) => t(`mapa.capas.${x}`)).join(", ") })}</Notice>}
        {c.alertas.length > 0 && (
          <AlertList
            etiqueta={t("clima.alertas")}
            alertas={c.alertas.map((a) => t("clima.alerta", { mensaje: a.mensaje, tramos: t("comun.tramos", { count: a.tramos, n: nf(a.tramos) }) }))}
          />
        )}
        <Notice intent="info">{c.nota_legal}</Notice>
      </Panel>
      <Panel titulo={t("comun.deDondeSale")}>
        <ListaOrigenes origenes={c.origen} />
      </Panel>
    </>
  );
}
