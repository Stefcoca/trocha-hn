# 06 · Pilotos y validación

Cómo **demostrar** que el sistema funciona (o dónde no), y cómo crecer con colaboradores sin perder calidad.

Principio: se publica la **concordancia completa, incluidos los errores**. Un método que muestra sus fallas es más
creíble ante una municipalidad o un financiador que uno que solo muestra aciertos.

> Los umbrales de este documento (porcentajes de concordancia, tamaños de muestra) son **propuestas de partida**,
> no estándares. Ajustarlos y dejar constancia de por qué.

## 1. Puntos experimentales: campo tradicional vs. modelo

### Diseño

| Elemento | Propuesta |
|---|---|
| Unidad | El tramo (500 m) |
| Muestra | 40–60 tramos por superficie, **estratificados**: bueno / regular / malo / muy malo, y por zona (valle, ladera) |
| Método A (referencia) | Inspección a pie con formato de daños (tipo, severidad, extensión), por un ingeniero o técnico capacitado |
| Método B (evaluado) | Video + modelo + agregación (`ml/predict_video.py`) |
| Independencia | Quien inspecciona a pie **no ve** el resultado del modelo, y viceversa |
| Simultaneidad | A y B la misma semana (una lluvia cambia un camino de tierra) |
| Repetibilidad | 10 tramos inspeccionados por **dos** inspectores distintos, y grabados **dos** veces |

La repetibilidad importa: si dos ingenieros discrepan entre sí en el 25 % de los tramos, no se le puede pedir al
modelo más que eso.

### Qué se mide

**Viabilidad técnica**

| Métrica | Cómo | Referencia propuesta |
|---|---|---|
| Concordancia de categoría | % de tramos con la misma categoría; kappa de Cohen ponderado | ≥ 75 %; kappa ≥ 0.6 |
| Errores graves | Tramos «bueno» ↔ «malo/muy malo» | 0 tolerados sin explicación |
| Error del índice | Media y desviación de (índice B − índice A); gráfico de dispersión | Sesgo ≤ 5; error absoluto medio ≤ 10 |
| Concordancia de tratamiento | % con el mismo tratamiento principal | ≥ 70 % |
| Concordancia de ranking | Correlación de Spearman entre prioridades; solapamiento del top 20 % | ρ ≥ 0.8 |
| Por tipo de daño | Precisión y recall por clase, a nivel tramo | Reportar todos |
| Repetibilidad | Concordancia A–A y B–B | Reportar; B–B debería ser ≥ A–A |
| Cobertura | % de tramos con suficientes imágenes | ≥ 95 % |

**Viabilidad operativa**

- Km inspeccionados por día y por persona (A vs. B).
- Horas de procesamiento por km (extracción, inferencia, revisión).
- % de recorridos que hubo que repetir, y por qué (GPS, luz, lluvia).
- Equipo mínimo que funcionó (teléfono, soporte, PC).

**Viabilidad económica**

- Costo por km de A y de B: personal, vehículo, combustible, equipo, etiquetado (amortizado), cómputo.
- Punto de equilibrio: a partir de cuántos km/año conviene B.
- Costo de **no** inspeccionar (lo que hoy ocurre en la mayoría de la red rural).

**Viabilidad institucional**

- ¿Un técnico municipal pudo capturar y cargar datos tras una capacitación corta? ¿Cuánto tardó?
- ¿La corporación municipal entendió y aceptó el ranking? ¿Qué objetó?
- ¿Quién mantiene el sistema cuando termine el piloto? ¿Con qué presupuesto?
- ¿Encaja con los formatos que pide la SIT / la DGIP? (VERIFICAR requisitos vigentes)

### Informe del piloto (plantilla)

1. Zona, fechas, equipo (roles), condiciones.
2. Muestra: cómo se eligió, cuántos tramos por estrato.
3. Resultados: tabla de concordancia, matriz de confusión de categorías, dispersión del índice.
4. **Lista de discrepancias**, tramo por tramo, con foto y causa probable (sombra, charco, vegetación, daño no visible desde el vehículo, error del inspector…).
5. Qué se cambió a raíz de los errores (umbral, regla de agregación, reetiquetado).
6. Costos y tiempos.
7. Conclusión honesta: para qué sirve ya y para qué todavía no.
8. Datos y código para reproducirlo (agregados; sin imágenes con personas identificables).

## 2. Validación de los otros módulos

| Módulo | Cómo validarlo |
|---|---|
| Costos | Comparar el costo estimado con 5–10 contratos reales ejecutados; reportar el error % |
| Beneficiarios | Contrastar con el padrón o censo de 3–5 comunidades; recorrer y confirmar qué camino usan |
| Tiempos de viaje | Medir con GPS 10 trayectos reales y compararlos |
| Riesgo climático | Superponer los cortes y derrumbes registrados en los últimos inviernos: ¿cayeron en tramos de riesgo alto? |
| Tamizaje ambiental | Revisar 10 tramos con un especialista y la Tabla de Categorización vigente |
| Priorización | Taller: mostrar el top 20 a técnicos locales **sin** el puntaje; pedirles su orden; comparar |
| Vulnerabilidad | Correlacionar con el IDH municipal (PNUD) e INFORM 2018; explicar los municipios que más difieren |

## 3. Colaboradores: crecer por etapas

Más imágenes de más lugares mejoran el modelo, **solo si** mantienen la calidad. No abrir la convocatoria antes de tiempo.

