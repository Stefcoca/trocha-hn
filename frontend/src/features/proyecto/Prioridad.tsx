import { useTranslation } from "react-i18next";
import type { PropsSeccion } from "./secciones";
import { nf } from "../../lib/format";
import { DataTable } from "../../ui/DataTable";
import { Nota } from "../../ui/Nota";
import { Panel } from "../../ui/Panel";
import { ListaOrigenes, Procedencia } from "../../ui/Procedencia";
import { StatList } from "../../ui/StatList";

export function Prioridad({ d }: PropsSeccion) {
  const { t } = useTranslation();
  const p = d.prioridad;
  return (
    <>
      <Panel titulo={t("prioridad.panel")}>
        <StatList
          datos={[
            { etiqueta: t("prioridad.media"), valor: nf(p.valor, 1) },
            { etiqueta: t("prioridad.base"), valor: nf(p.puntaje_base, 1) },
            { etiqueta: t("prioridad.factor"), valor: nf(p.factor_necesidad, 2) },
            { etiqueta: t("prioridad.mejor"), valor: t("prioridad.mejorValor", { pos: nf(p.mejor_posicion_en_red), total: nf(p.tramos_en_la_red) }) },
          ]}
        />
        <Nota>{p.formula}</Nota>
      </Panel>
      <Panel titulo={t("prioridad.panelPesos")}>
        <DataTable
          etiqueta={t("prioridad.tabla")}
          filas={p.desglose}
          clave={(c) => c.criterio}
          columnas={[
            { titulo: t("prioridad.colCriterio"), celda: (c) => c.nombre },
            { titulo: t("prioridad.colPeso"), numerica: true, celda: (c) => `${nf(c.peso_pct)} %` },
            { titulo: t("prioridad.colAporte"), numerica: true, celda: (c) => nf(c.aporte, 2) },
            { titulo: t("prioridad.colOrigen"), celda: (c) => <Procedencia estado={c.estado} fuente={c.fuente} /> },
          ]}
        />
        <Nota>{t("prioridad.nota")}</Nota>
      </Panel>
      <Panel titulo={t("comun.deDondeSale")}>
        <ListaOrigenes origenes={[p.origen_modulacion]} />
      </Panel>
    </>
  );
}
