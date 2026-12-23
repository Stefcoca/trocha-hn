import { useTranslation } from "react-i18next";
import type { PropsSeccion } from "./secciones";
import { lempiras, nf } from "../../lib/format";
import { DataTable } from "../../ui/DataTable";
import { Nota } from "../../ui/Nota";
import { Panel } from "../../ui/Panel";
import { ListaOrigenes, Procedencia } from "../../ui/Procedencia";
import { StatList } from "../../ui/StatList";

export function Tratamiento({ d }: PropsSeccion) {
  const { t } = useTranslation();
  const c = d.tratamiento_costo;
  return (
    <>
      <Panel titulo={t("tratamiento.panelCosto")}>
        <StatList datos={[{ etiqueta: t("tratamiento.costoTotal"), valor: lempiras(c.costo_estimado_sistema) }]} />
        <Nota>{t("tratamiento.nota")}</Nota>
      </Panel>
      <Panel titulo={t("tratamiento.panelSugerido")}>
        <DataTable
          etiqueta={t("tratamiento.tablaSugerido")}
          filas={c.por_tratamiento}
          clave={(x) => x.tratamiento}
          columnas={[
            { titulo: t("tratamiento.colTratamiento"), celda: (x) => x.nombre },
            { titulo: t("tratamiento.colTramos"), numerica: true, celda: (x) => nf(x.tramos) },
            { titulo: t("tratamiento.colLongitud"), numerica: true, celda: (x) => `${nf(x.km, 1)} km` },
            { titulo: t("tratamiento.colCosto"), numerica: true, celda: (x) => lempiras(x.costo) },
            { titulo: t("tratamiento.colOrigen"), celda: (x) => <Procedencia estado={x.estado} fuente={x.fuente} /> },
          ]}
        />
      </Panel>
      <Panel titulo={t("tratamiento.panelPartidas")}>
        <DataTable
          etiqueta={t("tratamiento.tablaPartidas")}
          filas={c.partidas}
          clave={(x) => x.tratamiento}
          columnas={[
            { titulo: t("tratamiento.colPartida"), celda: (x) => x.nombre },
            { titulo: t("tratamiento.colCantidad"), numerica: true, celda: (x) => `${nf(x.cantidad, 1)} ${x.unidad}` },
            { titulo: t("tratamiento.colUnitario"), numerica: true, celda: (x) => lempiras(x.costo_unitario) },
            { titulo: t("tratamiento.colCosto"), numerica: true, celda: (x) => lempiras(x.costo) },
            { titulo: t("tratamiento.colOrigen"), celda: (x) => <Procedencia estado={x.estado_costo} fuente={x.fuente_costo} /> },
          ]}
        />
      </Panel>
      <Panel titulo={t("comun.deDondeSale")}>
        <ListaOrigenes origenes={c.origen} />
      </Panel>
    </>
  );
}
