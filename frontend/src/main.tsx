import "./i18n";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { HashRouter } from "react-router-dom";
import { MetaProvider } from "./api/meta";
import { App } from "./App";
import { AppTheme } from "./ui/AppTheme";

// Rutas con «#/» para que los enlaces de la interfaz anterior (#/proyecto/P-002, #/red/zona) sigan valiendo.
createRoot(document.getElementById("raiz")!).render(
  <StrictMode>
    <AppTheme>
      <MetaProvider>
        <HashRouter>
          <App />
        </HashRouter>
      </MetaProvider>
    </AppTheme>
  </StrictMode>,
);
