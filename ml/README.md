# ml/ — visión por computador

Guía completa: [docs/04_GUIA_ENTRENAMIENTO_MODELO.md](../docs/04_GUIA_ENTRENAMIENTO_MODELO.md)

| Archivo | Qué hace | Probado |
|---|---|---|
| `classes.yaml` | Clases por superficie y reglas de agregación (lista de etiquetas legible: [docs/16](../docs/16_LISTA_DE_ETIQUETAS.md)) | Test de coherencia con `condicion.yaml` |
| `geo.py` | Lee GPX/SRT, interpola posición, fotogramas cada X m | Sí (tests) |
| `extract_frames.py` | Video + traza → `frames.csv` + imágenes | `--dry-run` sí; extracción con OpenCV **no** |
| `prepare_dataset.py` | PascalVOC (RDD2022) o YOLO → dataset YOLO con partición | Conversión y partición sí; con RDD2022 real **no** |
| `train.py` | Entrena con Ultralytics; `--proyecto` (dónde guardar) y `--reanudar` (continuar una corrida cortada) | Opciones con tests. Ejecutado de verdad en CPU con 40 imágenes **sintéticas** (11-dic-2026); con GPU y datos reales **no** |
| `rdd.py` | Localiza un país de RDD2022, toma un subconjunto y repara el `data.yaml` | Sí (tests) |
| `empaquetar.py` | Zip solo con el código de `ml/`, para subirlo a Drive (el repo es privado) | Sí (tests) |
| `colab/entrenar_yolo.ipynb` | Cuaderno de Colab: monta Drive, prepara RDD2022, entrena y guarda todo en Drive | Celdas de dataset ejecutadas con datos sintéticos; en Colab real **no** |
| `aggregate.py` | Detecciones → daños por tramo (formato de la app) | Sí (tests) |
| `predict_video.py` | Inferencia + agregación; `--stub` simula detecciones | `--stub` sí; con pesos **no** |

```bash
pip install -r ml/requirements-ml.txt
python ml/extract_frames.py video.mp4 traza.gpx --cada-m 5 --dry-run --salida ml/datos/rec01
python ml/predict_video.py ml/datos/rec01 --stub --superficie pavimentada
```

Datasets, corridas y pesos (`ml/datasets/`, `ml/datos/`, `ml/runs/`, `*.pt`) no se versionan.

## Colab + Drive (para no perder el avance)

El código vive en git; **los datos, fotogramas, etiquetas y pesos viven en tu Drive**, en una carpeta **privada** (nunca compartir el enlace):

```
Mi unidad/TrochaHN_ML/
  codigo/          ml.zip  ← el código de ml/ (el repo es privado y Colab no lo puede clonar)
  videos/          el video y la traza GPS del recorrido piloto (el original pesa mucho: solo el piloto)
  datasets/        datasets ya preparados (.zip, formato YOLO)
  frames/          fotogramas extraídos de tus recorridos
  etiquetas/       exportaciones de CVAT / Label Studio
  runs/            corridas de entrenamiento (last.pt, best.pt, curvas)
  exportaciones/   modelos exportados (ONNX, etc.)
  entrenar_yolo.ipynb
```

- **Actualizar el código en Drive** después de cambiar `ml/`: `python -m ml.empaquetar ml.zip` y reemplaza `codigo/ml.zip`.
- **Cada sesión de Colab** copia el dataset de Drive al disco local de Colab (más rápido que entrenar leyendo de Drive), y las corridas se escriben de vuelta en `runs/`. Si la sesión se corta, `--reanudar` continúa desde `last.pt`.
- **RDD2022 no se guarda en Drive** (el zip completo pesa unos 13 GB; Drive gratis da 15 GB compartidos con Gmail). Solo se guarda el subconjunto ya preparado.
- Los fotogramas propios pueden mostrar personas o placas: difumínalos antes de compartir cualquier cosa (regla 3).

Plan del primer recorrido en camino de tierra y cómo retomar desde otra PC: [docs/18](../docs/18_PRIMER_RECORRIDO_NO_PAVIMENTADO.md).
