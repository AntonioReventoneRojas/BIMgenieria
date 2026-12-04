# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Zoom to Selection"
__doc__ = """ 
Version 1.0
Description:
Zoom view to selected objects. 
Only works with model views like, floor plans, 
sections, elevations.
It works with model elements and text notes. 

====== How to =====
1. Select one or more elements in the active model view.
2. Run the script.
3. The view will zoom and center on the selected elements.

====== Parameters =====
- Selection: Any model element or text note inside an active model view.
- Margin: Fixed offset (1 m) added around the bounding box for better visibility.

====== To Do =====
- Handle views on sheets, schedules and other
2D elements.

Author: Ing. Arq. Antonio Rojas
"""
__author__ = "Antonio Rojas"


import clr

clr.AddReference('RevitAPI')
clr.AddReference('RevitAPIUI')
from Autodesk.Revit.DB import *
from Autodesk.Revit.UI import *

doc = __revit__.ActiveUIDocument.Document
uidoc = __revit__.ActiveUIDocument

# Get the selected elements
selection = [doc.GetElement(elId) for elId in uidoc.Selection.GetElementIds()]

if not selection:
    TaskDialog.Show("Error", "No elements selected. Please select at least one element.")
else:
    # Create a list to store the points of the selected elements
    points = []

    # Get the points of the selected elements
    for element in selection:
        if isinstance(element, TextNote):
            # For TextNote, use its location point
            location = element.Coord
            points.extend([location, location])  # Add twice to create a minimal "bounding box"
        else:
            # For other elements, try to get their bounding box
            bbox = element.get_BoundingBox(None)
            if bbox:
                points.extend([bbox.Min, bbox.Max])

    if points:
        # Create a bounding box that encloses all the points
        min_point = XYZ(min(p.X for p in points), min(p.Y for p in points), min(p.Z for p in points))
        max_point = XYZ(max(p.X for p in points), max(p.Y for p in points), max(p.Z for p in points))

        # Add a small margin to the bounding box
        margin = 3  # Units in feet, adjust as needed
        min_point = XYZ(min_point.X - margin, min_point.Y - margin, min_point.Z - margin)
        max_point = XYZ(max_point.X + margin, max_point.Y + margin, max_point.Z + margin)

        # Zoom to the bounding box
        uidoc.GetOpenUIViews()[0].ZoomAndCenterRectangle(min_point, max_point)

    else:
        TaskDialog.Show("Error", "Could not get location information for the selected elements.")