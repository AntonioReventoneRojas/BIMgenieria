# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Bend\nLeft/Right"
__doc__ = """
====== How to =====
1. Click the button and choose Left or Right.
2. Click an open-ended conduit, cable tray, pipe or duct,
   near the end where the bend should be created.

The command creates a 90-degree bend toward the selected side,
using the selected connector direction as reference.

====== Parameters =====
BEND_LENGTH_MM: length of the new segment (default 1000 mm).

Author: Ing. Arq. Antonio Rojas
"""
#========DEVELOPMENT NOTES========
# 1. Maintain compatibility with IronPython 2.7.
# 2. Keep the script logic primarily in MAIN FUNCTION.
# 3. Avoid unnecessary functions. Use functions for repetitive or reusable logic.
# 4. Avoid creating classes unless strictly necessary.
# 5. Keep the code simple, readable, and easy to modify.
# 6. Prioritize the pyRevit wrapper for transactions, selection, and common operations.
# 7. Use Revit Python Wrapper (RPW) to simplify collectors, parameters, and element handling.
# 8. Use the native Revit API when greater control, flexibility, or advanced operations are required.
# 9. Use pyRevit forms for user interfaces.
# 10. Use pyRevit script and output to display results.
# 11. Avoid importing revit from RPW to prevent conflicts with the pyRevit revit module.
# 12. Avoid unnecessary wrappers when the native Revit API provides an equally simple solution.
# 13. Consult Revit API, pyRevit, and RPW documentation to verify methods, properties, and compatibility.
# 14. lib/pyrevitmep never shows UI: it raises exceptions and this script reports them.

#========CHANGELOG========
# 2026-12-02 - v2.0 Refactor: connector helpers moved to pyrevitmep.meputils,
#              creation helpers moved to pyrevitmep.mepcreate. The lib no longer
#              depends on forms or on script globals; errors are exceptions
#              handled here. Category check replaced by is_supported_mep_element.
# Previous   - v1.0 Single-file version (backup in _backup/).

#========OVERVIEW========
# What this script does (quick reminder):
#   1. Ask the user for Left or Right.
#   2. Ask the user to click a conduit / cable tray / pipe / duct.
#   3. Find the open (unconnected) connector closest to the click.
#   4. Compute a horizontal side direction perpendicular to that connector.
#   5. Create a 1000 mm segment in that direction and join it with an
#      elbow fitting (all done by pyrevitmep.mepcreate.create_elbow_segment).
# Library helpers never show UI; this script catches their exceptions
# and reports them with forms.alert.

#========IMPORTS========
# Revit API
from Autodesk.Revit.DB import XYZ
from Autodesk.Revit.UI.Selection import ObjectType

# pyRevit
from pyrevit import revit, forms

# pyrevitmep (BIMgenieria.extension/lib)
from pyrevitmep.meputils import get_open_connector_closest_to, get_connector_direction
from pyrevitmep.mepcreate import (
    is_supported_mep_element,
    create_elbow_segment,
    UnsupportedElementError,
    NoOpenConnectorError,
    ElbowCreationError,
)


#========VARIABLES========
doc   = revit.doc
uidoc = revit.uidoc

# Revit internal units are feet.
BEND_LENGTH_MM   = 1000.0
BEND_LENGTH_FEET = BEND_LENGTH_MM / 304.8
TOLERANCE        = 1e-6


#========UTILITY FUNCTIONS========
def cancel_script(message="Operation cancelled."):
    # Show a message and stop the script (exitscript raises SystemExit).
    forms.alert(message, exitscript=True)


def ask_side():
    """Keep the CommandSwitchWindow open until Left, Right or Cancel."""
    # show() returns None when the window is closed without a choice;
    # looping prevents an accidental cancel. Only "Cancel" exits.
    selection = None
    while selection is None:
        selection = forms.CommandSwitchWindow.show(
            ["Left", "Right", "Cancel"],
            message="Select bend direction:"
        )
        if selection == "Cancel":
            cancel_script()
    return selection


def pick_element():
    """Pick one element and validate it is a conduit, cable tray, pipe or duct."""
    with forms.WarningBar(
        title="Select an open-ended conduit, cable tray, pipe or duct"
    ):
        try:
            reference = uidoc.Selection.PickObject(
                ObjectType.Element,
                "Select a conduit, cable tray, pipe or duct"
            )
        except Exception:
            cancel_script("Selection cancelled.")

    element = doc.GetElement(reference.ElementId)

    # Any element can be picked; the type is validated afterwards.
    if not element or not is_supported_mep_element(element):
        cancel_script("Select a conduit, cable tray, pipe or duct.")

    # GlobalPoint is the click location; it is used later to decide
    # which end of the element the user meant.
    return element, reference.GlobalPoint


def get_reference_up_direction(forward_direction):
    """Stable Up direction: global Z, or the view orientation if the connector is vertical."""
    global_up = XYZ.BasisZ

    # Dot product close to +/-1 means the connector is (almost) vertical,
    # so global Z cannot be used as "up" (cross product would be ~zero).
    if abs(forward_direction.DotProduct(global_up)) < 0.999:
        return global_up

    # Vertical connector: borrow "up" from the active view, then its
    # "right" direction, whichever is not parallel to the connector.
    active_view = doc.ActiveView

    for attribute in ("UpDirection", "RightDirection"):
        try:
            view_direction = getattr(active_view, attribute)
            if abs(forward_direction.DotProduct(view_direction)) < 0.999:
                return view_direction.Normalize()
        except Exception:
            pass

    # Final fallback.
    return XYZ.BasisY


def get_left_or_right_direction(connector, side):
    """Side direction from the connector direction. Left = Up x Forward, Right = Forward x Up."""
    forward_direction = get_connector_direction(connector)

    if not forward_direction:
        cancel_script("Could not determine the connector direction.")

    up_direction = get_reference_up_direction(forward_direction)

    # Cross products give a vector perpendicular to both inputs.
    # Looking along the connector direction: Up x Forward = Left,
    # Forward x Up = Right.
    if side == "Left":
        side_direction = up_direction.CrossProduct(forward_direction)
    else:
        side_direction = forward_direction.CrossProduct(up_direction)

    if side_direction.GetLength() <= TOLERANCE:
        cancel_script("Could not calculate the left/right direction.")

    return side_direction.Normalize()


#========MAIN FUNCTION========
def main():
    # 1. User input: side and element.
    side = ask_side()
    source, picked_point = pick_element()

    # 2. Open end closest to the click (None if every end is connected).
    source_connector = get_open_connector_closest_to(source, picked_point)
    if not source_connector:
        cancel_script("The selected element has no open connector.")

    # 3. End point of the new segment: connector origin + side vector * length.
    side_direction = get_left_or_right_direction(source_connector, side)
    end_point = source_connector.Origin.Add(side_direction.Multiply(BEND_LENGTH_FEET))

    # 4. Create segment + elbow in one transaction group. The lib raises
    #    exceptions; they are translated into user messages here.
    try:
        create_elbow_segment(
            doc, source, source_connector, end_point,
            name="Create {} Bend".format(side)
        )
    except UnsupportedElementError:
        cancel_script("The selected element type is not supported.")
    except NoOpenConnectorError:
        cancel_script("Could not resolve the connectors.")
    except ElbowCreationError as error:
        cancel_script(
            "Could not create the elbow fitting.\n\n"
            "Possible causes:\n"
            "- The selected element is not routable.\n"
            "- No compatible fitting is available.\n"
            "- The connector direction is invalid.\n\n"
            "Details:\n{}".format(error)
        )


if __name__ == "__main__":
    main()
