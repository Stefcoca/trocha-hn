# 01 · Arquitectura

## Idea central: el tramo

Una carretera se divide en **tramos** de longitud fija (500 m por defecto) con **referencia lineal**:
`tramo_id = carretera + abscisa de inicio en metros` (ej. `RM02-05500` = ramal RM02, km 5.5 a 6.0).

Cada módulo escribe indicadores **en el tramo**. Nadie habla con nadie más que con el tramo: por eso se puede
cambiar un módulo (p. ej. sustituir el índice de riesgo por un modelo predictivo) sin tocar los demás.

```mermaid
flowchart LR
  RED[Red vial] --> T((TRAMO))
  COND[Condición<br/>inspección / visión] --> T
  IMP[Impacto socioeconómico] --> T
  CLI[Clima y ambiente] --> T
  T --> COSTO[Tratamiento y costo]
  T --> PRIO[Priorización multicriterio]
  COSTO --> PRIO
  PRIO --> PROY[Proyectos y ciclo]
  PROY -. re-medición al cierre .-> COND
  NORM[Normativas y supuestos] -. fundamenta .-> COSTO & PRIO & CLI
```

## Capas

```mermaid
flowchart TB
  subgraph Fuera de la app
    V[Video + GPS] --> ML[ml/: fotogramas → modelo → agregación por tramo]
    GEE[Google Earth Engine] --> CSVG[estadisticas_tramo.csv]
    INST[Shapefiles / CSV institucionales]
  end
  ML --> REAL
  CSVG --> REAL
  INST --> ING[scripts/ingest.py + mapeo de columnas] --> REAL
  subgraph Datos
    REAL[data/real/ — no versionado]
    SAMPLE[data/sample/ — maqueta ficticia]
    CAT[data/catalog/ — esquemas y fuentes]
  end
  REAL --> BK[Capa de datos: valida esquema, elige REAL o MAQUETA]
  SAMPLE --> BK
  CAT --> BK
  CFG[config/*.yaml<br/>pesos, umbrales, costos, reglas] --> PIPE
  BK --> PIPE[app/pipeline.py: calcula todo por tramo]
  PIPE --> API[API FastAPI /api/*]
  API --> WEB[frontend/: puntos de estudio, mapa, prioridad, vulnerabilidad, zona, datos]
  API --> PLANOS[Paquete de diseño → sistema de planos]
```

| Capa | Dónde | Regla |
|---|---|---|
| Datos | `app/data/` | Lo único que sabe de archivos y bases de datos. Entrega tablas normalizadas en EPSG:4326 |
| Lógica | `app/<módulo>/` | Funciones puras sobre tablas en CRS métrico. Sin estado, sin API: fáciles de probar |
| Orquestación | `app/pipeline.py` | Llama a los módulos en orden y guarda el resultado en caché (se invalida al cambiar datos o config) |
| API | `app/api.py` | Solo arma respuestas |
| Interfaz | `frontend/` | React + TypeScript + Vite + Calcite; Leaflet viene en el paquete (sin CDN); se construye con `npm run build` y el back la sirve en «/» |
| Configuración | `config/` | Nada «quemado» en el código: pesos, umbrales, costos y reglas son YAML |

## Mapa del proyecto por zonas

Qué hay en cada zona, medido sobre los imports del código (23-dic-2026). Es la base para ordenar carpetas (ver `05`).

| Zona | Dónde está hoy | Quién la usa |
|---|---|---|
| Front | `frontend/` | El navegador; el back sirve lo construido en «/» |
| Back (API) | `app/main.py`, `app/api.py` (767 líneas, todas las rutas), `app/config.py` | El front |
| Orquestación | `app/pipeline.py` | La API, `ml/`, `scripts/` |
| Análisis | `condition`, `costs`, `maintenance`, `prioritization`, `impact`, `climate`, `terrain`, `vulnerability` | El pipeline y la API |
| Datos | `data`, `adquisicion`, `publicacion` | Todo lo anterior y `scripts/` |
| Núcleo de red | `network` (tramos y topología) | Pipeline, impacto, adquisición, visión, `ml/` |
| Proyecto y campo | `lifecycle`, `vision`, `integrations` | La API |
| Transversal | `norms`, `app/config.py` | Casi todos |
| Aparte | `ml/`, `scripts/`, `sitio/`, `supabase/` | Se corren a mano |
| Worker de clima | `api/` (Cloudflare). **No es** la API de la app, que es `app/api.py` | La API abierta «Datos Clima HN» |

