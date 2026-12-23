# 20 · Arquitectura de adquisición de datos (propuesta para revisión)

> **Estado: PROPUESTA, nada de esto está construido.** Lo escribió Claude a partir de lo que hay hoy (14-dic-2026) para que la autora lo revise y decida
> antes de escribir código. Cierra el pendiente **T22** de `docs/09` («funciones para analizar otra área»). Lo que es **hecho y probado** hoy está en `docs/19`.
> Las decisiones de ingeniería que contiene son de la autora (sección 8): sin su respuesta se quedan como `supuesto`.
>
> **2.ª versión (14-dic-2026):** incorpora el prototipo «Datos Clima HN v0.2» (Earth Engine + API en Cloudflare, carpeta de Drive «API clima HN: prototipo v0.1»)
> como **una fuente más** de esta misma arquitectura, y no como un segundo sistema. Ver las secciones 5b, 5c y 6b y las decisiones D6 a D11.

## 1. El problema, con lo medido

- La prueba de Lepaterique se armó con **más de 30 scripts sueltos** (`bajar_osm`, `giga_escuelas`, `geonames_poblados`, `worldpop_2025`, `recortar_municipio`…), con cifras de ese municipio
  escritas dentro (código de la relación OSM, ventanas del DEM, punto focal). Viven **dentro de la carpeta de datos**, no en el repo: no están versionados ni tienen tests.
- Un segundo municipio obligaría a repetirlos a mano y cada repetición saldría un poco distinta. Ya pasó una vez: la primera versión de escuelas y poblados se recortó con un
  **rectángulo** y mezcló municipios vecinos (133 escuelas contra 67 reales); se corrigió con `corregir_municipio.py` y `recortar_municipio.py`.
- En la carpeta de datos se mezclaban cinco cosas: datasets que lee la app, crudo descargado, scripts, respaldos y postulaciones.
- Lo que **sí** existe y se reutiliza: `scripts/ingest.py` y `app/data/normalize.py` (normalizan y validan contra el catálogo `data/catalog/datasets.yaml` con el mapeo de
  `config/mapeo_columnas.yaml`), el `FUENTE.json` por dataset y la carpeta por municipio de `docs/19`.
- Existe un **segundo prototipo paralelo**, «Datos Clima HN v0.2» (`gee/exportar.py` 590 líneas, `gee/servicios.py` 526, un Worker en `api/`, fuera de este repo): calcula 6 capas
  de Earth Engine para los 298 municipios y una capa de servicios, y las **escribe directo en `api/public/data/`**: sin crudo, sin `FUENTE.json`, sin manifiesto, con límites de
  **geoBoundaries** y códigos armados con el nombre (`francisco-morazan.lepaterique`) en lugar del **COD-AB oficial** (`0809`) que ya usan Trocha y los centros de Educación. Es el mismo
  problema de fondo con otra cara: dos arquitecturas que se parecen y no se hablan. Su Earth Engine real **no se ha corrido todavía** (sin credenciales en la sesión que lo escribió).

## 2. Principios

1. **Cero cifras de un lugar en el código.** Todo lo propio de un municipio sale de su `municipio.yaml`.
2. **Recorte siempre por el polígono del municipio**, nunca por rectángulo (lección de las escuelas).
3. **Repetir da lo mismo (idempotente).** Si el crudo ya está y la fuente no cambió, no se vuelve a bajar.
4. **Cada dataset sale con su fuente:** `FUENTE.json` y una línea en el manifiesto con huella (sha256). Sin fuente se dice «sin fuente» (regla de `CLAUDE.md`).
5. **Lo público no se guarda como dato, se guarda como receta:** parámetros, versión y huella bastan para volver a bajarlo.
6. **Las decisiones de ingeniería van a YAML con `estado` y `fuente`, no a un script** (regla 5). Ejemplo: qué vías de OSM cuentan como no pavimentadas.
7. **Respeto a los servidores:** reintentos con pausa, límites de ritmo, nombre de cliente genérico (sin correos ni datos personales) y **sin esquivar bloqueos** (HDX bloquea robots: esas fuentes son manuales).
8. **Lo que no se puede bajar se registra, no se esconde:** una fuente manual valida el archivo que la autora deja y, si falta, lo marca `FALTANTE` como hoy.
9. **Nada sale a la API sin pasar por una puerta de publicación** (sección 6b): `publicable` explícito por dataset, falso por defecto. Publicar es un paso aparte de adquirir.
10. **El cómputo remoto se mide y se presupuesta** (sección 5b). Costo cero: ningún paso activa facturación ni un nivel que la pida; si algo la pide, se detiene.

## 3. Capas y carpetas

```
<DATOS_DIR>/
├── compartida/                 lo público a nivel país, se baja UNA vez para todos los municipios
│   ├── limites_admin_hn/       COD-AB (hoy 104 MB duplicados dentro del municipio)
│   ├── dem_copernicus/         teselas GLO-30
│   ├── worldpop_hn/            población en grilla
│   ├── clima_hn/               series e indicadores por municipio calculados con Earth Engine (sección 5b)
│   ├── servicios_hn/           salud, farmacias, escuelas, policía y bomberos unidos de varias fuentes
│   └── presupuesto_ee.json     EECU-horas medidas por capa y mes (sección 5b)
└── <municipio>/
    ├── municipio.yaml          identidad y parámetros del lugar (sección 4)
    ├── crudo/                  tal como lo entrega la fuente (caché; no se respalda: se puede volver a bajar)
    ├── real/                   NORMALIZADO: lo que lee la app, un dataset por carpeta, cada uno con FUENTE.json
    ├── campo/                  lo propio e insustituible: inspecciones, videos, evidencia (esto SÍ se respalda)
    ├── local/                  estado que escribe la app
    └── manifiesto.json         qué hay, de qué fuente, fecha, versión del adaptador y sha256
```

`real/`, `local/` y `municipio.yaml` ya existen (`docs/19`). Lo nuevo es `compartida/`, `crudo/`, `campo/` y el manifiesto. **Fuera de esta carpeta** van los respaldos y las postulaciones
(hoy `real/respaldos/` y `real/solicitudes/`), que no son datos de un municipio.
La carpeta que publica la API (`api/public/data/`) es **generada** por `scripts/publicar_api.py`: nunca se edita a mano ni es fuente de verdad (sección 6b).

