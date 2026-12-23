"""Dibuja la «hoja» de Lepaterique del sitio público a partir de los datos reales de data/real/.

Entrada:  data/real/dem, data/real/cauces, data/real/localidades y los tramos de la app
          (curl http://127.0.0.1:8000/api/tramos -o tramos.json con la app encendida).
Salida:   sitio/src/sheet.svg  (SVG en línea: curvas de nivel, ríos, tramos de 500 m, nombres de lugares).

Uso:  .venv/Scripts/python.exe -X utf8 sitio/tools/make_sheet.py tramos.json

Lo que NO dibuja, a propósito: comunidades por hogar, escuelas, la matriz INFORM ni el mapa de vulnerabilidad.
Los tramos se dibujan sin color de condición porque ninguno está inspeccionado.
Atribución que debe acompañar la hoja: Copernicus DEM GLO-30, © OpenStreetMap contributors (ODbL), GeoNames (CC BY 4.0).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import contourpy
import numpy as np
import rasterio
from pyproj import Transformer
from shapely.geometry import LineString, Point, box, shape

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "sitio" / "src" / "sheet.svg"
UNIDAD_M = 10.0          # 1 unidad del SVG = 10 m
MARGEN = (54, 54, 54, 96)  # izquierda, arriba, derecha, abajo
PASO_MENOR = 20          # m entre curvas
PASO_INDICE = 100        # m entre curvas índice
CUADRICULA_M = 2000      # cuadrícula UTM cada 2 km
ENFOQUE = "LEP-031"      # carretera del punto de estudio P-006


def cargar(ruta: Path):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def suavizar(z: np.ndarray, veces: int = 2) -> np.ndarray:
    for _ in range(veces):
        p = np.pad(z, 1, mode="edge")
        z = sum(p[i:i + z.shape[0], j:j + z.shape[1]] for i in range(3) for j in range(3)) / 9.0
    return z


def dms(valor: float, positivo: str, negativo: str) -> str:
    h = positivo if valor >= 0 else negativo
    v = abs(valor)
    g = int(v)
    m = int(round((v - g) * 60))
    if m == 60:
        g, m = g + 1, 0
    return f"{g}°{m:02d}′ {h}"


def main(ruta_tramos: str) -> None:
    t = Transformer.from_crs(4326, 32616, always_xy=True)
    ml, mt, mr, mb = MARGEN

    with rasterio.open(RAIZ / "data/real/dem/dem_lepaterique.tif") as r:
        z = r.read(1).astype(float)
        izq, abajo, der, arriba = r.bounds
        alto, ancho = z.shape
    lon = np.linspace(izq + (der - izq) / ancho / 2, der - (der - izq) / ancho / 2, ancho)
    lat = np.linspace(arriba - (arriba - abajo) / alto / 2, abajo + (arriba - abajo) / alto / 2, alto)
    z = suavizar(z)
    # contourpy pide y ascendente
    lat_a, z_a = lat[::-1], z[::-1, :]

    esquinas = [t.transform(x, y) for x, y in [(izq, abajo), (der, abajo), (der, arriba), (izq, arriba)]]
    e0 = min(c[0] for c in esquinas)
    e1 = max(c[0] for c in esquinas)
    n0 = min(c[1] for c in esquinas)
    n1 = max(c[1] for c in esquinas)
    ancho_u = (e1 - e0) / UNIDAD_M
    alto_u = (n1 - n0) / UNIDAD_M
    W = ancho_u + ml + mr
    H = alto_u + mt + mb

    def px(e, n):
        return (e - e0) / UNIDAD_M + ml, (n1 - n) / UNIDAD_M + mt

    def proyectar(lons, lats):
        e, n = t.transform(np.asarray(lons), np.asarray(lats))
        x, y = px(e, n)
        return np.column_stack([x, y])

    def ruta(coords, cierra=False) -> str:
        pts = [f"{x:.1f},{y:.1f}" for x, y in coords]
        return "M" + "L".join(pts) + ("Z" if cierra else "")

    hoja = box(ml, mt, ml + ancho_u, mt + alto_u)
    partes: list[str] = []

    # --- curvas de nivel
    gen = contourpy.contour_generator(lon, lat_a, z_a)
    zmin, zmax = float(np.nanmin(z)), float(np.nanmax(z))
    nivel0 = int(math.ceil(zmin / PASO_MENOR) * PASO_MENOR)
    niveles = list(range(nivel0, int(zmax) + 1, PASO_MENOR))
    menores, indices, etiquetas = [], [], []
    for k, nivel in enumerate(niveles):
        subs = []
        for linea in gen.lines(nivel):
            if len(linea) < 4:
                continue
            xy = proyectar(linea[:, 0], linea[:, 1])
            ls = LineString(xy).simplify(0.7)
            if ls.length < 6:
                continue
            c = np.array(ls.coords)
            subs.append(ruta(c))
            if nivel % PASO_INDICE == 0 and ls.length > 150:
                mid = len(c) // 2
                dx, dy = c[min(mid + 1, len(c) - 1)] - c[max(mid - 1, 0)]
                ang = math.degrees(math.atan2(dy, dx))
                if ang > 90:
                    ang -= 180
                if ang < -90:
                    ang += 180
                etiquetas.append((c[mid][0], c[mid][1], ang, nivel))
        if subs:
            (indices if nivel % PASO_INDICE == 0 else menores).append((k, nivel, "".join(subs)))

    def grupo_curvas(clase, lista):
        out = [f'<g class="{clase}">']
        for k, nivel, d in lista:
            out.append(f'<path d="{d}" pathLength="1"/>')
        out.append("</g>")
        return "".join(out)

    # --- cuadrícula UTM
    cuadricula = ['<g class="sh-grid">']
    e_ini = math.ceil(e0 / CUADRICULA_M) * CUADRICULA_M
    n_ini = math.ceil(n0 / CUADRICULA_M) * CUADRICULA_M
    etq_e, etq_n = [], []
    e = e_ini
    while e < e1:
        x, _ = px(e, n0)
        cuadricula.append(f'<path d="M{x:.1f},{mt}V{mt + alto_u:.1f}"/>')
        etq_e.append((x, int(e // 1000)))
        e += CUADRICULA_M
    n = n_ini
    while n < n1:
        _, y = px(e0, n)
        cuadricula.append(f'<path d="M{ml},{y:.1f}H{ml + ancho_u:.1f}"/>')
        etq_n.append((y, int(n // 1000)))
        n += CUADRICULA_M
    cuadricula.append("</g>")

    # --- ríos
    rios = cargar(RAIZ / "data/real/cauces/cauces.geojson")["features"]
    agua_gruesa, agua_fina = [], []
    for f in rios:
        g = shape(f["geometry"])
        for ls in (g.geoms if g.geom_type == "MultiLineString" else [g]):
            xy = proyectar(*zip(*ls.coords))[:, :2]
            c = LineString(xy).simplify(0.4)
            if c.length < 4:
                continue
            (agua_gruesa if f["properties"].get("orden", 1) >= 2 else agua_fina).append(ruta(np.array(c.coords)))
    agua = (
        '<g class="sh-water">'
        f'<path class="thin" d="{"".join(agua_fina)}" pathLength="1"/>'
        f'<path class="thick" d="{"".join(agua_gruesa)}" pathLength="1"/>'
        "</g>"
    )

    # --- tramos de 500 m
    tramos = cargar(Path(ruta_tramos))["features"]
    norm, foco, marcas = [], [], []
    n_tramos = 0
    metros = 0.0
    punto_foco = None
    for f in tramos:
        p = f["properties"]
        g = shape(f["geometry"])
        xy = proyectar(*zip(*g.coords))
        ls = LineString(xy)
        recorte = ls.intersection(hoja)
        if recorte.is_empty:
            continue
        partes_l = recorte.geoms if recorte.geom_type == "MultiLineString" else [recorte]
        for s in partes_l:
            if s.geom_type != "LineString" or s.length < 1:
                continue
            d = ruta(np.array(s.coords))
            (foco if p["carretera_id"] == ENFOQUE else norm).append(d)
        n_tramos += 1
        metros += float(p["longitud_m"])
        # marca al final del tramo: perpendicular corta
        if len(ls.coords) >= 2 and hoja.contains(Point(ls.coords[-1])):
            (x1, y1), (x0, y0) = ls.coords[-1], ls.coords[-2]
            dx, dy = x1 - x0, y1 - y0
            norma = math.hypot(dx, dy) or 1
            nx, ny = -dy / norma * 3.6, dx / norma * 3.6
            marcas.append(f"M{x1 - nx:.1f},{y1 - ny:.1f}L{x1 + nx:.1f},{y1 + ny:.1f}")
        if p["tramo_id"] == f"{ENFOQUE}-04000":
            punto_foco = ls.coords[0]
    carreteras = (
        '<g class="sh-roads">'
        f'<path class="track" d="{"".join(norm)}"/>'
        f'<path class="track focus" d="{"".join(foco)}"/>'
        f'<path class="trace" d="{"".join(foco)}" pathLength="1"/>'
        f'<path class="ticks" d="{"".join(marcas)}"/>'
        "</g>"
    )

    # --- lugares (GeoNames): los más poblados dentro de la hoja, sin solaparse
    lugares = cargar(RAIZ / "data/real/localidades/localidades.geojson")["features"]
    cand = []
    for f in lugares:
        x, y = proyectar([f["geometry"]["coordinates"][0]], [f["geometry"]["coordinates"][1]])[0]
        if hoja.buffer(-26).contains(Point(x, y)):
            cand.append((f["properties"].get("poblacion") or 0, f["properties"]["nombre"], x, y))
    cand.sort(reverse=True)
    puestos, nombres = [], []
    for pob, nombre, x, y in cand:
        if any(math.hypot(x - a, y - b) < 70 for a, b in puestos):
            continue
        puestos.append((x, y))
        nombres.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.1"/>'
            f'<text x="{x + 5:.1f}" y="{y + 3:.1f}">{nombre.replace("&", "&amp;")}</text>'
        )
        if len(nombres) >= 14:
            break
    lugares_svg = '<g class="sh-places">' + "".join(nombres) + "</g>"

    # --- etiquetas de cota (máx. 9, separadas)
    cotas, usados = [], []
    for x, y, ang, nivel in etiquetas:
        if not hoja.buffer(-20).contains(Point(x, y)):
            continue
        if any(math.hypot(x - a, y - b) < 110 for a, b in usados):
            continue
        usados.append((x, y))
        cotas.append(f'<text transform="translate({x:.1f} {y:.1f}) rotate({ang:.0f})" text-anchor="middle">{nivel}</text>')
        if len(cotas) >= 9:
            break
    cotas_svg = '<g class="sh-elev">' + "".join(cotas) + "</g>"

    # --- punto de estudio
    foco_svg = ""
    if punto_foco:
        fx, fy = punto_foco
        foco_svg = (
            f'<g class="sh-study"><circle cx="{fx:.1f}" cy="{fy:.1f}" r="7"/><circle cx="{fx:.1f}" cy="{fy:.1f}" r="2.2"/>'
            f'<text x="{fx + 12:.1f}" y="{fy - 8:.1f}">P-006 · km 4.0</text></g>'
        )

    # --- marco, rótulos de cuadrícula y barra de escala
    marco = [
        '<g class="sh-frame">',
        f'<rect class="neat" x="{ml}" y="{mt}" width="{ancho_u:.1f}" height="{alto_u:.1f}"/>',
        f'<rect class="neat2" x="{ml - 4}" y="{mt - 4}" width="{ancho_u + 8:.1f}" height="{alto_u + 8:.1f}"/>',
    ]
    for x, km in etq_e:
        marco.append(f'<text class="lbl" x="{x:.1f}" y="{mt - 10}" text-anchor="middle">{km}</text>')
        marco.append(f'<text class="lbl" x="{x:.1f}" y="{mt + alto_u + 20:.1f}" text-anchor="middle">{km}</text>')
    for y, km in etq_n:
        marco.append(f'<text class="lbl" x="{ml - 10}" y="{y + 3:.1f}" text-anchor="end">{km}</text>')
        marco.append(f'<text class="lbl" x="{ml + ancho_u + 10:.1f}" y="{y + 3:.1f}">{km}</text>')
    # esquinas en grados
    cn = proyectar([izq], [arriba])
    marco.append(
        f'<text class="lbl small" x="{ml}" y="{mt - 26}">{dms(arriba, "N", "S")} · {dms(izq, "E", "W")}</text>'
    )
    marco.append(
        f'<text class="lbl small" x="{ml + ancho_u - 52:.1f}" y="{mt + alto_u + 56:.1f}" text-anchor="end">{dms(abajo, "N", "S")} · {dms(der, "E", "W")}</text>'
    )
    # barra de escala 0-1-2 km
    bx, by = ml, mt + alto_u + 44
    marco.append('<g class="scale">')
    for i in range(4):
        marco.append(f'<rect x="{bx + i * 50}" y="{by}" width="50" height="6" class="{"on" if i % 2 == 0 else "off"}"/>')
    for i, v in enumerate(["0", "0.5", "1", "1.5", "2 km"]):
        marco.append(f'<text class="lbl" x="{bx + i * 50}" y="{by + 20}" text-anchor="middle">{v}</text>')
    marco.append("</g>")
    # norte de cuadrícula
    nx_ = ml + ancho_u - 24
    marco.append(
        f'<g class="north"><path d="M{nx_:.1f},{mt + alto_u + 62:.1f}V{mt + alto_u + 36:.1f}M{nx_ - 5:.1f},{mt + alto_u + 44:.1f}L{nx_:.1f},{mt + alto_u + 36:.1f}L{nx_ + 5:.1f},{mt + alto_u + 44:.1f}"/>'
        f'<text class="lbl" x="{nx_:.1f}" y="{mt + alto_u + 76:.1f}" text-anchor="middle">N</text></g>'
    )
    marco.append("</g>")

    svg = (
        f'<svg class="sheet" viewBox="0 0 {W:.0f} {H:.0f}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="sheet-t sheet-d" preserveAspectRatio="xMidYMid meet">'
        '<title id="sheet-t">{{SHEET_TITLE}}</title><desc id="sheet-d">{{SHEET_DESC}}</desc>'
        f'<defs><clipPath id="sheet-clip"><rect x="{ml}" y="{mt}" width="{ancho_u:.1f}" height="{alto_u:.1f}"/></clipPath></defs>'
        f'<rect class="sh-paper" x="0" y="0" width="{W:.0f}" height="{H:.0f}"/>'
        '<g clip-path="url(#sheet-clip)">'
        + "".join(cuadricula)
        + grupo_curvas("sh-minor", menores)
        + grupo_curvas("sh-index", indices)
        + agua
        + carreteras
        + cotas_svg
        + lugares_svg
        + foco_svg
        + "</g>"
        + "".join(marco)
        + "</svg>"
    )
    SALIDA.write_text(svg, encoding="utf-8")
    print(f"hoja: {SALIDA}  {len(svg) / 1024:.0f} KB  viewBox {W:.0f}x{H:.0f}")
    print(f"niveles {len(niveles)} ({zmin:.0f}–{zmax:.0f} m); tramos en la hoja {n_tramos}/{len(tramos)}; {metros / 1000:.1f} km; lugares rotulados {len(nombres)}")
    print(f"cota rótulos {len(cotas)}; marcas {len(marcas)}; UTM E {e0:.0f}–{e1:.0f} N {n0:.0f}–{n1:.0f}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
