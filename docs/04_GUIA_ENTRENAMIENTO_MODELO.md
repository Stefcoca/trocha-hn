# 04 · Guía para entrenar el modelo de visión

Del video de un recorrido a un índice de condición por tramo. Pensada para hacerla desde la PC, paso a paso.

> **Estado honesto.** El código de `ml/` existe y su lógica sin GPU (georreferenciación, conversión de anotaciones,
> partición, agregación por tramo, modo simulado) está probada con tests. **No se ha entrenado ningún modelo útil.**
> `train.py` y `prepare_dataset.py` se ejecutaron de verdad (11-dic-2026) en CPU con **40 imágenes sintéticas** en formato
> RDD2022: el pipeline corre, pero esas métricas no significan nada. Siguen sin probar: GPU, datos reales, la extracción
> real de imágenes con OpenCV y la inferencia con pesos reales.
> Los números de esta guía (cantidades de imágenes, hiperparámetros, umbrales de aceptación) son **puntos de partida
> razonables, no valores validados**.

## Vista general

```mermaid
flowchart LR
  A[1. Grabar<br/>video + GPS] --> B[2. extract_frames.py<br/>1 foto cada 5 m con lat/lon]
  B --> C[3. Etiquetar<br/>CVAT / Label Studio]
  C --> D[4. prepare_dataset.py<br/>formato YOLO + partición]
  R[RDD2022] --> D
  D --> E[5. train.py]
  E --> F[6. Validar contra campo]
  F --> G[7. predict_video.py<br/>detecciones → daños por tramo]
  G --> H[data/real/inspecciones + danos]
```

## Por qué no basta Cloud Vision genérico

Los servicios genéricos de visión (Google Cloud Vision, y similares) están entrenados para reconocer objetos cotidianos.
Ante una foto de carretera responden «road», «asphalt», «soil». **No localizan grietas ni baches, no los clasifican y
no dan severidad.** No hay forma de configurarlos para eso.

| Herramienta | Sirve para | No sirve para |
|---|---|---|
| Cloud Vision genérico | OCR de rótulos y señales, etiquetas generales, filtrar fotos inservibles | Detectar daños viales |
| **Modelo propio de detección (YOLO ajustado)** | Localizar y clasificar daños; corre en tu PC, sin costo por imagen | Requiere etiquetar y entrenar |
| Vertex AI AutoML (detección de objetos) | Lo mismo sin programar el entrenamiento | Costo por hora de entrenamiento y por predicción; también hay que etiquetar; VERIFICAR precios |

La app conserva `/api/vision/generica` solo para OCR y etiquetas. La ruta recomendada es el modelo propio.

## 1. Protocolo de captura con celular

El modelo aprende lo que ve. Si cada recorrido se graba distinto, hay que etiquetar mucho más.

| Parámetro | Recomendación | Motivo |
|---|---|---|
| Montaje | Soporte fijo en parabrisas o tablero, centrado; mismo vehículo si se puede | Encuadre repetible |
| Altura | La del parabrisas (≈1.2–1.5 m en pickup). Anotarla | Cambia la escala de los daños |
| Ángulo | Horizontal con leve inclinación hacia abajo; el horizonte en el tercio superior; sin capó en el cuadro | La calzada debe ocupar la mayor parte de la imagen |
| Orientación | Horizontal (apaisado) | Igual que RDD2022 |
| Resolución | 1080p basta; 4K solo si sobra almacenamiento | Se entrena a 640–1280 px |
| Cuadros por segundo | 30 fps (60 si se circula a más de 50 km/h) | Menos desenfoque |
| Velocidad | 20–40 km/h en no pavimentada; hasta 50–60 en pavimentada | Desenfoque por movimiento |
| Estabilización | Activada | — |
| Enfoque y exposición | Bloquear enfoque al infinito si la app lo permite; limpiar el parabrisas | Evita «respirar» del enfoque |
| Luz | Entre 8:00 y 16:00; evitar sol de frente, lluvia y calzada mojada (en la primera campaña) | Sombras largas y reflejos confunden |
| GPS | Registrar traza a 1 Hz con hora, en el mismo teléfono | Sincronización con el video |
| Sentido | Un sentido basta en caminos de un carril; en dos carriles, ambos | Cobertura |
| Bitácora | Fecha, hora, carretera, km inicial/final, clima, operador (rol, no nombre) | Trazabilidad |