Cruces a resolver antes de mover carpetas:

- `data` y `adquisicion` se importan entre sí.
- `data` importa de `vision` (flujo de campo), y `terrain` importa de `data` e `integrations`.
- `app/api.py` importa de casi todos los módulos; dos pruebas importan de él directamente.
- `app/config.py` y `app/vision/asistida.py` calculan rutas según su profundidad: moverlos cambia esas rutas.

## Modelo de datos

```mermaid
erDiagram
  CARRETERA ||--o{ TRAMO : "se segmenta en"
  CARRETERA ||--o{ INSPECCION : "km_ini–km_fin"
  INSPECCION ||--o{ DANO : contiene
  INSPECCION }o--o{ TRAMO : "se asigna por traslape"
  TRAMO ||--o{ DETECCION : "imágenes localizadas"
  TRAMO }o--|| MUNICIPIO : "punto medio dentro de"
  COMUNIDAD }o--|| TRAMO : "tramo más cercano"
  PROYECTO }o--o{ TRAMO : "carretera + km"
  PROYECTO ||--o{ APROBACION : puertas
  MUNICIPIO ||--|| INDICADORES_MUNICIPALES : codigo
  CARRETERA { string carretera_id PK
              string superficie
              string jerarquia
              float ancho_m
              float tpda }
  TRAMO { string tramo_id PK
          float km_ini
          float km_fin
          float indice_condicion
          float costo_total
          float prioridad }
  INSPECCION { string inspeccion_id PK
               date fecha
               string metodo }
  DANO { string tipo
         string severidad
         float extension_pct }
```

Puntos importantes:

- **Las inspecciones no guardan `tramo_id`**, guardan `carretera_id + km_ini + km_fin`. Así se puede cambiar la longitud
  del tramo sin rehacer inspecciones. La app asigna a cada tramo la inspección más reciente que lo cubre.
- **Los tramos no se almacenan** en modo local: se recalculan de la red. En Supabase sí se materializan (migración 002).
- Los esquemas exactos están en `data/catalog/datasets.yaml` y en [02](02_CATALOGO_DATOS.md).

## Flujo de cálculo (app/pipeline.py)

```mermaid
flowchart TD
  A[1. Segmentar red<br/>uniones, grafo, árbol desde el origen] --> B[2. Condición<br/>asignar inspección → índice → reglas → costo]
  B --> C[3. Impacto<br/>comunidad→tramo más cercano, servicios, área productiva,<br/>acumulado aguas arriba, tiempos de viaje]
  C --> D[4. Clima y ambiente<br/>lluvia, pendiente, amenazas, cruces de cauce → riesgo por escenario;<br/>corredor × áreas protegidas/bosque → tamizaje]
  D --> E[5. Priorización<br/>normalizar criterios × pesos × factor de necesidad]
```

### Fórmulas (todas en `config/`, todas supuestas)

| Indicador | Fórmula |
|---|---|
| Índice de condición | `100 − Σ (peso_daño × factor_severidad × extensión_%)`, mínimo 0 |
| Tratamiento | Primera regla que se cumple (lista ordenada por superficie) + reglas complementarias de drenaje |
| Costo | `Σ cantidad × costo unitario`; cantidad en km, m² (largo × ancho × extensión) o unidades |
| Población acumulada | Población del tramo + la de todos los tramos cuyo camino al origen pasa por él |
| Riesgo climático | `100 × Σ peso × subindicador normalizado (escala fija)`; la lluvia extrema se multiplica por el cambio del escenario |
| Prioridad | `100 × Σ peso × criterio normalizado / Σ pesos`, multiplicado por `0.3 + 0.7 × necesidad de condición` |
| B/C simplificada | `VP(ahorro de costo de operación vehicular) / costo` |
| Vulnerabilidad municipal | Indicadores normalizados (min-max recortado 5–95) → media ponderada por dimensión → agregación |
| Prioridad vial municipal | `V^a × B^b × C^c` reescalado a 100 (vulnerabilidad, brecha de accesibilidad, costo-eficiencia) |

## Decisiones de diseño y por qué

