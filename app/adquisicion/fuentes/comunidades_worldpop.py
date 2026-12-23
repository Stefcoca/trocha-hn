"""Comunidades = las localidades que tienen población estimada → `comunidades`. Porta la parte de `cargar_poblacion.py` que arma las comunidades.

NO descarga nada: se DERIVA de `real/localidades/` (corra antes `--solo geonames_worldpop`). `comunidades` es el dataset que alimenta los beneficiarios, así que solo entran las localidades con población;
una localidad sin estimación no se inventa. Cuando llegue la población del INE por aldea y caserío, reemplaza a esta fuente.
"""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd

from app.adquisicion.base import ErrorAdquisicion, Fuente, Municipio, Resultado
from app.config import leer_yaml
from app.data import normalize
from app.data.fuente import leer_fuente


class ComunidadesWorldpop(Fuente):
    id = "comunidades_worldpop"
    destino = "comunidades"
    alcance = "municipio"
    modo = "derivada"
    archivo_salida = "comunidades.geojson"
    archivos_crudo = ("localidades.geojson", "FUENTE.json")
    clave = ""
    instrucciones_manual = "este dataset se deriva de real/localidades/: corra primero `python scripts/adquirir.py --solo geonames_worldpop`."

    def carpeta_crudo(self, m: Municipio) -> Path:
        return m.real_dir / "localidades"                                    # su «crudo» es la salida de geonames_worldpop

    def normalizar(self, m: Municipio, crudo: Path) -> Resultado:
        loc = gpd.read_file(crudo / "localidades.geojson")
        if "poblacion" not in loc.columns:
            raise ErrorAdquisicion("real/localidades no tiene la columna «poblacion»: ¿se cargó a mano sin estimación? Corra --solo geonames_worldpop.")
        con = loc[loc["poblacion"].notna() & (loc["poblacion"] >= 1)]
        out = gpd.GeoDataFrame({"nombre": con["nombre"].astype(str).values, "poblacion": con["poblacion"].astype(int).values}, geometry=con.geometry.values, crs=4326)
        return Resultado(datos=out, resumen={"localidades": len(loc), "comunidades": len(out), "poblacion_total": int(out["poblacion"].sum()) if len(out) else 0})

    def validar(self, m: Municipio, r: Resultado) -> list[str]:
        cat = leer_yaml(m.catalog_dir / "datasets.yaml")
        return normalize.validar(r.datos, next(d["interno"] for d in cat["internos"] if d["id"] == "comunidades"))

    def fuente(self, m: Municipio, r: Resultado, crudo: Path) -> dict:
        origen, problemas = leer_fuente(crudo)
        if origen is None or problemas:
            raise ErrorAdquisicion(f"El FUENTE.json de real/localidades no es válido ({problemas}); no se puede heredar su fuente.")
        s = r.resumen
        fw = origen.get("fecha_worldpop", origen["fecha_descarga"])
        notas = (f"Comunidades armadas a partir de las localidades con población estimada ≥1 ({s['comunidades']} de {s['localidades']}). "
                 f"{origen.get('metodo_poblacion', 'Sin descripción del método en el FUENTE.json de localidades.')} Ráster de WorldPop del {fw}. Sin viviendas. Cuando llegue la población del INE por aldea y caserío, reemplaza a esta.")
        return {"fuente": "Localidades de GeoNames (nombre y ubicación) + población estimada de WorldPop R2025A 2025", "institucion": origen.get("institucion", "sin dato"),
                "fecha_descarga": origen["fecha_descarga"], "anio_dato": origen.get("anio_dato", 2025), "url": origen.get("url_worldpop", origen.get("url", "")),
                "licencia": origen["licencia"], "uso": origen.get("uso", "libre"), "redistribucion": origen.get("redistribucion", "con_atribucion"),
                "licencia_salida": origen.get("licencia_salida", "CC BY 4.0"), "atribucion": origen.get("atribucion", "GeoNames y WorldPop"), "publicable": False,
                "notas": notas, "generado_por": "scripts/adquirir.py --solo comunidades_worldpop"}
