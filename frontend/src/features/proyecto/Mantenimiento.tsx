import { useTranslation } from "react-i18next";
import { lempiras, nf } from "../../lib/format";
import { capitalizar, termino } from "../../lib/termino";
import { DataTable } from "../../ui/DataTable";
import { Desplegable } from "../../ui/Desplegable";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Panel } from "../../ui/Panel";
import { Procedencia } from "../../ui/Procedencia";
import { StatList } from "../../ui/StatList";
import type { PropsSeccion } from "./secciones";

export function Mantenimiento({ d }: PropsSeccion) {
  const { t } = useTranslation();
  const m = d.mantenimiento;
  const r = m.resumen;
  // Nombre del tratamiento tal como lo da la API en «Tratamiento y costo»; si no aparece ahí, su código.
  const nombreTratamiento = (id: string) => d.tratamiento_costo.por_tratamiento.find((x) => x.tratamiento === id)?.nombre ?? id;
  const regimen = (x: string | null) => (x ? capitalizar(termino(x)) : t("mantenimiento.sinRegimen"));
  const ciclo = (anios: number | null) => (anios ? t("mantenimiento.ciclo", { count: anios, n: nf(anios) }) : "—");

  return (
    <>
      <Panel titulo={t("mantenimiento.panelCosto")}>
        <StatList
          datos={[
            { etiqueta: t("mantenimiento.ahora"), valor: lempiras(r.conservacion_ahora) },
            { etiqueta: t("mantenimiento.anual"), valor: lempiras(r.conservacion_anual_equivalente) },
            {
              etiqueta: t("mantenimiento.capital"),
              valor: t("mantenimiento.capitalValor", { tramos: t("comun.tramos", { count: r.capital_pendiente.tramos, n: nf(r.capital_pendiente.tramos) }), costo: lempiras(r.capital_pendiente.costo) }),
            },
            { etiqueta: t("mantenimiento.sinTratamiento"), valor: nf(r.sin_tratamiento_o_costo) },
          ]}
        />
        <Nota>{t("mantenimiento.notaCosto")}</Nota>
        <Notice intent="warning" titulo={t("mantenimiento.historialTitulo")}>
          {m.sin_historial.nota} <Procedencia estado={m.sin_historial.estado} fuente={m.sin_historial.fuente} />
        </Notice>
      </Panel>

      <Panel titulo={t("mantenimiento.panelRegimen")}>
        <DataTable
          etiqueta={t("mantenimiento.tablaRegimen")}
          filas={Object.entries(r.por_regimen).map(([id, v]) => ({ id, ...v }))}
          clave={(f) => f.id}
          columnas={[
            { titulo: t("mantenimiento.colRegimen"), celda: (f) => regimen(f.id) },
            { titulo: t("mantenimiento.colTramos"), numerica: true, celda: (f) => nf(f.tramos) },
            { titulo: t("mantenimiento.colLongitud"), numerica: true, celda: (f) => `${nf(f.km, 1)} km` },
            { titulo: t("mantenimiento.colCosto"), numerica: true, celda: (f) => lempiras(f.costo) },
          ]}
        />
      </Panel>

      <Panel titulo={t("mantenimiento.panelCiclos")}>
        <DataTable
          etiqueta={t("mantenimiento.tablaCiclos")}
          filas={m.regimenes}
          clave={(x) => x.tratamiento}
          columnas={[
            { titulo: t("mantenimiento.colTratamiento"), celda: (x) => nombreTratamiento(x.tratamiento) },
            { titulo: t("mantenimiento.colRegimen"), celda: (x) => regimen(x.regimen) },
            { titulo: t("mantenimiento.colCiclo"), numerica: true, celda: (x) => ciclo(x.ciclo_anios) },
            { titulo: t("mantenimiento.colOrigen"), celda: (x) => <Procedencia estado={x.estado} fuente={x.fuente} /> },
          ]}
        />
      </Panel>

      <Panel titulo={t("mantenimiento.panelNotas")}>
        <Desplegable
          elementos={m.regimenes
            .filter((x) => x.nota)
            .map((x) => ({ id: x.tratamiento, titulo: nombreTratamiento(x.tratamiento), contenido: <Nota>{x.nota}</Nota> }))}
        />
      </Panel>
    </>
  );
}
