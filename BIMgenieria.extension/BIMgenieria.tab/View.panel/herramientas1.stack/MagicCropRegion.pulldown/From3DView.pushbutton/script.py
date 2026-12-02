# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "From 3D"
__doc__ = """ 
Modifica el crop view de una vista en planta seleccionada en Revit, 
utilizando el SectionBox de la vista 3D activa como referencia.

====== How to =====
1. Activa una vista 3D en Revit.
2. Ejecuta el comando desde pyRevit.
3. Selecciona una vista de planta del proyecto.
4. El crop view de esa vista en planta se ajustará al rectángulo definido 
   por el SectionBox de la vista 3D.

====== Parameters =====
- Active 3D View: Vista 3D activa con SectionBox.
- SectionBox: Caja de recorte de la vista 3D.
- Plan View: Vista de planta seleccionada por el usuario.
- Crop Region: Se activa y se hace visible si no lo está.

Author: Ing. Arq. Antonio Rojas
"""
__author__ = "Antonio Rojas"


from Autodesk.Revit.DB import *
from pyrevit import forms
from pyrevit import revit, DB
from System.Collections.Generic import List

doc = __revit__.ActiveUIDocument.Document
uidoc = __revit__.ActiveUIDocument

# 1. Obtener la vista 3D activa
view3d = doc.ActiveView
if not isinstance(view3d, View3D):
    forms.alert("Debe estar en una vista 3D para ejecutar este comando.", exitscript=True)

sectionbox = view3d.GetSectionBox()

# 2. Extraer puntos del SectionBox proyectado al plano XY
min_pt = sectionbox.Min
max_pt = sectionbox.Max

# 3. Seleccionar vista de planta con pyRevit forms
planview = forms.select_views(
    title='Selecciona una vista de planta', 
    multiple = False,
    filterfunc=lambda v: v.ViewType == ViewType.FloorPlan
)

if not planview:
    forms.alert("No se seleccionó ninguna vista de planta.", exitscript=True)


# 4. Modificar el CropShape de la vista en planta
with Transaction(doc, "Modificar Crop Region de Vista en Planta") as t:
    t.Start()
    try:
        crop_manager = planview.GetCropRegionShapeManager()

        # Lista de puntos para el rectángulo en sentido horario
        puntos = List[XYZ]()
        puntos.Add(XYZ(min_pt.X, min_pt.Y, 0))
        puntos.Add(XYZ(max_pt.X, min_pt.Y, 0))
        puntos.Add(XYZ(max_pt.X, max_pt.Y, 0))
        puntos.Add(XYZ(min_pt.X, max_pt.Y, 0))

        # Crear líneas
        lines = List[Curve]()
        for i in range(puntos.Count):
            start_point = puntos[i]
            end_point = puntos[(i + 1) % puntos.Count]
            line = Line.CreateBound(start_point, end_point)
            lines.Add(line)

        # Crear CurveLoop y asignarlo
        curve_loop = CurveLoop.Create(lines)
        crop_manager.SetCropShape(curve_loop)

        planview.CropBoxActive = True
        planview.CropBoxVisible = True

        t.Commit()
        forms.alert("Crop Region actualizado con éxito.")
    except Exception as e:
        t.RollBack()
        forms.alert("Error al modificar crop view: {0}".format(str(e)))
