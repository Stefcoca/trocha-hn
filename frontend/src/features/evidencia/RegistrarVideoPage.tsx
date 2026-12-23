import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";
import { enviarJson } from "../../api/client";
import type { ValidacionVideo, VideoRegistrado } from "../../api/types";
import { nf } from "../../lib/format";
import { guardarRecuerdo, leerRecuerdo } from "../../lib/recuerdo";
import { useRetardo } from "../../lib/retardo";
import { Boton } from "../../ui/Boton";
import { CampoCasilla, CampoLista, CampoTexto, CampoTextoLargo } from "../../ui/Campos";
import { FilaDeCampos, Formulario } from "../../ui/Formulario";
import { LinkButton } from "../../ui/LinkButton";
import { Notice } from "../../ui/Notice";
import { Page } from "../../ui/Page";
import { Panel } from "../../ui/Panel";

const CLAVE_INSPECTOR = "inspector";
const CONDICIONES = ["seco", "humedo", "lluvia", "noche", "contraluz"] as const;

interface Datos {
  ruta_video: string;
  ruta_traza: string;
  fecha_captura: string;
  condiciones: string;
  grabado_por: string;
  origen: string;
  consentimiento: boolean;
  notas: string;
}

const cuerpo = (d: Datos) => ({ ...d, condiciones: d.condiciones || null });

/** Registrar un video del recorrido. El video no se sube por el navegador: se indica dónde está en esta PC y el back lo copia. */
export function RegistrarVideoPage() {
  const { t } = useTranslation();
  const { id = "" } = useParams();
  const navegar = useNavigate();
  const hoy = new Date().toISOString().slice(0, 10);
  const [datos, setDatos] = useState<Datos>({ ruta_video: "", ruta_traza: "", fecha_captura: hoy, condiciones: "", grabado_por: leerRecuerdo(CLAVE_INSPECTOR), origen: "propio", consentimiento: false, notas: "" });
  const [validacion, setValidacion] = useState<ValidacionVideo | null>(null);
  const [guardando, setGuardando] = useState(false);
  const [errorGuardar, setErrorGuardar] = useState<string | null>(null);
  const cambiar = <K extends keyof Datos>(campo: K) => (valor: Datos[K]) => setDatos((d) => ({ ...d, [campo]: valor }));

  const base = `/proyecto/${encodeURIComponent(id)}/evidencia`;
  const retardados = useRetardo(datos);

  // El back revisa las rutas y lee la traza mientras se escribe, sin copiar nada.
  useEffect(() => {
    let vigente = true;
    enviarJson<ValidacionVideo>(`/api/proyectos/${encodeURIComponent(id)}/videos/validar`, "POST", cuerpo(retardados))
      .then((r) => vigente && setValidacion(r))
      .catch((e: Error) => vigente && setValidacion({ errores: [e.message], avisos: [], traza: null }));
    return () => {
      vigente = false;
    };
  }, [retardados, id]);

  const guardar = async () => {
    setGuardando(true);
    setErrorGuardar(null);
    try {
      const v = await enviarJson<VideoRegistrado>(`/api/proyectos/${encodeURIComponent(id)}/videos`, "POST", cuerpo(datos));
      guardarRecuerdo(CLAVE_INSPECTOR, datos.grabado_por);
      navegar(`${base}/${encodeURIComponent(v.video_id)}/extraer`);
    } catch (e) {
      setErrorGuardar(t("evidencia.registro.errorGuardar", { error: (e as Error).message }));
      setGuardando(false);
    }
  };

  const tocado = datos.ruta_video !== "" || datos.ruta_traza !== "";
  const errores = tocado ? (validacion?.errores ?? []) : [];
  const puedeGuardar = !guardando && validacion !== null && validacion.errores.length === 0;

  return (
    <Page titulo={t("evidencia.registro.titulo", { id })} descripcion={t("evidencia.registro.descripcion")} atras={{ texto: t("evidencia.volver"), ruta: base }}>
      <Formulario
        onEnviar={guardar}
        acciones={
          <>
            <Boton tono="primario" tipo="enviar" deshabilitado={!puedeGuardar}>
              {guardando ? t("form.guardando") : t("evidencia.registro.guardar")}
            </Boton>
            <LinkButton to={base} tono="discreto">
              {t("form.cancelar")}
            </LinkButton>
          </>
        }
      >
        <Panel titulo={t("evidencia.registro.guardar")}>
          <CampoTexto etiqueta={t("evidencia.registro.rutaVideo")} ayuda={t("evidencia.registro.rutaVideoAyuda")} marcador="C:\Videos\recorrido.mp4" obligatorio valor={datos.ruta_video} onCambio={cambiar("ruta_video")} />
          <CampoTexto etiqueta={t("evidencia.registro.rutaTraza")} ayuda={t("evidencia.registro.rutaTrazaAyuda")} marcador="C:\Videos\recorrido.gpx" obligatorio valor={datos.ruta_traza} onCambio={cambiar("ruta_traza")} />
          <FilaDeCampos>
            <CampoTexto etiqueta={t("evidencia.registro.fecha")} tipo="fecha" maximo={hoy} obligatorio valor={datos.fecha_captura} onCambio={cambiar("fecha_captura")} />
            <CampoLista
              etiqueta={t("evidencia.registro.condiciones")}
              ayuda={t("evidencia.registro.condicionesAyuda")}
              valor={datos.condiciones}
              onCambio={cambiar("condiciones")}
              vacio={t("evidencia.registro.sinIndicar")}
              opciones={CONDICIONES.map((c) => ({ valor: c, etiqueta: t(`evidencia.condicion.${c}`) }))}
            />
          </FilaDeCampos>
          <CampoTexto etiqueta={t("evidencia.registro.grabadoPor")} ayuda={t("evidencia.registro.grabadoPorAyuda")} obligatorio largoMaximo={120} valor={datos.grabado_por} onCambio={cambiar("grabado_por")} />
          <CampoLista
            etiqueta={t("evidencia.registro.origen")}
            obligatorio
            valor={datos.origen}
            onCambio={cambiar("origen")}
            opciones={[
              { valor: "propio", etiqueta: t("evidencia.registro.origenPropio") },
              { valor: "otra_persona", etiqueta: t("evidencia.registro.origenOtra") },
            ]}
          />
          {datos.origen === "otra_persona" && <CampoCasilla etiqueta={t("evidencia.registro.consentimiento")} marcada={datos.consentimiento} onCambio={cambiar("consentimiento")} />}
          <CampoTextoLargo etiqueta={t("evidencia.registro.notas")} valor={datos.notas} onCambio={cambiar("notas")} />
        </Panel>

        <Notice intent="warning">{t("evidencia.registro.privacidad")}</Notice>
        {errores.map((e) => (
          <Notice key={e} intent="error" titulo={t("form.errores")}>
            {e}
          </Notice>
        ))}
        {(validacion?.avisos ?? []).map((a) => (
          <Notice key={a} intent="warning" titulo={t("form.avisos")}>
            {a}
          </Notice>
        ))}
        {validacion?.traza && (
          <Notice intent="info">
            {validacion.traza.duracion_s === null
              ? t("evidencia.registro.trazaLeidaSinHora", { puntos: nf(validacion.traza.puntos), m: nf(validacion.traza.longitud_m) })
              : t("evidencia.registro.trazaLeida", { puntos: nf(validacion.traza.puntos), m: nf(validacion.traza.longitud_m), s: nf(validacion.traza.duracion_s) })}
          </Notice>
        )}
        {errorGuardar && <Notice intent="error">{errorGuardar}</Notice>}
      </Formulario>
    </Page>
  );
}
