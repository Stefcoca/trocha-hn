"""Fase 2 de docs/20: contrato de adaptador, `osm_red` y `cod_ab_limites`. Todo SIN red y con datos sintéticos (nunca lee data/real)."""
import io
import json
import urllib.error
import urllib.parse
import zipfile

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Polygon

from app.adquisicion import overpass, registro as reg
from app.adquisicion.base import ErrorAdquisicion, Municipio
from app.adquisicion.ejecutar import comparar, comparar_tabla, correr
from app.adquisicion.fuentes import FUENTES
from app.adquisicion.fuentes.cod_ab_limites import CAPA, ZIP
from app.config import settings
from app.data import manifiesto as mf
from app.data.fuente import validar_fuente
from app.data.municipio import validar_municipio

OSM = FUENTES["osm_red"]
COD = FUENTES["cod_ab_limites"]


def p(valor, estado="supuesto"):
    return {"valor": valor, "estado": estado, "fuente": "prueba"}


PARAMS = {"osm_red": {
    "tolerancia_vias_sin_superficie_m": p(30, "decision_usuaria"), "superficie_asumida": p("no_pavimentada", "decision_usuaria"),
    "highway_pista": p(["track"]), "highway_consultadas": p(["unclassified", "tertiary", "secondary", "residential"]),
    "superficies": p({"pavimentada": ["concrete"], "no_pavimentada": ["unpaved", "gravel"]}), "jerarquia_troncal": p(["primary", "secondary"])}}


def hacer_municipio(tmp_path, params=PARAMS, prefijo="TST"):
    base = tmp_path / "muni"
    return Municipio(id="muni", nombre="Muni", codigo_cod_ab="0809", osm_relacion=123, prefijo=prefijo, parametros=params, origen=(-87.470, 14.0595),
                     crs_metrico="EPSG:32616", real_dir=base / "real", crudo_dir=base / "crudo", compartida_dir=tmp_path / "compartida",
                     registro_path=base / "registro_carreteras.csv", manifiesto_path=base / "manifiesto.json", catalog_dir=settings.catalog_dir)


def via(osm, coords, **tags):
    return {"type": "Feature", "geometry": {"type": "LineString", "coordinates": coords}, "properties": {**tags, "osm": f"way/{osm}"}}


# Mundo sintético (cerca de Lepaterique). 1 m ≈ 0.000009° de latitud. Origen (cabecera) al sur de A.
A = via(10, [[-87.470, 14.061], [-87.470, 14.060]], highway="track")                                       # pista, dibujada de norte a sur (hay que invertirla)
B = via(20, [[-87.470, 14.061], [-87.469, 14.061]], highway="secondary", surface="gravel", name="Calle B")   # declarada, troncal
C = via(30, [[-87.465, 14.060], [-87.465, 14.061]], highway="tertiary", surface="concrete")                 # declarada, pavimentada
D = via(40, [[-87.460, 14.060], [-87.460, 14.061]], highway="unclassified", surface="wood")                 # surface fuera de la tabla
E = via(50, [[-87.47009, 14.0603], [-87.47009, 14.0606]], highway="residential")                            # sin surface, a ~10 m de A
G = via(55, [[-87.4703, 14.0603], [-87.4703, 14.0606]], highway="residential")                              # a ~32 m de A pero ~23 m de E (asumida)
F = via(60, [[-87.480, 14.070], [-87.480, 14.071]], highway="residential")                                 # lejos de todo


def escribir_crudo(m, tierra, otras, fecha="2026-12-01"):
    c = OSM.carpeta_crudo(m)
    c.mkdir(parents=True, exist_ok=True)
    for nombre, feats in (("vias_tierra", tierra), ("vias_otras", otras)):
        (c / f"{nombre}.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")
    (c / "descarga.json").write_text(json.dumps({"fecha": fecha, "origen": "prueba"}), encoding="utf-8")


@pytest.fixture
def m(tmp_path):
    mm = hacer_municipio(tmp_path)
    escribir_crudo(mm, [A], [B, C, D, E, G, F])
    return mm


# ---------- criterios de osm_red ----------
def test_clasifica_asigna_codigos_y_orienta(m):
    r = OSM.normalizar(m, OSM.carpeta_crudo(m))
    d = r.datos.set_index("carretera_id")
    assert list(d.index) == ["TST-001", "TST-002", "TST-003", "TST-004"]          # pista, declaradas por id de OSM, asumidas
    assert d.loc["TST-001", "superficie_origen"] == "asumida (highway=track)" and d.loc["TST-001", "superficie"] == "no_pavimentada"
    assert d.loc["TST-002", "jerarquia"] == "troncal" and d.loc["TST-002", "nombre"] == "Calle B" and d.loc["TST-002", "superficie_origen"] == "declarada"
    assert d.loc["TST-003", "superficie"] == "pavimentada"                          # concrete
    assert d.loc["TST-004", "superficie_origen"] == "asumida (sin superficie en OSM)" and d.loc["TST-004", "nombre"] == "Sin nombre (OSM way/50)"
    assert (d.jerarquia != "troncal").sum() == 3
    assert list(d.loc["TST-001"].geometry.coords)[0] == (-87.470, 14.060)           # el inicio queda cerca de la cabecera (sur)


def test_surface_fuera_de_la_tabla_no_se_adivina_y_se_avisa(m):
    r = OSM.normalizar(m, OSM.carpeta_crudo(m))
    assert "way/40" not in set(r.extra["registro"]["osm"])
    assert any("wood" in a and "FUERA" in a for a in r.avisos) and r.resumen["sin_clasificar"] == {"wood": 1}


def test_sin_superficie_solo_entra_si_esta_a_30_m_de_la_red_con_superficie(m):
    r = OSM.normalizar(m, OSM.carpeta_crudo(m))
    osm = set(r.extra["registro"]["osm"])
    assert "way/50" in osm                       # a ~10 m de la pista
    assert "way/55" not in osm                   # a ~23 m de E, pero E es asumida: no sirve de ancla (una sola pasada)
    assert "way/60" not in osm                   # lejos de todo


def test_tolerancia_cero_no_incorpora_asumidas(m):
    m.parametros = {"osm_red": {**PARAMS["osm_red"], "tolerancia_vias_sin_superficie_m": p(0, "decision_usuaria")}}
    assert "way/50" not in set(OSM.normalizar(m, OSM.carpeta_crudo(m)).extra["registro"]["osm"])


def test_repetir_la_corrida_da_lo_mismo_y_no_renumera(m):
    r1 = OSM.normalizar(m, OSM.carpeta_crudo(m))
    OSM.confirmar(m, r1)
    r2 = OSM.normalizar(m, OSM.carpeta_crudo(m))
    assert comparar_frames(r1.datos, r2.datos)
    assert r2.resumen["vias_nuevas_en_el_registro"] == 0


def comparar_frames(a, b):
    return a.reset_index(drop=True).equals(b.reset_index(drop=True)) or (list(a.carretera_id) == list(b.carretera_id) and all(
        x.equals_exact(y, 1e-9) for x, y in zip(a.geometry, b.geometry)))


def test_via_nueva_recibe_el_siguiente_numero_aunque_su_id_de_osm_sea_menor(m):
    OSM.confirmar(m, OSM.normalizar(m, OSM.carpeta_crudo(m)))
    antes = reg.leer(m.registro_path).set_index("osm")["carretera_id"].to_dict()
    nueva = via(5, [[-87.469, 14.0615], [-87.468, 14.0615]], highway="tertiary", surface="gravel")    # id de OSM menor que todas
    escribir_crudo(m, [A], [B, C, D, E, G, F, nueva])
    r = OSM.normalizar(m, OSM.carpeta_crudo(m))
    d = r.datos.set_index("carretera_id")
    assert d.loc["TST-005", "superficie"] == "no_pavimentada" and r.resumen["vias_nuevas_en_el_registro"] == 1
    nuevo = r.extra["registro"].set_index("osm")["carretera_id"].to_dict()
    assert all(nuevo[k] == v for k, v in antes.items())                              # ninguna vía existente cambió de código


def test_via_registrada_que_desaparece_se_avisa_y_su_codigo_no_se_reutiliza(m):
    OSM.confirmar(m, OSM.normalizar(m, OSM.carpeta_crudo(m)))                        # TST-004 = E (way/50)
    escribir_crudo(m, [A], [B, C, D, G, F, via(70, [[-87.469, 14.0615], [-87.468, 14.0615]], highway="tertiary", surface="gravel")])
    r = OSM.normalizar(m, OSM.carpeta_crudo(m))
    assert any("TST-004" in a and "ya no aparece" in a for a in r.avisos)
    assert "TST-004" not in set(r.datos.carretera_id)
    assert r.datos.set_index("carretera_id").loc["TST-005", "nombre"] == "Sin nombre (OSM way/70)"     # sigue el último número, no se reutiliza 004
    assert "TST-004" in set(r.extra["registro"]["carretera_id"])                     # sigue en el registro


def test_via_registrada_sin_superficie_se_conserva_aunque_ya_no_este_cerca(m):
    OSM.confirmar(m, OSM.normalizar(m, OSM.carpeta_crudo(m)))
    lejos = via(50, [[-87.4701, 14.0603], [-87.4701, 14.0606]], highway="residential")
    lejos["geometry"]["coordinates"] = [[-87.40, 14.0603], [-87.40, 14.0606]]      # E «se movió» lejos de la pista
    escribir_crudo(m, [A], [B, C, D, lejos, G, F])
    r = OSM.normalizar(m, OSM.carpeta_crudo(m))
    assert "TST-004" in set(r.datos.carretera_id)                                    # registrada: conserva su código y su lugar en la red


def test_sin_registro_y_con_red_existente_se_niega_a_renumerar(m):
    destino = OSM.carpeta_destino(m)
    destino.mkdir(parents=True)
    (destino / "red_vial.geojson").write_text('{"type":"FeatureCollection","features":[]}', encoding="utf-8")
    i = correr(OSM, m)
    assert i.estado == "error" and any("RENUMERARÍA" in e for e in i.errores)
    assert not m.registro_path.exists()


def test_falta_un_parametro_dice_cual(m):
    m.parametros = {"osm_red": {k: v for k, v in PARAMS["osm_red"].items() if k != "superficies"}}
    with pytest.raises(ErrorAdquisicion, match="«superficies»"):
        OSM.normalizar(m, OSM.carpeta_crudo(m))


def test_sin_prefijo_no_normaliza(m):
    m.prefijo = None
    with pytest.raises(ErrorAdquisicion, match="prefijo_codigos"):
        OSM.normalizar(m, OSM.carpeta_crudo(m))


def test_codigos_de_mas_de_999_vias_no_validan(m):
    r = OSM.normalizar(m, OSM.carpeta_crudo(m))
    r.datos.loc[0, "carretera_id"] = "TST-1000"
    assert any("TST-###" in e for e in OSM.validar(m, r))


# ---------- flujo completo ----------
def test_flujo_escribe_red_fuente_registro_y_manifiesto(m):
    previa = OSM.carpeta_destino(m)
    previa.mkdir(parents=True)
    (previa / "FUENTE.json").write_text(json.dumps({"fuente": "x", "notas": "mi nota de la autora"}), encoding="utf-8")
    i = correr(OSM, m)
    assert i.estado == "escrito" and i.diferencias is None and i.resumen["vias"] == 4
    red = gpd.read_file(previa / "red_vial.geojson")
    assert list(red.carretera_id) == ["TST-001", "TST-002", "TST-003", "TST-004"]
    f = json.loads((previa / "FUENTE.json").read_text(encoding="utf-8"))
    assert validar_fuente(f) == [] and f["publicable"] is False and f["redistribucion"] == "ODbL_compartir_igual"
    assert f["notas_previas"] == "mi nota de la autora"                              # lo que ella escribió no se pierde
    assert reg.leer(m.registro_path) is not None
    man = mf.leer(m.manifiesto_path)
    assert "red_vial" in {d["dataset"] for d in man["datasets"]}
    # segunda corrida: idéntica a lo escrito y el FUENTE.json conserva las notas previas
    j = correr(OSM, m)
    assert j.estado == "escrito" and j.diferencias == []
    assert json.loads((previa / "FUENTE.json").read_text(encoding="utf-8"))["notas_previas"] == "mi nota de la autora"


