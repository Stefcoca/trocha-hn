"""Scripts de línea de comandos (sin red ni credenciales)."""
import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import LineString

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ingest  # noqa: E402


def test_ingest_shapefile(tmp_path, capsys):
    shp = tmp_path / "cauces_oficial.shp"
    gpd.GeoDataFrame({"NOMBRE": ["Río Real"]}, geometry=[LineString([(390000, 1568000), (393000, 1568500)])], crs="EPSG:32616").to_file(shp)
    assert ingest.main(["cauces", str(shp), "--salida", str(tmp_path / "out")]) == 0
    out = gpd.read_file(tmp_path / "out" / "cauces.geojson")
    assert out.crs.to_epsg() == 4326 and len(out) == 1
    assert ingest.main(["red_vial", str(shp), "--solo-validar"]) == 1              # le faltan columnas de red vial
    assert "carretera_id" in capsys.readouterr().err
    assert ingest.main(["no_existe", str(shp)]) == 2
    assert ingest.main(["--listar"]) == 0 and "red_vial" in capsys.readouterr().out


def test_raster_a_grilla(tmp_path):
    rasterio = pytest.importorskip("rasterio")
    import numpy as np
    from rasterio.transform import from_origin

    import raster_a_grilla as rg

    ruta = tmp_path / "dem.tif"
    x = np.tile(np.arange(100, dtype="float32") * 3.0, (100, 1))     # sube 3 m cada 30 m → pendiente 10 %
    with rasterio.open(ruta, "w", driver="GTiff", height=100, width=100, count=1, dtype="float32", crs="EPSG:32616",
                       transform=from_origin(400000, 1550000, 30, 30)) as dst:
        dst.write(x, 1)
    pts = gpd.GeoSeries(gpd.points_from_xy([401500], [1548500]), crs="EPSG:32616")
    assert rg.pendiente_media(ruta, pts, 250, "EPSG:32616")[0] == pytest.approx(10, abs=0.5)
    assert rg.muestrear(ruta, pts)[0] == pytest.approx(150, abs=3)
    assert len(rg.grilla((0, 0, 2000, 1000), 1000, 0)) == 6


# ---------------- Subir a Supabase (sin red: el cliente es de mentira) ----------------
import shutil  # noqa: E402

import subir_a_supabase as sup  # noqa: E402

FUENTE_OK = {"fuente": "OpenStreetMap vía Overpass API", "fecha_descarga": "2026-12-01", "licencia": "ODbL (VERIFICAR alcance)", "anio_dato": 2026}


class _Consulta:
    def __init__(self, cliente, tabla):
        self.c, self.t = cliente, tabla

    def select(self, *a, **k):
        return self

    def limit(self, *a):
        return self

    def insert(self, filas):
        self.c.llamadas.append(("insert", self.t, filas))
        return self

    def delete(self):
        self.c.llamadas.append(("delete", self.t, None))
        return self

    @property
    def not_(self):
        return self

    def is_(self, *a):
        return self

    def execute(self):
        if self.t == "fuentes_datos" and self.c.sin_tabla_fuentes:
            raise RuntimeError('relation "public.fuentes_datos" does not exist')

        class R:
            count = self.c.existentes.get(self.t, 0)
        return R()


class _ClienteFalso:
    def __init__(self, existentes=None, sin_tabla_fuentes=False):
        self.existentes, self.llamadas, self.sin_tabla_fuentes = existentes or {}, [], sin_tabla_fuentes

    def table(self, nombre):
        return _Consulta(self, nombre)

    def tablas_tocadas(self):
        return [t for _, t, _ in self.llamadas]


def _real_con_red_y_cauces(tmp_path, con_fuente=True):
    """Una carpeta de datos reales mínima: la red de la maqueta y cauces como líneas simples, cada uno con su FUENTE.json."""
    for ds, archivo in (("red_vial", "red_vial.geojson"), ("cauces", "cauces.geojson")):
        (tmp_path / ds).mkdir()
        shutil.copy(ROOT / "data" / "sample" / archivo, tmp_path / ds / archivo)
        if con_fuente:
            (tmp_path / ds / "FUENTE.json").write_text(json.dumps(FUENTE_OK), encoding="utf-8")
    return tmp_path


def _preparado(tmp_path):
    origen = _real_con_red_y_cauces(tmp_path)
    datos = sup.preparar(["cauces", "red_vial"], sup.LocalBackend(real_dir=origen))
    fuentes = {d: sup.leer_fuente(origen, d)[0] for d in datos}
    return datos, fuentes


def test_subir_prepara_filas_con_geometria_en_ewkt_y_cauces_multi(tmp_path):
    datos = sup.preparar(["red_vial", "cauces"], sup.LocalBackend(real_dir=_real_con_red_y_cauces(tmp_path)))
    r = datos["red_vial"][0]
    assert r["geom"].startswith("SRID=4326;LINESTRING") and r["carretera_id"] and "ancho_m" in r
    assert all(f["geom"].startswith("SRID=4326;MULTILINESTRING") for f in datos["cauces"])      # la tabla exige Multi*
    assert all(v is None or not (isinstance(v, float) and v != v) for f in datos["red_vial"] for v in f.values())   # sin NaN


