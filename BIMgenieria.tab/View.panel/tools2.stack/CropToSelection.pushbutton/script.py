# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Section Box 2D"
__doc__ = """ 
Modifies the crop of the plan view to fit the location
of the selected elements, similar to how a section box works.
Does not use functions: linear code.
====== How to =====
Select elements in an active plan view and run the tool.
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
# Access to the application and documents
uiapp = __revit__.Application        # UIApplication
uidoc = __revit__.ActiveUIDocument   # UIDocument
doc   = uidoc.Document               # Document
view  = doc.ActiveView               # Active View

# Check that it is a croppable plan view
if view.ViewType != DB.ViewType.FloorPlan or not view.GetCropRegionShapeManager().CanHaveShape:
    forms.alert( "The active view is not a valid plan view for cropping.", title="Error", cancel = " True")


# Get element selection
sel_ids = uidoc.Selection.GetElementIds()
if not sel_ids:
    raise Exception("No elements selected.")

# Calculate the enclosing box of all element BoundingBoxes in model coordinates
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

# Define the four points of the plan crop region (keeping the view Z)
z = view.ViewDirection.IsZeroLength() and 0 or view.CropBox.Max.Z  # uses the high Z of the existing crop if any
p1 = XYZ(min_x, min_y, z)
p2 = XYZ(max_x, min_y, z)
p3 = XYZ(max_x, max_y, z)
p4 = XYZ(min_x, max_y, z)

# Create a rectangular CurveLoop
loop = CurveLoop.Create([
    Line.CreateBound(p1, p2),
    Line.CreateBound(p2, p3),
    Line.CreateBound(p3, p4),
    Line.CreateBound(p4, p1),
])

# Start transaction and apply new crop
t = Transaction(doc, "Fit crop to selection")
t.Start()

# Activate and show the crop region
view.CropBoxVisible = True
view.CropBoxActive  = True

# Assign the new shape (CurveLoop, not list)
crsm = view.GetCropRegionShapeManager()
crsm.SetCropShape(loop)

t.Commit()

