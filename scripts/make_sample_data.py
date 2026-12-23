#!/usr/bin/env python
"""Genera los datos SINTÉTICOS de la maqueta en data/sample/ (reproducible: semilla fija).

TODO lo que produce este script es FICTICIO: la red, las comunidades, los nombres y los valores no
corresponden a ningún lugar real. Solo la ubicación general (zona rural montañosa del centro-occidente de
Honduras) es plausible, para que el mapa se vea natural.

Uso:  python scripts/make_sample_data.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
SALIDA = ROOT / "data" / "sample"
CRS_M = "EPSG:32616"
ORIGEN_LONLAT = (-88.0200, 14.1800)
AVISO = "DATOS FICTICIOS DE MAQUETA — generados por scripts/make_sample_data.py. No representan ningún lugar real."

rng = np.random.default_rng(504)
X0, Y0 = Transformer.from_crs("EPSG:4326", CRS_M, always_xy=True).transform(*ORIGEN_LONLAT)


def curva(p0, rumbo_deg, largo_m, amp=(0.45, 0.25), onda=(5200, 1700), paso=100) -> LineString:
    """Línea sinuosa: el rumbo oscila alrededor de `rumbo_deg` (0° = este, antihorario)."""
    f1, f2 = rng.uniform(0, 2 * math.pi, 2)
    x, y = p0
    pts = [(x, y)]
    for i in range(int(round(largo_m / paso))):
        s = i * paso
        h = math.radians(rumbo_deg) + amp[0] * math.sin(2 * math.pi * s / onda[0] + f1) + amp[1] * math.sin(2 * math.pi * s / onda[1] + f2)
        x, y = x + paso * math.cos(h), y + paso * math.sin(h)
        pts.append((x, y))
    return LineString(pts)


def rumbo_en(linea: LineString, s: float) -> float:
    a, b = linea.interpolate(max(s - 50, 0)), linea.interpolate(min(s + 50, linea.length))
    return math.degrees(math.atan2(b.y - a.y, b.x - a.x))


def mancha(centro, radio, n=18, ruido=0.25) -> Polygon:
    cx, cy = centro
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    r = radio * (1 + rng.uniform(-ruido, ruido, n))
    return Polygon([(cx + ri * math.cos(a), cy + ri * math.sin(a)) for a, ri in zip(ang, r)]).buffer(0)


def lateral(linea: LineString, s: float, dist: float) -> tuple[float, float]:
    """Punto a `dist` metros a la izquierda (+) o derecha (−) de la línea en la abscisa s."""
    p, h = linea.interpolate(s), math.radians(rumbo_en(linea, s) + 90)
    return p.x + dist * math.cos(h), p.y + dist * math.sin(h)


def guardar(gdf: gpd.GeoDataFrame, nombre: str):
    gdf = gdf.to_crs("EPSG:4326")
    gdf["ficticio"] = True
    fc = json.loads(gdf.to_json(drop_id=True))
    for f in fc["features"]:  # 6 decimales ≈ 0.1 m: suficiente y mantiene el archivo pequeño
        f["geometry"]["coordinates"] = _redondear(f["geometry"]["coordinates"])
    salida = {"type": "FeatureCollection", "name": nombre, "metadata": {"ficticio": True, "aviso": AVISO},
              "features": fc["features"]}
    (SALIDA / f"{nombre}.geojson").write_text(json.dumps(salida, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  {nombre}.geojson: {len(gdf)} registros")


def _redondear(c):
    return [_redondear(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 6), round(c[1], 6)]


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    print("Generando maqueta en", SALIDA)

    # ------------------------------------------------------------------ red vial
    troncal = curva((X0, Y0), 20, 22000, amp=(0.35, 0.18))
    defs = [  # id, nombre, sale de, km de salida, lado (+1 norte / −1 sur), largo, tpda, clasificación
        ("RM01", "Ramal Demo El Cafetal", "RD01", 4.0, +1, 5500, 180, "vecinal"),
        ("RM02", "Ramal Demo La Montañita", "RD01", 9.0, +1, 7000, 240, "vecinal"),
        ("RM03", "Ramal Demo Vega Honda", "RD01", 13.0, -1, 4500, 150, "vecinal"),
        ("RM04", "Ramal Demo Los Encinos", "RD01", 17.0, +1, 6000, 110, "penetracion"),
        ("RM05", "Ramal Demo Quebrada Seca", "RD01", 20.0, -1, 5400, 70, "penetracion"),
        ("RM06", "Subramal Demo El Mirador", "RM02", 3.5, +1, 3000, 45, "penetracion"),
    ]
    lineas = {"RD01": troncal}
    red = [{"carretera_id": "RD01", "nombre": "Troncal Demo RD-01", "superficie": "pavimentada", "jerarquia": "troncal",
            "clasificacion": "secundaria", "ancho_m": 6.5, "tpda": 1250, "geometry": troncal}]
    for cid, nombre, madre, km, lado, largo, tpda, clas in defs:
        m = lineas[madre]
        p = m.interpolate(km * 1000)
        linea = curva((p.x, p.y), rumbo_en(m, km * 1000) + lado * rng.uniform(70, 100), largo, amp=(0.5, 0.3), onda=(3800, 1300))
        lineas[cid] = linea
        red.append({"carretera_id": cid, "nombre": nombre, "superficie": "no_pavimentada", "jerarquia": "ramal",
                    "clasificacion": clas, "ancho_m": round(float(rng.uniform(4.0, 5.5)), 1), "tpda": tpda, "geometry": linea})
    red = gpd.GeoDataFrame(red, crs=CRS_M)
    guardar(red.copy(), "red_vial")

    # ------------------------------------------------------------------ cauces
    cauces = []
    for i, (km, nombre, orden) in enumerate([(6.2, "Río Demo Grande", 3), (12.1, "Río Demo Chiquito", 2), (18.6, "Quebrada Demo Honda", 2)]):
        p = troncal.interpolate(km * 1000)
        h = rumbo_en(troncal, km * 1000)
        ini = (p.x + 7500 * math.cos(math.radians(h + 95)), p.y + 7500 * math.sin(math.radians(h + 95)))
        cauces.append({"nombre": nombre, "orden": orden, "geometry": curva(ini, h - 85, 13000, amp=(0.3, 0.25), onda=(4100, 1500))})
    for cid, s, nombre in [("RM02", 5200, "Quebrada Demo El Salto"), ("RM04", 2600, "Quebrada Demo Los Encinos"), ("RM01", 3100, "Quebrada Demo El Cafetal")]:
        l = lineas[cid]
        h = rumbo_en(l, s)
        ini = lateral(l, s, 1400)
        cauces.append({"nombre": nombre, "orden": 1, "geometry": curva(ini, h - 90 + rng.uniform(-15, 15), 2800, amp=(0.3, 0.2), onda=(1900, 800))})
    cauces = gpd.GeoDataFrame(cauces, crs=CRS_M)
    guardar(cauces.copy(), "cauces")

    # ------------------------------------------------------------------ comunidades, escuelas, salud
    nombres = iter(["San Demo del Valle", "El Ejemplo", "Las Pruebas", "Nueva Maqueta", "El Ensayo", "Los Modelos", "La Muestra",
                    "Agua Ficticia", "Cerro Simulado", "El Borrador", "Las Plantillas", "Monte Supuesto", "La Prueba Arriba",
                    "El Prototipo", "Valle Inventado", "Los Bosquejos", "Piedra Demo", "El Boceto", "La Ensayada", "Ojo de Demo",
                    "Plan de Muestra", "El Croquis", "Las Simuladas", "Lomas del Ejemplo", "El Esquema", "Buena Maqueta",
                    "Portillo Demo", "El Trazo", "Las Figuradas", "Rincón Supuesto"])
    com = [{"nombre": "Cabecera Demo", "poblacion": 6200, "viviendas": 1380, "geometry": Point(X0 - 150, Y0 + 120)}]
    for cid, linea in lineas.items():
        s = rng.uniform(1300, 2300) if cid == "RD01" else rng.uniform(900, 1500)
        while s < linea.length - 150:
            x, y = lateral(linea, s, rng.choice([-1, 1]) * rng.uniform(80, 750))
            pob = int(rng.uniform(600, 2400)) if cid == "RD01" else int(rng.uniform(140, 950))
            com.append({"nombre": next(nombres), "poblacion": pob, "viviendas": int(pob / rng.uniform(4.2, 5.2)), "geometry": Point(x, y)})
            s += rng.uniform(2300, 3400) if cid == "RD01" else rng.uniform(1500, 2300)
    for cid, s, d in [("RM04", 5800, 3600), ("RM05", 3000, -3300)]:  # dos comunidades fuera del área de influencia
        com.append({"nombre": next(nombres) + " (aislada)", "poblacion": int(rng.uniform(180, 420)), "viviendas": 70,
                    "geometry": Point(*lateral(lineas[cid], s, d))})
    com = gpd.GeoDataFrame(com, crs=CRS_M)
    guardar(com.copy(), "comunidades")

    esc = [{"nombre": f"Centro educativo demo {c.nombre}", "nivel": "básica" if c.poblacion < 1500 else "básica y media",
            "geometry": Point(c.geometry.x + rng.uniform(-140, 140), c.geometry.y + rng.uniform(-140, 140))}
           for c in com.itertuples() if c.poblacion >= 380 and "aislada" not in c.nombre]
    guardar(gpd.GeoDataFrame(esc, crs=CRS_M), "escuelas")

    salud = [("Centro de salud demo Cabecera", "centro con médico", (X0 + 200, Y0 - 150)),
             ("Unidad de salud demo km 11", "unidad rural", lateral(troncal, 11000, 180)),
             ("Unidad de salud demo km 21", "unidad rural", lateral(troncal, 21200, -160)),
             ("Unidad de salud demo La Montañita", "unidad rural", lateral(lineas["RM02"], 3300, 140))]
    guardar(gpd.GeoDataFrame([{"nombre": n, "tipo": t, "geometry": Point(*xy)} for n, t, xy in salud], crs=CRS_M), "centros_salud")

    # ------------------------------------------------------------------ puntos de interés (farmacias, clínicas, mercados, acopio, albergues)
    # Generador propio: no consume `rng`, así el resto de la maqueta queda idéntico al regenerar.
    rng_pi = np.random.default_rng(9051)
    ordenadas = com[~com.nombre.str.contains("aislada")].sort_values("poblacion", ascending=False)
    cabecera, grandes = ordenadas.iloc[0], ordenadas.iloc[1:]

    def cerca(p, r=110):
        return Point(p.x + rng_pi.uniform(-r, r), p.y + rng_pi.uniform(-r, r))

    pi = [{"nombre": "Farmacia demo Cabecera Centro", "tipo": "farmacia", "geometry": cerca(cabecera.geometry)},
          {"nombre": "Farmacia demo Cabecera Norte", "tipo": "farmacia", "geometry": cerca(cabecera.geometry, 300)},
          {"nombre": "Clínica privada demo Cabecera", "tipo": "clinica", "geometry": cerca(cabecera.geometry)},
          {"nombre": "Mercado municipal demo Cabecera", "tipo": "mercado", "geometry": cerca(cabecera.geometry)},
          {"nombre": "Albergue demo Cabecera (gimnasio)", "tipo": "albergue", "geometry": cerca(cabecera.geometry, 250)}]
    for c in grandes.itertuples():                                   # las comunidades medianas tienen farmacia; la más grande, además clínica y mercado
        if c.poblacion >= 1500:
            pi.append({"nombre": f"Farmacia demo {c.nombre}", "tipo": "farmacia", "geometry": cerca(c.geometry)})
    mayor = grandes.iloc[0]
    pi += [{"nombre": f"Clínica privada demo {mayor.nombre}", "tipo": "clinica", "geometry": cerca(mayor.geometry)},
           {"nombre": f"Mercado demo {mayor.nombre}", "tipo": "mercado", "geometry": cerca(mayor.geometry)}]
    for cid, s, d, nom in [("RM01", 3800, 260, "Acopio de café demo Loma Alta"), ("RM02", 4500, -280, "Acopio de café demo Quebrada Seca"),
                           ("RM04", 4300, 240, "Acopio de café demo Camino Real")]:
        pi.append({"nombre": nom, "tipo": "acopio", "geometry": Point(*lateral(lineas[cid], s, d))})
    for nom, xy in [("Albergue demo km 11 (escuela)", lateral(troncal, 11000, 220)), ("Albergue demo La Montañita (iglesia)", lateral(lineas["RM02"], 3300, -200))]:
        pi.append({"nombre": nom, "tipo": "albergue", "geometry": Point(*xy)})
    guardar(gpd.GeoDataFrame(pi, crs=CRS_M), "puntos_interes")

    # ------------------------------------------------------------------ zonas productivas
    zp = []
    for cid, s, d, r, cultivo in [("RM01", 3800, 500, 850, "cafe"), ("RM01", 5200, -400, 600, "cafe"), ("RM02", 4500, -700, 900, "cafe"),
                                  ("RM02", 6500, 500, 700, "cafe"), ("RM06", 1800, 450, 550, "cafe"), ("RM04", 4300, 600, 800, "cafe"),
                                  ("RM03", 2500, 500, 750, "granos_basicos"), ("RM03", 4000, -450, 600, "hortalizas"),
                                  ("RM05", 2800, 550, 900, "ganaderia"), ("RD01", 7500, -900, 700, "granos_basicos"),
                                  ("RD01", 15500, 900, 650, "hortalizas")]:
        zp.append({"cultivo": cultivo, "nombre": f"Zona demo {cultivo} {len(zp) + 1}", "geometry": mancha(lateral(lineas[cid], s, d), r)})
    guardar(gpd.GeoDataFrame(zp, crs=CRS_M), "zonas_productivas")

    # ------------------------------------------------------------------ área protegida y bosque
    fin6 = lineas["RM06"]
    h6 = math.radians(rumbo_en(fin6, fin6.length))
    centro_ap = (fin6.coords[-1][0] + 1150 * math.cos(h6), fin6.coords[-1][1] + 1150 * math.sin(h6))
    nucleo = mancha(centro_ap, 1500, ruido=0.12)
    amort = mancha(centro_ap, 3300, ruido=0.12).difference(nucleo)
    ap = gpd.GeoDataFrame([
        {"nombre": "Reserva Demo Cerro Ficticio", "zona": "nucleo", "categoria": "reserva biológica (ficticia)", "geometry": nucleo},
        {"nombre": "Reserva Demo Cerro Ficticio", "zona": "amortiguamiento", "categoria": "reserva biológica (ficticia)", "geometry": amort}], crs=CRS_M)
    guardar(ap.copy(), "areas_protegidas")

    bosque = [{"tipo": "latifoliado", "geometry": mancha(centro_ap, 2600, ruido=0.2)},
              {"tipo": "conífera", "geometry": mancha(lateral(lineas["RM04"], 5200, -300), 1300)},
              {"tipo": "mixto", "geometry": mancha(lateral(lineas["RM01"], 4700, 900), 1000)},
              {"tipo": "conífera", "geometry": mancha(lateral(lineas["RM05"], 4800, 200), 900)}]
    guardar(gpd.GeoDataFrame(bosque, crs=CRS_M), "bosque")

    # ------------------------------------------------------------------ amenazas
    am = []
    for c, nivel, ancho in zip(cauces.itertuples(), ["alta", "media", "media"], [160, 120, 100]):
        s = c.geometry.project(c.geometry.intersection(troncal).representative_point()) if c.geometry.intersects(troncal) else c.geometry.length / 2
        am.append({"tipo": "inundacion", "nivel": nivel, "geometry": substring(c.geometry, max(s - 2200, 0), min(s + 2200, c.geometry.length)).buffer(ancho)})
    for cid, s, r, nivel in [("RM02", 5600, 1100, "alta"), ("RM06", 2000, 900, "media"), ("RM04", 4200, 1200, "alta"),
                             ("RM01", 4600, 800, "media"), ("RM05", 4400, 700, "baja")]:
        am.append({"tipo": "deslizamiento", "nivel": nivel, "geometry": mancha(lateral(lineas[cid], s, 150), r)})
    guardar(gpd.GeoDataFrame(am, crs=CRS_M), "amenazas")

    # ------------------------------------------------------------------ grilla de clima y relieve
    minx, miny, maxx, maxy = red.total_bounds
    pts = []
    for x in np.arange(minx - 3000, maxx + 3000, 1500):
        for y in np.arange(miny - 3000, maxy + 3000, 1500):
            p = Point(x, y)
            d = troncal.distance(p)
            norte = 1 if y > troncal.interpolate(troncal.project(p)).y else -1
            pts.append({"lluvia_anual_mm": round(float(1380 + norte * 0.045 * d + rng.normal(0, 40))),
                        "lluvia_max_24h_mm": round(float(np.clip(105 + norte * 0.006 * d + 0.004 * d + rng.normal(0, 9), 70, 230))),
                        "pendiente_pct": round(float(np.clip(3 + 0.0042 * d * (1.15 if norte > 0 else 0.8) + rng.normal(0, 2.5), 1, 45)), 1),
                        "geometry": p})
    guardar(gpd.GeoDataFrame(pts, crs=CRS_M), "clima_grilla")

    # ------------------------------------------------------------------ municipios ficticios (teselación de Voronoi)
    from shapely import voronoi_polygons
    from shapely.geometry import MultiPoint
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
    region = mancha((cx, cy), 68000, n=28, ruido=0.16).intersection(box(cx - 85000, cy - 52000, cx + 85000, cy + 52000))
    semillas = [Point(cx - 76000 + 19000 * i + rng.uniform(-6000, 6000), cy - 44000 + 17500 * j + rng.uniform(-5500, 5500))
                for i in range(9) for j in range(6)]
    celdas = [c.intersection(region) for c in voronoi_polygons(MultiPoint(semillas), extend_to=region.buffer(40000)).geoms]
    celdas = sorted((c for c in celdas if c.area > 4e7), key=lambda c: (round(c.centroid.x / 30000), -c.centroid.y))
    capital = Point(cx + 60000, cy - 30000)          # "ciudad principal" ficticia: lo lejano a ella es más pobre y aislado
    dmax = max(c.centroid.distance(capital) for c in celdas)
    lim, ind, inf = [], [], []
    rng2 = np.random.default_rng(20261116)           # generador APARTE: añadir el INFORM ficticio no altera los demás datos de maqueta
    for k, c in enumerate(celdas, start=1):
        depto = "ABCDE"[min(int((c.centroid.x - (cx - 85000)) / 34000), 4)]
        codigo = f"99{k:02d}"                        # prefijo 99: no existe en la codificación real (01–18)
        lim.append({"codigo": codigo, "municipio": f"Municipio Demo {k:02d}", "departamento": f"Departamento Demo {depto}", "geometry": c})
        r = c.centroid.distance(capital) / dmax      # lejanía 0–1
        m = float(np.clip((c.centroid.y - (cy - 52000)) / 104000, 0, 1))   # "montaña" 0–1 (norte)
        z = lambda sd: float(rng.normal(0, sd))
        pob = int(np.clip(70000 * math.exp(-3.2 * r) * rng.uniform(0.6, 1.5) + 4500, 3000, 120000))
        km = float(np.clip(c.area / 1e6 * rng.uniform(0.25, 0.5), 15, 400))
        mal = float(np.clip(18 + 50 * r + 12 * m + z(8), 3, 95))
        ind.append({
            "codigo": codigo, "poblacion": pob,
            "pobreza_nbi_pct": round(float(np.clip(28 + 48 * r + z(7), 8, 92)), 1),
            "analfabetismo_pct": round(float(np.clip(6 + 24 * r + z(3.5), 2, 45)), 1),
            "ingreso_per_capita_hnl": round(float(np.clip(6200 - 3900 * r + z(450), 1100, 9000))),
            "desempleo_pct": round(float(np.clip(7 + 5 * (1 - r) + z(2), 2, 20)), 1),
            "tiempo_salud_min": round(float(np.clip(12 + 70 * r * (0.6 + 0.8 * m) + z(8), 5, 180))),
            "tiempo_escuela_min": round(float(np.clip(15 + 85 * r * (0.6 + 0.8 * m) + z(10), 5, 220))),
            "tiempo_cabecera_min": round(float(np.clip(10 + 60 * r + 25 * m + z(8), 5, 200))),
            "red_no_pavimentada_pct": round(float(np.clip(45 + 45 * r + z(8), 10, 100)), 1),
            "red_mal_estado_pct": round(mal, 1),
            "amenaza_deslizamiento_pct": round(float(np.clip(4 + 38 * m + z(6), 0, 70)), 1),
            "amenaza_inundacion_pct": round(float(np.clip(22 - 20 * m + z(5), 0, 45)), 1),
            "sequia_indice": round(float(np.clip(0.75 - 0.6 * m + z(0.1), 0, 1)), 2),
            "lluvia_extrema_mm": round(float(np.clip(95 + 70 * m + z(12), 60, 230))),
            "area_cafe_pct": round(float(np.clip(22 * m * rng.uniform(0.2, 1.4), 0, 40)), 1),
            "empleo_agricola_pct": round(float(np.clip(25 + 45 * r + z(6), 5, 85)), 1),
            "km_red_vial": round(km, 1),
            "costo_brecha_vial_hnl": round(km * mal / 100 * rng.uniform(0.7, 1.6) * 1_000_000, -3),
            "ficticio": True})
        # Índices tipo INFORM FICTICIOS (0–10): se parecen al índice propio pero no son iguales, para que la comparación tenga sentido.
        # H = peligro y exposición, V = vulnerabilidad, C = falta de capacidad (INFORM los combina con media geométrica).
        zz = lambda sd: float(rng2.normal(0, sd))
        H = float(np.clip(3.4 + 3.0 * m + 1.4 * (1 - m) * rng2.uniform(0.3, 1.0) + zz(0.5), 1, 9.5))
        V = float(np.clip(2.2 + 5.6 * r + zz(0.9), 1, 9.5))
        C = float(np.clip(2.8 + 4.0 * r + zz(1.1), 1, 9.5))
        riesgo = float((H * V * C) ** (1 / 3))
        cambio = lambda base, esc: float(np.clip(base + esc * (0.5 + 0.7 * m) + zz(0.12), 0, 10))
        inf.append({"codigo": codigo, "riesgo_actual": round(riesgo, 2),
                    "riesgo_2050_optimista": round(cambio(riesgo, 0.25), 2), "riesgo_2050_pesimista": round(cambio(riesgo, 0.6), 2),
                    "riesgo_2090_optimista": round(cambio(riesgo, 0.3), 2), "riesgo_2090_pesimista": round(cambio(riesgo, 1.1), 2),
                    "peligro_exposicion": round(H, 2), "vulnerabilidad": round(V, 2), "capacidad_respuesta": round(C, 2), "ficticio": True})
    guardar(gpd.GeoDataFrame(lim, crs=CRS_M), "limites_admin")
    pd.DataFrame(ind).to_csv(SALIDA / "indicadores_municipales.csv", index=False)
    print(f"  indicadores_municipales.csv: {len(ind)}")
    inf_df = pd.DataFrame(inf)
    inf_df["rango"] = inf_df["riesgo_actual"].rank(ascending=False, method="min").astype(int)      # 1 = el municipio con más riesgo
    inf_df.to_csv(SALIDA / "inform_municipal.csv", index=False)
    print(f"  inform_municipal.csv: {len(inf_df)} (ficticio)")
    # Años de referencia FICTICIOS: mezcla deliberada de datos recientes y viejos, como en la realidad.
    anios = {"pobreza_nbi_pct": 2013, "analfabetismo_pct": 2013, "ingreso_per_capita_hnl": 2023, "desempleo_pct": 2023, "tiempo_salud_min": 2024,
             "tiempo_escuela_min": 2024, "tiempo_cabecera_min": 2024, "red_no_pavimentada_pct": 2022, "red_mal_estado_pct": 2022,
             "amenaza_deslizamiento_pct": 2019, "amenaza_inundacion_pct": 2019, "sequia_indice": 2021, "lluvia_extrema_mm": 2021,
             "area_cafe_pct": 2020, "empleo_agricola_pct": 2013}
    pd.DataFrame([{"campo": c, "anio": a, "fuente": "Año y fuente FICTICIOS de maqueta", "nota": None} for c, a in anios.items()]
                 ).to_csv(SALIDA / "anios_indicadores.csv", index=False)
    print(f"  anios_indicadores.csv: {len(anios)} (ficticio)")

    # ------------------------------------------------------------------ inspecciones y daños
    def deterioro(cid: str, s_km: float, largo_km: float) -> float:
        """0 = perfecto, 1 = destruido. Patrón inventado: la troncal tiene dos zonas malas; los ramales empeoran hacia el final."""
        if cid == "RD01":
            q = 0.2 + 0.45 * math.exp(-((s_km - 9.5) / 2.0) ** 2) + 0.78 * math.exp(-((s_km - 15.8) / 1.5) ** 2)
        elif cid == "RM03":
            q = 0.12 + 0.1 * s_km / largo_km           # regravado reciente
        else:
            base = {"RM01": 0.30, "RM02": 0.42, "RM04": 0.38, "RM05": 0.5, "RM06": 0.55}[cid]
            q = base + 0.45 * s_km / largo_km
        return float(np.clip(q + rng.normal(0, 0.06), 0.02, 1.0))

    def sev(q):
        return "baja" if q < 0.35 else "media" if q < 0.65 else "alta"

    insp, danos = [], []

    def inspeccionar(cid, ini, fin, fecha, metodo, q):
        iid = f"INS-{fecha[:4]}-{cid}-{int(round(ini * 1000)):05d}"
        superficie = "pavimentada" if cid == "RD01" else "no_pavimentada"
        fila = {"inspeccion_id": iid, "carretera_id": cid, "km_ini": round(ini, 3), "km_fin": round(fin, 3), "fecha": fecha,
                "superficie": superficie, "metodo": metodo, "espesor_grava_cm": "", "alcantarillas_requeridas": 0}
        u = lambda: float(rng.uniform(0.55, 1.0))
        if superficie == "pavimentada":
            lista = [("grieta_longitudinal", 60 * q * u(), sev(q)), ("grieta_transversal", 30 * q * u(), sev(q))]
            if q > 0.35: lista.append(("piel_cocodrilo", 55 * (q - 0.3) * u(), sev(q)))
            if q > 0.45: lista.append(("bache", 12 * (q - 0.4) * u(), sev(q)))
            if q > 0.5: lista.append(("ahuellamiento", 30 * (q - 0.4) * u(), sev(q - 0.1)))
        else:
            k = 0.6
            lista = [("bache", 35 * q * u() * k, sev(q)), ("ahuellamiento", 30 * q * u() * k, sev(q)),
                     ("corrugacion", 25 * q * u() * k, sev(q - 0.1)), ("seccion_transversal", 40 * q * u() * k, sev(q)),
                     ("perdida_grava", 50 * q * u() * k, sev(q)), ("polvo", 60 * u(), "baja")]
            if q > 0.3: lista.append(("drenaje_deficiente", 60 * (q - 0.2) * u() * k, sev(q)))
            if q > 0.5: lista.append(("erosion", 45 * (q - 0.4) * u() * k, sev(q)))
            fila["espesor_grava_cm"] = round(float(np.clip(15 * (1 - q) + rng.normal(0, 1.2), 0, 18)), 1)
            seg = substring(lineas[cid], ini * 1000, fin * 1000)
            if cauces.intersects(seg).any() and q > 0.4:
                fila["alcantarillas_requeridas"] = 1
            elif q > 0.75 and rng.random() < 0.4:
                fila["alcantarillas_requeridas"] = 1
        insp.append(fila)
        danos.extend({"inspeccion_id": iid, "tipo": t, "severidad": s, "extension_pct": round(e, 1)} for t, e, s in lista if e >= 0.3)

    for cid, linea in lineas.items():
        L = linea.length / 1000
        paso = 1.0 if cid == "RD01" else 0.5
        limite = L - 1.5 if cid == "RM05" else L        # los últimos 1.5 km de RM05 quedan SIN inspección (a propósito)
        s = 0.0
        while s < limite - 1e-6:
            fin = min(s + paso, limite)
            if limite - fin < 0.15:
                fin = limite
            inspeccionar(cid, s, fin, "2026-09-15", "modelo_vision" if cid == "RD01" else "visual", deterioro(cid, (s + fin) / 2, L))
            s = fin
    for s in range(0, 5):  # inspección anterior de la troncal: debe quedar superada por la de 2026
        inspeccionar("RD01", s, s + 1, "2025-03-10", "visual", max(0.05, deterioro("RD01", s + 0.5, 22) - 0.08))
    pd.DataFrame(insp).to_csv(SALIDA / "inspecciones.csv", index=False)
    pd.DataFrame(danos).to_csv(SALIDA / "danos.csv", index=False)
    print(f"  inspecciones.csv: {len(insp)}  ·  danos.csv: {len(danos)}")

    # ------------------------------------------------------------------ proyectos
    proyectos = [
        {"id": "P-001", "nombre": "Mejoramiento Ramal Demo Quebrada Seca", "carretera_id": "RM05", "km_ini": 0, "km_fin": 5.4,
         "descripcion": "Idea presentada por el patronato (ficticio).", "tratamiento": "np_regravado", "presupuesto": None, "costo_real": 0,
         "avance_fisico_pct": 0, "avance_programado_pct": 0, "requisitos_cumplidos": ["problema"], "aprobaciones": {}, "hitos": [], "lecciones": []},
        {"id": "P-002", "nombre": "Regravado y drenaje Ramal Demo La Montañita", "carretera_id": "RM02", "km_ini": 0, "km_fin": 7.0,
         "descripcion": "Perfil en elaboración; falta el tamizaje ambiental.", "tratamiento": "np_regravado", "presupuesto": 5200000, "costo_real": 0,
         "avance_fisico_pct": 0, "avance_programado_pct": 0, "requisitos_cumplidos": ["problema", "condicion", "beneficiarios", "alternativas"],
         "aprobaciones": {"G1": {"fecha": "2026-06-02", "rol": "Unidad técnica municipal"}}, "hitos": [], "lecciones": []},
        {"id": "P-003", "nombre": "Recapeo Troncal Demo km 8–11", "carretera_id": "RD01", "km_ini": 8.0, "km_fin": 11.0,
         "descripcion": "Viable; lista para decisión de inversión (puerta G4 lista para aprobar).", "tratamiento": "pav_recapeo",
         "presupuesto": 13800000, "costo_real": 0, "avance_fisico_pct": 0, "avance_programado_pct": 0,
         "requisitos_cumplidos": ["problema", "condicion", "beneficiarios", "alternativas", "tamizaje_amb", "diseno", "presupuesto", "eval_economica", "ambiental", "financiamiento", "priorizacion"],
         "aprobaciones": {"G1": {"fecha": "2026-02-10", "rol": "Unidad técnica"}, "G2": {"fecha": "2026-04-22", "rol": "Unidad técnica"},
                          "G3": {"fecha": "2026-08-30", "rol": "Comité de inversión"}}, "hitos": [], "lecciones": []},
        {"id": "P-004", "nombre": "Rehabilitación Troncal Demo km 14.5–17", "carretera_id": "RD01", "km_ini": 14.5, "km_fin": 17.0,
         "descripcion": "En ejecución con retraso y sobrecosto proyectado.", "tratamiento": "pav_rehabilitacion",
         "presupuesto": 22500000, "costo_real": 12400000, "avance_fisico_pct": 45, "avance_programado_pct": 62,
         "fecha_inicio": "2026-05-04", "fecha_fin_programada": "2026-12-18",
         "requisitos_cumplidos": ["problema", "condicion", "beneficiarios", "alternativas", "tamizaje_amb", "diseno", "presupuesto", "eval_economica", "ambiental", "financiamiento", "priorizacion", "contrato", "cronograma"],
         "aprobaciones": {g: {"fecha": f, "rol": r} for g, f, r in [("G1", "2025-09-01", "Unidad técnica"), ("G2", "2025-11-12", "Unidad técnica"), ("G3", "2026-02-20", "Comité de inversión"), ("G4", "2026-03-15", "Comité de inversión"), ("G5", "2026-05-04", "Supervisión")]},
         "hitos": [{"nombre": "Movilización", "programado": "2026-05-15", "real": "2026-05-20"}, {"nombre": "Fresado y reparación de base", "programado": "2026-08-15", "real": "2026-09-28"},
                   {"nombre": "Carpeta asfáltica", "programado": "2026-11-10", "real": None}, {"nombre": "Señalización y recepción", "programado": "2026-12-18", "real": None}],
         "lecciones": []},
        {"id": "P-005", "nombre": "Regravado Ramal Demo Vega Honda", "carretera_id": "RM03", "km_ini": 0, "km_fin": 4.5,
         "descripcion": "Obra recibida; en cierre (faltan re-medición y lecciones).", "tratamiento": "np_regravado",
         "presupuesto": 2600000, "costo_real": 2710000, "avance_fisico_pct": 100, "avance_programado_pct": 100,
         "fecha_inicio": "2026-02-02", "fecha_fin_programada": "2026-04-30",
         "requisitos_cumplidos": ["problema", "condicion", "beneficiarios", "alternativas", "tamizaje_amb", "diseno", "presupuesto", "eval_economica", "ambiental", "financiamiento", "priorizacion", "contrato", "cronograma", "avance_100", "calidad", "as_built", "liquidacion"],
         "aprobaciones": {g: {"fecha": f, "rol": r} for g, f, r in [("G1", "2025-06-01", "Unidad técnica"), ("G2", "2025-08-01", "Unidad técnica"), ("G3", "2025-11-01", "Comité de inversión"), ("G4", "2025-12-01", "Comité de inversión"), ("G5", "2026-02-02", "Supervisión"), ("G6", "2026-05-12", "Supervisión")]},
         "hitos": [{"nombre": "Conformación de subrasante", "programado": "2026-03-01", "real": "2026-03-05"}, {"nombre": "Colocación de material selecto", "programado": "2026-04-20", "real": "2026-05-06"}],
         "lecciones": ["El banco de material previsto se agotó; identificar dos bancos en la etapa de perfil (lección ficticia)."]},
    ]
    for p in proyectos:
        p["ficticio"] = True
    (SALIDA / "proyectos.json").write_text(json.dumps({"aviso": AVISO, "proyectos": proyectos}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  proyectos.json: {len(proyectos)}")

    (SALIDA / "LEEME.txt").write_text(
        AVISO + "\n\nPara regenerar: python scripts/make_sample_data.py\n"
        "Los datos reales van en data/real/<dataset>/ (ver docs/02_CATALOGO_DATOS.md).\n", encoding="utf-8")
    print(f"Red total: {red.length.sum() / 1000:.1f} km")


if __name__ == "__main__":
    main()