| Decisión | Por qué | Costo aceptado |
|---|---|---|
| Tramo de longitud fija | Simple, comparable, estable para series de tiempo | Un tramo puede mezclar condiciones; alternativa futura: tramos homogéneos |
| Reglas (no ML) para tratamiento | Deben ser auditables y defendibles ante una corporación municipal | Hay que mantener las reglas a mano |
| Configuración en YAML con `estado`/`fuente` | Cada número se puede discutir y rastrear; la app muestra qué es supuesto | Más verboso |
| Índice de condición simplificado | PCI/URCI exigen curvas de deducción no reproducidas aquí | No es comparable con un PCI oficial |
| Multiplicar la prioridad por la necesidad | Evita que un tramo en buen estado encabece la lista solo por ser importante | Menos «puro» que una suma ponderada; es configurable |
| Rutinario fuera del ranking | El mantenimiento rutinario se presupuesta para toda la red, no compite | — |
| Árbol de dependencia desde un origen | Captura «si este tramo se corta, quién queda aislado» | En redes con circuitos subestima la redundancia |
| Backend local por defecto | Funciona sin servidor ni cuenta; ideal para piloto | Sin multiusuario ni historial |
| GEE fuera de la app | Sin dependencia en vivo, sin credenciales en el servidor, reproducible | Un paso manual |
| Visión como pipeline aparte (`ml/`) | Dependencias pesadas y GPU no deben contaminar la app | Un paso manual |
| Datos reales fuera de git | Privacidad y licencias de terceros | Hay que respaldarlos aparte |

## Cómo sustituir piezas

### Índice de condición → PCI / URCI reales
Reemplazar `app/condition/index.py::indice_condicion` por la implementación con curvas de deducción y valor deducido
corregido. La firma (`danos, superficie, cfg → índice, desglose`) no cambia. Requiere densidad por unidad de muestra,
no solo «extensión %»: habría que añadir columnas a `danos.csv`.

### Riesgo climático → modelo predictivo
Hoy `app/climate/risk.py::riesgo_escenarios` es una suma ponderada. Para un modelo real:

1. **Variable objetivo:** registro histórico de daños por evento (cortes, derrumbes, lavado) por tramo y fecha — hoy no existe; empezar a registrarlo.
2. **Predictores:** los mismos campos de exposición + lluvia del evento (CHIRPS) + condición previa.
3. **Modelo:** empezar con regresión logística (interpretable); después árboles potenciados.
4. **Escenarios:** aplicar el modelo con la lluvia perturbada según CMIP6.
5. Devolver la misma estructura `{tramo: {escenario: {indice, categoria, subindicadores}}}` y el resto de la app no se entera.

Sin unos cientos de eventos registrados, un modelo así no es mejor que el índice de reglas.

### Evaluación económica → RED / HDM-4
`app/costs/estimate.py::beneficio_costo` es deliberadamente mínimo. Para decidir inversiones, exportar los tramos
candidatos y evaluarlos en RED (Banco Mundial, caminos de bajo tránsito).

### Archivos → Supabase/PostGIS
`DATA_BACKEND=supabase` activa `SupabaseBackend`, que lee vistas `api_<dataset>` (migración
`supabase/migrations/002_modelo_tramos.sql`). **Preparado, no probado** contra un proyecto real. Falta: escritura de
proyectos, autenticación/roles y políticas RLS.

## Punto de integración con el sistema de planos

Tu otro proyecto genera planos según normativa hondureña. **No se asumió nada sobre su interfaz.** Lo que hay es una
salida propuesta desde este lado:

- **Endpoint:** `GET /api/integracion/planos/{proyecto_id}`
- **Código:** `app/integrations/planos.py` (único archivo a adaptar)
- **Contenido del «paquete de diseño» v0.1-borrador:**

```text
contrato      nombre, versión
proyecto      id, nombre, carretera, km_ini, km_fin, tratamiento
carretera     código, nombre, clasificación, TPDA
tramos[]      tramo_id, km, longitud, superficie, ancho de calzada,
              eje (LineString EPSG:4326), condición, tratamiento, partidas (cantidad y unidad),
              drenaje (cruces de cauce, alcantarillas), terreno (pendiente, amenazas), alertas ambientales
normativas_de_referencia   ids de data/catalog/normativas.yaml
datos_de_maqueta           true/false
```