## 4. `municipio.yaml`

Hoy solo pisa el origen de la red. Propuesta de campos (todo valor declara `estado` y `fuente`, como en `config/`):

```yaml
id: lepaterique                      # = MUNICIPIO; prefijo de los códigos de carretera (LEP-###)
nombre: "Lepaterique"
departamento: "Francisco Morazán"
codigo_cod_ab: "0809"                # clave para los límites oficiales (COD-AB, nivel 2)
osm_relacion: 13775092               # polígono alternativo si COD-AB no está
prefijo_codigos: "LEP"               # D2: prefijo de los códigos de carretera (LEP-###); se declara, no se deduce del nombre
red:
  origen: {nombre: "...", lon: -87.4699, lat: 14.0642}   # sigue siendo decision_usuaria
punto_focal: {tramo: "LEP-031-04000"}                    # opcional: para recortes del DEM y contexto
fuentes:                              # qué adaptadores corren y con qué parámetros
  osm_red: {tolerancia_vias_sin_superficie_m: 30}   # ver decisión D1 (hoy vive en un script)
  copernicus_dem: {ventana_km: 10}
```

El polígono del municipio se **deriva** (COD-AB primero, OSM como respaldo) y se guarda en `crudo/`; el cuadro envolvente se calcula de él, no se escribe a mano.

## 5. Contrato de un adaptador (una fuente = un módulo en `app/adquisicion/`)

```python
class Fuente:
    id: str                 # "osm_red", "giga_escuelas", ...
    destino: str            # dataset interno del catálogo al que alimenta
    alcance: str            # "pais" | "municipio"
    modo: str               # "auto" | "manual"
    def descargar(self, m: Municipio, crudo: Path) -> list[Path]: ...        # sin recortar, tal cual
    def normalizar(self, m: Municipio, crudo: Path) -> GeoDataFrame | DataFrame: ...   # recorta por polígono; usa app.data.normalize
    def validar(self, datos) -> list[str]: ...                               # contra el esquema del catálogo; errores exactos
    def fuente(self) -> dict: ...                                            # lo que va al FUENTE.json (fuente, institución, url, licencia, fecha, notas)
```

Para las fuentes **manuales** `descargar` no existe: solo `normalizar` y `validar` sobre el archivo que la autora dejó en `crudo/`, con el mensaje de dónde conseguirlo.
Un adaptador **no** decide criterios de ingeniería: los lee del `municipio.yaml` o de `config/`.

## 5b. Earth Engine como fuente de cómputo remoto

Earth Engine entra como **una fuente más** (`ee_clima`), con el mismo contrato de la sección 5. Se diferencia de una descarga en cuatro cosas, y el contrato las absorbe
en vez de abrir una segunda arquitectura:

1. **`descargar` lanza un cálculo remoto, no baja un archivo** (`reduceRegions` por lotes sobre las unidades) y su costo es cuota. Por eso el adaptador lleva un **presupuesto**: la EECU-hora
   medida de cada corrida se anota en `compartida/presupuesto_ee.json` (por capa y mes) y el adaptador **se niega a correr** si lo estimado con medidas anteriores supera lo que queda del mes.
   Sin medidas, la primera corrida de cada capa es obligatoriamente `--limite 5` (5 municipios). `--dry-run` dice qué correría, pero **no puede estimar el costo hasta tener medidas**.
2. **Las unidades son un parámetro:** `municipios` (298, tomados de `compartida/`) para la API, o `tramos` (de un municipio) para `estadisticas_tramo`. Es el mismo adaptador y las mismas capas;
   `scripts/gee_tramo_stats.py` (retirado el 16-dic-2026) habría sido ese segundo modo; si se retoma pendiente o bosque por tramo, nace como `unidades: tramos` de este adaptador, **no** para la lluvia (que es del entorno).
3. **Es incremental:** lluvia, temperatura y NDVI son series mensuales. Cada corrida añade solo los períodos nuevos a `crudo/` (clave: capa + versión del dataset + período + huella de las unidades)
   en vez de recalcular desde 2015.
4. **Depende de otra fuente** (`requiere: [cod_ab_limites]`): las unidades salen del COD-AB oficial (D6), no de geoBoundaries.

**Las capas se declaran en `config/fuentes_ee.yaml`, no en el código:** `id_ee`, banda, escala nativa, reductor, periodicidad, licencia, atribución, restricciones y, como en todo `config/`, `estado` y
`fuente` por capa. Las 14 capas del diseño entran ahí; el prototipo calcula 6 (lluvia CHIRPS v3, temperatura ERA5-Land, NDVI MODIS, bosque Hansen, terreno Copernicus DEM y embeddings AlphaEarth).
Todo ID, banda y licencia se confirma contra el catálogo oficial antes de usarse; los del prototipo no los verificó esta revisión.

**Credenciales:** el ID del proyecto de Cloud va en `.env` (`EE_PROYECTO`) y las credenciales del usuario quedan en su PC. La cuenta de servicio solo se crea cuando se automatice, y su llave vive
**fuera** del repo y de `TrochaHN_Datos`. Nunca facturación. La app **nunca** llama a Earth Engine en vivo (regla vigente).

