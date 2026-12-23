import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { useApi } from "../../api/client";
import { useMeta } from "../../api/meta";
import type { PuntoEstudio, PuntosEstudio, Tramos } from "../../api/types";
import { categoriaDeCondicion, etiquetaDeCondicion } from "../../lib/condicion";
import { lempiras, nf } from "../../lib/format";
import { termino } from "../../lib/termino";
import { AlertList } from "../../ui/AlertList";
import { Cargando } from "../../ui/Cargando";
import { Etiqueta } from "../../ui/Etiqueta";
import { ItemCard } from "../../ui/ItemCard";
import { LinkButton } from "../../ui/LinkButton";
import { type LineaMapa, MapView } from "../../ui/MapView";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Page, TituloPanel } from "../../ui/Page";
import { useColorSerie } from "../../ui/serie";
import { SplitView } from "../../ui/SplitView";
import { StatList } from "../../ui/StatList";
import { datosQueFaltan } from "./proyecto";

export function InicioPage() {
  const { t } = useTranslation();
  const meta = useMeta();
  const puntos = useApi<PuntosEstudio>("/api/proyectos");
  const tramos = useApi<Tramos>("/api/tramos");
  const color = useColorSerie();
  const [elegido, setElegido] = useState<string | null>(null);
  const [resaltado, setResaltado] = useState<string | null>(null);

  const lista = puntos.datos?.proyectos;
  const red = tramos.datos;

  // Los trazos no cambian al elegir ni al pasar el cursor: se arman una sola vez.
  const trazos = useMemo(() => {
    const porTramo = new Map((red?.features ?? []).map((f) => [f.properties.tramo_id, f.geometry.coordinates]));
    return new Map((lista ?? []).map((p) => [p.id, p.tramos.flatMap((tr) => (porTramo.has(tr) ? [porTramo.get(tr)!] : []))]));
  }, [lista, red]);
  const fondo = useMemo(() => (red?.features ?? []).map((f) => f.geometry.coordinates), [red]);

  const error = meta.error ?? puntos.error ?? tramos.error;
  if (error) return <Notice intent="error">{t("inicio.error", { error })}</Notice>;
  if (!lista || !red || !meta.datos) return <Cargando />;
  const { limites, categorias_condicion: categorias, avisos } = meta.datos;

  const lineas: LineaMapa[] = lista.map((p, i) => ({
    id: p.id,
    nombre: `${p.id} · ${p.nombre}`,
    rotulo: p.id,
    color: color(i),
    trazos: trazos.get(p.id) ?? [],
    estado: p.id === elegido || p.id === resaltado ? "activo" : elegido ? "atenuado" : "normal",
  }));

  const elegir = (id: string) => setElegido((actual) => (actual === id ? null : id));

  const tarjeta = (p: PuntoEstudio) => {
    const ind = p.indicadores;
    const faltan = datosQueFaltan(p);
    return (
      <ItemCard
        key={p.id}
        titulo={`${p.id} · ${p.nombre}`}
        subtitulo={t("inicio.subtitulo", {
          carretera: p.carretera_id,
          ini: nf(p.km_ini, 1),
          fin: nf(p.km_fin, 1),
          tramos: t("comun.tramos", { count: p.tramos.length, n: nf(p.tramos.length) }),
        })}
        color={color(lista.indexOf(p))}
        seleccionado={p.id === elegido}
        onSeleccionar={() => elegir(p.id)}
        onResaltar={(activo) => setResaltado(activo ? p.id : null)}
        resumen={
          <StatList
            datos={[
              {
                etiqueta: etiquetaDeCondicion(ind?.indice_condicion_medio ?? null),
                valor: ind ? categoriaDeCondicion(ind.indice_condicion_medio, categorias) : "—",
              },
              { etiqueta: t("inicio.costoEstimado"), valor: lempiras(ind?.costo_estimado_sistema) },
              { etiqueta: t("inicio.poblacionDirecta"), valor: nf(ind?.poblacion_directa) },
            ]}
          />
        }
        detalle={
          <>
            {ind && (
              <StatList
                datos={[
                  { etiqueta: t("inicio.longitud"), valor: `${nf(ind.longitud_km, 1)} km` },
                  { etiqueta: t("inicio.tramosSinInspeccion"), valor: nf(ind.tramos_sin_inspeccion) },
                  { etiqueta: t("inicio.riesgoMaximo"), valor: nf(ind.riesgo_climatico_max) },
                  { etiqueta: t("inicio.tamizaje"), valor: termino(ind.nivel_ambiental) },
                ]}
              />
            )}
            {faltan.length > 0 && <AlertList etiqueta={t("inicio.faltanEn", { id: p.id })} alertas={faltan} />}
            {p.ficticio && <Etiqueta texto={t("inicio.datosMaqueta")} />}
            <LinkButton to={`/proyecto/${encodeURIComponent(p.id)}`}>{t("inicio.ver")}</LinkButton>
          </>
        }
      />
    );
  };

  return (
    <Page ancho="completo" cabecera="flotante" titulo={t("inicio.titulo")} descripcion={t("inicio.descripcion")}>
      <SplitView
        lateral={
          <>
            <TituloPanel acciones={<LinkButton to="/nuevo">{t("inicio.nuevo")}</LinkButton>} />
            {lista.length ? lista.map(tarjeta) : <Notice intent="info">{t("inicio.vacio")}</Notice>}
            <Nota>{t("inicio.nota")}</Nota>
            {avisos.map((aviso) => (
              <Notice key={aviso} intent="info">
                {aviso}
              </Notice>
            ))}
          </>
        }
        principal={
          <MapView
            descripcion={t("inicio.mapa.descripcion")}
            limites={limites}
            fondo={fondo}
            lineas={lineas}
            enfocar={elegido}
            onElegir={setElegido}
            onResaltar={setResaltado}
            pie={t("inicio.mapa.pie")}
          />
        }
      />
    </Page>
  );
}
