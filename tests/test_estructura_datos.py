"""Fase 1 de docs/20: carpetas nuevas, municipio.yaml ampliado, campos nuevos de FUENTE.json y manifiesto con huellas."""
import json

import pytest

from app.config import cargar_config, settings
from app.data import manifiesto as mf
from app.data.fuente import es_publicable, leer_fuente, validar_fuente
from app.data.municipio import leer_municipio, validar_municipio

FUENTE_OK = {"fuente": "OpenStreetMap vía Overpass API", "fecha_descarga": "2026-12-01", "licencia": "ODbL (VERIFICAR alcance)"}


# ---------- rutas ----------
def test_rutas_nuevas_con_datos_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "datos_dir", tmp_path)
    monkeypatch.setattr(settings, "municipio", "lepaterique")
    base = tmp_path / "lepaterique"
    assert settings.crudo_dir == base / "crudo" and settings.campo_dir == base / "campo"
    assert settings.manifiesto_path == base / "manifiesto.json"
    assert settings.compartida_dir == tmp_path / "compartida"          # a nivel país, hermana de los municipios


def test_rutas_nuevas_sin_datos_dir_quedan_en_data(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "datos_dir", None)
    monkeypatch.setattr(settings, "municipio", "")
    assert settings.crudo_dir == tmp_path / "crudo" and settings.campo_dir == tmp_path / "campo"
    assert settings.compartida_dir == tmp_path / "compartida"


def test_dos_municipios_comparten_compartida_pero_no_crudo_ni_campo(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "datos_dir", tmp_path)
    monkeypatch.setattr(settings, "municipio", "uno")
    a = (settings.compartida_dir, settings.crudo_dir, settings.campo_dir)
    monkeypatch.setattr(settings, "municipio", "dos")
    b = (settings.compartida_dir, settings.crudo_dir, settings.campo_dir)
    assert a[0] == b[0] and a[1] != b[1] and a[2] != b[2]


# ---------- municipio.yaml ampliado ----------
YAML_COMPLETO = """\
id: otro
nombre: "Otro municipio (prueba)"
departamento: "Francisco Morazán"
codigo_cod_ab: "0809"
osm_relacion: 13775092
prefijo_codigos: "OTR"
punto_focal: {tramo: "OTR-001-00000"}
red:
  origen: {nombre: "Cabecera de otro", lon: -87.0, lat: 14.0}
fuentes:
  osm_red:
    tolerancia_vias_sin_superficie_m: 30
    estado: decision_usuaria
    fuente: "Decisión de la autora, 2-dic-2026"
"""


@pytest.fixture
def municipio_otro(monkeypatch, tmp_path):
    (tmp_path / "otro").mkdir()
    (tmp_path / "otro" / "municipio.yaml").write_text(YAML_COMPLETO, encoding="utf-8")
    monkeypatch.setattr(settings, "datos_dir", tmp_path)
    monkeypatch.setattr(settings, "municipio", "otro")
    return tmp_path / "otro"


def test_la_identidad_no_se_mezcla_con_general_yaml(municipio_otro):
    general = cargar_config()["general"]
    assert general["red"]["origen"]["nombre"] == "Cabecera de otro"           # lo que sí pisa
    for clave in ("id", "nombre", "codigo_cod_ab", "osm_relacion", "prefijo_codigos", "punto_focal", "fuentes"):
        assert clave not in general


def test_leer_municipio_devuelve_solo_la_identidad(municipio_otro):
    m = leer_municipio()
    assert m["codigo_cod_ab"] == "0809" and m["osm_relacion"] == 13775092 and "red" not in m
    assert validar_municipio(m) == []


def test_sin_municipio_yaml_no_hay_identidad(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "datos_dir", tmp_path)
    monkeypatch.setattr(settings, "municipio", "vacio")
    assert leer_municipio() == {} and validar_municipio({}) == []


@pytest.mark.parametrize("campo,valor,texto", [
    ("id", "otro-lugar", "no coincide"),
    ("codigo_cod_ab", 809, "4 dígitos"),            # YAML sin comillas pierde el cero inicial
    ("codigo_cod_ab", "809", "4 dígitos"),
    ("prefijo_codigos", "lep", "3 letras mayúsculas"),
    ("prefijo_codigos", "LEPA", "3 letras mayúsculas"),
    ("prefijo_codigos", 5, "3 letras mayúsculas"),
    ("osm_relacion", "13775092", "entero positivo"),
    ("osm_relacion", True, "entero positivo"),
    ("nombre", "  ", "texto no vacío"),
    ("punto_focal", {"x": 1}, "tramo"),
    ("fuentes", ["osm_red"], "objeto"),
])
def test_municipio_invalido_dice_el_error_exacto(campo, valor, texto):
    m = {"id": "otro", "nombre": "X", "codigo_cod_ab": "0809", "osm_relacion": 1, "punto_focal": {"tramo": "T"}}
    m[campo] = valor
    assert any(texto in e for e in validar_municipio(m, "otro"))


