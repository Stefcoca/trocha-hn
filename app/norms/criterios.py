"""Criterios normativos que varían según la fuente (config/criterios_normativos.yaml).

Las fuentes leídas NO coinciden entre sí (balasto, conformación). En vez de elegir una a escondidas, cada fuente es un «perfil» con sus valores y se evalúa contra
todas. La elección de la fuente activa es de la ingeniera (`perfil_activo.valor`); mientras sea null no se declara ganadora ninguna.

Tres situaciones que NO se deben confundir al leer un perfil:
    criterio con valor  -> la fuente lo exige (se compara)
    criterio null       -> la fuente NO lo exige (se leyó la especificación y no está)
    clave ausente       -> la fuente NO CONSTA: no se leyó o no lo trata
Y en la muestra: un campo que falta es «sin_dato», no un incumplimiento.

SIEMPRE LA FUENTE: todo valor que sale de aquí (perfiles, celdas de comparación, filas de resultado) lleva `fuente` (id de normativas.yaml) y `referencia`
(documento, edición, sección y página). Los perfiles sin `referencia` se reportan en `problemas()`.
"""
from __future__ import annotations

import math

from app.config import cargar_config
from app.norms import registry

DATO_NO_CONSTA = "no_consta"
DATO_NO_EXIGIDO = "no_exigido"
DATO_SIN_DATO = "sin_dato"
CUMPLE = "cumple"
NO_CUMPLE = "no_cumple"

# Campos que acepta la muestra además de los criterios de los perfiles: el retenido y el pasa del tamiz N° 4 se derivan uno del otro.
_PORCENTAJES_SUFIJOS = ("_pasa", "_retenido")


def _bloques(config: dict | None) -> dict:
    cfg = (config or cargar_config())["criterios_normativos"]
    return {k: v for k, v in cfg.items() if k != "perfil_activo"}


def perfil_activo(config: dict | None = None) -> str | None:
    """Fuente que la ingeniera eligió como vigente, o None mientras no decida."""
    return ((config or cargar_config())["criterios_normativos"].get("perfil_activo") or {}).get("valor")


def bloques(config: dict | None = None) -> list[str]:
    return list(_bloques(config))


def _bloque(nombre: str, config: dict | None) -> dict:
    todos = _bloques(config)
    if nombre not in todos:
        raise KeyError(f"No existe el bloque de criterios '{nombre}'. Hay: {sorted(todos)}")
    return todos[nombre]


def _perfiles(bloque: dict) -> dict:
    return bloque.get("perfiles") or {}


def _g(x: float) -> str:
    return f"{x:g}"


def _efectivos(criterios: dict | None) -> dict:
    """Criterios de un perfil listos para comparar. La SIT pide el % RETENIDO en el tamiz N° 4 y las otras fuentes el que PASA: es el mismo criterio,
    así que se convierte (pasa = 100 - retenido, invirtiendo qué extremo es mínimo y cuál máximo) y se anota cómo lo dice la fuente."""
    out: dict = {}
    for k, spec in (criterios or {}).items():
        if k != "n4_retenido":
            out[k] = spec
        elif spec is None:
            out["n4_pasa"] = None
        else:
            lo, hi = spec.get("min"), spec.get("max")
            nuevo: dict = {}
            if hi is not None:
                nuevo["min"], nuevo["incluye_min"] = 100 - hi, spec.get("incluye_max", True)
            if lo is not None:
                nuevo["max"], nuevo["incluye_max"] = 100 - lo, spec.get("incluye_min", True)
            partes = ([f"{'≥' if spec.get('incluye_min', True) else '>'} {_g(lo)}"] if lo is not None else []) +                      ([f"{'≤' if spec.get('incluye_max', True) else '<'} {_g(hi)}"] if hi is not None else [])
            nuevo["equivale"] = "la fuente lo expresa como % retenido en el N° 4: " + " y ".join(partes)
            out["n4_pasa"] = nuevo
    return out


def _criterios_del_bloque(bloque: dict) -> list[str]:
    """Unión ordenada de los criterios que aparecen en alguna fuente (con el tamiz N° 4 unificado)."""
    vistos: list[str] = []
    for p in _perfiles(bloque).values():
        for c in _efectivos(p.get("criterios")):
            if c not in vistos:
                vistos.append(c)
    return vistos


def decision_activa(config: dict | None = None) -> dict:
    """La elección de fuente activa con su estado y nota (quién decidió, cuándo, qué falta contrastar)."""
    pa = (config or cargar_config())["criterios_normativos"].get("perfil_activo") or {}
    return {"valor": pa.get("valor"), "estado": pa.get("estado"), "nota": " ".join((pa.get("nota") or "").split())}


def _normativas() -> dict:
    return {n["id"]: n for n in registry.normativas()}


