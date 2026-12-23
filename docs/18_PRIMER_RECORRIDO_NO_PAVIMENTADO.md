# 18 · Primer recorrido en camino no pavimentado y primer entrenamiento

> **Estado honesto (11-dic-2026).** Hoy **no existe ningún modelo útil** y **no hay fotos ni video de campo** de caminos de tierra.
> Lo que sí está hecho y probado: el pipeline `ml/` corre de punta a punta **en CPU con 40 imágenes sintéticas**, y hay un
> cuaderno de Colab que guarda todo en Drive (probado solo con datos sintéticos; **no** en Colab real ni con GPU).
> Este documento es el plan para el primer recorrido de la autora (prevista para un fin de semana, sin fecha fija) y la forma de retomarlo
> **desde cualquier PC**. Todo lo que dice «meta» o «cifra» es un punto de partida, no un valor validado.

## Para qué

Para los caminos de tierra **no existe un dataset público**: el modelo se aprende solo con fotogramas propios etiquetados.
RDD2022 (pavimento de otros países) solo sirvió para comprobar que el pipeline funciona. Con **un recorrido piloto de ~2 km**
se puede obtener un primer conjunto pequeño (la guía [04](04_GUIA_ENTRENAMIENTO_MODELO.md) habla de 100 a 300 imágenes y 2 o 3 clases
para empezar) y un primer modelo **de demostración**. No generalizará: es un solo camino, una sola luz, un solo operador.

## Dónde vive cada cosa (nada importante queda solo en una PC)

| Qué | Dónde | Nota |
|---|---|---|
| Código (`ml/`, cuaderno, docs) | **Git**, repositorio privado, rama `ml/colab-drive-entrenamiento` | Colab no puede clonar un repo privado: recibe el código por `codigo/ml.zip` |
| Video, fotogramas, etiquetas, datasets, pesos | **Drive**: carpeta privada `TrochaHN_ML/` (`videos/`, `frames/`, `etiquetas/`, `datasets/`, `runs/`, `exportaciones/`, `codigo/`) | Nunca compartir el enlace (regla 3) |
| Cuaderno de entrenamiento | `ml/colab/entrenar_yolo.ipynb` (git) y copia en `TrochaHN_ML/entrenar_yolo.ipynb` (Drive) | Si cambia el código: `python -m ml.empaquetar ml.zip` y reemplazar `codigo/ml.zip` |
| **Datos reales, `.env`, llaves** | **Nunca en git** | `ml/datos/`, `ml/datasets/`, `ml/runs/` y `*.pt` ya están en `.gitignore` |

El video original pesa mucho y Drive gratis da 15 GB compartidos con Gmail: sube **el piloto** (unos 2 km) y no más; si falta espacio,
sube solo los fotogramas. **Ojo con la privacidad:** los fotogramas pueden mostrar personas y placas; difumínalos antes de compartir nada.

## Antes de salir

