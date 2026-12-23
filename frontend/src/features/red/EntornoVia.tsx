import { useTranslation } from "react-i18next";
import type { TramoDetalle } from "../../api/types";
import { nf } from "../../lib/format";
import { Nota } from "../../ui/Nota";

const COLUMNAS = ["bosque_pct", "perdida_bosque_pct"] as const;

/** Arbolado y pérdida de copa que llegan como datos externos (`cobertura_via`: entorno de la vía). No es el «bosque en el corredor» del tamizaje. */
export function EntornoVia({ d }: { d: TramoDetalle }) {
  const { t } = useTranslation();
  // Los valores de un mismo dataset comparten fuente y alcance: se dicen una sola vez.
  const grupos = new Map<string, typeof COLUMNAS[number][]>();
  for (const c of COLUMNAS) {
    if (d.externas?.[c] == null) continue;
    const dataset = d.procedencia_externas?.[c]?.dataset ?? "";
    grupos.set(dataset, [...(grupos.get(dataset) ?? []), c]);
  }
  return (
    <>
      {[...grupos].map(([dataset, columnas]) => {
        const p = d.procedencia_externas?.[columnas[0]];
        const deLaVia = dataset === "cobertura_via";
        return (
          <div key={dataset}>
            <Nota>
              {!deLaVia
                ? t("mapa.entorno.otroDataset", { dataset: dataset || "—" })
                : p?.buffer_via_m == null
                  ? t("mapa.entorno.viaSinAncho", { via: p?.entorno_id ?? d.propiedades.carretera_id })
                  : t("mapa.entorno.via", { via: p.entorno_id ?? d.propiedades.carretera_id, m: nf(p.buffer_via_m) })}
            </Nota>
            {columnas.map((c) => (
              <div key={c}>
                <Nota>{t(`mapa.entorno.${c}`, { n: nf(d.externas?.[c]) })}</Nota>
              </div>
            ))}
            <Nota>
              {t("mapa.entorno.fuente", {
                fuente: !p || p.fuente === "sin fuente" ? t("procedencia.sinFuente") : p.fuente,
                fecha: p?.fecha_descarga ?? t("mapa.entorno.sinFecha"),
              })}
            </Nota>
          </div>
        );
      })}
    </>
  );
}
