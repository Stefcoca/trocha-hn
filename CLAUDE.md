# CLAUDE.md · Contexto del proyecto

> Léelo completo antes de tocar nada. Para saber **en qué etapa estamos y qué falta para cerrarla**, abre `docs/05_PLAN_DE_TRABAJO.md` (plan maestro: etapas E0 a E8 con indicadores).
> El detalle de cada pendiente por código (P, D, R, T, L) está en `docs/09_PENDIENTES_Y_PASOS_PC.md`. Solo la autora cierra una etapa.

## Objetivo central (dicho por la autora; leer `docs/10_OBJETIVO_Y_ESCENARIOS.md`)

El verdadero objetivo no es solo priorizar tramos: es **generar escenarios simulados sobre una ubicación real**. Ciclo: visita de campo →
levantar la información → condición de los tramos → escenarios («si pasa esto, si pasa lo otro, si aplico este criterio técnico») → cuánto
duraría la solución (p. ej. si se ejecuta en verano) y cuánta lluvia resistiría. **Regla de oro: todo escenario se ancla a un lugar real, con
inspección, videos y modelos de análisis; sin evidencia no hay proyección.** El motor de escenarios **aún no existe**; sus parámetros serán
supuestos declarados hasta calibrarse con reinspecciones.

## Qué es este proyecto

Sistema de **gestión de activos viales y planificación de inversión para Honduras**, con foco en **caminos rurales no
pavimentados** y en la **vulnerabilidad social y productiva**. Todo gira alrededor del **tramo** (segmento de 500 m con ID):
cada módulo escribe indicadores en el tramo y la priorización los combina.

Módulos (`app/`): `network` (red, tramos, clasificación vial), `condition` (índice de condición y tratamiento por reglas),
`costs`, `maintenance` (régimen, ciclos y plan anual), `prioritization` (multicriterio), `impact` (beneficiarios, servicios y `zona`: cobertura de escuelas, salud, farmacias, mercados, acopio y albergues por comunidad; umbrales en `config/servicios_zona.yaml`, todos supuestos; vista `#/red/zona`),
`climate` (riesgo y tamizaje ambiental), `lifecycle` (puertas del proyecto, `dashboard` por proyecto y `ficha` de generalidades: alta, validación y completitud), `vision` (evidencia en video: registro de videos desde la PC, fotogramas georreferenciados y **inspección asistida**: una persona marca el daño en cada fotograma; NO hay modelo entrenado), `terrain` (perfil del terreno desde un DEM: `calculo` numérico y `perfil` con la lectura del GeoTIFF; `seccion`: sección típica transversal sobre el DEM por escenario, con corte, relleno, huella y volumen del tramo; medidas del Manual Tomo 3 en `config/secciones_tipicas.yaml`, taludes y cuneta supuestos; vista `#/red/secciones`; umbrales en `config/terreno.yaml`; la app nunca llama a Earth Engine en vivo, se usa un GeoTIFF en `data/real/dem/` o el DEM sintético ficticio de la maqueta), `vulnerability` (municipal; incluye `calidad` y
`comparacion` con INFORM), `norms`
(trazabilidad regla → fuente; `criterios`: valores que varían según la fuente, p. ej. balasto), `data` (backends e ingesta), `integrations` (paquete hacia el sistema de planos).
Visión por computador: `ml/`. Interfaz: `frontend/` (React + TypeScript + Vite + Calcite de Esri, a prueba; **reglas de front en `frontend/CLAUDE.md`**, léelo antes de tocar el front; la migración desde la interfaz anterior `web/` terminó el 30-nov-2026 y esa carpeta se retiró). Se construye con `npm run build` y el back la sirve en «/». Leaflet viene en el paquete, sin CDN. Pantalla inicial = lista de proyectos (`#/`); cada proyecto es un **punto de estudio** con su dashboard (`#/proyecto/ID`, `frontend/src/features/proyecto`)
que enlaza sus factores; Mapa, Prioridad, Vulnerabilidad, Zona y Datos viven en **Red general** (`#/red/...`).

**Quién lo usa y para qué:** la autora es ingeniera civil hondureña con experiencia en GIS, proyectos y carreteras rurales.
El proyecto es su trabajo de la cohorte *Women in GIS*. Se piensa liberar **el código y la metodología** como código abierto
para municipalidades; **los datos reales son suyos y no se publican**.

## Estado real (no exagerar)

- **Una sola versión (2-dic-2026):** la app trabaja sobre **Lepaterique** con datos reales en `data/real/` (OSM, GeoNames, Giga, WorldPop, Open-Meteo, Copernicus DEM, COD-AB; cada uno con su `FUENTE.json`).
  Es una **prueba, no un caso validado**: faltan inspecciones, daños, salud, zonas productivas, amenazas, bosque, áreas protegidas y los indicadores municipales (la app los muestra como «falta»/«—»).
  **Regla nueva:** si `red_vial` es REAL, ningún dataset ni proyecto cae a la maqueta (queda `FALTANTE`); la maqueta (`data/sample/`, ficticia) solo sirve a las pruebas y a quien aún no carga su red.
  Los tests corren en un entorno aislado (`tests/conftest.py`): nunca leen `data/real/` ni la cabecera de `config/general.yaml`.
