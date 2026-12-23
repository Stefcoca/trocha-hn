"""Mantenimiento como ciclo: régimen de cada tramo, necesidad de conservación y plan anual con presupuesto.

Conceptos del Tomo 4, cap. II (Manual de Carreteras de Honduras): rutinario (cada año), periódico (cada "n" años),
obras de capital (rehabilitación, reconstrucción, mejoramiento: NO son conservación) y mantenimiento diferido.

Limitación central: sin historial de mantenimiento por tramo, todo lo recomendado se considera VENCIDO este año
(config/mantenimiento.yaml: sin_historial). Los ciclos son valores de relleno hasta que la ingeniera los defina.
"""
from __future__ import annotations

import pandas as pd

CONSERVACION = ("rutinario", "periodico")
CAPITAL = ("rehabilitacion", "reconstruccion", "mejoramiento")


def asignar_regimen(tratamiento: pd.Series, cfg: dict) -> pd.DataFrame:
    """Régimen y ciclo (años) de cada tramo según su tratamiento principal. Sin tratamiento → vacío."""
    por_id = {t["id"]: t for t in cfg["tratamientos"]}
    reg = tratamiento.map(lambda i: por_id.get(i, {}).get("regimen") if isinstance(i, str) else None)
    ciclo = tratamiento.map(lambda i: por_id.get(i, {}).get("ciclo_anios") if isinstance(i, str) else None)
    return pd.DataFrame({"regimen_mantenimiento": reg, "ciclo_anios": pd.to_numeric(ciclo, errors="coerce")}, index=tratamiento.index)


def _bloque(df: pd.DataFrame) -> dict:
    return {"tramos": int(len(df)), "km": round(float(df.longitud_m.sum()) / 1000, 1), "costo": round(float(df.costo_total.sum()), 0)}


def resumen_red(T: pd.DataFrame) -> dict:
    """Necesidad de la red por régimen. `costo` es el costo de hacerlo ahora; `anual_equivalente` lo reparte en su ciclo."""
    con_costo = T[T.costo_total.fillna(0) > 0]
    por_regimen = {r: _bloque(con_costo[con_costo.regimen_mantenimiento == r]) for r in (*CONSERVACION, *CAPITAL)}
    cons = con_costo[con_costo.regimen_mantenimiento.isin(CONSERVACION) & con_costo.ciclo_anios.gt(0)]
    anual_eq = float((cons.costo_total / cons.ciclo_anios).sum())
    cap = con_costo[con_costo.regimen_mantenimiento.isin(CAPITAL)]
    return {"por_regimen": por_regimen,
            "conservacion_ahora": round(float(cons.costo_total.sum()), 0),
            "conservacion_anual_equivalente": round(anual_eq, 0),
            "capital_pendiente": _bloque(cap),
            "sin_tratamiento_o_costo": int(len(T) - len(con_costo))}


def _financiar(df: pd.DataFrame, disponible: float) -> tuple[pd.DataFrame, float]:
    """Recorre por prioridad y financia lo que cabe; si un tramo no cabe lo salta y sigue (como 'voraz_con_salto')."""
    df = df.sort_values(["prioridad", "tramo_id"], ascending=[False, True], na_position="last").copy()
    fin, gastado = [], 0.0
    for costo in df.costo_total:
        ok = gastado + costo <= disponible + 1e-6
        if ok:
            gastado += costo
        fin.append(ok)
    df["financiado"] = fin
    return df, gastado


def plan_anual(T: pd.DataFrame, presupuesto: float, max_lista: int = 60) -> dict:
    """Plan Anual de Mantenimiento: primero el rutinario (lo que mantiene la red transitable), luego el periódico por prioridad.

    Las obras de capital quedan FUERA del presupuesto de conservación y se informan aparte.
    """
    base = T[T.costo_total.fillna(0) > 0]
    rut, per = base[base.regimen_mantenimiento == "rutinario"], base[base.regimen_mantenimiento == "periodico"]
    rut, g_rut = _financiar(rut, presupuesto)
    per, g_per = _financiar(per, presupuesto - g_rut)
    necesidad = float(rut.costo_total.sum() + per.costo_total.sum())
    gasto = g_rut + g_per
    cols = ["tramo_id", "carretera_id", "nombre", "tratamiento_nombre", "costo_total", "ciclo_anios", "prioridad", "financiado"]
    lista = per[cols].head(max_lista)
    return {
        "presupuesto": round(presupuesto, 0), "gasto": round(gasto, 0), "saldo": round(presupuesto - gasto, 0),
        "necesidad_conservacion": round(necesidad, 0),
        "cobertura_pct": 100.0 if necesidad == 0 else round(100 * gasto / necesidad, 1),
        "brecha": round(max(necesidad - gasto, 0), 0),
        "rutinario": {**_bloque(rut), "financiados": int(rut.financiado.sum()), "costo_financiado": round(g_rut, 0),
                      "sin_financiar": int((~rut.financiado).sum())},
        "periodico": {**_bloque(per), "financiados": int(per.financiado.sum()), "costo_financiado": round(g_per, 0),
                      "sin_financiar": int((~per.financiado).sum()), "lista": lista.to_dict("records"),
                      "lista_truncada": bool(len(per) > max_lista)},
        "capital_fuera_de_conservacion": _bloque(base[base.regimen_mantenimiento.isin(CAPITAL)]),
    }
