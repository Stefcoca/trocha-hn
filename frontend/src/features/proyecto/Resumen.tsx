import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { useApi } from "../../api/client";
import { useMeta } from "../../api/meta";
import type { Tramos } from "../../api/types";
import { categoriaDeCondicion, etiquetaDeCondicion } from "../../lib/condicion";
import { lempiras, nf } from "../../lib/format";
import { capitalizar, termino } from "../../lib/termino";
import { AlertList } from "../../ui/AlertList";
import { Cargando } from "../../ui/Cargando";
import { DataTable } from "../../ui/DataTable";
import { type LineaMapa, MapView } from "../../ui/MapView";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Panel } from "../../ui/Panel";
import { Procedencia } from "../../ui/Procedencia";
import { StatList } from "../../ui/StatList";
import { esSeccion, type PropsSeccion } from "./secciones";

export function Resumen({ d }: PropsSeccion) {
  const { t } = useTranslation();
  const { datos: meta } = useMeta();
  const red = useApi<Tramos>("/api/tramos");
  const navegar = useNavigate();
  const [elegido, setElegido] = useState<string | null>(null);
  const r = d.resumen;

  const trazos = useMemo(() => new Map((red.datos?.features ?? []).map((f) => [f.properties.tramo_id, f.geometry.coordinates])), [red.datos]);

  if (red.error) return <Notice intent="error">{t("resumen.errorMapa", { error: red.error })}</Notice>;
  if (!red.datos || !meta) return <Cargando />;

  /** Cómo se muestra el valor de cada factor de la cadena (la API entrega número o texto sin unidad). */
  const valorDeFactor = (id: string, valor: number | string | null): string => {
    if (valor == null) return "—";
    if (typeof valor === "string") return termino(valor);
    if (id === "condicion") return t("resumen.deCien", { n: nf(valor, 1) });
    if (id === "costo") return lempiras(valor);
    if (id === "beneficiarios") return t("resumen.habitantes", { n: nf(valor) });
    return nf(valor, 1);
  };

  const colorDe = (categoria: string) => meta.categorias_condicion.find((c) => c.nombre === categoria)?.color;
  const lineas: LineaMapa[] = d.tramos.flatMap((tr) => {
    const trazo = trazos.get(tr.tramo_id);
    if (!trazo) return [];
    return [
      {
        id: tr.tramo_id,
        nombre: `${tr.tramo_id} · ${capitalizar(termino(tr.categoria_condicion))}`,
        rotulo: tr.tramo_id,
        color: colorDe(tr.categoria_condicion),
        trazos: [trazo],
        estado: tr.tramo_id === elegido ? ("activo" as const) : elegido ? ("atenuado" as const) : ("normal" as const),
      },
    ];
  });
  const fondo = red.datos.features.map((f) => f.geometry.coordinates);
  const factores = d.cadena.filter((n) => n.id !== "ciclo");
  const nombreFactor = (id: string) => d.cadena.find((n) => n.id === id)?.nombre ?? id;

  return (
    <>
      <Panel titulo={t("resumen.panel")}>
        <StatList
          datos={[
            { etiqueta: t("resumen.tramosLongitud"), valor: `${nf(r.tramos)} · ${nf(r.longitud_km, 1)} km` },
            { etiqueta: etiquetaDeCondicion(r.indice_condicion_medio), valor: categoriaDeCondicion(r.indice_condicion_medio, meta.categorias_condicion) },
            { etiqueta: t("resumen.costo"), valor: lempiras(r.costo_estimado_sistema) },
            { etiqueta: t("resumen.prioridadMedia", { pos: nf(r.mejor_posicion_en_red), total: nf(r.tramos_en_la_red) }), valor: nf(r.prioridad_media, 1) },
            { etiqueta: t("resumen.poblacion"), valor: nf(r.poblacion_directa) },
            { etiqueta: t("resumen.riesgo"), valor: nf(r.riesgo_climatico_max, 1) },
            { etiqueta: t("resumen.tamizaje"), valor: termino(r.nivel_ambiental_max) },
          ]}
        />
        {r.tramos_sin_inspeccion.length > 0 && (
          <AlertList
            etiqueta={t("resumen.faltanTitulo")}
            alertas={[t("resumen.faltanSinInspeccion", { count: r.tramos_sin_inspeccion.length, n: nf(r.tramos_sin_inspeccion.length), ids: r.tramos_sin_inspeccion.join(", ") })]}
          />
        )}
        <Nota>{d.metodo_agregacion}</Nota>
      </Panel>

      <Panel titulo={t("resumen.panelMapa")}>
        <MapView
          descripcion={t("resumen.mapaDescripcion", { id: d.proyecto.id })}
          limites={meta.limites}
          fondo={fondo}
          lineas={lineas}
          enfocar={elegido}
          ajustarALineas
          altura="380px"
          onElegir={setElegido}
          leyenda={[...meta.categorias_condicion.map((c) => ({ etiqueta: capitalizar(termino(c.nombre)), color: c.color })), { etiqueta: capitalizar(termino("sin_dato")) }]}
          pie={t("resumen.mapaPie")}
        />
        <DataTable
          etiqueta={t("resumen.tablaTramos")}
          filas={d.tramos}
          clave={(tr) => tr.tramo_id}
          elegida={elegido}
          onElegir={(k) => setElegido((a) => (a === k ? null : k))}
          columnas={[
            { titulo: t("resumen.colTramo"), celda: (tr) => t("resumen.tramoCelda", { id: tr.tramo_id, ini: nf(tr.km_ini, 1), fin: nf(tr.km_fin, 1) }) },
            {
              titulo: t("resumen.colCondicion"),
              celda: (tr) => (tr.indice_condicion == null ? termino("sin_dato") : `${capitalizar(termino(tr.categoria_condicion))} (${nf(tr.indice_condicion)})`),
            },
            { titulo: t("resumen.colTratamiento"), celda: (tr) => tr.tratamiento_nombre ?? t("comun.pendiente") },
            { titulo: t("resumen.colCosto"), numerica: true, celda: (tr) => lempiras(tr.costo_total) },
            { titulo: t("resumen.colPrioridad"), numerica: true, celda: (tr) => `${nf(tr.prioridad, 1)} (#${nf(tr.posicion)})` },
          ]}
        />
      </Panel>

      <Panel titulo={t("resumen.panelFactores")}>
        <Nota>{t("resumen.notaFactores")}</Nota>
        <DataTable
          etiqueta={t("resumen.tablaFactores")}
          filas={factores}
          clave={(n) => n.id}
          onElegir={(k) => {
            const destino = factores.find((n) => n.id === k)?.seccion;
            if (esSeccion(destino)) navegar(`/proyecto/${encodeURIComponent(d.proyecto.id)}/${destino}`);
          }}
          columnas={[
            { titulo: t("resumen.colFactor"), celda: (n) => n.nombre },
            { titulo: t("resumen.colValor"), celda: (n) => valorDeFactor(n.id, n.valor) },
            { titulo: t("resumen.colDepende"), celda: (n) => (n.depende_de.length ? n.depende_de.map(nombreFactor).join(", ") : t("resumen.datoDeEntrada")) },
            { titulo: t("resumen.colAlimenta"), celda: (n) => (n.alimenta.length ? n.alimenta.map(nombreFactor).join(", ") : "—") },
            {
              titulo: t("resumen.colOrigen"),
              celda: (n) => {
                const sin = n.origen.filter((o) => !o.fuente).length;
                return sin ? t("resumen.sinFuenteDe", { n: sin, total: n.origen.length }) : <Procedencia estado={n.origen[0]?.estado ?? null} fuente={n.origen[0]?.fuente ?? null} />;
              },
            },
          ]}
        />
      </Panel>

      {d.sin_fuente.length > 0 && (
        <Panel titulo={t("resumen.panelSinFuente")}>
          <Nota>{t("resumen.notaSinFuente")}</Nota>
          <AlertList etiqueta={t("resumen.panelSinFuente")} alertas={d.sin_fuente} />
        </Panel>
      )}
    </>
  );
}
