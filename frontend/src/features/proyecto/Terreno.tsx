import { useTranslation } from "react-i18next";
import { nf } from "../../lib/format";
import { AlertList } from "../../ui/AlertList";
import { DataTable } from "../../ui/DataTable";
import { LineChart } from "../../ui/LineChart";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Panel } from "../../ui/Panel";
import { Procedencia } from "../../ui/Procedencia";
import { StatList } from "../../ui/StatList";
import type { PropsSeccion } from "./secciones";

export function Terreno({ d }: PropsSeccion) {
  const { t } = useTranslation();
  const te = d.terreno;
  if (!te.disponible || !te.estadisticas || !te.perfil) {
    return <Notice intent="info">{te.motivo ?? t("terreno.sinDem")}</Notice>;
  }
  const e = te.estadisticas;
  const elevaciones = te.perfil.z.filter((v): v is number => v !== null);
  const metros = (n: number) => t("terreno.metros", { n: nf(n, 1) });
  const pct = (n: number) => t("terreno.porcentaje", { n: nf(n, 1) });
  return (
    <>
      <Panel titulo={t("terreno.panelResumen")}>
        <StatList
          datos={[
            { etiqueta: t("terreno.elevacionMin"), valor: metros(e.elevacion_min_m) },
            { etiqueta: t("terreno.elevacionMax"), valor: metros(e.elevacion_max_m) },
            { etiqueta: t("terreno.subida"), valor: metros(e.subida_m) },
            { etiqueta: t("terreno.bajada"), valor: metros(e.bajada_m) },
            { etiqueta: t("terreno.pendienteMedia"), valor: pct(e.pendiente_media_abs_pct) },
            { etiqueta: t("terreno.pendienteMax"), valor: pct(e.pendiente_max_abs_pct) },
            { etiqueta: t("terreno.longitud"), valor: metros(e.longitud_m) },
          ]}
        />
        {e.pct_sin_dato > 0 && <AlertList etiqueta={t("terreno.advertencias")} alertas={[t("terreno.sinDato", { n: nf(e.pct_sin_dato, 1) })]} />}
        {te.advertencias.length > 0 && <AlertList etiqueta={t("terreno.advertencias")} alertas={te.advertencias} />}
      </Panel>

      <Panel titulo={t("terreno.panelPerfil")}>
        <LineChart
          etiqueta={t("terreno.perfilDescripcion", { ini: nf(Math.min(...elevaciones)), fin: nf(Math.max(...elevaciones)) })}
          x={te.perfil.s}
          y={te.perfil.z}
          formatoX={(n) => nf(n)}
          formatoY={(n) => nf(n)}
          tituloX={t("terreno.ejeX")}
          tituloY={t("terreno.ejeY")}
        />
      </Panel>

      <Panel titulo={t("terreno.panelUmbrales")}>
        <DataTable
          etiqueta={t("terreno.tablaUmbrales")}
          filas={te.umbrales}
          clave={(u) => u.id}
          columnas={[
            { titulo: t("terreno.colUmbral"), celda: (u) => u.nombre },
            { titulo: t("terreno.colLimite"), celda: (u) => t("terreno.limite", { criterio: u.criterio, n: nf(u.pendiente_pct) }) },
            { titulo: t("terreno.colSobre"), numerica: true, celda: (u) => t("terreno.sobre", { km: nf(u.km_sobre, 2), pct: nf(u.porcentaje_del_camino, 1) }) },
            { titulo: t("terreno.colOrigen"), celda: (u) => <Procedencia estado={u.estado} fuente={u.fuente} /> },
          ]}
        />
      </Panel>

      {te.dem && (
        <Panel titulo={t("terreno.panelDem")}>
          <Nota>{t("terreno.dem", { archivo: te.dem.archivo, res: nf(te.dem.resolucion_m), fuente: te.dem.fuente ?? t("procedencia.sinFuente") })}</Nota>
          {te.dem.ficticio && <Nota>{t("terreno.demMaqueta")}</Nota>}
          {te.dem.experimental && <Notice intent="warning">{t("terreno.demExperimental", { fuente: te.dem.fuente ?? t("procedencia.sinFuente") })}</Notice>}
        </Panel>
      )}
    </>
  );
}
