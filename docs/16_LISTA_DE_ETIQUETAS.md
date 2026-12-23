<!-- GENERADO por scripts/render_docs.py — no editar a mano; editar el YAML y regenerar -->


# 16 · Lista de etiquetas para entrenar el modelo

Qué se etiqueta, con qué nombre exacto y en qué orden. Sale de dos archivos que **deben coincidir**: `config/condicion.yaml` (los códigos de daño que el índice entiende) y `ml/classes.yaml` (las clases que el modelo aprende). Un test falla si una clase del modelo no tiene peso en el índice.

> **Estado honesto.** Los nombres y las definiciones salen de los YAML; los rangos de severidad son **orientativos, sin validar** contra ASTM D6433 ni TM 5-626. Los pesos del índice son supuestos. **No hay modelo entrenado ni imágenes etiquetadas todavía.**

## Reglas que no se rompen

1. **Se crean las etiquetas en este orden y con estos nombres exactos.** CVAT exporta YOLO numerando por el orden de las etiquetas del proyecto; si el orden cambia, los números no coinciden con `ml/classes.yaml`.
2. **Un proyecto de CVAT por superficie.** Pavimentada y no pavimentada son dos modelos y **los números no se comparten**: `bache` es 3 en pavimentada y 0 en no pavimentada. No mezclar sus etiquetas ni sus carpetas.
3. **Se etiqueta el tipo de daño, no la severidad.** En la primera versión la severidad se estima por el tamaño de la caja (`ml/classes.yaml: agregacion`, supuesto). La severidad se anota en la hoja de campo, no en CVAT.
4. **No existe la etiqueta `revisar`.** Si hay duda, se marca la casilla `dudoso` y una segunda persona decide **antes de exportar**; las cajas que sigan dudosas se borran.
5. **Imágenes sin daño** (~10 %): se suben sin ninguna caja. Entran al entrenamiento con `--incluir-vacias`.
6. Todo lo demás (sombras, manchas, tapas, juntas de puente, parches en buen estado) **no se etiqueta**.

## No pavimentada (la que se entrena primero)

Modelo: `danos_no_pavimentada` · origen: No existe dataset público equivalente: 100 % fotos propias etiquetadas

### A. Etiquetas a crear (en este orden)

| N.º | Etiqueta | Código URCI | Qué se marca | Baja | Media | Alta | Severidad: estado y fuente |
|---|---|---|---|---|---|---|---|
| 0 | `bache` | 85 | Depresión en forma de cuenco en la superficie, normalmente de menos de 1 m de diámetro (TM 5-626, B-6). Con o sin agua. | profundidad 1.5–5 cm con diámetro < 0.6 m; o 5–10 cm con diámetro < 0.3 m | 1.5–5 cm con diámetro > 0.6 m; 5–10 cm con diámetro 0.3–0.6 m; o > 10 cm con diámetro < 0.3 m | 5–10 cm con diámetro > 0.6 m; o > 10 cm con diámetro > 0.3 m | **referenciado** · usace_tm_5_626, Apéndice B-6 y tabla B-1 (pág. B-4) |
| 1 | `ahuellamiento` | 86 | Depresión de la superficie en la huella de la rueda, paralela al eje (TM 5-626, B-7). Por deformación permanente de alguna capa o de la subrasante. | < 2.5 cm de profundidad | 2.5–7.5 cm | > 7.5 cm | **referenciado** · usace_tm_5_626, Apéndice B-7 (pág. B-4) |
| 2 | `erosion` | no es del URCI | Surcos o cárcavas hechos por el agua que corre SOBRE la calzada (lavado). El Tomo 4 la lista entre los deterioros de la calzada natural y la describe como «surcos perpendiculares al eje»; su dirección exacta está por confirmar. | surcos < 5 cm | 5–15 cm | cárcavas > 15 cm o que cortan el paso | **supuesto** · hn_manual_carreteras, Tomo 4, Cap. I – 402 a 403 (PDF 411): solo nombra el deterioro. La escala de severidad NO sale de ninguna fuente leída. |
| 3 | `corrugacion` | 83 | Crestas y valles muy juntos, a intervalos regulares, perpendiculares al sentido del tránsito (calamina). Se forman en cuestas, curvas y zonas de aceleración o frenado (TM 5-626, B-4). | < 2.5 cm de profundidad | 2.5–7.5 cm | > 7.5 cm | **referenciado** · usace_tm_5_626, Apéndice B-4 (pág. B-1) |
| 4 | `drenaje_deficiente` | 82 | Cunetas y alcantarillas que no conducen el agua por mal estado o forma: agua empozada, cuneta con maleza o escombros, cuneta erosionada hacia el hombro o la calzada (TM 5-626, B-3). | poca agua empozada o huellas de empozamiento en la cuneta; maleza o escombros | agua empozada sobre la calzada; maleza o escombros; cuneta erosionada hacia el hombro o la calzada | mucha agua empozada; agua que cruza o corre por la calzada; maleza o escombros; cuneta erosionada | **referenciado** · usace_tm_5_626, Apéndice B-3 (págs. B-1 y B-3) |
| 5 | `perdida_grava` | 87 | Agregado suelto sobre la calzada o el hombro; el tránsito lo corre fuera de la huella y forma cordones (bermas) en el centro o en el borde (TM 5-626, B-8: «loose aggregate»). También se marca la grava ausente con la subrasante visible. | agregado suelto, o cordón de < 5 cm de alto en el hombro o zona poco transitada | cordón de 5–10 cm; suele haber muchos finos sobre la calzada | cordón de > 10 cm | **referenciado** · usace_tm_5_626, Apéndice B-8 (págs. B-4 y B-5) |

