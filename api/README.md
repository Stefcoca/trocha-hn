# API local de Trocha HN

Un Worker de Cloudflare que sirve **solo lo que la puerta de publicación dejó listo**. **D12 (15-dic-2026): por ahora ningún dato es público**, así que hoy la API responde «no hay datos publicados». No está desplegada en ningún lado.

## Cómo funciona

```
compartida/ y real/  --(scripts/publicar_api.py --escribir)-->  api/public/data/  --(Worker)-->  /v1/... y /data/...
   datos privados          puerta cerrada por defecto (lista blanca)   publicado.json + archivos      solo lo que está en el registro
```

- `scripts/publicar_api.py` aplica la puerta (`config/publicacion.yaml` + `FUENTE.json`). Sin `--escribir` solo informa qué saldría y por qué no.
- `api/public/data/` la genera la puerta y **no se versiona** (`.gitignore`). Hasta que se corra `--escribir` esa carpeta no existe.
- El Worker no tiene datos propios. Todo pasa por él (`run_worker_first`); un archivo que esté en la carpeta pero no figure en `publicado.json` responde 404.

## Rutas

| Ruta | Qué devuelve |
|---|---|
| `GET /v1` | estado (`sin_generar`, `sin_datos_publicados` o `con_datos`) y lista de rutas |
| `GET /v1/datasets` | datasets publicados, cada uno con fuente, licencia, atribución, avisos de uso, tamaño y sha256 |
| `GET /v1/datasets/{carpeta}/{dataset}` | un dataset; `descarga` apunta a su archivo |
| `GET /data/publicado.json` | el registro completo |
| `GET /data/{carpeta}/{dataset}/{archivo}` | el archivo, solo si el registro lo lista |

Solo GET/HEAD/OPTIONS. CORS abierto (los datos publicados son públicos por definición).

## Probar

```bash
cd api && node --test test/worker.test.mjs          # 9 pruebas, sin red y con datos sintéticos
pytest tests/test_api_worker.py -q                  # une la puerta de Python con el Worker (se salta si no hay Node)
```

Ver el Worker en el navegador (opcional; baja `wrangler` de npm):

```bash
python scripts/publicar_api.py --escribir           # crea api/public/data/publicado.json (vacío por D12)
cd api && npx wrangler@4.160.0 dev                  # http://localhost:8787/v1
```

Usa `wrangler@4.160.0` y no la última versión: la última exige Node 22.19 o más y esta PC tiene 22.14. Al terminar, apaga el servidor (Ctrl+C).

## Qué se probó y qué falta (VERIFICAR)

- **Probado (16-dic-2026, wrangler 4.160.0):** `wrangler dev` arranca con este `wrangler.toml` y `run_worker_first = true` funciona: un archivo suelto en `public/data` que no figura en `publicado.json` responde 404. No se vio ningún aviso por `preview_urls`, pero tampoco se comprobó su efecto, porque no se desplegó nada. Repetir si cambia la versión de wrangler.
- Con `run_worker_first` cada solicitud cuenta contra el límite diario del plan gratis de Workers (el prototipo servía los archivos estáticos sin contarlos). Los límites exactos del plan están por verificar.
- Ningún despliegue: `workers_dev = false` y no hay script `deploy`. Publicar es decisión de la autora, después de preguntar al equipo de Earth Engine (D8) y de marcar datasets como publicables (D12).

## Qué quedó fuera del prototipo «Datos Clima HN v0.2»

`/unidades` por municipio (cuando haya COD-AB publicable, D6), `/indicadores`, `/similares` y `/embeddings` (esperan el proyecto de Google Cloud no comercial), `/servicios` (duplica las escuelas y comunidades de Trocha; licencia ODbL, D10/D11). El código de ese prototipo está en la carpeta de datos (`_administrativo/`), fuera del repo.

Licencia del código: Apache 2.0 (ver `../LICENSE`).
