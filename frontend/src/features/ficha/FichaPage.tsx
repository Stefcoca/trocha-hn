import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";
import { enviarJson, useApi } from "../../api/client";
import { useMeta } from "../../api/meta";
import type { Limites, PuntoEstudio, PuntoGuardado, PuntosEstudio, Tramos, Ubicacion, Validacion } from "../../api/types";
import { nf } from "../../lib/format";
import { useRetardo } from "../../lib/retardo";
import { termino } from "../../lib/termino";
import { Boton } from "../../ui/Boton";
import { CampoLista, CampoNumero, CampoTexto, CampoTextoLargo } from "../../ui/Campos";
import { Cargando } from "../../ui/Cargando";
import { FilaDeCampos, Formulario } from "../../ui/Formulario";
import { LinkButton } from "../../ui/LinkButton";
import { MapView } from "../../ui/MapView";
import { Nota } from "../../ui/Nota";
import { Notice } from "../../ui/Notice";
import { Page } from "../../ui/Page";
import { Panel } from "../../ui/Panel";

type Campo = "nombre" | "descripcion" | "responsable" | "origen_datos" | "observaciones" | "carretera_id" | "km_ini" | "km_fin" | "lat" | "lon";
type Datos = Record<Campo, string>;

const VACIO: Datos = { nombre: "", descripcion: "", responsable: "", origen_datos: "propio", observaciones: "", carretera_id: "", km_ini: "", km_fin: "", lat: "", lon: "" };

const texto = (v: string | number | null | undefined) => (v == null ? "" : String(v));

function desdePunto(p: PuntoEstudio): Datos {
  return {
    nombre: texto(p.nombre),
    descripcion: texto(p.descripcion),
    responsable: texto(p.ficha?.responsable),
    origen_datos: texto(p.ficha?.origen_datos) || "propio",
    observaciones: texto(p.ficha?.observaciones),
    carretera_id: texto(p.carretera_id),
    km_ini: texto(p.km_ini),
    km_fin: texto(p.km_fin),
    lat: texto(p.ficha?.lat),
    lon: texto(p.ficha?.lon),
  };
}

/** Lo que se envía al back. No incluye presupuesto ni tratamiento: el back conserva los que ya tenía (esta pantalla no los maneja). */
function cuerpo(d: Datos, id?: string) {
  const o: Record<string, string | null> = {};
  for (const [k, v] of Object.entries(d)) o[k] = v.trim() === "" ? null : v.trim();
  return id ? { ...o, id } : o;
}

const enNumero = (v: string) => v.trim() !== "" && Number.isFinite(Number(v));

interface PropsFormulario {
  punto: PuntoEstudio | null;
  red: Tramos;
  limites: Limites;
}

