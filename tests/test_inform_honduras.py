"""Importador de la Matriz INFORM Honduras: se prueba con un Excel SINTÉTICO que imita la estructura real."""
import importlib.util
import math
from pathlib import Path

import openpyxl
import pandas as pd
import pytest

from app.data import normalize
from app.data.backends import esquemas

_spec = importlib.util.spec_from_file_location("importar_inform", Path(__file__).resolve().parent.parent / "scripts" / "importar_inform_honduras.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


@pytest.fixture
def matriz(tmp_path):
    wb = openpyxl.Workbook()
    wb.active.title = "INICIO"
    ws = wb.create_sheet("INFORM CC 2026")
    ws.append(["DEPARTAMENTO", "MUNICIPIO", "COD", "Inundaciones", "H-ACTUAL ", "V", "C", "INFORM CC RISK INDEX", "INFORM CC RISK INDEX/50/O",
               "INFORM CC RISK INDEX/50/P", "INFORM CC RISK INDEX/90/O", "INFORM CC RISK INDEX/90/P", "Rango"])
    ws.append(["", "", "", "(0-10)"] + ["(0-10)"] * 8 + ["(1-298)"])
    ws.append(["Depto A", "Municipio A", 101.0, 10, 5.8, 3.0, 4.0, 5.0, 4.8, 5.2, 4.6, 5.4, 2])
    ws.append(["Depto A", "Municipio B", 102.0, 10, 6.5, 6.0, 5.0, 6.2, 6.0, 6.4, 5.9, 6.6, 1])
    ws.append(["Depto B", "Municipio C", 1202.0, 10, 7.0, "x", 5.0, 3.1, 3.0, 3.2, 3.0, 3.3, 3])
    dat = wb.create_sheet("Datos de Indicador")
    dat.append([None, None, "INDICADOR", "Pobreza NBI", "Tasa de Alfabetismo", "Población", "Población", "Mortalidad en menores de 5 años"])
    dat.append([None, None, None, 1.0, 2.0, 3.0, 4.0, 5.0])
    dat.append([None, None, "AÑO", 2013.0, 2013.0, 2013.0, 2020.0, "1995-2021"])
    dat.append(["DEPARTAMENTO", "MUNICIPIO", "COD", "%", "%", "Número", "Número", "Tasa"])
    dat.append(["Depto A", "Municipio A", 101.0, 25.5, 90.0, 100000.0, 120000.0, 20.0])
    dat.append(["Depto A", "Municipio B", 102.0, 40.0, "x", 10000.0, 11000.0, "No dato"])
    dat.append(["Depto B", "Municipio C", 1202.0, "x", 80.0, 5000.0, 5200.0, 30.0])
    meta = wb.create_sheet("HND Indicador Metadata ")
    meta.append([])
    meta.append([None, "Modelo", "Dimensión", "Categoría", "Componente", "Nombre de Indicador", "Nombre Largo", "Descripción", "Relevancia",
                 "Validación", "Institución Fuente", "URL"])
    meta.append([1.0, "HN-INFORM", "Vulnerabilidad", "Socioeconómica", "Pobreza", "Pobreza NBI", "x", "x", "x", "x", "INE – EPHPM julio 2025", "http://ine"])
    meta.append([2.0, "HN-INFORM", "Vulnerabilidad", "Socioeconómica", "Educación", "Tasa de Alfabetismo ", "x", "x", "x", "x", "INE – EPHPM 2023", "http://ine2"])
    ruta = tmp_path / "matriz.xlsx"
    wb.save(ruta)
    return ruta


def test_anio_de_referencia():
    assert M._anio(2013.0) == 2013 and M._anio("2013") == 2013 and M._anio(None) is None
    assert M._anio("1995-2021") == 2021                      # rango: el último
    assert M._anio("2012                   (40 años)") == 2012  # texto con paréntesis: el primero
    assert M._anio("sin año") is None


def test_valores_sin_dato():
    raros = []
    assert math.isnan(M._num("x")) and math.isnan(M._num(None)) and math.isnan(M._num(""))
    assert M._num("12,5") == 12.5 and M._num(3) == 3.0
    assert math.isnan(M._num("No dato", raros)) and raros == ["No dato"]


def test_importa_municipios_y_codigos_de_4_digitos(matriz):
    d = M.importar(matriz)
    assert list(d["resultados"].codigo) == ["0101", "0102", "1202"]
    assert list(d["crudos"].codigo) == ["0101", "0102", "1202"]
    r = d["resultados"].set_index("codigo")
    assert r.at["0101", "riesgo_actual"] == 5.0 and r.at["0102", "rango"] == 1       # rango 1 = el más riesgoso
    assert math.isnan(r.at["1202", "vulnerabilidad"])                               # «x» = sin dato


def test_poblacion_toma_el_anio_mas_reciente(matriz):
    d = M.importar(matriz)
    ind = d["indicadores_municipales"].set_index("codigo")
    assert ind.at["0101", "poblacion"] == 120000.0                                   # 2020, no 2013
    assert d["anios_indicadores"].set_index("campo").at["poblacion", "anio"] == 2020


def test_analfabetismo_es_100_menos_alfabetismo(matriz):
    ind = M.importar(matriz)["indicadores_municipales"].set_index("codigo")
    assert ind.at["0101", "analfabetismo_pct"] == pytest.approx(10.0)
    assert math.isnan(ind.at["0102", "analfabetismo_pct"])                           # alfabetismo «x» → sin dato, no 100


def test_advierte_si_el_anio_no_coincide_con_la_fuente(matriz):
    a = M.importar(matriz)["anios_indicadores"].set_index("campo")
    assert a.at["pobreza_nbi_pct", "anio"] == 2013 and "2025" in a.at["pobreza_nbi_pct", "nota"] and "VERIFICAR" in a.at["pobreza_nbi_pct", "nota"]
    assert "2023" in a.at["analfabetismo_pct", "nota"] and "100 − tasa de alfabetismo" in a.at["analfabetismo_pct", "nota"]


def test_avisos(matriz):
    av = " ".join(M.importar(matriz)["avisos"])
    assert "298" in av                                                                # solo hay 3 municipios
    assert "No dato" in av                                                            # texto raro que no es «x»


def test_falta_una_columna_obligatoria(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "INFORM CC 2026"
    ws.append(["DEPARTAMENTO", "MUNICIPIO", "COD", "V"])
    wb.save(tmp_path / "mala.xlsx")
    with pytest.raises(M.ErrorMatriz, match="faltan columnas"):
        M.importar(tmp_path / "mala.xlsx")


def test_falta_una_hoja(tmp_path):
    wb = openpyxl.Workbook()
    wb.active.title = "otra"
    wb.save(tmp_path / "sin_hoja.xlsx")
    with pytest.raises(M.ErrorMatriz, match="No se encontró la hoja"):
        M.importar(tmp_path / "sin_hoja.xlsx")


def test_publicar_deja_archivos_que_cumplen_el_esquema(matriz, tmp_path):
    d = M.importar(matriz)
    salida, real = tmp_path / "salida", tmp_path / "real"
    M.escribir(d, salida, publicar=True, real_dir=real)
    assert {"inform_municipal.csv", "indicadores_crudos.csv", "catalogo_indicadores.csv", "metadatos_indicadores.csv",
            "indicadores_municipales.csv", "anios_indicadores.csv"} <= {p.name for p in salida.iterdir()}
    for ds in ("inform_municipal", "indicadores_municipales", "anios_indicadores"):
        df = pd.read_csv(real / ds / f"{ds}.csv", dtype={"codigo": str})
        assert normalize.validar(df, esquemas()[ds]["interno"]) == [], ds
    assert pd.read_csv(real / "inform_municipal" / "inform_municipal.csv", dtype={"codigo": str}).codigo.tolist() == ["0101", "0102", "1202"]


def test_sin_publicar_no_toca_data_real(matriz, tmp_path):
    real = tmp_path / "real"
    M.escribir(M.importar(matriz), tmp_path / "salida", publicar=False, real_dir=real)
    assert not real.exists()


def test_linea_de_comandos(matriz, tmp_path, capsys):
    assert M.main([str(matriz), "--solo-validar"]) == 0
    assert "Municipios: 3" in capsys.readouterr().out
    assert M.main([str(tmp_path / "no_existe.xlsx")]) == 2
    assert sorted(p.name for p in tmp_path.iterdir()) == ["matriz.xlsx"]              # --solo-validar no escribió nada
