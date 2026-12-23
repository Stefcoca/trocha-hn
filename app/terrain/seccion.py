"""Sección típica de un camino puesta sobre el terreno del DEM: cómo quedaría cada escenario (corte, relleno, cuneta, franja que ocupa).

Es una SIMULACIÓN PARA DECIDIR, no un diseño. Lo que hace:
  * Toma el perfil del terreno perpendicular al camino en una estación de un tramo (DEM, interpolación bilinear).
  * Coloca encima la sección del Manual (Tomo 3, gráfico 3-I-11: carriles, hombros, bombeo, cuneta, retiro) con la superficie terminada a la altura del terreno en el eje.
  * Del lado donde el camino queda en corte pone la cuneta y el talud de corte; del lado en relleno, el talud de relleno. Los taludes y la profundidad de la cuneta son
    SUPUESTOS declarados (config/secciones_tipicas.yaml): el Manual pide un estudio de suelos para fijarlos.
  * Mide el área de corte y de relleno de la sección, la huella entre pies de talud y la franja que pide el retiro. Con varias estaciones estima el volumen del tramo
    (promedio de áreas extremas).
Lo que NO hace (se dice en pantalla): usar la pendiente longitudinal, calcular costos, modelar lluvia o erosión, ni conocer el ancho actual del camino.

Límite del dato: un DEM de 31 m no resuelve un terreno que se mide en metros. La pendiente transversal es un promedio de decenas de metros. Se advierte siempre.
Convención: x positivo a la DERECHA mirando en el sentido del kilometraje del tramo; z es la altura sobre el nivel del mar.
"""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Polygon

from app.terrain import perfil as terr

CRS_METRICO = terr.CRS_METRICO
PASO_MALLA_M = 0.05              # malla fina para medir áreas
MAX_NAN = 0.15                   # más de esta fracción de puntos sin dato en el perfil: no hay sección
AVISO_DEM = ("El DEM tiene píxeles de decenas de metros y la sección mide menos de 20 m de ancho: la pendiente transversal es un promedio de la zona y el corte real puede "
             "ser muy distinto. Sirve para ver el orden de magnitud, no para medir ni para diseñar; la rasante y los taludes los fija la ingeniera con topografía y estudio de suelos.")
AVISO_NO_MODELA = ("No usa la pendiente longitudinal (la superficie terminada se pone a la altura del terreno en el eje), ni modela lluvia, erosión o costos, y no se conoce el "
                   "ancho que tiene hoy el camino: falta levantarlo en campo.")


# ------------------------------------------------------------------ el terreno
def terreno_transversal(ruta, puntos, semiancho_m: float, paso_m: float, crs: str = CRS_METRICO) -> tuple[np.ndarray, np.ndarray]:
    """Perfil del terreno perpendicular al camino en cada punto dado `[(x, y, tx, ty), ...]` (posición en metros y tangente unitaria).
    Devuelve (desplazamientos, alturas[n_puntos, n_desplazamientos]); NaN donde el DEM no cubre."""
    n = int(round(2 * semiancho_m / paso_m))
    desp = np.linspace(-semiancho_m, semiancho_m, n + 1)
    p = np.asarray(puntos, float)
    # normal a la derecha del sentido de avance: (ty, -tx)
    xs = p[:, 0:1] + desp[None, :] * p[:, 3:4]
    ys = p[:, 1:2] - desp[None, :] * p[:, 2:3]
    z = terr.muestrear_dem(ruta, xs.ravel(), ys.ravel(), crs).reshape(xs.shape)
    return desp, z


