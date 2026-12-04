# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Modify\nCrop View"
__doc__ = """
Modifies the crop view of the active Revit view using a selection box drawn by the user.

====== How to =====
1. Activate a view in Revit (plan, section, etc.).
2. Run the command from pyRevit.
3. Draw a selection box over the desired area.
4. The crop view will automatically adjust to the selected box.

====== Parameters =====
- Active View: Active view in the document.
- Selection Box: Selection box created by the user.
- Crop Region: Enabled and made visible if it is not already.

Author: Ing. Arq. Antonio Rojas
"""
__author__ = "Antonio Rojas"


#========IMPORTS========
from pyrevit import revit, DB, UI, forms
from pyrevit.framework import List
from Autodesk.Revit.UI.Selection import Selection

#========UTILITY FUNCTIONS========
def is_crop_view_active(view):
    """
    Checks whether the crop view is active in the view.

    Args:
        view: The Revit view to check

    Returns:
        bool: True if the crop view is active, False otherwise
    """
    try:
        return view.CropBoxActive
    except:
        return False

def activate_crop_view(view):
    """
    Tries to activate the crop view in the view.

    Args:
        view: The Revit view in which to activate the crop view

    Returns:
        bool: True if it could be activated, False otherwise
    """
    try:
        with revit.Transaction("Activate Crop View"):
            view.CropBoxActive = False
        return True
    except Exception as e:
        print("Error activating crop view: {}".format(str(e)))
        return False

def is_crop_region_visible(view):
    """
    Checks whether the crop region is visible in the view.

    Args:
        view: The Revit view to check

    Returns:
        bool: True if the crop region is visible, False otherwise
    """
    try:
        return view.CropBoxVisible
    except:
        return False

def activate_crop_region_visible(view):
    """
    Turns on the visibility of the crop region in the view.

    Args:
        view: The Revit view in which to turn on visibility

    Returns:
        bool: True if it could be activated, False otherwise
    """
    try:
        with revit.Transaction("Activate Crop Region Visible"):
            view.CropBoxVisible = True
        return True
    except Exception as e:
        print("Error activating crop region visibility: {}".format(str(e)))
        return False

def get_user_selection():
    """
    Prompts the user to make a selection with a selection window.

    Returns:
        tuple: (min_point, max_point) of the selection or (None, None) if cancelled
    """
    try:
        selection_style = UI.Selection.PickBoxStyle.Crossing
        selected_box = revit.uidoc.Selection.PickBox(
            selection_style,
            "Drag a selection box over the desired area"
        )

        return selected_box.Min, selected_box.Max
    except Exception as e:
        print("Selection error: {}".format(str(e)))
        return None, None

def modify_crop_view(view, min_point, max_point):
    """
    Modifies the crop view of the view with the user's selection points.

    Args:
        view: The Revit view to modify
        min_point: Minimum point of the selection
        max_point: Maximum point of the selection

    Returns:
        bool: True if modified successfully, False otherwise
    """
    try:
        # Create the new crop shape
        crop_manager = view.GetCropRegionShapeManager()

        # Create a list of points to define the rectangle
        points = List[DB.XYZ]()

        # Define the 4 points of the rectangle clockwise
        points.Add(DB.XYZ(min_point.X, min_point.Y, 0))
        points.Add(DB.XYZ(max_point.X, min_point.Y, 0))
        points.Add(DB.XYZ(max_point.X, max_point.Y, 0))
        points.Add(DB.XYZ(min_point.X, max_point.Y, 0))

        # Create the rectangle lines
        lines = List[DB.Curve]()
        for i in range(len(points)):
            start_point = points[i]
            end_point = points[(i + 1) % len(points)]
            line = DB.Line.CreateBound(start_point, end_point)
            lines.Add(line)

        # Create the curve loop
        curve_loop = DB.CurveLoop.Create(lines)

        # Apply the new crop shape - pass the CurveLoop directly
        crop_manager.SetCropShape(curve_loop)

        return True

    except Exception as e:
        print("Error modifying crop view: {}".format(str(e)))
        return False


#========MAIN FUNCTION========
def main():
    """
    Main function of the script.
    """
    # Get the active view
    active_view = revit.doc.ActiveView

    if not active_view:
        forms.alert("There is no active view.", title="Error")
        return

    # print("Active view: {}".format(active_view.Name))

    # Check whether the crop view is active
    if not is_crop_view_active(active_view):
        if not activate_crop_view(active_view):
            forms.alert("Could not activate the crop view in this view.", title="Error")
            return

    # Check whether the crop region is visible
    if not is_crop_region_visible(active_view):
        if not activate_crop_region_visible(active_view):
            forms.alert("Could not activate the crop region visibility.", title="Error")
            return

    # Ask the user to make the selection
    min_point, max_point = get_user_selection()

    if min_point is None or max_point is None:
        return

    # Modify the crop view with the user's selection
    with revit.Transaction("Apply New Crop View"):
        if not modify_crop_view(active_view, min_point, max_point):
            forms.alert("Error modifying the crop view.", title="Error")

if __name__ == "__main__":
    main()
