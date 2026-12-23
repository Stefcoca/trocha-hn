"""Inspección asistida por fotogramas: marcas validadas, agregación por tramo al formato interno y efecto en la condición del tramo."""
import copy
import json

import pytest

pytest.importorskip("cv2")
from app.data.backends import LocalBackend  # noqa: E402
from app.vision import asistida as a  # noqa: E402
from app.vision import evidencia as ev  # noqa: E402
from tests.test_evidencia import ROOT, clip, datos, proy, tramos_de  # noqa: E402,F401  (fixtures y ayudantes de la etapa anterior)


@pytest.fixture
def extraido(client, clip):
    """Proyecto P-001 con un video registrado y sus fotogramas extraídos (≈ 21, sobre el primer tramo)."""
    assert client.post("/api/proyectos/P-001/videos", json=datos(clip)).status_code == 201
    assert client.post("/api/proyectos/P-001/videos/V-001/fotogramas", json={"cada_m": 10}).status_code == 200
    return client.get("/api/proyectos/P-001/videos/V-001/fotogramas").json()


def marcar(client, fid, danos, inspector="Ing. de prueba", **extra):
    return client.put(f"/api/proyectos/P-001/fotogramas/{fid}/marca", json={"danos": danos, "inspector": inspector, **extra})


def tramo_cond(client, tid):
    j = client.get(f"/api/tramos/{tid}").json()
    return j["propiedades"]["indice_condicion"], j["inspeccion"], j["danos"]


# ---------------------------------------------------------------- clases
def test_las_clases_traen_definicion_y_severidades_de_classes_yaml(client):
    j = client.get("/api/clases-dano/no_pavimentada").json()
    nombres = [c["tipo"] for c in j["clases"]]
    assert {"bache", "ahuellamiento", "erosion", "corrugacion", "drenaje_deficiente", "perdida_grava"} == set(nombres) and j["estado"] == "supuesto"
    assert all(c["definicion"] and set(c["severidad"]) == {"baja", "media", "alta"} for c in j["clases"])
    assert "grieta_longitudinal" in [c["tipo"] for c in client.get("/api/clases-dano/pavimentada").json()["clases"]]
    assert client.get("/api/clases-dano/adoquin").status_code == 404 and a.clases("adoquin") == []


# ---------------------------------------------------------------- marcas
def test_marcar_un_fotograma_guarda_quien_cuando_y_que(client, extraido):
    f = extraido[2]
    r = marcar(client, f["frame_id"], [{"tipo": "bache", "severidad": "media"}], nota="bache con agua")
    assert r.status_code == 200 and r.json()["inspector"] == "Ing. de prueba" and r.json()["tramo_id"] == f["tramo_id"] and r.json()["revisado_en"]
    m = client.get("/api/proyectos/P-001/marcas").json()
    assert m["conteo"] == {"revisados": 1, "con_dano": 1, "sin_dano": 0} and m["marcas"][f["frame_id"]]["nota"] == "bache con agua"
    marcar(client, f["frame_id"], [])                                                     # revisar otra vez reemplaza: ahora «sin daño»
    assert client.get("/api/proyectos/P-001/marcas").json()["conteo"] == {"revisados": 1, "con_dano": 0, "sin_dano": 1}


@pytest.mark.parametrize("cuerpo,texto", [
    ({"danos": [{"tipo": "grieta_longitudinal", "severidad": "baja"}], "inspector": "x"}, "no válido para una superficie"),      # daño de pavimento en un camino de tierra
    ({"danos": [{"tipo": "bache", "severidad": "grave"}], "inspector": "x"}, "Severidad no válida"),
    ({"danos": [{"tipo": "bache", "severidad": "baja"}, {"tipo": "bache", "severidad": "alta"}], "inspector": "x"}, "repetido"),
    ({"danos": [{"tipo": "bache", "severidad": "baja"}], "inspector": "  "}, "quién revisa"),
    ({"danos": "bache", "inspector": "x"}, "debe ser una lista"), ({"inspector": "x"}, "debe ser una lista"),
    ({"danos": [{"tipo": None, "severidad": "baja"}], "inspector": "x"}, "no válido"),
])
def test_las_marcas_incorrectas_se_rechazan_y_no_se_guardan(client, extraido, cuerpo, texto):
    r = client.put(f"/api/proyectos/P-001/fotogramas/{extraido[1]['frame_id']}/marca", json=cuerpo)
    assert r.status_code == 422 and texto in r.json()["detail"]
    assert client.get("/api/proyectos/P-001/marcas").json()["conteo"]["revisados"] == 0


def test_un_fotograma_inexistente_o_con_codigo_raro_no_se_puede_marcar(client, extraido):
    assert marcar(client, "V-001_999999", []).status_code == 422
    assert marcar(client, "V-009_000001", []).status_code == 422
    assert client.put("/api/proyectos/P-001/fotogramas/..%2Fx/marca", json={"danos": [], "inspector": "x"}).status_code in (404, 405, 422)
    assert client.put("/api/proyectos/NO-EXISTE/fotogramas/V-001_000001/marca", json={"danos": [], "inspector": "x"}).status_code == 404


