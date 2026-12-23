/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";

// En desarrollo, Vite (5173) reenvía /api al back (uvicorn, 8000): no hace falta CORS.
// En producción el back sirve frontend/dist en el mismo origen.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": "http://127.0.0.1:8000" } },
  // La página del prototipo con Calcite (calcite.html) se construye junto a la app.
  build: { outDir: "dist", cssTarget: "chrome123", rollupOptions: { input: { main: "index.html", calcite: "calcite.html" } } },
  test: {
    environment: "jsdom",
    setupFiles: ["./vitest.setup.ts"],
    css: false,
    // Calcite no se carga en las pruebas (ver src/pruebas/calcite-stub.ts).
    alias: [{ find: /^@esri\/calcite-components(\/.*)?$/, replacement: fileURLToPath(new URL("./src/pruebas/calcite-stub.ts", import.meta.url)) }],
  },
});
