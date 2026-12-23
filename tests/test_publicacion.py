"""Puerta de publicación (docs/20 §6b, D12): cerrada por defecto. Todo con datos sintéticos; no despliega ni lee datos reales."""
import json

import pytest
import yaml

from app.adquisicion.base import Municipio
from app.config import settings
from app.publicacion import puerta
from app.publicacion.puerta import ErrorPublicacion, evaluar, leer_habilitados, publicar
from conftest import ROOT


def hacer_municipio(tmp_path):
    base = tmp_path / "muni"
    return Municipio(id="muni", nombre="Muni", codigo_cod_ab="0809", osm_relacion=123, prefijo="TST", parametros={}, origen=None, crs_metrico="EPSG:32616",
                     real_dir=base / "real", crudo_dir=base / "crudo", compartida_dir=tmp_path / "compartida", registro_path=base / "registro_carreteras.csv",
                     manifiesto_path=base / "manifiesto.json", catalog_dir=settings.catalog_dir)


def fuente_json(**extra):
    f = {"fuente": "Fuente de prueba", "institucion": "Institución de prueba", "fecha_descarga": "2026-12-01", "licencia": "CC BY 4.0", "licencia_salida": "CC BY 4.0",
         "redistribucion": "con_atribucion", "atribucion": "Atribución de prueba", "uso": "libre", "publicable": True}
    f.update(extra)
    return f


def poner(carpeta, archivo, contenido="{}", fuente=None):
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / archivo).write_text(contenido, encoding="utf-8")
    if fuente is not None:
        (carpeta / "FUENTE.json").write_text(json.dumps(fuente), encoding="utf-8")


def mundo(tmp_path, **fuente_cauces):
    """Cauces (real) y límites (compartida), ambos publicables salvo lo que se cambie."""
    m = hacer_municipio(tmp_path)
    poner(m.real_dir / "cauces", "cauces.geojson", '{"type":"FeatureCollection","features":[]}', fuente_json(**fuente_cauces))
    poner(m.compartida_dir / "limites_admin_hn", "limites_admin.geojson", '{"type":"FeatureCollection","features":[]}', fuente_json())
    return m


def salen(decisiones):
    return sorted(d.id for d in decisiones if d.publicar)


# ---------- D12: la configuración real del repositorio tiene la lista vacía ----------
def test_d12_la_lista_blanca_del_repositorio_esta_vacia_y_es_decision_de_la_autora():
    cfg = yaml.safe_load((ROOT / "config" / "publicacion.yaml").read_text(encoding="utf-8"))
    assert cfg["habilitados"]["valor"] == [], "D12: por ahora ningún dato es público. Habilitar uno es una decisión de la autora, no de un cambio de código."
    assert cfg["habilitados"]["estado"] == "decision_usuaria" and "D12" in cfg["habilitados"]["fuente"]


def test_con_la_configuracion_real_no_sale_nada_aunque_todo_diga_publicable(tmp_path):
    m = mundo(tmp_path)                                   # ambos datasets dicen publicable: true y redistribucion permitida
    assert leer_habilitados() == []
    assert salen(evaluar(m)) == []                        # pero no están en la lista blanca → no sale
    destino = tmp_path / "api" / "public" / "data"
    r = publicar(m, destino)
    assert r["datasets"] == [] and [p.name for p in destino.rglob("*") if p.is_file()] == ["publicado.json"]


