import { useTranslation } from "react-i18next";
import { nf } from "../../lib/format";
import { capitalizar, termino } from "../../lib/termino";
import { DataTable } from "../../ui/DataTable";
import { LinkButton } from "../../ui/LinkButton";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Panel } from "../../ui/Panel";
import { ListaOrigenes } from "../../ui/Procedencia";
import { StatList } from "../../ui/StatList";
import type { PropsSeccion } from "./secciones";

export function Evidencia({ d }: PropsSeccion) {
  const { t } = useTranslation();
  const e = d.evidencia;
  const base = `/proyecto/${encodeURIComponent(d.proyecto.id)}/evidencia`;

  return (
    <>
      <Panel titulo={t("evidencia.panel")}>
        <Nota>{t("evidencia.intro")}</Nota>
        {e.error && <Notice intent="error">{e.error}</Notice>}
        {e.alerta_privacidad && <Notice intent="warning">{e.alerta_privacidad}</Notice>}
        <StatList
          datos={[
            { etiqueta: t("evidencia.videos"), valor: nf(e.n_videos) },
            { etiqueta: t("evidencia.fotogramas"), valor: nf(e.fotogramas) },
            { etiqueta: t("evidencia.conDano"), valor: nf(e.marcados_con_dano) },
            { etiqueta: t("evidencia.sinDano"), valor: nf(e.marcados_sin_dano) },
          ]}
        />
        <div>
          <LinkButton to={`${base}/registrar`}>{t("evidencia.registrar")}</LinkButton>
        </div>
        {e.videos.length === 0 ? (
          <Nota>{t("evidencia.vacio")}</Nota>
        ) : (
          <DataTable
            etiqueta={t("evidencia.tabla")}
            filas={e.videos}
            clave={(v) => v.video_id}
            columnas={[
              { titulo: t("evidencia.colVideo"), celda: (v) => `${v.video_id} · ${v.nombre_original}` },
              {
                titulo: t("evidencia.colCaptura"),
                celda: (v) => `${v.fecha_captura} · ${v.condiciones ? capitalizar(t(`evidencia.condicion.${v.condiciones}`, { defaultValue: v.condiciones })) : t("evidencia.sinCondiciones")}`,
              },
              {
                titulo: t("evidencia.colGrabado"),
                celda: (v) =>
                  `${v.grabado_por} · ${v.origen === "propio" ? t("evidencia.propio") : v.consentimiento ? t("evidencia.deOtraConsentimiento") : t("evidencia.deOtraSinConsentimiento")}`,
              },
              { titulo: t("evidencia.colTraza"), celda: (v) => (v.traza ? t("evidencia.traza", { m: nf(v.traza.longitud_m), puntos: nf(v.traza.puntos) }) : "—") },
              {
                titulo: t("evidencia.colEstado"),
                celda: (v) =>
                  `${t(`evidencia.estado.${v.estado}`, { defaultValue: termino(v.estado) })} · ${v.fotogramas ? t("evidencia.fotogramas", { count: v.fotogramas, n: nf(v.fotogramas) }) : t("evidencia.sinExtraer")}`,
              },
              {
                titulo: t("evidencia.colAcciones"),
                celda: (v) => (
                  <>
                    <LinkButton to={`${base}/${encodeURIComponent(v.video_id)}/extraer`} tono="discreto">
                      {v.fotogramas ? t("evidencia.reextraer") : t("evidencia.extraer")}
                    </LinkButton>
                    {v.fotogramas > 0 && <LinkButton to={`${base}/${encodeURIComponent(v.video_id)}/revisar`}>{t("evidencia.revisar")}</LinkButton>}
                  </>
                ),
              },
            ]}
          />
        )}
      </Panel>
      <Panel titulo={t("comun.deDondeSale")}>
        <ListaOrigenes origenes={e.origen} />
      </Panel>
    </>
  );
}