- **Ningún costo, peso, umbral ni ciclo está validado.** El conteo actual está en el encabezado de `docs/07_PREGUNTAS_ABIERTAS.md` (se
  regenera solo); al escribir esto: 77 supuestos, 13 referenciados, 4 decisiones de la usuaria, **0 verificados**.
- **No hay modelo de visión entrenado.** Existe el pipeline (`ml/`) y las clases; falta fotos, etiquetado y entrenamiento.
- El tamizaje ambiental y la clasificación vial **no son** trámites ni categorizaciones legales.
- Es una herramienta de **apoyo a la decisión**; no sustituye al ingeniero responsable.

## Comandos

```bash
pip install -r requirements.txt && cp .env.example .env
pytest -q                                   # debe pasar todo (hoy 552; corren aisladas de data/real y data/local)
uvicorn app.main:app --reload               # http://localhost:8000
python scripts/render_docs.py               # regenera docs/02, 03 y 07 desde los YAML
python scripts/make_sample_data.py          # regenera data/sample/ (determinista)
python scripts/ingest.py --listar           # ingesta de datos reales (ver docstring del script)
python scripts/importar_inform_honduras.py <matriz.xlsx> --solo-validar   # matriz INFORM Honduras (298 municipios)
```

Desarrollado y probado con Python 3.13; otras versiones no se han probado. `geopandas` instala shapely, pyproj y pyogrio.
`ml/requirements-ml.txt` y `requirements-gee.txt` son aparte y opcionales.

## Reglas que no se rompen

1. **Honestidad ante todo.** No inventar costos, leyes, decretos, URLs, instituciones ni cifras. Lo que no se pudo
   verificar se marca `VERIFICAR`. Preferir dejar un vacío visible a aparentar certeza.
2. **Todo parámetro de `config/*.yaml` declara `estado` y `fuente`.** Estados válidos: `supuesto`, `referenciado`,
   `decision_usuaria`. **Nunca `verificado`**: un test lo impide, porque solo una persona responsable valida.
   `referenciado` exige una `fuente` que exista en `data/catalog/normativas.yaml`.
3. **Los datos reales nunca se suben a git.** Viven en `data/real/` (ignorado) o, preferible, fuera del repo con `DATOS_DIR` y `MUNICIPIO` en `.env` (una carpeta por municipio; ver `docs/19_DATOS_POR_MUNICIPIO.md`). Tampoco pesos de modelos, credenciales
   ni `.env`. No publicar datos de hogares o personas; solo agregados por comunidad o municipio.
4. **Los documentos `docs/02`, `03` y `07` son generados** por `scripts/render_docs.py` a partir de los YAML. No se editan
   a mano: se cambia el YAML y se regenera. Un test falla si quedan desfasados.
5. **La lógica de ingeniería va en `config/` (YAML), no en el código.** Reglas, umbrales y costos se ajustan ahí.
6. **Todo cambio de lógica lleva test** (`tests/`). Los casos límite importan (presupuesto 0, tramo sin inspección, TPDA en el
   borde de un rango). Correr `pytest -q` completo antes de dar algo por hecho.
7. **No tocar la verificación TLS** ni saltarse bloqueos de red o de certificados. Si un sitio oficial falla, se informa.
8. **Datos de maqueta siempre marcados como ficticios** (banner `DATOS DE MAQUETA` en la app, campo `ficticio`).

## Convenciones técnicas

- **CRS:** los datos se guardan en EPSG:4326 y se calcula en EPSG:32616 (UTM 16N, `general.yaml: red.crs_metrico`).
  Las distancias y áreas siempre en el CRS métrico.
- **Idioma:** código y comentarios en español; nombres de columnas sin tildes (`categoria_vial`, `tramo_id`).
- **Costos:** en lempiras (HNL). Los costos actuales son de relleno.
- **Datos faltantes:** tramo sin inspección no recibe tratamiento ni índice inventado; se informa como pendiente.
- **pandas 3:** los vacíos de texto quedan como `NaN`, no `None`; comparar con `pd.isna`.
- **Convención de rangos:** límite inferior incluido, superior excluido (clasificación por TPDA).
- **Estilo de interfaz:** sobrio y plano, en la línea de Fluent (Microsoft empresarial): sin degradados, casi sin bordes (las superficies se separan por color de fondo y una sombra mínima),
  un solo color de acento y tipografía Segoe UI. Es un pedido explícito de la autora; un test lo vigila (`frontend/src/rules.test.ts`). Pantalla inicial = mapa con panel lateral desplazable.