def test_ensayo_no_escribe_nada(m):
    i = correr(OSM, m, ensayo=True)
    assert i.estado == "ensayo" and i.resumen["vias"] == 4
    assert not OSM.carpeta_destino(m).exists() and not m.registro_path.exists() and not m.manifiesto_path.exists()


def test_si_la_validacion_falla_no_se_escribe_nada(m):
    escribir_crudo(m, [], [D, F])            # nada entra: red vacía
    i = correr(OSM, m)
    assert i.estado == "error" and any("vacío" in e for e in i.errores)
    assert not OSM.carpeta_destino(m).exists() and not m.registro_path.exists()


def test_comparar_detecta_atributos_filas_y_geometria(m, tmp_path):
    correr(OSM, m)
    ruta = OSM.carpeta_destino(m) / "red_vial.geojson"
    nuevo = gpd.read_file(ruta)
    assert comparar(ruta, nuevo, "carretera_id") == []
    nuevo.loc[0, "nombre"] = "otro"
    nuevo = nuevo.iloc[:-1].copy()
    nuevo.loc[1, "geometry"] = Polygon([(0, 0), (1, 0), (1, 1)]).boundary
    dif = " | ".join(comparar(ruta, nuevo, "carretera_id"))
    assert "en lo actual y no en lo nuevo" in dif and "«nombre» distinto" in dif and "geometría distinta" in dif
    assert comparar(tmp_path / "no_existe.geojson", nuevo, "carretera_id") is None


# ---------- descarga (Overpass simulado) ----------
def respuesta(*vias):
    return {"elements": [{"type": "way", "id": int(v["properties"]["osm"].split("/")[1]), "tags": {k: x for k, x in v["properties"].items() if k != "osm"},
                          "geometry": [{"lon": c[0], "lat": c[1]} for c in v["geometry"]["coordinates"]]} for v in vias]}


def test_consulta_vias_arma_el_area_y_rechaza_valores_raros():
    q = overpass.consulta_vias(13775092, ["track", "tertiary"])
    assert "area(3613775092)" in q and '"highway"~"^(track|tertiary)$"' in q and "out geom tags" in q
    for malo in ([], ["track\"];out;"], ["Track"], [5]):
        with pytest.raises(ErrorAdquisicion):
            overpass.consulta_vias(1, malo)


def test_a_features_solo_vias_con_geometria():
    r = {"elements": [*respuesta(A)["elements"], {"type": "node", "id": 9, "lat": 1, "lon": 2}, {"type": "way", "id": 7, "tags": {}},
                      {"type": "way", "id": 8, "geometry": [{"lon": 1, "lat": 1}]}]}
    feats = overpass.a_features(r)
    assert len(feats) == 1 and feats[0]["properties"]["osm"] == "way/10" and feats[0]["geometry"]["type"] == "LineString"


def test_pedir_reintenta_con_pausa_y_luego_se_rinde():
    intentos, pausas = [], []

    def abrir(req, timeout):
        intentos.append(req.get_header("User-agent"))
        if len(intentos) < 3:
            raise urllib.error.URLError("sin red")
        return io.BytesIO(json.dumps({"elements": []}).encode())

    assert overpass.pedir("q", abrir=abrir, dormir=pausas.append, pausa_s=30) == {"elements": []}
    assert len(intentos) == 3 and pausas == [30, 30]
    assert "@" not in intentos[0] and intentos[0].startswith("trocha-hn")           # cliente genérico: sin correos ni datos personales

    def siempre_falla(req, timeout):
        raise urllib.error.URLError("caído")

    pausas.clear()
    with pytest.raises(ErrorAdquisicion, match="no respondió tras 4 intentos"):
        overpass.pedir("q", abrir=siempre_falla, dormir=pausas.append)
    assert len(pausas) == 3                                                          # no duerme después del último intento


def test_descargar_escribe_crudo_completo_y_corre_el_flujo(tmp_path):
    m = hacer_municipio(tmp_path)
    consultas, pausas = [], []

    def pedir(q):
        consultas.append(q)
        return respuesta(A) if "^(track)$" in q else respuesta(B, C, D, E, G, F)

    i = correr(OSM, m, pedir=pedir, dormir=pausas.append)                            # no hay crudo: descarga primero
    assert i.estado == "escrito" and len(consultas) == 2 and pausas == [20]
    d = json.loads((OSM.carpeta_crudo(m) / "descarga.json").read_text(encoding="utf-8"))
    assert d["elementos"] == {"vias_tierra": 1, "vias_otras": 6} and d["relacion"] == 123 and d["origen"] == "descargado"
    # con crudo ya presente NO vuelve a descargar
    consultas.clear()
    correr(OSM, m, pedir=pedir, dormir=pausas.append)
    assert consultas == []
    correr(OSM, m, pedir=pedir, dormir=pausas.append, refrescar=True)
    assert len(consultas) == 2


def test_si_la_segunda_consulta_falla_no_queda_un_crudo_a_medias(tmp_path):
    m = hacer_municipio(tmp_path)

    def pedir(q):
        if "^(track)$" in q:
            return respuesta(A)
        raise ErrorAdquisicion("caído")

    i = correr(OSM, m, pedir=pedir, dormir=lambda s: None)
    assert i.estado == "error" and not OSM.carpeta_crudo(m).exists()


def test_ensayo_sin_crudo_no_descarga(tmp_path):
    m = hacer_municipio(tmp_path)
    llamadas = []
    i = correr(OSM, m, ensayo=True, pedir=lambda q: llamadas.append(q))
    assert i.estado == "sin_descargar" and llamadas == [] and not OSM.carpeta_crudo(m).exists()


# ---------- cod_ab_limites (manual) ----------
def hacer_zip(carpeta, columnas=True):
    carpeta.mkdir(parents=True, exist_ok=True)
    cuadro = lambda x: Polygon([(x, 14), (x + 1, 14), (x + 1, 15), (x, 15)])  # noqa: E731
    datos = {"adm2_pcode": ["HN0809", "HN0101"], "adm2_name": ["Lepaterique", "Distrito Central"], "adm1_name": ["Francisco Morazan", "Francisco Morazan"]}
    if not columnas:
        datos.pop("adm1_name")
    g = gpd.GeoDataFrame(datos, geometry=[cuadro(-88), cuadro(-87)], crs=4326)
    tmp = carpeta / "_shp"
    tmp.mkdir()
    g.to_file(tmp / CAPA)
    with zipfile.ZipFile(carpeta / ZIP, "w") as z:
        for f in tmp.iterdir():
            z.write(f, f.name)
    return carpeta / ZIP


def test_cod_ab_sin_el_zip_pide_el_archivo_manual(tmp_path):
    m = hacer_municipio(tmp_path)
    i = correr(COD, m)
    assert i.estado == "falta_crudo" and "HDX bloquea los robots" in i.mensaje and ZIP in i.mensaje


def test_cod_ab_normaliza_valida_y_escribe_en_compartida(tmp_path):
    m = hacer_municipio(tmp_path)
    hacer_zip(COD.carpeta_crudo(m))
    i = correr(COD, m)
    assert i.estado == "escrito" and i.resumen["municipios"] == 2
    destino = m.compartida_dir / "limites_admin_hn"
    lim = gpd.read_file(destino / "limites_admin.geojson")
    assert set(lim.codigo) == {"0809", "0101"} and set(lim.columns) >= {"codigo", "municipio", "departamento"}      # «HN» fuera del código
    f = json.loads((destino / "FUENTE.json").read_text(encoding="utf-8"))
    assert validar_fuente(f) == [] and f["licencia"].startswith("CC BY-IGO") and f["publicable"] is False
    assert "fecha del archivo ZIP" in f["notas"]                                      # sin descarga.json: se dice de dónde sale la fecha
    assert not m.manifiesto_path.exists()                                             # alcance país: no toca el manifiesto del municipio


def test_cod_ab_usa_la_fecha_de_descarga_json_si_existe(tmp_path):
    m = hacer_municipio(tmp_path)
    hacer_zip(COD.carpeta_crudo(m))
    (COD.carpeta_crudo(m) / "descarga.json").write_text('{"fecha": "2026-12-01"}', encoding="utf-8")
    correr(COD, m)
    f = json.loads((m.compartida_dir / "limites_admin_hn" / "FUENTE.json").read_text(encoding="utf-8"))
    assert f["fecha_descarga"] == "2026-12-01" and "indicada en descarga.json" in f["notas"]


def test_cod_ab_codigo_del_municipio_ausente_no_valida(tmp_path):
    m = hacer_municipio(tmp_path)
    m.codigo_cod_ab = "9999"
    hacer_zip(COD.carpeta_crudo(m))
    i = correr(COD, m)
    assert i.estado == "error" and any("9999" in e for e in i.errores)
    assert not (m.compartida_dir / "limites_admin_hn").exists()


def test_cod_ab_con_columnas_cambiadas_o_zip_dañado_dice_que_paso(tmp_path):
    m = hacer_municipio(tmp_path)
    hacer_zip(COD.carpeta_crudo(m), columnas=False)
    i = correr(COD, m)
    assert i.estado == "error" and "adm1_name" in i.mensaje and "formato" in i.mensaje
    (COD.carpeta_crudo(m) / ZIP).write_bytes(b"no es un zip")
    assert correr(COD, m).estado == "error"


# ---------- parámetros por fuente en municipio.yaml ----------
def test_parametros_por_fuente_validan_valor_estado_y_fuente():
    ok = {"fuentes": {"osm_red": {"t": {"valor": 30, "estado": "decision_usuaria", "fuente": "autora"}}}}
    assert validar_municipio(ok, "x") == []
    for malo, texto in (({"t": 30}, "valor"), ({"t": {"valor": 1, "estado": "verificado", "fuente": "x"}}, "estado"),
                        ({"t": {"valor": 1, "estado": "supuesto"}}, "falta «fuente»"), ({"t": {"estado": "supuesto", "fuente": "x"}}, "valor")):
        assert any(texto in e for e in validar_municipio({"fuentes": {"osm_red": malo}}, "x"))


def test_param_sin_valor_por_defecto():
    m = Municipio.__new__(Municipio)
    m.parametros = {"osm_red": {"a": {"valor": 1, "estado": "supuesto", "fuente": "x"}}}
    assert m.param("osm_red", "a") == 1 and m.estado_param("osm_red", "a") == "supuesto"
    with pytest.raises(ErrorAdquisicion, match="municipio.yaml"):
        m.param("osm_red", "b")
    with pytest.raises(ErrorAdquisicion):
        m.param("otra", "a")


def test_registro_carreteras_lectura_y_numeracion(tmp_path):
    ruta = tmp_path / "r.csv"
    assert reg.leer(ruta) is None and reg.siguiente_numero(None, "LEP") == 1
    ruta.write_text("carretera_id,osm\nLEP-001,way/1\nLEP-007,way/2\nOTR-020,way/3\n", encoding="utf-8")
    df = reg.leer(ruta)
    assert reg.siguiente_numero(df, "LEP") == 8 and reg.siguiente_numero(df, "OTR") == 21        # los huecos no se reutilizan; cada prefijo cuenta aparte
    ruta.write_text("carretera_id,osm\nLEP-001,way/1\nLEP-001,way/2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="repetidos"):
        reg.leer(ruta)
    ruta.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="faltan las columnas"):
        reg.leer(ruta)


# ---------- el backend lee lo de alcance país desde compartida/ ----------
def _limites_en(carpeta, nombre="Distrito de prueba"):
    carpeta.mkdir(parents=True, exist_ok=True)
    g = gpd.GeoDataFrame({"codigo": ["0809"], "municipio": [nombre], "departamento": ["Francisco Morazan"]},
                         geometry=[Polygon([(-88, 14), (-87, 14), (-87, 15), (-88, 15)])], crs=4326)
    g.to_file(carpeta / "limites_admin.geojson", driver="GeoJSON")


@pytest.fixture
def backend_aislado(tmp_path, monkeypatch):
    from app.data.backends import LocalBackend

    monkeypatch.setattr(settings, "datos_dir", tmp_path / "datos")
    monkeypatch.setattr(settings, "municipio", "muni")
    (tmp_path / "datos" / "muni" / "real").mkdir(parents=True)
    return LocalBackend(real_dir=tmp_path / "datos" / "muni" / "real", local_dir=tmp_path / "local")