**Apps.** Hace falta: (a) video y (b) traza GPX con hora. Opciones: una app de cámara de acción o «dashcam» que
exporte GPX/SRT, o grabar el video con la cámara y la traza con una app de registro GPS (p. ej. OsmAnd, GPSLogger,
Strava). Mapillary también graba secuencias georreferenciadas. **VERIFICAR** disponibilidad y formato de exportación
de cada app en tu teléfono antes de la campaña.

**Sincronización.** Al iniciar, grabar durante 3 segundos la pantalla del GPS mostrando la hora: permite calcular el
desfase exacto entre video y traza (`--desfase-s`).

**Prueba piloto antes de la campaña:** grabar 2 km, extraer fotogramas, abrir el CSV en QGIS y comprobar que los
puntos caen sobre la vía.

## 2. Extraer fotogramas georreferenciados

```bash
pip install -r ml/requirements-ml.txt

# primero en seco: solo calcula qué fotogramas saldrían y escribe frames.csv
python ml/extract_frames.py recorrido01.mp4 recorrido01.gpx --cada-m 5 --dry-run

# real
python ml/extract_frames.py recorrido01.mp4 recorrido01.gpx --cada-m 5 --desfase-s 0 --salida ml/datos/recorrido01
```

- `--cada-m 5`: una foto cada 5 m **de recorrido** (no de tiempo). Si el vehículo se detiene, no se repiten fotos.
- 5 m ≈ 100 fotos por tramo de 500 m. Para etiquetar se puede submuestrear a cada 10–20 m.
- Salida: `frames.csv` (`frame_id, archivo, t_video_s, lat, lon, dist_m`) y `frames/*.jpg`.

## 3. Esquema de clases

Definido en `ml/classes.yaml`. **Dos modelos separados**, uno por superficie.

> **La lista que se usa para etiquetar es [16_LISTA_DE_ETIQUETAS.md](16_LISTA_DE_ETIQUETAS.md)** (generada desde los YAML): nombres exactos, orden,
> la lista para pegar en CVAT y qué código del índice se etiqueta y cuál se anota aparte. Las tablas de abajo son el resumen.

### Pavimentada (compatible con RDD2022)

| id | Clase | RDD2022 | Definición | Severidad baja → alta |
|---|---|---|---|---|
| 0 | grieta_longitudinal | D00 | Paralela al eje | fina < 3 mm → > 10 mm con desprendimiento |
| 1 | grieta_transversal | D10 | Perpendicular al eje | fina → > 10 mm o escalonada |
| 2 | piel_cocodrilo | D20 | Malla de grietas por fatiga | malla incipiente → bloques sueltos, hundimiento |
| 3 | bache | D40 | Cavidad en la carpeta | < 25 mm → > 50 mm o expone la base |

Futuras (cuando haya ≥ 300 ejemplos de cada una): parche deteriorado, desprendimiento, ahuellamiento.

### No pavimentada (sin dataset público: 100 % fotos propias)

| id | Clase | Definición | Severidad baja → alta |
|---|---|---|---|
| 0 | bache (URCI 85) | Depresión en cuenco | depende de profundidad **y** diámetro (tabla B-1) |
| 1 | ahuellamiento (URCI 86) | Depresión en la huella | < 2.5 cm → > 7.5 cm |
| 2 | erosion (no es del URCI) | Surcos/cárcavas por agua sobre la calzada | **sin fuente para la escala**; definición por confirmar |
| 3 | corrugacion (URCI 83) | Ondas transversales (calamina) | < 2.5 cm → > 7.5 cm |
| 4 | drenaje_deficiente (URCI 82) | Cuneta con agua empozada, maleza o escombros, o erosionada | poca agua en cuneta → agua que corre por la calzada |
| 5 | perdida_grava (URCI 87, «agregado suelto») | Agregado suelto y cordones de grava | cordón < 5 cm → > 10 cm |

Las severidades de estas filas (salvo erosión) están copiadas del **TM 5-626, Apéndice B**, que sí se leyó; el detalle y la página de cada una
están en [16](16_LISTA_DE_ETIQUETAS.md). La versión anterior de este cuadro tenía ahuellamiento en 3 y 8 cm, y el bache solo por profundidad; no coincidían con la fuente.
Para pavimentadas los rangos siguen el espíritu del PCI (ASTM D6433), **sin leer** su manual: confirmarlos.

**Lo que una foto frontal no mide bien** y se registra aparte en la inspección: espesor de grava, ancho, pérdida de
bombeo (sección transversal, URCI 81), polvo (URCI 84; se califica manejando a 40 km/h), alcantarillas requeridas.