- **Siempre la fuente:** todo valor que el sistema muestre (API, interfaz, documentos) lleva de dónde sale: el id de `normativas.yaml` y, cuando se pueda, documento, edición, sección y
  página. Si no la tiene se dice «sin fuente» a la vista; no se oculta. Hay tests sobre la API y sobre la interfaz.
- **Valores que varían según la fuente** (las fuentes leídas no coinciden): van como un perfil por fuente en `config/criterios_normativos.yaml`, cada uno con su `estado` y `fuente`.
  `criterio: null` = la fuente no lo exige; clave ausente = no consta. No mezclarlos.
- **Un solo flujo de datos:** `app/pipeline.py` orquesta y escribe todo en el tramo; la API (`app/api.py`) solo arma respuestas.

## Dónde mirar

| Para... | Abrir |
|---|---|
| Saber en qué etapa estamos, el orden y cuándo se cierra cada una | `docs/05_PLAN_DE_TRABAJO.md` |
| El detalle de un pendiente por código (P, D, R, T, L) | `docs/09_PENDIENTES_Y_PASOS_PC.md` |
| Entender la arquitectura | `docs/01_ARQUITECTURA.md` |
| Qué datos conseguir y cómo | `docs/02_CATALOGO_DATOS.md`, `docs/05_PLAN_DE_TRABAJO.md` |
| Todo lo necesario para un caso real, por fases (columnas, carpetas, campo) | `docs/11_MANUAL_DE_DATOS_CASO_REAL.md` |
| La secuencia paso a paso para dejar uno o dos casos reales funcionando | `docs/12_GUIA_PASO_A_PASO_DOS_CASOS.md` |
| Elegir el camino/zona y la lista de lo que se necesita de un lugar | `docs/12_GUIA_PASO_A_PASO_DOS_CASOS.md`, Parte A2 |
| Resumen de factores, reglas y supuestos para pedir revisión externa | `docs/15_DOSSIER_REVISION_METODOLOGICA.md` |
| Reglas y estado de la migración del front (React) | `frontend/CLAUDE.md` |
| Qué dice el Manual de Carreteras (leído en parte) | `docs/08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md` |
| Entrenar el modelo de daños | `docs/04_GUIA_ENTRENAMIENTO_MODELO.md` |
| Primer recorrido en camino de tierra y cómo retomar el entrenamiento desde otra PC (Drive + Colab) | `docs/18_PRIMER_RECORRIDO_NO_PAVIMENTADO.md` |
| Dónde viven los datos de cada municipio y cómo cambiar de lugar | `docs/19_DATOS_POR_MUNICIPIO.md` |
| Todos los supuestos como preguntas | `docs/07_PREGUNTAS_ABIERTAS.md` |

## Cómo trabajar con la autora

- Prefiere explicaciones **claras, resumidas y con análisis concreto**. Responder en español.
- Muchas decisiones son **de ingeniería y solo ella las puede tomar** (p. ej. qué incluye una conformación I o II, ciclos
  de mantenimiento, urgencia). Pregunta antes de inventar; si no responde, déjalo como `supuesto` y visible.
- Sé directo con los riesgos y límites del proyecto, sin exagerar ni desanimar. Distingue siempre **hecho y probado**,
  **hecho sin probar** y **pendiente**.
- Los documentos de la SIT en `honducompras` y `oncae` pueden estar bloqueados o con certificado vencido desde ciertos
  entornos; ella los descarga manualmente y los guarda en `data/real/documentos/` (no se versiona).
- Antes de publicar cualquier cosa, recordar los pendientes de licencia y de historial limpio (`docs/09`, ítems L1 y L2).

## Qué NO hacer sin preguntar

- Marcar algo como validado o cambiar `estado` a algo que no sea lo que realmente se verificó.
- Subir datos reales, credenciales, pesos de modelos o material del historial anterior del repo. La **matriz INFORM Honduras** (la
  elaboró UNICEF con las municipalidades; condiciones de uso pendientes) **no se sube ni se redistribuye**: vive en `data/real/`.
- Reescribir historia de git, hacer *force push* o crear *pull requests*.
- Cambiar el proyecto de Supabase de Trocha HN (su nombre está en `CLAUDE.local.md`, que no se versiona): ya tiene aplicada la migración `002_modelo_tramos.sql` (21 tablas, RLS sin
  políticas, vistas con `security_invoker`). Cualquier migración nueva, política o carga de datos se confirma antes. Los demás
  proyectos de la misma cuenta **no pertenecen a este proyecto**: no tocarlos. La llave de servicio vive solo en `.env`.
- Cambiar `config/criterios_normativos.yaml: perfil_activo.valor` (qué fuente rige para balasto y conformación). Hoy es `sieca_2023`: decisión PROVISIONAL de la autora del 16-nov-2026,
  no contrastada con la práctica de la SIT (docs/09, P6). Si es null, la app evalúa contra todas las fuentes y no declara ninguna ganadora.
- Cambiar la licencia (Apache 2.0 el código, CC BY 4.0 la documentación y la maqueta; decisión de la autora del 14-dic-2026).