El protocolo completo está en [04 · §1](04_GUIA_ENTRENAMIENTO_MODELO.md#1-protocolo-de-captura-con-celular) y la hoja imprimible en
[15 · Hoja de campo para entrenar el modelo](15_HOJA_DE_CAMPO_ENTRENAMIENTO.html). Resumen de lo que más pesa:

- [ ] Celular en soporte fijo, **horizontal**, 1080p a 30 fps, estabilización activada, sin capó en el cuadro; anotar la altura del soporte.
- [ ] **Traza GPS a 1 Hz con hora, en el mismo teléfono** (`.gpx`). Sin traza no se pueden asignar daños a tramos.
- [ ] Al empezar, grabar **3 segundos de la pantalla del GPS con la hora** (para calcular el desfase video ↔ traza).
- [ ] 20 a 40 km/h, entre las 8:00 y las 16:00, sin sol de frente ni calzada mojada; parabrisas limpio.
- [ ] Bitácora: fecha, hora, camino, km inicial y final, clima, rol del operador (no el nombre).
- [ ] **Prueba corta antes** (2 km): extraer fotogramas y abrir el CSV en QGIS; los puntos deben caer sobre la vía.
- [ ] Verificar que las apps de GPS y de cámara exporten lo que se necesita en **tu** teléfono (la guía lo marca como VERIFICAR).

## Con iPhone (16 Pro): video y traza GPS por separado

La app Cámara del iPhone guarda el video, pero **no el recorrido** (como mucho un solo punto de ubicación; VERIFICAR en el video propio). Se graban dos cosas a la vez y `ml/extract_frames.py` las une por la hora:

1. **Video:** app Cámara.
2. **Traza `.gpx`:** una app de registro que corra en segundo plano. Candidatas (VERIFICAR en la App Store y en el teléfono): **Open GPX Tracker** (gratuita, código abierto; la primera a probar), Gaia GPS o Strava (revisar si exportan `.gpx` desde el iPhone; Strava lo hace desde la web). QField no sirve para esto: guarda la traza en una capa de GeoPackage, no en `.gpx`.

**Ajustes antes de salir**

- [ ] Ajustes → Privacidad y seguridad → Localización → app de traza: **«Siempre»** y **«Ubicación precisa»** (con otra opción, la traza se corta al abrir la Cámara).
- [ ] **Modo de bajo consumo apagado** (puede frenar la app en segundo plano).
- [ ] Ajustes → Cámara → Grabar video: **1080p HD a 30 fps**.
- [ ] Ajustes → Cámara → Formatos: **«Más compatible»** (H.264); el formato de alta eficiencia (HEVC) puede dar problemas en OpenCV (VERIFICAR).
- [ ] Ajustes → Cámara → Conservar ajustes: activado.
- [ ] Cámara principal (1x), horizontal, en soporte fijo; mantener pulsado sobre el camino para **fijar enfoque y exposición**; teléfono cargado o conectado.

**Sincronizar video y traza** (lo que más afecta el resultado; el código supone que el segundo 0 del video es el primer punto del GPX):

- *Simple:* iniciar la traza primero, anotar la hora y luego grabar. Si pasaron 20 s: `--desfase-s 20`.
- *Respaldo:* al empezar, grabar 3 s de la pantalla de la app de traza con la hora visible, para calcular el desfase después si se olvidó anotarlo.

**Qué esperar del GPS:** bajo árboles y en camino rural el error típico es de varios metros (VERIFICAR en el recorrido). A 30 km/h, un punto por segundo es una posición cada ~8 m, así que fotogramas cada 5 m quedan más finos que el GPS: sirve para ubicar el daño en el tramo, no para medirlo al metro.

**Prueba corta (2 minutos) antes del recorrido:** grabar video y traza juntos, exportar el `.gpx`, comprobar que tiene puntos con hora y que cubre todo el video, y correr `extract_frames.py --dry-run`. Pendiente (no construido): un script que calcule el desfase solo a partir de la hora de creación del video y la del primer punto del GPX.

## Después del recorrido

| Paso | Qué | Estado |
|---|---|---|
| 1 | Subir video y traza a `TrochaHN_ML/videos/` (copia fuera de la PC) y a `ml/datos/recorrido_01/` en la PC donde se procese | Manual |
| 2 | Extraer fotogramas cada ~5 m con `ml/extract_frames.py` (primero `--dry-run`) | La extracción real con OpenCV **nunca se ha probado con un video real** |
| 3 | **Etiquetar** 150 a 300 fotogramas con la lista de [16](16_LISTA_DE_ETIQUETAS.md) (2 o 3 clases, p. ej. bache y ahuellamiento; ~10 % sin daño), con una herramienta **local** | Trabajo de la autora; medir el tiempo con las primeras 30 |
| 4 | `ml/prepare_dataset.py yolo … --superficie no_pavimentada --grupo-por-prefijo` y subir el `.zip` a `datasets/` | Hecho para RDD2022; falta la partición por segmentos (ver abajo) |
| 5 | Entrenar en Colab a partir de pesos preentrenados, con pocas imágenes y `--congelar 10` | El cuaderno hoy solo prepara RDD2022; falta el modo «dataset propio» |
| 6 | Evaluar en los segmentos reservados, a ojo y con métricas | Con 1 solo recorrido, es una demostración, no una validación |

## Lo que falta construir (pendiente, no hecho)

1. **Partición por segmentos.** Con un solo video, `--grupo-por-prefijo` manda **todos** los fotogramas a la misma partición; sin esa opción,
   fotogramas casi idénticos caen en entrenamiento y prueba y las métricas salen infladas. Hay que nombrar los fotogramas con el segmento
   (p. ej. cada 250 m) y reservar los últimos para prueba. Se agrega a `extract_frames.py` con su test cuando exista el video.
2. **Modo «dataset propio» en el cuaderno** (cargar el `.zip` de `datasets/` sin pasar por RDD2022).
3. **Modo sin GPS** (un fotograma cada X segundos, sin coordenadas), por si el recorrido no tiene traza: sirve para ver detecciones, no para asignarlas a tramos.
4. **Idea, no probada:** SAM como ayuda para etiquetar (un clic propone el contorno). Sobre caminos de tierra, de bajo contraste, puede fallar: hay que medirlo.

## Retomar en otra PC

1. `git clone` del repositorio privado (necesita tu acceso a GitHub) y `git checkout ml/colab-drive-entrenamiento`.
2. `pip install -r requirements.txt` y `pip install -r ml/requirements-ml.txt`; `pytest tests/test_ml.py -q` debe pasar.
3. Datos y pesos: desde **Drive** (web o Google Drive para escritorio), carpeta `TrochaHN_ML/`. Los datos reales **no** vienen con el repo.
4. Entrenar: abrir `TrochaHN_ML/entrenar_yolo.ipynb` con Colab (GPU T4). No hace falta la PC.

## Decisiones abiertas (de la autora)

- **Plan de Colab** vigente y sus cuotas (VERIFICAR); la guía 04 anotaba que no era gratuito en su caso.
- **Licencias:** Ultralytics YOLO es AGPL-3.0 y el proyecto quiere ser abierto (VERIFICAR); RDD2022 es CC BY-SA 4.0 según sekilab y Figshare no declara licencia (VERIFICAR): ¿alcanza a los pesos entrenados con esas imágenes?
- **Clases** con las que se empieza y **herramienta de etiquetado** local (no usar servicios que publiquen el dataset).
- **Cloudflare R2** como segundo almacén: hoy no está activado en la cuenta; se decidió empezar solo con Drive.