# ---------- las dos llaves ----------
def test_solo_sale_con_las_dos_llaves_y_con_redistribucion_permitida(tmp_path):
    m = mundo(tmp_path)
    assert salen(evaluar(m, [])) == []                                                        # flag sí, lista no
    assert salen(evaluar(m, ["muni/cauces"])) == ["muni/cauces"]                              # ambas
    assert salen(evaluar(m, ["muni/cauces", "compartida/limites_admin_hn"])) == ["compartida/limites_admin_hn", "muni/cauces"]
    m2 = mundo(tmp_path / "b", publicable=False)
    d = {x.id: x for x in evaluar(m2, ["muni/cauces"])}["muni/cauces"]
    assert not d.publicar and any("publicable: true" in x for x in d.motivos)                  # lista sí, flag no
    for redis in ("no", None):
        m3 = mundo(tmp_path / f"r{redis}", redistribucion=redis)
        if redis is None:
            f = json.loads((m3.real_dir / "cauces" / "FUENTE.json").read_text(encoding="utf-8"))
            f.pop("redistribucion")
            (m3.real_dir / "cauces" / "FUENTE.json").write_text(json.dumps(f), encoding="utf-8")
        d = {x.id: x for x in evaluar(m3, ["muni/cauces"])}["muni/cauces"]
        assert not d.publicar and any("redistribucion" in x for x in d.motivos)                # nunca con redistribución «no» o sin declarar


def test_un_publicable_con_cadena_o_numero_no_cuenta(tmp_path):
    for valor in ("true", "si", 1):
        m = mundo(tmp_path / str(valor), publicable=valor)
        assert salen(evaluar(m, ["muni/cauces"])) == []                                       # solo el booleano true


def test_fuente_ausente_invalida_o_archivo_faltante_no_sale(tmp_path):
    m = mundo(tmp_path)
    (m.real_dir / "cauces" / "FUENTE.json").unlink()
    d = {x.id: x for x in evaluar(m, ["muni/cauces"])}["muni/cauces"]
    assert not d.publicar and any("FUENTE.json ausente o inválido" in x for x in d.motivos)
    (m.real_dir / "cauces" / "FUENTE.json").write_text("{no es json", encoding="utf-8")
    assert salen(evaluar(m, ["muni/cauces"])) == []
    (m.compartida_dir / "limites_admin_hn" / "limites_admin.geojson").unlink()
    d = {x.id: x for x in evaluar(m, ["compartida/limites_admin_hn"])}["compartida/limites_admin_hn"]
    assert not d.publicar and any("no existe" in x for x in d.motivos)


def test_lo_que_no_tiene_adaptador_no_puede_salir_ni_habilitandolo(tmp_path):
    m = mundo(tmp_path)
    poner(m.real_dir / "proyectos", "proyectos.json", "[]", fuente_json())
    assert "muni/proyectos" not in {d.id for d in evaluar(m, [])}
    with pytest.raises(ErrorPublicacion, match="proyectos"):
        evaluar(m, ["muni/proyectos"])                                                         # habilitarlo es un error, no un permiso
    assert "proyectos" in puerta.NUNCA and "inform_honduras" in puerta.NUNCA


def test_un_error_de_escritura_en_la_lista_blanca_se_detiene_en_vez_de_ignorarse(tmp_path):
    m = mundo(tmp_path)
    with pytest.raises(ErrorPublicacion, match="no corresponden"):
        evaluar(m, ["muni/cauce"])


def test_uso_no_comercial_sale_con_aviso_visible(tmp_path):
    m = mundo(tmp_path, uso="no_comercial")
    r = publicar(m, tmp_path / "out", ["muni/cauces"])
    assert r["datasets"][0]["uso"] == "no_comercial" and "no comercial" in r["datasets"][0]["avisos"][0]


# ---------- lo que se escribe ----------
def test_publicar_copia_el_archivo_con_huella_licencia_y_atribucion_desde_el_fuente_json(tmp_path):
    m = mundo(tmp_path)
    destino = tmp_path / "out"
    r = publicar(m, destino, ["muni/cauces"])
    e = r["datasets"][0]
    assert e["ruta"] == "muni/cauces/cauces.geojson" and (destino / e["ruta"]).is_file()
    assert e["licencia"] == "CC BY 4.0" and e["atribucion"] == "Atribución de prueba" and e["fuente"] == "Fuente de prueba" and e["redistribucion"] == "con_atribucion"
    assert len(e["sha256"]) == 64 and e["bytes"] == (destino / e["ruta"]).stat().st_size
    assert not (destino / "muni" / "cauces" / "FUENTE.json").exists()                          # solo el archivo de salida, nunca el resto de la carpeta
    assert json.loads((destino / "publicado.json").read_text(encoding="utf-8")) == r