**Lo verificado el 14-dic-2026 en la documentación oficial de Google** ([niveles no comerciales](https://developers.google.com/earth-engine/guides/noncommercial_tiers)):
Community (por defecto) da **150 EECU-horas al mes** sin requisitos; Contributor da 1.000 pero **exige una cuenta de facturación activa** (aunque no cobre el uso no comercial), así que **queda descartado
por la regla de costo cero**; Partner llega a 100.000 y se solicita aparte (cambio climático, adaptación o naturaleza). La cuota es **por proyecto**, se reinicia el día 1 de cada mes y **no se acumula**.
Los límites son **blandos**: al pasarse se sigue en «modo restringido» (más lento), no se cobra. Google avisa que el despliegue de estos límites es gradual.

## 5c. Campos nuevos de `FUENTE.json` y del manifiesto

Además de los actuales (`fuente`, `institucion`, `fecha_descarga`, `anio_dato`, `url`, `licencia`, `notas`):

| Campo | Valores | Para qué |
|---|---|---|
| `uso` | `libre` · `no_comercial` | Marca lo que **no** se podría reutilizar si algún día se cobra un servicio (los datos de Earth Engine van `no_comercial`) |
| `redistribucion` | `permitida` · `con_atribucion` · `ODbL_compartir_igual` · `no` | Lo lee la puerta de publicación (6b) |
| `licencia_salida` | `CC BY 4.0`, `ODbL 1.0`… | La licencia con que saldrán **nuestros** derivados |
| `atribucion` | texto exacto | Va en cada respuesta de la API; no se escribe a mano |
| `publicable` | `true` · `false` (por defecto `false`) | La decide la autora, no el adaptador |
| `computo` | EECU-h, `id_ee`, versión del dataset | Solo fuentes de cómputo remoto |

## 6. Comando y flujo

```
python scripts/adquirir.py lepaterique                 # corre lo que falte
python scripts/adquirir.py lepaterique --solo osm_red  # repite una fuente
python scripts/adquirir.py lepaterique --dry-run       # dice qué haría, sin bajar nada
python scripts/adquirir.py --nuevo 13775092            # crea municipio.yaml de otro lugar desde su relación OSM (la autora lo revisa)
python scripts/adquirir.py lepaterique --informe       # qué hay y qué falta, con la fuente de cada cosa (igual que la pestaña Datos)
```

Flujo por fuente: polígono del municipio → `descargar` (si no hay caché vigente) → `normalizar` → `validar` → escribir en `real/<dataset>/` + `FUENTE.json` + línea del manifiesto.
Si `validar` falla, **no se escribe nada** y se muestra el error exacto (igual que `ingest.py --solo-validar`).

## 6b. Publicación hacia la API (Cloudflare)

Un Worker de Cloudflare **no puede leer tu disco**: solo sirve lo que se publica con `wrangler deploy`. Por eso «la API lee `real/` y `compartida/`» se implementa como un paso explícito y de un solo sentido:

```
compartida/  (+ real/ solo lo habilitado)  →  puerta de publicación  →  api/public/data/ (generado)  →  wrangler deploy  →  Worker /v1
                                                scripts/publicar_api.py                                 (solo con tu OK)
```

**La puerta (`publicar_api.py`):**
1. Entra solo lo que tenga `publicable: true` en el manifiesto. Por defecto es `false`.
2. Arma el aviso de licencia y atribución de cada respuesta desde el `FUENTE.json` (no se escribe a mano) y verifica `redistribucion`.
3. **Falla** si un mismo archivo mezcla licencias incompatibles (por ejemplo ODbL con compartir igual y CC BY).
4. **Nunca** publica `campo/`, `local/`, INFORM, datos de hogares o personas (regla 3) ni nada con `redistribucion: no`.
5. Escribe un `publicado.json` (qué salió, cuándo, con qué huellas). Ese archivo es el único registro de lo que es público.

**Qué leería el Worker en la primera versión:** de `compartida/`, `clima_hn` y `servicios_hn` (nivel país, públicos por naturaleza). De `real/`, **nada al inicio**: es de un municipio y mezcla lo público con lo
que no (la red vial de OSM es ODbL con compartir igual, INFORM no se redistribuye, `proyectos` es de trabajo). Se habilita dataset por dataset cuando lo marques `publicable`.
**Esto cambia lo que pediste («que lea `real/` y `compartida/`»): propongo que lea `compartida/` completo y `real/` solo por lista blanca.**

**Se conserva** el diseño de la API del prototipo (rutas `/v1/capas`, `/v1/unidades`, `/v1/unidades/{codigo}/indicadores`, `/v1/indicadores/{capa}`, `/v1/servicios…`, CSV, GeoJSON, sin llave, con
fuente y licencia en cada respuesta, Worker con archivos estáticos, sin base de datos). Cambia de dónde salen los datos y que el código de la unidad es el COD-AB (D6).

**Límites del plan gratuito de Cloudflare:** según el README del prototipo, 100.000 solicitudes diarias a `/v1`, 10 ms de CPU por solicitud y hasta 20.000 archivos de 25 MiB, con `/data` estático
sin límite. **Esta revisión no los verificó.** El propio README avisa que `/v1/servicios/cercanos` puede pasar los 10 ms en municipios grandes.

## 7. De los scripts de hoy a adaptadores

| Script de la prueba | Qué hacía | Adaptador propuesto | Alcance / modo |
|---|---|---|---|
| `bajar_osm`, `incorporar_vias_sin_superficie` | Red y cauces de Overpass; vías sin superficie que tocan la red | `osm_red`, `osm_cauces` | municipio / auto |
| `cod_ab`, `cargar_limites` | Límites oficiales COD-AB | `cod_ab_limites` | país / **manual** (HDX bloquea robots) |
| `giga_escuelas`, `recortar_municipio`, `corregir_municipio` | Escuelas Giga recortadas por polígono | `giga_escuelas` | país → recorte por municipio / auto vía HDX o manual |
| `geonames_poblados`, `geonames_clases` | Poblados y otras clases de GeoNames | `geonames` | país → municipio / auto |
| `worldpop_2025`, `poblacion_localidades`, `cargar_poblacion` | Población estimada por localidad y municipio | `worldpop` | país / auto |
| `bajar_dem` | Ventana del DEM Copernicus GLO-30 (AWS) | `copernicus_dem` | país (teselas) → ventana / auto |
| `recolectar_extra` | WorldCover, salud cercana, obras | `worldcover` y los que se confirmen | municipio / auto |
| `se_centros` | Centros educativos de la base oficial de Educación | `educacion_centros` | municipio / manual (sin coordenadas) |
| ~~`scripts/open_meteo_lluvia.py`~~ (retirado el 16-dic-2026; lo reemplaza el adaptador) | Lluvia por vía | `open_meteo_lluvia` | municipio / auto |
| `gee/exportar.py` (prototipo «Datos Clima HN», fuera del repo) | 6 capas de Earth Engine por municipio, escritas directo a la API | `ee_clima` (5b) | país / auto, con presupuesto |
| `gee/servicios.py` (ídem) | Servicios de SIPLIE (oficial), OSM y Overture unidos a 100 m con nivel de confianza | `servicios_hn` | país / auto (SIPLIE por HDX: manual si lo bloquea) |
| ~~`scripts/gee_tramo_stats.py`~~ (retirado el 16-dic-2026; nunca corrió con credenciales) | Pendiente, bosque, agua y NDVI por tramo con Earth Engine (la lluvia ya no va por tramo) | `ee_clima` con `unidades: tramos` (futuro) | municipio / auto, con presupuesto |
| `importar_inform_honduras.py` (ya en el repo) | Matriz INFORM | `inform` | país / **manual** (no se redistribuye) |

No son adaptadores: `hand_lep031`, `contexto_lep031`, `protegida_y_rio` (**análisis**, van a `app/terrain/` o `scripts/` con parámetros), `catalogo_fuentes*` (**catálogo**, ya está en
`data/catalog/datasets.yaml`), y `parche_fuentes`, `ocultar_ficticios`, `cierre_docs`, `anotar_hallazgos`, `ts_base`, `tests_supabase` (**remiendos de un solo uso**, ya absorbidos o sin vigencia).
Los scripts viejos **no se borran**: se archivan en tu carpeta de datos como registro de procedencia de la prueba. En el repo no entran.

## 8. Decisiones que son de la autora

> **Respondidas el 15-dic-2026:** D1 (en `municipio.yaml → fuentes.osm_red`, ya creado para Lepaterique con estado `decision_usuaria`), D2 (se mantiene el prefijo `LEP`; ahora es el campo `prefijo_codigos`),
> D3 («me parece bien esa compartida»: COD-AB, DEM, WorldPop y GeoNames del país, más `clima_hn` y `servicios_hn`; **la matriz INFORM no entra en `compartida/`** porque no se redistribuye: queda en el municipio o aparte, hasta que ella diga otra cosa),
> D4 («campo deben ser lo que recolectamos»: inspecciones, videos, fotogramas, evidencia y el paquete QField; se respalda siempre) y D6–D8 (14-dic). **Siguen abiertas:** D5 (Tatumbla es solo un candidato) y D9–D11.
> D2 deja pendiente que la numeración sea estable al volver a descargar (`mapa_ids_osm.csv`): se resuelve en la fase 2, al portar `osm_red`.

- **D1. Dónde vive el criterio de qué vías de OSM cuentan como camino no pavimentado.** El criterio **ya lo decidió la autora (2-dic-2026)**: entran las vías con superficie declarada o
  `highway=track` (34 vías, ~132 km); las 198 sin superficie (~121 km) quedaron fuera salvo las que quedan a **≤ 30 m** de la red cargada, que se incorporaron como `no_pavimentada`
  **asumida** (84 vías; la red quedó en 118) con `superficie_origen` en cada una y los códigos existentes sin cambiar. Hoy ese criterio solo vive dentro de
  `incorporar_vias_sin_superficie.py`. Lo que falta decidir es **dónde**: propongo `municipio.yaml → fuentes.osm_red` (tolerancia 30 m, qué `highway` entran, jerarquía por tipo de vía), cada
  valor con su `estado` y `fuente`. ¿De acuerdo, o prefieres que sea común a todos los municipios en `config/`?
- **D2. Códigos de carretera (`LEP-###`).** No vienen de OSM; los asigna el proyecto y `mapa_ids_osm.csv` guarda la correspondencia. Propuesta: prefijo = `id` del municipio y numeración
  estable para que re-descargar no cambie los códigos. ¿Quieres otro esquema?
- **D3. Qué es «compartida».** Propuesta: COD-AB, DEM, WorldPop y GeoNames de todo el país, más `clima_hn` y `servicios_hn` (lo que alimenta la API). ¿La matriz INFORM (298 municipios) también? Es nacional pero **no se redistribuye**.
- **D4. Qué va a `campo/` y se respalda siempre** (inspecciones, videos, fotogramas, evidencia, el paquete QField) frente a lo que se puede volver a bajar.
- **D5. Segundo municipio de prueba:** cuál, y de qué tamaño. Es la única validación real de esta arquitectura. **POSPUESTA por la autora (15-dic-2026): por ahora solo Lepaterique, no se agrega otro municipio.** Tatumbla sigue siendo solo un candidato; la fase 6 queda en pausa y, mientras tanto, la arquitectura sigue sin validarse con un segundo municipio.
- **D6. Unidad y código de la API.** Propongo el **COD-AB oficial como unidad canónica** y su código (`0809` para Lepaterique, verificado en tu `limites_admin/FUENTE.json`) como `codigo` de la API; el nombre legible
  solo como alias. Razones: (a) geoBoundaries y COD-AB dibujan polígonos distintos, así que la misma lluvia daría cifras distintas en la API y en Trocha; (b) los códigos del prototipo se arman con el nombre y se
  desambiguan con un contador (`-2`) que depende del orden, o sea, no son estables. Costo: el COD-AB tiene que llegar a Earth Engine (como asset o simplificado en la consulta): **VERIFICAR** cuota de assets y tamaño.
  El COD-AB es CC BY-IGO y su dato es de 2016. ¿De acuerdo, o prefieres geoBoundaries porque ya está en el catálogo de Earth Engine?
- **D7. Una arquitectura, pero cuentas separadas.** El código va en un solo sistema; el **proyecto de Google Cloud de Earth Engine y la etiqueta `uso: no_comercial`** quedan separados. Así, si en 2028 Trocha cobra
  servicios a alcaldías (uso comercial), lo calculado con Earth Engine se puede filtrar o reemplazar sin rehacer nada. Es lo que el diseño de la API pide con «proyecto aparte», sin duplicar el sistema.
- **D8. Antes del lanzamiento público de la API.** Los términos de Earth Engine **no resuelven** si un proyecto no comercial puede servir resultados derivados por una API pública (las páginas vigentes permiten
  compartir resultados; los términos antiguos de Explorer prohíben ponerlos a disposición de terceros y las descargas masivas; los de la API prohíben vender o licenciar por dinero; un individuo no puede recibir pago
  por apps o datos hechos con Earth Engine). Propongo: construir y probar **solo en local** y escribir al equipo de Earth Engine antes de publicar. La postulación al nivel Partner es buena ocasión.
- **D12. Por ahora ningún dato es público (decidida 15-dic-2026).** La API se construye y se prueba **solo en local**; no se publica ningún dato ni se hace `wrangler deploy`. Hoy todos los `FUENTE.json` tienen `publicable: false` (COD-AB, red vial, cauces, escuelas, localidades, comunidades, lluvia, DEM, otros lugares y proyectos). Consecuencia para la fase 5: la puerta de publicación se construye **cerrada por defecto** (lista blanca vacía, `publicado.json` vacío) y una prueba debe garantizar que, con todo en `false`, no sale ni un archivo. Marcar un dataset como `publicable` será una decisión posterior, dataset por dataset, y solo suya.

- **D9. Dónde vive el código de la API.** Propongo `api/` dentro de `trocha-hn` (Apache 2.0, igual que el resto) y la carpeta generada `api/public/data/` en `.gitignore`. La alternativa es un repo aparte; no veo razón técnica,
  y D7 ya cubre la razón legal.
- **D10. Servicios para Trocha.** `servicios_hn` puede llenar `centros_salud`, `escuelas` y `puntos_interes` de un municipio (hoy `centros_salud` está `FALTANTE` en Lepaterique y no hay lista oficial abierta). Cada punto trae confianza
  `alta`/`media`/`baja`. Propongo importar a Trocha solo `alta` y `media`, y dejar `baja` fuera o marcada «sin verificar». Para escuelas habría tres fuentes oficiales o casi (SIPLIE, Giga, OSM): ¿cuál manda? Es decisión tuya.
- **D11. Licencias de salida.** Datos derivados bajo CC BY 4.0 con la atribución de cada fuente; la capa de servicios bajo **ODbL 1.0** (contiene OSM); Global Flood Database fuera (CC BY-NC). Son los valores por defecto del
  prototipo: no los di por buenos, te los dejo para que los confirmes junto con las licencias del repo.

## 9. Plan por fases (cada una con su cierre)

1. **Estructura.** `compartida/`, `crudo/`, `campo/`, manifiesto y `municipio.yaml` ampliado, con los campos nuevos de `FUENTE.json` (5c), con tests. *Cierre:* la app arranca igual sobre Lepaterique y los tests pasan.
   **HECHA Y PROBADA (15-dic-2026), pendiente de su visto bueno:** `app/config.py` (rutas `compartida_dir`, `crudo_dir`, `campo_dir`, `manifiesto_path`; la identidad de `municipio.yaml` ya no se mezcla con `general.yaml`),
   `app/data/fuente.py` (valida `FUENTE.json` y los campos 5c; `publicable` es falso salvo `true` explícito), `app/data/municipio.py` (valida identidad; todo parámetro por fuente exige `estado` y `fuente`),
   `app/data/manifiesto.py` y `scripts/manifiesto.py` (`--crear-carpetas`, informe, `--escribir`, `--verificar`), `tests/test_estructura_datos.py` (39 casos). Suite completa: 638 pruebas. Sobre la carpeta real de Lepaterique:
   412 tramos y 178,4 km, igual que antes. **No se movió ningún archivo de datos.** Hallazgo: el dataset `proyectos` no tiene `FUENTE.json` (es estado de trabajo; el informe lo marca «SIN FUENTE»).
   **Límite:** al actualizar el manifiesto, una edición del mismo tamaño que conserve la fecha de modificación no se nota; `--verificar` recalcula todo y sí la detecta.
2. **Contrato + dos fuentes** (`osm_red` y `cod_ab_limites`), con tests **sin red** (respuestas guardadas en `tests/`). *Cierre:* `adquirir.py lepaterique --solo osm_red` reproduce la red actual (412 tramos).
   **HECHA Y PROBADA (15-dic-2026), pendiente de su visto bueno:** `app/adquisicion/` (`base.py` contrato y contexto del municipio, `ejecutar.py` flujo, `registro.py`, `overpass.py`, `fuentes/osm_red.py`,
   `fuentes/cod_ab_limites.py`) y `scripts/adquirir.py` (`--listar`, `--dry-run`, `--solo`, `--refrescar`). 30 pruebas nuevas sin red; suite completa 671.
   - **Cierre cumplido:** `adquirir.py --solo osm_red` reproduce la red actual **idéntica** (118 vías, 178,4 km, mismos códigos, atributos y geometría; 412 tramos; los tramos de P-006 y P-007 siguen). Se hizo la corrida real,
     con respaldo previo en `_administrativo/lepaterique/red_vial_antes_de_adquirir_2026-12-15/`. Las notas que ella escribió en `FUENTE.json` pasaron a `notas_previas`, completas.
   - **Descarga real comprobada:** una descarga de Overpass hecha el 15-dic-2026 devolvió las mismas 2 + 230 vías que el crudo del 1-dic (a una carpeta temporal, no a sus datos).
   - **`cod_ab_limites`** (manual: HDX bloquea robots): lee el ZIP, valida los 298 municipios y su salida es idéntica a `real/limites_admin`. Escribe en `compartida/limites_admin_hn/` (D3). **La app todavía lee `real/limites_admin`**:
     que el backend lea de `compartida/` y se retire el duplicado de 104 MB queda para la fase 4. No se ejecutó la escritura real de esta fuente.
   - **Criterios escondidos que aparecieron al portar** (ahora en `municipio.yaml → fuentes.osm_red`, cada uno con `estado` y `fuente`): `concrete` = pavimentada y `unpaved`/`gravel`/`fine_gravel` = no pavimentada (no estaba escrito en ningún script);
     el orden de los códigos (pistas, con superficie declarada, asumidas; por id de OSM); que las vías asumidas **no** sirven de ancla para otras (una sola pasada); y que se incluyen las **vías completas que tocan el municipio**,
     no cortadas por el polígono (algunos tramos caen en municipios vecinos). Un valor de `surface` fuera de la tabla **no se adivina**: la vía queda fuera y se avisa.
   - **D2 resuelta con un registro:** `registro_carreteras.csv` (junto a `municipio.yaml`) guarda qué vía de OSM tiene cada `LEP-###`; volver a descargar no renumera, una vía nueva recibe el siguiente número, y si ya hay red pero no registro el
     adaptador **se niega a escribir** para no romper proyectos. Es la copia de `mapa_ids_osm.csv`; **no se puede regenerar de la descarga: se respalda** (como `campo/`).
   - **Límites:** la tabla de `surface` solo tiene los 4 valores vistos en Lepaterique (otro municipio los hará aparecer como «sin clasificar» y habrá que decidirlos); `highway_consultadas` es un supuesto heredado de la prueba;
     no se ha probado con un segundo municipio (fase 6); la orientación de las vías depende de la cabecera de `general.yaml`/`municipio.yaml` (`red.origen`).
3. **Earth Engine (`ee_clima`) en local.** Contrato, `config/fuentes_ee.yaml`, presupuesto y modo demo; corrida real solo con tu proyecto de Cloud registrado, empezando por `--limite 5` y **midiendo EECU-h por capa**.
   *Cierre:* medidas guardadas en `presupuesto_ee.json`, 298 municipios con valores razonables para Lepaterique (lluvia anual de cientos a pocos miles de mm, temperatura de 15 a 25 °C, NDVI de 0,3 a 0,9) y una estimación mensual real contra los 150 EECU-h.
4. **`servicios_hn` y el resto de las fuentes, más `--informe`.** *Cierre:* una carpeta vacía de Lepaterique se reconstruye con un comando, salvo lo manual; 5 puntos de servicios revisados contra un mapa.
   **EN CURSO (15-dic-2026):** hechos y probados `--informe` (`scripts/adquirir.py --informe`: por fuente, crudo/salida/fecha/origen/publicable, y los datasets de `real/` que aún no tienen adaptador) y la lectura desde `compartida/`:
   el backend busca primero en `real/<id>/` del municipio y, si no está y el dataset es de alcance país, en `compartida/` (hoy solo `limites_admin` → `limites_admin_hn/`). Se escribió `cod_ab_limites` de verdad en
   `compartida/limites_admin_hn/` (298 municipios, idéntico al anterior) y el duplicado de 104 MB se apartó (no se borró) a `_administrativo/lepaterique/limites_admin_duplicado_2026-12-15/`; la app sigue en 412 tramos.
   **`osm_cauces` y `giga_escuelas` (15-dic-2026, hechos y probados):** cada uno dio IDÉNTICO frente a lo cargado a mano (17 cauces y 94,3 km; 67 escuelas en 61 ubicaciones, 53 primaria, 11 preprimaria, 3 secundaria) y se escribieron de verdad con respaldo previo en `_administrativo/lepaterique/escuelas_cauces_antes_de_adquirir_2026-12-15/`. La app sigue en 412 tramos. Criterios que estaban escondidos en los scripts viejos y ahora viven en `municipio.yaml` (todos `supuesto`): los `waterway` que entran (river, stream), el `orden` por tipo (1 río, 2 quebrada; NO es orden de Strahler) y la tabla de `education_level` → `nivel`. Un nivel que no esté en la tabla (p. ej. «Pre-primary and Primary», «Unknown») no se adivina: queda vacío y se avisa. **Giga se recorta siempre por el polígono COD-AB del municipio** (`compartida/limites_admin_hn`), nunca por un rectángulo; el CSV nacional (15.492 escuelas) se baja una vez a `compartida/_crudo/giga_escuelas/`. Comprobado: con el polígono de OSM o con el de COD-AB salen las mismas 67 escuelas (los polígonos difieren en 7,8 km², unos 3,5 km² de cada lado). Nuevo `app/adquisicion/http.py`: cliente genérico; si el servidor responde 401, 403 o 451 se detiene al primer intento y pide la descarga a mano (no se esquiva). `comparar` ahora admite datasets sin identificador (fila por fila, en orden).
   **`geonames_worldpop` (→ `localidades`) y `comunidades_worldpop` (→ `comunidades`) (15-dic-2026, hechos y probados):** 74 localidades de GeoNames dentro del polígono COD-AB, de las cuales 50 con población estimada de WorldPop. Los criterios que estaban en los scripts viejos ahora viven en `municipio.yaml` (todos `supuesto`): clase de GeoNames (P), radio de asignación (1500 m), población mínima (1) y el texto de la fuente de la población. `comunidades_worldpop` es la primera fuente `derivada`: no descarga nada, se calcula de `real/localidades/` y solo incluye las localidades con población; `--refrescar` no la descarga. **Un cambio frente a lo cargado a mano:** con el polígono COD-AB el total estimado es 27.647 personas (con el de OSM eran 27.613, el mismo número de la prueba) y cambian 2 localidades de borde (`Las Gradas` 487→492, `La Mutuosa` 1031→1027); la población total de comunidades pasó de 13.825 a 13.826. Está respaldado en `_administrativo/lepaterique/localidades_comunidades_antes_de_adquirir_2026-12-15/`. **WorldPop cortó la conexión** (`ConnectionResetError`, 3 intentos con pausa) al intentar bajar el ráster; no fue un 401/403/451 y no se esquivó. Se usó la copia bajada a mano el 1-dic-2026 de la misma URL (sha256 `904089a3…`), declarada en `descarga.json` y en el `FUENTE.json` (`fecha_worldpop`). Para repetir la descarga: `--solo geonames_worldpop --refrescar`. `comparar` ahora trata el mismo número igual aunque se guarde como 12, 12.0 o entero con vacío, y distingue vacío de 0.
   **`open_meteo_lluvia` (→ `estadisticas_tramo`), `copernicus_dem` (→ `dem`) y `overture_places` (→ `otros_lugares`) (15-dic-2026, hechos y probados):** un ensayo de las 9 fuentes juntas da IDÉNTICO frente a lo escrito, y la app sigue en 412 tramos. El runner ganó dos ganchos (`comparar_con`, `escribir_salida`) para salidas que no son GeoJSON: un CSV y un ráster. Respaldos en `_administrativo/lepaterique/{dem_estadisticas,otros_lugares}_antes_de_adquirir_2026-12-15/`.
   - **Lluvia:** 4 consultas (una por celda ERA5 de ~25 km) con pausa de 1 s; 412 tramos, 30 años completos por celda, idéntico al CSV de la prueba. Los tramos salen de `real/red_vial` con la segmentación de la app; si la red crece a otra celda el adaptador lo detecta y pide `--refrescar` en vez de inventar. Uso gratuito solo no comercial (`uso: no_comercial`).
   - **DEM: la ventana pasó del punto focal al municipio** (1023×1122 px, ~31 m, 528–2249 m; cruza dos teselas N13/N14 y se unen sin huecos). Salida `real/dem/dem.tif`; el archivo anterior `dem_lepaterique.tif` se retiró de `real/dem/` tras comprobar que su respaldo es idéntico. **Dos cambios que afectan resultados:** (1) con el DEM viejo el perfil de P-007 tenía **20,2 % de puntos sin elevación** (la ventana de 10 km no cubría toda LEP-029); ahora 0 %. (2) el DEM viejo tenía los mismos datos (100 % de píxeles idénticos con un corte entero) pero su georreferencia estaba corrida unos 5 m en x y 15 m en y por recortar con una ventana fraccionaria; el nuevo usa la rejilla verdadera de Copernicus. Por eso cambian un poco los perfiles de P-006 (pendiente máxima 32,0 % → 26,4 %, tramos sobre el umbral 13 → 12) y de P-007 (elevación final 1520,3 → 1533,0 m): es una corrección, no un cambio de dato. Lo que lea el DEM entero (`hidrologia.py`, `hand_lep031.py`) ahora trabaja sobre ~5 veces más píxeles.
   - **Overture:** los mismos 11 lugares. La lista de categorías omitidas (geographic_entities, historic_site, river, water_utility_provider, mountain) está **reconstruida** del resultado de la prueba porque el script original no se conservó: es un supuesto. **La descarga en vivo NO está probada**: necesita `pyarrow` (no está en `requirements.txt`) y no se instaló; el crudo actual es una copia declarada de la descarga del 1-dic. Sin pyarrow el adaptador se detiene y lo dice.
   **Cierre de la fase 4 (parcial):** todos los datasets de Lepaterique cargados a mano tienen ya adaptador, salvo `proyectos` (se gestiona a mano y no tendrá). **Prueba de reconstrucción (15-dic-2026, hecha):** carpeta de datos nueva con SOLO lo que no se puede bajar (`municipio.yaml`, `registro_carreteras.csv`, el ZIP de COD-AB y el crudo declarado de Overture) y un solo comando, `python scripts/adquirir.py` (con `DATOS_DIR` apuntando a ella). En 7 min bajó y escribió **7 de las 9 fuentes**: COD-AB, red vial, cauces, escuelas, lluvia, DEM y Overture. Las otras 2 (`geonames_worldpop` y su derivada `comunidades_worldpop`) fallaron porque **el servidor de WorldPop corta la conexión** (`ConnectionResetError`; una petición `HEAD` a la raíz de `data.worldpop.org` también), no por el adaptador; se completaron con el ráster manual declarado, que es el camino previsto para una fuente que no responde. Resultado: los 8 datasets más los límites quedaron **IDÉNTICOS** a producción (mismas filas, atributos, geometría y píxeles del DEM), el registro de códigos quedó intacto, el manifiesto no tiene problemas (solo falta `proyectos`, que se gestiona a mano) y la app sobre la carpeta reconstruida da 412 tramos, 178,4 km y lluvia en los 412. La carpeta de producción no se modificó. **Lo que no se reconstruye solo:** `municipio.yaml` (la receta), `registro_carreteras.csv` (hay que respaldarlo), el ZIP de COD-AB, el ráster de WorldPop mientras su servidor no responda, y Overture hasta probar su descarga en vivo.
   **`gem15_dem` (→ `dem_gem15`) (17-dic-2026, hecho y probado, EXPERIMENTAL):** DTM (terreno) de GEM-15 v1.1 de Google, 15 m, UTM 16N, de COG públicos sin cuenta. Escribe en `real/dem_gem15/dem_dtm.tif`, la app lo lee según `config/terreno.yaml → dem.preferencia` (supuesto): `[gem15_dtm, dem]` usa el DTM si existe y, si no, `real/dem/` (GLO-30); nunca se mezclan los dos en un perfil. Quitar `gem15_dtm` de la lista devuelve la app a GLO-30. Las celdas que cubren el municipio (`wm88s14`, `wm88s13`) se declaran en `municipio.yaml → fuentes.gem15_dem` (supuesto; no se deduce el esquema de nombres); donde dos celdas traen dato se promedian y donde ninguna, queda sin dato. Si el municipio queda por debajo de `cobertura_minima_pct` (95 %, supuesto) no se escribe nada. Lepaterique: 99,97 % del municipio con dato; el resultado es idéntico (diferencia máx. 0,0 m) al mosaico armado a mano el 16-dic. Motivo: la validación contra ICESat-2 ATL08 (sesgo +0,4 m, MAE 2,3 m, contra +3,9 m y 5,4 m de GLO-30) y el análisis de discrepancia de pendiente por ruta; la pendiente casi no cambia (mediana 1,0 pp por tramo) y la altura sí. Licencia (CC BY 4.0 según el manifiesto de descarga) y datum (EGM2008, comprobado por la validación) quedan en VERIFICAR; `publicable: false`. **Paso 1 hecho (17-dic-2026):** `buscar_dem` aplica esa preferencia, así que perfil, secciones, relieve y la ficha usan el DTM; la API y la pantalla dicen «experimental» y su fuente (`info_dem` lee el `FUENTE.json`). Falta, a decisión de la autora: un campo de discrepancia de pendiente por tramo (DTM contra GLO-30) y la hidrología (`hidrologia.py` lee su propio GeoTIFF en grados y sigue con GLO-30). 741 pruebas de back y 194 de front.
   **Falta de la fase 4:** `servicios_hn` (de la API de clima; espera el proyecto de Google Cloud de la autora) y la descarga en vivo de Overture (`pyarrow`). 717 pruebas.
5. **Puerta de publicación y API local.** `publicar_api.py` con su lista blanca y las pruebas del Worker del prototipo (30). *Cierre:* `wrangler dev` sirve los datos publicables y **ni un dato de `real/` privado**. **No hay `wrangler deploy`** sin tu OK y sin cerrar D8.
   **EN CURSO (15-dic-2026), con D12 (ningún dato público por ahora):** **hecha y probada la puerta** (`app/publicacion/puerta.py`, `scripts/publicar_api.py`, `config/publicacion.yaml`, 18 pruebas). Cerrada por defecto: un dataset sale solo con DOS llaves de la autora (estar en `habilitados` Y que su `FUENTE.json` diga `publicable: true`), con `FUENTE.json` válido, `redistribucion` distinta de «no» y sin ser un dataset de trabajo (`proyectos`, INFORM, hogares, personas). Una prueba exige que la lista del repositorio esté vacía. Hoy pasan **0 de 9**. Escribe `api/public/data/` (en `.gitignore`) solo con lo que pasa, copia únicamente el archivo de salida (nunca el resto de la carpeta), arma licencia y atribución desde el `FUENTE.json` y deja `publicado.json` como único registro (sin nombrar lo rechazado). No borra una carpeta que no generó ni sigue rutas que salgan de ella. No despliega nada.
   **Límite conocido:** cuando un adaptador reescribe un `FUENTE.json` lo deja con `publicable: false`; por eso la lista blanca vive aparte, pero el día que se publique algo habrá que decidir si el refresco conserva el `true` o lo vuelve a pedir.
   **El clima es del entorno, no del tramo (decisión de la autora, 15-dic-2026):** el entorno es la vía (`carretera_id`) y sus secciones de 500 m heredan su valor. `open_meteo_lluvia` calcula la lluvia una vez por vía (media ponderada por longitud de las celdas ERA5 que cruza; parámetro `agregacion_en_la_via`, `supuesto`) y el CSV trae `entorno_id`. Razón meteorológica: las dos variables son climatologías (la «máxima en 24 h» es el promedio de los máximos diarios anuales, ~2-3 años de retorno, no un extremo) y la diferencia entre celdas (hasta ~157 mm en LEP-034) cae dentro del error de un reanálisis de ~25 km en montaña; la prudencia va en los escenarios, no en la agregación. Efecto medido en Lepaterique: 7 de 118 vías cruzan más de una celda (76 de 412 tramos cambian de lluvia); el riesgo cambia en 29 tramos (máximo 0,1 punto), ninguna categoría cambia y la posición de prioridad se mueve como máximo 5 puestos (LEP-029-03500 sigue en el 9). Sirve para comparar vías, NO para dimensionar obras (eso pide lluvia de diseño con periodo de retorno, de estaciones o de un producto más fino; fuente por VERIFICAR). **Resuelto el 16-dic-2026:** `scripts/gee_tramo_stats.py` y el viejo `scripts/open_meteo_lluvia.py` se retiraron (archivados fuera del repo en `TrochaHN_Datos/_administrativo/lepaterique/scripts_retirados_2026-12-16/`; siguen en el historial de git). Respaldo del CSV anterior en `_administrativo/lepaterique/estadisticas_antes_de_entorno_2026-12-15`.
   **Falta:** el Worker local y sus pruebas. El código del prototipo está dentro de `datos-clima-hn-v0.2.zip` (Drive, carpeta de la API), que no se puede leer desde aquí: hay que bajarlo a esta PC. Tampoco está instalado `wrangler` (se descargaría con `npx`). El prototipo es una API de clima por municipio (298, series mensuales de Earth Engine) y su modelo de datos no es el de Trocha; qué rutas se conservan y cuáles se descartan hay que decidirlo al verlo. 735 pruebas.
6. **Segundo municipio (EN PAUSA por decisión de la autora, 15-dic-2026: por ahora solo Lepaterique).** *Cierre:* `--nuevo` + `adquirir` dejan un municipio funcionando sin editar código. **Hasta aquí la arquitectura no está validada.**
7. **Limpieza.** Retirar de la carpeta de datos lo que ya no sirve, con tu visto bueno.

## 10. Riesgos y límites

- **Servidores públicos** (Overpass, HDX, GeoNames) cambian, limitan o bloquean; los adaptadores deben fallar con un mensaje claro y no reintentar sin pausa. No se esquivan bloqueos (regla 7).
- **Criterios escondidos en los scripts viejos:** al portarlos puede perderse una decisión que nadie anotó. Cada adaptador se contrasta contra la salida actual de Lepaterique (412 tramos, 178.4 km, 9 datasets reales).
- **Licencias:** OSM es ODbL (atribución y compartir igual; **VERIFICAR** alcance al redistribuir); cada `FUENTE.json` lo declara y no se publican datos reales (regla 3).
- **Sin datos abiertos de salud** en Lepaterique: se queda como `FALTANTE`, no se inventa. No hay adaptador de campo: el campo entra por `campo_importar.py` (`docs/17`).
- **Escala:** esta arquitectura sirve para decenas de municipios con una persona. Con varias personas escribiendo a la vez o videos de cientos de GB, lo estructurado pasa a
  Supabase/PostGIS con `municipio_id` y lo pesado a almacenamiento de objetos (criterios en `docs/19`). Cuotas y precios: **VERIFICAR**.
- **Términos de Earth Engine sin resolver** para servir derivados por API pública (D8) y **conflicto con el plan de cobrar servicios desde 2028**: el uso no comercial no cubre actividades comerciales. Por eso `uso: no_comercial` (D7).
- **Cuota sin medir.** 150 EECU-h al mes con límites blandos; el consumo de cada capa solo se conoce corriendo. El presupuesto del adaptador (5b) existe para no descubrirlo tarde.
- **El Earth Engine del prototipo nunca se corrió de verdad.** La lógica, el modo demo y la API sí se probaron; la primera corrida real puede pedir ajustes (NDVI sin filtro de nubes, la pendiente a 30 m es la capa más pesada).
- **Los datos públicos y los privados conviven en `real/`.** De ahí la puerta de publicación con lista blanca y `publicable: false` por defecto (6b).
- **La automatización mensual** (GitHub Actions) necesita credenciales y un destino de publicación alcanzable desde CI; hoy los datos viven en tu PC y en Drive. Hasta entonces, corrida manual **desde una sola PC** para no
  duplicar cuota ni mezclar crudo entre las dos.
- **Cliente `overturemaps` con versiones retiradas en PyPI** (según el README del prototipo): `servicios_hn` debe poder correr sin esa fuente.
