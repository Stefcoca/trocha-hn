"""Priorización multicriterio explicable (suma ponderada) y selección por presupuesto."""
from __future__ import annotations

import pandas as pd


def normalizar_serie(s: pd.Series, norma) -> pd.Series:
    """Devuelve valores 0–1. `norma` es 'minmax' o {'fija': {'min':a,'max':b}}. NaN se mantiene."""
    s = pd.to_numeric(s, errors="coerce").astype(float)
    if isinstance(norma, dict) and "fija" in norma:
        lo, hi = norma["fija"]["min"], norma["fija"]["max"]
    else:
        lo, hi = s.min(), s.max()
    if pd.isna(lo) or pd.isna(hi) or hi == lo:
        return s * 0.0
    return ((s - lo) / (hi - lo)).clip(0, 1)


def priorizar(tabla: pd.DataFrame, cfg: dict, pesos: dict[str, float] | None = None) -> pd.DataFrame:
    """Calcula puntaje 0–100 y desglose por criterio.

    tabla: una fila por tramo con las columnas `indicador` de cada criterio (+ tramo_id).
    pesos: sobrescribe los pesos de config por id de criterio (para explorar escenarios desde la UI).
    Devuelve tabla ordenada con columnas: puntaje_base (suma ponderada), factor_necesidad, puntaje
    (= base × factor), posicion y desglose (lista de dicts por criterio; los aportes suman puntaje_base).
    """
    criterios = cfg["criterios"]
    w = {c["id"]: float((pesos or {}).get(c["id"], c["peso"])) for c in criterios}
    if any(v < 0 for v in w.values()):
        raise ValueError("Los pesos no pueden ser negativos")
    suma = sum(w.values())
    if suma <= 0:
        raise ValueError("La suma de pesos debe ser mayor que cero")
    out = tabla.copy()
    norm = {}
    for c in criterios:
        if c["indicador"] not in out.columns:
            raise KeyError(f"El criterio '{c['id']}' necesita la columna '{c['indicador']}'")
        norm[c["id"]] = normalizar_serie(out[c["indicador"]], c["normalizacion"]).fillna(0.0)
    out["puntaje_base"] = (100 * sum(norm[c["id"]] * w[c["id"]] for c in criterios) / suma).round(2)
    mod = cfg.get("modulacion_necesidad") or {}
    if mod.get("activa") and "necesidad_condicion" in out.columns:
        piso = float(mod.get("piso", 0.3))
        out["factor_necesidad"] = (piso + (1 - piso) * out["necesidad_condicion"].astype(float).clip(0, 1)).round(3)
    else:
        out["factor_necesidad"] = 1.0
    out["puntaje"] = (out["puntaje_base"] * out["factor_necesidad"]).round(2)
    desgloses = []
    for i in range(len(out)):
        fila = out.iloc[i]
        desgloses.append([{
            "criterio": c["id"], "nombre": c["nombre"],
            "valor": None if pd.isna(fila[c["indicador"]]) else round(float(fila[c["indicador"]]), 3),
            "normalizado": round(float(norm[c["id"]].iloc[i]), 3),
            "peso_pct": round(100 * w[c["id"]] / suma, 1),
            "aporte": round(100 * float(norm[c["id"]].iloc[i]) * w[c["id"]] / suma, 2),
            "estado": c.get("estado", "supuesto"), "fuente": c.get("fuente"),
        } for c in criterios])
    out["desglose"] = desgloses
    out = out.sort_values(["puntaje", "tramo_id"], ascending=[False, True]).reset_index(drop=True)
    out["posicion"] = out.index + 1
    return out


def seleccionar_por_presupuesto(ranking: pd.DataFrame, presupuesto: float, metodo: str = "voraz_con_salto",
                                col_costo: str = "costo_total") -> pd.DataFrame:
    """Marca qué tramos "alcanza a atender" el presupuesto recorriendo el ranking.

    Añade: financiado (bool), costo_acumulado (de los financiados hasta esa fila).
    Tramos con costo 0 (sin intervención o sin inspección) no se marcan como financiados.
    """
    if metodo not in ("voraz_con_salto", "corte_estricto"):
        raise ValueError(f"Método desconocido: {metodo}")
    out = ranking.copy()
    financiado, acumulado, gastado, cortado = [], [], 0.0, False
    for costo in out[col_costo].fillna(0.0):
        ok = False
        if costo > 0 and not cortado:
            if gastado + costo <= presupuesto + 1e-6:
                ok = True
                gastado += costo
            elif metodo == "corte_estricto":
                cortado = True
        financiado.append(ok)
        acumulado.append(round(gastado, 2))
    # con tipo explícito: sin candidatos (todos los tramos sin inspección) una lista vacía quedaría como objeto y `out[out.financiado]` elegiría columnas
    out["financiado"] = pd.Series(financiado, index=out.index, dtype=bool)
    out["costo_acumulado"] = pd.Series(acumulado, index=out.index, dtype=float)
    return out
