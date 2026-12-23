"""Núcleo numérico del perfil del terreno a lo largo de un camino.

Propósito
---------
A partir del eje de un camino (polilínea) y de las elevaciones muestreadas sobre él (por ejemplo de un
DEM), este módulo calcula el perfil longitudinal: puntos equiespaciados, elevación suavizada, pendientes,
desnivel acumulado, tramos con pendiente fuerte y un resumen estadístico.

Convenciones
------------
- Distancias y elevaciones en METROS. Las coordenadas deben venir en un CRS métrico (el proyecto usa
  EPSG:32616); aquí no se reproyecta nada.
- Pendientes en PORCIENTO con signo: positiva = sube en el sentido del recorrido.
- `s` es la distancia acumulada sobre el camino y debe ser estrictamente creciente.
- Honestidad numérica: un dato que falta (NaN) NO es cero. Donde no se puede calcular se devuelve NaN en
  los arrays y `None` en los diccionarios y estadísticas. Nunca se inventa un valor.
- Rangos: una pendiente está "sobre el umbral" solo si |pendiente| > umbral (estricto).
- Funciones puras: solo numpy, sin leer archivos y sin modificar las entradas.

Los umbrales (ventana de suavizado, umbral de pendiente, umbral de ruido) NO se fijan aquí: son parámetros
de ingeniería que vienen de `config/*.yaml`. Es una herramienta de apoyo; no sustituye el levantamiento
topográfico ni el criterio del ingeniero responsable.
"""
from __future__ import annotations

import math

import numpy as np

# Tolerancia (en metros) para comparar distancias: absorbe el redondeo de coma flotante.
_TOL_M = 1e-9
# Tolerancia relativa para la comparación estricta |pendiente| > umbral: evita que el redondeo de coma
# flotante (p. ej. 5,000000000000001 %) cuente como "sobre el umbral" una pendiente igual al umbral.
_TOL_REL_PEND = 1e-9


# ------------------------------------------------------------------ utilidades internas
def _vector(valores, nombre: str) -> np.ndarray:
    """Convierte a vector 1-D de float (copia nueva solo si hace falta) o lanza ValueError."""
    try:
        v = np.asarray(valores, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"'{nombre}' debe ser un vector numérico.") from exc
    if v.ndim != 1:
        raise ValueError(f"'{nombre}' debe ser un vector de una dimensión; llegó con forma {v.shape}.")
    return v


def _validar_s(s: np.ndarray, n_esperado: int | None = None, nombre_otro: str = "z") -> None:
    """Exige que `s` sea finito, estrictamente creciente y del largo esperado."""
    if n_esperado is not None and s.size != n_esperado:
        raise ValueError(f"'{nombre_otro}' y 's' deben tener el mismo largo ({n_esperado} y {s.size}).")
    if not np.all(np.isfinite(s)):
        raise ValueError("'s' (distancia acumulada) no puede tener NaN ni infinitos.")
    if s.size > 1 and not np.all(np.diff(s) > 0):
        raise ValueError("'s' (distancia acumulada) debe ser estrictamente creciente.")