def _rellenar(z: np.ndarray) -> np.ndarray | None:
    """Rellena huecos aislados del perfil por interpolación; None si faltan demasiados o no hay dato en el eje."""
    malos = ~np.isfinite(z)
    if malos.all() or malos.mean() > MAX_NAN or malos[len(z) // 2]:
        return None
    if not malos.any():
        return z
    idx = np.arange(len(z))
    return np.interp(idx, idx[~malos], z[~malos])


# ------------------------------------------------------------------ la sección sobre el terreno
def _cruce(u: np.ndarray, dif: np.ndarray, hacia_arriba: bool) -> float | None:
    """Primer desplazamiento donde `dif` (diseño − terreno) pasa a ser >= 0 (corte) o <= 0 (relleno), interpolado; None si no ocurre."""
    for i in range(1, len(u)):
        a, b = dif[i - 1], dif[i]
        if (hacia_arriba and a < 0 <= b) or (not hacia_arriba and a > 0 >= b):
            return float(u[i - 1] + (u[i] - u[i - 1]) * (0 - a) / (b - a)) if b != a else float(u[i])
    return None


def disenar(desp: np.ndarray, z: np.ndarray, seccion: dict, balasto_cm: float, sup: dict) -> dict:
    """Pone `seccion` sobre el terreno `z` (alturas en los desplazamientos `desp`, ya sin huecos). `sup` es el bloque `supuestos` de la config.
    Devuelve los vértices (x, z) de la superficie terminada, de la base de la capa y del perfil de movimiento de tierra, más las medidas."""
    g = lambda x: np.interp(x, desp, z)                                      # noqa: E731  (terreno en cualquier x)
    z0 = float(g(0.0))
    bombeo = sup["bombeo_pct"]["valor"] / 100
    s_hombro = seccion["pendiente_hombro_pct"] / 100
    semi = seccion["carril_m"] * seccion["carriles"] / 2
    B = semi + seccion["hombro_m"]
    t = balasto_cm / 100
    prof, tv, hc, hr = sup["cuneta"]["profundidad_m"], sup["cuneta"]["talud_lado_via_hv"], sup["taludes"]["corte_hv"], sup["taludes"]["relleno_hv"]
    fondo = seccion["cuneta_ancho_m"] - prof * tv - prof * hc
    avisos: list[str] = []
    if fondo < 0:
        avisos.append("La cuneta con esa profundidad y esos taludes no cabe en el ancho que da el Manual: se dibuja sin fondo.")
        fondo = 0.0

    def superficie(x):                                                       # superficie terminada (arriba del balasto)
        a = abs(x)
        return z0 - bombeo * min(a, semi) - s_hombro * max(a - semi, 0.0)

    zs_borde = float(superficie(B))                                          # altura de la superficie en el borde del hombro
    za = zs_borde - t                                                        # la cuneta y los taludes nacen del borde de la subrasante
    semiancho = float(desp[-1])
    lados, tramos_lado = [], {}
    for signo, nombre in ((-1, "izquierdo"), (1, "derecho")):
        u = np.arange(B, semiancho + 1e-9, PASO_MALLA_M)                     # desplazamiento hacia afuera desde el eje
        terr_u = g(signo * u)
        en_corte = bool(terr_u[0] > za)
        if en_corte:
            x1, x2 = B + prof * tv, B + prof * tv + fondo
            zf = za - prof
            zd = np.where(u <= x1, za - (u - B) / tv, np.where(u <= x2, zf, zf + (u - x2) / hc))      # pared de la vía, fondo y pared del corte
            xc = _cruce(u, zd - terr_u, hacia_arriba=True)
            vert = [(B, za), (x1, zf), (x2, zf)]
        else:
            zd = za - (u - B) / hr
            xc = _cruce(u, zd - terr_u, hacia_arriba=False)
            vert = [(B, za)]
        truncado = xc is None
        xc = semiancho if truncado else xc
        zc = float(g(signo * xc))
        vert = [(x, zv) for x, zv in vert if x < xc - 1e-6] + [(xc, zc)]
        if truncado:
            avisos.append(f"El lado {nombre} no llega al terreno dentro de los {semiancho:.0f} m del perfil: el corte (o el relleno) es mayor que lo que se muestra.")
        tramos_lado[signo] = vert
        lados.append({"lado": nombre, "tipo": "corte" if en_corte else "relleno", "cuneta": en_corte, "pie_m": round(xc, 2), "truncado": truncado})

    # perfil de movimiento de tierra (subrasante + cuneta + taludes), de izquierda a derecha
    plano = [(-x, zv) for x, zv in reversed(tramos_lado[-1])] + [(0.0, z0 - t)] + tramos_lado[1]
    xs = np.array([p[0] for p in plano])
    orden = np.argsort(xs, kind="stable")
    xs, zs = xs[orden] + np.arange(len(xs)) * 1e-9, np.array([p[1] for p in plano])[orden]
    malla = np.arange(xs[0], xs[-1] + 1e-9, PASO_MALLA_M)
    dif = np.interp(malla, xs, zs) - g(malla)                               # >0: el diseño queda sobre el terreno (relleno); <0: bajo el terreno (corte)
    corte, relleno = float(np.trapezoid(np.clip(-dif, 0, None), malla)), float(np.trapezoid(np.clip(dif, 0, None), malla))

    huella = float(xs[-1] - xs[0])
    zonas = _zonas(desp, z, xs, zs)
    capa = [(-B, float(superficie(B))), (-semi, float(superficie(semi))), (0.0, z0), (semi, float(superficie(semi))), (B, float(superficie(B)))]
    return {
        "superficie": [[round(x, 3), round(zv, 3)] for x, zv in capa],
        "balasto_cm": balasto_cm,
        "movimiento": [[round(float(x), 3), round(float(zv), 3)] for x, zv in zip(xs, zs)],
        "corte_m2": round(corte, 2), "relleno_m2": round(relleno, 2),
        "huella_m": round(huella, 2), "ancho_franja_m": round(huella + 2 * seccion["retiro_m"], 2),
        "ancho_corona_m": round(2 * B, 2), "lados": lados, "zonas": zonas, "avisos": avisos,
    }


def _zonas(desp: np.ndarray, z: np.ndarray, xs: np.ndarray, zs: np.ndarray) -> list[dict]:
    """Superficies de corte (terreno sobre el diseño) y de relleno (diseño sobre el terreno) como polígonos [x, z], para dibujarlas sin recalcular nada en la pantalla."""
    x0, x1 = float(xs[0]), float(xs[-1])
    interior = desp[(desp > x0) & (desp < x1)]
    terreno = [(x0, float(np.interp(x0, desp, z)))] + [(float(x), float(np.interp(x, desp, z))) for x in interior] + [(x1, float(np.interp(x1, desp, z)))]
    base = min(float(z.min()), float(zs.min())) - 1.0
    cierre = [(x1, base), (x0, base)]
    sobre_terreno = Polygon(terreno + cierre).buffer(0)
    sobre_diseno = Polygon([(float(x), float(v)) for x, v in zip(xs, zs)] + cierre).buffer(0)
    salida = []
    for tipo, geom in (("corte", sobre_terreno.difference(sobre_diseno)), ("relleno", sobre_diseno.difference(sobre_terreno))):
        for g in getattr(geom, "geoms", [geom]):
            if g.geom_type == "Polygon" and g.area > 1e-4:
                salida.append({"tipo": tipo, "anillo": [[round(x, 3), round(v, 3)] for x, v in g.exterior.coords], "area_m2": round(g.area, 3)})
    return salida


# ------------------------------------------------------------------ un tramo completo
def _estaciones(largo_m: float, cada_m: float) -> np.ndarray:
    return np.linspace(0.0, largo_m, max(2, math.ceil(largo_m / cada_m) + 1))


def _punto_y_tangente(linea, s: float) -> tuple[float, float, float, float]:
    """Posición y tangente unitaria (en metros) de una línea a la distancia s de su inicio."""
    s = min(max(s, 0.0), linea.length)
    a, b = linea.interpolate(max(s - 5.0, 0.0)), linea.interpolate(min(s + 5.0, linea.length))
    dx, dy = b.x - a.x, b.y - a.y
    n = math.hypot(dx, dy) or 1.0
    p = linea.interpolate(s)
    return p.x, p.y, dx / n, dy / n


def pendiente_transversal_pct(desp: np.ndarray, z: np.ndarray, ancho: float = 10.0) -> float:
    """Pendiente del terreno entre -ancho y +ancho (positiva si sube hacia la derecha)."""
    return float((np.interp(ancho, desp, z) - np.interp(-ancho, desp, z)) / (2 * ancho) * 100)


def analizar_tramo(linea, ruta_dem, cfg: dict, pos: float) -> dict:
    """Sección en la fracción `pos` (0 a 1) del tramo para cada escenario, y el movimiento de tierra estimado del tramo entero. `linea` en metros (CRS métrico).
    Si el DEM no cubre el eje, devuelve `disponible: False` con el motivo: no inventa terreno."""
    sup = cfg["supuestos"]
    m = sup["muestreo"]
    secciones = {s["id"]: s for s in cfg["secciones"]}
    largo = float(linea.length)
    estaciones = _estaciones(largo, m["estacion_cada_m"])
    s_elegida = min(max(pos, 0.0), 1.0) * largo
    puntos = [_punto_y_tangente(linea, s) for s in [*estaciones, s_elegida]]
    desp, z_todas = terreno_transversal(ruta_dem, puntos, m["semiancho_m"], m["paso_m"])
    z_elegida = _rellenar(z_todas[-1])
    if z_elegida is None:
        return {"disponible": False, "motivo": "El DEM no cubre este tramo (o le faltan datos en el eje): no hay terreno para dibujar la sección."}

    escenarios = []
    estaciones_z = [_rellenar(z) for z in z_todas[:-1]]
    validas = [(s, z) for s, z in zip(estaciones, estaciones_z) if z is not None]
    for esc in cfg["escenarios"]:
        sec = secciones[esc["seccion"]]
        una = disenar(desp, z_elegida, sec, esc["balasto_cm"], sup)
        areas = [(s, disenar(desp, z, sec, esc["balasto_cm"], sup)) for s, z in validas]
        cortes = [(s, d["corte_m2"]) for s, d in areas]
        rellenos = [(s, d["relleno_m2"]) for s, d in areas]
        vol = lambda serie: float(sum((a[1] + b[1]) / 2 * (b[0] - a[0]) for a, b in zip(serie, serie[1:])))   # noqa: E731  (promedio de áreas extremas)
        n_trunc = sum(any(lado["truncado"] for lado in d["lados"]) for _, d in areas)
        cubierto = (validas[-1][0] - validas[0][0]) if len(validas) > 1 else 0.0
        escenarios.append({"id": esc["id"], "nombre": esc["nombre"], "seccion_id": sec["id"], "seccion_nombre": sec["nombre"], "estado": esc["estado"], "fuente": esc["fuente"],
                           "nota": esc.get("nota", ""), "estacion": una,
                           "tramo": {"largo_cubierto_m": round(cubierto, 1), "estaciones": len(validas), "estaciones_truncadas": n_trunc,
                                     "corte_m3": round(vol(cortes), 1), "relleno_m3": round(vol(rellenos), 1),
                                     "balasto_m3": round(esc["balasto_cm"] / 100 * una["ancho_corona_m"] * largo, 1),
                                     "huella_max_m": round(max((d["huella_m"] for _, d in areas), default=0.0), 2),
                                     "franja_max_m": round(max((d["ancho_franja_m"] for _, d in areas), default=0.0), 2)}})
    sd = [(round(float(x), 2), round(float(v), 2)) for x, v in zip(desp, z_elegida)]
    return {"disponible": True, "largo_m": round(largo, 1), "pos_m": round(s_elegida, 1), "terreno": [list(p) for p in sd],
            "pendiente_transversal_pct": round(pendiente_transversal_pct(desp, z_elegida), 1), "escenarios": escenarios,
            "estaciones_sin_dato": len(estaciones) - len(validas), "avisos": [AVISO_DEM, AVISO_NO_MODELA]}


def tramos_con_terreno(lineas: dict, ruta_dem) -> set[str]:
    """Ids de los tramos cuyo inicio, medio y fin tienen dato en el DEM. `lineas`: {tramo_id: línea en metros}. Una sola lectura del DEM para toda la red."""
    ids, xs, ys = [], [], []
    for tid, linea in lineas.items():
        for f in (0.0, 0.5, 1.0):
            p = linea.interpolate(f, normalized=True)
            ids.append(tid), xs.append(p.x), ys.append(p.y)
    if not ids:
        return set()
    z = terr.muestrear_dem(ruta_dem, np.array(xs), np.array(ys))
    ok: dict[str, bool] = {}
    for tid, v in zip(ids, z):
        ok[tid] = ok.get(tid, True) and bool(np.isfinite(v))
    return {t for t, v in ok.items() if v}
