import { useTranslation } from "react-i18next";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useMeta } from "./api/meta";
import { ExtraerPage } from "./features/evidencia/ExtraerPage";
import { RegistrarVideoPage } from "./features/evidencia/RegistrarVideoPage";
import { RevisorPage } from "./features/evidencia/RevisorPage";
import { FichaPage } from "./features/ficha/FichaPage";
import { InicioPage } from "./features/inicio/InicioPage";
import { ProyectoPage } from "./features/proyecto/ProyectoPage";
import { RedPage } from "./features/red/RedPage";
import { VISTAS_RED } from "./features/red/vistas";
import { nf } from "./lib/format";
import { AppShell } from "./ui/AppShell";
import { Icono } from "./ui/Icono";
import { Notice } from "./ui/Notice";

export function App() {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  const { datos } = useMeta();
  const enRed = pathname.startsWith("/red");
  const resumen = datos?.resumen;
  const secciones = [
    { valor: "proyectos", etiqueta: t("nav.puntos"), ruta: "/", icono: <Icono nombre="puntoDeEstudio" /> },
    { valor: "red", etiqueta: t("nav.red"), ruta: "/red/mapa", icono: <Icono nombre="redGeneral" /> },
  ];
  const vistasRed = VISTAS_RED.map((v) => ({ valor: v, etiqueta: t(`red.vistas.${v}`), ruta: `/red/${v}` }));
  return (
    <AppShell
      marca={t("app.marca")}
      detalleMarca={resumen && t("app.resumenRed", { km: nf(resumen.km, 1), tramos: nf(resumen.tramos), hab: nf(resumen.poblacion_en_influencia) })}
      nav={secciones}
      navActivo={enRed ? "red" : "proyectos"}
      subNav={enRed ? vistasRed : undefined}
      subNavActivo={pathname.split("/")[2]}
      aviso={datos?.es_maqueta && <Notice intent="warning" titulo={t("app.maqueta.titulo")}>{t("app.maqueta.texto")}</Notice>}
    >
      <Routes>
        <Route path="/" element={<InicioPage />} />
        <Route path="/nuevo" element={<FichaPage modo="nuevo" />} />
        <Route path="/proyecto/:id/editar" element={<FichaPage modo="editar" />} />
        <Route path="/proyecto/:id/evidencia/registrar" element={<RegistrarVideoPage />} />
        <Route path="/proyecto/:id/evidencia/:video/extraer" element={<ExtraerPage />} />
        <Route path="/proyecto/:id/evidencia/:video/revisar" element={<RevisorPage />} />
        <Route path="/proyecto/:id/:seccion?" element={<ProyectoPage />} />
        <Route path="/red" element={<Navigate to="/red/mapa" replace />} />
        <Route path="/red/:vista" element={<RedPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppShell>
  );
}
