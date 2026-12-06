# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Y Axis"
__doc__ = """
====== Description =====
Rotates the selected elements 90 degrees around the global Y axis. The pivot point is the origin of each element (or the center of its bounding box in the active view when it has no transform).

====== How to =====
Select one or more elements in the model and click the button.

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
import math
from pyrevit import revit, forms, script
from Autodesk.Revit.DB import (
    Line,
    XYZ,
    ElementTransformUtils,
    Transaction
)

#========MAIN SCRIPT========

# --- Define document and UI document ---
doc = revit.doc
uidoc = revit.uidoc

# --- User parameters ---
grados = 90      # Angle in degrees
basis_map = {
    "X Axis": XYZ.BasisX,
    "Y Axis": XYZ.BasisY,
    "Z Axis": XYZ.BasisZ
}

selected_axis = "Y Axis"

# If there is no axis, exit
if not selected_axis:
    script.exit()

# Look up the basis vector in basis_map using the exact key
basis_vec = basis_map.get(selected_axis, XYZ.BasisZ)

# --- Convert to radians ---
angulo_rad = math.radians(grados)

# --- Get current selection ---
sel_ids = uidoc.Selection.GetElementIds()
if not sel_ids:
    forms.alert("No elements selected.")
    script.exit()

# --- Start transaction and rotate ---
t = Transaction(doc, "Rotate selection around Y axis")
t.Start()
for el_id in sel_ids:
    el = doc.GetElement(el_id)
    # Pivot point (origin)
    try:
        origin = el.GetTransform().Origin
    except:
        # If it has no Transform, use the center of its BoundingBox in the active view
        bb = el.get_BoundingBox(doc.ActiveView)
        origin = (bb.Min + bb.Max) / 2
    # Define the axis line through that origin
    axis_line = Line.CreateBound(origin, origin + basis_vec)
    # Rotate the element
    ElementTransformUtils.RotateElement(doc, el_id, axis_line, angulo_rad)
t.Commit()
