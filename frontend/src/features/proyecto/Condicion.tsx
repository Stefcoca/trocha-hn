import { useTranslation } from "react-i18next";
import type { PropsSeccion } from "./secciones";
import { nf } from "../../lib/format";
import { capitalizar, termino } from "../../lib/termino";
import { BarList } from "../../ui/BarList";
import { DataTable } from "../../ui/DataTable";
import { Nota } from "../../ui/Nota";
import { Panel } from "../../ui/Panel";
import { ListaOrigenes } from "../../ui/Procedencia";
import { StatList } from "../../ui/StatList";

export function Condicion({ d }: PropsSeccion) {
  const { t } = useTranslation();
  const c = d.condicion;
  const inspeccionados = d.resumen.tramos - d.resumen.tramos_sin_inspeccion.length;
  return (
    <>
      <Panel titulo={t("estado.panel")}>
        <StatList
          datos={[
            { etiqueta: t("estado.condicionMedia"), valor: nf(c.indice_medio, 1) },
            { etiqueta: t("estado.inspeccionados"), valor: t("estado.deTotal", { n: nf(inspeccionados), total: nf(d.resumen.tramos) }) },
          ]}
        />
        <BarList
          etiqueta={t("estado.reparto")}
          barras={c.por_categoria.map((x) => ({
            etiqueta: capitalizar(termino(x.categoria)),
            valor: t("estado.porcentajeCamino", { n: nf(x.porcentaje_km) }),
            proporcion: x.porcentaje_km / 100,
            detalle: t("estado.detalleBarra", { tramos: t("comun.tramos", { count: x.tramos, n: nf(x.tramos) }), km: nf(x.km, 2) }),
          }))}
        />
        <Nota>{t("estado.nota")}</Nota>
      </Panel>
      <Panel titulo={t("estado.panelDanos")}>
        <DataTable
          etiqueta={t("estado.panelDanos")}
          filas={c.danos_frecuentes}
          clave={(x) => x.tipo}
          columnas={[
            { titulo: t("estado.colDano"), celda: (x) => x.nombre },
            { titulo: t("estado.colSeveridad"), celda: (x) => capitalizar(termino(x.severidad_maxima)) },
            { titulo: t("estado.colTramos"), numerica: true, celda: (x) => nf(x.tramos) },
            { titulo: t("estado.colExtension"), numerica: true, celda: (x) => `${nf(x.extension_media_pct, 1)} %` },
          ]}
        />
      </Panel>
      <Panel titulo={t("comun.deDondeSale")}>
        <ListaOrigenes origenes={c.origen} />
      </Panel>
    </>
  );
}