def _intervalos_poseidos(s: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Límites y longitudes del intervalo que "posee" cada muestra.

    La muestra i posee [m_i, m_(i+1)], con m_0 = s[0], m_i = (s[i-1]+s[i])/2 y m_n = s[-1]. Así la suma
    de las longitudes es exactamente la longitud del camino y no se inventan metros fuera de los extremos.
    Devuelve (limites de largo n+1, longitudes de largo n).
    """
    if s.size == 0:
        return np.empty(0), np.empty(0)
    limites = np.concatenate(([s[0]], (s[:-1] + s[1:]) / 2.0, [s[-1]]))
    return limites, np.diff(limites)


def _o_none(x) -> float | None:
    """float de Python, o None si el valor no es finito (NaN o infinito)."""
    x = float(x)
    return x if math.isfinite(x) else None


def _lista(v: np.ndarray) -> list:
    """Lista de float de Python; los vacíos (no finitos) viajan como None."""
    return [x if math.isfinite(x) else None for x in np.asarray(v, dtype=float).tolist()]


# ------------------------------------------------------------------ 1. puntos a lo largo
def puntos_a_lo_largo(vertices_xy, paso_m) -> tuple[np.ndarray, np.ndarray]:
    """Puntos cada `paso_m` metros sobre una polilínea, incluyendo siempre el punto final.

    `vertices_xy`: array (N, 2) en metros. Devuelve `s` (distancia acumulada, de 0 a la longitud total) y
    `xy` (M, 2) interpolado sobre la polilínea por su longitud real (las esquinas se respetan). Los
    vértices consecutivos repetidos se ignoran. Un solo punto o longitud 0 da `s = [0.0]` y `xy` (1, 2).
    """
    try:
        v = np.asarray(vertices_xy, dtype=float)
        paso = float(paso_m)
    except (TypeError, ValueError) as exc:
        raise ValueError("Los vértices y el paso deben ser numéricos.") from exc
    if not math.isfinite(paso) or paso <= 0:
        raise ValueError(f"El paso debe ser un número positivo de metros; llegó {paso_m!r}.")
    if v.ndim != 2 or v.shape[1] != 2:
        raise ValueError(f"Los vértices deben tener forma (N, 2); llegaron con forma {v.shape}.")
    if v.shape[0] == 0:
        raise ValueError("Se necesita al menos un vértice.")
    if not np.all(np.isfinite(v)):
        raise ValueError("Los vértices no pueden tener NaN ni infinitos.")

    # Quitar vértices consecutivos repetidos (segmentos de longitud cero).
    if v.shape[0] > 1:
        distinto = np.any(np.diff(v, axis=0) != 0, axis=1)
        v = v[np.concatenate(([True], distinto))]
    if v.shape[0] == 1:
        return np.array([0.0]), v.copy()

    acumulada = np.concatenate(([0.0], np.cumsum(np.hypot(*np.diff(v, axis=0).T))))
    largo = float(acumulada[-1])
    if largo <= 0:                                             # vértices distintos pero a distancia que redondea a 0
        return np.array([0.0]), v[:1].copy()

    n = int(math.floor(largo / paso))
    s = paso * np.arange(n + 1, dtype=float)
    s = s[s < largo - _TOL_M]                                  # el final se añade una sola vez, sin duplicados
    s = np.concatenate((s, [largo]))
    xy = np.column_stack((np.interp(s, acumulada, v[:, 0]), np.interp(s, acumulada, v[:, 1])))
    return s, xy


# ------------------------------------------------------------------ 2. suavizado
def suavizar(z, s, ventana_m) -> np.ndarray:
    """Promedio móvil centrado, con la ventana medida en METROS (no en posiciones).

    Para cada punto i: `mitad = min(ventana_m/2, s[i]-s[0], s[-1]-s[i])`. La ventana se acorta
    simétricamente en los bordes. Se promedian los valores no vacíos con |s[j]-s[i]| <= mitad; si no hay
    ninguno, el resultado es NaN. `ventana_m == 0` devuelve una copia.

    Dos reglas adicionales, exigidas por las pruebas de aceptación:

    1. Corrección por muestreo asimétrico. Con espaciado irregular las muestras de la ventana no quedan
       repartidas por igual a ambos lados del punto, y el promedio simple desplazaría una rampa. Se suma
       `pendiente_local · (s[i] − centroide)`, donde `centroide` es la media de las posiciones de TODAS
       las muestras de la ventana (con o sin dato) y `pendiente_local` es la secante entre el primer y el
       último dato válido de la ventana. Con espaciado uniforme el centroide coincide con s[i] y la
       corrección es cero (queda el promedio simple). La corrección se acota a la diferencia entre esos
       dos datos, de modo que nunca extrapola más allá de lo observado.
    2. Un hueco solo se rellena si hay dato válido a AMBOS lados dentro de la ventana (se interpola, no
       se extrapola). Si los datos están de un solo lado, el punto sigue vacío (NaN).

    Costo O(n log n): sumas acumuladas y búsqueda binaria.
    """
    z = _vector(z, "z")
    s = _vector(s, "s")
    _validar_s(s, z.size)
    try:
        ventana = float(ventana_m)
    except (TypeError, ValueError) as exc:
        raise ValueError("La ventana debe ser numérica.") from exc
    if not math.isfinite(ventana) or ventana < 0:
        raise ValueError(f"La ventana debe ser un número de metros mayor o igual que 0; llegó {ventana_m!r}.")
    if ventana == 0 or z.size == 0:
        return z.copy()

    valido = ~np.isnan(z)
    if not valido.any():
        return np.full(z.size, np.nan)
    # Se resta una referencia antes de acumular: reduce el error de redondeo con elevaciones grandes.
    referencia = float(np.mean(z[valido]))
    centrado = np.where(valido, z - referencia, 0.0)
    suma = np.concatenate(([0.0], np.cumsum(centrado)))
    cuenta = np.concatenate(([0], np.cumsum(valido)))

    mitad = np.minimum(ventana / 2.0, np.minimum(s - s[0], s[-1] - s))
    ini = np.searchsorted(s, s - mitad - _TOL_M, side="left")
    fin = np.searchsorted(s, s + mitad + _TOL_M, side="right")
    n_validos = cuenta[fin] - cuenta[ini]
    total = suma[fin] - suma[ini]
    resultado = np.full(z.size, np.nan)
    hay = n_validos > 0
    resultado[hay] = total[hay] / n_validos[hay] + referencia

    # Regla 1: corrección de primer orden cuando las muestras no están centradas en el punto.
    dos = n_validos >= 2
    if dos.any():
        x = s - (s[0] + s[-1]) / 2.0                           # centrado: menos redondeo al acumular
        suma_x = np.concatenate(([0.0], np.cumsum(x)))
        centroide = (suma_x[fin] - suma_x[ini]) / (fin - ini)  # fin - ini >= 1: el propio punto está en la ventana
        indices_validos = np.flatnonzero(valido)
        primero = indices_validos[cuenta[ini][dos]]
        ultimo = indices_validos[cuenta[fin][dos] - 1]
        tramo = s[ultimo] - s[primero]                         # > 0: son dos muestras distintas
        pendiente = (z[ultimo] - z[primero]) / tramo
        desfase = np.clip(x[dos] - centroide[dos], -tramo, tramo)
        resultado[dos] += pendiente * desfase

    # Regla 2: un hueco con datos de un solo lado no se rellena (sería extrapolar).
    indices = np.arange(z.size)
    a_la_izquierda = cuenta[indices] - cuenta[ini]
    a_la_derecha = cuenta[fin] - cuenta[indices + 1]
    resultado[~valido & ((a_la_izquierda == 0) | (a_la_derecha == 0))] = np.nan
    return resultado


# ------------------------------------------------------------------ 3. pendientes
def pendientes_pct(z, s) -> np.ndarray:
    """Pendiente en % (100·dz/ds) con signo: positiva = sube en el sentido del recorrido.

    Diferencias centrales en el interior (z[i-1], z[i+1] y su distancia real; admite espaciado irregular)
    y diferencias de un lado en los dos extremos. Es NaN si z[i] es NaN o si falta un vecino necesario.
    Con menos de 2 puntos devuelve NaN (no hay con qué calcular).
    """
    z = _vector(z, "z")
    s = _vector(s, "s")
    _validar_s(s, z.size)
    p = np.full(z.size, np.nan)
    if z.size < 2:
        return p
    p[0] = (z[1] - z[0]) / (s[1] - s[0])
    p[-1] = (z[-1] - z[-2]) / (s[-1] - s[-2])
    p[1:-1] = (z[2:] - z[:-2]) / (s[2:] - s[:-2])
    p *= 100.0
    p[np.isnan(z)] = np.nan                                    # sin elevación en el punto no hay pendiente
    return p


# ------------------------------------------------------------------ 4. desnivel acumulado
def desnivel_acumulado(z, umbral_m) -> tuple[float, float]:
    """Suma de subidas y de bajadas (m), ignorando variaciones menores que `umbral_m` (ruido del DEM).

    Algoritmo de "zigzag" sobre los valores no vacíos, en orden: un cambio de sentido solo se reconoce
    cuando el retroceso desde el último extremo alcanza el umbral. Los huecos se saltan y no cuentan como
    cambio. Con `umbral_m == 0` es la suma simple de diferencias positivas y negativas. Con menos de 2
    valores válidos devuelve (nan, nan): no se puede medir, y eso no es cero.
    """
    z = _vector(z, "z")
    try:
        umbral = float(umbral_m)
    except (TypeError, ValueError) as exc:
        raise ValueError("El umbral de ruido debe ser numérico.") from exc
    if not math.isfinite(umbral) or umbral < 0:
        raise ValueError(f"El umbral de ruido debe ser mayor o igual que 0 metros; llegó {umbral_m!r}.")

    v = z[~np.isnan(z)]
    if v.size < 2:
        return (float("nan"), float("nan"))
    if umbral == 0:
        d = np.diff(v)
        return (float(d[d > 0].sum()), float(-d[d < 0].sum()))

    valores = v.tolist()
    pivote = extremo = valores[0]
    direccion = 0
    subida = bajada = 0.0
    for x in valores[1:]:
        if direccion == 0:
            if x - pivote >= umbral:
                direccion, extremo = 1, x
            elif pivote - x >= umbral:
                direccion, extremo = -1, x
        elif direccion == 1:
            if x > extremo:
                extremo = x
            elif extremo - x >= umbral:
                subida += extremo - pivote
                pivote, direccion, extremo = extremo, -1, x
        else:
            if x < extremo:
                extremo = x
            elif x - extremo >= umbral:
                bajada += pivote - extremo
                pivote, direccion, extremo = extremo, 1, x
    if direccion == 1:
        subida += extremo - pivote
    elif direccion == -1:
        bajada += pivote - extremo
    return (float(subida), float(bajada))


# ------------------------------------------------------------------ 5. tramos sobre el umbral
def tramos_sobre_umbral(s, pend, umbral_pct, min_longitud_m=0.0) -> list[dict]:
    """Tramos continuos donde |pendiente| > `umbral_pct` (comparación estricta).

    Cada muestra posee el intervalo entre los puntos medios con sus vecinas (ver `_intervalos_poseidos`).
    Las muestras marcadas consecutivas forman un tramo; un NaN nunca se marca y por tanto corta el tramo.
    Cada tramo trae `s_ini`, `s_fin`, `longitud_m`, `pendiente_max_abs_pct` y `pendiente_media_abs_pct`
    (media de |pendiente| ponderada por la longitud poseída). Se descartan los tramos sin longitud y los
    de `longitud_m < min_longitud_m`.
    """
    s = _vector(s, "s")
    pend = _vector(pend, "pend")
    _validar_s(s, pend.size, "pend")
    umbral = float(umbral_pct)
    minimo = float(min_longitud_m)
    if math.isnan(umbral) or umbral < 0:
        raise ValueError(f"El umbral de pendiente debe ser mayor o igual que 0 %; llegó {umbral_pct!r}.")
    if math.isnan(minimo) or minimo < 0:
        raise ValueError(f"La longitud mínima debe ser mayor o igual que 0 metros; llegó {min_longitud_m!r}.")
    if s.size == 0:
        return []

    limites, pesos = _intervalos_poseidos(s)
    absp = np.abs(pend)
    marca = absp > umbral * (1.0 + _TOL_REL_PEND)             # NaN > x es False: un vacío nunca se marca

    cambios = np.diff(np.concatenate(([0], marca.astype(np.int8), [0])))
    inicios = np.flatnonzero(cambios == 1)
    finales = np.flatnonzero(cambios == -1)                    # exclusivo
    tramos = []
    for a, b in zip(inicios.tolist(), finales.tolist()):
        s_ini, s_fin = float(limites[a]), float(limites[b])
        longitud = s_fin - s_ini
        if longitud <= 0 or longitud < minimo:
            continue
        w = pesos[a:b]
        tramos.append({
            "s_ini": s_ini,
            "s_fin": s_fin,
            "longitud_m": longitud,
            "pendiente_max_abs_pct": float(absp[a:b].max()),
            "pendiente_media_abs_pct": float(np.sum(absp[a:b] * w) / np.sum(w)),
        })
    return tramos


# ------------------------------------------------------------------ 6. estadísticas
def estadisticas_perfil(s, z, pend, umbral_pct, umbral_ruido_m, min_longitud_m=0.0) -> dict:
    """Resumen del perfil con tipos nativos de Python (int, float o None), serializable a JSON.

    Lo que no se puede calcular va como `None` (nunca un 0 inventado), salvo `km_sobre_umbral` y
    `n_tramos_sobre_umbral`, que son 0 cuando no hay tramos. `min_longitud_m` (opcional) es el mismo
    filtro de `tramos_sobre_umbral`, para que el resumen coincida con la lista de tramos.
    """
    s = _vector(s, "s")
    z = _vector(z, "z")
    pend = _vector(pend, "pend")
    _validar_s(s, z.size)
    if pend.size != z.size:
        raise ValueError(f"'pend' y 's' deben tener el mismo largo ({pend.size} y {s.size}).")

    n = int(s.size)
    valido = np.isfinite(z)
    n_valido = int(valido.sum())
    idx = np.flatnonzero(valido)

    e = {
        "longitud_m": float(s[-1] - s[0]) if n else 0.0,
        "puntos": n,
        "puntos_con_dato": n_valido,
        "pct_sin_dato": float(100.0 * (n - n_valido) / n) if n else None,
        "elevacion_min_m": None, "elevacion_max_m": None, "elevacion_ini_m": None, "elevacion_fin_m": None,
        "subida_m": None, "bajada_m": None,
        "pendiente_media_abs_pct": None, "pendiente_max_abs_pct": None, "pendiente_neta_pct": None,
        "km_sobre_umbral": 0.0, "n_tramos_sobre_umbral": 0,
    }

    if n_valido:
        zv = z[valido]
        e["elevacion_min_m"] = float(zv.min())
        e["elevacion_max_m"] = float(zv.max())
        e["elevacion_ini_m"] = float(zv[0])
        e["elevacion_fin_m"] = float(zv[-1])
    if n_valido >= 2:
        ds = float(s[idx[-1]] - s[idx[0]])
        if ds > 0:
            e["pendiente_neta_pct"] = _o_none(100.0 * (z[idx[-1]] - z[idx[0]]) / ds)

    subida, bajada = desnivel_acumulado(np.where(valido, z, np.nan), umbral_ruido_m)
    e["subida_m"] = _o_none(subida)
    e["bajada_m"] = _o_none(bajada)

    p_ok = np.isfinite(pend)
    if p_ok.any():
        absp = np.abs(pend[p_ok])
        e["pendiente_max_abs_pct"] = float(absp.max())
        w = _intervalos_poseidos(s)[1][p_ok]
        peso_total = float(w.sum())
        if peso_total > 0:
            e["pendiente_media_abs_pct"] = _o_none(np.sum(absp * w) / peso_total)

    tramos = tramos_sobre_umbral(s, pend, umbral_pct, min_longitud_m)
    e["km_sobre_umbral"] = float(sum(t["longitud_m"] for t in tramos) / 1000.0)
    e["n_tramos_sobre_umbral"] = len(tramos)
    return e


# ------------------------------------------------------------------ 7. orquestación
def perfil_de_elevaciones(s, z_crudo, ventana_m, umbral_pct, umbral_ruido_m, min_longitud_m=0.0) -> dict:
    """Perfil completo: suaviza la elevación cruda y calcula pendientes, estadísticas y tramos.

    Las pendientes, las estadísticas y los tramos se calculan sobre la elevación SUAVIZADA. El resultado
    es serializable con `json.dumps(..., allow_nan=False)`: listas de float de Python y los vacíos como
    `None`. No modifica las entradas.
    """
    s = _vector(s, "s")
    z_crudo = _vector(z_crudo, "z_crudo")
    z = suavizar(z_crudo, s, ventana_m)
    pend = pendientes_pct(z, s)
    return {
        "s": _lista(s),
        "z_crudo": _lista(z_crudo),
        "z": _lista(z),
        "pendiente_pct": _lista(pend),
        "estadisticas": estadisticas_perfil(s, z, pend, umbral_pct, umbral_ruido_m, min_longitud_m),
        "tramos_sobre_umbral": tramos_sobre_umbral(s, pend, umbral_pct, min_longitud_m),
    }
