# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Connect Routing"
__doc__ = """
====== How to =====
Select first element (conduit, cable tray, pipe or duct) near the free end.
Select second element of the same category near the free end.
Select the offset angle.
The script creates a segment between both free ends and connects
each end with an elbow fitting.

====== Parameters =====
Uses the same type, level, system and size from the first selected element.
Both elements must be the same category and parallel.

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
# 2026-12-02 - Removed zombie code (unused ask_angle / get_free_connector, duplicated imports,
#              unused imports, debug print, dead cancel check). Applied lib script template.
# 2026-12-02 - Now works with all MEP curves (Conduit, CableTray, Pipe, Duct) using
#              pyrevitmep.mepcreate helpers (is_supported_mep_element, create_mep_segment,
#              copy_mep_size, connect_with_elbow). Lib exceptions are reported here.

#========IMPORTS========
# Python
import math

# Revit API
from Autodesk.Revit.DB import Line
from Autodesk.Revit.UI.Selection import ObjectType

# pyRevit
from pyrevit import revit, forms, script

# BIMgenieria lib
from pyrevitmep.meputils import get_connector_manager, get_connector_closest_to
from pyrevitmep.mepcreate import (
    is_supported_mep_element,
    create_mep_segment,
    copy_mep_size,
    connect_with_elbow,
    UnsupportedElementError,
    NoOpenConnectorError,
    ElbowCreationError,
)


#========VARIABLES========
doc    = revit.doc                          # type: Document
uidoc  = revit.uidoc

ANGLE_OPTIONS = ["10", "22", "30", "45", "60", "Custom", "Cancel"]


#========UTILITY FUNCTIONS========
def cancel_script(message):
    forms.alert(message, exitscript=True)


def get_connector_at_point(element, point):
    """Get the connector of an element closest to a picked point."""
    connector_manager = get_connector_manager(element)
    return get_connector_closest_to(connector_manager.Connectors, point)


def get_element_curve(element):
    """Return the Location.Curve of an MEP element."""
    location = element.Location

    if not location:
        cancel_script("Could not get element location.")

    curve = location.Curve

    if not curve:
        cancel_script("Could not get element curve.")

    return curve


def get_element_direction(element):
    """Return normalized direction of an MEP element curve."""
    curve = get_element_curve(element)
    direction = curve.GetEndPoint(1) - curve.GetEndPoint(0)

    if direction.GetLength() <= 0.0001:
        cancel_script("Element has invalid length.")

    return direction.Normalize()


def get_aligned_direction(reference_direction, direction_to_align):
    """Return direction_to_align oriented like reference_direction."""
    if reference_direction.DotProduct(direction_to_align) < 0:
        return direction_to_align.Multiply(-1)

    return direction_to_align


def validate_parallel_elements(first_element, second_element):
    """Validate that two elements are parallel enough for this offset logic."""
    first_direction = get_element_direction(first_element)
    second_direction = get_element_direction(second_element)

    if abs(first_direction.DotProduct(second_direction)) < 0.99:
        cancel_script(
            "Selected elements are not parallel enough for an angle-based offset."
        )


def move_element_end_to_point(element, original_point, new_point):
    """
    Move the element endpoint closest to original_point to new_point.

    Needed because the selected angle changes the real point where the new
    diagonal segment must connect to the second element.
    """
    curve = get_element_curve(element)

    start_point = curve.GetEndPoint(0)
    end_point = curve.GetEndPoint(1)

    if start_point.DistanceTo(original_point) <= end_point.DistanceTo(original_point):
        new_start_point = new_point
        new_end_point = end_point
    else:
        new_start_point = start_point
        new_end_point = new_point

    if new_start_point.DistanceTo(new_end_point) <= 0.0001:
        cancel_script("Adjusted element length is too short.")

    element.Location.Curve = Line.CreateBound(new_start_point, new_end_point)


def calculate_angle_adjusted_second_point(
    first_element,
    second_element,
    first_point,
    second_point,
    angle_deg
):
    """
    Calculate the adjusted second connection point so the new segment
    is created at the selected angle.

    Formula: run = offset / tan(angle)
    The adjusted point is placed on the axis of the second element.
    """
    angle_rad = math.radians(angle_deg)

    first_direction = get_element_direction(first_element)
    second_direction = get_element_direction(second_element)
    second_direction = get_aligned_direction(first_direction, second_direction)

    delta = second_point - first_point

    current_parallel_distance = delta.DotProduct(second_direction)
    current_parallel_vector = second_direction.Multiply(current_parallel_distance)

    perpendicular_vector = delta - current_parallel_vector
    offset_distance = perpendicular_vector.GetLength()

    if offset_distance <= 0.0001:
        cancel_script(
            "The selected element endpoints do not have enough perpendicular offset."
        )

    required_parallel_distance = offset_distance / math.tan(angle_rad)

    if current_parallel_distance < 0:
        required_parallel_distance = -required_parallel_distance

    return (
        first_point
        + perpendicular_vector
        + second_direction.Multiply(required_parallel_distance)
    )


#========MAIN FUNCTION========

# 1. FIRST ELEMENT
with forms.WarningBar(title="Pick first element near the endpoint to connect"):
    first_reference = uidoc.Selection.PickObject(ObjectType.Element)

first_element = doc.GetElement(first_reference.ElementId)

if not first_element:
    cancel_script("No first element was selected.")

if not is_supported_mep_element(first_element):
    cancel_script("First element must be a conduit, cable tray, pipe or duct.")

first_connector = get_connector_at_point(first_element, first_reference.GlobalPoint)

if not first_connector:
    cancel_script("Could not find connector closest to first picked point.")

if first_connector.IsConnected:
    cancel_script("The closest connector on the first element is already connected.")

first_point = first_connector.Origin


# 2. SECOND ELEMENT
with forms.WarningBar(title="Pick second element near the endpoint to connect"):
    second_reference = uidoc.Selection.PickObject(ObjectType.Element)

second_element = doc.GetElement(second_reference.ElementId)

if not second_element:
    cancel_script("No second element was selected.")

if not is_supported_mep_element(second_element):
    cancel_script("Second element must be a conduit, cable tray, pipe or duct.")

if type(first_element) != type(second_element):
    cancel_script("Both elements must be the same category.")

if first_element.Id == second_element.Id:
    cancel_script("Select two different elements.")

second_connector = get_connector_at_point(second_element, second_reference.GlobalPoint)

if not second_connector:
    cancel_script("Could not find connector closest to second picked point.")

if second_connector.IsConnected:
    cancel_script("The closest connector on the second element is already connected.")

second_point = second_connector.Origin

validate_parallel_elements(first_element, second_element)


# 3. OFFSET ANGLE
# None (window closed unexpectedly) -> show the window again.
# "Cancel" -> exit the script. Any valid option -> continue.
selected_option = None
while selected_option is None:
    selected_option = forms.CommandSwitchWindow.show(
        ANGLE_OPTIONS,
        message="Select the offset angle:"
    )

if selected_option == "Cancel":
    script.exit()

if selected_option == "Custom":
    angle_str = forms.ask_for_string(
        default="45",
        prompt="Enter the angle in degrees:",
        title="Offset"
    )

    if not angle_str:
        cancel_script("Operation cancelled.")

    try:
        angle_deg = float(angle_str.replace(",", "."))
    except ValueError:
        cancel_script("Invalid angle.")
else:
    angle_deg = float(selected_option)

if angle_deg <= 0 or angle_deg >= 90:
    cancel_script("The angle must be greater than 0 and less than 90.")


# 4. CREATE AND CONNECT
adjusted_second_point = calculate_angle_adjusted_second_point(
    first_element,
    second_element,
    first_point,
    second_point,
    angle_deg
)

# Lib helpers raise exceptions; the transaction rolls back and the error is shown after.
try:
    with revit.Transaction("Create angled offset and connect fittings"):
        move_element_end_to_point(second_element, second_point, adjusted_second_point)
        doc.Regenerate()

        new_element = create_mep_segment(doc, first_element, first_point, adjusted_second_point)
        copy_mep_size(first_element, new_element)
        doc.Regenerate()

        connect_with_elbow(doc, first_element, new_element, first_point)
        doc.Regenerate()

        connect_with_elbow(doc, second_element, new_element, adjusted_second_point)

except (UnsupportedElementError, NoOpenConnectorError, ElbowCreationError) as error:
    cancel_script(
        "Could not complete the connection. No changes were made.\n\n"
        "Possible causes:\n"
        "- There is no compatible routing/fitting preference for this angle.\n"
        "- The type does not allow this connection.\n"
        "- The geometry or orientation is not valid.\n\n"
        "Details:\n{}".format(str(error))
    )