def _meta(pid: str, p: dict, activo: str | None) -> dict:
    """Perfil con su fuente resuelta contra normativas.yaml: id, nombre del documento, dónde conseguirlo y qué se verificó."""
    n = _normativas().get(p.get("fuente"))
    return {"id": pid, "nombre": p.get("nombre", pid), "estado": p.get("estado"), "fuente": p.get("fuente"),
            "fuente_nombre": n["nombre"] if n else None, "fuente_donde": n.get("donde") if n else None,
            "fuente_verificacion": " ".join(n["verificacion"].split()) if n else None,
            "referencia": p.get("referencia"), "nota": (p.get("nota") or "").strip(), "activo": pid == activo}


def comparar(nombre: str, config: dict | None = None) -> dict:
    """Los valores de cada fuente lado a lado. Para cada criterio y fuente: {dato: no_consta | no_exigido | exigido, spec}."""
    cfg = config or cargar_config()
    b = _bloque(nombre, cfg)
    activo = perfil_activo(cfg)
    criterios: dict[str, dict] = {}
    for c in _criterios_del_bloque(b):
        fila = {}
        for pid, p in _perfiles(b).items():
            cs = _efectivos(p.get("criterios"))
            if c not in cs:
                fila[pid] = {"dato": DATO_NO_CONSTA, "spec": None}
            elif cs[c] is None:
                fila[pid] = {"dato": DATO_NO_EXIGIDO, "spec": None, "fuente": p.get("fuente"), "referencia": p.get("referencia")}
            else:
                fila[pid] = {"dato": "exigido", "spec": cs[c], "fuente": p.get("fuente"), "referencia": p.get("referencia")}
        criterios[c] = fila
    return {"bloque": nombre, "tipo": b.get("tipo"), "perfil_activo": activo, "decision": decision_activa(cfg),
            "perfiles": [_meta(pid, p, activo) for pid, p in _perfiles(b).items()], "criterios": criterios}


def _numero(campo: str, valor) -> float | None:
    if valor is None:
        return None
    if isinstance(valor, bool) or not isinstance(valor, (int, float, str)):
        raise ValueError(f"'{campo}' debe ser un número, no {type(valor).__name__}")
    try:
        x = float(valor)
    except ValueError:
        raise ValueError(f"'{campo}' debe ser un número, llegó {valor!r}") from None
    if math.isnan(x):
        return None                                    # un vacío no es un valor
    if math.isinf(x):
        raise ValueError(f"'{campo}' no puede ser infinito")
    if campo.endswith(_PORCENTAJES_SUFIJOS) and not 0 <= x <= 100:
        raise ValueError(f"'{campo}' es un porcentaje y debe estar entre 0 y 100, llegó {x:g}")
    return x


def _normalizar_muestra(muestra: dict, validos: set[str]) -> dict[str, float]:
    desconocidos = sorted(set(muestra) - validos)
    if desconocidos:
        raise ValueError(f"Campos desconocidos en la muestra: {desconocidos}. Válidos: {sorted(validos)}")
    m = {k: _numero(k, v) for k, v in muestra.items()}
    m = {k: v for k, v in m.items() if v is not None}
    if "n4_pasa" in m and "n4_retenido" not in m:
        m["n4_retenido"] = 100 - m["n4_pasa"]
    elif "n4_retenido" in m and "n4_pasa" not in m:
        m["n4_pasa"] = 100 - m["n4_retenido"]
    elif "n4_pasa" in m and "n4_retenido" in m and not math.isclose(m["n4_pasa"] + m["n4_retenido"], 100, abs_tol=1e-6):
        raise ValueError("n4_pasa y n4_retenido no suman 100")
    return m


def _cumple(valor: float, spec: dict) -> tuple[bool, str]:
    lo, hi = spec.get("min"), spec.get("max")
    ok = True
    if lo is not None:
        ok = ok and (valor >= lo if spec.get("incluye_min", True) else valor > lo)
    if hi is not None:
        ok = ok and (valor <= hi if spec.get("incluye_max", True) else valor < hi)
    partes = []
    if lo is not None:
        partes.append(f"{'≥' if spec.get('incluye_min', True) else '>'} {lo:g}")
    if hi is not None:
        partes.append(f"{'≤' if spec.get('incluye_max', True) else '<'} {hi:g}")
    return ok, " y ".join(partes)


def _veredicto(filas: list[dict]) -> str:
    resultados = [f["resultado"] for f in filas]
    if NO_CUMPLE in resultados:
        return NO_CUMPLE
    if DATO_SIN_DATO in resultados:
        return "incompleto"                            # nada falla, pero faltan datos de la muestra que esta fuente exige
    if CUMPLE in resultados:
        return CUMPLE
    return "sin_criterios"