def test_un_fotograma_sin_tramo_no_admite_danos_pero_si_revisado_sin_dano(client, clip, resultado, proy, cfg, datos_tmp):
    ev.registrar("P-001", datos(clip), cfg, tramos_de(resultado, proy["P-001"]))
    solo_ultimo = tramos_de(resultado, proy["P-001"]).sort_values("km_ini").tail(1)
    ev.extraer("P-001", "V-001", solo_ultimo, cfg, cada_m=10)                             # el recorrido no pasa por ese tramo: todos «sin tramo»
    f = ev.fotogramas("P-001", "V-001")[0]
    with pytest.raises(ev.EvidenciaError, match="no tiene tramo asignado"):
        a.marcar("P-001", f["frame_id"], {"danos": [{"tipo": "bache", "severidad": "baja"}], "inspector": "x"}, solo_ultimo)
    assert a.marcar("P-001", f["frame_id"], {"danos": [], "inspector": "x"}, solo_ultimo)["tramo_id"] is None


def test_quitar_una_marca(client, extraido):
    fid = extraido[0]["frame_id"]
    marcar(client, fid, [])
    assert client.delete(f"/api/proyectos/P-001/fotogramas/{fid}/marca").json() == {"quitada": True}
    assert client.delete(f"/api/proyectos/P-001/fotogramas/{fid}/marca").status_code == 404
    assert client.get("/api/proyectos/P-001/marcas").json()["conteo"]["revisados"] == 0


# ---------------------------------------------------------------- agregación por tramo
def marcar_tramo(client, fs, plan):
    """plan = lista de listas de daños, una por fotograma, desde el primero."""
    for f, danos in zip(fs, plan):
        assert marcar(client, f["frame_id"], danos).status_code == 200


B = lambda s: {"tipo": "bache", "severidad": s}      # noqa: E731


def test_la_inspeccion_resume_extension_y_severidad_y_conserva_su_procedencia(client, extraido):
    fs = [f for f in extraido if f["tramo_id"] == extraido[0]["tramo_id"]]
    tid = fs[0]["tramo_id"]
    assert len(fs) >= 6
    marcar_tramo(client, fs, [[B("media")], [B("media")], [B("media")], [B("alta")], [], []])
    m = client.get("/api/proyectos/P-001/marcas").json()
    assert len(m["inspecciones"]) == 1
    i = m["inspecciones"][0]
    assert i["inspeccion_id"] == f"VAS-P-001-V-001-{tid}" and i["metodo"] == "video_asistido" and i["fecha"] == "2026-11-10" and i["superficie"] == "no_pavimentada"
    assert m["danos"] == [{"inspeccion_id": i["inspeccion_id"], "tipo": "bache", "severidad": "alta", "extension_pct": round(100 * 4 / 6, 1)}]          # 4 de 6 revisados; la peor severidad
    assert m["resumen_inspeccion"]["tramos_con_inspeccion"] == 1 and m["resumen_inspeccion"]["fotogramas_revisados"] == 6


def test_la_severidad_puede_ser_la_mediana_si_se_configura(extraido, client, resultado, cfg):
    fs = [f for f in extraido if f["tramo_id"] == extraido[0]["tramo_id"]]
    marcar_tramo(client, fs, [[B("media")], [B("media")], [B("media")], [B("alta")], [], []])
    cfg2 = copy.deepcopy(cfg)
    cfg2["evidencia"]["inspeccion_asistida"]["severidad_agregada"] = "mediana"
    _, d, _ = a.inspecciones_de_un_proyecto("P-001", resultado.tramos, cfg2)
    assert d.iloc[0]["severidad"] == "media"


def test_con_pocos_fotogramas_revisados_no_hay_inspeccion_y_se_informa(client, extraido):
    fs = [f for f in extraido if f["tramo_id"] == extraido[0]["tramo_id"]]
    marcar_tramo(client, fs, [[B("alta")]] * 4)                                          # el mínimo es 5
    m = client.get("/api/proyectos/P-001/marcas").json()
    assert m["inspecciones"] == [] and m["danos"] == []
    assert m["resumen_inspeccion"]["tramos_con_pocos_fotogramas"] == [{"video_id": "V-001", "tramo_id": fs[0]["tramo_id"], "revisados": 4}]
    _, insp, _ = tramo_cond(client, fs[0]["tramo_id"])
    assert insp is None or insp["metodo"] != "video_asistido"                           # no se inventa una inspección


