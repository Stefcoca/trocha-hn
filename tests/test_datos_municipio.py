"""Carpeta de datos por municipio, fuera del repo (DATOS_DIR / MUNICIPIO) y municipio.yaml con valores propios del lugar."""
import pytest

from app.config import cargar_config, huella_config, settings


def test_sin_datos_dir_todo_queda_dentro_del_repo(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "datos_dir", None)
    monkeypatch.setattr(settings, "municipio", "")
    assert settings.real_dir == tmp_path / "real"
    assert settings.local_dir == tmp_path / "local"
    assert settings.sample_dir == tmp_path / "sample" and settings.catalog_dir == tmp_path / "catalog"


def test_datos_dir_con_municipio_separa_real_y_local_pero_no_sample_ni_catalogo(monkeypatch, tmp_path):
    repo, fuera = tmp_path / "repo_data", tmp_path / "datos"
    monkeypatch.setattr(settings, "data_dir", repo)
    monkeypatch.setattr(settings, "datos_dir", fuera)
    monkeypatch.setattr(settings, "municipio", "lepaterique")
    assert settings.real_dir == fuera / "lepaterique" / "real"
    assert settings.local_dir == fuera / "lepaterique" / "local"
    # la maqueta y el catálogo son del repo, no del municipio
    assert settings.sample_dir == repo / "sample" and settings.catalog_dir == repo / "catalog"


def test_dos_municipios_no_se_mezclan(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "datos_dir", tmp_path)
    monkeypatch.setattr(settings, "municipio", "lepaterique")
    uno = settings.real_dir
    monkeypatch.setattr(settings, "municipio", "otro-municipio")
    assert settings.real_dir != uno and settings.real_dir == tmp_path / "otro-municipio" / "real"


def test_datos_dir_sin_municipio_usa_la_carpeta_directa(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "datos_dir", tmp_path)
    monkeypatch.setattr(settings, "municipio", "")
    assert settings.real_dir == tmp_path / "real"


@pytest.mark.parametrize("malo", ["../afuera", "a/b", "a\\b", "..", ".", "Lepaterique", "con espacio", "-empieza"])
def test_municipio_invalido_se_rechaza(monkeypatch, tmp_path, malo):
    monkeypatch.setattr(settings, "datos_dir", tmp_path)
    monkeypatch.setattr(settings, "municipio", malo)
    with pytest.raises(ValueError, match="MUNICIPIO inválido"):
        _ = settings.real_dir


def test_sin_municipio_yaml_la_cabecera_no_cambia(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "datos_dir", tmp_path)
    monkeypatch.setattr(settings, "municipio", "vacio")
    assert not settings.municipio_yaml.exists()
    assert cargar_config()["general"]["red"]["origen"]["nombre"] == "Cabecera Demo (ficticia)"


def test_municipio_yaml_pisa_solo_lo_que_declara(monkeypatch, tmp_path):
    carpeta = tmp_path / "otro"
    carpeta.mkdir()
    (carpeta / "municipio.yaml").write_text(
        'red:\n  origen:\n    nombre: "Otro municipio (prueba)"\n    lon: -87.0\n    lat: 15.0\n', encoding="utf-8")
    monkeypatch.setattr(settings, "datos_dir", tmp_path)
    monkeypatch.setattr(settings, "municipio", "otro")
    red = cargar_config()["general"]["red"]
    assert red["origen"] == {"nombre": "Otro municipio (prueba)", "lon": -87.0, "lat": 15.0}
    # lo que no declara se hereda de config/general.yaml, incluidos estado y fuente de cada parámetro
    assert red["longitud_tramo_m"] == 500 and red["estado"] == "decision_usuaria" and "fuente" in red
    assert cargar_config()["general"]["impacto"]["radio_influencia_m"] == 2000


def test_municipio_yaml_no_modifica_el_yaml_cargado_en_cache(monkeypatch, tmp_path):
    carpeta = tmp_path / "x"
    carpeta.mkdir()
    (carpeta / "municipio.yaml").write_text('red:\n  origen:\n    nombre: "X"\n', encoding="utf-8")
    monkeypatch.setattr(settings, "datos_dir", tmp_path)
    monkeypatch.setattr(settings, "municipio", "x")
    assert cargar_config()["general"]["red"]["origen"]["nombre"] == "X"
    monkeypatch.setattr(settings, "datos_dir", None)
    assert cargar_config()["general"]["red"]["origen"]["nombre"] == "Cabecera Demo (ficticia)"


def test_la_huella_cambia_cuando_se_edita_el_municipio_yaml(monkeypatch, tmp_path):
    import os

    carpeta = tmp_path / "m"
    carpeta.mkdir()
    f = carpeta / "municipio.yaml"
    f.write_text('red:\n  origen:\n    nombre: "A"\n', encoding="utf-8")
    monkeypatch.setattr(settings, "datos_dir", tmp_path)
    monkeypatch.setattr(settings, "municipio", "m")
    antes = huella_config()
    os.utime(f, (f.stat().st_atime, f.stat().st_mtime + 10))
    assert huella_config() != antes
    f.unlink()
    assert len(huella_config()) == len(antes) - 1


def test_inventario_dice_donde_poner_los_datos(client, monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "datos_dir", tmp_path)
    monkeypatch.setattr(settings, "municipio", "lepaterique")
    red = next(i for i in client.get("/api/inventario").json()["internos"] if i["id"] == "red_vial")
    assert red["carpeta_real"] == (tmp_path / "lepaterique" / "real").as_posix() + "/red_vial/"


def test_datos_dir_vacio_en_el_env_significa_no_definido(tmp_path):
    """.env.example trae `DATOS_DIR=` vacío: no debe leerse como la carpeta actual."""
    from app.config import Settings

    env = tmp_path / ".env"
    env.write_text("DATOS_DIR=\nMUNICIPIO=\n", encoding="utf-8")
    s = Settings(_env_file=env)
    assert s.datos_dir is None and s.municipio == ""
    assert s.real_dir == s.data_dir / "real"
    env.write_text("DATOS_DIR=D:/TrochaHN_Datos\nMUNICIPIO=lepaterique\n", encoding="utf-8")
    assert Settings(_env_file=env).real_dir.as_posix() == "D:/TrochaHN_Datos/lepaterique/real"