def test_backend_lee_limites_de_compartida_cuando_el_municipio_no_los_trae(backend_aislado, tmp_path):
    _limites_en(tmp_path / "datos" / "compartida" / "limites_admin_hn")
    e = backend_aislado.estado("limites_admin")
    assert e.estado == "REAL" and "compartida" in e.archivo.replace("\\", "/") and e.registros == 1
    assert list(backend_aislado.leer("limites_admin").municipio) == ["Distrito de prueba"]


def test_lo_del_municipio_tiene_prioridad_sobre_compartida(backend_aislado, tmp_path):
    _limites_en(tmp_path / "datos" / "compartida" / "limites_admin_hn", "compartido")
    _limites_en(tmp_path / "datos" / "muni" / "real" / "limites_admin", "del municipio")
    assert list(backend_aislado.leer("limites_admin").municipio) == ["del municipio"]


def test_un_dataset_municipal_no_se_busca_en_compartida(backend_aislado, tmp_path):
    _limites_en(tmp_path / "datos" / "compartida" / "red_vial")             # red_vial es del municipio: compartida/ no cuenta
    assert backend_aislado._candidato_real("red_vial") is None


def test_la_huella_cambia_si_cambia_un_archivo_compartido(backend_aislado, tmp_path):
    import os

    carpeta = tmp_path / "datos" / "compartida" / "limites_admin_hn"
    _limites_en(carpeta)
    antes = backend_aislado.huella()
    f = carpeta / "limites_admin.geojson"
    os.utime(f, (f.stat().st_atime, f.stat().st_mtime + 10))
    assert backend_aislado.huella() != antes


# ---------- --informe ----------
def test_informe_dice_que_hay_que_falta_y_el_origen(tmp_path):
    from app.adquisicion.ejecutar import informe_fuentes

    m = hacer_municipio(tmp_path)
    inf = informe_fuentes(FUENTES.values(), m)
    filas = {f["fuente"]: f for f in inf["fuentes"]}
    assert filas["osm_red"]["crudo"] == "falta" and filas["osm_red"]["salida"] == "falta" and filas["osm_red"]["origen"] == "sin fuente"
    assert filas["cod_ab_limites"]["modo"] == "manual" and not filas["osm_red"]["publicable"]
    escribir_crudo(m, [A], [B, C, D, E, G, F])
    correr(OSM, m)
    otro = m.real_dir / "proyectos"                                               # dataset cargado a mano, sin adaptador
    otro.mkdir()
    (otro / "proyectos.json").write_text("a\n1\n", encoding="utf-8")
    (m.real_dir / "respaldos").mkdir()
    inf = informe_fuentes(FUENTES.values(), m)
    fila = next(f for f in inf["fuentes"] if f["fuente"] == "osm_red")
    assert fila["crudo"] == "hay" and fila["salida"] == "hay" and fila["fecha_descarga"] == "2026-12-01" and fila["problemas"] == []
    assert inf["datasets_sin_adaptador"] == ["proyectos"] and inf["otras_carpetas"] == ["respaldos"]
    assert not (OSM.carpeta_destino(m) / "otro").exists()            # el informe no escribe nada nuevo en los datos


# ---------- descargas HTTP: respeto y bloqueos ----------
def test_http_bloqueo_se_detiene_al_primer_intento_y_pide_descarga_manual():
    from app.adquisicion import http

    llamadas, pausas = [], []

    def abrir(req, timeout):
        llamadas.append(req.get_header("User-agent"))
        raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)

    with pytest.raises(ErrorAdquisicion, match="a mano"):
        http.obtener("https://ejemplo.org/x", abrir=abrir, dormir=pausas.append)
    assert len(llamadas) == 1 and pausas == []                       # no insiste ni espera: no se esquiva un bloqueo (regla 7)
    assert "@" not in llamadas[0] and llamadas[0].startswith("trocha-hn")


def test_http_reintenta_errores_de_servidor_y_de_red_con_pausa():
    from app.adquisicion import http

    estados, pausas = [503, "red"], []

    def abrir(req, timeout):
        if estados:
            e = estados.pop(0)
            raise urllib.error.HTTPError(req.full_url, e, "x", {}, None) if isinstance(e, int) else urllib.error.URLError("sin red")
        return io.BytesIO(b"datos")

    assert http.obtener("https://ejemplo.org/x", abrir=abrir, dormir=pausas.append) == b"datos" and pausas == [30, 30]
    with pytest.raises(ErrorAdquisicion, match="tras 3 intentos"):
        http.obtener("https://ejemplo.org/x", abrir=lambda r, timeout: (_ for _ in ()).throw(urllib.error.URLError("caído")), dormir=lambda s: None)


# ---------- osm_cauces ----------
CAUCES = FUENTES["osm_cauces"]
GIGA = FUENTES["giga_escuelas"]
PARAMS_TODO = {**PARAMS, "osm_cauces": {"waterway": p(["river", "stream"]), "orden_por_tipo": p({"river": 1, "stream": 2})},
               "giga_escuelas": {"niveles": p({"Primary": "primaria", "Pre-Primary": "preprimaria", "Secondary": "secundaria"})}}


def cauce(osm, coords, **tags):
    return via(osm, coords, **tags)


def escribir_cauces(m, feats, fecha="2026-12-01"):
    c = CAUCES.carpeta_crudo(m)
    c.mkdir(parents=True, exist_ok=True)
    (c / "cauces.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")
    (c / "descarga.json").write_text(json.dumps({"fecha": fecha, "origen": "prueba"}), encoding="utf-8")


def test_cauces_orden_por_tipo_nombre_vacio_y_osm_como_clave(tmp_path):
    m = hacer_municipio(tmp_path, PARAMS_TODO)
    escribir_cauces(m, [cauce(1, [[-87.4, 14.0], [-87.4, 14.1]], waterway="river", name="Río Grande"), cauce(2, [[-87.5, 14.0], [-87.5, 14.1]], waterway="stream"),
                        cauce(3, [[-87.6, 14.0], [-87.6, 14.1]], waterway="canal")])
    r = CAUCES.normalizar(m, CAUCES.carpeta_crudo(m))
    d = r.datos.set_index("osm")
    assert d.loc["way/1", "orden"] == 1 and d.loc["way/1", "nombre"] == "Río Grande"
    assert d.loc["way/2", "orden"] == 2 and d.loc["way/2", "nombre"] == ""            # sin nombre en OSM: texto vacío, como en la prueba
    assert "way/3" not in d.index and any("canal" in a or "fuera" in a for a in r.avisos)
    assert CAUCES.validar(m, r) == []


def test_cauces_orden_incompleto_no_se_adivina(tmp_path):
    m = hacer_municipio(tmp_path, {**PARAMS_TODO, "osm_cauces": {"waterway": p(["river", "stream", "canal"]), "orden_por_tipo": p({"river": 1, "stream": 2})}})
    escribir_cauces(m, [cauce(1, [[-87.4, 14.0], [-87.4, 14.1]], waterway="river")])
    with pytest.raises(ErrorAdquisicion, match="orden_por_tipo no cubre"):
        CAUCES.normalizar(m, CAUCES.carpeta_crudo(m))


def test_cauces_flujo_completo_descarga_escribe_y_repetir_es_identico(tmp_path):
    m = hacer_municipio(tmp_path, PARAMS_TODO)
    consultas = []

    def pedir(q):
        consultas.append(q)
        return respuesta(cauce(1, [[-87.4, 14.0], [-87.4, 14.1]], waterway="river", name="R"), cauce(2, [[-87.5, 14.0], [-87.5, 14.1]], waterway="stream"))

    i = correr(CAUCES, m, pedir=pedir, dormir=lambda s: None)
    assert i.estado == "escrito" and len(consultas) == 1 and '"waterway"~"^(river|stream)$"' in consultas[0]
    f = json.loads((CAUCES.carpeta_destino(m) / "FUENTE.json").read_text(encoding="utf-8"))
    assert validar_fuente(f) == [] and f["publicable"] is False and "NO es orden hidrológico" in f["notas"]
    assert correr(CAUCES, m).diferencias == []                                          # clave osm: misma corrida, mismo resultado


def test_comparar_sin_clave_va_fila_por_fila_en_orden(tmp_path):
    ruta = tmp_path / "x.geojson"
    base = gpd.GeoDataFrame({"nombre": ["a", "b"]}, geometry=gpd.points_from_xy([0, 1], [0, 1]), crs=4326)
    base.to_file(ruta, driver="GeoJSON")
    assert comparar(ruta, base, "") == []
    otro = base.copy()
    otro.loc[1, "nombre"] = "z"
    assert any("«nombre» distinto en 1 filas" in d for d in comparar(ruta, otro, ""))
    assert any("filas: 2 en lo actual y 1 en lo nuevo" in d for d in comparar(ruta, base.iloc[:1], ""))
    con_osm = base.assign(osm=["w1", "w2"])                                             # archivo anterior sin la columna clave: cae a posición
    assert comparar(ruta, con_osm, "osm") == []


# ---------- giga_escuelas ----------
def triangulo_en(carpeta):
    carpeta.mkdir(parents=True, exist_ok=True)
    g = gpd.GeoDataFrame({"codigo": ["0809", "0101"], "municipio": ["Muni", "Otro"], "departamento": ["FM", "FM"]},
                         geometry=[Polygon([(-88, 14), (-87, 14), (-88, 15)]), Polygon([(-87, 15), (-86, 15), (-86, 14), (-87, 14)])], crs=4326)
    g.to_file(carpeta / "limites_admin.geojson", driver="GeoJSON")


CSV_GIGA = ("school_name,longitude,latitude,education_level,connectivity\n"
            "DENTRO PRIMARIA,-87.8,14.2,Primary,No\n"
            "DENTRO PREPRIMARIA,-87.8,14.2,Pre-Primary,No\n"
            "DENTRO SECUNDARIA,-87.7,14.1,Secondary,Yes\n"
            "DENTRO MIXTA,-87.9,14.3,\"Pre-primary and Primary\",No\n"
            "EN LA CAJA PERO FUERA,-87.2,14.9,Primary,No\n"      # dentro del rectángulo del municipio, fuera de su polígono (triángulo)
            "OTRO MUNICIPIO,-86.5,14.5,Primary,No\n"
            "SIN COORDENADA,,,Primary,No\n")


def preparar_giga(tmp_path, csv=CSV_GIGA):
    m = hacer_municipio(tmp_path, PARAMS_TODO)
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    c = GIGA.carpeta_crudo(m)
    c.mkdir(parents=True, exist_ok=True)
    (c / "giga_connectivity_data.csv").write_text(csv, encoding="utf-8")
    (c / "descarga.json").write_text(json.dumps({"fecha": "2026-12-15", "origen": "prueba", "fuente_hdx": "Giga | Ministerio"}), encoding="utf-8")
    return m


def test_escuelas_se_recortan_por_el_poligono_no_por_un_rectangulo(tmp_path):
    m = preparar_giga(tmp_path)
    r = GIGA.normalizar(m, GIGA.carpeta_crudo(m))
    nombres = list(r.datos["nombre"])
    assert nombres == ["DENTRO PRIMARIA", "DENTRO PREPRIMARIA", "DENTRO SECUNDARIA", "DENTRO MIXTA"]    # conserva el orden del CSV
    assert "EN LA CAJA PERO FUERA" not in nombres                                                       # la lección de las 133 escuelas
    assert r.resumen["dentro_del_municipio"] == 4 and r.resumen["ubicaciones_distintas"] == 3 and r.resumen["con_coordenada"] == 6


def test_escuelas_traduce_niveles_y_no_adivina_los_que_no_estan_en_la_tabla(tmp_path):
    m = preparar_giga(tmp_path)
    r = GIGA.normalizar(m, GIGA.carpeta_crudo(m))
    assert list(r.datos["nivel"].fillna("?")) == ["primaria", "preprimaria", "secundaria", "?"]
    assert any("Pre-primary and Primary" in a and "no se adivina" in a for a in r.avisos)
    assert GIGA.validar(m, r) == []


