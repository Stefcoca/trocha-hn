"""Límites municipales oficiales (COD-AB, HDX/SINIT) → `limites_admin` en el esquema de la app. Porta `cod_ab.py` y `cargar_limites.py` de la prueba.

Fuente MANUAL: HDX bloquea el acceso automático (regla 7 de CLAUDE.md: no se esquiva). La autora descarga el ZIP y lo deja en
`compartida/_crudo/cod_ab_limites/`. Alcance «país»: los 298 municipios se guardan una vez en `compartida/limites_admin_hn/` (D3).
"""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

import geopandas as gpd

from app.adquisicion.base import ErrorAdquisicion, Fuente, Municipio, Resultado
from app.config import leer_yaml
from app.data import normalize

ZIP = "hnd_admin_boundaries.shp.zip"
CAPA = "hnd_admin2.shp"                      # nivel administrativo 2 = municipios
COLUMNAS_ORIGEN = ("adm2_pcode", "adm2_name", "adm1_name")


class CodAbLimites(Fuente):
    id = "cod_ab_limites"
    destino = "limites_admin"
    destino_pais = "limites_admin_hn"
    alcance = "pais"
    modo = "manual"
    archivo_salida = "limites_admin.geojson"
    archivos_crudo = (ZIP,)
    clave = "codigo"
    instrucciones_manual = (f"descargue «Honduras - Subnational Administrative Boundaries» (COD-AB) en formato shapefile desde https://data.humdata.org/dataset/cod-ab-hnd "
                            f"y deje el archivo {ZIP} en la carpeta de crudo de esta fuente (compartida/_crudo/cod_ab_limites/). HDX bloquea los robots: es a mano.")

    def normalizar(self, m: Municipio, crudo: Path) -> Resultado:
        ruta = crudo / ZIP
        try:
            g = gpd.read_file(f"zip://{ruta.resolve().as_posix()}!{CAPA}")
        except Exception as e:                         # zip dañado, capa ausente, driver
            raise ErrorAdquisicion(f"No se pudo leer {CAPA} dentro de {ZIP}: {e}") from e
        faltan = [c for c in COLUMNAS_ORIGEN if c not in g.columns]
        if faltan:
            raise ErrorAdquisicion(f"{CAPA} no trae las columnas esperadas {faltan}; trae {[c for c in g.columns if c != 'geometry']}. ¿Cambió el formato de HDX?")
        if g.crs is None or g.crs.to_epsg() != 4326:
            g = g.to_crs(4326) if g.crs is not None else g.set_crs(4326)
        lim = gpd.GeoDataFrame({"codigo": g["adm2_pcode"].astype(str).str.replace("HN", "", regex=False), "municipio": g["adm2_name"],
                                "departamento": g["adm1_name"]}, geometry=g.geometry, crs=4326)
        return Resultado(datos=lim, resumen={"municipios": len(lim), "tipos_geometria": lim.geom_type.value_counts().to_dict()})

    def validar(self, m: Municipio, r: Resultado) -> list[str]:
        cat = leer_yaml(m.catalog_dir / "datasets.yaml")
        esquema = next(d["interno"] for d in cat["internos"] if d["id"] == "limites_admin")
        errores = normalize.validar(r.datos, esquema)
        if len(r.datos) and not r.datos["codigo"].str.fullmatch(r"\d{4}").all():
            errores.append("Hay códigos que no son de 4 dígitos (departamento + municipio) después de quitar «HN».")
        if m.codigo_cod_ab and len(r.datos) and m.codigo_cod_ab not in set(r.datos["codigo"]):
            errores.append(f"El código {m.codigo_cod_ab} de municipio.yaml no está en los límites descargados.")
        return errores

    def fuente(self, m: Municipio, r: Resultado, crudo: Path) -> dict:
        sidecar = crudo / "descarga.json"                  # opcional: la autora puede anotar la fecha real de descarga
        if sidecar.is_file():
            fecha = json.loads(sidecar.read_text(encoding="utf-8")).get("fecha") or date.today().isoformat()
            origen_fecha = "indicada en descarga.json"
        else:
            fecha = datetime.fromtimestamp((crudo / ZIP).stat().st_mtime).date().isoformat()
            origen_fecha = "tomada de la fecha del archivo ZIP (no hay descarga.json)"
        notas = (f"Descargado a mano por la autora desde HDX (HDX bloquea el acceso automático); fecha {origen_fecha}. {r.resumen['municipios']} municipios, "
                 "datos válidos desde 2016-10-05 según HDX. codigo = código P sin «HN» (departamento y municipio, 4 dígitos; coincide con los códigos de centros de "
                 "Educación, p. ej. Lepaterique 0809). Los nombres vienen sin acentos.")
        return {"fuente": "Honduras - Subnational Administrative Boundaries (COD-AB), versión v01, nivel administrativo 2 (municipios)",
                "institucion": "OCHA FISS en HDX; fuente original SINIT / Secretaría de Planificación Estratégica de Honduras",
                "fecha_descarga": fecha, "anio_dato": 2016, "url": "https://data.humdata.org/dataset/cod-ab-hnd",
                "licencia": "CC BY-IGO (atribución a OCHA; fuente SINIT)", "uso": "libre", "redistribucion": "con_atribucion",
                "licencia_salida": "CC BY-IGO", "atribucion": "OCHA FISS / SINIT, COD-AB Honduras (HDX)", "publicable": False,
                "notas": notas, "generado_por": "scripts/adquirir.py --solo cod_ab_limites"}