@pytest.mark.parametrize("bloque,texto", [
    ({"x": 1}, "estado"),
    ({"x": 1, "estado": "verificado", "fuente": "alguien"}, "estado"),     # nunca «verificado» (regla 2)
    ({"x": 1, "estado": "supuesto"}, "falta «fuente»"),
    ({"x": 1, "estado": "supuesto", "fuente": ""}, "falta «fuente»"),
])
def test_parametros_por_fuente_exigen_estado_y_fuente(bloque, texto):
    errores = validar_municipio({"fuentes": {"osm_red": bloque}}, "otro")
    assert any(texto in e for e in errores)
    assert validar_municipio({"fuentes": {"osm_red": {"x": 1, "estado": "referenciado", "fuente": "normativas.yaml"}}}, "otro") == []


# ---------- FUENTE.json ----------
def test_fuente_minima_valida_y_no_es_publicable_por_defecto():
    assert validar_fuente(FUENTE_OK) == []
    assert es_publicable(FUENTE_OK) is False


def test_fuente_con_campos_nuevos_validos():
    f = {**FUENTE_OK, "uso": "no_comercial", "redistribucion": "ODbL_compartir_igual", "licencia_salida": "ODbL 1.0",
         "atribucion": "© OpenStreetMap contributors", "publicable": True, "computo": {"eecu_h": 1.5, "id_ee": "X"}}
    assert validar_fuente(f) == [] and es_publicable(f) is True


@pytest.mark.parametrize("cambio,texto", [
    ({"fuente": ""}, "falta «fuente»"),
    ({"licencia": None}, "falta «licencia»"),
    ({"fecha_descarga": "1/12/2026"}, "AAAA-MM-DD"),
    ({"uso": "gratis"}, "uso debe ser"),
    ({"redistribucion": "libre"}, "redistribucion debe ser"),
    ({"publicable": "true"}, "sin comillas"),
    ({"atribucion": ""}, "atribucion"),
    ({"computo": 3}, "computo"),
    ({"publicable": True}, "exige declarar una redistribucion"),
    ({"publicable": True, "redistribucion": "no"}, "exige declarar una redistribucion"),
])
def test_fuente_invalida_dice_el_error_exacto(cambio, texto):
    assert any(texto in e for e in validar_fuente({**FUENTE_OK, **cambio}))


def test_publicable_solo_si_es_true_y_valida():
    assert es_publicable({**FUENTE_OK, "publicable": False, "redistribucion": "permitida"}) is False
    assert es_publicable({**FUENTE_OK, "publicable": "true", "redistribucion": "permitida"}) is False   # texto: no cuenta
    assert es_publicable({**FUENTE_OK, "publicable": True}) is False                                      # sin redistribución
    assert es_publicable(None) is False and es_publicable({}) is False


def test_leer_fuente_casos(tmp_path):
    assert leer_fuente(tmp_path) == (None, ["sin FUENTE.json"])
    (tmp_path / "FUENTE.json").write_text("no es json", encoding="utf-8")
    f, e = leer_fuente(tmp_path)
    assert f is None and "no es un JSON válido" in e[0]
    (tmp_path / "FUENTE.json").write_text("[1, 2]", encoding="utf-8")
    assert leer_fuente(tmp_path)[0] is None
    (tmp_path / "FUENTE.json").write_text(json.dumps(FUENTE_OK), encoding="utf-8")
    assert leer_fuente(tmp_path) == (FUENTE_OK, [])


