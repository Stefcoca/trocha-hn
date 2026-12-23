"""Construye el paquete de campo para QField: GeoPackage + proyecto QGIS con los formularios.

NO se ejecuta con el Python del proyecto sino con el de QGIS (necesita `qgis.core`). Lo llama `scripts/campo_exportar.py`; a mano:

  "C:\\Program Files\\QGIS 3.34.13\\bin\\python-qgis-ltr.bat" scripts/qgis_campo_proyecto.py <entrada.json> <carpeta_salida>

`entrada.json` lo escribe campo_exportar.py: {"caso", "tramos_geojson", "listas"}. Las listas salen de config/ (nada inventado aquí).

Qué queda en la carpeta de salida:
  campo.gpkg          tramos (solo lectura) + inspecciones (puntos) + danos (tabla hija) + mediciones (puntos)
  campo_<caso>.qgz    proyecto con formularios, listas, restricciones y valores por defecto

Todo lo que el formulario rellena solo (tramo, km, superficie) son expresiones de QGIS: verificarlas en el celular (docs/17).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from osgeo import ogr, osr
from qgis.core import (Qgis, QgsApplication, QgsAttributeEditorContainer, QgsAttributeEditorField, QgsAttributeEditorRelation,
                       QgsCoordinateReferenceSystem, QgsDefaultValue, QgsEditFormConfig, QgsEditorWidgetSetup, QgsFieldConstraints,
                       QgsProject, QgsRelation, QgsVectorLayer)

ogr.UseExceptions()

# Distancia máxima (grados, la capa está en EPSG:4326) para asignar un punto a un tramo: ~0.0003° ≈ 33 m.
# Más allá, el tramo queda vacío y la persona lo elige a mano (más honesto que asignar el equivocado).
MAX_DIST_GRADOS = 0.0003
TRAMO_CERCANO = f"array_to_string(overlay_nearest('tramos', \"tramo_id\", limit:=1, max_distance:={MAX_DIST_GRADOS}))"


def crear_gpkg(ruta: Path, tramos_geojson: str) -> None:
    if ruta.exists():
        ruta.unlink()
    drv = ogr.GetDriverByName("GPKG")
    ds = drv.CreateDataSource(str(ruta))
    wgs = osr.SpatialReference()
    wgs.ImportFromEPSG(4326)
    wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)

    # tramos: copia tal cual del GeoJSON exportado por la app
    src = ogr.Open(tramos_geojson)
    lsrc = src.GetLayer(0)
    ltr = ds.CreateLayer("tramos", srs=wgs, geom_type=ogr.wkbLineString)
    for i in range(lsrc.GetLayerDefn().GetFieldCount()):
        ltr.CreateField(lsrc.GetLayerDefn().GetFieldDefn(i))
    for f in lsrc:
        nf = ogr.Feature(ltr.GetLayerDefn())
        nf.SetFrom(f)
        ltr.CreateFeature(nf)

    def capa(nombre, geom, campos):
        lyr = ds.CreateLayer(nombre, srs=wgs if geom != ogr.wkbNone else None, geom_type=geom)
        for n, t in campos:
            lyr.CreateField(ogr.FieldDefn(n, t))
        return lyr

    S, R, I, D = ogr.OFTString, ogr.OFTReal, ogr.OFTInteger, ogr.OFTDate
    capa("inspecciones", ogr.wkbPoint, [
        ("tramo_id", S), ("inspeccion_id", S), ("carretera_id", S), ("km_ini", R), ("km_fin", R), ("fecha", D),
        ("superficie", S), ("metodo", S), ("condicion", S), ("lluvia_reciente", S), ("lluvia_mm", R),
        ("espesor_grava_cm", R), ("alcantarillas_requeridas", I), ("observacion", S), ("foto", S)])
    capa("danos", ogr.wkbNone, [
        ("inspeccion_id", S), ("tipo", S), ("severidad", S), ("extension_pct", R), ("observacion", S), ("foto", S)])
    capa("mediciones", ogr.wkbPoint, [
        ("carretera_id", S), ("km", R), ("fecha", D), ("medicion", S), ("valor", R), ("unidad", S), ("observacion", S), ("foto", S)])
    ds = None


def valuemap(pares):
    return QgsEditorWidgetSetup("ValueMap", {"map": [{etq: val} for val, etq in pares]})


def configurar_campo(capa, nombre, alias=None, widget=None, defecto=None, obligatorio=False, unico=False, expresion=None, al_editar=False):
    i = capa.fields().indexFromName(nombre)
    assert i >= 0, f"{capa.name()}.{nombre} no existe"
    if alias:
        capa.setFieldAlias(i, alias)
    if widget is not None:
        capa.setEditorWidgetSetup(i, widget)
    if defecto:
        capa.setDefaultValueDefinition(i, QgsDefaultValue(defecto, al_editar))
    if obligatorio:
        capa.setFieldConstraint(i, QgsFieldConstraints.ConstraintNotNull, QgsFieldConstraints.ConstraintStrengthHard)
    if unico:
        capa.setFieldConstraint(i, QgsFieldConstraints.ConstraintUnique, QgsFieldConstraints.ConstraintStrengthHard)
    if expresion:
        capa.setConstraintExpression(i, expresion[0], expresion[1])


def foto(carpeta="DCIM"):
    return QgsEditorWidgetSetup("ExternalResource", {"DocumentViewer": 1, "FileWidget": True, "FileWidgetButton": True,
                                                    "RelativeStorage": 1, "DefaultRoot": carpeta, "StorageMode": 0})


def distribuir(capa, campos, relacion=None):
    """Formulario en un solo bloque, en el orden dado; si hay relación, la lista de hijos va al final."""
    cfg = capa.editFormConfig()
    cfg.clearTabs()
    cfg.setLayout(Qgis.AttributeFormLayout.DragAndDrop)
    raiz = cfg.invisibleRootContainer()
    raiz.clear()
    for n in campos:
        raiz.addChildElement(QgsAttributeEditorField(n, capa.fields().indexFromName(n), raiz))
    if relacion is not None:
        er = QgsAttributeEditorRelation(relacion, raiz)
        raiz.addChildElement(er)
    capa.setEditFormConfig(cfg)


def construir(entrada: dict, salida: Path) -> Path:
    salida.mkdir(parents=True, exist_ok=True)
    gpkg = salida / "campo.gpkg"
    crear_gpkg(gpkg, entrada["tramos_geojson"])
    L = entrada["listas"]

    QgsApplication.setPrefixPath(str(Path(sys.executable).resolve().parent.parent), True)
    app = QgsApplication([], False)
    app.initQgis()
    try:
        proy = QgsProject.instance()
        proy.clear()
        proy.setFilePathStorage(Qgis.FilePathType.Relative)
        proy.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
        proy.setTitle(f"Campo · {entrada['caso']}")

        capas = {}
        for nombre in ("tramos", "inspecciones", "danos", "mediciones"):
            lyr = QgsVectorLayer(f"{gpkg.as_posix()}|layername={nombre}", nombre, "ogr")
            assert lyr.isValid(), f"no abre la capa {nombre}"
            proy.addMapLayer(lyr)
            capas[nombre] = lyr
        tr, ins, dan, med = (capas[n] for n in ("tramos", "inspecciones", "danos", "mediciones"))

        # ---------- tramos: solo lectura, referencia para ubicarse ----------
        tr.setReadOnly(True)
        tr.setDisplayExpression('"tramo_id"')

        # ---------- inspecciones ----------
        def del_tramo(campo):   # valor del tramo elegido, para rellenar el resto
            return f"attribute(get_feature('tramos','tramo_id',\"tramo_id\"),'{campo}')"

        sup = [(s, s.replace("_", " ")) for s in L["superficies"]]
        configurar_campo(ins, "tramo_id", "Tramo",
                         QgsEditorWidgetSetup("ValueRelation", {"Layer": tr.id(), "Key": "tramo_id", "Value": "tramo_id",
                                                                 "AllowNull": True, "AllowMulti": False, "OrderByValue": True, "UseCompleter": True}),
                         defecto=TRAMO_CERCANO,
                         obligatorio=True)
        configurar_campo(ins, "inspeccion_id", "Código de inspección", defecto="'INS-' || format_date(now(),'yyyyMMdd') || '-' || " + TRAMO_CERCANO,
                         obligatorio=True, unico=True)
        configurar_campo(ins, "carretera_id", "Carretera", defecto=del_tramo("carretera_id"), obligatorio=True, al_editar=True)
        configurar_campo(ins, "km_ini", "Km inicio", defecto=del_tramo("km_ini"), obligatorio=True, al_editar=True)
        configurar_campo(ins, "km_fin", "Km fin", defecto=del_tramo("km_fin"), obligatorio=True, al_editar=True,
                         expresion=('"km_fin" > "km_ini"', "km_fin debe ser mayor que km_ini"))
        configurar_campo(ins, "fecha", "Fecha", QgsEditorWidgetSetup("DateTime", {"display_format": "yyyy-MM-dd", "field_format": "yyyy-MM-dd",
                                                                                  "calendar_popup": True, "allow_null": False}),
                         defecto="to_date(now())", obligatorio=True)
        configurar_campo(ins, "superficie", "Superficie", valuemap(sup), defecto=del_tramo("superficie"), obligatorio=True)
        configurar_campo(ins, "metodo", "Método", valuemap([(m, m.replace("_", " ")) for m in L["metodos"]]), defecto="'visual'", obligatorio=True)
        configurar_campo(ins, "condicion", "Condición del día", valuemap([(c, c) for c in L["condiciones"]]))
        configurar_campo(ins, "lluvia_reciente", "¿Llovió recientemente?", valuemap([("si", "sí"), ("no", "no")]))
        configurar_campo(ins, "lluvia_mm", "Lluvia aproximada (mm), si se sabe",
                         QgsEditorWidgetSetup("Range", {"Min": 0.0, "Max": 1000.0, "Step": 1.0, "Style": "SpinBox", "AllowNull": True}))
        configurar_campo(ins, "espesor_grava_cm", "Espesor de grava (cm), MEDIDO",
                         QgsEditorWidgetSetup("Range", {"Min": 0.0, "Max": 100.0, "Step": 0.5, "Style": "SpinBox", "AllowNull": True}))
        configurar_campo(ins, "alcantarillas_requeridas", "Alcantarillas nuevas o a reemplazar",
                         QgsEditorWidgetSetup("Range", {"Min": 0, "Max": 50, "Step": 1, "Style": "SpinBox", "AllowNull": True}))
        configurar_campo(ins, "observacion", "Observaciones", QgsEditorWidgetSetup("TextEdit", {"IsMultiline": True}))
        configurar_campo(ins, "foto", "Foto del tramo", foto())

        # ---------- daños (tabla hija) ----------
        tipos = {}
        for s in ("no_pavimentada", "pavimentada"):                  # la primera etiqueta que aparece manda
            for k, nombre in L["tipos_danos"][s].items():
                tipos.setdefault(k, nombre if s == "no_pavimentada" else f"{nombre} (pavimentada)")
        configurar_campo(dan, "inspeccion_id", "Inspección", obligatorio=True)
        configurar_campo(dan, "tipo", "Tipo de daño", valuemap(list(tipos.items())), obligatorio=True)
        configurar_campo(dan, "severidad", "Severidad", valuemap([(s, s) for s in L["severidades"]]), obligatorio=True)
        configurar_campo(dan, "extension_pct", "% de la longitud inspeccionada afectada",
                         QgsEditorWidgetSetup("Range", {"Min": 0.0, "Max": 100.0, "Step": 1.0, "Style": "SpinBox", "AllowNull": False}),
                         obligatorio=True, expresion=('"extension_pct" >= 0 AND "extension_pct" <= 100', "debe estar entre 0 y 100"))
        configurar_campo(dan, "observacion", "Observaciones", QgsEditorWidgetSetup("TextEdit", {"IsMultiline": True}))
        configurar_campo(dan, "foto", "Foto del daño", foto())
        dan.setDisplayExpression("\"tipo\" || ' · ' || \"severidad\" || ' · ' || \"extension_pct\" || ' %'")

        rel = QgsRelation()
        rel.setId("danos_de_inspeccion")
        rel.setName("Daños")
        rel.setReferencingLayer(dan.id())
        rel.setReferencedLayer(ins.id())
        rel.addFieldPair("inspeccion_id", "inspeccion_id")
        rel.setStrength(QgsRelation.RelationStrength.Composition)
        assert rel.isValid(), rel.validationError()
        proy.relationManager().addRelation(rel)

        distribuir(ins, ["tramo_id", "inspeccion_id", "carretera_id", "km_ini", "km_fin", "fecha", "superficie", "metodo", "condicion",
                         "lluvia_reciente", "lluvia_mm", "espesor_grava_cm", "alcantarillas_requeridas", "observacion", "foto"], rel)
        distribuir(dan, ["inspeccion_id", "tipo", "severidad", "extension_pct", "observacion", "foto"])

        # ---------- mediciones (docs/11 §2.4) ----------
        configurar_campo(med, "carretera_id", "Carretera",
                         defecto="array_to_string(overlay_nearest('tramos', \"carretera_id\", limit:=1, max_distance:=%s))" % MAX_DIST_GRADOS)
        configurar_campo(med, "km", "Km desde el origen", QgsEditorWidgetSetup("Range", {"Min": 0.0, "Max": 500.0, "Step": 0.01, "Style": "SpinBox", "AllowNull": True}))
        configurar_campo(med, "fecha", "Fecha", QgsEditorWidgetSetup("DateTime", {"display_format": "yyyy-MM-dd", "field_format": "yyyy-MM-dd",
                                                                                  "calendar_popup": True, "allow_null": False}),
                         defecto="to_date(now())", obligatorio=True)
        configurar_campo(med, "medicion", "Qué se mide", valuemap(list(L["mediciones"].items())), obligatorio=True)
        configurar_campo(med, "valor", "Valor", QgsEditorWidgetSetup("TextEdit", {"IsMultiline": False}))
        configurar_campo(med, "unidad", "Unidad (m, cm, %, unidades…)")
        configurar_campo(med, "observacion", "Descripción", QgsEditorWidgetSetup("TextEdit", {"IsMultiline": True}))
        configurar_campo(med, "foto", "Foto", foto())
        distribuir(med, ["medicion", "valor", "unidad", "carretera_id", "km", "fecha", "observacion", "foto"])

        # ---------- orden de capas y guardado ----------
        raiz = proy.layerTreeRoot()
        for n in ("mediciones", "inspecciones", "tramos"):           # lo editable arriba
            nodo = raiz.findLayer(capas[n].id())
            clon = nodo.clone()
            raiz.insertChildNode(0, clon)
            raiz.removeChildNode(nodo)
        ruta = salida / f"campo_{entrada['caso']}.qgz"
        ok = proy.write(str(ruta))
        assert ok, proy.error()
        return ruta
    finally:
        app.exitQgis()


if __name__ == "__main__":
    ent = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(construir(ent, Path(sys.argv[2])))
