import { useTranslation } from "react-i18next";
import { useFuente } from "../api/fuentes";
import type { Origen } from "../api/types";
import { termino } from "../lib/termino";
import { Nota } from "./Nota";
import estilos from "./Procedencia.module.css";

/** «Siempre la fuente»: estado del valor y de qué documento sale. Sin fuente se dice «sin fuente»; no se oculta. */
export function Procedencia({ estado, fuente }: { estado: string | null; fuente: string | null }) {
  const { t } = useTranslation();
  const nombre = useFuente(fuente);
  const corto = nombre ? nombre.split(" (")[0].split(" — ")[0] : fuente ? t("procedencia.sinFicha", { id: fuente }) : t("procedencia.sinFuente");
  return <Nota titulo={nombre ?? undefined}>{t("procedencia.linea", { estado: estado ? termino(estado) : t("procedencia.sinEstado"), fuente: corto })}</Nota>;
}

/** Lista de los supuestos y referencias detrás de una sección, cada uno con su procedencia. */
export function ListaOrigenes({ origenes }: { origenes: Origen[] }) {
  const { t } = useTranslation();
  return (
    <ul className={estilos.lista} aria-label={t("procedencia.etiqueta")}>
      {origenes.map((o, i) => (
        <li key={`${o.nombre ?? ""}-${i}`}>
          {o.nombre && <span className={estilos.nombre}>{o.nombre}: </span>}
          <Procedencia estado={o.estado} fuente={o.fuente} />
        </li>
      ))}
    </ul>
  );
}
