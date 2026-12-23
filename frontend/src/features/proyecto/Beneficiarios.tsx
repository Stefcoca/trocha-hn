import { useTranslation } from "react-i18next";
import type { PropsSeccion } from "./secciones";
import { nf } from "../../lib/format";
import { capitalizar, termino } from "../../lib/termino";
import { DataTable } from "../../ui/DataTable";
import { Nota } from "../../ui/Nota";
import { Panel } from "../../ui/Panel";
import { ListaOrigenes } from "../../ui/Procedencia";
import { StatList } from "../../ui/StatList";

export function Beneficiarios({ d }: PropsSeccion) {
  const { t } = useTranslation();
  const b = d.beneficiarios_territorio;
  const minutos = (v: number | null) => (v == null ? "—" : t("beneficiarios.minutos", { n: nf(v, 1) }));
  return (
    <>
      <Panel titulo={t("beneficiarios.panel")}>
        <StatList
          datos={[
            { etiqueta: t("beneficiarios.poblacionDirecta"), valor: nf(b.poblacion_directa) },
            { etiqueta: t("beneficiarios.poblacionAcumulada"), valor: nf(b.poblacion_acumulada_max) },
            { etiqueta: t("beneficiarios.viviendas"), valor: nf(b.viviendas) },
            { etiqueta: t("beneficiarios.comunidades"), valor: nf(b.comunidades) },
            { etiqueta: t("beneficiarios.escuelas"), valor: nf(b.escuelas) },
            { etiqueta: t("beneficiarios.centrosSalud"), valor: nf(b.centros_salud) },
            { etiqueta: t("beneficiarios.areaProductiva"), valor: t("beneficiarios.hectareas", { n: nf(b.area_productiva_ha) }) },
            { etiqueta: t("beneficiarios.deElla"), valor: t("beneficiarios.hectareas", { n: nf(b.area_cafe_ha) }) },
          ]}
        />
        <Nota>{t("beneficiarios.nota")}</Nota>
      </Panel>
      <Panel titulo={t("beneficiarios.panelComunidades")}>
        <DataTable
          etiqueta={t("beneficiarios.panelComunidades")}
          filas={b.comunidades_principales}
          clave={(c) => c.nombre}
          columnas={[
            { titulo: t("beneficiarios.colComunidad"), celda: (c) => c.nombre },
            { titulo: t("beneficiarios.colPoblacion"), numerica: true, celda: (c) => nf(c.poblacion) },
            { titulo: t("beneficiarios.colEscuela"), numerica: true, celda: (c) => minutos(c.tiempo_escuela_min) },
            { titulo: t("beneficiarios.colSalud"), numerica: true, celda: (c) => minutos(c.tiempo_salud_min) },
          ]}
        />
      </Panel>
      <Panel titulo={t("beneficiarios.panelMunicipios")}>
        <DataTable
          etiqueta={t("beneficiarios.panelMunicipios")}
          filas={b.municipios}
          clave={(m) => m.codigo}
          columnas={[
            { titulo: t("beneficiarios.colMunicipio"), celda: (m) => `${m.municipio} (${m.departamento})` },
            { titulo: t("beneficiarios.colLongitud"), numerica: true, celda: (m) => `${nf(m.km_en_proyecto, 1)} km` },
            {
              titulo: t("beneficiarios.colVulnerabilidad"),
              celda: (m) => (m.vulnerabilidad ? `${capitalizar(termino(m.vulnerabilidad.categoria))} (${nf(m.vulnerabilidad.indice, 1)})` : t("beneficiarios.sinDato")),
            },
            { titulo: t("beneficiarios.colPosicion"), numerica: true, celda: (m) => (m.vulnerabilidad ? `#${nf(m.vulnerabilidad.posicion)}` : "—") },
            { titulo: t("beneficiarios.colConfianza"), numerica: true, celda: (m) => (m.vulnerabilidad ? `${nf(m.vulnerabilidad.confianza_datos_pct)} %` : "—") },
          ]}
        />
      </Panel>
      <Panel titulo={t("comun.deDondeSale")}>
        <ListaOrigenes origenes={b.origen} />
      </Panel>
    </>
  );
}
