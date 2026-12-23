import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { useApi } from "../../api/client";
import { useMeta } from "../../api/meta";
import type { CapaPuntos, ComunidadZona, EstadoCobertura, PuntosEstudio, ServicioZona, Tramos, Zona as DatosZona } from "../../api/types";
import { nf } from "../../lib/format";
import { CampoLista } from "../../ui/Campos";
import { Cargando } from "../../ui/Cargando";
import { DataTable } from "../../ui/DataTable";
import { MapView, type PuntoMapa } from "../../ui/MapView";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Panel } from "../../ui/Panel";
import { Procedencia } from "../../ui/Procedencia";
import { COLOR_BRECHAS, COLOR_COBERTURA } from "../../ui/serie";
import { Selector } from "../../ui/Selector";
import { StatList } from "../../ui/StatList";

const MODO_BRECHAS = "brechas";
const COLOR_SERVICIO = "#0f6cbd";
const MAX_COMUNIDADES = 12;

/** Radio del círculo de una comunidad: crece con la población, con un mínimo para que se vea y se pueda tocar. */
const radioDe = (poblacion: number) => Math.max(5, Math.sqrt(poblacion) / 4.5);

/** Los puntos de un servicio dentro de la capa de su dataset; si el dataset mezcla tipos, solo el que corresponde. */
const puntosDe = (capa: CapaPuntos | null, s: ServicioZona) =>
  (capa?.features ?? []).filter((f) => s.tipo === null || String(f.properties.tipo ?? "").toLowerCase() === s.tipo.toLowerCase());