```mermaid
flowchart LR
  E1[Etapa 1<br/>Piloto propio] --> E2[Etapa 2<br/>Colaboradores de confianza]
  E2 --> E3[Etapa 3<br/>Convocatoria abierta<br/>con filtro de calidad]
```

| Etapa | Quién | Condición para pasar a la siguiente |
|---|---|---|
| **1. Piloto propio** | Tú, con tu vehículo y protocolo | Protocolo escrito y probado; primer modelo validado a nivel tramo; flujo de carga estable |
| **2. Colaboradores de confianza** | 3–10 personas conocidas (técnicos municipales, colegas, estudiantes) capacitadas en persona | Sus datos pasan el control de calidad sin retrabajo; el modelo mejora o se mantiene al sumar sus zonas; guía de captura entendible sin ti |
| **3. Convocatoria abierta** | Cualquiera, **solo** con filtro automático y revisión | — |

### Requisitos previos a abrir (etapa 3)

- [ ] **Filtro de calidad automático**: rechaza videos sin GPS, de noche, verticales, con velocidad excesiva, con puntos fuera de la red, o con el capó ocupando la imagen.
- [ ] **Difuminado de rostros y placas** antes de almacenar o compartir cualquier imagen (existen modelos abiertos para ello; evaluar y probar uno — VERIFICAR opciones y licencias).
- [ ] **Términos de uso** aceptados por quien aporta: cesión o licencia de las imágenes, para qué se usarán, que no habrá pago salvo que se diga, cómo retirar un aporte.
- [ ] **Revisión humana** de una muestra de cada colaborador nuevo.
- [ ] **Identificación de procedencia** de cada imagen (colaborador, fecha, dispositivo) para poder retirar un lote defectuoso.
- [ ] **Canal de reporte** para pedir el retiro de una imagen.

### Sesgo de cobertura

Los colaboradores graban donde viven y por donde circulan: cabeceras, caminos transitables, zonas con señal.
**Los caminos peores y más aislados —los que más importan— son los que menos se graban.**

- Mantener y publicar un **mapa de cobertura**: tramos inspeccionados, fecha de la última inspección, método.
- En la app, un tramo sin inspección **no** recibe un índice inventado: aparece como «sin dato» y se lista aparte.
- Reportar siempre «% de la red inspeccionada» junto a cualquier ranking.
- Campañas dirigidas (propias o pagadas) para los huecos de cobertura.
- No comparar municipios por «km en mal estado» si su cobertura es distinta.

## 4. Privacidad y seguridad

| Tema | Práctica |
|---|---|
| Rostros y placas | Difuminar antes de almacenar a largo plazo o compartir |
| Viviendas | No publicar imágenes de interiores de propiedades; recortar si es necesario |
| Trazas GPS de colaboradores | Recortar los primeros y últimos 200–500 m (suelen ser su casa); no publicar trazas individuales |
| Datos de hogares o personas | **Nunca** se publican; solo agregados por comunidad, tramo o municipio |
| Datos de productores (café, etc.) | Sensibles: usar agregados por aldea |
| Infraestructura sensible | Evaluar antes de publicar ubicación detallada de puentes críticos o instalaciones |
| Seguridad del operador | No grabar en zonas de riesgo; no viajar solo; avisar la ruta; la autoridad local debe saber del levantamiento |
| Credenciales | Ninguna en el repositorio (`.env` está excluido) |
| Respaldo | Los datos reales no están en git: respaldarlos aparte, cifrados |

**Marco legal de protección de datos en Honduras: VERIFICAR.** Lo encontrado al preparar esta base (búsqueda web,
noviembre de 2026): no se halló evidencia de una ley general de protección de datos personales **aprobada**; existe un
anteproyecto promovido por el IAIP desde hace años y notas de prensa de octubre de 2026 sobre un proyecto presentado
al Congreso Nacional. Aplican al menos la garantía constitucional de hábeas data y la Ley de Transparencia y Acceso a
la Información Pública (conocimiento general, no confirmado). **Consultar con un abogado antes de recolectar o
publicar imágenes a escala.**

## 5. Código abierto y datos

| Qué | Se publica | Notas |
|---|---|---|
| Código | Sí | Apache 2.0 |
| Documentación y metodología | Sí | CC BY 4.0 |
| Datos de maqueta | Sí | Son ficticios |
| Configuración (pesos, reglas) | Sí | Es parte del método; los costos reales de un cliente pueden ser reservados |
| Datos reales levantados | **No** | Son de quien los levantó |
| Datos de terceros | No se redistribuyen | Conservan su licencia; enlazar a la fuente. OSM: ODbL (atribución y compartir igual) — VERIFICAR alcance |
| Pesos del modelo | A decidir | Si se entrenó con RDD2022, revisar su licencia; con Ultralytics, la AGPL |
| Resultados del piloto | Sí, agregados | Incluidos los errores |

## 6. Qué decirle a una municipalidad

- Qué hace: ordena los tramos por necesidad e importancia y muestra qué alcanza con el presupuesto.
- Qué no hace: no diseña, no sustituye al ingeniero, no decide.
- Qué necesita de ellos: acceso a sus datos, un técnico contraparte, validar los pesos.
- Qué reciben: su red inventariada, un ranking explicable y los datos para defender una solicitud de fondos.
- Qué es incierto todavía: lo que diga el informe del piloto.
