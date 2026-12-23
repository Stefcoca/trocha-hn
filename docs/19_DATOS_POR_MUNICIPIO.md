# 19 · Dónde viven los datos de cada municipio

> Decisión de la autora (14-dic-2026): los datos reales viven **fuera del repo**, en una carpeta con una subcarpeta por municipio, y se respaldan en un Drive privado.
> Motivo: la prueba de Lepaterique ya pesa cerca de 900 MB y un segundo municipio no debe mezclarse con el primero ni terminar en git (regla 3 de `CLAUDE.md`).

## Cómo se configura

En `.env` (que git ignora):

```
DATOS_DIR=D:/TrochaHN_Datos        # carpeta fuera del repo
MUNICIPIO=lepaterique              # minúsculas, números, - y _ (nada de espacios, tildes ni rutas)
```

La app lee entonces `D:/TrochaHN_Datos/lepaterique/`. Con `DATOS_DIR` vacío todo sigue como antes: `data/real/` y `data/local/` dentro del repo.
Cambiar de municipio es cambiar `MUNICIPIO` y reiniciar.

## Qué hay dentro de la carpeta de un municipio

```
<DATOS_DIR>/<municipio>/
├── real/            los datasets reales: red_vial/, escuelas/, dem/, ...  (misma estructura que data/real/, ver docs/11 y docs/12)
├── local/           estado que escribe la app: proyectos, evidencia, aprobaciones de puertas
├── crudo/           lo que entrega cada fuente tal cual (caché; se puede volver a bajar; no se respalda)      [docs/20, fase 1]
├── campo/           lo propio e insustituible: inspecciones, videos, evidencia (esto SÍ se respalda)          [docs/20, fase 1]
├── manifiesto.json  qué hay en real/, su fuente y su sha256; lo escribe `python scripts/manifiesto.py --escribir`
├── registro_carreteras.csv   qué vía de OSM tiene cada código LEP-### (D2); lo mantiene `scripts/adquirir.py`; NO se puede regenerar: se respalda
└── municipio.yaml   (opcional) identidad del lugar y valores que pisan a config/general.yaml
<DATOS_DIR>/compartida/   lo público a nivel país (COD-AB, DEM, WorldPop…), hermana de las carpetas de municipios
```

`python scripts/manifiesto.py --crear-carpetas` crea las carpetas que falten sin tocar las existentes. Las carpetas nuevas están vacías hasta que las fases siguientes de
`docs/20` las llenen; **todavía no se movió nada** de `real/`.
En `municipio.yaml`, `red` pisa a `general.yaml`; `id`, `nombre`, `departamento`, `codigo_cod_ab` (texto de 4 dígitos entre comillas), `osm_relacion`, `punto_focal` y
`fuentes` describen al lugar y no se mezclan con ese archivo (cada parámetro de `fuentes` declara `estado` y `fuente`).

`data/sample/` (la maqueta ficticia) y `data/catalog/` (el catálogo de fuentes) **no se mueven**: son del repo, no de un municipio.

## `municipio.yaml`: lo que cambia de un lugar a otro

Hoy el origen de la red (la cabecera o mercado hacia el que se calcula el árbol de dependencia) está en `config/general.yaml` y es el de Lepaterique.
Para otro municipio se declara en su propio `municipio.yaml`; lo que no se declare se hereda de `general.yaml`, con su `estado` y `fuente`:

```yaml
red:
  origen:
    nombre: "Cabecera de <municipio> (punto a confirmar en campo)"
    lon: -87.0000
    lat: 14.0000
```

Solo pisa valores de `general.yaml`; los demás YAML de `config/` (costos, umbrales, ciclos) son comunes a todos los municipios. Valores que sí deban variar por lugar
se añaden a este archivo con la misma regla: declarar `estado` y `fuente`.

## Respaldo

La carpeta de datos no está en git. Se respalda copiándola a una carpeta **privada** de Drive (sin compartir). Los datos de hogares o personas no se
suben; solo agregados por comunidad o municipio. La matriz INFORM Honduras no se redistribuye.

## Hecho y probado / pendiente

- **Hecho y probado** (`tests/test_datos_municipio.py`, 17 casos): rutas de `real/` y `local/` por municipio, que dos municipios no se mezclen, rechazo de nombres
  inválidos (`../x`, mayúsculas, espacios), `municipio.yaml` que pisa solo lo que declara, y la ruta que muestra la pestaña Datos.
- **Hecho sin probar con un segundo municipio real:** el script `importar_inform_honduras.py` (`gee_dem.py`, `gee_tramo_stats.py` y `open_meteo_lluvia.py` se retiraron el 16-dic-2026) ahora
  escriben en la carpeta del municipio activo; no se ejecutaron contra otro lugar.
- **Pendiente:** la selección de municipio es por `.env` y requiere reiniciar; no hay selector en la interfaz. Los nombres de proyecto y de
  tramo (`LEP-031-04000`) todavía llevan el prefijo del primer caso y no se generan por municipio.
