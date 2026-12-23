#!/usr/bin/env python
"""Importa la «Matriz INFORM Honduras» (Excel, 298 municipios) al formato interno del sistema.

La matriz (elaborada, según la autora, por UNICEF con las municipalidades) trae por municipio:
  - índices 0–10 de peligro y exposición, vulnerabilidad, capacidad de respuesta y riesgo (actual, ≈2050, ≈2090),
  - datos crudos por indicador, CON su año de referencia, y una hoja de metadatos con la institución fuente.

Qué escribe (por defecto en data/real/inform_hn/, que git ignora):
  inform_municipal.csv        índices INFORM por municipio (sirve para comparar con el ranking propio)
  indicadores_crudos.csv      un valor por municipio e indicador (columna = indicador + año)
  catalogo_indicadores.csv    cada columna cruda: indicador, unidad y año de referencia
  metadatos_indicadores.csv   indicador, dimensión, institución fuente y URL (hoja de metadatos)
  indicadores_municipales.csv SOLO los campos que la matriz puede llenar (población, pobreza NBI, alfabetismo)
  anios_indicadores.csv       año y fuente de cada uno de esos campos

Con --publicar copia los tres archivos que el sistema lee a data/real/<dataset>/ (pasan a REAL en la pestaña Datos).
OJO al publicar: los códigos se escriben con 4 dígitos («0101», «1202») y deben coincidir con los de tus límites
municipales reales. Sin esos límites, el mapa de vulnerabilidad no puede unirse con estos datos.

Uso:
  python scripts/importar_inform_honduras.py ~/Descargas/Matriz_INFORM_Honduras_2026.xlsx
  python scripts/importar_inform_honduras.py matriz.xlsx --solo-validar
  python scripts/importar_inform_honduras.py matriz.xlsx --publicar

Limitaciones: la matriz mezcla años (algunos indicadores son de 2002 a 2013, otros de 2025 o 2026) y no trae tiempos de
acceso ni estado de las vías. Los valores «x» o vacíos se tratan como sin dato. La procedencia y las condiciones de uso
de la matriz deben confirmarse con quien la elaboró antes de redistribuir nada.
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from app.config import settings  # noqa: E402  (la carpeta de datos puede estar fuera del repo: DATOS_DIR/MUNICIPIO)

# Columnas de la hoja «INFORM CC 2026» (se buscan por nombre, no por posición).
COLUMNAS_INFORM = {
    "riesgo_actual": "inform cc risk index",
    "riesgo_2050_optimista": "inform cc risk index/50/o",
    "riesgo_2050_pesimista": "inform cc risk index/50/p",
    "riesgo_2090_optimista": "inform cc risk index/90/o",
    "riesgo_2090_pesimista": "inform cc risk index/90/p",
    "peligro_exposicion": "h-actual",
    "vulnerabilidad": "v",
    "capacidad_respuesta": "c",
    "rango": "rango",
}
SIN_DATO = {"", "x", "nd", "n/d", "s/d", "-", "na", "n/a", "#n/a", "#div/0!", "none", "nan"}


class ErrorMatriz(ValueError):
    """La matriz no tiene la estructura esperada."""


def _norm(s) -> str:
    if s is None:
        return ""
    t = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", t).strip()


def _slug(s) -> str:
    return re.sub(r"[^a-z0-9]+", "_", _norm(s)).strip("_")


def _anio(v) -> int | None:
    """Año de referencia: «2013», 2013.0, «1995-2021» (toma el último), «2012 (40 años)» (toma el primero)."""
    if v is None:
        return None
    if isinstance(v, (int, float)) and not pd.isna(v):
        return int(v)
    anios = [int(a) for a in re.findall(r"(?:19|20)\d{2}", str(v))]
    if not anios:
        return None
    return anios[-1] if re.search(r"\d{4}\s*[-–]\s*\d{4}", str(v)) else anios[0]


def _num(v, raros: list | None = None) -> float:
    if v is None:
        return float("nan")
    if isinstance(v, bool):
        return float("nan")
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    if s.lower() in SIN_DATO:
        return float("nan")
    try:
        return float(s.replace(",", "."))
    except ValueError:
        if raros is not None and len(raros) < 20:
            raros.append(s)
        return float("nan")


def _codigo(v, ancho: int) -> str | None:
    if isinstance(v, (int, float)) and not pd.isna(v):
        return f"{int(v):0{ancho}d}"
    if isinstance(v, str) and v.strip().isdigit():
        return f"{int(v.strip()):0{ancho}d}"
    return None


def _hoja(wb, nombre: str):
    n = _norm(nombre)
    for ws in wb.worksheets:
        if _norm(ws.title) == n or _norm(ws.title).startswith(n):
            return ws
    raise ErrorMatriz(f"No se encontró la hoja «{nombre}». Hojas presentes: {[w.title for w in wb.worksheets]}")


# ------------------------------------------------------------------ lectura
def leer_resultados(wb, ancho: int, raros: list) -> pd.DataFrame:
    filas = list(_hoja(wb, "INFORM CC 2026").iter_rows(values_only=True))
    i = next((k for k, r in enumerate(filas) if len(r) > 2 and _norm(r[2]) == "cod"), None)
    if i is None:
        raise ErrorMatriz("En la hoja «INFORM CC 2026» no se encontró la fila de encabezados (columna COD).")
    enc = [_norm(c) for c in filas[i]]
    pos = {}
    faltan = []
    for interno, buscado in COLUMNAS_INFORM.items():
        if buscado in enc:
            pos[interno] = enc.index(buscado)
        else:
            faltan.append(f"{interno} («{buscado}»)")
    if faltan:
        raise ErrorMatriz("En «INFORM CC 2026» faltan columnas: " + "; ".join(faltan))
    salida = []
    for r in filas[i + 1:]:
        cod = _codigo(r[2] if len(r) > 2 else None, ancho)
        if cod is None:
            continue
        reg = {"codigo": cod, "departamento": r[0], "municipio": r[1]}
        reg.update({k: _num(r[p], raros) for k, p in pos.items()})
        salida.append(reg)
    return pd.DataFrame(salida)


def leer_crudos(wb, ancho: int, raros: list) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Hoja «Datos de Indicador»: nombre del indicador, año y unidad están en filas de encabezado propias."""
    filas = list(_hoja(wb, "Datos de Indicador").iter_rows(values_only=True))
    f_nom = next((k for k, r in enumerate(filas) if len(r) > 2 and _norm(r[2]) == "indicador"), None)
    f_anio = next((k for k, r in enumerate(filas) if len(r) > 2 and _norm(r[2]) == "ano"), None)
    f_uni = next((k for k, r in enumerate(filas) if r and _norm(r[0]) == "departamento"), None)
    if None in (f_nom, f_anio, f_uni):
        raise ErrorMatriz("En «Datos de Indicador» no se encontraron las filas INDICADOR / AÑO / DEPARTAMENTO.")
    nombres, anios, unidades = filas[f_nom], filas[f_anio], filas[f_uni]
    columnas, catalogo, usados = [], [], {}
    for j in range(3, len(nombres)):
        if not nombres[j]:
            continue
        anio = _anio(anios[j] if j < len(anios) else None)
        base = f"{_slug(nombres[j])}_{anio if anio else 'sa'}"
        usados[base] = usados.get(base, 0) + 1
        clave = base if usados[base] == 1 else f"{base}_{usados[base]}"
        columnas.append((j, clave))
        catalogo.append({"columna": clave, "indicador": str(nombres[j]).strip(), "unidad": unidades[j] if j < len(unidades) else None,
                         "anio": anio, "anio_texto": None if (j >= len(anios) or anios[j] is None) else str(anios[j]).strip()})
    datos = []
    for r in filas[f_uni + 1:]:
        cod = _codigo(r[2] if len(r) > 2 else None, ancho)
        if cod is None:
            continue
        reg = {"codigo": cod, "departamento": r[0], "municipio": r[1]}
        reg.update({clave: _num(r[j] if j < len(r) else None, raros) for j, clave in columnas})
        datos.append(reg)
    return pd.DataFrame(datos), pd.DataFrame(catalogo)


