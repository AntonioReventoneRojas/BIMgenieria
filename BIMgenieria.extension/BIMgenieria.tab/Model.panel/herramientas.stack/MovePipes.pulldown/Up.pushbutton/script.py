# -*- coding: utf-8 -*-
from pyrevit import script
from Autodesk.Revit.DB import *
from Autodesk.Revit.UI import *

doc = __revit__.ActiveUIDocument.Document
uidoc = __revit__.ActiveUIDocument

# Conversión de 2 cm a internal units (pies)
cm_to_feet = 0.0656168

# Obtener preselección
selection_ids = uidoc.Selection.GetElementIds()
if not selection_ids:
    TaskDialog.Show("Error", "No hay elementos preseleccionados. Selecciona al menos uno.")
    script.exit()

elements = [doc.GetElement(eid) for eid in selection_ids]

# Iniciar transacción
t = Transaction(doc, "Offset Elevation Parameters")
t.Start()

for el in elements:
    cat = el.Category
    if not cat:
        continue
    cat_name = cat.Name

    # Fittings
    if cat_name in ["Conduit Fittings", "Pipe Fittings", "Duct Fittings"]:
        param = el.LookupParameter("Elevation From Level")
        if param and param.StorageType == StorageType.Double:
            val = param.AsDouble()
            new_val = val + cm_to_feet
            param.Set(new_val)

    # System elements
    elif cat_name in ["Conduits", "Pipes", "Ducts"]:
        param = el.LookupParameter("Middle Centerline Elevation")
        if param and param.StorageType == StorageType.Double:
            val = param.AsDouble()
            new_val = val + cm_to_feet
            param.Set(new_val)

t.Commit()
