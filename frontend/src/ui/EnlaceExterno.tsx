import "./calcite";

/** Enlace a una página de otro sitio (una fuente oficial). Se abre aparte y muestra la dirección sin el protocolo. */
export function EnlaceExterno({ url }: { url: string }) {
  return (
    <calcite-link href={url} target="_blank" rel="noopener noreferrer">
      {url.replace(/^https?:\/\//, "")}
    </calcite-link>
  );
}
