import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router-dom";
import { useApi } from "../../api/client";
import type { SeccionTramo, SeccionesDisponibles } from "../../api/types";
import { nf } from "../../lib/format";
import { termino } from "../../lib/termino";
import { AlertList } from "../../ui/AlertList";
import { CampoDeslizador, CampoLista } from "../../ui/Campos";
import { Cargando } from "../../ui/Cargando";
import { DataTable } from "../../ui/DataTable";
import { Leyenda } from "../../ui/Leyenda";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Panel } from "../../ui/Panel";
import { Procedencia } from "../../ui/Procedencia";
import { SeccionTransversal } from "../../ui/SeccionTransversal";
import { Selector } from "../../ui/Selector";
import { COLOR_SECCION } from "../../ui/serie";
import { StatList } from "../../ui/StatList";

/** Fila de «de dónde sale cada medida»: qué se midió o supuso, su valor y su procedencia. */
interface Medida {
  id: string;
  nombre: string;
  valor: string;
  estado: string;
  fuente: string | null;
  nota: string;
}

/** Vista «Secciones» de la red general: el corte transversal de un camino sobre el terreno del DEM, con la sección del Manual de cada escenario. */
export function Secciones() {
  const { t } = useTranslation();
  const [parametros] = useSearchParams();
  const lista = useApi<SeccionesDisponibles>("/api/secciones");
  const [elegido, setElegido] = useState<string | null>(null);
  const [posicion, setPosicion] = useState(50);
  const [posicionPedida, setPosicionPedida] = useState(50);
  const [escenarioId, setEscenarioId] = useState<string | null>(null);
  // Al mover el deslizador no se pide a cada paso: se espera a que la persona se detenga.
  useEffect(() => {
    const espera = setTimeout(() => setPosicionPedida(posicion), 200);
    return () => clearTimeout(espera);
  }, [posicion]);

  const tramos = lista.datos?.tramos ?? [];
  const tramoId = elegido ?? parametros.get("tramo") ?? tramos[0]?.tramo_id ?? null;
  const seccion = useApi<SeccionTramo>(tramoId ? `/api/tramos/${encodeURIComponent(tramoId)}/seccion?pos=${posicionPedida / 100}` : null, true);

  if (lista.error) return <Notice intent="error">{t("secciones.error", { error: lista.error })}</Notice>;
  if (!lista.datos) return <Cargando />;
  if (!lista.datos.disponible) return <Notice intent="info">{lista.datos.motivo ?? t("secciones.sinDem")}</Notice>;
  const l = lista.datos;
  const tramo = tramos.find((x) => x.tramo_id === tramoId);
  const largo = tramo ? (tramo.km_fin - tramo.km_ini) * 1000 : 500;
  const s = seccion.datos && seccion.datos.tramo_id === tramoId ? seccion.datos : null;

  return (
    <>
      <Panel titulo={t("secciones.panelDonde")}>
        <CampoLista
          etiqueta={t("secciones.tramo")}
          valor={tramoId ?? ""}
          onCambio={setElegido}
          vacio={tramoId ? undefined : t("secciones.ningunTramo")}
          opciones={tramos.map((x) => ({ valor: x.tramo_id, etiqueta: `${x.tramo_id} · ${x.nombre}` }))}
        />
        <CampoDeslizador
          etiqueta={t("secciones.posicion")}
          valor={posicion}
          texto={t("secciones.posicionValor", { m: nf((posicion / 100) * largo) })}
          minimo={0}
          maximo={100}
          paso={5}
          onCambio={setPosicion}
        />
        <Nota>{t("secciones.cobertura", { n: nf(tramos.length), total: nf(l.total_tramos), res: nf(l.dem?.resolucion_m ?? 0), dem: l.dem ? termino(l.dem.estado) : "" })}</Nota>
        {l.dem?.experimental && <Notice intent="warning">{t("terreno.demExperimental", { fuente: l.dem.fuente ?? t("procedencia.sinFuente") })}</Notice>}
      </Panel>

      {seccion.error && <Notice intent="error">{t("secciones.errorSeccion", { error: seccion.error })}</Notice>}
      {!s && !seccion.error && tramoId && <Cargando />}
      {s && !s.disponible && <Notice intent="info">{s.motivo}</Notice>}
      {s?.disponible && s.escenarios && s.terreno && <SeccionDeUnTramo s={s} escenarioId={escenarioId} onEscenario={setEscenarioId} />}
    </>
  );
}

