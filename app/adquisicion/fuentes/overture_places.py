"""Otros lugares (comercios, oficinas, servicios) desde Overture Maps, tema Places → `otros_lugares`. SOLO se muestran en el mapa: no alimentan ningún cálculo ni la cobertura de servicios.

Recorte siempre por el polígono COD-AB del municipio. Se omiten las categorías de `municipio.yaml → fuentes.overture_places.categorias_excluidas` (relieve, hidrografía, sitios históricos: ya hay capa de cauces).
Esa lista está RECONSTRUIDA del resultado de la prueba de Lepaterique (el script original no se conservó): es un supuesto. La categoría va tal cual la da la fuente, en inglés; la confianza se redondea a 2 decimales.
SIN VERIFICAR: ningún lugar fue comprobado en campo y la cobertura en zona rural es parcial. LICENCIA: la de Places depende de cada fuente (campo `sources`); VERIFICAR antes de redistribuir.

DESCARGA EN VIVO: NO PROBADA. Lee GeoParquet de S3 con `pyarrow` (dependencia opcional, no está en requirements.txt); sin ella el adaptador se detiene y dice cómo continuar. Con un crudo ya bajado
(places_caja.geojson + descarga.json en crudo/overture_places/) todo lo demás sí funciona.
"""
from __future__ import annotations

import json
import time
from datetime import date
from pathlib import Path

import geopandas as gpd

from app.adquisicion.base import ErrorAdquisicion, Fuente, Municipio, Resultado
from app.adquisicion.util import escribir_json, leer_geojson, poligono_municipio
from app.config import leer_yaml
from app.data import normalize

CRUDO = "places_caja.geojson"
RAIZ_S3 = "overturemaps-us-west-2/release/{release}/theme=places/type=place/"
COLUMNAS = ("id", "confidence", "names", "basic_category", "sources")


def leer_places_s3(release: str, caja: tuple[float, float, float, float]) -> list[dict]:
    """Lugares de la caja (oeste, sur, este, norte) como features GeoJSON. Requiere pyarrow. NO PROBADA en vivo."""
    try:
        import pyarrow.compute as pc
        import pyarrow.dataset as ds
        from pyarrow import fs
        from shapely import wkb
        from shapely.geometry import mapping
    except ImportError as e:
        raise ErrorAdquisicion("La descarga de Overture necesita `pyarrow` (dependencia opcional): `pip install pyarrow`. También puede bajar el recorte a mano "
                               f"y dejarlo como {CRUDO} (más un descarga.json con la fecha y el release) en crudo/overture_places/.") from e
    w, s, e_, n = caja
    dataset = ds.dataset(RAIZ_S3.format(release=release), filesystem=fs.S3FileSystem(anonymous=True, region="us-west-2"), partitioning="hive")
    filtro = (pc.field("bbox", "xmin") <= e_) & (pc.field("bbox", "xmax") >= w) & (pc.field("bbox", "ymin") <= n) & (pc.field("bbox", "ymax") >= s)
    tabla = dataset.to_table(columns=[*COLUMNAS, "geometry"], filter=filtro)
    feats = []
    for fila in tabla.to_pylist():
        geom = wkb.loads(fila.pop("geometry"))
        feats.append({"type": "Feature", "geometry": mapping(geom), "properties": {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v) for k, v in fila.items()}})
    return feats


def _nombre(names) -> str | None:
    if isinstance(names, str):
        try:
            names = json.loads(names)
        except ValueError:
            return names.strip() or None
    if isinstance(names, dict):
        v = names.get("primary")
        return v.strip() if isinstance(v, str) and v.strip() else None
    return None