function FichaFormulario({ punto, red, limites }: PropsFormulario) {
  const { t } = useTranslation();
  const navegar = useNavigate();
  const [datos, setDatos] = useState<Datos>(() => (punto ? desdePunto(punto) : VACIO));
  const [validacion, setValidacion] = useState<Validacion | null>(null);
  const [guardando, setGuardando] = useState(false);
  const [errorGuardar, setErrorGuardar] = useState<string | null>(null);
  const cambiar = (campo: Campo) => (valor: string) => setDatos((d) => ({ ...d, [campo]: valor }));

  const id = punto?.id;
  const retardados = useRetardo(datos);
  const centroInicial = useMemo<[number, number] | undefined>(() => (punto?.ficha?.lat != null && punto.ficha.lon != null ? [punto.ficha.lat, punto.ficha.lon] : undefined), [punto]);

  // El servidor revisa la ficha mientras se escribe: los errores impiden guardar; los avisos, no.
  useEffect(() => {
    let vigente = true;
    enviarJson<Validacion>("/api/proyectos/validar", "POST", cuerpo(retardados, id))
      .then((r) => vigente && setValidacion(r))
      .catch(() => undefined);
    return () => {
      vigente = false;
    };
  }, [retardados, id]);

  // Qué hay en la coordenada marcada: municipio, camino más cercano y la carretera y km que se proponen.
  const hayCoordenada = enNumero(retardados.lat) && enNumero(retardados.lon);
  const ubicacion = useApi<Ubicacion>(hayCoordenada ? `/api/ubicar?lat=${encodeURIComponent(retardados.lat)}&lon=${encodeURIComponent(retardados.lon)}` : null).datos;
  const propuesta = ubicacion?.propuesta ?? null;
  const aplicarPropuesta = () => {
    if (propuesta) setDatos((d) => ({ ...d, carretera_id: propuesta.carretera_id, km_ini: String(propuesta.km_ini), km_fin: String(propuesta.km_fin) }));
  };
  const sinCarretera = !datos.carretera_id && !datos.km_ini && !datos.km_fin;
  useEffect(() => {
    // Solo se rellena solo si la persona no había escrito nada de la carretera.
    if (propuesta && sinCarretera) aplicarPropuesta();
  }, [propuesta]);

  const carreteras = useMemo(() => {
    const porId = new Map<string, { valor: string; etiqueta: string }>();
    for (const f of red.features) {
      const p = f.properties;
      porId.set(p.carretera_id, {
        valor: p.carretera_id,
        etiqueta: t("form.carreteraOpcion", { id: p.carretera_id, nombre: p.nombre, superficie: termino(p.superficie) }),
      });
    }
    return [...porId.values()];
  }, [red, t]);

  const marcador = enNumero(datos.lat) && enNumero(datos.lon) ? { lat: Number(datos.lat), lon: Number(datos.lon) } : null;
  const fondo = useMemo(() => red.features.map((f) => f.geometry.coordinates), [red]);
  const marcar = (lat: number, lon: number) => setDatos((d) => ({ ...d, lat: lat.toFixed(6), lon: lon.toFixed(6) }));

  const guardar = async () => {
    setGuardando(true);
    setErrorGuardar(null);
    try {
      const r = punto
        ? await enviarJson<PuntoGuardado>(`/api/proyectos/${encodeURIComponent(punto.id)}/ficha`, "PUT", cuerpo(datos, punto.id))
        : await enviarJson<PuntoGuardado>("/api/proyectos", "POST", cuerpo(datos));
      navegar(`/proyecto/${encodeURIComponent(r.proyecto.id)}/ficha`);
    } catch (e) {
      setErrorGuardar(t("form.errorGuardar", { error: (e as Error).message }));
      setGuardando(false);
    }
  };

  const sinEscribir = !datos.nombre.trim() && !datos.carretera_id;
  const errores = sinEscribir ? [] : (validacion?.errores ?? []);
  const puedeGuardar = !guardando && validacion?.ok === true;
  const atras = punto ? { texto: `${punto.id}`, ruta: `/proyecto/${encodeURIComponent(punto.id)}/ficha` } : { texto: t("nav.puntos"), ruta: "/" };

  return (
    <Page titulo={punto ? t("form.tituloEditar", { id: punto.id }) : t("form.tituloNuevo")} descripcion={t("form.descripcion")} atras={atras}>
      <Formulario
        onEnviar={guardar}
        acciones={
          <>
            <Boton tono="primario" tipo="enviar" deshabilitado={!puedeGuardar}>
              {guardando ? t("form.guardando") : punto ? t("form.guardar") : t("form.crear")}
            </Boton>
            <LinkButton to={atras.ruta} tono="discreto">
              {t("form.cancelar")}
            </LinkButton>
          </>
        }
      >
        <Panel titulo={t("form.identificacion")}>
          <CampoTexto etiqueta={t("form.nombre")} obligatorio valor={datos.nombre} onCambio={cambiar("nombre")} largoMaximo={120} />
          <CampoTextoLargo etiqueta={t("form.descripcionCampo")} valor={datos.descripcion} onCambio={cambiar("descripcion")} />
          <FilaDeCampos>
            <CampoTexto etiqueta={t("form.responsable")} valor={datos.responsable} onCambio={cambiar("responsable")} largoMaximo={120} />
            <CampoLista
              etiqueta={t("form.origenDatos")}
              valor={datos.origen_datos}
              onCambio={cambiar("origen_datos")}
              opciones={[
                { valor: "propio", etiqueta: t("form.origenPropio") },
                { valor: "otra_persona", etiqueta: t("form.origenOtra") },
              ]}
            />
          </FilaDeCampos>
          <CampoTextoLargo etiqueta={t("form.observaciones")} valor={datos.observaciones} onCambio={cambiar("observaciones")} />
        </Panel>

        <Panel titulo={t("form.localizacion")}>
          <Nota>{t("form.mapaAyuda")}</Nota>
          <MapView
            descripcion={t("form.mapaDescripcion")}
            limites={limites}
            fondo={fondo}
            lineas={[]}
            enfocar={null}
            marcador={marcador}
            onMapaClic={marcar}
            centro={centroInicial}
            altura="320px"
            pie={t("form.mapaPie")}
          />
          <FilaDeCampos>
            <CampoNumero etiqueta={t("form.lat")} ayuda={t("form.latAyuda")} paso={0.000001} valor={datos.lat} onCambio={cambiar("lat")} />
            <CampoNumero etiqueta={t("form.lon")} ayuda={t("form.lonAyuda")} paso={0.000001} valor={datos.lon} onCambio={cambiar("lon")} />
          </FilaDeCampos>
          {ubicacion?.dentro_de_honduras && (
            <Notice intent="info">
              {ubicacion.municipio
                ? t("form.municipio", { municipio: ubicacion.municipio.municipio, codigo: ubicacion.municipio.codigo, departamento: ubicacion.municipio.departamento })
                : t("form.sinMunicipio")}
              {ubicacion.tramo_cercano &&
                ` · ${t("form.caminoCercano", { carretera: ubicacion.tramo_cercano.carretera_id, ini: nf(ubicacion.tramo_cercano.km_ini, 1), fin: nf(ubicacion.tramo_cercano.km_fin, 1), m: nf(ubicacion.tramo_cercano.distancia_m) })}`}
              {ubicacion.aviso && ` · ${ubicacion.aviso}`}
              {propuesta && (
                <Boton tono="discreto" onClick={aplicarPropuesta}>
                  {t("form.usarPropuesta")}
                </Boton>
              )}
            </Notice>
          )}
          <CampoLista etiqueta={t("form.carretera")} obligatorio valor={datos.carretera_id} onCambio={cambiar("carretera_id")} vacio={t("form.elegirCarretera")} opciones={carreteras} />
          <FilaDeCampos>
            <CampoNumero etiqueta={t("form.kmIni")} obligatorio paso={0.1} valor={datos.km_ini} onCambio={cambiar("km_ini")} />
            <CampoNumero etiqueta={t("form.kmFin")} obligatorio paso={0.1} valor={datos.km_fin} onCambio={cambiar("km_fin")} />
          </FilaDeCampos>
        </Panel>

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
        {errorGuardar && <Notice intent="error">{errorGuardar}</Notice>}
      </Formulario>
    </Page>
  );
}

/** Crear (`/nuevo`) o editar (`/proyecto/ID/editar`) la ficha de un punto de estudio. Es el mismo formulario para las dos cosas. */
export function FichaPage({ modo }: { modo: "nuevo" | "editar" }) {
  const { t } = useTranslation();
  const { id } = useParams();
  const meta = useMeta();
  const puntos = useApi<PuntosEstudio>("/api/proyectos");
  const red = useApi<Tramos>("/api/tramos");
  const error = meta.error ?? puntos.error ?? red.error;
  if (error) return <Notice intent="error">{t("form.errorCarga", { error })}</Notice>;
  if (!meta.datos || !puntos.datos || !red.datos) return <Cargando />;
  const punto = modo === "editar" ? (puntos.datos.proyectos.find((p) => p.id === id) ?? null) : null;
  if (modo === "editar" && !punto) return <Notice intent="error">{t("form.errorCarga", { error: id ?? "" })}</Notice>;
  return <FichaFormulario punto={punto} red={red.datos} limites={meta.datos.limites} />;
}