**Severidad.** En la primera versión el modelo detecta **tipo**, y la severidad se estima por el tamaño de la caja
(regla supuesta en `ml/classes.yaml`). Cuando haya datos, dos mejoras posibles: clases por severidad
(`bache_alta`…) o un segundo modelo de segmentación para medir área.

### Reglas de etiquetado (escribirlas antes de empezar)

- Caja ajustada al daño, sin incluir sombra.
- Solo daños en el carril o calzada propia, hasta unos 15–20 m de la cámara (más lejos no se distinguen).
- Daños contiguos del mismo tipo: una caja si se tocan, dos si hay calzada sana entre ellos.
- Manchas de aceite, sombras, tapas, juntas de puente y parches en buen estado **no** se etiquetan.
- Ante la duda, marca la casilla `dudoso` de la caja (no existe una clase `revisar`); una segunda persona decide antes de exportar y las que sigan dudosas se borran.
- Incluir ~10 % de imágenes **sin daños** (fondos) para reducir falsos positivos.

## 4. Etiquetado

| Herramienta | Notas |
|---|---|
| **CVAT** (cvat.ai, o instalado localmente con Docker) | Pensada para detección; interpolación entre fotogramas; exporta «YOLO 1.1» |
| **Label Studio** (labelstud.io) | Más general; exporta YOLO |

VERIFICAR límites del plan gratuito en línea; ambas pueden instalarse en la PC sin costo.

**Calidad:** dos personas etiquetan las mismas 100 imágenes al inicio y comparan. Si discrepan en más del 20 % de las
cajas, afinar las reglas antes de seguir.

## 5. ¿Cuántas imágenes?

Órdenes de magnitud (**no garantías**; dependen de la variedad de condiciones):

| Etapa | Pavimentada | No pavimentada |
|---|---|---|
| Arranque | RDD2022 (47,420 imágenes) | 800–1,500 imágenes propias etiquetadas |
| Ajuste fino hondureño | 500–1,000 imágenes propias | — |
| Modelo utilizable | + 1,500–3,000 propias | 3,000–5,000 propias |
| Por clase | ≥ 300 cajas (mejor ≥ 1,000) | ídem |

Vale más **variedad** (recorridos, municipios, hora, clima, tipo de suelo) que cantidad del mismo camino.

## 6. Preparar el dataset

```bash
# RDD2022 → YOLO (repetir por país; empezar con India y Japón, visualmente más cercanos que Noruega)
python ml/prepare_dataset.py voc --imagenes RDD2022/India/train/images \
       --anotaciones RDD2022/India/train/annotations/xmls \
       --superficie pavimentada --salida ml/datasets/pavimento_rdd --incluir-vacias

# fotos propias exportadas de CVAT en formato YOLO
python ml/prepare_dataset.py yolo --imagenes export/images --etiquetas export/labels \
       --superficie pavimentada --salida ml/datasets/pavimento_hn --grupo-por-prefijo
```

- RDD2022: descarga desde <https://github.com/sekilab/RoadDamageDetector> (anotaciones PascalVOC; clases D00, D10, D20, D40).
  Estructura comprobada con `Directory_Structure_CRDDC_RDD2022.txt` del registro de Figshare: `RDD2022/<País>/train/{images,annotations/xmls}` y `<País>/test/images` (el test **no** trae anotaciones). Descarga por país (enlaces del README de sekilab; en una prueba dieron 403) o el zip completo de Figshare (~13 GB; India 7,706 y Japón 10,506 imágenes anotadas). Licencia: el README de sekilab dice **CC BY-SA 4.0** para las imágenes (el registro de Figshare no la declara: VERIFICAR); hay que citar a Arya et al. 2022. Si el «compartir igual» alcanza a los pesos entrenados es una pregunta abierta.
- `--grupo-por-prefijo` manda **todo un recorrido** a la misma partición. Sin eso, fotogramas casi idénticos caen en
  entrenamiento y validación, y las métricas salen infladas.
- Conviene reservar además **un municipio entero** que el modelo nunca vea, para la validación final.

## 7. Entrenar

### Hardware

