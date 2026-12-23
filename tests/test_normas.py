"""Trazabilidad: cada parámetro declara su estado y sus fuentes existen."""
import yaml

from app.config import settings
from app.norms import registry

VERIF = ("encontrado_en_busqueda", "conocimiento_general", "VERIFICAR", "n/a", "aportado_por_autora")


def test_sin_problemas_de_trazabilidad():
    assert registry.problemas_trazabilidad() == []


def test_todo_config_declara_estado(cfg):
    t = registry.trazabilidad(cfg)
    archivos = {x["ruta"].split(".")[0].split("[")[0] for x in t}
    assert archivos == set(cfg)                                   # ningún archivo de config sin declarar su estado
    assert not any(x["estado"] == "verificado" for x in t)        # nada se presenta como validado
    assert sum(x["estado"] == "supuesto" for x in t) > 30


def test_detecta_fuente_inexistente(cfg):
    malo = {"x": {"bloque": {"estado": "referenciado", "fuente": "no_existe"}, "otro": {"estado": "aprobado"}, "tercero": {"estado": "referenciado"}}}
    p = registry.problemas_trazabilidad(malo)
    assert len(p) == 3


def test_normativas_bien_formadas():
    ids = set()
    for n in registry.normativas():
        assert {"id", "nombre", "ambito", "que_es", "uso_en_sistema", "donde", "verificacion"} <= set(n), n.get("id")
        assert n["verificacion"].startswith(VERIF), n["id"]
        assert n["id"] not in ids
        ids.add(n["id"])
    assert {"sefin_guia_metodologica", "sineia_tabla_categorizacion", "sieca_mantenimiento", "astm_d6433", "inform_subnacional"} <= ids


def test_catalogo_de_fuentes_bien_formado():
    cat = yaml.safe_load((settings.catalog_dir / "datasets.yaml").read_text(encoding="utf-8"))
    internos = {d["id"] for d in cat["internos"]}
    for f in cat["fuentes"]:
        assert f["prioridad"] in ("imprescindible", "deseable"), f["id"]
        assert {"nombre", "alimenta", "modulos", "oficial", "alternativas", "formato", "escala", "licencia", "notas"} <= set(f), f["id"]
        assert f["oficial"]["verificacion"].startswith(VERIF), f["id"]
        assert all(a["verificacion"].startswith(VERIF) for a in f["alternativas"]), f["id"]
    alimentados = {x for f in cat["fuentes"] for x in f["alimenta"]}
    assert internos - alimentados <= {"estadisticas_tramo", "cobertura_via"}      # todo dataset interno tiene de dónde salir (lo que sale de GEE va aparte: lo declaran config/fuentes_ee.yaml y su FUENTE.json)
    assert all(c["verificacion"] for c in cat["gee"]["colecciones"]) and len(cat["gee"]["colecciones"]) >= 10
