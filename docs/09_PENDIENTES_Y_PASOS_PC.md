# 09 · Pendientes y pasos para el PC

> **El orden de trabajo y los criterios de «hecho» viven en [05 · Plan maestro](05_PLAN_DE_TRABAJO.md).** Este documento es el **detalle de cada
> pendiente por código** (P, D, R, T, L): qué hacer, dónde queda reflejado y cómo comprobarlo. Si el orden de aquí difiere del de 05, manda 05.
> Pensado para empezar en el teléfono y seguir en el PC.
>
> Hoy hay **94 bloques** de configuración con estado: **77 supuestos**, 13 referenciados a un documento y 4 decisiones
> tuyas. **Ninguno está validado.** Cada ítem de abajo que resuelvas hace bajar esa cifra.

## Cómo usar este documento

1. Recorre las secciones en orden. Marca `[x]` al terminar cada ítem.
2. Cada ítem trae un **código** (P1, D3, R2...). Úsalo para pedirme trabajo: «resuelve P1 con esta respuesta».
3. Desde el teléfono puedes **responder los ítems P** por chat en una frase. Hay una plantilla en la sección 2.
4. Cuando algo se resuelve, el ciclo es siempre el mismo (sección 8): editar el YAML, regenerar documentos, correr tests.

**Leyenda de códigos:** **P** decisión de ingeniería tuya · **D** dato o documento por conseguir · **R** lectura pendiente
del Manual de Carreteras · **T** trabajo técnico en el sistema · **L** publicación y licencia.

---

## 1. Primeros 30 minutos en el PC

- [ ] Clonar y entrar a la rama de trabajo:
  ```bash
  git clone <url-del-repo> && cd Maqueta_Ejecuci-n
  git checkout claude/dreamy-carson-hwdzny
  ```
- [ ] Instalar y probar (deben pasar todos los tests; el conteo vigente está en `CLAUDE.md`):
  ```bash
  python -m venv .venv && source .venv/bin/activate     # en Windows: .venv\Scripts\activate
  pip install -r requirements.txt
  cp .env.example .env
  pytest -q
  ```
- [ ] Arrancar y abrir `http://localhost:8000` (puede abrirse también desde el teléfono en la misma red):
  ```bash
  uvicorn app.main:app --reload
  ```
- [ ] Recorrer 15 minutos: la pantalla inicial de proyectos, abrir uno (su dashboard) y el menú **Red general** (Mapa, Prioridad, Vulnerabilidad, Datos). Fijarse en las etiquetas
  **supuesto**, en el «sin fuente» y en el banner **DATOS DE MAQUETA**.
- [ ] Leer [00](00_LEEME_PRIMERO.md) y la lista completa de supuestos en [07](07_PREGUNTAS_ABIERTAS.md).

---

## 2. Decisiones de ingeniería (P): solo tú puedes resolverlas

Estas son las que más desbloquean. **Ninguna requiere programar**: son definiciones que se escriben en el YAML o se
me dictan.

### P1 · Conformación I y II
- **Falta:** qué incluye cada nivel y en qué se diferencian en la práctica de la SIT. El Tomo 4 (1996) solo habla de
  «perfilado o conformación de la superficie de rodamiento» y no usa «I» ni «II».
- **Por qué importa:** son el tratamiento más frecuente en caminos de tierra y hoy el sistema tiene un único
  «reconformación / perfilado» genérico.
- **Dónde queda:** `config/tratamientos.yaml` (añadir los dos tratamientos con su costo) y `config/mantenimiento.yaml`
  (régimen y ciclo de cada uno).
- **Pista:** probablemente aparece con ese nombre en el pliego de la SIT (D1).
- **Hallazgo (pliego LPR-SIT-108-2022, ya leído):** **no usa «conformación I ni II»**. El renglón se llama **«conformación de carretera
  balastada»**: por km terminado, solo cuando queda material selecto remanente, e incluye escarificar hasta 10 cm, compactar al 95 %
  (AASHTO T-99), bombeo de 3 a 5 % y reconformar las cunetas. **Pregunta para ti:** ¿«I y II» viene de otro pliego, de la práctica de la
  SIT o de las municipalidades? Si lo sabes, dime qué incluye cada nivel y lo añadimos.
