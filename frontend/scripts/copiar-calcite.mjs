// Copia los íconos y textos de Calcite (15 MB) de node_modules a public/calcite/assets, para que la app funcione sin internet.
// Calcite los busca en <ruta>/assets/<componente>/...; public/calcite/ no se sube a git (está en .gitignore).
import { cpSync, mkdirSync } from "node:fs";

const origen = "node_modules/@esri/calcite-components/dist/cdn/assets";
const destino = "public/calcite/assets";
mkdirSync(destino, { recursive: true });
cpSync(origen, destino, { recursive: true });
console.log(`Recursos de Calcite copiados a ${destino}`);