def test_publicado_json_no_nombra_lo_que_no_salio(tmp_path):
    m = mundo(tmp_path)
    poner(m.real_dir / "otros_lugares", "otros_lugares.geojson", "{}", fuente_json(redistribucion="no", publicable=False))
    destino = tmp_path / "out"
    publicar(m, destino, ["muni/cauces"])
    texto = (destino / "publicado.json").read_text(encoding="utf-8")
    assert "otros_lugares" not in texto and "limites_admin" not in texto and "muni/cauces" in texto
    assert not list(destino.rglob("otros_lugares*"))


def test_si_se_quita_de_la_lista_blanca_desaparece_lo_publicado_y_solo_lo_publicado(tmp_path):
    m = mundo(tmp_path)
    destino = tmp_path / "out"
    publicar(m, destino, ["muni/cauces", "compartida/limites_admin_hn"])
    ajeno = destino / "ajeno.txt"
    ajeno.write_text("no es de la puerta", encoding="utf-8")
    r = publicar(m, destino, ["muni/cauces"])
    assert [e["id"] for e in r["datasets"]] == ["muni/cauces"]
    assert not (destino / "compartida").exists()                                                # carpeta vacía retirada
    assert ajeno.is_file() and (destino / "muni" / "cauces" / "cauces.geojson").is_file()
    r = publicar(m, destino, [])
    assert r["datasets"] == [] and not (destino / "muni").exists() and ajeno.is_file()          # todo cerrado otra vez


def test_no_borra_ni_escribe_en_una_carpeta_que_no_genero(tmp_path):
    m = mundo(tmp_path)
    destino = tmp_path / "importante"
    destino.mkdir()
    (destino / "mis_cosas.txt").write_text("no tocar", encoding="utf-8")
    with pytest.raises(ErrorPublicacion, match="no la genera esta puerta"):
        publicar(m, destino, ["muni/cauces"])
    assert (destino / "mis_cosas.txt").read_text(encoding="utf-8") == "no tocar" and not (destino / "publicado.json").exists()


def test_un_registro_danado_o_con_rutas_fuera_de_la_carpeta_no_borra_nada_ajeno(tmp_path):
    m = mundo(tmp_path)
    destino = tmp_path / "out"
    destino.mkdir()
    (destino / "publicado.json").write_text("{roto", encoding="utf-8")
    with pytest.raises(ErrorPublicacion, match="dañado"):
        publicar(m, destino, [])
    fuera = tmp_path / "fuera.txt"
    fuera.write_text("no borrar", encoding="utf-8")
    (destino / "publicado.json").write_text(json.dumps({"datasets": [{"ruta": "../fuera.txt"}]}), encoding="utf-8")
    publicar(m, destino, [])
    assert fuera.read_text(encoding="utf-8") == "no borrar"                                      # una ruta que sale de la carpeta se ignora


# ---------- la configuración mal escrita se rechaza ----------
@pytest.mark.parametrize("texto", [
    "habilitados:\n  valor: ninguno\n  estado: decision_usuaria\n  fuente: x\n",                  # no es lista
    "habilitados:\n  valor: [1, 2]\n  estado: decision_usuaria\n  fuente: x\n",                    # no son textos
    "habilitados:\n  valor: []\n  estado: verificado\n  fuente: x\n",                              # nunca «verificado»
    "habilitados:\n  valor: []\n  estado: decision_usuaria\n",                                     # sin fuente
    "otra_cosa: 1\n",                                                                              # sin la clave
])
def test_configuracion_invalida_no_se_interpreta_como_vacia(tmp_path, monkeypatch, texto):
    (tmp_path / "publicacion.yaml").write_text(texto, encoding="utf-8")
    monkeypatch.setattr(settings, "config_dir", tmp_path)
    with pytest.raises(ErrorPublicacion):
        leer_habilitados()
