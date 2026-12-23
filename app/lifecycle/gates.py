"""Ciclo del proyecto: fases, etapas, puertas de aprobación e indicadores de seguimiento."""
from __future__ import annotations

from datetime import date


def puertas_en_orden(cfg: dict) -> list[dict]:
    """Lista plana [{id, nombre, fase, fase_nombre, etapa, etapa_nombre, requisitos}] en orden del ciclo."""
    out = []
    for fase in cfg["fases"]:
        for etapa in fase["etapas"]:
            p = etapa["puerta"]
            out.append({"id": p["id"], "nombre": p["nombre"], "fase": fase["id"], "fase_nombre": fase["nombre"],
                        "etapa": etapa["id"], "etapa_nombre": etapa["nombre"], "requisitos": p["requisitos"]})
    return out


def evaluar_puertas(proyecto: dict, cfg: dict) -> dict:
    """Estado de cada puerta y posición del proyecto en el ciclo.

    proyecto: {requisitos_cumplidos: [ids], aprobaciones: {puerta_id: {fecha, rol}}}
    Estados de puerta: aprobada | lista (requisitos completos, falta aprobar) | pendiente | bloqueada
    """
    cumplidos = set(proyecto.get("requisitos_cumplidos", []))
    aprob = proyecto.get("aprobaciones", {})
    puertas, anterior_ok, actual, inconsistencias = [], True, None, []
    for p in puertas_en_orden(cfg):
        faltan = [r for r in p["requisitos"] if r["id"] not in cumplidos]
        aprobada = p["id"] in aprob
        if aprobada and (faltan or not anterior_ok):
            inconsistencias.append(f"{p['id']} figura aprobada sin cumplir requisitos o sin la puerta anterior")
        if aprobada:
            estado = "aprobada"
        elif not anterior_ok:
            estado = "bloqueada"
        elif not faltan:
            estado = "lista"
        else:
            estado = "pendiente"
        if actual is None and not aprobada:
            actual = p
        puertas.append({**{k: p[k] for k in ("id", "nombre", "fase", "fase_nombre", "etapa", "etapa_nombre")},
                        "estado": estado, "aprobacion": aprob.get(p["id"]),
                        "requisitos": [{**r, "cumplido": r["id"] in cumplidos} for r in p["requisitos"]]})
        anterior_ok = anterior_ok and aprobada
    cerrado = actual is None
    return {
        "puertas": puertas,
        "cerrado": cerrado,
        "fase_actual": "cerrado" if cerrado else actual["fase"],
        "fase_actual_nombre": "Cerrado" if cerrado else actual["fase_nombre"],
        "etapa_actual": None if cerrado else actual["etapa"],
        "etapa_actual_nombre": "Cerrado" if cerrado else actual["etapa_nombre"],
        "siguiente_puerta": None if cerrado else actual["id"],
        "inconsistencias": inconsistencias,
    }


def aprobar_puerta(proyecto: dict, puerta_id: str, rol: str, cfg: dict, fecha: str | None = None) -> dict:
    """Aprueba la puerta si es la siguiente y está 'lista'. Devuelve una copia del proyecto actualizada."""
    ev = evaluar_puertas(proyecto, cfg)
    puerta = next((p for p in ev["puertas"] if p["id"] == puerta_id), None)
    if puerta is None:
        raise ValueError(f"No existe la puerta {puerta_id}")
    if puerta["estado"] == "aprobada":
        raise ValueError(f"La puerta {puerta_id} ya está aprobada")
    if puerta["estado"] != "lista":
        faltan = [r["nombre"] for r in puerta["requisitos"] if not r["cumplido"]]
        motivo = "la puerta anterior no está aprobada" if puerta["estado"] == "bloqueada" else f"faltan requisitos: {faltan}"
        raise ValueError(f"No se puede aprobar {puerta_id}: {motivo}")
    nuevo = {**proyecto, "aprobaciones": {**proyecto.get("aprobaciones", {}),
                                         puerta_id: {"fecha": fecha or date.today().isoformat(), "rol": rol}}}
    return nuevo


def marcar_requisito(proyecto: dict, requisito_id: str, cumplido: bool, cfg: dict) -> dict:
    validos = {r["id"] for p in puertas_en_orden(cfg) for r in p["requisitos"]}
    if requisito_id not in validos:
        raise ValueError(f"Requisito desconocido: {requisito_id}")
    actuales = set(proyecto.get("requisitos_cumplidos", []))
    if not cumplido:
        puerta = next(p for p in puertas_en_orden(cfg) if any(r["id"] == requisito_id for r in p["requisitos"]))
        if puerta["id"] in proyecto.get("aprobaciones", {}):
            raise ValueError(f"No se puede desmarcar: la puerta {puerta['id']} ya fue aprobada")
    (actuales.add if cumplido else actuales.discard)(requisito_id)
    orden = [r["id"] for p in puertas_en_orden(cfg) for r in p["requisitos"]]
    return {**proyecto, "requisitos_cumplidos": [r for r in orden if r in actuales]}


def seguimiento(proyecto: dict, cfg: dict) -> dict:
    """Indicadores de ejecución con valor ganado (EVM) simplificado.

    Usa: presupuesto, costo_real, avance_fisico_pct, avance_programado_pct.
      valor ganado EV = presupuesto × avance físico;  valor planificado PV = presupuesto × avance programado
      CPI = EV / costo real;  SPI = EV / PV;  costo proyectado al término EAC = presupuesto / CPI
    """
    pres = proyecto.get("presupuesto") or 0
    real = proyecto.get("costo_real") or 0
    fis = (proyecto.get("avance_fisico_pct") or 0) / 100
    prog = (proyecto.get("avance_programado_pct") or 0) / 100
    ev, pv = pres * fis, pres * prog
    cpi = round(ev / real, 2) if real > 0 else None
    spi = round(ev / pv, 2) if pv > 0 else None
    eac = round(pres / cpi, 2) if cpi else None
    alertas = []
    lim = cfg["alertas"]
    if eac and pres and (eac - pres) / pres * 100 > lim["desviacion_costo_pct"]:
        alertas.append(f"Sobrecosto proyectado de {round((eac - pres) / pres * 100, 1)} % sobre el presupuesto")
    if (prog - fis) * 100 > lim["retraso_avance_pts"]:
        alertas.append(f"Avance físico {round((prog - fis) * 100, 1)} puntos por debajo de lo programado")
    return {"avance_fisico_pct": round(fis * 100, 1), "avance_programado_pct": round(prog * 100, 1),
            "avance_financiero_pct": round(real / pres * 100, 1) if pres else None,
            "valor_ganado": round(ev, 2), "cpi": cpi, "spi": spi, "costo_proyectado": eac, "alertas": alertas}
