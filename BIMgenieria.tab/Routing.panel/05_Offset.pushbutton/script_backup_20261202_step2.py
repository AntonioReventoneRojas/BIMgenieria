# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "MEP\nOffset"
__doc__ = """
EXPERIMENTAL
====== How to =====
1. Pick a conduit, cable tray, pipe or duct near the free end where the offset starts.
2. Select the offset angle.
3. Select whether the offset goes up or down.
4. Enter the Z offset height.
5. The script creates a diagonal segment calculated by hypotenuse and a 1 m
   horizontal segment at the new elevation, joined with elbow fittings.

====== Parameters =====
Works with the MEP categories supported by the lib: conduit, cable tray, pipe and duct.
- Angle
- Vertical Direction
- Offset Z (mm)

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

#========CHANGELOG========
# 2026-12-02 - Applied script template, translated to English, removed dead code.
#              Now works with every category supported by the lib (conduit, cable tray,
#              pipe, duct) instead of conduits only.
#              Helpers moved to lib: get_open_connector_closest_to, get_connector_direction
#              (meputils); create_mep_segment, copy_mep_size, connect_with_elbow,
#              is_supported_mep_element (mepcreate).
#              Removed: local get_open_connectors, get_connector_at_point, copy_conduit_size,
#              create_elbow_between, get_connector_direction and the ask_* / pick_* /
#              create_offset_conduits / main functions (flow is inline in MAIN FUNCTION).
#              The pick now only accepts FREE ends. One transaction (one undo) instead of a
#              TransactionGroup + 2 transactions. Esc / closing a window exits quietly.

#========IMPORTS========
# Revit API
from Autodesk.Revit.DB import XYZ
from Autodesk.Revit.Exceptions import OperationCanceledException
from Autodesk.Revit.UI.Selection import ISelectionFilter, ObjectType

# pyRevit
from pyrevit import revit, forms, script

# BIMgenieria lib
from pyrevitmep.meputils import get_open_connector_closest_to, get_connector_direction
from pyrevitmep.mepcreate import (
    create_mep_segment,
    copy_mep_size,
    connect_with_elbow,
    is_supported_mep_element,
    NoOpenConnectorError,
    ElbowCreationError,
)

import math


#========VARIABLES========
doc   = revit.doc    # type: Document
uidoc = revit.uidoc

# Revit internal units are feet.
MM_TO_FT = 1.0 / 304.8
HORIZONTAL_RUN = 1000.0 * MM_TO_FT    # fixed 1 m segment after the diagonal

ANGLES = ["10", "22", "30", "45", "60", "Custom"]
EPS = 1e-9


#========UTILITY FUNCTIONS========
class MepSelectionFilter(ISelectionFilter):
    """PickObject filter: only the MEP curves supported by the lib."""

    def AllowElement(self, element):
        return is_supported_mep_element(element)

    def AllowReference(self, reference, point):
        return False


#========MAIN FUNCTION========
try:
    #------------------------------
    # INPUT 1: MEP curve and its free end
    #------------------------------
    with forms.WarningBar(title="Select a conduit, cable tray, pipe or duct near the end for the offset"):
        source_ref = uidoc.Selection.PickObject(
            ObjectType.Element,
            MepSelectionFilter(),
            "Select an element near the end where the offset will be created"
        )

    source = doc.GetElement(source_ref.ElementId)

    connector = get_open_connector_closest_to(source, source_ref.GlobalPoint)
    if not connector:
        forms.alert("The selected element has no free end.", exitscript=True)

    # Plan direction of the free end (the offset runs away from the element)
    direction = get_connector_direction(connector)
    if not direction:
        forms.alert("Could not get a valid direction from the connector.", exitscript=True)

    horizontal = XYZ(direction.X, direction.Y, 0.0)
    if horizontal.GetLength() < EPS:
        forms.alert("The selected end is vertical. Select an element with a horizontal end.", exitscript=True)
    horizontal = horizontal.Normalize()

    #------------------------------
    # INPUT 2: angle
    #------------------------------
    angle_option = forms.CommandSwitchWindow.show(ANGLES, message="Select the slope angle:")
    if not angle_option:
        script.exit()

    if angle_option == "Custom":
        angle_str = forms.ask_for_string(
            default="45",
            prompt="Enter the angle in degrees:",
            title="MEP Offset"
        )
        if not angle_str:
            script.exit()

        try:
            angle_deg = float(angle_str.replace(",", "."))
        except ValueError:
            forms.alert("Invalid angle.", exitscript=True)
    else:
        angle_deg = float(angle_option)

    if angle_deg <= 0 or angle_deg >= 90:
        forms.alert("The angle must be greater than 0 and less than 90.", exitscript=True)

    #------------------------------
    # INPUT 3: direction
    #------------------------------
    vertical_mode = forms.CommandSwitchWindow.show(["Up", "Down"], message="Select the vertical direction:")
    if not vertical_mode:
        script.exit()

    #------------------------------
    # INPUT 4: Z offset (mm -> feet)
    #------------------------------
    offset_str = forms.ask_for_string(
        default="300",
        prompt="Enter the Z offset in mm:",
        title="MEP Offset"
    )
    if not offset_str:
        script.exit()

    try:
        offset_z = float(offset_str.replace(",", ".")) * MM_TO_FT
    except ValueError:
        forms.alert("Invalid offset.", exitscript=True)

    if offset_z <= 0:
        forms.alert("The Z offset must be greater than 0.", exitscript=True)

    #------------------------------
    # GEOMETRY
    #------------------------------
    # Right triangle: opposite side = Z offset, hypotenuse = diagonal.
    angle_rad = math.radians(angle_deg)
    diagonal_length = offset_z / math.sin(angle_rad)
    horizontal_run = diagonal_length * math.cos(angle_rad)

    if vertical_mode == "Down":
        offset_z = -offset_z

    start_point = connector.Origin
    diagonal_end = start_point + horizontal * horizontal_run + XYZ(0.0, 0.0, offset_z)
    horizontal_end = diagonal_end + horizontal * HORIZONTAL_RUN

    #------------------------------
    # MODIFY
    #------------------------------
    # One transaction = one undo. Lib errors roll everything back.
    with revit.Transaction("Create MEP Offset"):
        diagonal = create_mep_segment(doc, source, start_point, diagonal_end)
        copy_mep_size(source, diagonal)

        horizontal_segment = create_mep_segment(doc, source, diagonal_end, horizontal_end)
        copy_mep_size(source, horizontal_segment)

        # Connectors only update after Regenerate; needed before creating elbows.
        doc.Regenerate()
        connect_with_elbow(doc, source, diagonal, start_point)

        # Elbow 1 changes the geometry the 2nd elbow reads, so regenerate again.
        doc.Regenerate()
        connect_with_elbow(doc, diagonal, horizontal_segment, diagonal_end)

except OperationCanceledException:
    pass
except (NoOpenConnectorError, ElbowCreationError) as error:
    forms.alert(
        "Could not create the offset:\n{}\n\nCheck routing preferences, type and geometry.".format(error),
        exitscript=True
    )
