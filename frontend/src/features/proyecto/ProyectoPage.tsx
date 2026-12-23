import { useTranslation } from "react-i18next";
import { Navigate, useParams } from "react-router-dom";
import { useApi } from "../../api/client";
import { FuentesProvider } from "../../api/fuentes";
import type { Panorama } from "../../api/types";
import { nf } from "../../lib/format";
import { Cargando } from "../../ui/Cargando";
import { Notice } from "../../ui/Notice";
import { Page } from "../../ui/Page";
import { SectionTabs } from "../../ui/SectionTabs";
import { Beneficiarios } from "./Beneficiarios";
import { Clima } from "./Clima";
import { Condicion } from "./Condicion";
import { Criterios } from "./Criterios";
import { Evidencia } from "./Evidencia";
import { Ficha } from "./Ficha";
import { Mantenimiento } from "./Mantenimiento";
import { Prioridad } from "./Prioridad";
import { Resumen } from "./Resumen";
import { esSeccion, SECCIONES } from "./secciones";
import { Terreno } from "./Terreno";
import { Tratamiento } from "./Tratamiento";
import { Vista } from "./Vista";

const CONTENIDO = { resumen: Resumen, ficha: Ficha, condicion: Condicion, tratamiento: Tratamiento, clima: Clima, terreno: Terreno, vista: Vista, evidencia: Evidencia, beneficiarios: Beneficiarios, prioridad: Prioridad, mantenimiento: Mantenimiento, criterios: Criterios };

/** Panorama de un punto de estudio: las variables de su ubicación, por tema, cada una con su fuente. */
export function ProyectoPage() {
  const { t } = useTranslation();
  const { id = "", seccion } = useParams();
  const { datos: d, error, recargar } = useApi<Panorama>(`/api/proyectos/${encodeURIComponent(id)}/dashboard`);
  const atras = { texto: t("nav.puntos"), ruta: "/" };

  if (error) {
    return (
      <Page titulo={t("punto.errorTitulo")} atras={atras}>
        <Notice intent="error">{error}</Notice>
      </Page>
    );
  }
  if (!d) return <Cargando />;
  if (seccion && !esSeccion(seccion)) return <Navigate to={`/proyecto/${encodeURIComponent(id)}/resumen`} replace />;

  const p = d.proyecto;
  const activa = esSeccion(seccion) ? seccion : "resumen";
  const Seccion = CONTENIDO[activa];
  return (
    <Page titulo={`${p.id} · ${p.nombre}`} descripcion={`${p.carretera_id} · km ${nf(p.km_ini, 1)}–${nf(p.km_fin, 1)}`} atras={atras}>
      {d.sin_tramos ? (
        <Notice intent="info">{t("punto.sinTramos")}</Notice>
      ) : (
        <FuentesProvider fuentes={d.fuentes}>
          <SectionTabs
            etiqueta={t("punto.secciones")}
            activo={activa}
            items={SECCIONES.map((s) => ({ valor: s, etiqueta: t(`punto.seccion.${s}`), ruta: `/proyecto/${encodeURIComponent(id)}/${s}` }))}
          />
          <Seccion d={d} recargar={recargar} />
        </FuentesProvider>
      )}
    </Page>
  );
}
