import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { useTema } from "./AppTheme";
import "./calcite";
import { type ItemNav, SectionTabs } from "./SectionTabs";
import { SelectorIdioma } from "./SelectorIdioma";
import estilos from "./AppShell.module.css";

interface Props {
  marca: string;
  detalleMarca?: string;
  nav: ItemNav[];
  navActivo: string;
  subNav?: ItemNav[];
  subNavActivo?: string;
  aviso?: ReactNode;
  children: ReactNode;
}

/** Marco de toda la app (Calcite): UNA sola fila con la marca, las secciones, las vistas de la sección (si hay), el idioma y el tema; debajo, el aviso y el contenido. */
export function AppShell({ marca, detalleMarca, nav, navActivo, subNav, subNavActivo, aviso, children }: Props) {
  const { modo, alternar } = useTema();
  const { t } = useTranslation();

  return (
    <calcite-shell class={estilos.raiz}>
      <calcite-navigation slot="header">
        <calcite-navigation-logo slot="logo" heading={marca} description={detalleMarca} href="#/" label={t("app.irAInicio", { marca })} />
        <SectionTabs items={nav} activo={navActivo} etiqueta={t("app.secciones")} ranura="content-start" />
        {subNav && <span slot="content-start" className={estilos.separador} aria-hidden="true" />}
        {subNav && <SectionTabs items={subNav} activo={subNavActivo} etiqueta={t("app.vistasRed")} ranura="content-start" />}
        <div slot="content-end" className={estilos.acciones}>
          <SelectorIdioma />
          <calcite-action text={t("app.cambiarTema")} icon={modo === "oscuro" ? "brightness" : "moon"} onClick={alternar} />
        </div>
      </calcite-navigation>
      <div className={estilos.cuerpo}>
        {aviso}
        <main className={estilos.contenido}>{children}</main>
      </div>
    </calcite-shell>
  );
}
