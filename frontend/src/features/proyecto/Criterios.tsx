import { useTranslation } from "react-i18next";
import { textoDeEspecificacion } from "../../lib/especificacion";
import { nf } from "../../lib/format";
import { termino } from "../../lib/termino";
import { DataTable } from "../../ui/DataTable";
import { Desplegable } from "../../ui/Desplegable";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Panel } from "../../ui/Panel";
import { Procedencia } from "../../ui/Procedencia";
import type { PropsSeccion } from "./secciones";

/** Nombre corto de una fuente de criterios: «Balasto · SIECA, Manual…» → «SIECA, Manual…». */
const corto = (nombre: string) => nombre.split(" · ")[1] ?? nombre;

export function Criterios({ d }: PropsSeccion) {
  const { t } = useTranslation();
  const k = d.criterios;
  const activo = k.bloques.flatMap((b) => b.perfiles).find((p) => p.activo);

  return (
    <>
      {!k.aplica ? (
        <Notice intent="info">{t("criterios.noAplica")}</Notice>
      ) : (
        <>
          {k.decision && activo ? (
            <Notice intent="warning" titulo={`${t("criterios.activaTitulo", { nombre: corto(activo.nombre) })}${k.decision.estado ? ` (${termino(k.decision.estado)})` : ""}`}>
              {k.decision.nota}
            </Notice>
          ) : (
            <Notice intent="info">{t("criterios.sinActiva")}</Notice>
          )}
          <Nota>{t("criterios.notaVarian")}</Nota>

          {k.bloques.map((b) => {
            const bloque = t(`criterios.bloque.${b.bloque}`, { defaultValue: b.bloque });
            const filas = Object.entries(b.criterios).map(([id, porFuente]) => ({ id, porFuente }));
            return (
              <Panel key={b.bloque} titulo={bloque}>
                <DataTable
                  etiqueta={t("criterios.tablaBloque", { bloque })}
                  filas={filas}
                  clave={(f) => f.id}
                  columnas={[
                    { titulo: t("criterios.colCriterio"), celda: (f) => t(`criterios.criterio.${f.id}`, { defaultValue: f.id }) },
                    ...b.perfiles.map((p) => ({
                      titulo: `${corto(p.nombre)}${p.activo ? ` · ${t("criterios.activa")}` : ""}`,
                      celda: (f: (typeof filas)[number]) => {
                        const c = f.porFuente[p.id];
                        if (!c) return t("criterios.sinDato");
                        if (c.dato === "no_consta") return t("criterios.noConsta");
                        if (c.dato === "no_exigido") return t("criterios.noExigido");
                        return c.spec ? `${textoDeEspecificacion(c.spec)}${c.spec.equivale ? ` (${c.spec.equivale})` : ""}` : t("criterios.sinDato");
                      },
                    })),
                  ]}
                />
                <DataTable
                  etiqueta={t("criterios.tablaOrigen", { bloque })}
                  filas={b.perfiles}
                  clave={(p) => p.id}
                  columnas={[
                    { titulo: t("criterios.colFuente"), celda: (p) => corto(p.nombre) },
                    { titulo: t("criterios.colEstado"), celda: (p) => <Procedencia estado={p.estado} fuente={p.fuente} /> },
                    { titulo: t("criterios.colReferencia"), celda: (p) => p.referencia || t("criterios.sinReferencia") },
                  ]}
                />
              </Panel>
            );
          })}
        </>
      )}

      {d.fuentes.length > 0 && (
        <Panel titulo={t("criterios.panelFuentes", { n: nf(d.fuentes.length) })}>
          <Desplegable
            elementos={d.fuentes.map((f) => ({
              id: f.id,
              titulo: f.nombre,
              contenido: (
                <>
                  {f.donde && <Nota>{t("criterios.donde", { donde: f.donde })}</Nota>}
                  {f.verificacion && <Nota>{t("criterios.verificacion", { texto: f.verificacion })}</Nota>}
                </>
              ),
            }))}
          />
        </Panel>
      )}
    </>
  );
}
