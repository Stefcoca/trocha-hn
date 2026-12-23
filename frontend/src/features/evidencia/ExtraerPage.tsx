import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useParams } from "react-router-dom";
import { enviarJson } from "../../api/client";
import type { ResultadoExtraccion } from "../../api/types";
import { nf } from "../../lib/format";
import { Boton } from "../../ui/Boton";
import { CampoNumero } from "../../ui/Campos";
import { FilaDeCampos, Formulario } from "../../ui/Formulario";
import { LinkButton } from "../../ui/LinkButton";
import { Notice } from "../../ui/Notice";
import { Page } from "../../ui/Page";
import { Panel } from "../../ui/Panel";

/** Sacar fotogramas del video cada cierta distancia y ubicarlos con la traza GPS. */
export function ExtraerPage() {
  const { t } = useTranslation();
  const { id = "", video = "" } = useParams();
  const [cadaM, setCadaM] = useState("");
  const [desfase, setDesfase] = useState("0");
  const [trabajando, setTrabajando] = useState(false);
  const [resultado, setResultado] = useState<ResultadoExtraccion | null>(null);
  const [error, setError] = useState<string | null>(null);

  const base = `/proyecto/${encodeURIComponent(id)}/evidencia`;

  const extraer = async () => {
    setTrabajando(true);
    setError(null);
    try {
      const cuerpo: { desfase_s: number; cada_m?: number } = { desfase_s: Number(desfase) || 0 };
      if (cadaM.trim() !== "") cuerpo.cada_m = Number(cadaM);
      setResultado(await enviarJson<ResultadoExtraccion>(`/api/proyectos/${encodeURIComponent(id)}/videos/${encodeURIComponent(video)}/fotogramas`, "POST", cuerpo));
    } catch (e) {
      setError(t("evidencia.extraccion.error", { error: (e as Error).message }));
    } finally {
      setTrabajando(false);
    }
  };

  return (
    <Page titulo={t("evidencia.extraccion.titulo", { video })} descripcion={t("evidencia.extraccion.descripcion")} atras={{ texto: t("evidencia.volver"), ruta: base }}>
      <Formulario
        onEnviar={extraer}
        acciones={
          <>
            <Boton tono="primario" tipo="enviar" deshabilitado={trabajando}>
              {trabajando ? t("evidencia.extraccion.extrayendo") : resultado ? t("evidencia.reextraer") : t("evidencia.extraer")}
            </Boton>
            <LinkButton to={base} tono="discreto">
              {t("evidencia.volver")}
            </LinkButton>
          </>
        }
      >
        <Panel titulo={t("evidencia.extraer")}>
          <FilaDeCampos>
            <CampoNumero etiqueta={t("evidencia.extraccion.cadaM")} ayuda={t("evidencia.extraccion.cadaMAyuda")} paso={1} minimo={2} maximo={100} valor={cadaM} onCambio={setCadaM} />
            <CampoNumero etiqueta={t("evidencia.extraccion.desfase")} ayuda={t("evidencia.extraccion.desfaseAyuda")} paso={0.5} valor={desfase} onCambio={setDesfase} />
          </FilaDeCampos>
        </Panel>
        {resultado && (
          <>
            <Notice intent="info">{t("evidencia.extraccion.resultado", { count: resultado.fotogramas, n: nf(resultado.fotogramas), sin: nf(resultado.sin_tramo) })}</Notice>
            {resultado.avisos.map((a) => (
              <Notice key={a} intent="warning">
                {a}
              </Notice>
            ))}
            <div>
              <LinkButton to={`${base}/${encodeURIComponent(video)}/revisar`}>{t("evidencia.extraccion.revisar")}</LinkButton>
            </div>
          </>
        )}
        {error && <Notice intent="error">{error}</Notice>}
      </Formulario>
    </Page>
  );
}