- `bache`: La severidad depende de profundidad Y diámetro (TM 5-626, tabla B-1). Si pasa de 1 m de diámetro, el URCI divide su área entre 7 y la cuenta como esa cantidad de baches. Menos de 1.5 cm de profundidad no está en la tabla.
- `perdida_grava`: La escala sale de la altura del cordón (URCI). «Subrasante visible» NO es parte de la definición del URCI: se agregó de la versión anterior de este archivo y queda sin escala de fuente.

_Severidades de bache, ahuellamiento, corrugación, drenaje, agregado suelto, sección transversal y polvo copiadas del TM 5-626, Apéndice B (leído). Las curvas de deducción (Apéndice C) NO están leídas ni implementadas. La severidad de erosión no tiene fuente._

### B. Los códigos del índice y cómo se captura cada uno

| Código en `condicion.yaml` | Peso (supuesto) | Cómo entra al sistema |
|---|---|---|
| `bache` · Baches | 0.8 | **Etiqueta 0** (caja en la imagen) |
| `ahuellamiento` · Ahuellamiento / roderas | 0.7 | **Etiqueta 1** (caja en la imagen) |
| `erosion` · Erosión / lavado de la calzada (cárcavas) | 0.9 | **Etiqueta 2** (caja en la imagen) |
| `corrugacion` · Corrugaciones (calamina) | 0.4 | **Etiqueta 3** (caja en la imagen) |
| `seccion_transversal` · Pérdida de bombeo / sección transversal | 0.6 | **Se mide o anota aparte** en la hoja de campo; una foto de frente no lo ve bien |
| `drenaje_deficiente` · Drenaje lateral deficiente (cunetas) | 0.7 | **Etiqueta 4** (caja en la imagen) |
| `perdida_grava` · Pérdida de grava / agregado suelto | 0.6 | **Etiqueta 5** (caja en la imagen) |
| `polvo` · Polvo | 0.1 | **Se mide o anota aparte** en la hoja de campo; una foto de frente no lo ve bien |

Todos los códigos del índice tienen una forma de captura definida.

#### Los daños del URCI que se califican en campo, no con caja

**`seccion_transversal`** (URCI 81) · Calzada sin bombeo suficiente para llevar el agua a las cunetas (en curvas con peralte no se usa bombeo). TM 5-626, B-2.  
Baja: poca agua empozada sobre la calzada; calzada completamente plana · Media: agua empozada moderada; calzada en forma de artesa · Alta: mucha agua empozada; depresiones fuertes  
Cómo lo mide el URCI: Metros lineales por unidad de muestra, a lo largo del eje, de un borde de hombro al otro.  
Por qué no es etiqueta: El bombeo y la planitud se ven en una sección transversal, no en una foto frontal. El agua empozada sí se ve, y entonces se marca como bache o drenaje_deficiente según dónde esté.  
Fuente: usace_tm_5_626, Apéndice B-2 (pág. B-1)

**`polvo`** (URCI 84) · Polvo que levanta el tránsito al pasar; es un peligro para los vehículos que siguen o adelantan (TM 5-626, B-5).  
Baja: polvo fino que no tapa la visibilidad · Media: nube moderada que tapa en parte la visibilidad y obliga a bajar la velocidad · Alta: nube muy espesa que tapa casi toda la visibilidad y obliga a reducir mucho la velocidad o parar  
Cómo lo mide el URCI: Se maneja a 40 km/h y se mira la nube de polvo; una sola calificación por unidad de muestra. No se mide en densidad. Descuento fijo: baja 2, media 4, alta 15 puntos (figura C-4).  
Por qué no es etiqueta: Es un fenómeno de movimiento, no una forma fija en un fotograma. Se califica al recorrer el tramo.  
Fuente: usace_tm_5_626, Apéndice B-5 (pág. B-4) y C-4 (pág. C-3)

