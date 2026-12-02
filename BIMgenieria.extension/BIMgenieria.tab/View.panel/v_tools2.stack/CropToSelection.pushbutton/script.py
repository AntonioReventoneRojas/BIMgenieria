# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Section Box 2D"
__doc__ = """ 
Modifica el crop de la vista en planta para ajustarse a la ubicación
de los elementos seleccionados, similar al funcionamiento de la section box.
No usa funciones: código lineal.
====== How to =====
Selecciona elementos en una vista en planta activa y ejecuta la herramienta.
====== Parameters =====
Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
from Autodesk.Revit.DB import (
    Transaction, CurveLoop, Line, XYZ, BuiltInParameter
)
from Autodesk.Revit import DB
from pyrevit import forms

#========MAIN SCRIPT========
# Acceso a la aplicación y documentos
uiapp = __revit__.Application        # UIApplication
uidoc = __revit__.ActiveUIDocument   # UIDocument
doc   = uidoc.Document               # Document
view  = doc.ActiveView               # View activa

# Verificar que sea vista en planta cropable
if view.ViewType != DB.ViewType.FloorPlan or not view.GetCropRegionShapeManager().CanHaveShape:
    forms.alert( "La vista activa no es una vista en planta válida para recorte.", title="Error", cancel = " True")


# Obtener selección de elementos
sel_ids = uidoc.Selection.GetElementIds()
if not sel_ids:
    raise Exception("No hay elementos seleccionados.")

# Calcular caja envolvente de todos los BoundingBox de los elementos en coordenadas de modelo
min_x = min_y =  1e9
max_x = max_y = -1e9
for el_id in sel_ids:
    el = doc.GetElement(el_id)
    bb = el.get_BoundingBox(view)
    if bb:
        min_x = min(min_x, bb.Min.X)
        min_y = min(min_y, bb.Min.Y)
        max_x = max(max_x, bb.Max.X)
        max_y = max(max_y, bb.Max.Y)

# Definir los cuatro puntos de la región de corte en planta (manteniendo la Z de la vista)
z = view.ViewDirection.IsZeroLength() and 0 or view.CropBox.Max.Z  # usa la Z alta del crop existente si hay
p1 = XYZ(min_x, min_y, z)
p2 = XYZ(max_x, min_y, z)
p3 = XYZ(max_x, max_y, z)
p4 = XYZ(min_x, max_y, z)

# Crear un CurveLoop rectangular
loop = CurveLoop.Create([
    Line.CreateBound(p1, p2),
    Line.CreateBound(p2, p3),
    Line.CreateBound(p3, p4),
    Line.CreateBound(p4, p1),
])

# Iniciar transacción y aplicar nuevo crop
t = Transaction(doc, "Ajustar crop a selección")
t.Start()

# Activar y mostrar la región de recorte
view.CropBoxVisible = True
view.CropBoxActive  = True

# Asignar la nueva forma (CurveLoop, no lista)
crsm = view.GetCropRegionShapeManager()
crsm.SetCropShape(loop)

t.Commit()

