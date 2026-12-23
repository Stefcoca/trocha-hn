import { useTranslation } from "react-i18next";
import "./calcite";

/** Indicador de carga único para toda la app. */
export function Cargando() {
  const { t } = useTranslation();
  return <calcite-loader scale="s" text={t("comun.cargando")} label={t("comun.cargando")} />;
}
