# -*- coding: utf-8 -*-
__title__= "Min\nBox" #Name of the button displayed in Revit UI
__doc__= """ 
A pyRevit script to inspect parameters of selected elements, organized by category.
""" #Description of the button displayed in Revit UI

# pyRevit Extra MetaTags (optional)
__author__= "Antonio Rojas"


import clr
clr.AddReference('RevitAPI')
clr.AddReference('RevitAPIUI')
from Autodesk.Revit.DB import *

# Get current document and active view
doc = __revit__.ActiveUIDocument.Document
view = doc.ActiveView

# Check if Section Box is enabled in the view
if not view.IsSectionBoxActive:
    exit()

# Get the section box (crop box)
section_box = view.GetSectionBox()

# Get the current bounding box
current_min = section_box.Min
current_max = section_box.Max

# Convert 50cm to feet (Revit internal units)
expansion = 50 / 30.48  # 50cm = 1.64042 feet

# Calculate new bounding box coordinates (expand 50cm in all axes)
new_min = XYZ(
    current_min.X + expansion,
    current_min.Y + expansion,
    current_min.Z + expansion
)

new_max = XYZ(
    current_max.X - expansion,
    current_max.Y - expansion,
    current_max.Z - expansion
)

# Create new bounding box
new_bbox = BoundingBoxXYZ()
new_bbox.Min = new_min
new_bbox.Max = new_max
new_bbox.Transform = section_box.Transform

# Start transaction and modify the section box
t = Transaction(doc, "Expand Section Box")
t.Start()
view.SetSectionBox(new_bbox)
t.Commit()