def test_escuelas_sin_limites_o_con_codigo_ausente_dice_que_hacer(tmp_path):
    m = hacer_municipio(tmp_path, PARAMS_TODO)
    c = GIGA.carpeta_crudo(m)
    c.mkdir(parents=True)
    (c / "giga_connectivity_data.csv").write_text(CSV_GIGA, encoding="utf-8")
    (c / "descarga.json").write_text('{"fecha": "2026-12-15"}', encoding="utf-8")
    with pytest.raises(ErrorAdquisicion, match="cod_ab_limites"):
        GIGA.normalizar(m, c)
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    m.codigo_cod_ab = "9999"
    with pytest.raises(ErrorAdquisicion, match="9999"):
        GIGA.normalizar(m, c)
    m.codigo_cod_ab = None
    with pytest.raises(ErrorAdquisicion, match="codigo_cod_ab"):
        GIGA.normalizar(m, c)


def test_escuelas_flujo_escribe_con_fuente_y_el_crudo_nacional_va_a_compartida(tmp_path):
    m = preparar_giga(tmp_path)
    assert str(GIGA.carpeta_crudo(m)).startswith(str(m.compartida_dir))                  # un CSV nacional se baja una vez para todos los municipios
    i = correr(GIGA, m)
    assert i.estado == "escrito" and i.diferencias is None
    out = gpd.read_file(GIGA.carpeta_destino(m) / "escuelas.geojson")
    assert len(out) == 4 and set(out.columns) >= {"nombre", "nivel"}
    f = json.loads((GIGA.carpeta_destino(m) / "FUENTE.json").read_text(encoding="utf-8"))
    assert validar_fuente(f) == [] and f["licencia"].startswith("CC BY") and f["publicable"] is False and "nunca un rectángulo" in f["notas"]
    assert correr(GIGA, m).diferencias == []


def test_escuelas_descarga_con_hdx_simulado_y_bloqueo(tmp_path):
    m = hacer_municipio(tmp_path, PARAMS_TODO)
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    paquete = json.dumps({"result": {"license_title": "CC BY", "dataset_source": "Giga", "last_modified": "2026-08-06",
                                     "resources": [{"name": "x-connectivity-data.csv", "url": "https://hdx/x.csv"}, {"name": "schema.csv", "url": "https://hdx/s.csv"}]}}).encode()
    pedidas = []

    def pedir(url):
        pedidas.append(url)
        return paquete if "package_show" in url else CSV_GIGA.encode()

    i = correr(GIGA, m, pedir=pedir, dormir=lambda s: None)
    assert i.estado == "escrito" and pedidas[1] == "https://hdx/x.csv" and len(pedidas) == 2
    d = json.loads((GIGA.carpeta_crudo(m) / "descarga.json").read_text(encoding="utf-8"))
    assert d["origen"] == "descargado" and d["filas"] == 7 and d["licencia_hdx"] == "CC BY"

    # HDX bloquea: el adaptador se detiene, no deja crudo y dice cómo hacerlo a mano
    m2 = hacer_municipio(tmp_path / "otro", PARAMS_TODO)

    def bloqueado(url):
        raise ErrorAdquisicion("El servidor rechazó el acceso automático (HTTP 403). descargue el archivo a mano")

    i = correr(GIGA, m2, pedir=bloqueado, dormir=lambda s: None)
    assert i.estado == "error" and "a mano" in i.mensaje and not GIGA.carpeta_crudo(m2).exists()


def test_escuelas_hdx_sin_el_recurso_o_con_columnas_cambiadas_no_escribe_nada(tmp_path):
    m = hacer_municipio(tmp_path, PARAMS_TODO)
    sin_recurso = json.dumps({"result": {"resources": [{"name": "otra-cosa.csv", "url": "u"}]}}).encode()
    i = correr(GIGA, m, pedir=lambda u: sin_recurso, dormir=lambda s: None)
    assert i.estado == "error" and "connectivity-data.csv" in i.mensaje and not GIGA.carpeta_crudo(m).exists()
    paquete = json.dumps({"result": {"resources": [{"name": "x-connectivity-data.csv", "url": "https://hdx/x.csv"}]}}).encode()
    i = correr(GIGA, m, pedir=lambda u: paquete if "package_show" in u else b"a,b\n1,2\n", dormir=lambda s: None)
    assert i.estado == "error" and "columnas" in i.mensaje and not GIGA.carpeta_crudo(m).exists()


# ---------- geonames_worldpop y comunidades_worldpop ----------
import numpy as np
import rasterio
from rasterio.transform import from_origin

from app.adquisicion.fuentes.geonames_worldpop import TIF, URL_GEONAMES, URL_WORLDPOP, ZIP as ZIP_GN

POB = FUENTES["geonames_worldpop"]
COM = FUENTES["comunidades_worldpop"]
PARAMS_POB = {**PARAMS_TODO, "geonames_worldpop": {
    "clase_geonames": p(["P"]), "radio_asignacion_m": p(1500), "poblacion_minima": p(1),
    "etiqueta_poblacion": p("Estimación WorldPop 2025 (no es censo): población a ≤{radio_km} km repartida a la localidad más cercana")}}


def fila_geonames(nombre, lon, lat, clase="P", pob=0):
    f = [""] * 19
    f[0], f[1], f[4], f[5], f[6], f[7], f[14] = "1", nombre, str(lat), str(lon), clase, "PPL", str(pob)
    return "\t".join(f)


# Municipio = triángulo (-88,14) (-87,14) (-88,15). Píxeles de 0.01° (~1 km). Las localidades caen dentro de un píxel (nunca en un borde).
LOCALIDADES = [("Aldea A", -87.803, 14.203), ("Aldea B", -87.703, 14.103), ("Aldea E", -87.903, 14.803)]
FUERA = [("En la caja pero fuera", -87.203, 14.903), ("Otro municipio", -86.503, 14.503)]


def hacer_crudo_poblacion(m, extra_filas=()):
    c = POB.carpeta_crudo(m)
    c.mkdir(parents=True, exist_ok=True)
    txt = "\n".join([fila_geonames(*l) for l in LOCALIDADES] + [fila_geonames(*l) for l in FUERA] + [fila_geonames("Un río", -87.8, 14.3, clase="H")] + list(extra_filas))
    with zipfile.ZipFile(c / ZIP_GN, "w") as z:
        z.writestr("HN.txt", txt)
    v = np.zeros((100, 100), dtype="float32")
    v[79, 19] = 100        # píxel de Aldea A
    v[89, 29] = 50         # píxel de Aldea B
    v[95, 50] = 30         # dentro del municipio pero a ~20 km de toda localidad: población dispersa
    v[9, 79] = 999         # dentro de la caja del municipio, FUERA de su polígono: no cuenta
    with rasterio.open(c / TIF, "w", driver="GTiff", height=100, width=100, count=1, dtype="float32", crs="EPSG:4326", transform=from_origin(-88, 15, 0.01, 0.01), nodata=-99999) as dst:
        dst.write(v, 1)
    (c / "descarga.json").write_text(json.dumps({"fecha": "2026-12-15", "fecha_worldpop": "2026-12-01", "origen": "prueba"}), encoding="utf-8")


def preparar_poblacion(tmp_path):
    m = hacer_municipio(tmp_path, PARAMS_POB)
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    hacer_crudo_poblacion(m)
    return m


def test_localidades_reparten_la_poblacion_sin_contarla_dos_veces(tmp_path):
    m = preparar_poblacion(tmp_path)
    r = POB.normalizar(m, POB.carpeta_crudo(m))
    d = r.datos.set_index("nombre")
    assert d.loc["Aldea A", "poblacion"] == 100 and d.loc["Aldea B", "poblacion"] == 50
    assert r.resumen["total_municipio"] == 180 and r.resumen["asignada"] == 150 and r.resumen["dispersa"] == 30       # lo lejano NO se asigna a nadie
    assert r.resumen["suma_asignada"] == 150                                                                          # y lo asignado suma lo mismo
    assert POB.validar(m, r) == []


def test_localidades_sin_estimacion_quedan_vacias_nunca_cero_y_con_su_fuente(tmp_path):
    m = preparar_poblacion(tmp_path)
    d = POB.normalizar(m, POB.carpeta_crudo(m)).datos.set_index("nombre")
    assert d.loc["Aldea E", "poblacion"] is None or d["poblacion"].isna()["Aldea E"]
    assert d["poblacion_fuente"].isna()["Aldea E"] and "no es censo" in d.loc["Aldea A", "poblacion_fuente"] and "1.5 km" in d.loc["Aldea A", "poblacion_fuente"]


def test_localidades_recortan_por_poligono_y_solo_la_clase_pedida(tmp_path):
    m = preparar_poblacion(tmp_path)
    r = POB.normalizar(m, POB.carpeta_crudo(m))
    assert list(r.datos["nombre"]) == ["Aldea A", "Aldea B", "Aldea E"]            # ni la de la caja, ni la de otro municipio, ni el río (clase H)
    assert r.resumen["dentro_del_municipio"] == 3


def test_localidades_la_poblacion_minima_se_lee_del_yaml(tmp_path):
    params = {**PARAMS_POB, "geonames_worldpop": {**PARAMS_POB["geonames_worldpop"], "poblacion_minima": p(60)}}
    m = hacer_municipio(tmp_path, params)
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    hacer_crudo_poblacion(m)
    d = POB.normalizar(m, POB.carpeta_crudo(m)).datos.set_index("nombre")
    assert d.loc["Aldea A", "poblacion"] == 100 and d["poblacion"].isna()["Aldea B"]      # 50 < 60: sin población
    sin = {**PARAMS_POB, "geonames_worldpop": {k: v for k, v in PARAMS_POB["geonames_worldpop"].items() if k != "radio_asignacion_m"}}
    with pytest.raises(ErrorAdquisicion, match="radio_asignacion_m"):
        POB.normalizar(hacer_municipio(tmp_path / "x", sin), POB.carpeta_crudo(m))


def test_localidades_un_volcado_de_geonames_malformado_se_detiene(tmp_path):
    m = hacer_municipio(tmp_path, PARAMS_POB)
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    hacer_crudo_poblacion(m, extra_filas=["solo\tdos"])
    with pytest.raises(ErrorAdquisicion, match="menos de 15 columnas"):
        POB.normalizar(m, POB.carpeta_crudo(m))


def test_localidades_flujo_escribe_con_metodo_y_repetir_es_identico(tmp_path):
    m = preparar_poblacion(tmp_path)
    i = correr(POB, m)
    assert i.estado == "escrito"
    f = json.loads((POB.carpeta_destino(m) / "FUENTE.json").read_text(encoding="utf-8"))
    assert validar_fuente(f) == [] and f["publicable"] is False and f["fecha_worldpop"] == "2026-12-01" and "NO CENSO" in f["metodo_poblacion"]
    assert "(ráster de WorldPop del 2026-12-01)" in f["notas"] and "~180 personas" in f["metodo_poblacion"]
    assert correr(POB, m).diferencias == []                          # un entero que admite vacío se lee igual de vuelta: nada de diferencias falsas


def test_localidades_descarga_simulada_y_fallo_de_worldpop_no_deja_nada(tmp_path):
    m = preparar_poblacion(tmp_path)
    c = POB.carpeta_crudo(m)
    zip_b, tif_b = (c / ZIP_GN).read_bytes(), (c / TIF).read_bytes()
    for a in (ZIP_GN, TIF, "descarga.json"):
        (c / a).unlink()
    pedidas = []
    i = correr(POB, m, pedir=lambda u: (pedidas.append(u), zip_b if u == URL_GEONAMES else tif_b)[1], dormir=lambda s: None)
    assert i.estado == "escrito" and pedidas == [URL_GEONAMES, URL_WORLDPOP]
    assert json.loads((c / "descarga.json").read_text(encoding="utf-8"))["origen"] == "descargado"
    m2 = hacer_municipio(tmp_path / "otro", PARAMS_POB)
    triangulo_en(m2.compartida_dir / "limites_admin_hn")

    def cae_worldpop(u):
        if u == URL_WORLDPOP:
            raise ErrorAdquisicion("No hubo respuesta de WorldPop")
        return zip_b

    i = correr(POB, m2, pedir=cae_worldpop, dormir=lambda s: None)
    assert i.estado == "error" and "WorldPop" in i.mensaje and not POB.carpeta_crudo(m2).exists()           # todo o nada: ni el zip a medias