def test_subir_nunca_sube_la_maqueta(tmp_path):
    with pytest.raises(ValueError, match="REALES"):
        sup.preparar(["escuelas"], sup.LocalBackend(real_dir=tmp_path))           # sin archivo real: cae a la maqueta


def test_subir_exige_una_fuente_valida_para_cada_dataset(tmp_path):
    origen = _real_con_red_y_cauces(tmp_path, con_fuente=False)
    assert "sin fuente" in sup.leer_fuente(origen, "red_vial")[1]
    (origen / "red_vial" / "FUENTE.json").write_text(json.dumps({"fuente": "SIT"}), encoding="utf-8")
    assert "faltan" in sup.leer_fuente(origen, "red_vial")[1]                    # sin fecha ni licencia
    (origen / "red_vial" / "FUENTE.json").write_text(json.dumps({**FUENTE_OK, "fecha_descarga": "1/12/2026"}), encoding="utf-8")
    assert "AAAA-MM-DD" in sup.leer_fuente(origen, "red_vial")[1]
    (origen / "red_vial" / "FUENTE.json").write_text("no es json", encoding="utf-8")
    assert "JSON" in sup.leer_fuente(origen, "red_vial")[1]
    (origen / "red_vial" / "FUENTE.json").write_text(json.dumps({**FUENTE_OK, "licencia": "VERIFICAR"}), encoding="utf-8")
    assert sup.leer_fuente(origen, "red_vial") == ({**FUENTE_OK, "licencia": "VERIFICAR"}, None)      # «VERIFICAR» se admite: se dice, no se oculta


def test_subir_respeta_el_orden_y_deja_una_fuente_por_carga(tmp_path):
    datos, fuentes = _preparado(tmp_path)
    ok = _ClienteFalso()
    hechos = sup.subir(ok, datos, fuentes)
    assert ok.tablas_tocadas() == ["carreteras", "fuentes_datos", "cauces", "fuentes_datos"]          # la red antes que lo que la referencia
    assert hechos["carreteras"] == len(datos["red_vial"])
    fila = [f for _, t, f in ok.llamadas if t == "fuentes_datos"][0]
    assert fila["dataset"] == "red_vial" and fila["tabla"] == "carreteras" and fila["registros"] == len(datos["red_vial"])
    assert fila["fuente"] == FUENTE_OK["fuente"] and fila["licencia"] == FUENTE_OK["licencia"] and fila["fecha_descarga"] == "2026-12-01"


def test_subir_se_detiene_sin_tocar_nada_si_falta_algo(tmp_path):
    datos, fuentes = _preparado(tmp_path)
    ocupado = _ClienteFalso({"cauces": 3})
    with pytest.raises(RuntimeError, match="ya tiene 3 filas"):
        sup.subir(ocupado, datos, fuentes)
    sin_004 = _ClienteFalso(sin_tabla_fuentes=True)
    with pytest.raises(RuntimeError, match="004_fuentes_datos"):
        sup.subir(sin_004, datos, fuentes)
    sin_fuente = _ClienteFalso()
    with pytest.raises(RuntimeError, match="Sin fuente"):
        sup.subir(sin_fuente, datos, {"red_vial": fuentes["red_vial"]})
    assert ocupado.llamadas == [] and sin_004.llamadas == [] and sin_fuente.llamadas == []          # ni insertó ni borró nada


def test_subir_reemplazar_solo_borra_las_tablas_elegidas_y_no_las_fuentes(tmp_path):
    datos, fuentes = _preparado(tmp_path)
    con = _ClienteFalso({"cauces": 3})
    sup.subir(con, datos, fuentes, reemplazar=True)
    borradas = [t for op, t, _ in con.llamadas if op == "delete"]
    assert sorted(borradas) == ["carreteras", "cauces"]            # el historial de fuentes se conserva


def test_subir_ensayo_no_usa_la_llave_ni_la_red(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(sup.settings, "supabase_url", "")
    monkeypatch.setattr(sup.settings, "supabase_service_key", "")
    origen = _real_con_red_y_cauces(tmp_path)
    assert sup.main(["red_vial", "--origen", str(origen)]) == 0
    salida = capsys.readouterr().out
    assert "ENSAYO" in salida and "OpenStreetMap" in salida and "2026-12-01" in salida      # la fuente se ve en el ensayo
    assert sup.main(["red_vial", "--origen", str(origen), "--ejecutar"]) == 3               # sin llave: se niega antes de tocar nada
    assert sup.main(["algo_raro"]) == 1 and sup.main([]) == 1


def test_subir_sin_fuente_no_pasa_ni_en_ensayo(tmp_path, capsys):
    origen = _real_con_red_y_cauces(tmp_path, con_fuente=False)
    assert sup.main(["red_vial", "--origen", str(origen)]) == 5
    assert "SIN FUENTE" in capsys.readouterr().out
