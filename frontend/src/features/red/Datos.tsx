import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useApi } from "../../api/client";
import { useMeta } from "../../api/meta";
import type { Inventario, Normativas } from "../../api/types";
import { nf } from "../../lib/format";
import { termino } from "../../lib/termino";
import { Cargando } from "../../ui/Cargando";
import { DataTable } from "../../ui/DataTable";
import { Desplegable } from "../../ui/Desplegable";
import { EnlaceExterno } from "../../ui/EnlaceExterno";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Panel } from "../../ui/Panel";
import { Selector } from "../../ui/Selector";
import { StatList } from "../../ui/StatList";

const SECCIONES = ["inventario", "fuentes", "gee", "normativas", "supuestos"] as const;
type Seccion = (typeof SECCIONES)[number];

function Inventarios({ inv }: { inv: Inventario }) {
  const { t } = useTranslation();
  const meta = useMeta();
  return (
    <>
      <Panel titulo={t("datos.inventario.titulo")}>
        <StatList
          datos={[
            { etiqueta: t("datos.inventario.reales"), valor: nf(inv.resumen.REAL) },
            { etiqueta: t("datos.inventario.maqueta"), valor: nf(inv.resumen.MAQUETA) },
            { etiqueta: t("datos.inventario.faltantes"), valor: nf(inv.resumen.FALTANTE) },
          ]}
        />
        {meta.datos?.avisos.map((aviso) => (
          <Notice key={aviso} intent="warning">
            {aviso}
          </Notice>
        ))}
        <Nota>{t("datos.inventario.como")}</Nota>
      </Panel>
      <Desplegable
        elementos={inv.internos.map((d) => ({
          id: d.id,
          titulo: t("datos.inventario.encabezado", { nombre: d.nombre, estado: t(`datos.estado.${d.estado}`, { defaultValue: d.estado }) }),
          contenido: (
            <>
              <Nota>
                {t("datos.inventario.ficha", {
                  id: d.id,
                  geometria: d.geometria ?? t("datos.inventario.tabla"),
                  registros: nf(d.registros),
                  modulos: d.modulos.join(", "),
                })}
                {d.opcional ? ` · ${t("datos.inventario.opcional")}` : ""}
              </Nota>
              <Nota>{t("datos.inventario.carpeta", { carpeta: d.carpeta_real })}</Nota>
              {d.errores_real.length > 0 && (
                <Notice intent="error" titulo={t("datos.inventario.rechazado", { archivo: (d.archivo_real_rechazado ?? "").split("/").pop() })}>
                  {d.errores_real.join(" · ")}
                </Notice>
              )}
              {d.nota && <Nota>{d.nota}</Nota>}
              {d.columnas.length > 0 && (
                <DataTable
                  etiqueta={t("datos.inventario.columnas", { n: nf(d.columnas.length) })}
                  filas={d.columnas}
                  clave={(c) => c.nombre}
                  columnas={[
                    { titulo: t("datos.inventario.colNombre"), celda: (c) => c.nombre },
                    { titulo: t("datos.inventario.colRequerida"), celda: (c) => (c.requerido === false ? t("datos.inventario.opcional") : t("datos.inventario.requerida")) },
                    { titulo: t("datos.inventario.colDescripcion"), celda: (c) => `${c.descripcion ?? ""}${c.valores ? ` [${c.valores.join(", ")}]` : ""}` },
                  ]}
                />
              )}
              {d.fuentes.length > 0 && <Nota>{t("datos.inventario.fuentes", { lista: d.fuentes.map((f) => f.nombre).join(" · ") })}</Nota>}
            </>
          ),
        }))}
      />
    </>
  );
}

function Fuentes({ inv }: { inv: Inventario }) {
  const { t } = useTranslation();
  return (
    <Panel titulo={t("datos.fuentes.titulo")}>
      <Nota>{t("datos.fuentes.intro")}</Nota>
      <Desplegable
        elementos={inv.fuentes.map((f) => ({
          id: f.id,
          titulo: t("datos.fuentes.encabezado", { nombre: f.nombre, prioridad: f.prioridad }),
          contenido: (
            <>
              <Nota>{t("datos.fuentes.oficial", { institucion: f.oficial.institucion })}</Nota>
              <Nota>{f.oficial.como}</Nota>
              {f.oficial.url ? <EnlaceExterno url={f.oficial.url} /> : <Nota>{t("datos.fuentes.sinEnlace")}</Nota>}
              <Nota>{t("datos.fuentes.verificacion", { texto: f.oficial.verificacion })}</Nota>
              {f.alternativas.length > 0 && (
                <DataTable
                  etiqueta={t("datos.fuentes.alternativas")}
                  filas={f.alternativas}
                  clave={(a) => a.nombre}
                  columnas={[
                    { titulo: t("datos.fuentes.colAlternativa"), celda: (a) => a.nombre },
                    { titulo: t("datos.fuentes.colVerificacion"), celda: (a) => a.verificacion },
                    { titulo: t("datos.fuentes.colEnlace"), celda: (a) => (a.url ? <EnlaceExterno url={a.url} /> : "—") },
                  ]}
                />
              )}
              <Nota>{t("datos.fuentes.detalle", { formato: f.formato, escala: f.escala, licencia: f.licencia })}</Nota>
              <Nota>{f.notas}</Nota>
            </>
          ),
        }))}
      />
    </Panel>
  );
}