class OverturePlaces(Fuente):
    id = "overture_places"
    destino = "otros_lugares"
    alcance = "municipio"
    modo = "auto"
    archivo_salida = "otros_lugares.geojson"
    archivos_crudo = (CRUDO, "descarga.json")
    clave = ""

    def descargar(self, m: Municipio, crudo: Path, pedir=None, dormir=None) -> list[Path]:
        release = str(m.param(self.id, "release"))
        w, s, e, n = poligono_municipio(m).bounds
        feats = (pedir or leer_places_s3)(release, (w, s, e, n))
        escribir_json(crudo / CRUDO, {"type": "FeatureCollection", "features": feats})
        escribir_json(crudo / "descarga.json", {"fecha": date.today().isoformat(), "origen": "descargado", "release": release, "caja": [w, s, e, n], "elementos": len(feats)})
        return [crudo / CRUDO, crudo / "descarga.json"]

    def normalizar(self, m: Municipio, crudo: Path) -> Resultado:
        excluidas = set(m.param(self.id, "categorias_excluidas"))
        d = json.loads((crudo / "descarga.json").read_text(encoding="utf-8"))
        if d.get("release") != str(m.param(self.id, "release")):
            raise ErrorAdquisicion(f"El crudo es del release {d.get('release')} y municipio.yaml pide {m.param(self.id, 'release')}: corra con --refrescar.")
        g = leer_geojson(crudo / CRUDO, ("names", "basic_category", "confidence"))
        en_caja = len(g)
        g = g[g.within(poligono_municipio(m))]                                    # SIEMPRE el polígono del municipio
        dentro = len(g)
        avisos = []
        cat = g["basic_category"].map(lambda v: v if isinstance(v, str) and v else None)
        omitidos = g[cat.isin(excluidas)]
        g, cat = g[~cat.isin(excluidas)], cat[~cat.isin(excluidas)]
        nombres = g["names"].map(_nombre)
        sin_nombre = int(nombres.isna().sum())
        if sin_nombre:
            avisos.append(f"{sin_nombre} lugar(es) sin nombre quedaron fuera (no hay qué mostrar).")
        ok = nombres.notna()
        conf = g["confidence"].astype(float).round(2)
        out = gpd.GeoDataFrame({"nombre": nombres[ok].values, "categoria": cat[ok].fillna("").values, "confianza": conf[ok].values}, geometry=g.geometry[ok].values, crs=4326)
        return Resultado(datos=out, avisos=avisos, resumen={"en_la_caja": en_caja, "dentro_del_municipio": dentro, "omitidos_por_categoria": len(omitidos), "lugares": len(out),
                                                            "release": d.get("release"), "categorias_omitidas": sorted(omitidos["basic_category"].dropna().unique().tolist())})

    def validar(self, m: Municipio, r: Resultado) -> list[str]:
        cat = leer_yaml(m.catalog_dir / "datasets.yaml")
        return normalize.validar(r.datos, next(d["interno"] for d in cat["internos"] if d["id"] == "otros_lugares"))

    def fuente(self, m: Municipio, r: Resultado, crudo: Path) -> dict:
        d = json.loads((crudo / "descarga.json").read_text(encoding="utf-8"))
        s = r.resumen
        notas = (f"SIN VERIFICAR: ningún lugar fue comprobado en campo, y la cobertura en una zona rural es parcial (Google Maps trae más). Recortado por el POLÍGONO del municipio de {m.nombre} (COD-AB {m.codigo_cod_ab}), no por rectángulo: "
                 f"{s['en_la_caja']} lugares en la caja, {s['en_la_caja'] - s['dentro_del_municipio']} fuera del polígono, {s['omitidos_por_categoria']} de categorías omitidas ({', '.join(s['categorias_omitidas']) or 'ninguna'}; ya hay capa de cauces), "
                 f"{s['lugares']} en esta capa. `confianza` es la que da Overture (0 a 1). Solo se muestran; no alimentan ningún cálculo. Lista de categorías omitidas: supuesto reconstruido de la prueba de Lepaterique. "
                 f"Descarga: {d.get('origen', 'sin dato')}.")
        return {"fuente": f"Overture Maps Foundation, tema Places, release {d['release']}",
                "institucion": "Overture Maps Foundation (datos de Meta, Microsoft y otros; la procedencia de cada lugar viene en su campo `sources`)", "fecha_descarga": d["fecha"], "anio_dato": int(d["release"][:4]),
                "url": "https://overturemaps.org/", "licencia": "VERIFICAR (la licencia de Places depende de cada fuente; no redistribuir sin revisarla)", "redistribucion": "no",
                "publicable": False, "notas": notas, "generado_por": "scripts/adquirir.py --solo overture_places"}
