# Trocha HN

**Evaluar y priorizar caminos rurales no pavimentados en Honduras con evidencia de campo, GIS y criterios sociales.**
*Assessing and prioritising unpaved rural roads in Honduras with field evidence, GIS and social criteria.*

[Español](#español) · [English](#english) · Sitio / website: https://trochahn.com

> **Prototipo sin validación de campo.** Ningún costo, peso, umbral ni ciclo está verificado. No hay modelo de visión
> entrenado ni motor de escenarios. Todo lo que trae el repositorio en `data/sample/` es **ficticio**.
> Herramienta de apoyo a la decisión: no sustituye el criterio ni la responsabilidad del ingeniero o de la autoridad competente.
>
> **Prototype, not field-validated.** No cost, weight, threshold or cycle is verified. There is no trained vision model
> and no scenario engine yet. Everything in `data/sample/` is **fictional**. Decision-support only.

---

## Español

### Qué es

Trocha HN parte la red vial en **tramos de 500 m** con su ID. Cada tramo junta su condición (inspección o fotogramas de
video marcados por una persona), su tratamiento y costo estimados, y quién depende de él (comunidades, escuelas, salud,
cruces de quebrada, amenazas). Con eso propone **dónde invertir primero**, diciendo siempre de dónde sale cada número.

- Foco: caminos de tierra y grava, que las herramientas existentes para pavimento no cubren.
- Cada parámetro de `config/*.yaml` declara su `estado` (`supuesto`, `referenciado` o `decision_usuaria`) y su `fuente`.
  Nada se marca `verificado`: solo una persona responsable valida.
- Un tramo sin inspección no recibe un índice inventado.
- Prueba en curso con datos abiertos del municipio de Lepaterique (no es un caso validado; esos datos no se versionan).

### Estado

| | |
|---|---|
| Probado con tests | segmentación y topología, índice de condición, reglas y costos, priorización multicriterio, cobertura de servicios, evidencia en video con inspección asistida, perfil y secciones sobre un DEM, API |
| Sin probar | entrenamiento e inferencia con pesos reales, Google Earth Engine en vivo, backend Supabase |
| Falta | inspecciones de campo, modelo de visión entrenado, motor de escenarios, validación de parámetros |

### Cómo correrlo

Requiere Python 3.13 (otras versiones no se han probado) y Node 20.19 o superior para la interfaz.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
pytest -q                                  # pruebas, con datos de maqueta
cd frontend && npm install && npm run build && cd ..
uvicorn app.main:app --reload              # http://localhost:8000
```

Opcionales: `ml/requirements-ml.txt` (visión por computador) y `requirements-gee.txt` (Earth Engine y rásters).
Los datos reales no se versionan. Van fuera del repo, una carpeta por municipio (`DATOS_DIR` y `MUNICIPIO` en `.env`; ver
[docs/19_DATOS_POR_MUNICIPIO.md](docs/19_DATOS_POR_MUNICIPIO.md)), o en `data/real/` (ignorado por git). Qué datos conseguir: [docs/02_CATALOGO_DATOS.md](docs/02_CATALOGO_DATOS.md).

### Documentación

| | |
|---|---|
| [05 Plan maestro](docs/05_PLAN_DE_TRABAJO.md) | Etapas e indicadores de cierre |
| [10 Objetivo y escenarios](docs/10_OBJETIVO_Y_ESCENARIOS.md) | La idea madre: escenarios sobre un lugar real |
| [15 Dossier de revisión metodológica](docs/15_DOSSIER_REVISION_METODOLOGICA.md) | Factores, reglas y supuestos para revisión de colegas |
| [07 Preguntas abiertas](docs/07_PREGUNTAS_ABIERTAS.md) | Todos los supuestos, como preguntas |
| [03 Normativas y metodologías](docs/03_NORMATIVAS_Y_METODOLOGIAS.md) | Trazabilidad regla → fuente |
| [08 Tratamientos no pavimentados](docs/08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md) | Lo leído del Manual de Carreteras de Honduras |
| [04 Guía de entrenamiento](docs/04_GUIA_ENTRENAMIENTO_MODELO.md) | Del video al modelo de detección de daños |
| [01 Arquitectura](docs/01_ARQUITECTURA.md) | Modelo de datos y flujo |

### Fuentes normativas

Se citan, no se incluyen: Manual de Carreteras de Honduras (tomos 1 a 8), Manual Centroamericano de Mantenimiento de
Carreteras (SIECA 2010 y 2023; COMITRAN/CEPAL) y pliegos públicos de la SIT. Sus PDF no están en este repositorio.

### Licencia

Código: [Apache 2.0](LICENSE). Documentación y datos de maqueta: [CC BY 4.0](LICENSE-docs.md).
Dependencias y datos de terceros conservan su licencia; ver [NOTICE](NOTICE). En particular, la interfaz usa Esri Calcite
(propietario de Esri, bajo su Master License Agreement; la licencia Apache 2.0 no lo cubre) y el pipeline opcional de visión usa Ultralytics YOLO (AGPL-3.0).

### Cómo citar

Ver [CITATION.cff](CITATION.cff). Contacto: contact@trochahn.com

---

## English

### What it is

Trocha HN splits a road network into **500 m segments** with an ID. Each segment gathers its condition (inspection, or
video frames marked by a person), its estimated treatment and cost, and who depends on it (communities, schools, health
posts, stream crossings, hazards). From that it suggests **where to invest first**, always stating where each number
comes from.

- Focus: earth and gravel roads, which existing pavement tools do not cover.
- Every parameter in `config/*.yaml` states its `estado` (assumption, referenced or user decision) and its `fuente`
  (source). Nothing is marked verified: only a responsible person validates.
- A segment without inspection gets no invented index.
- An open-data trial is under way in the municipality of Lepaterique (not a validated case; that data is not versioned).

### Status

| | |
|---|---|
| Covered by tests | segmentation and topology, condition index, rules and costs, multi-criteria priority, service coverage, video evidence with assisted inspection, terrain profile and cross-sections from a DEM, API |
| Not tested | training and inference with real weights, live Google Earth Engine, Supabase backend |
| Missing | field inspections, trained vision model, scenario engine, parameter validation |

### Running it

Python 3.13 (other versions untested) and Node 20.19+ for the interface. Commands are the same as in the Spanish section
above. Code and comments are in Spanish.

### Licence

Code: [Apache 2.0](LICENSE). Documentation and sample data: [CC BY 4.0](LICENSE-docs.md). Third-party dependencies and
data keep their own licences; see [NOTICE](NOTICE). The interface uses Esri Calcite (proprietary, under the Esri Master License Agreement; not covered by Apache 2.0) and the
optional vision pipeline uses Ultralytics YOLO (AGPL-3.0).

### Citing

See [CITATION.cff](CITATION.cff). Contact: contact@trochahn.com