function Gee({ inv }: { inv: Inventario }) {
  const { t } = useTranslation();
  const g = inv.gee;
  return (
    <Panel titulo={t("datos.gee.titulo")}>
      <Notice intent="info">{t("datos.gee.sinLlamadas")}</Notice>
      <Notice intent="warning" titulo={t("datos.gee.licencia")}>
        {g.licencia} {g.verificacion_licencia}
      </Notice>
      <Notice intent="warning">{g.limites}</Notice>
      <DataTable
        etiqueta={t("datos.gee.titulo")}
        filas={g.colecciones}
        clave={(c) => c.id}
        columnas={[
          { titulo: t("datos.gee.colColeccion"), celda: (c) => c.id },
          { titulo: t("datos.gee.colTema"), celda: (c) => `${c.tema} (${c.resolucion})` },
          { titulo: t("datos.gee.colUso"), celda: (c) => c.uso },
          { titulo: t("datos.gee.colVerificacion"), celda: (c) => c.verificacion },
        ]}
      />
    </Panel>
  );
}

function Documentos({ nor }: { nor: Normativas }) {
  const { t } = useTranslation();
  return (
    <Panel titulo={t("datos.normativas.titulo")}>
      <Nota>{t("datos.normativas.intro")}</Nota>
      <Desplegable
        elementos={nor.normativas.map((n) => ({
          id: n.id,
          titulo: t("datos.normativas.encabezado", { nombre: n.nombre, ambito: n.ambito }),
          contenido: (
            <>
              <Nota>{n.que_es}</Nota>
              <Nota>{t("datos.normativas.uso", { texto: n.uso_en_sistema })}</Nota>
              <Nota>{t("datos.normativas.donde", { texto: n.donde })}</Nota>
              <Nota>{t("datos.normativas.verificacion", { texto: n.verificacion })}</Nota>
              {(n.refleja ?? []).length > 0 && <Nota>{t("datos.normativas.refleja", { lista: (n.refleja ?? []).join(", ") })}</Nota>}
            </>
          ),
        }))}
      />
    </Panel>
  );
}

function Supuestos({ nor }: { nor: Normativas }) {
  const { t } = useTranslation();
  return (
    <Panel titulo={t("datos.supuestos.titulo")}>
      <StatList
        datos={[
          { etiqueta: t("datos.supuestos.supuestos"), valor: nf(nor.resumen.supuesto) },
          { etiqueta: t("datos.supuestos.referenciados"), valor: nf(nor.resumen.referenciado) },
          { etiqueta: t("datos.supuestos.decisiones"), valor: nf(nor.resumen.decision_usuaria) },
        ]}
      />
      <Nota>{t("datos.supuestos.intro")}</Nota>
      <DataTable
        etiqueta={t("datos.supuestos.titulo")}
        filas={nor.trazabilidad}
        clave={(f) => f.ruta}
        columnas={[
          { titulo: t("datos.supuestos.colElemento"), celda: (f) => f.elemento },
          { titulo: t("datos.supuestos.colRuta"), celda: (f) => f.ruta },
          { titulo: t("datos.supuestos.colEstado"), celda: (f) => termino(f.estado) },
          { titulo: t("datos.supuestos.colFuente"), celda: (f) => `${f.fuente_nombre ?? t("procedencia.sinFuente")}${f.nota ? ` · ${f.nota}` : ""}` },
        ]}
      />
    </Panel>
  );
}

/** Vista «Datos» de la red general: qué datos hay cargados, de dónde salen, y todo lo que sigue siendo supuesto. */
export function Datos() {
  const { t } = useTranslation();
  const [seccion, setSeccion] = useState<Seccion>("inventario");
  const inventario = useApi<Inventario>("/api/inventario");
  const normativas = useApi<Normativas>("/api/normativas");
  const error = inventario.error ?? normativas.error;
  if (error) return <Notice intent="error">{t("datos.error", { error })}</Notice>;
  if (!inventario.datos || !normativas.datos) return <Cargando />;
  return (
    <>
      <Selector etiqueta={t("datos.seccion")} valor={seccion} onCambio={(v) => setSeccion(v as Seccion)} opciones={SECCIONES.map((s) => ({ valor: s, etiqueta: t(`datos.secciones.${s}`) }))} />
      {seccion === "inventario" && <Inventarios inv={inventario.datos} />}
      {seccion === "fuentes" && <Fuentes inv={inventario.datos} />}
      {seccion === "gee" && <Gee inv={inventario.datos} />}
      {seccion === "normativas" && <Documentos nor={normativas.datos} />}
      {seccion === "supuestos" && <Supuestos nor={normativas.datos} />}
    </>
  );
}