/** Vista «Zona» de la red general: qué comunidades quedan lejos de cada servicio, en cifras y en el mapa. */
export function Zona() {
  const { t } = useTranslation();
  const meta = useMeta();
  const [alcance, setAlcance] = useState("");
  const [modoElegido, setModo] = useState(MODO_BRECHAS);
  const zona = useApi<DatosZona>(`/api/zona${alcance ? `?proyecto=${encodeURIComponent(alcance)}` : ""}`, true);
  const puntosEstudio = useApi<PuntosEstudio>("/api/proyectos");
  const red = useApi<Tramos>("/api/tramos");
  const comunidades = useApi<CapaPuntos>("/api/capas/comunidades");
  // Si una capa de servicios no se puede leer, el mapa sigue sin esos puntos; las cifras no dependen de ellas.
  const capas: Record<string, CapaPuntos | null> = {
    escuelas: useApi<CapaPuntos>("/api/capas/escuelas").datos,
    centros_salud: useApi<CapaPuntos>("/api/capas/centros_salud").datos,
    puntos_interes: useApi<CapaPuntos>("/api/capas/puntos_interes").datos,
  };
  const fondo = useMemo(() => (red.datos?.features ?? []).map((f) => f.geometry.coordinates), [red.datos]);

  const error = meta.error ?? zona.error ?? red.error ?? comunidades.error;
  const d = zona.datos;
  if (error) return <Notice intent="error">{t("zona.error", { error })}</Notice>;
  if (!d || !red.datos || !comunidades.datos || !meta.datos) return <Cargando />;

  const nombreDe = (s: ServicioZona) => t(`zona.servicio.${s.id}`, { defaultValue: s.nombre });
  const medidos = d.servicios.filter((s) => s.disponible);
  const sinPuntos = d.servicios.filter((s) => !s.disponible);
  const modo = medidos.some((s) => s.id === modoElegido) ? modoElegido : MODO_BRECHAS;
  const servicioDelModo = medidos.find((s) => s.id === modo);
  const r = d.resumen;

  const minutos = (n: number | null) => (n === null ? t("zona.sinAcceso") : t("zona.min", { n: nf(n) }));
  const nombres = new Map(medidos.map((s) => [s.id, nombreDe(s)]));
  const fueraDeUmbral = (c: ComunidadZona) => c.brechas.map((id) => `${nombres.get(id) ?? id}: ${minutos(c.tiempos[id] ?? null)}`);

  const colorDe = (c: ComunidadZona): string => {
    if (servicioDelModo) return COLOR_COBERTURA[c.estados[servicioDelModo.id] as EstadoCobertura];
    if (c.brechas.length === 0) return COLOR_BRECHAS.ninguna;
    return c.brechas.length / (r.servicios_medidos || 1) <= 0.5 ? COLOR_BRECHAS.algunas : COLOR_BRECHAS.muchas;
  };

  // Hay comunidades distintas con el mismo nombre (p. ej. dos «La Piña»): el nombre solo no las distingue. Cada punto de la capa toma, entre las
  // que se llaman igual, la de su misma población y la saca de la lista, así dos puntos nunca comparten cifras.
  const pendientes = new Map<string, ComunidadZona[]>();
  for (const c of d.comunidades) pendientes.set(c.nombre, [...(pendientes.get(c.nombre) ?? []), c]);
  const puntosComunidades: PuntoMapa[] = comunidades.datos.features.flatMap((f, i) => {
    const cola = pendientes.get(f.properties.nombre) ?? [];
    const k = cola.findIndex((x) => x.poblacion === f.properties.poblacion);
    const c = cola.splice(k >= 0 ? k : 0, 1)[0];
    if (!c) return [];
    return [
      {
        id: `com-${i}`,
        nombre: t("zona.comunidadTitulo", { nombre: c.nombre, n: nf(c.poblacion) }),
        detalle: medidos.map((s) =>
          t("zona.lineaServicio", { servicio: nombreDe(s), tiempo: minutos(c.tiempos[s.id] ?? null), umbral: nf(s.umbral_tiempo_min), estado: t(`zona.estado.${c.estados[s.id]}`) }),
        ),
        lat: f.geometry.coordinates[1],
        lon: f.geometry.coordinates[0],
        color: colorDe(c),
        radio: radioDe(c.poblacion),
      },
    ];
  });
  const puntosServicio: PuntoMapa[] = servicioDelModo
    ? puntosDe(capas[servicioDelModo.dataset] ?? null, servicioDelModo).map((f, i) => ({
        id: `svc-${servicioDelModo.id}-${i}`,
        nombre: f.properties.nombre,
        detalle: [nombreDe(servicioDelModo), ...(f.properties.ficticio ? [t("zona.ficticio")] : [])],
        lat: f.geometry.coordinates[1],
        lon: f.geometry.coordinates[0],
        color: COLOR_SERVICIO,
        radio: 5.5,
      }))
    : [];

  const leyenda = servicioDelModo
    ? [
        { etiqueta: t("zona.estado.cubierta"), color: COLOR_COBERTURA.cubierta },
        { etiqueta: t("zona.estado.lejos"), color: COLOR_COBERTURA.lejos },
        { etiqueta: t("zona.estado.sin_acceso"), color: COLOR_COBERTURA.sin_acceso },
        { etiqueta: t("zona.leyendaPuntos", { servicio: nombreDe(servicioDelModo) }), color: COLOR_SERVICIO },
      ]
    : [
        { etiqueta: t("zona.leyendaNinguna"), color: COLOR_BRECHAS.ninguna },
        { etiqueta: t("zona.leyendaAlgunas"), color: COLOR_BRECHAS.algunas },
        { etiqueta: t("zona.leyendaMuchas"), color: COLOR_BRECHAS.muchas },
      ];

  const conBrechas = d.comunidades.filter((c) => c.brechas.length > 0);

  return (
    <>
      {d.es_maqueta && <Notice intent="info">{t("zona.maqueta")}</Notice>}
      <Notice intent="info">{t("zona.nota")}</Notice>

      <Panel titulo={t("zona.panelResumen")}>
        <CampoLista
          etiqueta={t("zona.alcance")}
          valor={alcance}
          onCambio={setAlcance}
          vacio={t("zona.alcanceRed")}
          opciones={(puntosEstudio.datos?.proyectos ?? []).map((p) => ({ valor: p.id, etiqueta: `${p.id} · ${p.nombre}` }))}
        />
        <StatList
          datos={[
            { etiqueta: t("zona.kpiComunidades"), valor: nf(r.comunidades) },
            { etiqueta: t("zona.kpiHabitantes"), valor: nf(r.poblacion) },
            { etiqueta: t("zona.kpiTodoCubierto"), valor: t("zona.deTotal", { n: nf(r.comunidades_con_todo_cubierto), total: nf(r.comunidades) }) },
            { etiqueta: t("zona.kpiBrechas"), valor: nf(r.brechas_totales) },
            ...(sinPuntos.length ? [{ etiqueta: t("zona.kpiSinPuntos"), valor: sinPuntos.map(nombreDe).join(", ") }] : []),
          ]}
        />
      </Panel>

      <Panel titulo={t("zona.panelMapa")}>
        <Selector
          etiqueta={t("zona.modo")}
          valor={modo}
          onCambio={setModo}
          opciones={[{ valor: MODO_BRECHAS, etiqueta: t("zona.modoBrechas") }, ...medidos.map((s) => ({ valor: s.id, etiqueta: nombreDe(s) }))]}
        />
        <MapView
          descripcion={t("zona.mapaDescripcion")}
          limites={meta.datos.limites}
          fondo={fondo}
          lineas={[]}
          puntos={[...puntosComunidades, ...puntosServicio]}
          enfocar={null}
          encuadrar={puntosComunidades.map((p) => [p.lat, p.lon])}
          altura="520px"
          leyenda={leyenda}
          pie={t("zona.mapaPie")}
        />
      </Panel>

      <Panel titulo={t("zona.panelServicios")}>
        <DataTable
          etiqueta={t("zona.panelServicios")}
          filas={d.servicios}
          clave={(s) => s.id}
          columnas={[
            { titulo: t("zona.colServicio"), celda: nombreDe },
            { titulo: t("zona.colPuntos"), numerica: true, celda: (s) => nf(s.n_puntos) },
            { titulo: t("zona.colUmbral"), numerica: true, celda: (s) => t("zona.min", { n: nf(s.umbral_tiempo_min) }) },
            {
              titulo: t("zona.colCobertura"),
              celda: (s) =>
                s.disponible
                  ? t("zona.cobertura", { pct: nf(s.pct_poblacion_cubierta, 1), a: nf(s.comunidades_cubiertas), b: nf(s.comunidades_total) })
                  : t("zona.sinPuntos"),
            },
            { titulo: t("zona.colTiempo"), numerica: true, celda: (s) => (s.disponible ? t("zona.min", { n: nf(s.tiempo_medio_ponderado_min, 1) }) : "—") },
            {
              titulo: t("zona.colOrigen"),
              celda: (s) => (
                <>
                  <div>
                    <Procedencia estado={s.estado} fuente={s.fuente} />
                  </div>
                  {s.estado_datos && (
                    <div>
                      <Nota>{t("zona.puntosDatos", { estado: s.estado_datos })}</Nota>
                    </div>
                  )}
                </>
              ),
            },
          ]}
        />
        <Nota>{t("zona.tiempoNota")}</Nota>
      </Panel>

      <Panel titulo={t("zona.panelBrechas")}>
        <Nota>{t("zona.brechasConteo", { a: nf(conBrechas.length), b: nf(d.comunidades.length) })}</Nota>
        {conBrechas.length ? (
          <DataTable
            etiqueta={t("zona.panelBrechas")}
            filas={conBrechas.slice(0, MAX_COMUNIDADES)}
            clave={(c) => c.nombre}
            columnas={[
              { titulo: t("zona.colComunidad"), celda: (c) => (c.en_area_influencia ? c.nombre : `${c.nombre} · ${t("zona.fueraDeLaRed")}`) },
              { titulo: t("zona.colHabitantes"), numerica: true, celda: (c) => nf(c.poblacion) },
              { titulo: t("zona.colFuera"), celda: (c) => fueraDeUmbral(c).join(" · ") },
            ]}
          />
        ) : (
          <Nota>{t("zona.sinBrechas")}</Nota>
        )}
        {conBrechas.length > MAX_COMUNIDADES && <Nota>{t("zona.masComunidades", { n: nf(conBrechas.length - MAX_COMUNIDADES) })}</Nota>}
      </Panel>
    </>
  );
}
