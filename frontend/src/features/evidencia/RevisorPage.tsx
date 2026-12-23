import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useParams } from "react-router-dom";
import { enviarJson, useApi } from "../../api/client";
import type { ClasesDano, Fotograma, MarcaFotograma } from "../../api/types";
import { nf } from "../../lib/format";
import { guardarRecuerdo, leerRecuerdo } from "../../lib/recuerdo";
import { capitalizar, termino } from "../../lib/termino";
import { Boton } from "../../ui/Boton";
import { CampoCasilla, CampoLista, CampoTexto } from "../../ui/Campos";
import { Cargando } from "../../ui/Cargando";
import { Desplegable } from "../../ui/Desplegable";
import { Formulario } from "../../ui/Formulario";
import { Imagen } from "../../ui/Imagen";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Page } from "../../ui/Page";
import { Panel } from "../../ui/Panel";
import { SplitView } from "../../ui/SplitView";

const CLAVE_INSPECTOR = "inspector";
const SEVERIDADES = ["baja", "media", "alta"] as const;

type Clases = ClasesDano["clases"];
type Seleccion = Record<string, string>; // tipo de daño → severidad (solo los marcados)

interface PropsMarcaje {
  id: string;
  frame: Fotograma;
  marca: MarcaFotograma | null;
  clases: Clases;
  alGuardar: (marca: MarcaFotograma) => void;
  alQuitar: () => void;
}

/** Lo que se anota sobre un fotograma: qué daños hay y de qué severidad, quién lo revisa y una nota. */
function Marcaje({ id, frame, marca, clases, alGuardar, alQuitar }: PropsMarcaje) {
  const { t } = useTranslation();
  const [seleccion, setSeleccion] = useState<Seleccion>(() => Object.fromEntries((marca?.danos ?? []).map((x) => [x.tipo, x.severidad])));
  const [nota, setNota] = useState(marca?.nota ?? "");
  const [inspector, setInspector] = useState(marca?.inspector ?? leerRecuerdo(CLAVE_INSPECTOR));
  const [error, setError] = useState<string | null>(null);
  const [trabajando, setTrabajando] = useState(false);
  const ruta = `/api/proyectos/${encodeURIComponent(id)}/fotogramas/${encodeURIComponent(frame.frame_id)}/marca`;
  const nombreDano = (tipo: string) => t(`evidencia.dano.${tipo}`, { defaultValue: capitalizar(tipo.replace(/_/g, " ")) });

  const marcar = (tipo: string, marcado: boolean) =>
    setSeleccion((s) => {
      const { [tipo]: _, ...resto } = s;
      return marcado ? { ...resto, [tipo]: "media" } : resto;
    });

  const guardar = async () => {
    if (!inspector.trim()) {
      setError(t("evidencia.revisor.faltaInspector"));
      return;
    }
    setTrabajando(true);
    setError(null);
    try {
      const danos = Object.entries(seleccion).map(([tipo, severidad]) => ({ tipo, severidad }));
      const r = await enviarJson<MarcaFotograma>(ruta, "PUT", { danos, inspector: inspector.trim(), nota });
      guardarRecuerdo(CLAVE_INSPECTOR, inspector.trim());
      alGuardar(r);
    } catch (e) {
      setError(t("evidencia.revisor.errorGuardar", { error: (e as Error).message }));
    } finally {
      setTrabajando(false);
    }
  };

  const quitar = async () => {
    setTrabajando(true);
    setError(null);
    try {
      await enviarJson(ruta, "DELETE");
      alQuitar();
    } catch (e) {
      setError(t("evidencia.revisor.errorGuardar", { error: (e as Error).message }));
    } finally {
      setTrabajando(false);
    }
  };

  return (
    <Formulario
      onEnviar={guardar}
      acciones={
        <>
          <Boton tono="primario" tipo="enviar" deshabilitado={trabajando}>
            {t("evidencia.revisor.guardar")}
          </Boton>
          {marca && (
            <Boton onClick={quitar} deshabilitado={trabajando}>
              {t("evidencia.revisor.quitar")}
            </Boton>
          )}
        </>
      }
    >
      <Panel titulo={t("evidencia.revisor.queDanos")}>
        <Nota>{t("evidencia.revisor.ayudaDanos")}</Nota>
        {clases.map((c) => (
          <div key={c.tipo}>
            <CampoCasilla etiqueta={nombreDano(c.tipo)} marcada={c.tipo in seleccion} onCambio={(m) => marcar(c.tipo, m)} />
            {c.tipo in seleccion && (
              <CampoLista
                etiqueta={t("evidencia.revisor.severidadDe", { dano: nombreDano(c.tipo).toLowerCase() })}
                valor={seleccion[c.tipo]}
                onCambio={(s) => setSeleccion((x) => ({ ...x, [c.tipo]: s }))}
                opciones={SEVERIDADES.map((s) => ({ valor: s, etiqueta: capitalizar(termino(s)) }))}
              />
            )}
          </div>
        ))}
        <CampoTexto etiqueta={t("evidencia.revisor.nota")} largoMaximo={200} valor={nota} onCambio={setNota} />
        <CampoTexto etiqueta={t("evidencia.revisor.inspector")} ayuda={t("evidencia.revisor.inspectorAyuda")} obligatorio largoMaximo={120} valor={inspector} onCambio={setInspector} />
        {error && <Notice intent="error">{error}</Notice>}
      </Panel>
    </Formulario>
  );
}