def leer_metadatos(wb) -> pd.DataFrame:
    filas = list(_hoja(wb, "HND Indicador Metadata").iter_rows(values_only=True))
    i = next((k for k, r in enumerate(filas[:15]) if "nombre de indicador" in [_norm(c) for c in r]), None)
    if i is None:
        raise ErrorMatriz("La hoja de metadatos no tiene la fila de encabezados con «Nombre de Indicador».")
    enc = [_norm(c) for c in filas[i]]
    buscar = {"indicador": "nombre de indicador", "dimension": "dimension", "categoria": "categoria",
              "componente": "componente", "fuente": "institucion fuente", "url": "url"}
    pos = {k: enc.index(v) for k, v in buscar.items() if v in enc}
    if "indicador" not in pos or "fuente" not in pos:
        raise ErrorMatriz("La hoja de metadatos no tiene «Nombre de Indicador» e «Institución Fuente».")
    salida = []
    for r in filas[i + 1:]:
        nom = r[pos["indicador"]] if len(r) > pos["indicador"] else None
        if nom:
            salida.append({k: (None if p >= len(r) or r[p] is None else str(r[p]).strip()) for k, p in pos.items()})
    return pd.DataFrame(salida).drop_duplicates(subset=["indicador", "fuente"])


# ------------------------------------------------------------------ al esquema interno
def _columna(catalogo: pd.DataFrame, indicador: str) -> pd.Series | None:
    """Fila del catálogo para un indicador; si hay varios años, la del año más reciente."""
    c = catalogo[catalogo.indicador.map(_norm) == _norm(indicador)]
    if c.empty:
        return None
    return c.sort_values("anio", ascending=True, na_position="first").iloc[-1]