def test_comunidades_se_derivan_solo_de_las_localidades_con_poblacion(tmp_path):
    m = preparar_poblacion(tmp_path)
    i = correr(COM, m)
    assert i.estado == "falta_crudo" and "geonames_worldpop" in i.mensaje and not COM.carpeta_destino(m).exists()     # sin localidades no hay nada que derivar
    correr(POB, m)
    i = correr(COM, m)
    assert i.estado == "escrito"
    out = gpd.read_file(COM.carpeta_destino(m) / "comunidades.geojson")
    assert sorted(out["nombre"]) == ["Aldea A", "Aldea B"] and int(out["poblacion"].sum()) == 150                      # Aldea E (sin estimación) no es comunidad
    f = json.loads((COM.carpeta_destino(m) / "FUENTE.json").read_text(encoding="utf-8"))
    assert validar_fuente(f) == [] and f["publicable"] is False and "Ráster de WorldPop del 2026-12-01" in f["notas"] and "NO CENSO" in f["notas"]
    assert correr(COM, m).diferencias == []


def test_comunidades_refrescar_no_descarga_nada_y_una_derivada_no_se_cuenta_como_manual(tmp_path):
    m = preparar_poblacion(tmp_path)
    correr(POB, m)
    i = correr(COM, m, refrescar=True, pedir=lambda u: pytest.fail("una fuente derivada no debe descargar"))
    assert i.estado == "escrito" and COM.modo == "derivada"
    assert correr(COM, m, ensayo=True).estado == "ensayo"


def test_comparar_numeros_iguales_aunque_se_guarden_distinto(tmp_path):
    import pandas as pd

    ruta = tmp_path / "x.geojson"
    gdf = gpd.GeoDataFrame({"nombre": ["a", "b", "c"], "n": [12.0, None, 7.0]}, geometry=gpd.points_from_xy([0, 1, 2], [0, 1, 2]), crs=4326)
    gdf.to_file(ruta, driver="GeoJSON")
    nuevo = gdf.assign(n=pd.array([12, None, 7], dtype="Int64"))
    assert comparar(ruta, nuevo, "") == []                                      # 12.0 y Int64 12 son el mismo número; vacío = vacío
    assert any("«n» distinto en 1 filas" in d for d in comparar(ruta, nuevo.assign(n=pd.array([12, 0, 7], dtype="Int64")), ""))   # vacío y 0 NO son lo mismo


# ---------- http: un 4xx de la petición no se reintenta ----------
def test_http_un_4xx_de_la_peticion_no_se_reintenta_pero_429_y_408_si():
    from app.adquisicion import http

    pausas, llamadas = [], []

    def abrir(req, timeout):
        llamadas.append(1)
        raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, None)

    with pytest.raises(ErrorAdquisicion, match="HTTP 400"):
        http.obtener("https://ejemplo.org/x", abrir=abrir, dormir=pausas.append)
    assert len(llamadas) == 1 and pausas == []
    for codigo in (429, 408):
        llamadas.clear()
        with pytest.raises(ErrorAdquisicion, match="tras 3 intentos"):
            http.obtener("https://ejemplo.org/x", abrir=lambda r, timeout, c=codigo: (llamadas.append(1), (_ for _ in ()).throw(urllib.error.HTTPError(r.full_url, c, "x", {}, None)))[1], dormir=lambda s: None)
        assert len(llamadas) == 3


# ---------- open_meteo_lluvia ----------
import datetime as _dt

from app.adquisicion.fuentes.open_meteo_lluvia import PAUSA_S, URL as URL_OM, agregar_en_la_via, celdas_de, resumir, tramos_del_municipio

LLUVIA = FUENTES["open_meteo_lluvia"]
PARAMS_LLUVIA = {**PARAMS_POB, "open_meteo_lluvia": {"anio_inicial": p(2000), "anio_final": p(2002), "dias_minimos_por_anio": p(350), "max_consultas": p(5),
                                                     "agregacion_en_la_via": p("media_ponderada_por_longitud")}}


def preparar_lluvia(tmp_path, params=PARAMS_LLUVIA):
    m = hacer_municipio(tmp_path, params)
    red = gpd.GeoDataFrame({"carretera_id": ["TST-001", "TST-002"], "nombre": ["a", "b"]}, crs=4326,
                           geometry=[gpd.GeoSeries.from_wkt(["LINESTRING(-87.47 14.06, -87.47 14.0711)"]).iloc[0],       # ~1.2 km: 3 tramos, celda A
                                     gpd.GeoSeries.from_wkt(["LINESTRING(-87.80 14.06, -87.80 14.0645)"]).iloc[0]])      # ~0.5 km: 1 tramo, celda B
    (m.real_dir / "red_vial").mkdir(parents=True)
    red.to_file(m.real_dir / "red_vial" / "red_vial.geojson", driver="GeoJSON")
    return m


def serie(anios, mm_dia=1.0, dia_fuerte=50.0, dias_ultimo_anio=None):
    fechas, vals = [], []
    for a in anios:
        d = _dt.date(a, 1, 1)
        while d.year == a:
            fechas.append(d.isoformat())
            vals.append(dia_fuerte if (d.month, d.day) == (7, 1) else mm_dia)
            d += _dt.timedelta(days=1)
    if dias_ultimo_anio:                                                   # el último año solo trae parte de los días
        ult = anios[-1]
        keep = [i for i, f in enumerate(fechas) if not f.startswith(str(ult))] + [i for i, f in enumerate(fechas) if f.startswith(str(ult))][:dias_ultimo_anio]
        fechas, vals = [fechas[i] for i in keep], [vals[i] for i in keep]
    return fechas, vals


def respuesta_lluvia(url, **kw):
    f, v = serie(range(2000, 2003), **kw)
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    return json.dumps({"latitude": float(q["latitude"][0]), "longitude": float(q["longitude"][0]), "daily": {"time": f, "precipitation_sum": v}}).encode()


def test_lluvia_los_tramos_de_una_celda_comparten_valor_y_hay_una_consulta_por_celda(tmp_path):
    m = preparar_lluvia(tmp_path)
    c = celdas_de(tramos_del_municipio(m))
    assert sorted(len(v["ids"]) for v in c.values()) == [1, 3] and len(c) == 2
    urls, pausas = [], []
    i = correr(LLUVIA, m, pedir=lambda u: (urls.append(u), respuesta_lluvia(u))[1], dormir=pausas.append)
    assert i.estado == "escrito" and len(urls) == 2 and pausas == [PAUSA_S] and all(u.startswith(URL_OM) for u in urls)     # una consulta por celda, con pausa entre ellas
    q = urllib.parse.parse_qs(urllib.parse.urlparse(urls[0]).query)
    assert q["start_date"] == ["2000-01-01"] and q["end_date"] == ["2002-12-31"] and q["daily"] == ["precipitation_sum"]
    df = pd.read_csv(LLUVIA.carpeta_destino(m) / "estadisticas_tramo.csv")
    assert len(df) == 4 and df["lluvia_max_24h_mm"].eq(50.0).all()
    assert df["lluvia_anual_mm"].eq(414.3).all()                       # 2000 (366 d) → 415, 2001 y 2002 (365 d) → 414: cada día 1 mm salvo el 1-jul con 50 mm; promedio 414,3
    assert list(df.columns)[:4] == ["tramo_id", "lluvia_anual_mm", "lluvia_max_24h_mm", "entorno_id"] and df["pendiente_pct"].isna().all()      # solo lluvia: el resto queda vacío
    assert df.set_index("tramo_id")["entorno_id"].to_dict() == {t: t.rsplit("-", 1)[0] for t in df["tramo_id"]}          # el entorno de cada tramo es su vía


def agregar_via_en_dos_celdas(m):
    """Añade TST-009: una vía E-O de ~1,1 km que cruza el límite de celda ERA5 en lon -87,50 (a ~0,54 km del inicio): sus dos tramos caen en celdas distintas."""
    red = gpd.read_file(m.real_dir / "red_vial" / "red_vial.geojson")
    cruza = gpd.GeoDataFrame({"carretera_id": ["TST-009"], "nombre": ["z"]}, crs=4326, geometry=gpd.GeoSeries.from_wkt(["LINESTRING(-87.505 14.06, -87.495 14.06)"]))
    pd.concat([red, cruza]).pipe(gpd.GeoDataFrame, crs=4326).to_file(m.real_dir / "red_vial" / "red_vial.geojson", driver="GeoJSON")


def respuesta_lluvia_por_celda(url):
    """Mismo diseño de serie, pero la celda del este (lon ≥ -87,50) llueve el doble: 2 mm/día y 80 mm el 1-jul."""
    lon = float(urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["longitude"][0])
    return respuesta_lluvia(url, mm_dia=2.0, dia_fuerte=80.0) if lon >= -87.5 else respuesta_lluvia(url)


def test_lluvia_es_del_entorno_la_via_que_cruza_celdas_recibe_la_media_ponderada_por_longitud_y_sus_tramos_la_heredan(tmp_path):
    m = preparar_lluvia(tmp_path)
    agregar_via_en_dos_celdas(m)
    tramos = tramos_del_municipio(m)
    cruz = tramos[tramos["carretera_id"] == "TST-009"].sort_values("km_ini")
    celdas = celdas_de(tramos)
    assert len(cruz) == 2 and cruz["longitud_m"].nunique() == 2 and len(celdas) == 3                    # dos tramos de distinto largo, en dos celdas; con las dos de antes son 3
    i = correr(LLUVIA, m, pedir=respuesta_lluvia_por_celda, dormir=lambda s: None)
    assert i.estado == "escrito"
    df = pd.read_csv(LLUVIA.carpeta_destino(m) / "estadisticas_tramo.csv").set_index("tramo_id")
    oeste, este = resumir(*serie(range(2000, 2003)), 2000, 2002, 350), resumir(*serie(range(2000, 2003), mm_dia=2.0, dia_fuerte=80.0), 2000, 2002, 350)
    assert oeste["lluvia_anual_mm"] != este["lluvia_anual_mm"] and oeste["lluvia_max_24h_mm"] != este["lluvia_max_24h_mm"]
    a, b = cruz["longitud_m"].tolist()                                                                  # el primer tramo (km 0) cae al oeste, el segundo al este
    for col in ("lluvia_anual_mm", "lluvia_max_24h_mm"):
        esperado = round((a * oeste[col] + b * este[col]) / (a + b), 1)
        assert df.loc[cruz["tramo_id"], col].tolist() == [esperado, esperado]                          # los dos tramos heredan el MISMO valor de la vía
        assert min(oeste[col], este[col]) < esperado < max(oeste[col], este[col]) and esperado != round((oeste[col] + este[col]) / 2, 1)   # ponderado, no promedio simple
    assert df.loc[cruz["tramo_id"], "entorno_id"].eq("TST-009").all()
    for via, celda in (("TST-001", este), ("TST-002", oeste)):                                          # una vía dentro de una sola celda queda igual que su celda (TST-001 en lon -87,47: este; TST-002 en -87,80: oeste)
        sel = df.loc[[t for t in df.index if t.startswith(via)]]
        assert sel["lluvia_anual_mm"].eq(celda["lluvia_anual_mm"]).all() and sel["lluvia_max_24h_mm"].eq(celda["lluvia_max_24h_mm"]).all()
    f = json.loads((LLUVIA.carpeta_destino(m) / "FUENTE.json").read_text(encoding="utf-8"))
    assert "1 vía(s) cruzan más de una celda (TST-009)" in f["notas"] and "media ponderada por longitud" in f["notas"] and validar_fuente(f) == []


def test_lluvia_agregar_en_la_via_con_numeros_a_mano():
    filas = pd.DataFrame({"tramo_id": ["V-00000", "V-00500", "W-00000"], "carretera_id": ["V", "V", "W"], "longitud_m": [500.0, 250.0, 500.0],
                          "lluvia_anual_mm": [1000.0, 1900.0, 1500.0], "lluvia_max_24h_mm": [60.0, 120.0, 90.0]})
    r = agregar_en_la_via(filas).set_index("tramo_id")
    assert r.loc[["V-00000", "V-00500"], "lluvia_anual_mm"].tolist() == [1300.0, 1300.0]                # (500·1000 + 250·1900) / 750
    assert r.loc[["V-00000", "V-00500"], "lluvia_max_24h_mm"].tolist() == [80.0, 80.0]                  # (500·60 + 250·120) / 750
    assert r.loc["W-00000", "lluvia_anual_mm"] == 1500.0 and r["entorno_id"].tolist() == ["V", "V", "W"]
    assert filas["lluvia_anual_mm"].tolist() == [1000.0, 1900.0, 1500.0]                                # no modifica la entrada