### C. Lista para pegar en CVAT (Proyecto → Etiquetas → pestaña «Raw»)

Sin probar en CVAT: si el formato cambió en su versión, crear las etiquetas a mano **en el mismo orden**.

```json
[
 {
  "name": "bache",
  "color": "#d62728",
  "type": "rectangle",
  "attributes": [
   {
    "name": "dudoso",
    "input_type": "checkbox",
    "mutable": true,
    "values": [
     "false"
    ],
    "default_value": "false"
   }
  ]
 },
 {
  "name": "ahuellamiento",
  "color": "#1f77b4",
  "type": "rectangle",
  "attributes": [
   {
    "name": "dudoso",
    "input_type": "checkbox",
    "mutable": true,
    "values": [
     "false"
    ],
    "default_value": "false"
   }
  ]
 },
 {
  "name": "erosion",
  "color": "#8c564b",
  "type": "rectangle",
  "attributes": [
   {
    "name": "dudoso",
    "input_type": "checkbox",
    "mutable": true,
    "values": [
     "false"
    ],
    "default_value": "false"
   }
  ]
 },
 {
  "name": "corrugacion",
  "color": "#ff7f0e",
  "type": "rectangle",
  "attributes": [
   {
    "name": "dudoso",
    "input_type": "checkbox",
    "mutable": true,
    "values": [
     "false"
    ],
    "default_value": "false"
   }
  ]
 },
 {
  "name": "drenaje_deficiente",
  "color": "#2ca02c",
  "type": "rectangle",
  "attributes": [
   {
    "name": "dudoso",
    "input_type": "checkbox",
    "mutable": true,
    "values": [
     "false"
    ],
    "default_value": "false"
   }
  ]
 },
 {
  "name": "perdida_grava",
  "color": "#9467bd",
  "type": "rectangle",
  "attributes": [
   {
    "name": "dudoso",
    "input_type": "checkbox",
    "mutable": true,
    "values": [
     "false"
    ],
    "default_value": "false"
   }
  ]
 }
]
```

## Pavimentada

Modelo: `danos_pavimento` · origen: RDD2022 (clases D00, D10, D20, D40) + ajuste fino con fotos hondureñas

### A. Etiquetas a crear (en este orden)

| N.º | Etiqueta | RDD2022 | Qué se marca | Baja | Media | Alta | Severidad: estado y fuente |
|---|---|---|---|---|---|---|---|
| 0 | `grieta_longitudinal` | D00 | Grieta paralela al eje de la vía (incluye junta longitudinal abierta). | fina, < 3 mm, sin ramificar | 3–10 mm o con ramificaciones leves | > 10 mm, con desprendimiento de bordes | sin fuente indicada |
| 1 | `grieta_transversal` | D10 | Grieta perpendicular al eje. | fina, < 3 mm | 3–10 mm | > 10 mm o escalonada | sin fuente indicada |
| 2 | `piel_cocodrilo` | D20 | Malla de grietas interconectadas (fatiga), normalmente en las huellas. | malla incipiente, bloques grandes | malla definida, bloques < 30 cm | bloques sueltos, bombeo de finos o hundimiento | sin fuente indicada |
| 3 | `bache` | D40 | Pérdida localizada de la capa de rodadura que deja una cavidad. | < 25 mm de profundidad o < 30 cm de diámetro | 25–50 mm | > 50 mm o expone la base | sin fuente indicada |

_Los umbrales en mm siguen el espíritu del manual de daños del PCI; confirmar contra ASTM D6433 antes de usarlos en campo._

### B. Los códigos del índice y cómo se captura cada uno

| Código en `condicion.yaml` | Peso (supuesto) | Cómo entra al sistema |
|---|---|---|
| `grieta_longitudinal` · Grieta longitudinal | 0.35 | **Etiqueta 0** (caja en la imagen) |
| `grieta_transversal` · Grieta transversal | 0.35 | **Etiqueta 1** (caja en la imagen) |
| `piel_cocodrilo` · Piel de cocodrilo (fatiga) | 1.0 | **Etiqueta 2** (caja en la imagen) |
| `bache` · Bache | 1.2 | **Etiqueta 3** (caja en la imagen) |
| `ahuellamiento` · Ahuellamiento | 0.7 | Clase futura: se etiqueta cuando haya ≥ 300 ejemplos propios |
| `desprendimiento` · Desprendimiento / peladura | 0.5 | Clase futura: se etiqueta cuando haya ≥ 300 ejemplos propios |
| `parche_deteriorado` · Parche deteriorado | 0.3 | Clase futura: se etiqueta cuando haya ≥ 300 ejemplos propios |