interface PropsRevisor {
  id: string;
  video: string;
  frames: Fotograma[];
  clases: Record<string, Clases>;
}

function Revisor({ id, video, frames, clases }: PropsRevisor) {
  const { t } = useTranslation();
  const [cambios, setCambios] = useState<Record<string, MarcaFotograma | null>>({});
  const marcaDe = (f: Fotograma) => (f.frame_id in cambios ? cambios[f.frame_id] : f.marca);
  const [i, setI] = useState(() => Math.max(0, frames.findIndex((f) => !f.marca)));
  const [terminado, setTerminado] = useState(false);

  const ir = (n: number) => setI(Math.min(Math.max(n, 0), frames.length - 1));
  // Flechas del teclado para recorrer los fotogramas, salvo mientras se escribe en un campo.
  useEffect(() => {
    const alTeclear = (e: KeyboardEvent) => {
      if (["INPUT", "SELECT", "TEXTAREA"].includes((e.target as HTMLElement).tagName)) return;
      if (e.key === "ArrowRight") setI((n) => Math.min(n + 1, frames.length - 1));
      if (e.key === "ArrowLeft") setI((n) => Math.max(n - 1, 0));
    };
    window.addEventListener("keydown", alTeclear);
    return () => window.removeEventListener("keydown", alTeclear);
  }, [frames.length]);

  const f = frames[i];
  const marca = marcaDe(f);
  const revisados = frames.filter((x) => marcaDe(x));
  const conDano = revisados.filter((x) => (marcaDe(x)?.danos.length ?? 0) > 0).length;
  const listaClases = f.superficie ? (clases[f.superficie] ?? []) : [];

  const siguienteSinRevisar = (revisadoAhora: string): number => {
    for (let k = 1; k <= frames.length; k++) {
      const j = (i + k) % frames.length;
      const x = frames[j];
      if (x.tramo_id && x.frame_id !== revisadoAhora && !marcaDe(x)) return j;
    }
    return -1;
  };

  const guardado = (m: MarcaFotograma) => {
    const j = siguienteSinRevisar(f.frame_id);
    setCambios((c) => ({ ...c, [f.frame_id]: m }));
    if (j >= 0) {
      setI(j);
      setTerminado(false);
    } else setTerminado(true);
  };

  return (
    <Page ancho="completo" titulo={t("evidencia.revisor.titulo", { video })} atras={{ texto: t("evidencia.volver"), ruta: `/proyecto/${encodeURIComponent(id)}/evidencia` }}>
      <SplitView
        lateral={
          <>
            <Nota>{t("evidencia.revisor.progreso", { i: nf(i + 1), n: nf(frames.length), r: nf(revisados.length), c: nf(conDano) })}</Nota>
            <Nota>
              {f.tramo_id
                ? t("evidencia.revisor.ubicacion", { tramo: f.tramo_id, superficie: termino(f.superficie ?? ""), m: nf(f.distancia_a_via_m) })
                : t("evidencia.revisor.sinTramo")}
              {" · "}
              {t("evidencia.revisor.recorrido", { m: nf(f.dist_m), lat: nf(f.lat, 6), lon: nf(f.lon, 6), s: nf(f.t_video_s, 1) })}
            </Nota>
            {!f.tramo_id && <Notice intent="warning">{t("evidencia.revisor.sinTramoAviso")}</Notice>}
            {marca && (
              <Notice intent="info">
                {marca.danos.length
                  ? t("evidencia.revisor.revisado", { inspector: marca.inspector, fecha: marca.revisado_en.slice(0, 10) })
                  : t("evidencia.revisor.revisadoSinDano", { inspector: marca.inspector, fecha: marca.revisado_en.slice(0, 10) })}
              </Notice>
            )}
            {terminado && <Notice intent="info">{t("evidencia.revisor.todoRevisado")}</Notice>}
            <div>
              <Boton onClick={() => ir(i - 1)} deshabilitado={i === 0}>
                {t("evidencia.revisor.anterior")}
              </Boton>
              <Boton onClick={() => ir(i + 1)} deshabilitado={i === frames.length - 1}>
                {t("evidencia.revisor.siguiente")}
              </Boton>
            </div>
            {f.tramo_id && (
              <Marcaje
                key={f.frame_id}
                id={id}
                frame={f}
                marca={marca}
                clases={listaClases}
                alGuardar={guardado}
                alQuitar={() => setCambios((c) => ({ ...c, [f.frame_id]: null }))}
              />
            )}
            <Nota>{t("evidencia.revisor.nota5")}</Nota>
            <Panel titulo={t("evidencia.revisor.comoDistinguir")}>
              <Desplegable
                elementos={listaClases.map((c) => ({
                  id: c.tipo,
                  titulo: t(`evidencia.dano.${c.tipo}`, { defaultValue: capitalizar(c.tipo.replace(/_/g, " ")) }),
                  contenido: (
                    <>
                      <Nota>{c.definicion}</Nota>
                      {SEVERIDADES.map((s) => (
                        <Nota key={s}>
                          {capitalizar(termino(s))}: {c.severidad[s]}
                        </Nota>
                      ))}
                    </>
                  ),
                }))}
              />
            </Panel>
          </>
        }
        principal={<Imagen src={`/api/proyectos/${encodeURIComponent(id)}/fotogramas/${encodeURIComponent(f.frame_id)}.jpg`} alt={t("evidencia.revisor.imagenAlt", { id: f.frame_id, m: nf(f.dist_m) })} />}
      />
    </Page>
  );
}

/** Revisar los fotogramas de un video, uno por uno: una persona mira y marca el daño. No hay modelo de visión. */
export function RevisorPage() {
  const { t } = useTranslation();
  const { id = "", video = "" } = useParams();
  const frames = useApi<Fotograma[]>(`/api/proyectos/${encodeURIComponent(id)}/videos/${encodeURIComponent(video)}/fotogramas`);
  const pavimentada = useApi<ClasesDano>("/api/clases-dano/pavimentada");
  const noPavimentada = useApi<ClasesDano>("/api/clases-dano/no_pavimentada");

  const error = frames.error ?? pavimentada.error ?? noPavimentada.error;
  if (error) return <Notice intent="error">{t("evidencia.cargandoError", { error })}</Notice>;
  if (!frames.datos || !pavimentada.datos || !noPavimentada.datos) return <Cargando />;
  if (frames.datos.length === 0) return <Notice intent="info">{t("evidencia.revisor.sinFotogramas")}</Notice>;
  return <Revisor id={id} video={video} frames={frames.datos} clases={{ pavimentada: pavimentada.datos.clases, no_pavimentada: noPavimentada.datos.clases }} />;
}