def test_lluvia_un_criterio_de_agregacion_que_no_existe_se_rechaza_y_no_se_inventa(tmp_path):
    m = preparar_lluvia(tmp_path, {**PARAMS_LLUVIA, "open_meteo_lluvia": {**PARAMS_LLUVIA["open_meteo_lluvia"], "agregacion_en_la_via": p("maximo")}})
    i = correr(LLUVIA, m, pedir=respuesta_lluvia, dormir=lambda s: None)
    assert i.estado == "error" and "media_ponderada_por_longitud" in i.mensaje and not (LLUVIA.carpeta_destino(m) / "estadisticas_tramo.csv").exists()
    m2 = preparar_lluvia(tmp_path / "sin", {**PARAMS_LLUVIA, "open_meteo_lluvia": {k: v for k, v in PARAMS_LLUVIA["open_meteo_lluvia"].items() if k != "agregacion_en_la_via"}})
    i2 = correr(LLUVIA, m2, pedir=respuesta_lluvia, dormir=lambda s: None)
    assert i2.estado == "error" and "agregacion_en_la_via" in i2.mensaje


def test_lluvia_un_anio_incompleto_no_entra_en_el_promedio():
    f, v = serie(range(2000, 2004), dias_ultimo_anio=100)
    r = resumir(f, v, 2000, 2003, 350)
    assert r["anios"] == 3 and r["lluvia_max_24h_mm"] == 50.0
    assert resumir(f, v, 2003, 2003, 350) == {"lluvia_anual_mm": None, "lluvia_max_24h_mm": None, "anios": 0}


def test_lluvia_flujo_fuente_no_comercial_y_repetir_es_identico(tmp_path):
    m = preparar_lluvia(tmp_path)
    correr(LLUVIA, m, pedir=respuesta_lluvia, dormir=lambda s: None)
    f = json.loads((LLUVIA.carpeta_destino(m) / "FUENTE.json").read_text(encoding="utf-8"))
    assert validar_fuente(f) == [] and f["uso"] == "no_comercial" and f["publicable"] is False and "CC BY 4.0" in f["atribucion"] and "ENTORNO" in f["notas"] and "ninguna vía cruza más de una celda" in f["notas"]
    assert correr(LLUVIA, m).diferencias == []
    otra = preparar_lluvia(tmp_path / "otra")
    correr(LLUVIA, otra, pedir=lambda u: respuesta_lluvia(u, dia_fuerte=80.0), dormir=lambda s: None)
    dif = comparar_tabla(LLUVIA.carpeta_destino(m) / "estadisticas_tramo.csv", pd.read_csv(LLUVIA.carpeta_destino(otra) / "estadisticas_tramo.csv"), "tramo_id")
    assert any("lluvia_max_24h_mm" in d for d in dif)


def test_lluvia_si_la_red_cambia_o_el_periodo_cambia_pide_refrescar_y_no_inventa(tmp_path):
    m = preparar_lluvia(tmp_path)
    correr(LLUVIA, m, pedir=respuesta_lluvia, dormir=lambda s: None)
    # la red crece hacia otra celda de ERA5
    red = gpd.read_file(m.real_dir / "red_vial" / "red_vial.geojson")
    nueva = gpd.GeoDataFrame({"carretera_id": ["TST-003"], "nombre": ["c"]}, crs=4326, geometry=gpd.GeoSeries.from_wkt(["LINESTRING(-87.20 14.06, -87.20 14.0645)"]))
    pd.concat([red, nueva]).pipe(gpd.GeoDataFrame, crs=4326).to_file(m.real_dir / "red_vial" / "red_vial.geojson", driver="GeoJSON")
    i = correr(LLUVIA, m)
    assert i.estado == "error" and "refrescar" in i.mensaje
    m2 = preparar_lluvia(tmp_path / "otro")
    correr(LLUVIA, m2, pedir=respuesta_lluvia, dormir=lambda s: None)
    m2.parametros = {**m2.parametros, "open_meteo_lluvia": {**m2.parametros["open_meteo_lluvia"], "anio_final": p(2001)}}
    i = correr(LLUVIA, m2)
    assert i.estado == "error" and "período" in i.mensaje


def test_lluvia_tope_de_consultas_periodo_invalido_y_respuesta_rara(tmp_path):
    m = preparar_lluvia(tmp_path, {**PARAMS_LLUVIA, "open_meteo_lluvia": {**PARAMS_LLUVIA["open_meteo_lluvia"], "max_consultas": p(1)}})
    i = correr(LLUVIA, m, pedir=lambda u: pytest.fail("no debe consultar si excede el tope"), dormir=lambda s: None)
    assert i.estado == "error" and "tope" in i.mensaje and not LLUVIA.carpeta_crudo(m).exists()
    futuro = _dt.date.today().year
    m = preparar_lluvia(tmp_path / "f", {**PARAMS_LLUVIA, "open_meteo_lluvia": {**PARAMS_LLUVIA["open_meteo_lluvia"], "anio_final": p(futuro)}})
    assert correr(LLUVIA, m, pedir=respuesta_lluvia).estado == "error"
    m = preparar_lluvia(tmp_path / "r")
    i = correr(LLUVIA, m, pedir=lambda u: b'{"error": true, "reason": "cuota"}', dormir=lambda s: None)
    assert i.estado == "error" and "serie diaria" in i.mensaje and not LLUVIA.carpeta_crudo(m).exists()


def test_lluvia_sin_red_dice_que_corra_osm_red(tmp_path):
    m = hacer_municipio(tmp_path, PARAMS_LLUVIA)
    i = correr(LLUVIA, m, pedir=respuesta_lluvia, dormir=lambda s: None)
    assert i.estado == "error" and "osm_red" in i.mensaje


# ---------- copernicus_dem ----------
from rasterio.transform import Affine

from app.adquisicion.fuentes.copernicus_dem import VENTANA, alinear, escribir_tif, leer_ventana, teselas

DEM = FUENTES["copernicus_dem"]
PARAMS_DEM = {**PARAMS_POB, "copernicus_dem": {"margen_grados": p(0.0)}}


def test_dem_nombre_de_las_teselas_y_cuantas_cubre_la_caja():
    assert [u.rsplit("/", 1)[1] for u in teselas((-87.6, 14.1, -87.4, 14.2))] == ["Copernicus_DSM_COG_10_N14_00_W088_00_DEM.tif"]
    dos = teselas((-87.6, 13.9, -87.4, 14.2))                                   # cruza el paralelo 14: dos teselas
    assert [u.split("/")[3] for u in dos] == ["Copernicus_DSM_COG_10_N13_00_W088_00_DEM", "Copernicus_DSM_COG_10_N14_00_W088_00_DEM"]
    assert len(teselas((-88.5, 14.1, -87.5, 14.2))) == 2                          # cruza el meridiano -88
    assert "Copernicus_DSM_COG_10_S01_00_E002_00_DEM.tif" in teselas((2.2, -0.9, 2.4, -0.1))[0]          # hemisferio sur y este


def test_dem_alinear_ajusta_la_caja_hacia_afuera_a_la_rejilla_de_la_fuente():
    w, s, e, n = alinear((-87.5345, 14.0652, -87.4441, 14.1558), (-88.0, 15.0), (1 / 3600, 1 / 3600))
    assert w <= -87.5345 and s <= 14.0652 and e >= -87.4441 and n >= 14.1558            # nunca recorta
    for v in (w + 88.0, 15.0 - n, e + 88.0, 15.0 - s):
        assert abs(v * 3600 - round(v * 3600)) < 1e-6                                # y cae exactamente en un borde de píxel


def hacer_teselas(carpeta):
    """Dos teselas de 1° adyacentes (norte y sur del paralelo 14) a 0.01°; el valor de cada píxel codifica su posición absoluta, así se ve si la unión las pone en su sitio."""
    rutas = []
    for lat in (14, 13):
        v = np.fromfunction(lambda f, c: (lat + 1 - 0.005 - f * 0.01) * 1000 + c * 0.01, (100, 100)).astype("float32")      # valor = latitud del centro del píxel *1000 + col/100
        ruta = carpeta / f"t{lat}.tif"
        with rasterio.open(ruta, "w", driver="GTiff", height=100, width=100, count=1, dtype="float32", crs="EPSG:4326", transform=from_origin(-88, lat + 1, 0.01, 0.01), nodata=-32767) as dst:
            dst.write(v, 1)
        rutas.append(str(ruta))
    return rutas


def test_dem_une_dos_teselas_sin_correrlas_ni_dejar_huecos(tmp_path):
    n14, s13 = hacer_teselas(tmp_path)
    d = leer_ventana([s13, n14], (-87.6, 13.9, -87.4, 14.2))
    assert d["datos"].shape == (30, 20) and not (d["datos"] == d["nodata"]).any()
    t = d["transform"]
    for fila in (0, 14, 15, 29):                                                  # incluye las dos filas a cada lado del paralelo 14
        lat_centro = t.f + (fila + 0.5) * t.e
        col_en_tesela = round((t.c + 88.0) / 0.01)                                # la ventana empieza en la columna 40 de la tesela (lon -87.6)
        assert d["datos"][fila, 0] == pytest.approx(lat_centro * 1000 + col_en_tesela * 0.01, abs=0.01)


def test_dem_flujo_valida_escribe_alineado_y_repetir_es_identico(tmp_path):
    n14, s13 = hacer_teselas(tmp_path)
    m = hacer_municipio(tmp_path, PARAMS_DEM)
    triangulo_en(m.compartida_dir / "limites_admin_hn")                            # municipio = triángulo (-88,14) (-87,14) (-88,15)
    pedidas = []

    def pedir(urls, caja):
        pedidas.append((urls, caja))
        return leer_ventana([n14], caja)

    i = correr(DEM, m, pedir=pedir, dormir=lambda s: None)
    assert i.estado == "escrito" and len(pedidas[0][0]) == 1 and pedidas[0][1] == pytest.approx((-88, 14, -87, 15))
    with rasterio.open(DEM.carpeta_destino(m) / "dem.tif") as src:
        assert src.crs.to_string() == "EPSG:4326" and src.shape == (100, 100)
    f = json.loads((DEM.carpeta_destino(m) / "FUENTE.json").read_text(encoding="utf-8"))
    assert validar_fuente(f) == [] and f["publicable"] is False and "SUPERFICIE" in f["notas"] and "sin remuestrear" in f["notas"]
    assert correr(DEM, m).diferencias == []


def test_dem_compara_con_uno_anterior_extension_y_rejilla_corrida(tmp_path):
    n14, _ = hacer_teselas(tmp_path)
    m = hacer_municipio(tmp_path, PARAMS_DEM)
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    correr(DEM, m, pedir=lambda u, c: leer_ventana([n14], c), dormir=lambda s: None)
    nuevo = DEM.normalizar(m, DEM.carpeta_crudo(m))
    d = nuevo.datos
    # uno anterior: un corte más chico, con los mismos datos y la misma rejilla
    sub = {**d, "datos": d["datos"][20:60, 10:50], "transform": d["transform"] @ Affine.translation(10, 20)}
    viejo = tmp_path / "viejo.tif"
    escribir_tif(viejo, sub)
    dif = DEM.comparar_con(viejo, nuevo)
    assert dif == ["extensión: lo actual tiene 40×40 px y lo nuevo 100×100 px"]            # solo cambió lo que cubre; en lo común es idéntico
    # el mismo corte pero con la georreferencia corrida medio píxel: se detecta
    corrido = {**sub, "transform": sub["transform"] @ Affine.translation(0.5, 0)}
    escribir_tif(viejo, corrido)
    assert any("idéntico" in x for x in DEM.comparar_con(viejo, nuevo))
    assert DEM.comparar_con(tmp_path / "no_existe.tif", nuevo) is None