def _fuente_de(metadatos: pd.DataFrame, indicador: str) -> str | None:
    m = metadatos[metadatos.indicador.map(_norm) == _norm(indicador)]
    return None if m.empty else str(m.iloc[0].fuente)


def a_esquema_interno(crudos: pd.DataFrame, catalogo: pd.DataFrame, metadatos: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Llena solo lo que la matriz puede dar: población, pobreza NBI y analfabetismo (= 100 − alfabetismo)."""
    ind = pd.DataFrame({"codigo": crudos.codigo})
    anios = []

    def _nota(anio, fuente):
        if not fuente or anio is None:
            return None
        otros = {int(a) for a in re.findall(r"(?:19|20)\d{2}", fuente)} - {anio}
        return (f"El año de la hoja de datos ({anio}) no coincide con el que cita la fuente ({', '.join(map(str, sorted(otros)))}): VERIFICAR."
                if otros else None)

    mapa = [("poblacion", "Población", lambda s: s),
            ("pobreza_nbi_pct", "Pobreza NBI", lambda s: s),
            ("analfabetismo_pct", "Tasa de Alfabetismo", lambda s: (100 - s).clip(lower=0, upper=100))]
    for campo, indicador, f in mapa:
        fila = _columna(catalogo, indicador)
        if fila is None:
            continue
        ind[campo] = f(crudos[fila.columna]).values
        fuente = _fuente_de(metadatos, indicador) or "Matriz INFORM Honduras (hoja Datos de Indicador); sin fuente en la hoja de metadatos"
        anio = None if pd.isna(fila.anio) else int(fila.anio)
        extra = " Se calculó como 100 − tasa de alfabetismo; VERIFICAR la población de referencia (edad)." if campo == "analfabetismo_pct" else ""
        anios.append({"campo": campo, "anio": anio, "fuente": fuente, "nota": ((_nota(anio, fuente) or "") + extra).strip() or None})
    return ind, pd.DataFrame(anios)


# ------------------------------------------------------------------ proceso completo
def importar(ruta: Path, ancho_codigo: int = 4) -> dict:
    import openpyxl

    wb = openpyxl.load_workbook(ruta, data_only=True)
    raros: list[str] = []
    resultados = leer_resultados(wb, ancho_codigo, raros)
    crudos, catalogo = leer_crudos(wb, ancho_codigo, raros)
    metadatos = leer_metadatos(wb)
    indicadores, anios = a_esquema_interno(crudos, catalogo, metadatos)
    avisos = []
    for nombre, df in (("INFORM CC 2026", resultados), ("Datos de Indicador", crudos)):
        if df.codigo.duplicated().any():
            avisos.append(f"«{nombre}» tiene códigos repetidos: {sorted(df.codigo[df.codigo.duplicated()].unique())[:5]}")
    if len(resultados) != 298:
        avisos.append(f"Se esperaban 298 municipios y hay {len(resultados)}: verificar que la matriz esté completa.")
    if set(resultados.codigo) != set(crudos.codigo):
        avisos.append("Los códigos de «INFORM CC 2026» y «Datos de Indicador» no coinciden entre sí.")
    if raros:
        avisos.append(f"Valores no numéricos distintos de «x» tratados como sin dato (ejemplos): {sorted(set(raros))[:6]}")
    sin_anio = catalogo[catalogo.anio.isna()].indicador.tolist()
    if sin_anio:
        avisos.append(f"Indicadores sin año de referencia legible: {sin_anio[:6]}")
    return {"resultados": resultados, "crudos": crudos, "catalogo": catalogo, "metadatos": metadatos,
            "indicadores_municipales": indicadores, "anios_indicadores": anios, "avisos": avisos}


def escribir(datos: dict, salida: Path, publicar: bool, real_dir: Path) -> list[Path]:
    salida.mkdir(parents=True, exist_ok=True)
    inform = datos["resultados"].drop(columns=["departamento", "municipio"])
    archivos = {"inform_municipal.csv": inform, "indicadores_crudos.csv": datos["crudos"], "catalogo_indicadores.csv": datos["catalogo"],
                "metadatos_indicadores.csv": datos["metadatos"], "indicadores_municipales.csv": datos["indicadores_municipales"],
                "anios_indicadores.csv": datos["anios_indicadores"]}
    escritos = []
    for nombre, df in archivos.items():
        ruta = salida / nombre
        df.to_csv(ruta, index=False, encoding="utf-8")
        escritos.append(ruta)
    if publicar:
        for ds in ("inform_municipal", "indicadores_municipales", "anios_indicadores"):
            destino = real_dir / ds
            destino.mkdir(parents=True, exist_ok=True)
            archivos[f"{ds}.csv"].to_csv(destino / f"{ds}.csv", index=False, encoding="utf-8")
            escritos.append(destino / f"{ds}.csv")
    return escritos


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("matriz", type=Path, help="archivo .xlsx de la Matriz INFORM Honduras")
    ap.add_argument("--salida", type=Path, default=settings.real_dir / "inform_hn")
    ap.add_argument("--real-dir", type=Path, default=settings.real_dir, help="carpeta de datos reales (para --publicar)")
    ap.add_argument("--ancho-codigo", type=int, default=4, help="dígitos del código de municipio (4 = «0101»)")
    ap.add_argument("--solo-validar", action="store_true", help="lee y valida sin escribir nada")
    ap.add_argument("--publicar", action="store_true", help="además copia a data/real/<dataset>/ para que la app lo use")
    a = ap.parse_args(argv)
    if not a.matriz.exists():
        print(f"No existe el archivo: {a.matriz}", file=sys.stderr)
        return 2
    try:
        d = importar(a.matriz, a.ancho_codigo)
    except ErrorMatriz as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    r, c = d["resultados"], d["catalogo"]
    print(f"Municipios: {len(r)} · indicadores crudos: {len(c)} · con año legible: {int(c.anio.notna().sum())}")
    print(f"Años de referencia de los indicadores: del {int(c.anio.min())} al {int(c.anio.max())}")
    print("Campos del esquema interno que la matriz puede llenar:", ", ".join(d["indicadores_municipales"].columns[1:]) or "ninguno")
    for av in d["avisos"]:
        print("AVISO:", av)
    if a.solo_validar:
        return 0
    for p in escribir(d, a.salida, a.publicar, a.real_dir):
        print("escrito:", p)
    if a.publicar:
        print("\nRecuerda: sin límites municipales reales con el mismo código de 4 dígitos, el mapa de vulnerabilidad no podrá unirse.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
