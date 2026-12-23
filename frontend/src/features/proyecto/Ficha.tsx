import { useState } from "react";
import { useTranslation } from "react-i18next";
import { enviarJson } from "../../api/client";
import type { VariableFicha } from "../../api/types";
import { nf } from "../../lib/format";
import { capitalizar, termino } from "../../lib/termino";
import { AlertList } from "../../ui/AlertList";
import { Boton } from "../../ui/Boton";
import { DataTable } from "../../ui/DataTable";
import { LinkButton } from "../../ui/LinkButton";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Panel } from "../../ui/Panel";
import { Procedencia } from "../../ui/Procedencia";
import { StatList } from "../../ui/StatList";
import type { PropsSeccion } from "./secciones";

// «Gestión» (tratamiento propuesto, presupuesto, fase del ciclo) no se muestra: el sistema no da seguimiento de proyectos (ver CLAUDE.md).
const GRUPOS_OCULTOS = ["gestion"];
// Valores que la API entrega como palabra fija y se traducen.
const VALORES_CON_TERMINO = ["superficie", "clasificacion", "nivel_ambiental", "origen_datos"];

export function Ficha({ d, recargar }: PropsSeccion) {
  const { t } = useTranslation();
  const [error, setError] = useState<string | null>(null);
  const f = d.ficha;
  const id = d.proyecto.id;

  const visibles = f.variables.filter((v) => !GRUPOS_OCULTOS.includes(v.grupo));
  const aplicables = visibles.filter((v) => v.estado !== "no_disponible");
  const completas = aplicables.filter((v) => v.estado === "completa").length;
  const nombre = (v: { id: string; nombre: string }) => t(`ficha.variable.${v.id}`, { defaultValue: v.nombre });

  const valor = (v: VariableFicha): string => {
    if (v.valor == null || v.valor === "") return v.estado === "no_disponible" ? t("ficha.noDisponible") : t("ficha.pendiente");
    if (typeof v.valor === "number") return `${nf(v.valor, Number.isInteger(v.valor) ? 0 : 2)}${v.unidad ? ` ${v.unidad}` : ""}`;
    const texto = VALORES_CON_TERMINO.includes(v.id) ? capitalizar(termino(v.valor)) : v.valor;
    return `${texto}${v.unidad ? ` ${v.unidad}` : ""}`;
  };

  const usarCentro = async () => {
    if (!f.coordenada_sugerida) return;
    setError(null);
    try {
      await enviarJson(`/api/proyectos/${encodeURIComponent(id)}/ficha`, "PUT", f.coordenada_sugerida);
      recargar();
    } catch (e) {
      setError(t("ficha.errorGuardar", { error: (e as Error).message }));
    }
  };

  return (
    <>
      <Panel titulo={t("ficha.panel")}>
        <StatList
          datos={[
            {
              etiqueta: t("ficha.completas", { n: nf(completas), total: nf(aplicables.length) }),
              valor: `${nf(aplicables.length ? (completas / aplicables.length) * 100 : 0)} %`,
            },
          ]}
        />
        {f.resumen.obligatorias_pendientes.length > 0 && (
          <AlertList
            etiqueta={t("ficha.obligatoriasTitulo")}
            alertas={[t("ficha.obligatorias", { nombres: f.resumen.obligatorias_pendientes.map((x) => nombre({ id: x, nombre: x })).join(", ") })]}
          />
        )}
        {f.coordenada_sugerida && (
          <Notice intent="info">
            {t("ficha.sinCoordenada", { lat: nf(f.coordenada_sugerida.lat, 5), lon: nf(f.coordenada_sugerida.lon, 5) })}
            <Boton tono="discreto" onClick={usarCentro}>
              {t("ficha.usarCentro")}
            </Boton>
          </Notice>
        )}
        {error && <Notice intent="error">{error}</Notice>}
        <div>
          <LinkButton to={`/proyecto/${encodeURIComponent(id)}/editar`}>{t("ficha.editar")}</LinkButton>
        </div>
      </Panel>

      {f.grupos
        .filter((g) => !GRUPOS_OCULTOS.includes(g.id))
        .map((g) => {
          const grupo = t(`ficha.grupo.${g.id}`, { defaultValue: g.nombre });
          return (
            <Panel key={g.id} titulo={grupo}>
              <DataTable
                etiqueta={t("ficha.tabla", { grupo })}
                filas={visibles.filter((v) => v.grupo === g.id)}
                clave={(v) => v.id}
                columnas={[
                  { titulo: t("ficha.colVariable"), celda: (v) => `${nombre(v)}${v.obligatoria ? " *" : ""}` },
                  { titulo: t("ficha.colValor"), celda: valor },
                  { titulo: t("ficha.colTipo"), celda: (v) => termino(v.origen) },
                  { titulo: t("ficha.colProcedencia"), celda: (v) => v.procedencia ?? "—" },
                ]}
              />
            </Panel>
          );
        })}

      <Panel titulo={t("ficha.panelOrigen")}>
        <Nota>{t("ficha.notaTipos")}</Nota>
        <Procedencia estado={f.origen.estado} fuente={f.origen.fuente} />
      </Panel>
    </>
  );
}