| Opción | Sirve para |
|---|---|
| GPU NVIDIA con ≥ 8 GB de VRAM | Entrenar modelos `s`/`m` a 640 px con comodidad |
| GPU de 4–6 GB | Modelo `n`/`s`, lote 8 |
| **Solo CPU** | **Posible pero lento, con un dataset pequeño.** Ver «Entrenar solo con CPU» más abajo. **No se midió el tiempo real.** |
| Google Colab | La autora ya lo usa para aprender YOLO (11-dic-2026). Hay un cuaderno listo en `ml/colab/entrenar_yolo.ipynb` que guarda todo en Drive. **Plan y cuotas por confirmar** (VERIFICAR); antes se anotó que no era gratuito en su caso |

### Entrenar solo con CPU

Es el camino realista si no hay GPU ni presupuesto. Se entrena **poco, con poco y a propósito pequeño**:

1. **Mide antes de planear.** Prepara 50 imágenes, entrena **1 época** y cronométrala. El tiempo total de un entrenamiento
   se estima como `tiempo de 1 época × (imágenes totales ÷ 50) × épocas`. Con ese número decides si cabe en una noche.
2. **Modelo mínimo:** `yolo11n.pt` (el más pequeño), imagen de **416 px** (320 px para una primera prueba), lote **8**.
3. **Ajuste fino, no entrenamiento desde cero.** Parte de los pesos preentrenados que Ultralytics descarga solo, y congela
   capas con `--congelar 10`: cada época cuesta menos.
4. **Dataset chico y bien etiquetado:** 100 a 300 imágenes propias, **2 o 3 clases** para empezar (p. ej. bache y
   ahuellamiento en no pavimentada). No intentes entrenar con las 47,420 imágenes de RDD2022 en CPU.
5. **Para pavimentadas, no entrenes: usa la inferencia.** Correr un modelo ya entrenado sobre los fotogramas de tu piloto
   sí es razonable en CPU; es entrenar lo que pesa.
6. **Déjalo corriendo de noche,** con el equipo conectado a la corriente, en modo de alto rendimiento y con las demás
   aplicaciones cerradas.
7. **Si se interrumpe,** Ultralytics guarda `last.pt` en cada época (`ml/runs/<nombre>/weights/last.pt`). Continúa con
   `--pesos ml/runs/<nombre>/weights/last.pt` (reinicia el calendario de épocas, pero no pierdes lo aprendido).
8. **Alternativa más liviana:** clasificar el **estado del tramo** (bueno, regular, malo) por imagen en lugar de detectar
   cada daño. Pide menos cómputo y el etiquetado es más rápido (una etiqueta por imagen, sin cuadros). El pipeline actual
   es de detección; el modo de clasificación está pendiente (ver T10 en [09](09_PENDIENTES_Y_PASOS_PC.md)).

```bash
# prueba de tiempo: 1 época, modelo mínimo, solo CPU
python ml/train.py --data ml/datasets/no_pavimentada/data.yaml --modelo yolo11n.pt --epocas 1 --imgsz 416 --lote 8 --dispositivo cpu --nombre prueba_tiempo
# entrenamiento (ajustar épocas según la medición)
python ml/train.py --data ml/datasets/no_pavimentada/data.yaml --modelo yolo11n.pt --epocas 40 --imgsz 416 --lote 8 --dispositivo cpu --congelar 10 --nombre no_pav_cpu
```

### Comandos

```bash
# A) arranque con RDD2022
python ml/train.py --data ml/datasets/pavimento_rdd/data.yaml --modelo yolo11s.pt --nombre pavimento_rdd --epocas 100

# B) ajuste fino con fotos hondureñas, partiendo de A
python ml/train.py --data ml/datasets/pavimento_hn/data.yaml \
       --pesos ml/runs/pavimento_rdd/weights/best.pt --nombre pavimento_hn --epocas 60 --lr0 0.002 --congelar 10

# C) no pavimentada (sin RDD)
python ml/train.py --data ml/datasets/no_pavimentada/data.yaml --modelo yolo11s.pt --nombre no_pav --epocas 150

# prueba rápida sin GPU
python ml/train.py --data ... --modelo yolo11n.pt --epocas 3 --imgsz 416 --lote 8 --dispositivo cpu
```

### Hiperparámetros iniciales