# ---------- manifiesto ----------
@pytest.fixture
def real_y_catalogo(tmp_path):
    real, cat = tmp_path / "real", tmp_path / "catalog"
    (real / "red_vial").mkdir(parents=True)
    (real / "red_vial" / "red_vial.geojson").write_text('{"type":"FeatureCollection","features":[]}', encoding="utf-8")
    (real / "red_vial" / "FUENTE.json").write_text(json.dumps({**FUENTE_OK, "publicable": False}), encoding="utf-8")
    (real / "escuelas").mkdir()                                   # dataset del catálogo SIN FUENTE.json
    (real / "escuelas" / "escuelas.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    (real / "respaldos").mkdir()                                  # no es dataset: no se recorre
    (real / "respaldos" / "pesado.bin").write_bytes(b"x" * 10)
    cat.mkdir()
    (cat / "datasets.yaml").write_text("internos:\n  - id: red_vial\n  - id: escuelas\n  - id: cauces\n", encoding="utf-8")
    return real, cat


def test_manifiesto_lista_datasets_huellas_y_sin_fuente(real_y_catalogo):
    real, cat = real_y_catalogo
    m = mf.construir(real, cat, "lepaterique")
    por_id = {d["dataset"]: d for d in m["datasets"]}
    assert set(por_id) == {"red_vial", "escuelas"}                  # cauces no existe en disco; respaldos no es dataset
    assert m["otras_carpetas"] == ["respaldos"] and m["municipio"] == "lepaterique" and m["version"] == 1
    assert por_id["escuelas"]["sin_fuente"] is True and por_id["escuelas"]["errores_fuente"] == ["sin FUENTE.json"]
    assert por_id["red_vial"]["sin_fuente"] is False and por_id["red_vial"]["publicable"] is False
    (arch,) = por_id["red_vial"]["archivos"]                        # FUENTE.json va aparte, no entre los archivos
    assert arch["ruta"] == "red_vial.geojson" and len(arch["sha256"]) == 64
    assert arch["sha256"] == mf.sha256_archivo(real / "red_vial" / "red_vial.geojson")


def test_manifiesto_sin_real_es_vacio_y_no_falla(tmp_path):
    m = mf.construir(tmp_path / "no_existe", tmp_path / "tampoco")
    assert m["datasets"] == [] and m["otras_carpetas"] == []


def test_manifiesto_reutiliza_huella_si_no_cambio_y_la_recalcula_si_cambio(real_y_catalogo, monkeypatch):
    real, cat = real_y_catalogo
    previo = mf.construir(real, cat)
    llamadas = []
    original = mf.sha256_archivo
    monkeypatch.setattr(mf, "sha256_archivo", lambda p: llamadas.append(p.name) or original(p))
    mf.construir(real, cat, previo=previo)
    assert llamadas == []                                           # nada cambió: no se vuelve a leer ningún archivo
    (real / "escuelas" / "escuelas.csv").write_text("a,b\n1,2\n3,4\n", encoding="utf-8")     # otro tamaño: el atajo no aplica
    nuevo = mf.construir(real, cat, previo=previo)
    assert llamadas == ["escuelas.csv"]
    viejo = next(d for d in previo["datasets"] if d["dataset"] == "escuelas")["archivos"][0]["sha256"]
    assert next(d for d in nuevo["datasets"] if d["dataset"] == "escuelas")["archivos"][0]["sha256"] != viejo


def test_escribir_y_leer_manifiesto(real_y_catalogo, tmp_path):
    real, cat = real_y_catalogo
    ruta = tmp_path / "salida" / "manifiesto.json"
    m = mf.construir(real, cat)
    mf.escribir(ruta, m)
    assert mf.leer(ruta) == m and not list(ruta.parent.glob("*.tmp"))
    assert mf.leer(tmp_path / "no_hay.json") is None
    ruta.write_text("{roto", encoding="utf-8")
    assert mf.leer(ruta) is None
    ruta.write_text('{"version": 99}', encoding="utf-8")
    assert mf.leer(ruta) is None                                    # versión que esta app no entiende: no se usa


def test_verificar_detecta_cambio_falta_y_archivo_nuevo(real_y_catalogo):
    real, cat = real_y_catalogo
    m = mf.construir(real, cat)
    assert mf.verificar(real, cat, m) == []
    (real / "escuelas" / "escuelas.csv").write_text("cambiado", encoding="utf-8")
    (real / "red_vial" / "red_vial.geojson").unlink()
    (real / "red_vial" / "extra.csv").write_text("x", encoding="utf-8")
    avisos = mf.verificar(real, cat, m)
    assert "escuelas/escuelas.csv: cambió su contenido" in avisos
    assert "red_vial/red_vial.geojson: falta" in avisos
    assert "red_vial/extra.csv: archivo nuevo" in avisos


def test_manifiesto_ignora_archivos_ocultos(real_y_catalogo):
    real, cat = real_y_catalogo
    (real / "red_vial" / ".DS_Store").write_text("x", encoding="utf-8")
    d = next(x for x in mf.construir(real, cat)["datasets"] if x["dataset"] == "red_vial")
    assert [a["ruta"] for a in d["archivos"]] == ["red_vial.geojson"]


def test_script_manifiesto_crea_carpetas_sin_tocar_lo_existente(monkeypatch, tmp_path, capsys):
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location("script_manifiesto", Path(__file__).resolve().parent.parent / "scripts" / "manifiesto.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    monkeypatch.setattr(settings, "datos_dir", tmp_path)
    monkeypatch.setattr(settings, "municipio", "otro")
    (tmp_path / "otro" / "campo").mkdir(parents=True)
    (tmp_path / "otro" / "campo" / "nota.txt").write_text("mío", encoding="utf-8")
    creadas = script.crear_carpetas()
    assert {p.name for p in creadas} == {"crudo", "local", "compartida"}          # campo/ ya existía
    assert (tmp_path / "otro" / "campo" / "nota.txt").read_text(encoding="utf-8") == "mío"
    assert script.crear_carpetas() == []                                          # repetir no cambia nada