# ---------------------------------------------------------------- efecto en el sistema
def test_las_marcas_cambian_la_condicion_y_el_dashboard_del_tramo(client, extraido):
    fs = [f for f in extraido if f["tramo_id"] == extraido[0]["tramo_id"]]
    tid = fs[0]["tramo_id"]
    marcar_tramo(client, fs, [[B("alta")]] * 6)
    indice, insp, danos = tramo_cond(client, tid)
    assert insp["metodo"] == "video_asistido" and insp["fecha"] == "2026-11-10" and indice is not None and indice < 85
    assert any(d["tipo"] == "bache" for d in danos)
    marcar_tramo(client, fs, [[]] * 6)                                                   # ahora todos «sin daño»: el índice debe mejorar
    mejor, _, _ = tramo_cond(client, tid)
    assert mejor > indice
    j = client.get("/api/proyectos/P-001/dashboard").json()
    assert j["evidencia"]["fotogramas_marcados"] == 6 and j["evidencia"]["marcados_sin_dano"] == 6
    v = {x["id"]: x for x in j["ficha"]["variables"]}
    assert v["fotogramas_marcados"]["estado"] == "completa" and v["fotogramas_marcados"]["valor"] == 6
    t = next(x for x in j["tramos"] if x["tramo_id"] == tid)
    assert t["indice_condicion"] == mejor


def test_quitar_las_marcas_devuelve_el_tramo_a_como_estaba(client, extraido):
    fs = [f for f in extraido if f["tramo_id"] == extraido[0]["tramo_id"]]
    tid = fs[0]["tramo_id"]
    antes = tramo_cond(client, tid)[:2]
    marcar_tramo(client, fs, [[B("alta")]] * 6)
    assert tramo_cond(client, tid)[:2] != antes
    for f in fs:
        client.delete(f"/api/proyectos/P-001/fotogramas/{f['frame_id']}/marca")
    assert tramo_cond(client, tid)[:2] == antes


def test_un_video_mas_viejo_que_la_inspeccion_existente_no_la_reemplaza(datos_tmp, resultado, proy, cfg):
    """Gana la inspección más reciente de cada tramo, sea de la red o del video."""
    import pandas as pd
    from app.condition.index import asignar_inspecciones
    T = resultado.tramos
    t0 = T[T.tramo_id.isin(set(tramos_de(resultado, proy["P-001"]).tramo_id))].sort_values("km_ini").iloc[0]
    existente = pd.DataFrame([{"inspeccion_id": "RED-1", "carretera_id": t0.carretera_id, "km_ini": t0.km_ini, "km_fin": t0.km_fin, "fecha": "2026-09-15", "superficie": t0.superficie}])
    viejo = existente.assign(inspeccion_id="VAS-viejo", fecha="2020-01-01")
    nuevo = existente.assign(inspeccion_id="VAS-nuevo", fecha="2026-11-10")
    assert asignar_inspecciones(T, pd.concat([existente, viejo]))[t0.tramo_id] == "RED-1"
    assert asignar_inspecciones(T, pd.concat([existente, nuevo]))[t0.tramo_id] == "VAS-nuevo"


# ---------------------------------------------------------------- robustez e hermetismo
def test_marcas_dañadas_de_un_proyecto_se_informan_y_no_tumban_el_pipeline(datos_tmp, client, resultado):
    carpeta = ev.carpeta("P-003")
    carpeta.mkdir(parents=True)
    (carpeta / "marcas.json").write_text("{esto no es json", encoding="utf-8")
    from app import pipeline
    pipeline.invalidar()
    res = pipeline.obtener()
    assert any("Inspección asistida del proyecto P-003" in av for av in res.avisos) and len(res.tramos) == len(resultado.tramos)


def test_las_marcas_cambian_la_huella_del_backend_para_invalidar_la_cache(datos_tmp, extraido, client):
    from app.data.backends import get_backend
    antes = get_backend().huella()
    marcar(client, extraido[0]["frame_id"], [])
    assert get_backend().huella() != antes


def test_el_resultado_de_pruebas_no_ve_las_marcas_locales_de_la_usuaria():
    b = LocalBackend(real_dir=ROOT / "tests" / "_sin_datos_reales", local_dir=ROOT / "tests" / "_sin_datos_reales" / "local")
    i, d, r = b.inspecciones_asistidas(_tramos_vacios(), {"evidencia": {"inspeccion_asistida": {"fotogramas_minimos_por_tramo": 5, "severidad_agregada": "maxima"}}})
    assert len(i) == 0 and len(d) == 0 and r == []


def _tramos_vacios():
    import pandas as pd
    return pd.DataFrame(columns=["tramo_id", "carretera_id", "km_ini", "km_fin", "superficie"])


def test_la_configuracion_de_la_inspeccion_asistida_es_supuesto(cfg):
    c = cfg["evidencia"]["inspeccion_asistida"]
    assert c["estado"] == "supuesto" and c["fuente"] is None and c["fotogramas_minimos_por_tramo"] >= 1 and c["severidad_agregada"] in ("maxima", "mediana") and c["nota"].strip()
