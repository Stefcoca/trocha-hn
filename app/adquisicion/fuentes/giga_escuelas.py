"""Escuelas de Honduras (Giga, a partir del Ministerio de Educación) recortadas al municipio → `escuelas`. Porta `giga_escuelas.py` y `recortar_municipio.py`.

Lección que este adaptador impone: el recorte es SIEMPRE por el polígono oficial del municipio (COD-AB, `compartida/limites_admin_hn`), nunca por un
rectángulo alrededor de la red (el primero dio 133 escuelas porque mezcló municipios vecinos; el correcto, 67). Corra antes `--solo cod_ab_limites`.
El CSV de Giga es de TODO el país: se guarda una vez en `compartida/_crudo/giga_escuelas/`. Si HDX bloquea la descarga, el adaptador se detiene (regla 7) y pide el archivo a mano.
Criterio en `municipio.yaml → fuentes.giga_escuelas`: la traducción de `education_level` a `nivel`. Un valor que no esté en la tabla NO se adivina: nivel queda vacío y se avisa.
"""
from __future__ import annotations

import io
import json
import time
from datetime import date
from pathlib import Path

import geopandas as gpd
import pandas as pd

from app.adquisicion import http
from app.adquisicion.base import ErrorAdquisicion, Fuente, Municipio, Resultado
from app.adquisicion.util import escribir_json, poligono_municipio
from app.config import leer_yaml
from app.data import normalize

PAQUETE = "https://data.humdata.org/api/3/action/package_show?id=honduras-school-geolocation-and-connectivity-status"
PAGINA = "https://data.humdata.org/dataset/honduras-school-geolocation-and-connectivity-status"
CSV = "giga_connectivity_data.csv"
COLUMNAS = ("school_name", "longitude", "latitude", "education_level")


class GigaEscuelas(Fuente):
    id = "giga_escuelas"
    destino = "escuelas"
    alcance = "municipio"
    crudo_pais = True
    modo = "auto"
    archivo_salida = "escuelas.geojson"
    archivos_crudo = (CSV, "descarga.json")
    clave = ""                                   # Giga no trae identificador: se compara fila por fila, en el orden del CSV
    instrucciones_manual = (f"descargue el CSV «…connectivity-data.csv» desde {PAGINA} y déjelo como {CSV} (más un descarga.json con la fecha) "
                            "en compartida/_crudo/giga_escuelas/.")

    def descargar(self, m: Municipio, crudo: Path, pedir=None, dormir=None) -> list[Path]:
        dormir = dormir or time.sleep
        pedir = pedir or (lambda url: http.obtener(url, dormir=dormir))
        paquete = json.loads(pedir(PAQUETE))["result"]
        recursos = [r for r in paquete.get("resources", []) if str(r.get("name", "")).endswith("connectivity-data.csv")]
        if not recursos:
            raise ErrorAdquisicion(f"HDX ya no lista un recurso «…connectivity-data.csv» en el dataset; recursos: {[r.get('name') for r in paquete.get('resources', [])]}. "
                                   f"Descárguelo a mano: {self.instrucciones_manual}")
        datos = pedir(recursos[0]["url"])
        df = pd.read_csv(io.BytesIO(datos))
        faltan = [c for c in COLUMNAS if c not in df.columns]
        if faltan:
            raise ErrorAdquisicion(f"El CSV de Giga no trae las columnas {faltan}; trae {list(df.columns)}. ¿Cambió el formato?")
        crudo.mkdir(parents=True, exist_ok=True)
        tmp = crudo / (CSV + ".tmp")
        tmp.write_bytes(datos)
        tmp.replace(crudo / CSV)
        escribir_json(crudo / "descarga.json", {
            "fecha": date.today().isoformat(), "origen": "descargado", "url": recursos[0]["url"], "recurso": recursos[0]["name"], "filas": len(df),
            "licencia_hdx": paquete.get("license_title"), "fuente_hdx": paquete.get("dataset_source"), "ultima_modificacion_hdx": paquete.get("last_modified")})
        return [crudo / CSV, crudo / "descarga.json"]

    def normalizar(self, m: Municipio, crudo: Path) -> Resultado:
        niveles = m.param(self.id, "niveles")
        df = pd.read_csv(crudo / CSV)
        faltan = [c for c in COLUMNAS if c not in df.columns]
        if faltan:
            raise ErrorAdquisicion(f"El CSV de Giga no trae las columnas {faltan}; trae {list(df.columns)}.")
        total = len(df)
        df = df.dropna(subset=["longitude", "latitude"])
        g = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df["longitude"], df["latitude"]), crs=4326)
        dentro = g[g.within(poligono_municipio(m))]               # SIEMPRE el polígono del municipio, nunca un rectángulo
        nivel = dentro["education_level"].map(lambda v: niveles.get(str(v).strip()))
        sin_traducir = dentro.loc[nivel.isna(), "education_level"].astype(str).value_counts().to_dict()
        avisos = [f"education_level {v!r} no está en la tabla `niveles`: {n} fila(s) quedan con nivel vacío (no se adivina)." for v, n in sorted(sin_traducir.items())]
        out = gpd.GeoDataFrame({"nombre": dentro["school_name"].astype(str).values, "nivel": nivel.values}, geometry=dentro.geometry.values, crs=4326)
        ubic = out.geometry.apply(lambda p: (round(p.x, 6), round(p.y, 6))).nunique() if len(out) else 0
        return Resultado(datos=out, avisos=avisos, resumen={"filas_en_el_pais": total, "con_coordenada": len(df), "dentro_del_municipio": len(out), "ubicaciones_distintas": ubic,
                                                            "por_nivel": out["nivel"].fillna("(vacío)").value_counts().to_dict()})

    def validar(self, m: Municipio, r: Resultado) -> list[str]:
        cat = leer_yaml(m.catalog_dir / "datasets.yaml")
        return normalize.validar(r.datos, next(d["interno"] for d in cat["internos"] if d["id"] == "escuelas"))

    def fuente(self, m: Municipio, r: Resultado, crudo: Path) -> dict:
        d = json.loads((crudo / "descarga.json").read_text(encoding="utf-8"))
        res = r.resumen
        notas = (f"Recorte al polígono oficial del municipio de {m.nombre} (COD-AB {m.codigo_cod_ab}, nunca un rectángulo): {res['dentro_del_municipio']} filas en {res['ubicaciones_distintas']} ubicaciones "
                 f"(la preprimaria y la primaria de un mismo local salen como filas separadas). {res['con_coordenada']} de las escuelas del país tienen coordenada en el CSV. Sin matrícula. "
                 f"Nombres en mayúsculas tal como vienen; muchos se repiten en distintas aldeas. El nivel se tradujo con la tabla de municipio.yaml → fuentes → giga_escuelas → niveles. "
                 f"Descarga: {d.get('origen', 'sin dato')}.")
        return {"fuente": "Giga: School Geolocation and Connectivity Status, Honduras (HDX 'honduras-school-geolocation-and-connectivity-status')",
                "institucion": f"Giga (UNICEF-UIT), a partir del dataset del Ministerio de Educación de Honduras ({d.get('fuente_hdx') or 'sin dato'})",
                "fecha_descarga": d["fecha"], "anio_dato": int(d["fecha"][:4]), "url": PAGINA, "licencia": "CC BY (atribución a Giga)", "uso": "libre",
                "redistribucion": "con_atribucion", "licencia_salida": "CC BY 4.0", "atribucion": "Giga (UNICEF-UIT) y Ministerio de Educación de Honduras, vía HDX",
                "publicable": False, "notas": notas, "generado_por": "scripts/adquirir.py --solo giga_escuelas"}