def test_dem_si_no_cubre_el_municipio_o_falta_una_tesela_no_escribe_nada(tmp_path):
    n14, _ = hacer_teselas(tmp_path)
    m = hacer_municipio(tmp_path, PARAMS_DEM)
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    # la ventana pedida cubre solo una esquina del municipio: el punto central no tiene elevación → no se escribe
    i = correr(DEM, m, pedir=lambda u, c: leer_ventana([n14], (-88, 14.9, -87.9, 15)), dormir=lambda s: None)
    assert i.estado == "error" and "no cubre" in " ".join(i.errores) and not DEM.carpeta_destino(m).exists()
    m2 = hacer_municipio(tmp_path / "otro", PARAMS_DEM)
    triangulo_en(m2.compartida_dir / "limites_admin_hn")
    intentos = []

    def cae(urls, caja):
        intentos.append(1)
        raise OSError("tesela inexistente")

    pausas = []
    i = correr(DEM, m2, pedir=cae, dormir=pausas.append)
    assert i.estado == "error" and "no se rellena" in i.mensaje and len(intentos) == 3 and pausas == [30, 30] and not DEM.carpeta_crudo(m2).exists()


# ---------- overture_places ----------
import sys

from app.adquisicion.fuentes.overture_places import CRUDO as CRUDO_OV, leer_places_s3

OV = FUENTES["overture_places"]
EXCLUIDAS = ["geographic_entities", "historic_site", "river", "water_utility_provider", "mountain"]
PARAMS_OV = {**PARAMS_POB, "overture_places": {"release": p("2026-11-18.0"), "categorias_excluidas": p(EXCLUIDAS)}}


def lugar(nombre, lon, lat, cat, conf=0.6, names_como_texto=True):
    names = {"primary": nombre} if nombre else None
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {"id": f"ov-{nombre}-{lon}", "confidence": conf, "names": json.dumps(names) if names_como_texto and names else names, "basic_category": cat, "sources": "[]"}}


def preparar_overture(tmp_path, feats, release="2026-11-18.0"):
    m = hacer_municipio(tmp_path, PARAMS_OV)
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    c = OV.carpeta_crudo(m)
    c.mkdir(parents=True)
    (c / CRUDO_OV).write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")
    (c / "descarga.json").write_text(json.dumps({"fecha": "2026-12-01", "origen": "prueba", "release": release}), encoding="utf-8")
    return m


MUNDO_OV = [lugar("Farmacia A", -87.8, 14.2, "pharmacy_and_drug_store", 0.656),
            lugar("Cerro X", -87.8, 14.25, "geographic_entities"), lugar("Río Y", -87.7, 14.1, "water_utility_provider"), lugar("Sitio Z", -87.75, 14.15, "historic_site"),
            lugar("Taller B", -87.9, 14.3, "hardware_home_and_garden_store", 0.1234, names_como_texto=False),                    # names ya como objeto
            lugar("Sin categoría", -87.85, 14.4, None),
            lugar(None, -87.82, 14.45, "bar"),                                                                                   # sin nombre
            lugar("En la caja pero fuera", -87.2, 14.9, "bar"), lugar("Otro municipio", -86.5, 14.5, "bar")]


def test_overture_recorta_por_poligono_omite_categorias_y_redondea(tmp_path):
    m = preparar_overture(tmp_path, MUNDO_OV)
    r = OV.normalizar(m, OV.carpeta_crudo(m))
    d = r.datos.set_index("nombre")
    assert list(d.index) == ["Farmacia A", "Taller B", "Sin categoría"]                      # conserva el orden; sin cerro, río, sitio histórico, sin nombre ni los de fuera
    assert d.loc["Farmacia A", "confianza"] == 0.66 and d.loc["Taller B", "confianza"] == 0.12 and d.loc["Taller B", "categoria"] == "hardware_home_and_garden_store"
    assert d.loc["Sin categoría", "categoria"] == ""                                          # sin categoría: vacío, no se inventa
    assert r.resumen["en_la_caja"] == 9 and r.resumen["dentro_del_municipio"] == 7 and r.resumen["omitidos_por_categoria"] == 3 and r.resumen["lugares"] == 3
    assert any("sin nombre" in a for a in r.avisos) and OV.validar(m, r) == []


def test_overture_las_categorias_excluidas_las_decide_el_yaml(tmp_path):
    m = preparar_overture(tmp_path, MUNDO_OV)
    m.parametros = {**m.parametros, "overture_places": {**m.parametros["overture_places"], "categorias_excluidas": p([])}}
    assert len(OV.normalizar(m, OV.carpeta_crudo(m)).datos) == 7 - 1                          # nada se omite por categoría (solo el que no tiene nombre)


def test_overture_el_release_pedido_debe_ser_el_del_crudo(tmp_path):
    m = preparar_overture(tmp_path, MUNDO_OV, release="2026-10-01.0")
    i = correr(OV, m)
    assert i.estado == "error" and "release" in i.mensaje and "refrescar" in i.mensaje


def test_overture_flujo_fuente_sin_verificar_y_no_redistribuible(tmp_path):
    m = preparar_overture(tmp_path, MUNDO_OV)
    i = correr(OV, m)
    assert i.estado == "escrito"
    f = json.loads((OV.carpeta_destino(m) / "FUENTE.json").read_text(encoding="utf-8"))
    assert validar_fuente(f) == [] and f["publicable"] is False and f["redistribucion"] == "no" and "uso" not in f          # no se afirma un uso que no se verificó
    assert "SIN VERIFICAR" in f["notas"] and "supuesto reconstruido" in f["notas"] and "VERIFICAR" in f["licencia"]
    assert correr(OV, m).diferencias == []


def test_overture_descarga_simulada_usa_release_y_la_caja_del_municipio(tmp_path):
    m = hacer_municipio(tmp_path, PARAMS_OV)
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    llamadas = []
    i = correr(OV, m, pedir=lambda release, caja: (llamadas.append((release, caja)), MUNDO_OV)[1], dormir=lambda s: None)
    assert i.estado == "escrito" and llamadas == [("2026-11-18.0", pytest.approx((-88, 14, -87, 15)))]
    assert json.loads((OV.carpeta_crudo(m) / "descarga.json").read_text(encoding="utf-8"))["elementos"] == 9


def test_overture_sin_pyarrow_dice_que_hacer_y_no_escribe_nada(tmp_path, monkeypatch):
    for modulo in ("pyarrow", "pyarrow.compute", "pyarrow.dataset", "pyarrow.fs"):
        monkeypatch.setitem(sys.modules, modulo, None)                                      # simula que no está instalado
    with pytest.raises(ErrorAdquisicion, match="pyarrow"):
        leer_places_s3("2026-11-18.0", (-88, 14, -87, 15))
    m = hacer_municipio(tmp_path, PARAMS_OV)
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    i = correr(OV, m)
    assert i.estado == "error" and "pyarrow" in i.mensaje and not OV.carpeta_crudo(m).exists()


# ---------- gem15_dem ----------
from app.adquisicion.fuentes.gem15_dem import leer_celdas, urls_de

GEM = FUENTES["gem15_dem"]
PARAMS_GEM = {**PARAMS_POB, "gem15_dem": {"celdas": p(["aa01a01", "aa01a02"]), "margen_grados": p(0.0), "cobertura_minima_pct": p(95)}}


def hacer_celdas(carpeta, desfase_x=0.0):
    """Dos celdas UTM 16N de 1 km por píxel que se solapan 10 filas (A al norte, B al sur). Valor base = (x + y)/1000 en el centro del píxel; A suma 2, B suma 0,
    así en el solape el promedio es base + 1. A tiene un hueco dentro del solape (lo rellena B) y B un hueco fuera del solape (nadie lo rellena)."""
    rutas = []
    for nombre, norte, filas, suma in (("a", 1_670_000, 70, 2.0), ("b", 1_610_000, 80, 0.0)):
        f, c = np.mgrid[0:filas, 0:130]
        x, y = 380_000 + (c + 0.5) * 1000, norte - (f + 0.5) * 1000
        z = ((x + y) / 1000 + suma).astype("float32")
        z[62:64, 40:42] = np.nan if nombre == "a" else z[62:64, 40:42]      # hueco de A dentro del solape
        if nombre == "b":
            z[50:52, 40:42] = np.nan                                         # hueco de B fuera del solape
        ruta = carpeta / f"celda_{nombre}.tif"
        with rasterio.open(ruta, "w", driver="GTiff", height=filas, width=130, count=1, dtype="float32", crs="EPSG:32616", transform=from_origin(380_000 + (desfase_x if nombre == "b" else 0), norte, 1000, 1000),
                           nodata=float("nan")) as dst:
            dst.write(z, 1)
        rutas.append(str(ruta))
    return rutas


def valor_en(d, x, y):
    col, fil = ~d["transform"] @ (x, y)
    return float(d["datos"][int(fil), int(col)])


def test_gem15_las_celdas_se_declaran_con_la_forma_de_la_fuente():
    assert urls_de(["wm88s14"]) == ["https://storage.googleapis.com/climate-and-sustainability/gem-15_v1.1.0/p10_m90/wm88s14/dtm/zall/mosaic.tif"]
    for malo in (["../x"], ["WM88S14"], ["wm88s14/dsm"], [3], "wm88s14", []):
        with pytest.raises(ErrorAdquisicion):
            urls_de(malo)


def test_gem15_une_celdas_promedia_el_solape_rellena_huecos_y_no_remuestrea(tmp_path):
    a, b = hacer_celdas(tmp_path)
    d = leer_celdas([a, b], (-88.0, 14.0, -87.0, 15.0))
    t = d["transform"]
    assert str(d["crs"]) == "EPSG:32616" and t.a == 1000 and -t.e == 1000                       # la rejilla es la de la fuente
    assert (t.c - 380_000) % 1000 == 0 and (1_670_000 - t.f) % 1000 == 0
    assert valor_en(d, 450_500, 1_650_500) == pytest.approx((450_500 + 1_650_500) / 1000 + 2)       # solo A
    assert valor_en(d, 450_500, 1_550_500) == pytest.approx((450_500 + 1_550_500) / 1000)           # solo B
    assert valor_en(d, 450_500, 1_605_500) == pytest.approx((450_500 + 1_605_500) / 1000 + 1)       # solape: promedio
    assert valor_en(d, 420_500, 1_607_500) == pytest.approx((420_500 + 1_607_500) / 1000)           # hueco de A dentro del solape: lo da B
    assert np.isnan(valor_en(d, 420_500, 1_559_500))                                                  # hueco de B sin otra celda: queda sin dato


def test_gem15_si_las_celdas_no_caen_en_la_misma_rejilla_se_detiene(tmp_path):
    a, b = hacer_celdas(tmp_path, desfase_x=500.0)                                                    # medio píxel corrido
    with pytest.raises(ErrorAdquisicion, match="rejilla"):
        leer_celdas([a, b], (-88.0, 14.0, -87.0, 15.0))


def test_gem15_flujo_escribe_aparte_del_dem_de_la_app_y_repetir_es_identico(tmp_path):
    a, b = hacer_celdas(tmp_path)
    m = hacer_municipio(tmp_path, PARAMS_GEM)
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    pedidas = []

    def pedir(urls, caja):
        pedidas.append((urls, caja))
        return leer_celdas([a, b], caja)

    i = correr(GEM, m, pedir=pedir, dormir=lambda s: None)
    assert i.estado == "escrito" and len(pedidas[0][0]) == 2 and pedidas[0][1] == pytest.approx((-88, 14, -87, 15))
    assert GEM.carpeta_destino(m) == m.real_dir / "dem_gem15" != FUENTES["copernicus_dem"].carpeta_destino(m)      # la app solo lee real/dem: el cambio de DEM es una decisión aparte
    with rasterio.open(GEM.carpeta_destino(m) / "dem_dtm.tif") as src:
        assert src.crs.to_string() == "EPSG:32616" and src.res == (1000, 1000)
    f = json.loads((GEM.carpeta_destino(m) / "FUENTE.json").read_text(encoding="utf-8"))
    assert validar_fuente(f) == [] and f["publicable"] is False and f["atribucion"] == "This dataset is produced by Google"
    assert "EXPERIMENTAL" in f["notas"] and "TERRENO" in f["notas"] and "VERIFICAR" in f["licencia"] and "VERIFICAR" in f["notas"]
    assert 95 < i.resumen["cobertura_municipio_pct"] < 100                                             # el hueco de B es el único sin dato
    assert correr(GEM, m).diferencias == []