def evaluar(nombre: str, muestra: dict, config: dict | None = None) -> dict:
    """Evalúa una muestra (p. ej. un banco de préstamo) contra TODAS las fuentes del bloque. No elige ganadora.

    `muestra`: {ll, ip, cbr, n200_pasa, n4_pasa | n4_retenido, desgaste_la, p50mm_pasa}; los que falten quedan «sin_dato».
    Veredicto por fuente: no_cumple | incompleto | cumple | sin_criterios.
    """
    cfg = config or cargar_config()
    b = _bloque(nombre, cfg)
    if b.get("tipo") != "aceptacion":
        raise ValueError(f"El bloque '{nombre}' compara parámetros de ejecución; no tiene criterios de aceptación para evaluar una muestra")
    criterios = _criterios_del_bloque(b)
    m = _normalizar_muestra(muestra, set(criterios) | {"n4_pasa", "n4_retenido"})
    activo = perfil_activo(cfg)
    perfiles = []
    for pid, p in _perfiles(b).items():
        cs = _efectivos(p.get("criterios"))
        cita = {"fuente": p.get("fuente"), "referencia": p.get("referencia")}
        filas = []
        for c in criterios:
            if c not in cs:
                filas.append({"criterio": c, "resultado": DATO_NO_CONSTA})
            elif cs[c] is None:
                filas.append({"criterio": c, "resultado": DATO_NO_EXIGIDO, **cita})
            elif c not in m:
                filas.append({"criterio": c, "resultado": DATO_SIN_DATO, **cita})
            else:
                ok, regla = _cumple(m[c], cs[c])
                fila = {"criterio": c, "resultado": CUMPLE if ok else NO_CUMPLE, "valor": m[c], "regla": regla, **cita}
                if cs[c].get("equivale"):
                    fila["equivale"] = cs[c]["equivale"]
                filas.append(fila)
        perfiles.append({**_meta(pid, p, activo), "veredicto": _veredicto(filas), "criterios": filas})
    veredictos = {p["id"]: p["veredicto"] for p in perfiles}
    return {"bloque": nombre, "perfil_activo": activo, "decision": decision_activa(cfg), "resultado_activo": _resultado_activo(perfiles, activo),
            "muestra": m, "perfiles": perfiles, "veredictos": veredictos, "coinciden": len(set(veredictos.values())) == 1}


def _resultado_activo(perfiles: list[dict], activo: str | None) -> dict | None:
    """Resultado principal según la fuente que la ingeniera eligió, con su cita, y cuáles otras fuentes lo contradicen. None si no ha elegido."""
    a = next((p for p in perfiles if p["id"] == activo), None)
    if a is None:
        return None
    return {"perfil": a["id"], "nombre": a["nombre"], "veredicto": a["veredicto"], "fuente": a["fuente"], "fuente_nombre": a["fuente_nombre"],
            "referencia": a["referencia"],
            "discrepan": [{"perfil": p["id"], "veredicto": p["veredicto"], "fuente": p["fuente"], "referencia": p["referencia"]}
                          for p in perfiles if p["id"] != activo and p["veredicto"] != a["veredicto"]]}


def problemas(config: dict | None = None) -> list[str]:
    """Errores de integridad: fuente activa que no existe, perfiles sin criterios o con claves de criterio mal escritas."""
    cfg = config or cargar_config()
    out: list[str] = []
    ids = {pid for b in _bloques(cfg).values() for pid in _perfiles(b)}
    act = perfil_activo(cfg)
    if act is not None and act not in ids:
        out.append(f"perfil_activo.valor '{act}' no existe en ningún bloque. Hay: {sorted(ids)}")
    for nombre, b in _bloques(cfg).items():
        if b.get("tipo") not in ("aceptacion", "parametros"):
            out.append(f"{nombre}: tipo inválido '{b.get('tipo')}'")
        if not _perfiles(b):
            out.append(f"{nombre}: no tiene perfiles")
        for pid, p in _perfiles(b).items():
            if not p.get("criterios"):
                out.append(f"{nombre}.{pid}: no tiene criterios")
            if not (p.get("referencia") or "").strip():
                out.append(f"{nombre}.{pid}: falta `referencia` (documento, edición, sección y página): todo valor lleva su fuente")
            if not p.get("fuente"):
                out.append(f"{nombre}.{pid}: falta `fuente`")
            if "n4_pasa" in (p.get("criterios") or {}) and "n4_retenido" in (p.get("criterios") or {}):
                out.append(f"{nombre}.{pid}: tiene n4_pasa y n4_retenido a la vez; son el mismo criterio, dejar uno")
            for c, spec in (p.get("criterios") or {}).items():
                if b.get("tipo") == "aceptacion" and spec is not None:
                    if not isinstance(spec, dict) or ("min" not in spec and "max" not in spec):
                        out.append(f"{nombre}.{pid}.{c}: un criterio de aceptación necesita min y/o max (o null si la fuente no lo exige)")
                    elif spec.get("min") is not None and spec.get("max") is not None and spec["min"] > spec["max"]:
                        out.append(f"{nombre}.{pid}.{c}: min mayor que max")
    return out
