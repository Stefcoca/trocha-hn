"""Condición: asignación de inspecciones a tramos, índice de condición y tratamiento recomendado (reglas)."""
from __future__ import annotations

import pandas as pd

SEVERIDADES = ["baja", "media", "alta"]
_META = {"estado", "fuente", "nota"}


def categoria(valor: float | None, categorias: list[dict]) -> str:
    if valor is None or pd.isna(valor):
        return "sin_dato"
    for c in categorias:  # ordenadas de mayor a menor
        if valor >= c["min"]:
            return c["nombre"]
    return categorias[-1]["nombre"]


def indice_condicion(danos: list[dict], superficie: str, cfg: dict) -> tuple[float, list[dict]]:
    """Índice 0–100 y desglose de deducciones.

    danos: [{tipo, severidad, extension_pct}]. Tipos desconocidos para la superficie se ignoran y se reportan.
    """
    pesos = cfg[superficie]["danos"]
    fsev = cfg["factor_severidad"]
    desglose, total = [], 0.0
    for d in danos:
        spec = pesos.get(d["tipo"])
        if spec is None:
            desglose.append({**d, "deduccion": 0.0, "ignorado": True})
            continue
        ext = min(max(float(d["extension_pct"]), 0.0), 100.0)
        ded = spec["peso"] * fsev[d["severidad"]] * ext
        total += ded
        desglose.append({"tipo": d["tipo"], "nombre": spec["nombre"], "severidad": d["severidad"],
                         "extension_pct": round(ext, 1), "deduccion": round(ded, 1)})
    return round(max(0.0, 100.0 - total), 1), desglose


def asignar_inspecciones(tramos: pd.DataFrame, inspecciones: pd.DataFrame) -> dict[str, str]:
    """{tramo_id: inspeccion_id} con la inspección MÁS RECIENTE que cubre al menos la mitad del tramo
    (o, si ninguna llega a la mitad, la de mayor traslape). Usa referencia lineal: carretera + km."""
    out: dict[str, str] = {}
    insp = inspecciones.assign(_fecha=pd.to_datetime(inspecciones["fecha"]))
    por_via = {c: g for c, g in insp.groupby("carretera_id")}
    for t in tramos.itertuples():
        g = por_via.get(t.carretera_id)
        if g is None:
            continue
        tras = (g.km_fin.clip(upper=t.km_fin) - g.km_ini.clip(lower=t.km_ini)).clip(lower=0)
        g = g.assign(_tras=tras)[tras > 1e-6]
        if g.empty:
            continue
        largo = t.km_fin - t.km_ini
        buenas = g[g._tras >= 0.5 * largo]
        elegida = (buenas.sort_values(["_fecha", "_tras"]).iloc[-1] if len(buenas)
                   else g.sort_values(["_tras", "_fecha"]).iloc[-1])
        out[t.tramo_id] = elegida["inspeccion_id"]
    return out


# ---------- motor de reglas condición → tratamiento ----------

def _cumple_dano(cond: dict, danos: list[dict]) -> dict | None:
    sev_min = SEVERIDADES.index(cond.get("severidad_min", "baja"))
    ext_min = cond.get("extension_min_pct", 0)
    for d in danos:
        if d["tipo"] in cond["tipos"] and SEVERIDADES.index(d["severidad"]) >= sev_min and d["extension_pct"] >= ext_min:
            return d
    return None


def evaluar_condicion(si: dict, indice: float | None, danos: list[dict], atributos: dict) -> tuple[bool, dict | None]:
    """Evalúa un bloque `si`. Devuelve (cumple, daño que disparó la regla si lo hubo)."""
    disparador = None
    for clave, val in si.items():
        if clave == "o":
            ok = False
            for alt in val:
                c, d = evaluar_condicion(alt, indice, danos, atributos)
                if c:
                    ok, disparador = True, d or disparador
                    break
            if not ok:
                return False, None
        elif clave == "indice_max":
            if indice is None or indice > val:
                return False, None
        elif clave == "indice_min":
            if indice is None or indice < val:
                return False, None
        elif clave == "dano":
            d = _cumple_dano(val, danos)
            if d is None:
                return False, None
            disparador = d
        elif clave == "atributo":
            x = atributos.get(val["campo"])
            if x is None or pd.isna(x):
                return False, None
            if "menor_que" in val and not x < val["menor_que"]:
                return False, None
            if "mayor_que" in val and not x > val["mayor_que"]:
                return False, None
        else:
            raise ValueError(f"Condición de regla desconocida: {clave}")
    return True, disparador


def recomendar_tratamiento(superficie: str, indice: float | None, danos: list[dict], atributos: dict,
                           cfg_trat: dict) -> dict:
    """Aplica las reglas. Devuelve {principal: {regla, tratamiento, disparador}, complementarios: [...]}.

    Sin inspección (indice None) no se recomienda nada: primero hay que inspeccionar.
    """
    if indice is None:
        return {"principal": None, "complementarios": []}
    principal = None
    for regla in cfg_trat["reglas_principales"][superficie]:
        ok, disp = evaluar_condicion(regla.get("si") or {}, indice, danos, atributos)
        if ok:
            principal = {"regla": regla["id"], "tratamiento": regla["tratamiento"], "disparador": disp}
            break
    comp = []
    for regla in cfg_trat["reglas_complementarias"]["reglas"]:
        if principal and principal["tratamiento"] in regla.get("excepto_principal", []):
            continue
        ok, disp = evaluar_condicion(regla.get("si") or {}, indice, danos, atributos)
        if ok:
            comp.append({"regla": regla["id"], "tratamiento": regla["tratamiento"], "disparador": disp,
                         "cantidad": regla.get("cantidad")})
    return {"principal": principal, "complementarios": comp}
