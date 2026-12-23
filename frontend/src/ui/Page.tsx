import { createContext, type ReactNode, useContext, useEffect, useId } from "react";
import { useTranslation } from "react-i18next";
import "./calcite";
import { LinkButton } from "./LinkButton";
import estilos from "./Page.module.css";
import { clases } from "./clases";

interface Props {
  titulo: string;
  descripcion?: string;
  /** «completo» para pantallas con mapa; por defecto el contenido se limita a un ancho cómodo de leer. */
  ancho?: "contenido" | "completo";
  /**
   * «fila» (por defecto): el título ocupa su propia línea sobre el contenido.
   * «flotante»: la pantalla lo coloca ella misma, dentro de un contenedor junto a sus paneles (`TituloPanel`), para no gastar una franja sobre el mapa.
   * Con «flotante» la pantalla DEBE incluir un `TituloPanel`: es lo que dibuja el título (el h1) de la pantalla.
   */
  cabecera?: "fila" | "flotante";
  /** Enlace para volver a la pantalla de la que se viene. */
  atras?: { texto: string; ruta: string };
  children?: ReactNode;
}

interface DatosCabecera {
  titulo: string;
  descripcion?: string;
  flotante: boolean;
}

const CabeceraContext = createContext<DatosCabecera | null>(null);

/** El título (el h1 de la pantalla) con un ícono de información que abre, al pulsarlo, la frase que dice qué es la pantalla: no ocupa espacio fijo. */
function TituloConAyuda({ titulo, descripcion, pequeno }: { titulo: string; descripcion?: string; pequeno?: boolean }) {
  const { t } = useTranslation();
  const idAyuda = useId();
  return (
    <div className={estilos.titulo}>
      <h1 className={clases(estilos.rotulo, pequeno ? estilos.rotuloPequeno : estilos.rotuloGrande)}>{titulo}</h1>
      {descripcion && (
        <>
          <calcite-action id={idAyuda} icon="information" scale="s" appearance="transparent" text={t("app.queEsEstaPantalla")} />
          <calcite-popover reference-element={idAyuda} placement="bottom-start" overlay-positioning="fixed" label={t("app.queEsEstaPantalla")}>
            <p className={estilos.descripcion}>{descripcion}</p>
          </calcite-popover>
        </>
      )}
    </div>
  );
}

/** Estructura de toda pantalla: el título con un ícono que abre su descripción corta, y el contenido debajo. */
export function Page({ titulo, descripcion, ancho = "contenido", cabecera = "fila", atras, children }: Props) {
  const { t } = useTranslation();
  const enFila = cabecera === "fila";
  // El título de la pestaña dice en qué pantalla se está (quien usa un lector de pantalla lo oye primero, y el historial del navegador lo muestra).
  useEffect(() => {
    const marca = t("app.marca");
    document.title = `${titulo} · ${marca}`;
    return () => {
      document.title = marca;
    };
  }, [titulo, t]);
  return (
    <CabeceraContext.Provider value={{ titulo, descripcion, flotante: !enFila }}>
      <section className={clases(estilos.pagina, ancho === "contenido" && estilos.contenido)}>
        {(atras || enFila) && (
          <div className={estilos.cabecera}>
            {atras && (
              <LinkButton to={atras.ruta} tono="discreto">
                ← {atras.texto}
              </LinkButton>
            )}
            {enFila && <TituloConAyuda titulo={titulo} descripcion={descripcion} />}
          </div>
        )}
        {children}
      </section>
    </CabeceraContext.Provider>
  );
}

/** Si el título de la pantalla flota (no ocupa una fila): quien dibuja el contenido puede aprovechar ese alto. */
export function useCabeceraFlotante(): boolean {
  return useContext(CabeceraContext)?.flotante ?? false;
}

/** El título de la pantalla en un contenedor pequeño, con sus acciones (p. ej. «Nuevo punto de estudio») en la misma línea. Solo con `Page cabecera="flotante"`. */
export function TituloPanel({ acciones }: { acciones?: ReactNode }) {
  const datos = useContext(CabeceraContext);
  if (!datos) throw new Error("TituloPanel se usa dentro de <Page>");
  return (
    <div className={estilos.panel}>
      <TituloConAyuda titulo={datos.titulo} descripcion={datos.descripcion} pequeno />
      {acciones}
    </div>
  );
}
