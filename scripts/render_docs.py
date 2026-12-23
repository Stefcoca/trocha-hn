#!/usr/bin/env python
"""Genera la documentación que debe coincidir EXACTAMENTE con los archivos máquina:

  docs/02_CATALOGO_DATOS.md              ← data/catalog/datasets.yaml
  docs/03_NORMATIVAS_Y_METODOLOGIAS.md   ← data/catalog/normativas.yaml + trazabilidad de config/
  docs/07_PREGUNTAS_ABIERTAS.md          ← todos los bloques `estado: supuesto|referenciado|decision_usuaria` de config/
  docs/16_LISTA_DE_ETIQUETAS.md          ← ml/classes.yaml cruzado con los códigos de config/condicion.yaml

Uso:  python scripts/render_docs.py        (volver a ejecutar cada vez que se edite un YAML)
No editar esos tres .md a mano: se sobrescriben. tests/test_docs.py comprueba que estén al día.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402

from app.config import cargar_config  # noqa: E402
from app.norms import registry  # noqa: E402

AVISO = "<!-- GENERADO por scripts/render_docs.py — no editar a mano; editar el YAML y regenerar -->\n\n"


def _url(u):
    return f"<{u}>" if u else "—"


def catalogo() -> str:
    cat = yaml.safe_load((ROOT / "data/catalog/datasets.yaml").read_text(encoding="utf-8"))
    internos = {d["id"]: d for d in cat["internos"]}
    L = [AVISO, "# 02 · Catálogo de datos\n",
         "Qué datos necesita el sistema, **de dónde salen, cómo pedirlos y en qué formato dejarlos**. "
         "La versión que lee la app es `data/catalog/datasets.yaml`; este documento se genera desde ahí.\n",
         "## Cómo leer este catálogo\n",
         "- **Datasets internos** (parte A): los archivos que la app lee. Hoy todos son **MAQUETA** (`data/sample/`). "
         "Cuando pongas uno real en `data/real/<dataset>/`, la app lo valida y lo usa (pantalla *Datos y normativas*).",
         "- **Fuentes** (parte B): de dónde sale cada dato en el mundo real, con alternativa internacional.",
         "- **Google Earth Engine** (parte C): atajo para lluvia, relieve, cobertura y población sin descargar rásters.",
         "- **Prioridad**: *imprescindible* = sin esto el módulo no dice nada real; *deseable* = mejora el análisis.\n",
         "### Qué significa «verificación»\n",
         "Esta base se preparó en noviembre de 2026 con búsquedas web, **sin poder abrir los sitios** (el entorno de trabajo "
         "no tenía salida a esos dominios). Por eso cada fuente dice una de tres cosas:\n",
         "| Marca | Significa |", "|---|---|",
         "| `encontrado_en_busqueda` | El nombre o la URL apareció en resultados de búsqueda. No se abrió la página. |",
         "| `conocimiento_general` | Dato ampliamente conocido, no comprobado en esta sesión (se indica la confianza). |",
         "| `VERIFICAR` | No se pudo confirmar. Es una pista, no un hecho. |\n",
         "**Antes de citar cualquier fuente en un informe, ábrela desde tu PC y confírmala.**\n",
         "### Sistemas de coordenadas (CRS)\n",
         "El formato interno es **EPSG:4326** (lat/lon WGS84). La ingesta reproyecta sola si el archivo trae su `.prj`. "
         "Códigos confirmados en la base EPSG (cuál usa cada institución hay que verlo en su `.prj`: VERIFICAR):\n",
         "| EPSG | Nombre | Cuándo aparece |", "|---|---|---|",
         "| 4326 | WGS 84 geográficas | GPS, OSM, productos globales |",
         "| 32616 | WGS 84 / UTM 16N | Casi todo Honduras (oeste de 84°W). Es el CRS métrico de la app |",
         "| 32617 | WGS 84 / UTM 17N | Extremo oriental (parte de Gracias a Dios) |",
         "| 26716 | NAD27 / UTM 16N | Cartografía antigua (hojas 1:50,000). Confundirlo con WGS84 desplaza ~200 m |",
         "| 31970 | SIRGAS 2000 / UTM 16N | Equivalente práctico a WGS84 para este uso |\n",
         "No se pudo confirmar cuál es el marco geodésico oficial vigente de Honduras ni la existencia de una realización "
         "nacional de SIRGAS: **VERIFICAR** con el Instituto de la Propiedad.\n",
         "---\n", "## A. Datasets internos (lo que la app lee)\n",
         "| Dataset | Geometría | Módulos | Archivo de maqueta | Carpeta para el dato real |", "|---|---|---|---|---|"]
    for d in cat["internos"]:
        i = d["interno"]
        L.append(f"| `{d['id']}`{' *(opcional)*' if d.get('opcional') else ''} | {i.get('geometria') or 'tabla'} | {', '.join(d['modulos'])} | "
                 f"`data/sample/{i['archivo']}` | `data/real/{d['id']}/` |")
    L.append("\n### Esquema mínimo de columnas\n")
    L.append("Columnas con `?` son opcionales. Si tu archivo usa otros nombres, decláralo en `config/mapeo_columnas.yaml`.\n")
    for d in cat["internos"]:
        L.append(f"#### `{d['id']}` — {d['nombre']}\n")
        if d.get("nota"):
            L.append(f"> {d['nota']}\n")
        cols = d["interno"].get("columnas") or {}
        if cols:
            L += ["| Columna | Tipo | Valores permitidos | Descripción |", "|---|---|---|---|"]
            for k, v in cols.items():
                L.append(f"| `{k}`{'' if v.get('requerido', True) else '?'} | {v.get('tipo', 'str')}{' (único)' if v.get('unico') else ''} | "
                         f"{', '.join(map(str, v['valores'])) if v.get('valores') else '—'} | {v.get('descripcion', '')} |")
            L.append("")
    L += ["---\n", "## B. Fuentes: de dónde sale cada dato\n"]
    for prioridad in ("imprescindible", "deseable"):
        L.append(f"### Prioridad: {prioridad}\n")
        for f in (x for x in cat["fuentes"] if x["prioridad"] == prioridad):
            destinos = ", ".join(f"`{a}`" for a in f["alimenta"])
            L += [f"#### {f['nombre']}\n",
                  f"- **Alimenta:** {destinos} · **Módulos:** {', '.join(f['modulos'])}",
                  f"- **Fuente oficial:** {f['oficial']['institucion']}",
                  f"- **Cómo obtenerlo:** {' '.join(f['oficial']['como'].split())}",
                  f"- **Enlace:** {_url(f['oficial'].get('url'))}",
                  f"- **Verificación:** {f['oficial']['verificacion']}"]
            if f["alternativas"]:
                L.append("- **Alternativas:**")
                L += [f"  - {a['nombre']} — {_url(a.get('url'))} · _{a['verificacion']}_" for a in f["alternativas"]]
            L += [f"- **Formato:** {f['formato']} · **Escala/resolución:** {f['escala']}",
                  f"- **Licencia / restricciones:** {f['licencia']}",
                  f"- **Notas:** {f['notas']}",
                  "- **Estado en el sistema:** " + ("MAQUETA (hay datos ficticios de ejemplo)" if any(a in internos and not internos[a].get("opcional") for a in f["alimenta"]) else "sin maqueta (insumo externo o configuración)"), ""]
    g = cat["gee"]
    L += ["---\n", "## C. Google Earth Engine (GEE)\n",
          "GEE ya aloja casi todas las fuentes satelitales y climáticas de la parte B. **Hoy ningún script de este repositorio las consulta para "
          "estadísticas por tramo:** `scripts/gee_tramo_stats.py` (nunca corrido con credenciales) se retiró el 16-dic-2026 porque la lluvia es del "
          "entorno (la vía), no del tramo; la produce el adaptador `open_meteo_lluvia`.\n",
          "**Cómo se genera hoy la lluvia (la app nunca llama a nada en vivo):**\n",
          "```text", "python scripts/adquirir.py --solo open_meteo_lluvia    → real/estadisticas_tramo/ (lluvia por vía)", "```\n",
          "Pendiente, bosque, agua, población y NDVI por tramo siguen sin productor: esperan un adaptador de Earth Engine (fase 3 de "
          "`docs/20_ARQUITECTURA_DE_DATOS.md`) y un proyecto de Google Cloud registrado como no comercial. "
          "**Las llamadas reales a GEE nunca se han probado con credenciales.**\n",
          f"**Licencia y costos.** {' '.join(g['licencia'].split())}\n", f"_Verificación: {g['verificacion_licencia']}_\n",
          "| Colección (ID) | Tema | Para qué aquí | Banda | Resolución | Verificación |", "|---|---|---|---|---|---|"]
    L += [f"| `{c['id']}` | {c['tema']} | {c['uso']} | {c['banda']} | {c['resolucion']} | {c['verificacion']} |" for c in g["colecciones"]]
    L += ["", f"**Límites de la imagen satelital.** {' '.join(g['limites'].split())}\n"]
    return "\n".join(L)


def normativas() -> str:
    norm = registry.normativas()
    traz = registry.trazabilidad()
    por_fuente: dict[str, list] = {}
    for t in traz:
        if t["fuente"]:
            por_fuente.setdefault(t["fuente"], []).append(t)
    L = [AVISO, "# 03 · Normativas y metodologías\n",
         "Marco normativo y metodológico aplicable, y **qué regla de la app se apoya en qué documento**. "
         "La versión máquina es `data/catalog/normativas.yaml`.\n",
         "## Lo que hay que tener claro\n",
         "1. **Ningún número de `config/` fue copiado de una norma.** La app cita en qué documento *debería* apoyarse cada "
         "regla; sustituir el valor exige leer el documento. Por eso casi todo figura como `supuesto`.",
         "2. **No se leyó ningún documento completo.** Se confirmó su existencia por búsqueda web (títulos, extractos). "
         "La vigencia legal no se comprobó.",
         "3. Estados posibles de un parámetro: `supuesto` (valor de relleno), `referenciado` (el concepto viene del documento "
         "citado, el valor no), `decision_usuaria` (no es técnico).\n",
         f"Resumen de `config/` hoy: " + ", ".join(f"**{sum(1 for t in traz if t['estado'] == s)}** {s}" for s in sorted(registry.ESTADOS_VALIDOS)) + ".\n",
         "## Documentos\n"]
    for ambito in dict.fromkeys(n["ambito"] for n in norm):
        L.append(f"### {ambito}\n")
        for n in (x for x in norm if x["ambito"] == ambito):
            L += [f"#### {n['nombre']}\n", f"- **Qué es:** {' '.join(n['que_es'].split())}",
                  f"- **Para qué se usa aquí:** {n['uso_en_sistema']}", f"- **Dónde conseguirlo:** {n['donde']}",
                  f"- **Estado de verificación:** {n['verificacion']}"]
            usos = por_fuente.get(n["id"], [])
            if usos:
                L.append("- **Parámetros de la app que lo citan:** " + "; ".join(f"`{u['ruta']}` ({u['estado']})" for u in usos))
            L.append(f"- **Id en el sistema:** `{n['id']}`\n")
    L += ["## Tabla de trazabilidad (regla → fuente)\n",
          "Cada fila es un bloque de `config/`. Es la misma tabla que muestra la app en *Datos y normativas*.\n",
          "| Parámetro (`archivo.ruta`) | Elemento | Estado | Fuente |", "|---|---|---|---|"]
    L += [f"| `{t['ruta']}` | {t['elemento']} | {t['estado']} | {t['fuente_nombre'] or '— (sin fuente)'} |" for t in traz]
    L += ["", "## Cómo pasar un parámetro de «supuesto» a fundamentado\n",
          "1. Conseguir y leer el documento (columna *Dónde conseguirlo*).",
          "2. Editar el valor en `config/<archivo>.yaml`, poner `estado: referenciado`, `fuente: <id>` y en `nota` la página o tabla exacta.",
          "3. `python scripts/render_docs.py` y `pytest` (hay un test que falla si una fuente citada no existe).",
          "4. Si el valor viene de un taller o decisión institucional, dejar `estado: decision_usuaria` y anotar quién y cuándo.\n"]
    return "\n".join(L)


PREGUNTAS = {
    "general": "Red, áreas de influencia y velocidades",
    "condicion": "Índice de condición",
    "tratamientos": "Tratamientos, reglas y costos",
    "priorizacion": "Priorización de tramos",
    "clima": "Riesgo climático",
    "ambiente": "Tamizaje ambiental",
    "economia": "Evaluación económica",
    "ciclo": "Ciclo del proyecto",
    "vulnerabilidad": "Vulnerabilidad municipal",
    "clasificacion_vial": "Clasificación de la red vial",
    "mantenimiento": "Mantenimiento (régimen y ciclos)",
    "criterios_normativos": "Criterios que varían según la fuente (balasto y conformación)",
    "variables_proyecto": "Variables de un punto de estudio (ficha de generalidades)",
    "terreno": "Perfil del terreno (muestreo del DEM y umbrales de pendiente)",
    "evidencia": "Evidencia en video (registro y extracción de fotogramas)",
    "servicios_zona": "Análisis de la zona (servicios y tiempos máximos por la red)",
    "secciones_tipicas": "Secciones típicas del camino sobre el terreno (medidas del Manual y supuestos de cuneta y taludes)",
    "fuentes_ee": "Capas de Earth Engine (cobertura del suelo y pérdida de bosque)",
}


def _pregunta(t: dict, cfg: dict) -> str:
    """Redacta la pregunta para un revisor externo a partir del bloque de config."""
    ruta, el = t["ruta"], t["elemento"]
    nodo = cfg
    try:
        for parte in ruta.replace("]", "").replace("[", ".").split("."):
            if isinstance(nodo, list):
                nodo = next(x for x in nodo if isinstance(x, dict) and str(x.get("id")) == parte) if not parte.isdigit() else nodo[int(parte)]
            else:
                nodo = nodo[parte]
    except (KeyError, StopIteration, IndexError, TypeError):
        nodo = {}
    if "costo_unitario" in nodo:
        return f"¿Cuál es un costo unitario realista para **{el}** en Honduras hoy? La maqueta usa L {nodo['costo_unitario']:,.0f} por {nodo['unidad']} (inventado). ¿Varía por región o por acceso a bancos de material?"
    if "indicador" in nodo and "peso" in nodo:
        return f"¿Es razonable que **{el}** pese {nodo['peso']} de 100 al priorizar tramos? ¿Falta o sobra este criterio?"
    if "campo" in nodo and "sentido" in nodo:
        return f"¿**{el}** es un buen indicador de vulnerabilidad municipal y existe el dato por municipio? ¿Es adecuado su peso ({nodo['peso']} dentro de su dimensión)?"
    if "indicadores" in nodo:
        return f"¿La dimensión **{el}** debe pesar {nodo['peso']} de 100 en el índice de vulnerabilidad? ¿Sus indicadores son los correctos?"
    if isinstance(nodo.get("categorias"), list) and nodo["categorias"] and "tpd_min" in nodo["categorias"][0]:
        return ("¿Siguen vigentes los rangos de vehículos diarios por categoría vial del Decreto 173 / Tomo 3 (1996)? ¿Se aplican al TPDA "
                "actual o al proyectado a 10 años? ¿Cómo se trata el valor exacto en el límite entre dos categorías?")
    if ruta == "variables_proyecto":
        return ("¿Es correcta esta lista de variables por punto de estudio (identificación, localización, vía, terreno, clima y ambiente, beneficiarios, condición y gestión)? "
                "¿Cuáles deben ser obligatorias, cuáles faltan y cuáles sobran? ¿Qué variables debe llenar una persona y cuáles deben salir solas de la geometría o del video?")
    if ruta == "terreno.muestreo":
        return (f"El perfil del terreno se muestrea cada {nodo.get('paso_m')} m, se suaviza con una ventana de {nodo.get('ventana_suavizado_m')} m y se ignoran variaciones menores de "
                f"{nodo.get('umbral_ruido_desnivel_m')} m al sumar el desnivel (valores de trabajo). ¿Son adecuados para el DEM que se va a usar (resolución y error vertical) y para caminos rurales angostos?")
    if ruta == "evidencia.extraccion":
        return (f"Se extrae un fotograma cada {nodo.get('cada_m_defecto')} m de recorrido y se asigna a un tramo solo si cae a menos de {nodo.get('distancia_max_a_via_m')} m del eje (valores de trabajo). "
                "¿Qué separación entre fotogramas y qué tolerancia son razonables con GPS de celular (5 a 10 m de error) y para detectar baches, ahuellamiento y erosión?")
    if ruta == "evidencia.inspeccion_asistida":
        return (f"Un tramo recibe inspección por fotogramas solo si una persona revisó al menos {nodo.get('fotogramas_minimos_por_tramo')} de sus fotogramas; la extensión de cada daño se estima como el % de fotogramas "
                f"revisados donde se marcó y la severidad del tramo es la «{nodo.get('severidad_agregada')}» marcada. ¿Son razonables el mínimo, ese proxy de extensión y esa regla de severidad frente a una inspección de campo?")
    if ruta.startswith("servicios_zona.servicios"):
        return (f"¿Es razonable que **{el}** quede a no más de {nodo.get('umbral_tiempo_min'):g} minutos por la red desde cada comunidad? El valor es de maqueta, sin referencia: "
                "¿qué tiempo máximo aplica SEDUC, SESAL, la municipalidad o la propia comunidad para este servicio en caminos rurales, y debe medirse en condiciones normales o con lluvia?")
    if ruta == "evidencia.registro":
        return ("¿Qué datos de procedencia debe exigir el registro de un video (quién lo grabó, fecha, condiciones, consentimiento si es de otra persona)? "
                f"Se avisa si la traza queda a más de {nodo.get('distancia_max_traza_a_proyecto_m')} m del proyecto. ¿Es razonable ese límite?")
    if ruta.startswith("terreno.umbrales"):
        return (f"¿Es correcto usar una pendiente de {nodo.get('pendiente_pct')} % como referencia para «{el}»? Se tomó del manual citado; ¿es lo que aplica la práctica de la SIT en caminos no pavimentados? "
                "Se muestra solo como referencia: no decide por sí sola un tratamiento.")
    if ruta.endswith("perfil_activo"):
        if nodo.get("valor"):
            return (f"Por ahora la app usa la fuente **{nodo['valor']}** para el balasto y la conformación (decisión provisional de la ingeniera, no validada). "
                    "¿Es esa la especificación que aplica hoy la SIT a los caminos no pavimentados, o rige el pliego de 2022 o el Tomo 5 de 1996? Las otras fuentes se siguen mostrando como contraste.")
        return ("¿Qué especificación aplica hoy la SIT al balasto y a la conformación de caminos no pavimentados: el pliego de 2022, el Tomo 5 de 1996 o el manual SIECA de 2023? "
                "Mientras no se decida, la app evalúa contra las tres y no declara ninguna ganadora.")
    if "criterios" in nodo and "nombre" in nodo:
        return (f"¿Los valores de **{el}** coinciden con el documento original y es esa la especificación vigente? "
                "Cuando las fuentes discrepan (índice de plasticidad, CBR, finos, densidad, bombeo), ¿cuál debe regir?")
    if "regimen" in nodo and "ciclo_anios" in nodo:
        ciclo = nodo["ciclo_anios"]
        extra = (f"La maqueta usa cada {ciclo:g} año(s) (valor de relleno). ¿Cuál es la vida útil real con lluvia y tránsito agrícola pesado?"
                 if ciclo else "La maqueta lo trata como obra de capital, fuera de la conservación.")
        return f"¿Qué régimen (rutinario, periódico o capital) y qué ciclo corresponden a **{el}** en la práctica de la SIT y de las municipalidades? {extra}"
    if "por_tipo_obra" in nodo:
        return ("¿La ruta de trámite ambiental del Tomo 8 (mantenimiento vs. construcción/rehabilitación) sigue vigente con el SINEIA actual? "
                "¿Qué actividades de camino no pavimentado (reconformación, regravado, estabilización) cuentan como mantenimiento?")
    if isinstance(nodo, dict) and "id_ee" in nodo:
        return (f"Para la capa de Earth Engine **{el}** (`{nodo['id_ee']}`): ¿es la fuente adecuada para caminos rurales de Honduras, sigue vigente esa versión y qué licencia y atribución "
                f"exige para publicar un derivado? Verificar contra el catálogo de Earth Engine antes de pasar de `supuesto`.")
    if "cambio_lluvia_extrema_pct" in nodo:
        return f"Para **{el}**: ¿qué cambio (%) de lluvia extrema y anual corresponde a la zona de estudio según CMIP6? La maqueta usa {nodo['cambio_lluvia_extrema_pct']:+} % y {nodo['cambio_lluvia_anual_pct']:+} % (ilustrativos)."
    return f"**{el}** — ¿son correctos estos valores y supuestos para Honduras?"


def preguntas() -> str:
    cfg = cargar_config()
    traz = registry.trazabilidad(cfg)
    L = [AVISO, "# 07 · Preguntas abiertas para revisión profesional\n",
         "Todo lo que el sistema **supone** hoy, redactado como preguntas para que ingenieros viales, economistas, "
         "ambientalistas, hidrólogos y técnicos municipales lo revisen. Se genera desde los campos `estado` de `config/*.yaml`: "
         "si una pregunta se responde, se cambia el YAML y esta lista se acorta sola.\n",
         f"Hoy hay **{len(traz)}** bloques por validar: " + ", ".join(f"{sum(1 for t in traz if t['estado'] == s)} `{s}`" for s in sorted(registry.ESTADOS_VALIDOS)) + ".\n",
         "## Cómo usar esta lista\n",
         "- Enviar a cada revisor solo su sección. Pedir: valor recomendado, **fuente** y rango razonable.",
         "- Registrar la respuesta en la `nota` del YAML (quién, cuándo, documento) y cambiar `estado`.",
         "- Lo que nadie pueda fundamentar se queda como `supuesto` y **visible** en la app: es preferible a aparentar certeza.\n",
         "## Preguntas de fondo (no salen de un número)\n",
         "1. ¿El **tramo de 500 m** es la unidad adecuada para la gestión municipal, o conviene 1 km / tramos homogéneos?",
         "2. ¿El índice de condición simplificado es aceptable como primer paso, o debe implementarse PCI (ASTM D6433) y URCI completos desde el inicio?",
         "3. ¿Debe la priorización **multiplicar** por la necesidad (como hoy) o usar suma ponderada pura? ¿Debe incluir la relación beneficio/costo como criterio?",
         "4. ¿Quién debe fijar los pesos: un panel técnico (AHP), la corporación municipal, o ambos?",
         "5. ¿La vulnerabilidad municipal debe agregarse con media ponderada o geométrica? ¿Qué pasa con municipios sin dato?",
         "6. ¿Qué tasa social de descuento y qué horizonte exige hoy la DGIP/SEFIN?",
         "7. ¿Qué categoría ambiental asigna la Tabla de Categorización vigente al mantenimiento, la rehabilitación y el mejoramiento de caminos?",
         "8. ¿Cómo debe tratarse un tramo **sin inspección**: excluirlo, o darle una necesidad intermedia (como hoy)?\n"]
    for archivo, titulo in PREGUNTAS.items():
        items = [t for t in traz if t["ruta"].split(".")[0].split("[")[0] == archivo]
        if not items:
            continue
        L += [f"## {titulo}\n", f"_Archivo: `config/{archivo}.yaml`_\n"]
        for t in items:
            L.append(f"- [ ] {_pregunta(t, cfg)}  ")
            extra = f"`{t['ruta']}` · estado: **{t['estado']}**" + (f" · referencia: {t['fuente_nombre']}" if t["fuente_nombre"] else " · sin fuente")
            L.append(f"  {extra}" + (f"  \n  _Nota actual: {' '.join(t['nota'].split())}_" if t["nota"] else ""))
        L.append("")
    return "\n".join(L)


COLORES_ETIQUETA = ["#d62728", "#1f77b4", "#8c564b", "#ff7f0e", "#2ca02c", "#9467bd", "#e377c2", "#17becf"]
# Cómo distinguir clases que se confunden. Se apoya en el TM 5-626 (Apéndice B) donde lo dice; lo demás está marcado.
CONFUSIONES = [
    ("bache vs ahuellamiento", "TM 5-626: el bache es una depresión en cuenco (normalmente de menos de 1 m de diámetro); la rodera es una depresión en la huella de la rueda, paralela al eje. Una cavidad dentro de una rodera es un bache aparte."),
    ("corrugacion", "TM 5-626: crestas y valles juntos y regulares, perpendiculares al tránsito. Una sola ondulación suelta no es corrugación."),
    ("drenaje_deficiente vs bache", "Agua empozada sobre la CALZADA dentro de una depresión es bache; agua empozada o maleza en la CUNETA, o agua que cruza la calzada, es drenaje deficiente (TM 5-626, B-3)."),
    ("perdida_grava", "TM 5-626, B-8: agregado suelto y cordones de grava en el centro o el borde. La grava ausente con la tierra a la vista quedó bajo esta etiqueta por la versión anterior de `classes.yaml`; no tiene escala de fuente."),
    ("erosion vs ahuellamiento / drenaje_deficiente", "POR CONFIRMAR con la autora. La erosión no es un daño del URCI: viene del Tomo 4, que la describe como «surcos perpendiculares al eje» (PDF 411), mientras `classes.yaml` la define como lavado de la calzada por el agua. Hasta aclararlo, etiquetar solo surcos de agua claros sobre la calzada y marcar `dudoso` en el resto."),
]


def etiquetas() -> str:
    """Lista única de etiquetas para entrenar: cruza los códigos de config/condicion.yaml con las clases de ml/classes.yaml."""
    cl = yaml.safe_load((ROOT / "ml/classes.yaml").read_text(encoding="utf-8"))
    cond = yaml.safe_load((ROOT / "config/condicion.yaml").read_text(encoding="utf-8"))
    L = [AVISO, "# 16 · Lista de etiquetas para entrenar el modelo\n",
         "Qué se etiqueta, con qué nombre exacto y en qué orden. Sale de dos archivos que **deben coincidir**: "
         "`config/condicion.yaml` (los códigos de daño que el índice entiende) y `ml/classes.yaml` (las clases que el modelo aprende). "
         "Un test falla si una clase del modelo no tiene peso en el índice.\n",
         "> **Estado honesto.** Los nombres y las definiciones salen de los YAML; los rangos de severidad son **orientativos, sin validar** contra ASTM D6433 ni TM 5-626. "
         "Los pesos del índice son supuestos. **No hay modelo entrenado ni imágenes etiquetadas todavía.**\n",
         "## Reglas que no se rompen\n",
         "1. **Se crean las etiquetas en este orden y con estos nombres exactos.** CVAT exporta YOLO numerando por el orden de las etiquetas del proyecto; si el orden cambia, los números no coinciden con `ml/classes.yaml`.",
         "2. **Un proyecto de CVAT por superficie.** Pavimentada y no pavimentada son dos modelos y **los números no se comparten**: `bache` es 3 en pavimentada y 0 en no pavimentada. No mezclar sus etiquetas ni sus carpetas.",
         "3. **Se etiqueta el tipo de daño, no la severidad.** En la primera versión la severidad se estima por el tamaño de la caja (`ml/classes.yaml: agregacion`, supuesto). La severidad se anota en la hoja de campo, no en CVAT.",
         "4. **No existe la etiqueta `revisar`.** Si hay duda, se marca la casilla `dudoso` y una segunda persona decide **antes de exportar**; las cajas que sigan dudosas se borran.",
         "5. **Imágenes sin daño** (~10 %): se suben sin ninguna caja. Entran al entrenamiento con `--incluir-vacias`.",
         "6. Todo lo demás (sombras, manchas, tapas, juntas de puente, parches en buen estado) **no se etiqueta**.\n"]
    for sup, titulo in (("no_pavimentada", "No pavimentada (la que se entrena primero)"), ("pavimentada", "Pavimentada")):
        bloque, danos = cl[sup], cond[sup]["danos"]
        por_nombre = {c["nombre"]: c for c in bloque["clases"]}
        futuras, manuales = set(bloque.get("clases_futuras", [])), set(bloque.get("atributos_manuales", []))
        L += [f"## {titulo}\n", f"Modelo: `{bloque['nombre_modelo']}` · origen: {bloque['origen_inicial']}\n",
              "### A. Etiquetas a crear (en este orden)\n",
              "| N.º | Etiqueta | " + ("RDD2022" if sup == "pavimentada" else "Código URCI") + " | Qué se marca | Baja | Media | Alta | Severidad: estado y fuente |",
              "|---|---|---|---|---|---|---|---|"]
        for c in bloque["clases"]:
            s = c["severidad"]
            cod = (c.get("rdd2022") or "—") if sup == "pavimentada" else (c["urci"] if c.get("urci") else "no es del URCI")
            fte = f"**{c['severidad_estado']}** · {c['fuente']}" if c.get("fuente") else "sin fuente indicada"
            L.append(f"| {c['id']} | `{c['nombre']}` | {cod} | {c['definicion']} | {s['baja']} | {s['media']} | {s['alta']} | {fte} |")
        notas = [f"- `{c['nombre']}`: {c['severidad_nota']}" for c in bloque["clases"] if c.get("severidad_nota")]
        L += [""] + notas + ([""] if notas else [])
        L += [f"_{bloque['nota_severidad']}_\n" if "nota_severidad" in bloque else "",
              "### B. Los códigos del índice y cómo se captura cada uno\n",
              "| Código en `condicion.yaml` | Peso (supuesto) | Cómo entra al sistema |", "|---|---|---|"]
        for cod, d in danos.items():
            if cod in por_nombre:
                como = f"**Etiqueta {por_nombre[cod]['id']}** (caja en la imagen)"
            elif cod in manuales:
                como = "**Se mide o anota aparte** en la hoja de campo; una foto de frente no lo ve bien"
            elif cod in futuras:
                como = "Clase futura: se etiqueta cuando haya ≥ 300 ejemplos propios"
            else:
                como = "**SIN DEFINIR**: ni etiqueta, ni atributo manual, ni clase futura"
            L.append(f"| `{cod}` · {d['nombre']} | {d['peso']} | {como} |")
        sin = [c for c in danos if c not in por_nombre and c not in manuales and c not in futuras]
        L += ["", ("**Códigos sin definir:** " + ", ".join(f"`{c}`" for c in sin) + ". Decidir si se etiquetan o se anotan aparte.\n") if sin
              else "Todos los códigos del índice tienen una forma de captura definida.\n"]
        if bloque.get("manuales_detalle"):
            L += ["#### Los daños del URCI que se califican en campo, no con caja\n"]
            for cod, d in bloque["manuales_detalle"].items():
                s = d["severidad"]
                L += [f"**`{cod}`** (URCI {d['urci']}) · {d['definicion']}  ",
                      f"Baja: {s['baja']} · Media: {s['media']} · Alta: {s['alta']}  ",
                      f"Cómo lo mide el URCI: {d['como_se_mide_urci']}  ", f"Por qué no es etiqueta: {d['por_que_no_es_etiqueta']}  ", f"Fuente: {d['fuente']}\n"]
        L += ["### C. Lista para pegar en CVAT (Proyecto → Etiquetas → pestaña «Raw»)\n",
              "Sin probar en CVAT: si el formato cambió en su versión, crear las etiquetas a mano **en el mismo orden**.\n", "```json",
              json.dumps([{"name": c["nombre"], "color": COLORES_ETIQUETA[i % len(COLORES_ETIQUETA)], "type": "rectangle",
                           "attributes": [{"name": "dudoso", "input_type": "checkbox", "mutable": True, "values": ["false"], "default_value": "false"}]}
                          for i, c in enumerate(bloque["clases"])], ensure_ascii=False, indent=1), "```\n"]
    L += ["## Cómo distinguir las que se confunden (no pavimentada)\n", "Criterio de trabajo propuesto para la autora; **no viene de PCI ni de URCI** y hay que contrastarlo con las primeras 100 imágenes.\n",
          "| Duda | Cómo decidir |", "|---|---|"] + [f"| {a} | {b} |" for a, b in CONFUSIONES]
    L += ["", "## Orden de trabajo\n",
          "1. Crear el proyecto de CVAT con la lista de la sección C.",
          "2. Dos personas etiquetan las mismas 100 imágenes; si discrepan en más del 20 % de las cajas, se afinan las reglas de arriba **antes** de seguir.",
          "3. Exportar en «YOLO 1.1» y convertir con `ml/prepare_dataset.py yolo ... --grupo-por-prefijo`.",
          "4. Comprobar que `names` en el `data.yaml` generado coincide con la tabla A. Si no, no entrenar.",
          "5. Contar cajas por etiqueta. Menos de ~300 en una clase: no esperar que la aprenda (cifra de la guía, no validada).\n",
          "## Qué no cubre esta lista\n",
          "- La **inspección asistida** de la app (`marcas.json`) guarda tipo y severidad **por fotograma, sin caja**. Sirve para el índice y para un modelo de clasificación por imagen; **no** sirve tal cual para entrenar detección.",
          "- `espesor_grava_cm`, ancho, sección transversal, polvo y alcantarillas requeridas se anotan en campo (hoja de campo, sección 6).",
          "- Origen de cada regla de agregación: `ml/classes.yaml: agregacion`, todo supuesto.\n"]
    return "\n".join(L)


def generar() -> dict[str, str]:
    return {"02_CATALOGO_DATOS.md": catalogo(), "03_NORMATIVAS_Y_METODOLOGIAS.md": normativas(), "07_PREGUNTAS_ABIERTAS.md": preguntas(),
            "16_LISTA_DE_ETIQUETAS.md": etiquetas()}


def main() -> int:
    (ROOT / "docs").mkdir(exist_ok=True)
    for nombre, texto in generar().items():
        (ROOT / "docs" / nombre).write_text(texto.rstrip() + "\n", encoding="utf-8")
        print(f"docs/{nombre}: {len(texto.splitlines())} líneas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
