"""Flujo de una fuente (docs/20 §6): descargar (si falta el crudo) → normalizar → validar → comparar → escribir + FUENTE.json + manifiesto.

Reglas: si validar falla NO se escribe nada; `ensayo=True` (--dry-run) no descarga ni escribe y dice qué haría; repetir la corrida con el mismo crudo
da el mismo resultado (idempotente); la comparación con lo que ya hay muestra las diferencias antes de reemplazarlo.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

import geopandas as gpd
import pandas as pd

from app.adquisicion.base import ErrorAdquisicion, Fuente, Municipio, Resultado
from app.data import manifiesto as mf
from app.data.fuente import NOMBRE_ARCHIVO, validar_fuente

TOLERANCIA_GRADOS = 1e-7        # ~1 cm: por debajo de esto dos coordenadas se consideran la misma


@dataclass
class Informe:
    fuente_id: str
    estado: str                 # escrito | ensayo | error | falta_crudo | sin_descargar
    mensaje: str = ""
    errores: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    resumen: dict = field(default_factory=dict)
    diferencias: list[str] | None = None       # None = no había nada con qué comparar
    escritos: list[Path] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.estado in ("escrito", "ensayo")


def _como_texto(s):
    """Valores comparables: vacío = "", y un número es el mismo número se guarde como entero, con decimales o como entero que admite vacío (12, 12.0 y Int64 12 son «12»)."""
    def uno(v):
        if v is None or (not isinstance(v, str) and pd.isna(v)):
            return ""
        if isinstance(v, (int, float)) and not isinstance(v, bool) and float(v).is_integer():
            return str(int(v))
        return str(v)
    return [uno(v) for v in s.astype(object)]


def comparar(ruta: Path, nuevo: gpd.GeoDataFrame, clave: str) -> list[str] | None:
    """Diferencias entre lo que ya está escrito y lo que se escribiría. None si no hay archivo; [] si es idéntico (atributos y geometría).
    Con `clave` presente en ambos se compara fila por fila por clave; si no (dataset sin identificador, o archivo anterior sin esa columna), por posición."""
    ruta = Path(ruta)
    if not ruta.is_file():
        return None
    actual = gpd.read_file(ruta)
    dif = []
    if clave and clave in actual.columns and clave in nuevo.columns:
        a, n = actual.set_index(clave), nuevo.set_index(clave)
        solo_a, solo_n = sorted(set(a.index) - set(n.index)), sorted(set(n.index) - set(a.index))
        if solo_a:
            dif.append(f"{len(solo_a)} en lo actual y no en lo nuevo: {solo_a[:5]}")
        if solo_n:
            dif.append(f"{len(solo_n)} en lo nuevo y no en lo actual: {solo_n[:5]}")
        comunes = sorted(set(a.index) & set(n.index))
    else:
        if len(actual) != len(nuevo):
            dif.append(f"filas: {len(actual)} en lo actual y {len(nuevo)} en lo nuevo")
        comunes = list(range(min(len(actual), len(nuevo))))
        a, n = actual.reset_index(drop=True), nuevo.reset_index(drop=True)
    for col in sorted((set(a.columns) & set(n.columns)) - {"geometry"}):
        va, vn = _como_texto(a.loc[comunes, col]), _como_texto(n.loc[comunes, col])
        malos = [c for c, x, y in zip(comunes, va, vn) if x != y]
        if malos:
            dif.append(f"«{col}» distinto en {len(malos)} filas: {malos[:5]}")
    if comunes:
        malos = [c for c in comunes if not a.geometry[c].equals_exact(n.geometry[c], TOLERANCIA_GRADOS)]
        if malos:
            dif.append(f"geometría distinta en {len(malos)} filas: {malos[:5]}")
    return dif


def _escribir_geo(gdf: gpd.GeoDataFrame, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(ruta.name + ".tmp")
    gdf.to_file(tmp, driver="GeoJSON")
    os.replace(tmp, ruta)


def escribir_csv(df: pd.DataFrame, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(ruta.name + ".tmp")
    df.to_csv(tmp, index=False, encoding="utf-8", lineterminator="\n")
    os.replace(tmp, ruta)


def comparar_tabla(ruta: Path, nuevo: pd.DataFrame, clave: str) -> list[str] | None:
    """Como `comparar`, para un CSV sin geometría. None si no hay archivo; [] si es idéntico (mismas claves y mismos valores)."""
    ruta = Path(ruta)
    if not ruta.is_file():
        return None
    a, n = pd.read_csv(ruta).set_index(clave), nuevo.set_index(clave)
    dif = []
    solo_a, solo_n = sorted(set(a.index) - set(n.index)), sorted(set(n.index) - set(a.index))
    if solo_a:
        dif.append(f"{len(solo_a)} en lo actual y no en lo nuevo: {solo_a[:5]}")
    if solo_n:
        dif.append(f"{len(solo_n)} en lo nuevo y no en lo actual: {solo_n[:5]}")
    comunes = sorted(set(a.index) & set(n.index))
    for col in sorted(set(a.columns) & set(n.columns)):
        va, vn = _como_texto(a.loc[comunes, col]), _como_texto(n.loc[comunes, col])
        malos = [c for c, x, y in zip(comunes, va, vn) if x != y]
        if malos:
            dif.append(f"«{col}» distinto en {len(malos)} filas: {malos[:5]}")
    return dif


def _escribir_fuente(carpeta: Path, nueva: dict) -> Path:
    """Escribe FUENTE.json sin perder las notas que la autora ya tenía: si las notas anteriores no las generó un adaptador, pasan a `notas_previas`."""
    ruta = carpeta / NOMBRE_ARCHIVO
    if ruta.is_file():
        try:
            vieja = json.loads(ruta.read_text(encoding="utf-8"))
        except ValueError:
            vieja = {}
        if vieja.get("generado_por"):
            if vieja.get("notas_previas"):
                nueva = {**nueva, "notas_previas": vieja["notas_previas"]}
        elif vieja.get("notas"):
            nueva = {**nueva, "notas_previas": vieja["notas"]}
    tmp = ruta.with_name(ruta.name + ".tmp")
    tmp.write_text(json.dumps(nueva, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, ruta)
    return ruta


def correr(fuente: Fuente, m: Municipio, *, ensayo: bool = False, refrescar: bool = False, pedir=None, dormir=None) -> Informe:
    crudo = fuente.carpeta_crudo(m)
    try:
        if (refrescar and fuente.modo != "derivada") or not fuente.hay_crudo(m):     # una fuente derivada no se descarga: se vuelve a calcular de lo que ya hay
            if fuente.modo in ("manual", "derivada"):
                return Informe(fuente.id, "falta_crudo", f"Falta el archivo manual en {crudo}. {fuente.instrucciones_manual}")
            if ensayo:
                return Informe(fuente.id, "sin_descargar", f"No hay crudo en {crudo}. Sin --dry-run se descargaría (nada se descarga en un ensayo).")
            fuente.descargar(m, crudo, pedir=pedir, dormir=dormir or time.sleep)
        r: Resultado = fuente.normalizar(m, crudo)
    except ErrorAdquisicion as e:
        return Informe(fuente.id, "error", str(e), errores=[str(e)])
    errores = fuente.validar(m, r)
    if errores:
        return Informe(fuente.id, "error", "No se escribió nada: la validación falló.", errores=errores, avisos=r.avisos, resumen=r.resumen)
    destino = fuente.carpeta_destino(m)
    dif = fuente.comparar_con(destino / fuente.archivo_salida, r)
    info = Informe(fuente.id, "ensayo", avisos=r.avisos, resumen=r.resumen, diferencias=dif)
    if ensayo:
        return info
    contenido = fuente.fuente(m, r, crudo)
    problemas = validar_fuente(contenido)
    if problemas:                                    # un adaptador no puede producir un FUENTE.json inválido
        return Informe(fuente.id, "error", "No se escribió nada: el FUENTE.json generado no es válido.", errores=problemas)
    fuente.escribir_salida(r, destino / fuente.archivo_salida)
    info.escritos = [destino / fuente.archivo_salida, _escribir_fuente(destino, contenido), *fuente.confirmar(m, r)]
    if fuente.alcance == "municipio":                # el manifiesto cubre real/ del municipio
        previo = mf.leer(m.manifiesto_path)
        mf.escribir(m.manifiesto_path, mf.construir(m.real_dir, m.catalog_dir, m.id, previo))
        info.escritos.append(m.manifiesto_path)
    info.estado = "escrito"
    return info


def informe_fuentes(fuentes, m: Municipio) -> dict:
    """Qué hay y qué falta (docs/20 §6, `--informe`): una fila por fuente con su crudo, su salida y su FUENTE.json, y los datasets de real/ que
    todavía no tienen adaptador. No descarga ni escribe nada. Todo valor lleva su fuente; si no la tiene dice «sin fuente»."""
    from app.data.fuente import leer_fuente

    filas, con_adaptador = [], set()
    for f in fuentes:
        destino = f.carpeta_destino(m)
        fte, problemas = leer_fuente(destino)
        if f.alcance == "municipio":
            con_adaptador.add(f.destino)
        filas.append({
            "fuente": f.id, "modo": f.modo, "alcance": f.alcance, "destino": str(destino),
            "crudo": "hay" if f.hay_crudo(m) else "falta", "salida": "hay" if (destino / f.archivo_salida).is_file() else "falta",
            "origen": (fte or {}).get("fuente", "sin fuente"), "fecha_descarga": (fte or {}).get("fecha_descarga"),
            "publicable": bool((fte or {}).get("publicable")), "problemas": problemas})
    man = mf.construir(m.real_dir, m.catalog_dir, m.id, mf.leer(m.manifiesto_path))
    sin_adaptador = [d["dataset"] for d in man["datasets"] if d["dataset"] not in con_adaptador]
    return {"municipio": m.id, "fuentes": filas, "datasets_sin_adaptador": sin_adaptador, "otras_carpetas": man["otras_carpetas"]}
