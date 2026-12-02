# -*- coding: utf-8 -*-
__title__= "Max\nBox" #Name of the button displayed in Revit UI
__doc__= """ 
""" #Description of the button displayed in Revit UI

# pyRevit Extra MetaTags (optional)
__author__= "Antonio Rojas"


import clr
clr.AddReference('RevitAPI')
clr.AddReference('RevitAPIUI')
from Autodesk.Revit.DB import *



# Obtener documento y vista activa
doc = __revit__.ActiveUIDocument.Document
view = doc.ActiveView


# Salir si la vista no tiene sección activa
if not view.IsSectionBoxActive:
    script.exit()

# Caja actual
section_box = view.GetSectionBox()
min_pt, max_pt = section_box.Min, section_box.Max

# 50 cm en pies (Revit trabaja en pies)
expansion = 50.0 / 30.48  

# Crear nueva caja expandida
new_bbox = BoundingBoxXYZ()
new_bbox.Min = XYZ(min_pt.X - expansion,
                   min_pt.Y - expansion,
                   min_pt.Z - expansion)
new_bbox.Max = XYZ(max_pt.X + expansion,
                   max_pt.Y + expansion,
                   max_pt.Z + expansion)
new_bbox.Transform = section_box.Transform

# Transacción para modificar
with Transaction(doc, "Expandir Section Box") as t:
    t.Start()
    view.SetSectionBox(new_bbox)
    t.Commit()
