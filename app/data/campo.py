"""Flujo de campo (QField): listas del formulario y validación de lo que vuelve del celular.

Las listas de tipos de daño, severidad, condición y superficie se leen de `config/` (condicion.yaml, evidencia.yaml): el formulario
no inventa valores. Lo único que vive aquí es el catálogo de mediciones de campo de `docs/11` §2.4, que es una lista de etiquetas del
formulario y no un parámetro de ingeniería.

`convertir()` toma las tablas `inspecciones` y `danos` que devuelve QField y produce los dos CSV que lee la app
(`docs/11` §2.3). Valida y NO corrige: lo que no cuadra se informa como error y no se escribe.
"""
from __future__ import annotations

import pandas as pd

SUPERFICIES = ("pavimentada", "no_pavimentada")
METODOS = ("visual", "modelo_vision", "mixto")      # docs/11 §2.3; en campo solo «visual»
SEVERIDADES_META = {"estado", "fuente", "nota"}     # claves de factor_severidad que no son niveles

# docs/11 §2.4: mediciones que la app aún no lee pero que el motor de escenarios va a necesitar.
MEDICIONES = {
    "ancho_calzada": "Ancho real de la calzada",
    "espesor_rodadura": "Espesor de capa de rodadura / balasto",
    "pendiente_transversal": "Pendiente transversal (bombeo)",
    "cuneta_salida_agua": "Estado de cunetas y salidas de agua",
    "alcantarilla": "Alcantarilla (cantidad, diámetro, estado, obstrucción)",
    "cruce_quebrada": "Cruce de quebrada (vado, badén)",
    "erosion_talud": "Erosión, cárcava o talud inestable",
    "material_superficial": "Material superficial y suelo",
    "evento_anterior": "Punto de deslave o corte anterior",
}

COLS_INSPECCIONES = ["inspeccion_id", "carretera_id", "km_ini", "km_fin", "fecha", "superficie", "metodo",
                     "espesor_grava_cm", "alcantarillas_requeridas"]
COLS_DANOS = ["inspeccion_id", "tipo", "severidad", "extension_pct"]


def listas(cfg: dict) -> dict:
    """Valores válidos del formulario, tomados de la configuración vigente."""
    cond = cfg["condicion"]
    tipos = {sup: {k: v["nombre"] for k, v in cond[sup]["danos"].items()} for sup in SUPERFICIES}
    niveles = [k for k in cond["factor_severidad"] if k not in SEVERIDADES_META]
    return {
        "superficies": list(SUPERFICIES),
        "metodos": list(METODOS),
        "tipos_danos": tipos,
        "severidades": niveles,
        "condiciones": list(cfg["evidencia"]["registro"]["condiciones_validas"]),
        "mediciones": dict(MEDICIONES),
    }


def _fecha(valor) -> str | None:
    f = pd.to_datetime(valor, errors="coerce")
    return None if pd.isna(f) else f.strftime("%Y-%m-%d")


def convertir(inspecciones: pd.DataFrame, danos: pd.DataFrame, cfg: dict) -> dict:
    """Valida las tablas de QField y devuelve {'inspecciones','danos','errores','avisos'}.

    Si hay errores, `inspecciones` y `danos` salen vacíos: no se escribe nada a medias.
    """
    lst = listas(cfg)
    errores: list[str] = []
    avisos: list[str] = []
    ins = inspecciones.copy()
    dan = danos.copy()

    for col in COLS_INSPECCIONES[:7]:
        if col not in ins.columns:
            errores.append(f"inspecciones: falta la columna «{col}»")
    for col in COLS_DANOS:
        if col not in dan.columns:
            errores.append(f"danos: falta la columna «{col}»")
    if errores:
        return {"inspecciones": pd.DataFrame(columns=COLS_INSPECCIONES), "danos": pd.DataFrame(columns=COLS_DANOS),
                "errores": errores, "avisos": avisos}

    for col in ("espesor_grava_cm", "alcantarillas_requeridas"):
        if col not in ins.columns:
            ins[col] = pd.NA
    ins["fecha"] = ins["fecha"].map(_fecha)

    for i, f in ins.iterrows():
        etq = f"inspección «{f['inspeccion_id']}»" if not pd.isna(f["inspeccion_id"]) and str(f["inspeccion_id"]).strip() else f"inspecciones fila {i + 1}"
        if pd.isna(f["inspeccion_id"]) or not str(f["inspeccion_id"]).strip():
            errores.append(f"{etq}: sin inspeccion_id")
        if pd.isna(f["carretera_id"]) or not str(f["carretera_id"]).strip():
            errores.append(f"{etq}: sin carretera_id")
        ki, kf = pd.to_numeric(f["km_ini"], errors="coerce"), pd.to_numeric(f["km_fin"], errors="coerce")
        if pd.isna(ki) or pd.isna(kf) or not ki < kf:
            errores.append(f"{etq}: km_ini y km_fin deben ser números con km_ini < km_fin")
        if f["fecha"] is None:
            errores.append(f"{etq}: fecha inválida o vacía")
        if f["superficie"] not in lst["superficies"]:
            errores.append(f"{etq}: superficie «{f['superficie']}» no es {' ni '.join(lst['superficies'])}")
        if f["metodo"] not in lst["metodos"]:
            errores.append(f"{etq}: metodo «{f['metodo']}» no es uno de {lst['metodos']}")
    repetidas = ins["inspeccion_id"].dropna()[ins["inspeccion_id"].dropna().duplicated()].unique()
    for r in repetidas:
        errores.append(f"inspeccion_id repetido: «{r}»")

    sup_de = dict(zip(ins["inspeccion_id"], ins["superficie"]))
    for i, f in dan.iterrows():
        etq = f"danos fila {i + 1} ({f['inspeccion_id']})"
        if f["inspeccion_id"] not in sup_de:
            errores.append(f"{etq}: la inspección no existe en la tabla de inspecciones (daño huérfano)")
            continue
        sup = sup_de[f["inspeccion_id"]]
        if sup in lst["tipos_danos"] and f["tipo"] not in lst["tipos_danos"][sup]:
            errores.append(f"{etq}: tipo «{f['tipo']}» no existe para superficie {sup}")
        if f["severidad"] not in lst["severidades"]:
            errores.append(f"{etq}: severidad «{f['severidad']}» no es una de {lst['severidades']}")
        ext = pd.to_numeric(f["extension_pct"], errors="coerce")
        if pd.isna(ext) or not 0 <= ext <= 100:
            errores.append(f"{etq}: extension_pct debe estar entre 0 y 100")

    sin_danos = sorted(set(ins["inspeccion_id"].dropna()) - set(dan["inspeccion_id"].dropna()))
    if sin_danos:
        avisos.append(f"{len(sin_danos)} inspección(es) sin ningún daño registrado (se leen como tramo sin daños): {', '.join(sin_danos[:5])}"
                      + (" …" if len(sin_danos) > 5 else ""))
    dup_fecha = ins.duplicated(subset=["carretera_id", "km_ini", "km_fin", "fecha"], keep=False)
    if dup_fecha.any():
        avisos.append("hay más de una inspección del mismo rango y fecha (docs/11: una por tramo y fecha)")

    if errores:
        return {"inspecciones": pd.DataFrame(columns=COLS_INSPECCIONES), "danos": pd.DataFrame(columns=COLS_DANOS),
                "errores": errores, "avisos": avisos}
    return {"inspecciones": ins[COLS_INSPECCIONES].reset_index(drop=True),
            "danos": dan[COLS_DANOS].reset_index(drop=True), "errores": [], "avisos": avisos}