- **Hallazgo (manual SIECA de mantenimiento, ediciones 2010 y 2023, leído el 16-nov-2026):** tampoco usa «I» ni «II». Tiene **dos renglones de
  conformación**: 201 «conformación de carreteras de tierra» y 202 «conformación de carreteras balastadas sin reposición de balasto» ([08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 12).
  **Hipótesis mía, sin evidencia:** que «I y II» sean esos dos casos (camino de tierra y camino balastado). **¿Es así?**
- **Hallazgo (Tomo 5, 1996, leído el 16-nov-2026):** tampoco. Tiene una sola especificación, «**conformación de superficies no pavimentadas**» (por km terminado; escarificar 15 cm; bombeo de 3 a 6 %;
  compactar al 100 % del T-99), y aparte el «**balastado**» (por m³). Ver [08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 17.
- [ ] Resuelto

### P2 · Escalera de tratamientos para no pavimentadas y sus criterios de suelo
- **Falta:** el orden de menor a mayor intervención (conformación I y II, balastado/regravado, cal, cemento y otras
  estabilizaciones) y **con qué suelo se aplica cada una**.
- **Punto de partida:** [08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md) sección 4 (cal, cemento, sand-clay,
  estabilizado granulométrico según el Tomo 4). Validar o corregir esa tabla.
- **Dónde queda:** reglas en `config/tratamientos.yaml`; la parte de suelo necesita el motor T1.
- [ ] Resuelto

### P3 · Ciclo y vida útil de cada tratamiento
- **Falta:** cada cuántos años se repite cada tratamiento con lluvia y tránsito agrícola pesado.
- **Hoy:** valores de relleno (rutinario 1 año, regravado 4, estabilización 8, recapeo 8...). **No salen de ningún documento.**
- **Dónde queda:** `config/mantenimiento.yaml`, campo `ciclo_anios` de cada tratamiento.
- **Efecto:** cambia el costo anual equivalente de mantener la red y el plan anual.
- **Hallazgo (SIECA 2010 y 2023, leído):** **no da años por tratamiento**. Dice que la frecuencia «dependerá de múltiples factores, entre los cuales el tránsito y
  el clima son relevantes» y que «las estimaciones serán propias del contratista» (2023, pág. 17). Los ciclos siguen siendo tuyos ([08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 12).
- **Hallazgo (Tomo 5, leído):** tampoco da años. Sus frecuencias de drenaje son cualitativas: antes de la temporada lluviosa, después de lluvias de recurrencia superior a dos años y según necesidad ([08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 17).
- [ ] Resuelto

### P4 · Régimen de cada tratamiento: ¿rutinario o periódico?
> **Dato nuevo:** en el pliego 2022, el balasto es un renglón aparte («material selecto balastado», por m3) de la conformación (por km), y la
> administración delegada se usa para «trabajos de Mantenimiento Periódico o Rutinario» **sin clasificar renglón por renglón**. La
> clasificación sigue siendo decisión tuya.
- **Falta:** decidir casos dudosos. El Tomo 4 lista el «balastado» entre las tareas de rutina y el «escarificado y
  perfilado» entre las periódicas, que se solapan con la conformación.
- **Hoy:** regravado y estabilización como periódicos; reconformación como rutinaria (decisión provisional).
- **Dónde queda:** `config/mantenimiento.yaml`, campo `regimen`.
- **Hallazgo (SIECA 2010 y 2023, leído):** el manual regional clasifica el **«reperfilado en carreteras de tierra» como rutinario** y la **«reposición de balasto en
  carreteras no pavimentadas» como periódico** (2023, págs. 16 a 18; 2010, PDF 21 y 23). El Tomo 4 (1996) lista el balastado entre las rutinas: **las dos fuentes
  se contradicen** y la decisión sigue siendo tuya. No cambié ningún `estado`.
- **Hallazgo (Tomo 5, leído):** su capítulo de mantenimiento **no clasifica** las actividades por régimen; solo las agrupa por tipo de obra ([08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 17).
- [ ] Resuelto

### P5 · Qué significan «urgencia» y «capacidad económica»
- **Falta:** definirlas de forma medible. Hoy la **urgencia** sale de la necesidad de condición, el riesgo climático y el
  tránsito; la **capacidad económica** entra solo como presupuesto disponible.
- **Preguntas:** ¿la urgencia incluye aislamiento (comunidad que queda incomunicada en invierno)? ¿La capacidad económica
  es el presupuesto del año, el de la municipalidad o ambos? ¿Hay un techo de inversión por km según categoría vial?
- **Dónde queda:** `config/priorizacion.yaml` y `config/mantenimiento.yaml: presupuesto`.
- [ ] Resuelto

### P6 · ¿Siguen vigentes los criterios del Tomo 4 (1996)?
> **Respuesta parcial:** el pliego LPR-SIT-108-2022 (**julio de 2022**) rige la obra por las **Especificaciones Generales del Tomo 5**
> (edición de diciembre de 1996, «hoy SIT») y cita el Manual de Carreteras de la SIT. Eso respalda la vigencia del Tomo 5; **no
> confirma** la del Tomo 4 (diseño y mantenimiento).
- **Falta:** saber si la SIT usa hoy otra especificación de conservación para caminos no pavimentados.
- **Cómo:** el pliego de la SIT (D1) cita las especificaciones vigentes por nombre; confirmar con la Dirección de Conservación.
- **Dónde queda:** `data/catalog/normativas.yaml` (campo `verificacion`) y [08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md).
- **Dato nuevo (16-nov-2026):** las ediciones 2010 y 2023 del manual regional de mantenimiento **difieren** en la compactación (camino de tierra: 90 % frente a 95 % del
  T-99; balastado: 95 % frente a 97 % del T-180) y en la granulometría del balasto ([08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 14). Qué edición usa la SIT hoy es parte de esta pregunta.
- **Dato nuevo (Tomo 5, leído):** el capítulo de mantenimiento del Tomo 5 se presenta como «**una guía para la redacción definitiva**» de los pliegos, no como norma que obligue por sí sola, y sus valores (conformación al 100 % del T-99,
  bombeo de 3 a 6 %, escarificar 15 cm) **no coinciden** con los del pliego SIT 2022 (95 %, 3 a 5 %, 10 cm). Ver la tabla de [08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 17.
- **Decisión provisional (16-nov-2026):** «por ahora manejemos SIECA». El sistema usa `sieca_2023` como fuente activa (`config/criterios_normativos.yaml`, `perfil_activo.valor`) y muestra
  las otras dos como contraste, cada una con su cita. **No está contrastada con la práctica de la SIT:** este ítem sigue abierto. Para cambiarla, edita `valor`
  (`sit_lpr_108_2022`, `soptravi_tomo5_1996` o `sieca_2023`); en `null` la app vuelve a no declarar ninguna ganadora.
- [ ] Resuelto

### P7 · Pesos de priorización y escala de condición
- **Falta:** validar los pesos (30/20/12/12/8/8/10, **supuestos**), el factor de necesidad con piso 0.3 y los cortes de
  la escala de condición (¿PCI de 7 clases o la escala de la SIT?).
- **Cómo:** panel técnico (AHP) o validación con 3 a 5 colegas; ver las preguntas redactadas en [07](07_PREGUNTAS_ABIERTAS.md).
- **Dónde queda:** `config/priorizacion.yaml`, `config/condicion.yaml`.
- [ ] Resuelto

### P8 · Zona piloto
- **Falta:** elegir **dos caminos de 3 a 10 km en una misma zona** con el criterio único de [12](12_GUIA_PASO_A_PASO_DOS_CASOS.md), Parte A2, y fijar el punto «origen» (cabecera o mercado). Sin esto no se puede
  cargar ningún dato real con sentido. (Antes decía «una zona de 20 a 50 km»; se unificó a 12, A2 el 1-dic-2026.)
- **Dónde queda:** `config/general.yaml` (`red.origen`) y la carpeta `data/real/`.
- [ ] Resuelto

### Plantilla para responder desde el teléfono
Copia, completa lo que sepas y mándamelo; lo que dejes en blanco queda como supuesto:
```
P1 Conformación I: ...   Conformación II: ...
P2 Escalera (de menor a mayor): ...
P3 Ciclos (años): rutinario ... conformación ... regravado ... estabilización ... recapeo ...
P4 Rutinario o periódico: balastado ...  conformación ... 
P5 Urgencia = ...    Capacidad económica = ...
P6 Especificación vigente: ...
P8 Zona piloto: ...
```

---

## 3. Datos y documentos por conseguir (D)

El detalle de **dónde y cómo pedir** cada dato oficial está en [02](02_CATALOGO_DATOS.md) y el checklist con orden de
prioridad en [05](05_PLAN_DE_TRABAJO.md). Aquí van los que **se descubrieron después** o están **bloqueados** para mí.

> **Actualización 16-nov-2026:** se leyeron los tres PDF nuevos de `docs/Manuales/` (manual SIECA de mantenimiento 2010, 2023 y la edición CEPAL), los **tomos 1, 5, 6 y 7** del Manual de Carreteras (carpeta local de la autora,
> fuera del repo) y se confirmó R7. **No trajeron precios ni años de ciclo.** Resumen, y lo que sigue abierto: [08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 16.

### D1 · Anexos del pliego Lic. 1211 LPN-SIT-008-2023 (SIT, honducompras)
- **Por qué:** es el documento más valioso para cerrar P1, P3, P4 y los costos: trae el **nombre exacto de cada actividad
  de conservación**, su unidad, rendimientos y **precios unitarios** de un contrato real.
- **Estado:** **bloqueado para mí.** Desde este entorno el servidor corta la conexión; hay que bajarlo tú.
- **Cómo:** abrir `http://h1.honducompras.gob.hn/Docs/Lic1211LPN-SIT-008-20231402-AnexosalPliego.pdf` desde un equipo en
  Honduras. Guardarlo en `data/real/documentos/` (esa carpeta **no se sube a git**) o pasármelo por el chat.
- **Qué extraer:** nombre de cada actividad · unidad de medida · rendimiento por km · precio unitario · frecuencia · especificación que cita.
- **Dónde queda:** costos en `config/tratamientos.yaml` con `estado: referenciado` y `fuente` al documento.
- **16-nov-2026:** el anexo **no estaba** entre los PDF de `docs/Manuales/`; sigue sin leerse.
- [ ] Descargado   [ ] Extraído

### D2 · Documentos de licitación de ONCAE (red no pavimentada y pavimentada)
- **Avance:** **LPR-SIT-108-2022 ya está leído** (lo aportaste tú). Es el documento base: trae renglones, unidades, cantidades y
  especificaciones, pero **su formulario de precios está en blanco**. Ver [08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 10.
- **Por qué:** más contratos para contrastar nombres de actividades y precios.
- **Estado:** el sitio `datosabiertos.oncae.gob.hn` tiene el **certificado de seguridad vencido**; no lo descargué.
  Desde el navegador del PC puedes aceptar la advertencia **bajo tu criterio**.
- **Documentos conocidos:** LPR-SIT-108-2022 (red no pavimentada), LPR-SIT-087-2022 (red no pavimentada),
  LPR-SIT-017-2022 (bacheo, red pavimentada). Buscar en ese portal por número.
- **16-nov-2026:** LPR-SIT-087-2022 y LPR-SIT-017-2022 **no estaban** en `docs/Manuales/`; siguen sin leerse.
- [x] LPR-SIT-108-2022 leído   [ ] LPR-SIT-087-2022   [ ] LPR-SIT-017-2022   [ ] Precios

### D3 · Costos unitarios actuales
- **Falta:** reemplazar los **13 costos de relleno** de `config/tratamientos.yaml` por costos de contratos recientes
  (D1/D2), fichas de la SIT o presupuestos propios.
- **Regla:** cada costo con `fuente` y fecha. Los de 1996 que cita el manual (dólares por km) **no sirven**.
- **16-nov-2026:** el manual SIECA (2010 y 2023) **no trae precios**; no sirve para D3.
- [ ] Resuelto

### D4 · Historial de mantenimiento por tramo
- **Por qué:** sin él, el sistema asume que **todo está vencido** y no puede medir el mantenimiento diferido real.
- **Qué conseguir:** por carretera y rango de km: fecha de la última intervención, tipo de actividad, costo.
- **Dónde queda:** necesita un dataset nuevo (T4).
- [ ] Resuelto

### D5 · Suelo por tramo (para el motor de decisión)
- **Qué conseguir:** clasificación AASHTO o SUCS, **IP** (índice de plasticidad), **% que pasa el tamiz N° 200** y, si hay, CBR.
- **Cómo:** calicatas y ensayos en los puntos del piloto. Los mapas globales de suelo solo sirven para una revisión previa.
- **Dónde queda:** dataset nuevo por tramo (T1).
- [ ] Resuelto

### D6 · Datos oficiales de la zona piloto
Red vial, escuelas, centros de salud, población (INE), áreas protegidas (ICF), amenazas (COPECO), clima, relieve.
**Seguir el checklist de [05](05_PLAN_DE_TRABAJO.md)** (qué pedir primero y a quién). Cargarlos en `data/real/<dataset>/`,
ajustar `config/mapeo_columnas.yaml` y comprobar en **Red general → Datos** que cada dataset pase a **REAL**.
- [ ] Solicitudes enviadas   [ ] Datos cargados

### D7 · Matriz INFORM Honduras 2026 (UNICEF y municipalidades)
- **Qué es:** Excel con **298 municipios**: peligro y exposición, vulnerabilidad, capacidad de respuesta, riesgo actual, a mediados
  y a finales de siglo (escenarios optimista y pesimista) y un ranking (1 = el más riesgoso). Trae 55 indicadores crudos **con
  su año y su fuente** (INE, PNUD, COPECO, SESAL, SEDUC, IHCIT-UNAH, DesInventar...).
- **Ya está listo en el sistema:** el importador `scripts/importar_inform_honduras.py`, la **comparación con el ranking propio**
  y la **calidad de los datos** (año de cada indicador y confianza por municipio), en **Red general → Vulnerabilidad**.
- **Lo que falta, en orden:**
  1. **Permiso y procedencia:** escribir a quien la elaboró (UNICEF o las municipalidades) y pedir condiciones de uso por escrito.
     Hasta entonces **no se redistribuye** ni se sube al repo.
  2. **Importarla en tu PC:** `python scripts/importar_inform_honduras.py <archivo.xlsx>` (genera CSV en `data/real/inform_hn/`).
     Con `--publicar` los copia a `data/real/` para que la app los use.
  3. **Límites municipales reales** con el mismo código de **4 dígitos** (`0101`, `1202`). Sin ellos el mapa no puede unirse. Hay
     que **verificar** que el formato de código de tus límites coincida (es un supuesto).
  4. **Revisar dos avisos que el importador ya detecta:** la pobreza NBI figura como 2013 pero la fuente cita la EPHPM 2025, y el
     alfabetismo como 2013 contra la EPHPM 2023. Confirmar cuál es el año real.
  5. **Verificar el sentido de la dimensión «Capacidad de respuesta»** (¿más alto es más capacidad o más carencia?).
- **Qué NO trae:** tiempos de acceso a salud o escuela, estado de las vías, amenaza por superficie, café. Eso hay que conseguirlo
  aparte (D5, D6) o calcularlo con el propio sistema.
- **Dato clave:** solo **18 de sus 55 indicadores** tienen 5 años o menos. Se declara en la app, no se esconde.
- [ ] Permiso   [ ] Importada   [ ] Límites con código de 4 dígitos   [ ] Avisos revisados

### D8 · Precios de los renglones de conservación de caminos no pavimentados
- **Por qué:** es lo que falta para cerrar los costos (D3). El pliego LPR-SIT-108-2022 da los renglones pero **no los precios**.
- **Dónde buscarlos:** el **contrato o el acta de adjudicación de ese mismo proceso** (LPR-SIT-108-2022) y de otros procesos de red no
  pavimentada de la SIT en HonduCompras y ONCAE; los precios ofertados suelen ir en la oferta ganadora o en el contrato.
- **Qué extraer:** precio por km de conformación, por m3 de material selecto balastado, por m3-km de acarreo, por m2 de enchape de cunetas,
  por ml de limpieza y de alcantarilla, y el porcentaje de administración delegada. Anotar fecha y departamento.
- **16-nov-2026:** ninguno de los PDF leídos trae precios; sigue abierto.
- [ ] Hecho

---

### D9 · POSIBLE INVESTIGACIÓN: DEM de 15 m (GEM-15, Google Research) y MRRpy para inundación
- **Qué es (según una publicación de LinkedIn de los autores de MRRpy, pegada por la autora el 3-dic-2026; NO se leyó el artículo ni los enlaces):** GEM-15 sería un modelo de elevación casi global de 15 m, hecho con imágenes
  estereoscópicas de satélite. No tiene dato bajo el agua (los ríos salen recortados); los autores los rellenan con un método propio **que aún no está en el paquete publicado** (`pip install MRRpy`).
  Dicen haberlo probado en 13 ríos de EE. UU. contra lidar (error de la altura del río de 1.58 m con Copernicus 30 m a 0.99 m; peor donde hay bordos o márgenes altas) y en una inundación de Katmandú (Nepal, sept-2024), donde ambos mapas siguen subestimando el pico.
- **Por qué podría servir:** el DEM actual es Copernicus de 30 m (píxel de 31 m). Con 15 m mejoraría el relieve de la cuenca (pendiente, HAND y la cadena lluvia → nivel → inundación del motor de escenarios, E6). Las secciones típicas **no** cambiarían de naturaleza: la calzada mide 5.4 m, así que seguirían siendo órdenes de magnitud.
- **Qué falta verificar (todo `VERIFICAR`):** de dónde se descarga y si cubre Lepaterique · licencia y si cobra (si cobra o limita el uso hay que reabrir «el proyecto no cobra») · exactitud vertical en relieve montañoso de Honduras (las pruebas son de EE. UU. y Nepal) · cómo queda un río encajonado, que es lo que importa para inundación.
- **Cómo probarlo cuando haya archivo:** poner el GeoTIFF en `data/real/dem/` (la app lee la resolución del propio archivo) y comparar las secciones del tramo LEP-031-04000 contra las del DEM actual.
- **MRRpy:** candidato para el motor de escenarios (E6), que aún no existe. Con un solo ejemplo fuera de Honduras y sin estar en la versión publicada, **no es base de nada todavía**. No se instaló nada.
- **Estado:** idea para investigar; no hay código ni dato. Se decide si se sigue cuando se tenga el enlace de descarga y la licencia.

## 4. Lectura pendiente del Manual de Carreteras (R)

Los 8 tomos están en [08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md) con su enlace. **Leídos solo en parte:** tomos 2, 3, 4 y 8, y desde el 16-nov-2026 partes de los tomos
5 y 6 ([08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), secciones 17, 18 y 21) y del 1 (índice y administración delegada). **Tomo 7:** el índice y los planos 13 y 14 (cunetas pavimentadas y vados, sección 22).

- [ ] **R1 · Tomo 4, capítulo II completo** (mantenimiento): estado de los caminos y su clasificación, medición de
  rugosidad (IRI/Merlin), sistema de gestión de pavimentos, **programa indicativo de obras**. Alimenta T4 y los cortes de condición (P7).
- [ ] **R2 · Tomo 5 (especificaciones de construcción):** especificaciones de estabilizados, cal y cemento, material de
  balasto. Cierra P2 y la parte de calidad de materiales. **Avance (16-nov-2026):** se leyó la sección 200 del manual **regional** SIECA 2023 (balasto, cal,
  cemento, emulsión, enzimas; [08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 12). Del **Tomo 5** de Honduras se leyó el capítulo de mantenimiento, las secciones 307 (cal) y 308 (cemento) y la subsección 703.04
  ([08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 17); **el resto del tomo sigue sin leerse.** El Tomo 5 no da el porcentaje de cal ni de cemento (lo deja al diseño de laboratorio).
- [ ] **R3 · Tomo 6 (drenaje y puentes):** criterios de cunetas y alcantarillas. Hoy las reglas de drenaje son supuestos. **Avance (16-nov-2026):** extractos de la sección 800 del manual **regional** SIECA 2023 (alcantarilla de
  120 cm de diámetro mínimo, limpieza antes de las lluvias y cada mes o dos; [08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 12). Del **Tomo 6** se leyó la recurrencia de diseño (tabla 2.1: 5 a 10 años para alcantarillas en caminos secundarios y cunetas laterales,
  **tomada de un manual estadounidense**, no de una norma hondureña) los tipos de cunetas ([08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 18), partes del capítulo de alcantarillas y los vados (sección 21). **No encontré un diámetro mínimo de alcantarilla** en lo leído
  (el manual regional SIECA 2023 pide 120 cm); faltan la hidráulica de canales, los nomogramas y los puentes.
- [ ] **R4 · Tomo 3, resto:** secciones típicas y cunetas; usar la tabla de velocidades directrices en los tiempos de viaje (T3).
- [ ] **R5 · Tomo 8, anexos:** criterios que determinan la categoría ambiental I o II y las fichas ambientales por actividad.
- [ ] **R6 · Tomo 2, capítulo de geología:** formaciones y su comportamiento ante deslizamientos; base de T2.
- [ ] **R8 · Manual Centroamericano de Normas Ambientales (SIECA, 2002):** ya se leyó la sección E (mantenimiento). Falta la C.7 (bancos de préstamo y canteras, de donde sale el balasto), la C.15 (obras de drenaje) y la C.13 (botaderos).
- [ ] **R7 · Normativa ambiental vigente:** Reglamento del SINEIA y Tabla de Categorización actual. El Tomo 8 es
  anterior; **no tratar su trámite como vigente sin esto**.
  **Avance:** se leyó en parte el [Acuerdo Ministerial 705-2021](https://www.tsc.gob.hn/web/leyes/Acuerdo-Ministerial-705-2021.pdf)
  (La Gaceta 35,595). Tiene **4 categorías** (las categorías I y II del Tomo 8 son anteriores) y dimensiona las obras viales
  **por kilómetros del proyecto**, no por tramo. La fila 10A005, «rehabilitación o mantenimiento de red vial de terracería»,
  aparece con «≥ 30 km» en la categoría 1; por debajo sería de muy bajo impacto (sin trámite de evaluación). **Confirmado en el PDF el
  16-nov-2026** ([08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 15): pág. 72, fila 248, «≥ 30 km» en la columna de la categoría 1 y las otras tres vacías. Falta leer el anexo 2 (áreas ambientalmente frágiles) y el reglamento
  (Acuerdo 008-2015, con las modificaciones 007-2016 y 5-2019).

---

## 5. Trabajo técnico pendiente en el sistema (T)

Cada uno depende de ítems anteriores. Pídemelos por código cuando el dato esté.

| Código | Trabajo | Depende de |
|---|---|---|
| **T1** | Motor de decisión de tratamiento por **suelo + urgencia + capacidad económica**: opción recomendada, alternativa económica y alternativa duradera, con costo por año de vida útil | P1, P2, P3, P5, D3, D5 |
| **T2** | Factor de **susceptibilidad geológica** en el riesgo por tramo (Tomo 2) | R6 y una decisión tuya de cómo traducir geología a valor |
| **T3** | Usar las **velocidades directrices** del Tomo 3 (por categoría y topografía) en tiempos de viaje | R4 |
| **T4** | Dataset de **historial de mantenimiento** y cálculo del diferido real por tramo y por red | D4, R1 |
| **T5** | Backend **Supabase/PostGIS**. **Hecho el 2026-11-16:** la migración `002_modelo_tramos.sql` se aplicó a tu proyecto de Supabase (vacío): 21 tablas con RLS, 16 vistas `api_*` con `security_invoker` y PostGIS en el esquema `extensions`. **Avance 1-dic-2026:** `scripts/subir_a_supabase.py` (red vial, comunidades, escuelas, salud, cauces y estadísticas por tramo; **solo datos REALES**, ensayo por defecto, probado con un cliente de mentira; **nunca se ejecutó contra la base**) y dos migraciones **BORRADOR sin aplicar**: `003_cerrar_permisos.sql` (DB-1 y DB-2) y `004_fuentes_datos.sql` (tabla `fuentes_datos`: cada carga queda con su fuente, fecha y licencia; el script **no sube un dataset sin su `FUENTE.json`**). **Falta:** (1) tu confirmación para aplicar 003 y 004 y para la primera subida real; `tramos` no se llena (la app los calcula al vuelo),  (2) poner `SUPABASE_URL` y la llave de servicio en tu `.env` (**secreta: solo en tu PC, nunca en chat ni en git**), (3) probar `SupabaseBackend`, que **nunca se ha ejecutado**, (4) definir políticas RLS, (5) expandir el campo `indicadores` de `api_indicadores_municipales` | Decidir qué se carga y quién accede |
| **T6** | **Entrenar el modelo de daños** con fotos propias ([04](04_GUIA_ENTRENAMIENTO_MODELO.md)) y validarlo contra inspección de campo ([06](06_PILOTOS_Y_VALIDACION.md)) | P8, fotos etiquetadas |
| **T7** | Módulo de **contribuciones**: recibir video con GPS, validar, difuminar rostros y placas, encolar para etiquetar | T6 y términos de uso |
| **T8** | Primera corrida **real** de Google Earth Engine, ahora como adaptador de la fase 3 de docs/20 (`scripts/gee_tramo_stats.py` se retiró el 16-dic-2026: la lluvia es del entorno y la hace `open_meteo_lluvia`) | Proyecto de Google Cloud registrado como no comercial |
| **T8b** | **Lluvia con Open-Meteo** (alternativa a T8, sin cuenta ni Earth Engine). **Actualización 16-dic-2026:** el script `scripts/open_meteo_lluvia.py` descrito abajo se retiró; hoy lo hace el adaptador `python scripts/adquirir.py --solo open_meteo_lluvia`, por **vía** y no por tramo. Lo que sigue es el texto original: el script escribe `estadisticas_tramo.csv` (solo `lluvia_anual_mm` y `lluvia_max_24h_mm`) y un archivo con su fuente. **Hecho y probado con tests (sin red) y con una corrida real sobre una red de prueba de OSM.** Límites: celdas de ~25 km (los tramos de una celda comparten valor), reanálisis y no estación, uso gratuito solo no comercial con atribución CC BY 4.0 (VERIFICAR términos vigentes). No calcula pendiente: esa columna queda vacía y la app sigue usando la de la grilla | Los tramos del caso real |
| **T9** | Verificar **licencias**: dataset RDD2022 y Ultralytics (AGPL) | Antes de publicar el modelo |
| **T14** | **Actualizar el tamizaje ambiental a la Tabla 705-2021:** categoría por **km de proyecto** (suma de tramos de un mismo proyecto y tipo de obra), con los umbrales de las filas 10A001 a 10A005, y las áreas frágiles del anexo 2. Hoy el texto de `config/ambiente.yaml: tramites` sigue el Tomo 8 (categorías I y II) y **está desactualizado** | R7 (ya confirmado; falta el anexo 2 y el reglamento) |
| **T15** | **Reestructurar los costos de caminos no pavimentados por renglón de pago de la SIT:** conformación (km), material selecto balastado (m3 según ancho y espesor), acarreo (m3-km según distancia y factor 1.35), enchape de cunetas (m2), limpieza de derecho de vía (km) y de alcantarillas (ml), alcantarillas (ml) y administración delegada (10 %). Hoy el regravado se costea por km | D8 y P1 |
| **T16** | **Criterios de calidad del balasto como regla de aceptación del banco de préstamo** (LL ≤ 35, IP de 6 a 12, CBR > 20, 5 a 15 % que pasa el tamiz N° 200, 40 a 65 % retenido en el N° 4). **Ojo:** hay **tres criterios que no coinciden** (Tomo 5 de 1996: IP de 6 a 9 y CBR mayor de 25; SIT 2022: IP de 6 a 12 y CBR mayor de 20; SIECA 2023: IP de 5 a 11), tabla en [08](08_BORRADOR_TRATAMIENTOS_NO_PAVIMENTADOS.md), sección 17; hay que decidir cuál rige. **Mecanismo hecho el 16-nov-2026** (`config/criterios_normativos.yaml`, `/api/criterios`): evalúa un banco contra las tres fuentes sin elegir ganadora; **fuente activa por ahora: SIECA** (decisión provisional tuya del 16-nov-2026, sin contrastar con la SIT, P6); **falta** la captura del dato del banco y una pantalla | D5 y decisión de cómo se captura el dato del banco |
| **T20** | **Motor de escenarios sobre una ubicación real** (el objetivo central, `docs/10`; es lo que alimentaría la vista visual de T19): deterioro por año, duración de cada solución, efecto de ejecutarla en verano o en lluvias y lluvia que resiste, comparado con «no hacer nada». Parámetros como supuestos declarados | P1 a P4, respuestas a las preguntas de `docs/10`, inspecciones reales y reinspecciones para calibrar |
| **T21** | **Tiempos de viaje con OpenRouteService** (la autora tiene acceso a su API, 1-dic-2026): script en `scripts/` que consulta ORS y guarda en `data/real/` el tiempo de cada comunidad a la escuela, el centro de salud y la cabecera (y, si conviene, isócronas); la app **nunca llama en vivo**. Reemplazaría o complementaría los radios en línea recta de `config/servicios_zona.yaml`. **Límites:** ORS calcula sobre OpenStreetMap (red rural posiblemente incompleta) y con velocidades genéricas que no ven el estado del camino, así que el tiempo es un **mínimo optimista** y se rotula así; umbrales en minutos como `supuesto`; la llave solo en `.env`; solo coordenadas de comunidades y servicios, nunca datos de hogares; cuotas y términos del plan: **VERIFICAR**. También cubre el pendiente de tiempos de viaje de la vulnerabilidad nacional y, de paso, T3 | E2 (red y comunidades reales) y la llave en `.env` |
| **T22** | **Funciones para analizar otra área:** hoy lo de Lepaterique son pasos sueltos (Overpass, Giga, GeoNames, DEM de Copernicus, Open-Meteo, WorldCover). Falta un comando único que, dado un municipio (relación OSM o código) y un camino o punto focal, descargue y normalice red, cauces, escuelas, aldeas, relieve, lluvia y cobertura del suelo, escriba el `FUENTE.json` de cada dataset y deje la carpeta lista para `scripts/ingest.py` y `scripts/subir_a_supabase.py`. Con parámetros (no cifras de Lepaterique en el código), reintentos con pausa y respeto de los límites de los servidores públicos. **Lección de la prueba:** recortar siempre por el POLÍGONO del municipio, no por un rectángulo alrededor de la red (en Lepaterique el rectángulo dio 133 escuelas y 190 poblados, de los cuales la mitad o más eran de municipios vecinos; el polígono da 67 y 74) | E1 (elegir el área) y la decisión sobre el largo de tramo |
| **T24** | **Dataset `localidades`:** hecho el 1-dic-2026 (catálogo, API, capa del mapa, pruebas; con `poblacion_fuente` en cada fila). **Población estimada de WorldPop cargada en la prueba de Lepaterique a petición de la autora (no es censo; radio de reparto 1,5 km, supuesto).** Muestra aldeas y caseríos con nombre y ubicación sin exigir población. **Falta:** distinguir aldea de caserío (GeoNames no lo distingue), traer la población del INE para pasarlas a `comunidades` y que cuenten como beneficiarios, y la fuente oficial (SINIT) | Descarga del SINIT o del INE |
| **T23** | **Hidrología del terreno:** `app/terrain/hidrologia.py` calcula área aportante y altura sobre el drenaje (HAND) desde un DEM; umbral de cauce `config/terreno.yaml: hidrologia` (**supuesto**, 0,1 km²). **Hecho y probado con terrenos sintéticos y corrido sobre el DEM real de LEP-031.** **Falta:** mostrarlo en la sección Terreno del punto de estudio, calibrar el umbral con cauces vistos en campo y conectarlo con la lluvia (cadena de `docs/10`) | DEM real, visita de campo |
| **T10** | Modo de **clasificación del estado del tramo** (bueno / regular / malo por imagen): más liviano que detectar daños, pensado para entrenar solo con CPU. Hoy `ml/` solo detecta | T6 y fotos del piloto |
| **T11** | **Umbral de antigüedad por indicador** en la calidad de los datos (hoy un único supuesto de 5 años; un censo y una encuesta anual no envejecen igual) | P7 y revisión de colegas |
| **T12** | Usar la hoja «Datos de Indicador» para **más campos** del esquema (ej. cobertura educativa y acceso a servicios como indicadores de vulnerabilidad), una vez decidido cuáles entran | P7 y D7 |
| **T13** | Cargar los **escenarios INFORM a ≈2050 y ≈2090** al módulo de clima por municipio (hoy solo se comparan) | D7 y decisión de cómo combinarlos |

> **Sin GPU ni presupuesto:** el camino y cómo medir el tiempo están en [04](04_GUIA_ENTRENAMIENTO_MODELO.md), sección
> «Entrenar solo con CPU». Google Colab **no** se da por supuesto.

**Lo que ya está hecho** y no hay que repetir: clasificación vial por tránsito (Tomo 3), ruta de trámite ambiental (Tomo 8),
régimen y ciclo de mantenimiento con plan anual (`/api/mantenimiento`, tarjeta en **Red general → Prioridad** y sección «Mantenimiento» del dashboard de cada proyecto), importador de la
matriz INFORM, calidad de los datos y comparación del ranking con INFORM (**Red general → Vulnerabilidad**), el **dashboard por proyecto** (pantalla inicial de proyectos y, dentro de cada uno, la cadena de
factores condición → tratamiento → costo → prioridad → ciclo, con la fuente de cada cifra) la **ficha de generalidades** de cada punto de estudio (alta de proyectos desde la app, municipio y departamento por coordenada, catálogo de 38 variables), y los **criterios que varían según la fuente**
(balasto y conformación, `/api/criterios`; las 6 combinaciones fuente-bloque cuentan como `referenciado` en el recuento de arriba).

---

> **1-dic-2026, prueba con Lepaterique:** hallazgos y punto focal (`LEP-031-04000`) en [05](05_PLAN_DE_TRABAJO.md), sección «Hallazgos de la prueba con Lepaterique». El DEM real se obtuvo del espejo público de Copernicus GLO-30 (sin Earth Engine); T17 pasa a «probado con un DEM real de una ventana de ~10 km».

### T17 · Perfil del terreno (etapa B): hecho sin DEM real
- **Hecho y probado:** núcleo numérico, lectura del DEM, umbrales con fuente (SIECA 2023 secc. 209/210: 10 %; Tomo 6 pág. 315: 12 %), sección «Terreno» y variables de terreno de la ficha. Funciona con el DEM **sintético ficticio** (`data/sample/dem_demo.tif`).
- **Pendiente tuyo:** conseguir un DEM real (Copernicus GLO-30) con `python scripts/adquirir.py --solo copernicus_dem` (espejo público de AWS, sin cuenta; así se cargó el DEM de Lepaterique) o copiar un GeoTIFF a `data/real/dem/`. `scripts/gee_dem.py` (Earth Engine, solo probado con `--dry-run`) se retiró el 16-dic-2026.
- **Pendiente tuyo:** validar `config/terreno.yaml: muestreo` (paso 25 m, ventana 100 m, ruido 3 m: supuestos) para la resolución del DEM real, y confirmar que 10 % y 12 % son la referencia que aplica la SIT.
- **Límites:** un DEM de 30 m es grueso para un camino angosto; el perfil es indicativo y no sustituye una nivelación. Junto a huecos sin dato, el suavizado sesga la pendiente en los bordes. `pendiente_pct` de la capa actual no se reemplazó: se muestran ambas.

### T18 · Evidencia en video e inspección asistida (etapa C): hecho, falta probar con un clip real
- **Hecho y probado con tests:** registro de video y traza, extracción real de fotogramas con OpenCV (probada con un video AVI/MJPG **sintético**), asignación a tramos, marcas por fotograma, agregación a `inspecciones`/`danos` con método `video_asistido`, efecto en la condición del tramo.
- **Hecho sin probar en navegador con un clip real:** la interfaz (`frontend/src/features/evidencia`: registrar, extraer, revisar). Tiene pruebas con un servidor falso, pero no se ha visto funcionando con un video real.
- **Pendiente tuyo:** probar con **un clip real corto de celular (mp4/H.264) y su GPX**. Dudas reales: la búsqueda de tiempo en videos H.264 puede ser imprecisa; la sincronía video↔GPS (usa «desfase»); un GPX de celular suele traer un punto por segundo.
- **Pendiente tuyo (supuestos en `config/evidencia.yaml`):** 1 fotograma cada 10 m, mínimo 5 fotogramas revisados por tramo, severidad = la más alta marcada, extensión = % de fotogramas revisados donde se marcó (proxy). Hay que calibrarlos contra una inspección de campo.
- **Privacidad (T7):** los videos entran «sin difuminar»; no se comparten ni se exportan hasta que exista el difuminado de rostros y placas.
- **Falta (etapa D):** exportar las marcas como etiquetas YOLO y conectar el modelo como sugerencia.

### T19 · Vista visual «hoy vs con obra» (20-nov-2026 la maqueta; 26-nov-2026 integrada al dashboard del proyecto)
- **Idea de la autora:** que los datos se vuelvan algo visual que la gente contextualice: el camino sobre el relieve (DEM) y un deslizador que compara el estado de hoy con el estado si se hacen las obras que alcanza a pagar el presupuesto, con escenarios «¿qué pasa si...?». Se descartaron por ahora la realidad virtual y la simulación geotécnica de suelos (sin datos, sería inventar).
- **Hecho y probado (26-nov-2026):** `GET /api/proyectos/{id}/vista?presupuesto=&escenario=` (`app/terrain/vista.py`) y la sección «Vista del camino» del dashboard (`frontend/src/features/proyecto/Vista.tsx`): camino y relieve sombreado del DEM, cauces y cruces, deslizador hoy | con obra (también con teclado), capas (condición, riesgo climático, prioridad, población, costo), escenario climático, presupuesto editable, panel del tramo y perfil coloreado por pendiente. Tests en `tests/test_vista.py`. Todo sale de los indicadores que ya calcula el sistema; con datos de maqueta.
- **Hecho sin probar:** el aspecto en pantalla (el navegador automático no pudo abrir la página; falta mirarla a ojo, en claro y oscuro, y en el celular).
- **Límites que se mantienen:** el «después» es una **categoría** (`config/economia.yaml: condicion_despues`, supuesto sin fuente), no un número, y una obra nunca empeora un tramo. El sistema **no modela** el efecto de la obra sobre el riesgo climático, las amenazas ni los cruces de cauce: esas capas son iguales en los dos lados y la pantalla lo dice. Qué obras se financian lo decide la priorización de **toda la red** con el presupuesto indicado (el de la configuración es un monto de ejemplo, `decision_usuaria`). Un tramo sin inspección queda pendiente.
- **Pendiente:**
  1. Mirarla en pantalla y ajustar (tamaños, colores, texto) con tu visto bueno.
  2. La misma vista en **Red general** (`#/red/...`).
  3. El selector de **suelo** y la sección transversal de la maqueta solo vuelven cuando exista el dato por tramo (**D5**).
  4. Si se quiere que la obra cambie el riesgo climático, es una regla tuya como `supuesto` en YAML.

## 6. Publicación y licencia (L)

- [x] **L1 · Licencia del código.** Decidido el 14-dic-2026: **Apache-2.0** para el código (`LICENSE`) y
  **CC BY 4.0** para la documentación y la maqueta (`LICENSE-docs.md`); terceros en `NOTICE`.
  **Calcite (3-dic-2026):** la interfaz empezó a migrar a `@esri/calcite-components`, que **no es código abierto** (su `LICENSE.md` es el Esri Master
  License Agreement, «todos los derechos reservados»; se usa con una cuenta de ArcGIS, gratis en Location Platform). Ese contrato prohíbe combinarlo con software
  bajo licencias que obliguen a abrir el código o a redistribuir gratis (p. ej. GPL). Con Apache-2.0 para nuestro código y Calcite como dependencia de npm (sin copiarlo
  al repositorio) hay chances de ser compatible, pero **no está verificado con Esri**; no es asesoría legal. Quien instale la interfaz acepta ese contrato. Si lo que
  se comparte es el procesamiento y no la interfaz, el efecto es menor. Por decidir: consulta escrita a Esri antes de publicar. Los recursos de Calcite (15 MB)
  se copian a `frontend/public/calcite/` (no se sube a git) con `npm run calcite:assets`.
- [ ] **L2 · Repositorio nuevo con historial limpio.** Este repositorio nace sin el historial del prototipo anterior; falta publicarlo.
- [ ] **L3 · `CONTRIBUTING.md` y plantillas de issue** para revisión metodológica (se arman a partir de [07](07_PREGUNTAS_ABIERTAS.md)).
- [ ] **L4 · Descargo** visible (ya está en el README y en la app; revisar el texto final).
- [ ] **L5 · Datos de terceros:** confirmar condiciones de cada fuente antes de redistribuir nada derivado (p. ej. OpenStreetMap, ODbL).
- [ ] **L6 · Orden recomendado para LinkedIn:** primero el piloto con resultados honestos (incluidos los errores), después
  la convocatoria; antes, mostrarlo en privado a 3 o 4 colegas de confianza ([06](06_PILOTOS_Y_VALIDACION.md)).
- [ ] **L7 · Presentación en GEORISE y primera publicación en LinkedIn (planeadas, 20-nov-2026).** Presentarlo como **prototipo metodológico con datos de maqueta**: unificar fuentes nacionales para priorizar caminos rurales con criterio de riesgo y vulnerabilidad. No afirmar resultados reales ni mostrar datos reales o la matriz INFORM. Un tramo piloto real (clip, GPX, DEM) cambiaría mucho el mensaje. Resolver L1 y L2 antes de publicar código.

---

## 7. Orden recomendado

El orden vive en [05 · Plan maestro](05_PLAN_DE_TRABAJO.md) (etapas E0 a E8, cada una con indicadores de cierre). Dónde cae cada código de este documento:

| Etapa de 05 | Códigos de este documento |
|---|---|
| E1 · Decidir y elegir el sitio | P6, P8, D6 (solicitudes formales) |
| E3 · Campo y evidencia | T18 (clip real), T7 (privacidad), D5 (calicatas, si se planean) |
| E4 · Relieve, clima y costos | P1 a P5, D1, D3, D8, T17 (DEM real), T8, T14, R1 a R3 |
| E6 · Motor de escenarios | T20 (más P1 a P4 y las preguntas de 10) |
| E7 · Visión por computador | T6, T9, T10 |
| E8 · Abrir al público | L1 a L7, T7 |
| Carriles que no bloquean | T1, T2, T3, T4, T5, T11 a T13, T15, T16, D4, D7, R4 a R7 |

## 8. Ciclo para resolver cualquier ítem

Cuando un supuesto se resuelve:

```bash
# 1. Editar el YAML: poner el valor, cambiar estado a "referenciado", y fuente a un id de data/catalog/normativas.yaml
#    (si el documento no está en normativas.yaml, agregarlo primero con su verificación)
# 2. Regenerar los documentos derivados (02, 03 y 07)
python scripts/render_docs.py
# 3. Comprobar que nada se rompió
pytest -q
# 4. Revisar en la app (Red general → Datos, o la sección «Criterios y fuentes» de un proyecto) que la etiqueta pasó de «supuesto» a «referenciado»
```

**Reglas del proyecto para no engañarse:**
- Nada se marca `verificado` hasta que lo valide una persona responsable; el test lo impide.
- Un valor con fuente pero que no pudiste leer completa queda como `referenciado`, **con la nota de qué falta verificar**.
- Todo valor sin fuente se queda como `supuesto` y visible en la app. Es mejor que aparentar certeza.
- Los datos reales viven en `data/real/` y **nunca** se suben a git.