Todos los códigos del índice tienen una forma de captura definida.

### C. Lista para pegar en CVAT (Proyecto → Etiquetas → pestaña «Raw»)

Sin probar en CVAT: si el formato cambió en su versión, crear las etiquetas a mano **en el mismo orden**.

```json
[
 {
  "name": "grieta_longitudinal",
  "color": "#d62728",
  "type": "rectangle",
  "attributes": [
   {
    "name": "dudoso",
    "input_type": "checkbox",
    "mutable": true,
    "values": [
     "false"
    ],
    "default_value": "false"
   }
  ]
 },
 {
  "name": "grieta_transversal",
  "color": "#1f77b4",
  "type": "rectangle",
  "attributes": [
   {
    "name": "dudoso",
    "input_type": "checkbox",
    "mutable": true,
    "values": [
     "false"
    ],
    "default_value": "false"
   }
  ]
 },
 {
  "name": "piel_cocodrilo",
  "color": "#8c564b",
  "type": "rectangle",
  "attributes": [
   {
    "name": "dudoso",
    "input_type": "checkbox",
    "mutable": true,
    "values": [
     "false"
    ],
    "default_value": "false"
   }
  ]
 },
 {
  "name": "bache",
  "color": "#ff7f0e",
  "type": "rectangle",
  "attributes": [
   {
    "name": "dudoso",
    "input_type": "checkbox",
    "mutable": true,
    "values": [
     "false"
    ],
    "default_value": "false"
   }
  ]
 }
]
```

## Cómo distinguir las que se confunden (no pavimentada)

Criterio de trabajo propuesto para la autora; **no viene de PCI ni de URCI** y hay que contrastarlo con las primeras 100 imágenes.

| Duda | Cómo decidir |
|---|---|
| bache vs ahuellamiento | TM 5-626: el bache es una depresión en cuenco (normalmente de menos de 1 m de diámetro); la rodera es una depresión en la huella de la rueda, paralela al eje. Una cavidad dentro de una rodera es un bache aparte. |
| corrugacion | TM 5-626: crestas y valles juntos y regulares, perpendiculares al tránsito. Una sola ondulación suelta no es corrugación. |
| drenaje_deficiente vs bache | Agua empozada sobre la CALZADA dentro de una depresión es bache; agua empozada o maleza en la CUNETA, o agua que cruza la calzada, es drenaje deficiente (TM 5-626, B-3). |
| perdida_grava | TM 5-626, B-8: agregado suelto y cordones de grava en el centro o el borde. La grava ausente con la tierra a la vista quedó bajo esta etiqueta por la versión anterior de `classes.yaml`; no tiene escala de fuente. |
| erosion vs ahuellamiento / drenaje_deficiente | POR CONFIRMAR con la autora. La erosión no es un daño del URCI: viene del Tomo 4, que la describe como «surcos perpendiculares al eje» (PDF 411), mientras `classes.yaml` la define como lavado de la calzada por el agua. Hasta aclararlo, etiquetar solo surcos de agua claros sobre la calzada y marcar `dudoso` en el resto. |

## Orden de trabajo

1. Crear el proyecto de CVAT con la lista de la sección C.
2. Dos personas etiquetan las mismas 100 imágenes; si discrepan en más del 20 % de las cajas, se afinan las reglas de arriba **antes** de seguir.
3. Exportar en «YOLO 1.1» y convertir con `ml/prepare_dataset.py yolo ... --grupo-por-prefijo`.
4. Comprobar que `names` en el `data.yaml` generado coincide con la tabla A. Si no, no entrenar.
5. Contar cajas por etiqueta. Menos de ~300 en una clase: no esperar que la aprenda (cifra de la guía, no validada).

## Qué no cubre esta lista

- La **inspección asistida** de la app (`marcas.json`) guarda tipo y severidad **por fotograma, sin caja**. Sirve para el índice y para un modelo de clasificación por imagen; **no** sirve tal cual para entrenar detección.
- `espesor_grava_cm`, ancho, sección transversal, polvo y alcantarillas requeridas se anotan en campo (hoja de campo, sección 6).
- Origen de cada regla de agregación: `ml/classes.yaml: agregacion`, todo supuesto.