def test_gem15_si_las_celdas_no_cubren_el_municipio_no_escribe_nada(tmp_path):
    a, _ = hacer_celdas(tmp_path)
    m = hacer_municipio(tmp_path, PARAMS_GEM)
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    i = correr(GEM, m, pedir=lambda u, c: leer_celdas([a], c), dormir=lambda s: None)                  # falta la celda del sur
    assert i.estado == "error" and any("falta una celda" in e for e in i.errores)
    assert not (GEM.carpeta_destino(m) / "dem_dtm.tif").exists() and not (GEM.carpeta_destino(m) / "FUENTE.json").exists()


def test_gem15_sin_el_parametro_de_celdas_dice_donde_ponerlo(tmp_path):
    m = hacer_municipio(tmp_path, {**PARAMS_POB, "gem15_dem": {"margen_grados": p(0.0), "cobertura_minima_pct": p(95)}})
    triangulo_en(m.compartida_dir / "limites_admin_hn")
    i = correr(GEM, m, pedir=lambda u, c: pytest.fail("no debe pedir nada"), dormir=lambda s: None)
    assert i.estado == "error" and "celdas" in i.mensaje and "municipio.yaml" in i.mensaje


# ---------- ee_cobertura (Earth Engine; la consulta se sustituye: ninguna prueba toca la red) ----------
from app.adquisicion.fuentes.ee_cobertura import COLUMNAS as COLUMNAS_EE, capas as capas_ee, consultar_ee, porcentajes_cobertura, porcentajes_perdida

EE = FUENTES["ee_cobertura"]
PARAMS_EE = {**PARAMS_LLUVIA, "ee_cobertura": {"buffer_via_m": p(250), "simplificar_m": p(10), "umbral_copa_pct": p(30), "perdida_desde_anio": p(2001), "vias_por_consulta": p(10), "vias_primera_corrida": p(1)}}
RESP_EE = {"TST-001": {"cobertura": {"10": 50.0, "30": 40.0, "40": 5.0, "95": 5.0}, "perdida": {"arbol": 60.0, "perdida": 12.0, "n": 100.0}},
           "TST-002": {"cobertura": {"10": 80.0, "30": 20.0}, "perdida": {"arbol": 80.0, "perdida": 4.0, "n": 100.0}}}


def ee_falso(llamadas, respuestas=RESP_EE):
    def pedir(lote, params):
        llamadas.append({"vias": list(lote), "umbral": params["umbral_copa_pct"]})
        return {v: respuestas[v] for v in lote if v in respuestas}
    return pedir


def test_ee_porcentajes_con_numeros_a_mano():
    clases = capas_ee()["worldcover_v200"]["clases"]
    r = porcentajes_cobertura({"10": 50.0, "30": 40.0, "40": 5.0, "95": 5.0}, clases)
    assert (r["bosque_pct"], r["pastizal_pct"], r["cultivo_pct"], r["otras_clases_pct"], r["matorral_pct"]) == (50.0, 40.0, 5.0, 5.0, 0.0)      # 95 = manglar → «otras»
    assert round(sum(r.values()), 1) == 100.0
    assert porcentajes_cobertura({}, clases) == {}                                                       # sin píxeles no hay porcentajes (no se inventa un 0)
    with pytest.raises(ErrorAdquisicion, match="clase 77"):                                              # una clase que la leyenda no conoce no se adivina
        porcentajes_cobertura({"77": 1.0}, clases)
    assert porcentajes_perdida({"arbol": 60.0, "perdida": 12.0, "n": 100.0}) == {"copa_2000_pct": 60.0, "perdida_bosque_pct": 12.0}
    assert porcentajes_perdida({"arbol": 0, "perdida": 0, "n": 0}) == {} and porcentajes_perdida({}) == {}


def test_ee_la_leyenda_de_config_tiene_las_11_clases_de_worldcover_y_las_columnas_coinciden_con_el_catalogo():
    assert sorted(capas_ee()["worldcover_v200"]["clases"]) == [10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100]
    cat = next(d for d in __import__("yaml").safe_load((settings.catalog_dir / "datasets.yaml").read_text(encoding="utf-8"))["internos"] if d["id"] == "cobertura_via")
    assert list(cat["interno"]["columnas"]) == COLUMNAS_EE                                               # la salida y el catálogo no se pueden desfasar


def test_ee_la_primera_corrida_se_limita_y_mide_y_la_segunda_completa_solo_lo_que_falta(tmp_path):
    m = preparar_lluvia(tmp_path, PARAMS_EE)
    llamadas = []
    i = correr(EE, m, pedir=ee_falso(llamadas), dormir=lambda s: None)
    assert i.estado == "error" and "Faltan 1 de 2 vías" in i.mensaje and [c["vias"] for c in llamadas] == [["TST-001"]]       # solo la primera vía: corrida de medición
    assert not (EE.carpeta_destino(m) / "cobertura_via.csv").exists()                                    # no escribe nada con el dato a medias
    ppto = json.loads((m.compartida_dir / "presupuesto_ee.json").read_text(encoding="utf-8"))["medidas"]
    assert len(ppto) == 1 and ppto[0]["capa"] == "ee_cobertura" and ppto[0]["vias"] == 1 and ppto[0]["eecu_h"] is None and ppto[0]["metodo"] == "interactivo"     # tiempo anotado, EECU no inventado
    i = correr(EE, m, pedir=ee_falso(llamadas), dormir=lambda s: None)
    assert i.estado == "escrito" and [c["vias"] for c in llamadas] == [["TST-001"], ["TST-002"]]         # la segunda corrida pide SOLO la vía que faltaba
    df = pd.read_csv(EE.carpeta_destino(m) / "cobertura_via.csv").set_index("tramo_id")
    assert list(df.columns) == COLUMNAS_EE[1:] and len(df) == 4                                          # 3 tramos de TST-001 y 1 de TST-002
    a, b = df[df["entorno_id"] == "TST-001"], df[df["entorno_id"] == "TST-002"]
    assert len(a) == 3 and a["bosque_pct"].eq(50.0).all() and a["otras_clases_pct"].eq(5.0).all() and a["perdida_bosque_pct"].eq(12.0).all() and a["copa_2000_pct"].eq(60.0).all()   # los tramos heredan el valor de su vía
    assert len(b) == 1 and b["bosque_pct"].eq(80.0).all() and b["perdida_bosque_pct"].eq(4.0).all()
    f = json.loads((EE.carpeta_destino(m) / "FUENTE.json").read_text(encoding="utf-8"))
    assert validar_fuente(f) == [] and f["publicable"] is False and f["uso"] == "no_comercial" and f["computo"]["eecu_h"] is None and "VERIFICAR" in f["atribucion"]
    assert "no dice la causa" in f["notas"] and "(estado: supuesto)" in f["notas"] and f["entorno"] == {"buffer_via_m": 250, "estado": "supuesto"}
    i = correr(EE, m, pedir=ee_falso(llamadas), dormir=lambda s: None)                                   # idempotente: con el crudo completo no consulta nada y da lo mismo
    assert i.estado == "escrito" and i.diferencias == [] and len(llamadas) == 2


def test_ee_si_cambia_un_criterio_el_crudo_se_descarta_y_se_vuelve_a_consultar(tmp_path):
    m = preparar_lluvia(tmp_path, PARAMS_EE)
    llamadas = []
    correr(EE, m, pedir=ee_falso(llamadas), dormir=lambda s: None)
    correr(EE, m, pedir=ee_falso(llamadas), dormir=lambda s: None)
    assert EE.hay_crudo(m)
    m.parametros = {**m.parametros, "ee_cobertura": {**m.parametros["ee_cobertura"], "umbral_copa_pct": p(50)}}
    assert not EE.hay_crudo(m)                                                                           # otro umbral = otra pregunta: el crudo anterior no vale
    correr(EE, m, pedir=ee_falso(llamadas), dormir=lambda s: None)
    assert sorted(v for c in llamadas[2:] for v in c["vias"]) == ["TST-001", "TST-002"] and all(c["umbral"] == 50 for c in llamadas[2:])   # se pidieron las dos con el umbral nuevo


def test_ee_un_parametro_que_falta_o_es_absurdo_dice_cual_y_no_se_rellena(tmp_path):
    sin = {k: v for k, v in PARAMS_EE["ee_cobertura"].items() if k != "buffer_via_m"}
    i = correr(EE, preparar_lluvia(tmp_path / "a", {**PARAMS_EE, "ee_cobertura": sin}), pedir=ee_falso([]), dormir=lambda s: None)
    assert i.estado == "error" and "buffer_via_m" in i.mensaje
    for malo, texto in (({"buffer_via_m": p(0)}, "buffer_via_m"), ({"umbral_copa_pct": p(130)}, "umbral_copa_pct"), ({"perdida_desde_anio": p(1999)}, "perdida_desde_anio"),
                        ({"vias_por_consulta": p(0)}, "vias_por_consulta")):
        i = correr(EE, preparar_lluvia(tmp_path / texto, {**PARAMS_EE, "ee_cobertura": {**PARAMS_EE["ee_cobertura"], **malo}}), pedir=ee_falso([]), dormir=lambda s: None)
        assert i.estado == "error" and texto in i.mensaje


def test_ee_una_respuesta_incompleta_o_sin_pixeles_o_imposible_no_escribe_nada(tmp_path):
    m = preparar_lluvia(tmp_path / "a", PARAMS_EE)
    i = correr(EE, m, pedir=ee_falso([], {}), dormir=lambda s: None)                                      # Earth Engine no devuelve ninguna vía
    assert i.estado == "error" and "no devolvió" in i.mensaje and not (EE.carpeta_crudo(m) / "vias.json").exists()      # ni un crudo a medias
    m = preparar_lluvia(tmp_path / "b", {**PARAMS_EE, "ee_cobertura": {**PARAMS_EE["ee_cobertura"], "vias_primera_corrida": p(5)}})
    vacia = {**RESP_EE, "TST-002": {"cobertura": {}, "perdida": {}}}                                     # una vía sin ningún píxel con dato
    i = correr(EE, m, pedir=ee_falso([], vacia), dormir=lambda s: None)
    assert i.estado == "error" and "sin ningún píxel" in i.mensaje and not (EE.carpeta_destino(m) / "cobertura_via.csv").exists()
    m = preparar_lluvia(tmp_path / "c", {**PARAMS_EE, "ee_cobertura": {**PARAMS_EE["ee_cobertura"], "vias_primera_corrida": p(5)}})
    imposible = {**RESP_EE, "TST-001": {**RESP_EE["TST-001"], "perdida": {"arbol": 5.0, "perdida": 12.0, "n": 100.0}}}   # más pérdida que copa
    i = correr(EE, m, pedir=ee_falso([], imposible), dormir=lambda s: None)
    assert i.estado == "error" and any("más pérdida de copa que copa" in e for e in i.errores) and not (EE.carpeta_destino(m) / "cobertura_via.csv").exists()


def test_ee_el_entorno_se_arma_en_metros_alrededor_de_cada_via(tmp_path):
    from shapely.geometry import shape

    from app.adquisicion.fuentes.ee_cobertura import entornos, parametros

    m = preparar_lluvia(tmp_path, PARAMS_EE)
    g = entornos(m, parametros(m))
    assert sorted(g) == ["TST-001", "TST-002"] and all(v["type"] == "Polygon" for v in g.values())
    area = gpd.GeoDataFrame(geometry=[shape(g["TST-001"])], crs=4326).to_crs(m.crs_metrico).geometry.iloc[0]
    minx, miny, maxx, maxy = area.bounds
    assert 480 < maxx - minx < 520 and 1.2e3 + 480 < maxy - miny < 1.2e3 + 540                           # 2 × 250 m de ancho; el largo (≈1,2 km) más 250 m en cada punta


def test_ee_sin_proyecto_o_sin_la_libreria_dice_que_hacer_y_no_intenta_nada(monkeypatch):
    monkeypatch.setattr(settings, "ee_proyecto", "")
    with pytest.raises(ErrorAdquisicion, match="EE_PROYECTO"):
        consultar_ee({"TST-001": {"type": "Polygon", "coordinates": []}}, {"umbral_copa_pct": 30, "perdida_desde_anio": 2001})
