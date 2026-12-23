import { useTranslation } from "react-i18next";
import { Navigate, useParams } from "react-router-dom";
import { useApi } from "../../api/client";
import { FuentesProvider } from "../../api/fuentes";
import type { Normativas } from "../../api/types";
import { Cargando } from "../../ui/Cargando";
import { Page } from "../../ui/Page";
import { Datos } from "./Datos";
import { Mapa } from "./Mapa";
import { Prioridad } from "./Prioridad";
import { Secciones } from "./Secciones";
import { VISTAS_RED } from "./vistas";
import { Vulnerabilidad } from "./Vulnerabilidad";
import { Zona } from "./Zona";

/** Las vistas cuyo mapa va junto a un panel lateral ocupan todo el ancho; las demás (tablas y formularios, aunque lleven un mapa), un ancho cómodo de leer. */
const ANCHO_COMPLETO = new Set<string>(["mapa", "vulnerabilidad"]);

/** «Red general»: comparar entre puntos de estudio y revisar los datos de toda la red. Cada vista muestra de dónde sale cada valor. */
export function RedPage() {
  const { t } = useTranslation();
  const { vista } = useParams();
  // Los nombres de las fuentes se piden una vez para todas las vistas; si no llegan, cada fuente se muestra por su id, sin ocultarla.
  const normativas = useApi<Normativas>("/api/normativas");
  const actual = VISTAS_RED.find((v) => v === vista);
  if (!actual) return <Navigate to="/red/mapa" replace />;
  return (
    <Page ancho={ANCHO_COMPLETO.has(actual) ? "completo" : "contenido"} cabecera={actual === "mapa" ? "flotante" : "fila"} titulo={t(`red.vistas.${actual}`)} descripcion={t(`red.descripciones.${actual}`)}>
      {normativas.cargando ? (
        <Cargando />
      ) : (
        <FuentesProvider fuentes={normativas.datos?.normativas ?? []}>
          {actual === "mapa" && <Mapa />}
          {actual === "secciones" && <Secciones />}
          {actual === "prioridad" && <Prioridad />}
          {actual === "vulnerabilidad" && <Vulnerabilidad />}
          {actual === "zona" && <Zona />}
          {actual === "datos" && <Datos />}
        </FuentesProvider>
      )}
    </Page>
  );
}