function SeccionDeUnTramo({ s, escenarioId, onEscenario }: { s: SeccionTramo; escenarioId: string | null; onEscenario: (id: string) => void }) {
  const { t } = useTranslation();
  const escenarios = s.escenarios ?? [];
  const esc = escenarios.find((e) => e.id === escenarioId) ?? escenarios[0];
  const e = esc.estacion;
  const metros = (n: number, d = 2) => t("secciones.metros", { n: nf(n, d) });
  const pendiente = s.pendiente_transversal_pct ?? 0;
  const inclinacion = nf(Math.abs(pendiente), 0);
  const lectura = Math.abs(pendiente) < 1 ? t("secciones.pendiente.plano") : pendiente > 0 ? t("secciones.pendiente.sube", { n: inclinacion }) : t("secciones.pendiente.baja", { n: inclinacion });
  const manual = s.secciones.find((x) => x.id === esc.seccion_id);
  if (!manual) return null;
  const sup = s.supuestos;
  const delManual = (id: string, nombre: string, valor: string): Medida => ({ id, nombre, valor, estado: manual.estado, fuente: manual.fuente, nota: "" });
  const supuesto = (id: string, clave: string, valor: string): Medida => ({ id, nombre: t(`secciones.medidas.${id}`), valor, estado: sup[clave].estado, fuente: sup[clave].fuente, nota: sup[clave].nota });
  const medidas: Medida[] = [
    delManual("carriles", t("secciones.medidas.carriles"), t("secciones.medidasValor.carriles", { n: manual.carriles, m: nf(manual.carril_m, 2) })),
    delManual("hombros", t("secciones.medidas.hombros"), t("secciones.medidasValor.hombros", { m: nf(manual.hombro_m, 2), p: nf(manual.pendiente_hombro_pct) })),
    supuesto("bombeo", "bombeo_pct", t("secciones.medidasValor.bombeo", { p: nf(sup.bombeo_pct.valor ?? 0, 1), a: manual.bombeo_pct_rango[0], b: manual.bombeo_pct_rango[1] })),
    delManual("cuneta", t("secciones.medidas.cuneta"), metros(manual.cuneta_ancho_m)),
    supuesto("cunetaForma", "cuneta", t("secciones.medidasValor.cunetaForma", { p: nf(sup.cuneta.profundidad_m ?? 0, 2), t: nf(sup.cuneta.talud_lado_via_hv ?? 0) })),
    delManual("retiro", t("secciones.medidas.retiro"), metros(manual.retiro_m)),
    supuesto("taludes", "taludes", t("secciones.medidasValor.taludes", { c: nf(sup.taludes.corte_hv ?? 0, 1), r: nf(sup.taludes.relleno_hv ?? 0, 1) })),
    supuesto("rasante", "rasante", t("secciones.medidasValor.rasante")),
    supuesto("cunetaPorLado", "cuneta_por_lado", t("secciones.medidasValor.cunetaPorLado")),
    supuesto("muestreo", "muestreo", t("secciones.medidasValor.muestreo", { a: nf(sup.muestreo.semiancho_m ?? 0), b: nf(sup.muestreo.estacion_cada_m ?? 0) })),
  ];

  return (
    <>
      <Panel titulo={t("secciones.panelSeccion")}>
        <Selector etiqueta={t("secciones.escenario")} valor={esc.id} onCambio={onEscenario} opciones={escenarios.map((x) => ({ valor: x.id, etiqueta: x.nombre }))} />
        <SeccionTransversal
          etiqueta={t("secciones.descripcionGrafico", { tramo: s.tramo_id, m: nf(s.pos_m ?? 0), escenario: esc.nombre, corte: nf(e.corte_m2, 1), relleno: nf(e.relleno_m2, 1) })}
          terreno={s.terreno ?? []}
          movimiento={e.movimiento}
          superficie={e.superficie}
          zonas={e.zonas}
          balastoCm={e.balasto_cm}
        />
        <Leyenda
          items={[
            { etiqueta: t("secciones.leyenda.corte"), color: COLOR_SECCION.corte, forma: "area" },
            { etiqueta: t("secciones.leyenda.relleno"), color: COLOR_SECCION.relleno, forma: "area" },
          ]}
        />
        <Nota>{t("secciones.leyenda.lineas")}</Nota>
        <Nota>{t("secciones.escala", { lectura })}</Nota>
        <Nota>{esc.nota}</Nota>
      </Panel>

      <Panel titulo={t("secciones.panelCifras")}>
        <StatList
          datos={[
            { etiqueta: t("secciones.cifras.corte"), valor: t("secciones.m2", { n: nf(e.corte_m2, 1) }) },
            { etiqueta: t("secciones.cifras.relleno"), valor: t("secciones.m2", { n: nf(e.relleno_m2, 1) }) },
            { etiqueta: t("secciones.cifras.corona"), valor: metros(e.ancho_corona_m) },
            { etiqueta: t("secciones.cifras.huella"), valor: metros(e.huella_m, 1) },
            { etiqueta: t("secciones.cifras.franja"), valor: metros(e.ancho_franja_m, 1) },
            { etiqueta: t("secciones.cifras.balasto"), valor: e.balasto_cm > 0 ? t("secciones.cm", { n: nf(e.balasto_cm) }) : t("secciones.sinBalasto") },
          ]}
        />
        <DataTable
          etiqueta={t("secciones.panelCifras")}
          filas={e.lados}
          clave={(x) => x.lado}
          columnas={[
            { titulo: t("secciones.lados.lado"), celda: (x) => t(`secciones.lados.${x.lado}`) },
            { titulo: t("secciones.lados.queHay"), celda: (x) => t(x.cuneta ? "secciones.lados.corteConCuneta" : "secciones.lados.relleno") },
            { titulo: t("secciones.lados.pie"), numerica: true, celda: (x) => (x.truncado ? t("secciones.lados.noLlega") : metros(x.pie_m, 1)) },
          ]}
        />
        {e.avisos.length > 0 && <AlertList etiqueta={t("secciones.avisos")} alertas={e.avisos} />}
        <Nota>{t("secciones.cifrasNota")}</Nota>
      </Panel>

      <Panel titulo={t("secciones.panelComparacion")}>
        <DataTable
          etiqueta={t("secciones.panelComparacion")}
          filas={escenarios}
          clave={(x) => x.id}
          columnas={[
            { titulo: t("secciones.comparacion.escenario"), celda: (x) => x.nombre },
            { titulo: t("secciones.comparacion.corte"), numerica: true, celda: (x) => nf(x.tramo.corte_m3) },
            { titulo: t("secciones.comparacion.relleno"), numerica: true, celda: (x) => nf(x.tramo.relleno_m3) },
            { titulo: t("secciones.comparacion.balasto"), numerica: true, celda: (x) => nf(x.tramo.balasto_m3) },
            { titulo: t("secciones.comparacion.franja"), numerica: true, celda: (x) => nf(x.tramo.franja_max_m, 1) },
            { titulo: t("secciones.comparacion.origen"), celda: (x) => <Procedencia estado={x.estado} fuente={x.fuente} /> },
          ]}
        />
        <Nota>{t("secciones.comparacionNota", { n: nf(esc.tramo.estaciones), res: nf(s.dem?.resolucion_m ?? 0) })}</Nota>
        {(s.estaciones_sin_dato ?? 0) > 0 && <Notice intent="warning">{t("secciones.estacionesSinDato", { n: nf(s.estaciones_sin_dato ?? 0) })}</Notice>}
      </Panel>

      <Panel titulo={t("secciones.panelOrigen", { seccion: esc.seccion_nombre })}>
        <DataTable
          etiqueta={t("secciones.panelOrigen", { seccion: esc.seccion_nombre })}
          filas={medidas}
          clave={(x) => x.id}
          columnas={[
            { titulo: t("secciones.origen.medida"), celda: (x) => x.nombre },
            { titulo: t("secciones.origen.valor"), celda: (x) => x.valor },
            {
              titulo: t("secciones.origen.procedencia"),
              celda: (x) => (
                <>
                  <div>
                    <Procedencia estado={x.estado} fuente={x.fuente} />
                  </div>
                  {x.nota && <Nota>{x.nota}</Nota>}
                </>
              ),
            },
          ]}
        />
        <Nota>{manual.referencia}</Nota>
        <Nota>{manual.nota}</Nota>
      </Panel>

      <AlertList etiqueta={t("secciones.avisos")} alertas={s.avisos ?? []} />
    </>
  );
}
