"""Clasificación legal de la red (Tomo 3 / Decreto 173) y ruta de trámite ambiental (Tomo 8)."""
import pandas as pd
import pytest

from app.network import clasificacion as C


@pytest.fixture
def ccfg(cfg):
    return cfg["clasificacion_vial"]


@pytest.mark.parametrize("tpda,esperado", [
    (0, "penetracion"), (45, "penetracion"), (149.9, "penetracion"),
    (150, "vecinal"), (999, "vecinal"),                 # convención: inferior incluido, superior excluido
    (1000, "secundaria"), (4999, "secundaria"),
    (5000, "principal"), (14999, "principal"),
    (15000, "especial"), (80000, "especial"),
])
def test_categoria_por_tpda(ccfg, tpda, esperado):
    assert C.categoria_por_tpda(tpda, ccfg) == esperado


def test_tpda_ausente_o_invalido(ccfg):
    assert C.categoria_por_tpda(None, ccfg) is None
    assert C.categoria_por_tpda(float("nan"), ccfg) is None
    assert C.categoria_por_tpda(-5, ccfg) is None


@pytest.mark.parametrize("texto,esperado", [("Vecinal", "vecinal"), ("PENETRACIÓN", "penetracion"), ("Troncal", "principal"),
                                            (" secundarias ", "secundaria"), ("otra cosa", None), (None, None), (float("nan"), None)])
def test_alias_sin_tildes_ni_mayusculas(ccfg, texto, esperado):
    assert C.categoria_declarada(texto, ccfg) == esperado


def test_evaluar_detecta_inconsistencia_y_avisa_una_vez_por_carretera(ccfg):
    t = pd.DataFrame({"carretera_id": ["A", "A", "B", "C", "D"],
                      "clasificacion": ["vecinal", "vecinal", "secundaria", "inventada", None],
                      "tpda": [70, 70, 1250, 300, 3000]}, index=["A-1", "A-2", "B-1", "C-1", "D-1"])
    out, avisos = C.evaluar(t, ccfg)
    assert list(out.categoria_vial_coincide.map(lambda v: None if pd.isna(v) else v)) == [False, False, True, None, None]
    assert out.at["A-1", "categoria_vial"] == "vecinal"            # se respeta la declarada...
    assert out.at["A-1", "categoria_vial_tpda"] == "penetracion"   # ...y se muestra la que sugiere el TPDA
    assert out.at["C-1", "categoria_vial"] == "vecinal"            # no reconocida: se usa la derivada del TPDA
    assert out.at["D-1", "categoria_vial"] == "secundaria"         # sin declarar: derivada
    assert sum(a.startswith("A:") for a in avisos) == 1            # una vez por carretera, no por tramo
    assert any(a.startswith("C:") and "no reconocida" in a for a in avisos)
    assert not any(a.startswith(("B:", "D:")) for a in avisos)


def test_maqueta_es_consistente(resultado):
    assert resultado.tramos.categoria_vial_coincide.dropna().all()
    assert not any("TPDA" in a for a in resultado.avisos)
    assert set(resultado.tramos.categoria_vial) == {"secundaria", "vecinal", "penetracion"}


def test_ruta_ambiental_segun_tipo_de_obra(resultado):
    t = resultado.tramos.set_index("tramo_id")
    rutas = {tid: (resultado.detalle[tid]["ambiental"]["tramite"] or {}).get("ruta") for tid in t.index}
    for tid, ruta in rutas.items():
        esperado = {"mantenimiento": "mantenimiento", "rehabilitacion": "construccion_rehabilitacion",
                    "mejoramiento": "construccion_rehabilitacion"}.get(t.at[tid, "tipo_obra"])
        assert ruta == esperado, tid
    assert {"mantenimiento", "construccion_rehabilitacion"} <= set(rutas.values())


def test_tramite_no_se_presenta_como_categoria_legal(resultado):
    textos = {d["ambiental"]["tramite"]["texto"] for d in resultado.detalle.values() if d["ambiental"]["tramite"]}
    assert any("determina el diagnóstico" in x for x in textos)
    assert any("CONFIRMAR" in x for x in textos)