| Parámetro | Inicio | Cuándo cambiar |
|---|---|---|
| Modelo | `yolo11s.pt` (o el equivalente vigente de Ultralytics) | `n` si se va a correr en teléfono; `m` si sobran datos y GPU |
| Tamaño de imagen | 640 | 960–1280 si las grietas finas se pierden (más lento) |
| Épocas | 100 con paciencia 20 | Se detiene solo si no mejora |
| Lote | 16 (o `-1` automático) | Bajar si falta memoria |
| Tasa de aprendizaje | 0.01; **0.002 en ajuste fino** | Bajar si la pérdida oscila |
| Congelar capas | 0; 10 en ajuste fino con pocos datos | — |
| Volteo vertical | Desactivado | Una carretera no aparece de cabeza |

**Licencia.** Ultralytics YOLO es AGPL-3.0: si el sistema se distribuye como producto cerrado o servicio comercial
puede requerir licencia Enterprise. **VERIFICAR** antes de decidir; alternativas permisivas: YOLOX (Apache-2.0), RT-DETR.

## 8. Métricas y criterios de aceptación

Dos niveles. El segundo es el que importa.

**Nivel imagen (lo que reporta el entrenamiento):**

| Métrica | Qué dice | Meta inicial sugerida |
|---|---|---|
| mAP50 | Calidad global de detección | ≥ 0.50 en el conjunto de prueba hondureño |
| Precisión / recall por clase | Falsos positivos / daños no vistos | Recall de bache ≥ 0.70; precisión ≥ 0.60 |
| Matriz de confusión | Qué clases se confunden | Sin confusión sistemática cocodrilo ↔ grietas |

Referencia: en el reto RDD2022 los mejores equipos rondaron F1 ≈ 0.7 con datos multinacionales (cifra de memoria:
VERIFICAR en el artículo). No esperar mucho más con pocos datos locales.

**Nivel tramo (decisión):** ¿el índice calculado con el modelo lleva a la **misma categoría y al mismo tratamiento**
que la inspección de campo? Ver protocolo en [06](06_PILOTOS_Y_VALIDACION.md). Metas sugeridas:

- Misma categoría de condición en ≥ 75 % de los tramos; ningún «bueno» ↔ «muy malo».
- Mismo tratamiento principal en ≥ 70 %.
- Diferencia media del índice ≤ 10 puntos.

Si el nivel imagen es mediocre pero el nivel tramo es bueno, el modelo ya es útil para priorizar.

## 9. Conectar el modelo al sistema

```bash
# con pesos reales
python ml/predict_video.py ml/datos/recorrido01 --pesos ml/runs/pavimento_hn/weights/best.pt --superficie pavimentada

# sin pesos: detecciones simuladas, para probar el flujo completo
python ml/predict_video.py ml/datos/recorrido01 --stub --superficie pavimentada
```

Produce en `ml/datos/recorrido01/resultado/`:

- `detecciones.csv` — cada detección con lat/lon (georreferenciado).
- `inspecciones.csv` y `danos.csv` — **ya en el formato interno**. Copiarlos a `data/real/inspecciones/` y
  `data/real/danos/` (o `--instalar`).

Cómo se agrega (configurable en `ml/classes.yaml → agregacion`, **todo supuesto**):

1. Cada imagen se asigna al tramo más cercano (máx. 25 m).
2. Extensión % de un daño = imágenes del tramo con al menos una detección ÷ imágenes del tramo.
3. Severidad = según el área relativa de la caja más grande.
4. Tramos con menos de 5 imágenes no generan inspección.

Estas reglas son las que hay que **calibrar** con el piloto: ajustar umbral de confianza y la conversión
«% de imágenes» → «extensión» hasta que el índice coincida con el de campo.

**Exportar** para otros entornos: `yolo export model=best.pt format=onnx` (o `tflite` para Android). No probado aquí.

## 10. Mantenimiento del modelo

- Guardar con cada versión: dataset usado, fecha, métricas y commit del código.
- Cada campaña nueva: revisar a mano una muestra de detecciones, corregir y **añadir al dataset** (aprendizaje activo).
- Reentrenar cuando cambie la cámara, el montaje o la región.
- Nunca reemplazar un modelo sin repetir la validación a nivel tramo.

## Problemas frecuentes

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| Puntos fuera de la vía | Desfase video–GPS | Ajustar `--desfase-s`; usar la toma de sincronización |
| Muchos falsos positivos en sombras | Pocas imágenes de fondo | Añadir imágenes sin daño |
| No ve grietas finas | Resolución baja | `--imgsz 960` o más |
| Métricas excelentes, mal en campo | Fuga entre particiones | Usar `--grupo-por-prefijo` y un municipio de reserva |
| Funciona en pavimento, no en tierra | Modelo equivocado | Son dos modelos distintos |
