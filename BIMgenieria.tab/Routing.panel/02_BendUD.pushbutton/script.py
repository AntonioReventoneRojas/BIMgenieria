# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Bend\nUp/Down"
__doc__ = """
====== How to =====
1. Click the button and choose Up or Down.
2. Click an open-ended conduit, cable tray, pipe or duct,
   near the end where the bend should be created.

The command creates a vertical segment (global Z) at the selected
open end and joins it with an elbow fitting.

====== Parameters =====
DROP_LENGTH_MM: length of the new segment (default 1000 mm).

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
#              Title changed to two lines.
# Previous   - v1.0 Single-file version (backup in _backup/).

#========OVERVIEW========
# What this script does (quick reminder):
#   1. Ask the user for Up or Down.
#   2. Ask the user to click a conduit / cable tray / pipe / duct.
#   3. Find the open (unconnected) connector closest to the click.
#   4. Create a 1000 mm VERTICAL segment (global Z, +/-) from that connector
#      and join it with an elbow fitting
#      (pyrevitmep.mepcreate.create_elbow_segment).
# Unlike Bend Left/Right, no direction maths is needed: the new segment
# always goes straight up or down. For other angles use Bend Angle.
# Library helpers never show UI; this script catches their exceptions
# and reports them with forms.alert.

#========IMPORTS========
# Revit API
from Autodesk.Revit.DB import XYZ
from Autodesk.Revit.UI.Selection import ObjectType

# pyRevit
from pyrevit import revit, forms

# pyrevitmep (BIMgenieria.extension/lib)
from pyrevitmep.meputils import get_open_connector_closest_to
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
DROP_LENGTH_MM   = 1000.0
DROP_LENGTH_FEET = DROP_LENGTH_MM / 304.8


#========UTILITY FUNCTIONS========
def cancel_script(message="Operation cancelled."):
    # Show a message and stop the script (exitscript raises SystemExit).
    forms.alert(message, exitscript=True)


def ask_direction():
    """Keep the CommandSwitchWindow open until Up, Down or Cancel."""
    # show() returns None when the window is closed without a choice;
    # looping prevents an accidental cancel. Only "Cancel" exits.
    selection = None
    while selection is None:
        selection = forms.CommandSwitchWindow.show(
            ["Up", "Down", "Cancel"],
            message="Select bend direction:"
        )
        if selection == "Cancel":
            cancel_script()
    return selection


def pick_element():
    """Pick one element and validate it is a conduit, cable tray, pipe or duct."""
    with forms.WarningBar(
        title="Select a conduit, cable tray, pipe or duct near an open end"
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


#========MAIN FUNCTION========
def main():
    # 1. User input: direction and element.
    direction = ask_direction()
    source, picked_point = pick_element()

    # 2. Open end closest to the click (None if every end is connected).
    source_connector = get_open_connector_closest_to(source, picked_point)
    if not source_connector:
        cancel_script("The selected element has no unconnected end.")

    # 3. End point: connector origin moved along global Z (+ up, - down).
    vertical_value = DROP_LENGTH_FEET if direction == "Up" else -DROP_LENGTH_FEET
    end_point = source_connector.Origin.Add(XYZ(0, 0, vertical_value))

    # 4. Create segment + elbow in one transaction group. The lib raises
    #    exceptions; they are translated into user messages here.
    try:
        create_elbow_segment(
            doc, source, source_connector, end_point,
            name="Create {} Bend".format(direction)
        )
    except UnsupportedElementError:
        cancel_script("The selected element type is not supported.")
    except NoOpenConnectorError:
        cancel_script("Could not resolve the connectors.")
    except ElbowCreationError as error:
        cancel_script(
            "Could not create the elbow fitting.\n\n"
            "Details:\n{}".format(error)
        )


if __name__ == "__main__":
    main()