**Para cerrar la integración hace falta decidir** (anotado como decisión pendiente): qué entrada espera el generador
de planos (¿eje con elevaciones?, ¿secciones?, ¿CRS métrico?), si la comunicación es por archivo o por API, y si los
planos as-built regresan a este sistema para el requisito `as_built` de la puerta de cierre.

## Fases de construcción

| Fase | Contenido | Estado |
|---|---|---|
| 1. Núcleo | Red, tramos, condición por inspección visual, costos, priorización, inventario de datos | Hecho en maqueta |
| 2. Clima y ambiente | Riesgo por escenario, tamizaje, GEE, vulnerabilidad municipal | Hecho en maqueta |
| 3. Visión | Captura, etiquetado, entrenamiento, validación contra campo | Pipeline listo; **sin modelo** |
| 4. Ciclo y reportes | Puertas, seguimiento, paquete para planos, reportes PDF, multiusuario | Puertas y seguimiento hechos; reportes y usuarios pendientes |

## API (resumen)

| Ruta | Devuelve |
|---|---|
| `GET /api/meta` | Resumen, si es maqueta, escenarios, avisos |
| `GET /api/tramos` · `/api/tramos/{id}` | GeoJSON de tramos · detalle con desgloses |
| `GET /api/capas/{nombre}` | Capas de contexto |
| `GET/POST /api/priorizacion` | Ranking, presupuesto; POST permite probar otros pesos sin tocar `config/` |
| `GET /api/proyectos` · `POST …/puertas/{G}/aprobar` · `POST …/requisitos/{r}` | Ciclo del proyecto |
| `GET/POST /api/vulnerabilidad` | Índice municipal, sensibilidad, prioridad vial, vínculo con tramos |
| `GET /api/inventario` · `/api/normativas` · `/api/config` | Datos MAQUETA/REAL, normativas, trazabilidad |
| `GET /api/proyectos/{id}/evidencia` · `POST …/videos/validar` · `POST …/videos` · `POST …/videos/{vid}/fotogramas` · `GET …/videos/{vid}/fotogramas` · `GET …/fotogramas/{frame}.jpg` | **Evidencia en video**: registrar un video y su traza desde una carpeta de la PC (se copian a `data/local/`), extraer fotogramas cada X m y asignarlos a tramos. |
| `GET /api/clases-dano/{superficie}` · `GET /api/proyectos/{id}/marcas` · `PUT/DELETE …/fotogramas/{frame}/marca` | **Inspección asistida**: clases de daño con su definición, marcas por fotograma y las inspecciones (`video_asistido`) que generan por tramo; se suman a la condición de la red (la más reciente gana). |
| `GET /api/proyectos/{id}/terreno` | **Perfil del terreno** del proyecto (DEM): elevación, pendiente, tramos sobre los umbrales de `config/terreno.yaml`, con su fuente. Sin DEM lo dice. También va en el `dashboard` (clave `terreno`). |
| `POST /api/proyectos` · `POST /api/proyectos/validar` · `PUT /api/proyectos/{id}/ficha` · `GET /api/ubicar` · `GET /api/variables-proyecto` | **Ficha de generalidades**: alta de un punto de estudio, validación sin guardar, edición, ubicación de una coordenada (municipio, departamento, tramo y km más cercanos) y catálogo de variables declaradas, derivadas y medidas (`app/lifecycle/ficha.py`, `config/variables_proyecto.yaml`) |
| `GET /api/proyectos` · `GET /api/proyectos/{id}/dashboard` | Lista de proyectos (pantalla inicial) y el **dashboard de un punto de estudio**: los factores de un proyecto agregados (media ponderada por longitud) y enlazados en una cadena condición → tratamiento → costo → prioridad → ciclo, cada uno con su estado y fuente (`app/lifecycle/dashboard.py`) |
| `GET /api/criterios` · `POST /api/criterios/{bloque}/evaluar` | Criterios que varían según la fuente (balasto, conformación): se comparan lado a lado y una muestra se evalúa contra todas las fuentes, sin elegir ganadora (`config/criterios_normativos.yaml`, `app/norms/criterios.py`) |
| `GET /api/integracion/planos/{id}` | Paquete de diseño |

Documentación interactiva: `http://localhost:8000/docs`.
