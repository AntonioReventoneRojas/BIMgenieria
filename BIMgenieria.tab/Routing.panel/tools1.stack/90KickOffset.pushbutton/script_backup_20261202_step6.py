# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "90 Kick Offset"
__doc__ = """
====== How to =====
Pick first MEP curve (conduit, cable tray, pipe or duct) near endpoint.
Pick second MEP curve of the same category near endpoint.
Select kick angle.
The script trims/extends both picked ends and creates a sloped kick
between the first and the second element at 90 degrees in plan.

====== Parameters =====
Angle: greater than 0 and up to 90 degrees.
       90 creates a vertical kick (two 90 degree elbows); not available with a vertical element.
Elements: two horizontals perpendicular in plan, or one horizontal + one vertical
          in the same vertical plane (picks in any order).
       Standard angles are listed in STANDARD_ANGLES (VARIABLES section).

Author: Ing. Arq. Antonio Rojas
"""

#========CHANGELOG========
# 2026-12-02 - Removed dead code (is_almost_equal, get_other_endpoint, get_angle_degrees).
# 2026-12-02 - Applied script template (SCRIPT INFO / IMPORTS / VARIABLES / ...).
# 2026-12-02 - Helpers moved to lib: get_line_intersection_2d, connect_with_elbow
#              (mepcreate), create_mep_segment + copy_mep_size replace create_conduit_like,
#              get_connector_closest_to (meputils) replaces both local connector helpers.
# 2026-12-02 - Removed cancel_script, flatten_*, validations and direction helpers (inline in main).
# 2026-12-02 - Angles now come from STANDARD_ANGLES (10, 22, 30, 45, 60, 90).
# 2026-12-02 - Single transaction kept (one undo); Regenerate reduced from 3 to 2.
# 2026-12-02 - Esc during a pick now exits quietly; library errors roll back the transaction.
# 2026-12-02 - Angle window loops until a valid answer; new "Cancel" option ends the script.
# 2026-12-02 - Horizontal + vertical supported (picks in any order; horizontal is always "first").
#              90 degrees blocked in that case. Two verticals -> use the vertical offset tool.
# 2026-12-02 - Works for all MEP curves (conduit, cable tray, pipe, duct) via is_supported_mep_element (mepcreate).
#              Both picks must be the same category; Revit routing preferences decide the elbow fitting.



#========IMPORTS========
import math

from Autodesk.Revit.DB import XYZ, Line
from Autodesk.Revit.Exceptions import OperationCanceledException
from Autodesk.Revit.UI.Selection import ObjectType

#pyRevit
from pyrevit import forms, revit, script

#Library (BIMgenieria.extension/lib/pyrevitmep)
from pyrevitmep.meputils import get_connector_manager, get_connector_closest_to
from pyrevitmep.mepcreate import (
    create_mep_segment,
    is_supported_mep_element,
    copy_mep_size,
    connect_with_elbow,
    get_line_intersection_2d,
    NoOpenConnectorError,
    ElbowCreationError,
)

#========VARIABLES========
doc    = __revit__.ActiveUIDocument.Document #type:Document
uidoc  = __revit__.ActiveUIDocument
app    = __revit__.Application               # __revit__ is internal pyRevit variable
output = script.get_output()

# Standard kick angles (degrees). Edit this list to add/remove options.
STANDARD_ANGLES = [10, 22, 30, 45, 60, 90]

# Feet. Used for "same elevation" and "zero length" checks.
TOL = 0.0001

#========UTILITY FUNCTIONS========

def flat(point):
    """Project a point/vector to plan (Z = 0)."""
    return XYZ(point.X, point.Y, 0.0)


def get_point_on_same_side(reference_point, center_point, direction, distance, elevation):
    """Point at 'distance' from center_point along 'direction', on the same side
    as reference_point, placed at 'elevation'."""
    reference_vector = flat(reference_point) - flat(center_point)

    if reference_vector.GetLength() < TOL:
        candidate = flat(center_point) - direction.Multiply(distance)
    else:
        side_value = reference_vector.DotProduct(direction)

        if side_value >= 0:
            candidate = flat(center_point) + direction.Multiply(distance)
        else:
            candidate = flat(center_point) - direction.Multiply(distance)

    return XYZ(candidate.X, candidate.Y, elevation)


def move_element_end_to_point(element, old_endpoint, new_endpoint):
    """Move the end of the element closest to old_endpoint to new_endpoint."""
    curve = element.Location.Curve
    start = curve.GetEndPoint(0)
    end = curve.GetEndPoint(1)

    if start.DistanceTo(old_endpoint) <= end.DistanceTo(old_endpoint):
        element.Location.Curve = Line.CreateBound(new_endpoint, end)
    else:
        element.Location.Curve = Line.CreateBound(start, new_endpoint)


def calculate_kick_points(first_start, first_direction, second_start, second_direction,
                          first_point, second_point, angle_deg):
    """Return (adjusted_first_point, adjusted_second_point) for the kick segment.

    second_direction is None when the second element is vertical."""
    if second_direction is None:
        # Second element is vertical: its XY is the corner point.
        intersection_2d = flat(second_point)
    else:
        intersection_2d = get_line_intersection_2d(
            flat(first_start),
            first_direction,
            flat(second_start),
            second_direction
        )

    if not intersection_2d:
        forms.alert("Could not calculate intersection in plan.", exitscript=True)

    delta_z = second_point.Z - first_point.Z

    if abs(delta_z) < TOL:
        forms.alert(
            "Both selected connectors are at the same elevation. Kick offset is not needed.",
            exitscript=True
        )

    # At 90 degrees the kick is vertical, so there is no horizontal run.
    if angle_deg >= 90:
        horizontal_run = 0.0
    else:
        horizontal_run = abs(delta_z) / math.tan(math.radians(angle_deg))

    intersection_at_second_elevation = XYZ(
        intersection_2d.X,
        intersection_2d.Y,
        second_point.Z
    )

    adjusted_first_point = get_point_on_same_side(
        first_point,
        intersection_at_second_elevation,
        first_direction,
        horizontal_run,
        first_point.Z
    )

    adjusted_second_point = intersection_at_second_elevation

    if adjusted_first_point.DistanceTo(adjusted_second_point) < 0.01:
        forms.alert("Calculated kick segment is too short.", exitscript=True)

    return adjusted_first_point, adjusted_second_point


#========MAIN FUNCTION========

# ---- 1. First element ----
try:
    with forms.WarningBar(title="Pick first element near the endpoint to connect"):
        first_reference = uidoc.Selection.PickObject(ObjectType.Element)
except OperationCanceledException:
    script.exit()

first_element = doc.GetElement(first_reference.ElementId)

if not is_supported_mep_element(first_element):
    forms.alert("First element is not a conduit, cable tray, pipe or duct.", exitscript=True)

# Closest connector to the pick. It must be free, otherwise we would trim a connected end.
first_connector = get_connector_closest_to(
    get_connector_manager(first_element).Connectors,
    first_reference.GlobalPoint
)

if not first_connector:
    forms.alert("Could not find connector closest to first picked point.", exitscript=True)

if first_connector.IsConnected:
    forms.alert("The closest connector on the first element is already connected.", exitscript=True)

first_point = first_connector.Origin


# ---- 2. Second element ----
try:
    with forms.WarningBar(title="Pick second element near the endpoint to connect"):
        second_reference = uidoc.Selection.PickObject(ObjectType.Element)
except OperationCanceledException:
    script.exit()

second_element = doc.GetElement(second_reference.ElementId)

if not is_supported_mep_element(second_element):
    forms.alert("Second element is not a conduit, cable tray, pipe or duct.", exitscript=True)

if first_element.Id == second_element.Id:
    forms.alert("Select two different elements.", exitscript=True)

# The kick and its elbows are built like the first element, so both must be the same category.
if type(first_element) != type(second_element):
    forms.alert("Both elements must be the same category (conduit, cable tray, pipe or duct).", exitscript=True)

second_connector = get_connector_closest_to(
    get_connector_manager(second_element).Connectors,
    second_reference.GlobalPoint
)

if not second_connector:
    forms.alert("Could not find connector closest to second picked point.", exitscript=True)

if second_connector.IsConnected:
    forms.alert("The closest connector on the second element is already connected.", exitscript=True)

second_point = second_connector.Origin


# ---- 3. Validate geometry (read each curve once) ----
first_curve = first_element.Location.Curve
second_curve = second_element.Location.Curve

first_start = first_curve.GetEndPoint(0)
first_end = first_curve.GetEndPoint(1)
second_start = second_curve.GetEndPoint(0)
second_end = second_curve.GetEndPoint(1)

# Vertical = no length in plan.
first_is_vertical = flat(first_end - first_start).GetLength() < 0.01
second_is_vertical = flat(second_end - second_start).GetLength() < 0.01

if first_is_vertical and second_is_vertical:
    forms.alert(
        "Two vertical elements are not supported by this tool. Use the vertical offset tool.",
        exitscript=True
    )

has_vertical = first_is_vertical or second_is_vertical

# Order of the picks does not matter: the horizontal element is always "first".
if first_is_vertical:
    first_element, second_element = second_element, first_element
    first_point, second_point = second_point, first_point
    first_start, second_start = second_start, first_start
    first_end, second_end = second_end, first_end

if abs(first_start.Z - first_end.Z) > 0.01:
    forms.alert("The horizontal element must be level (no slope).", exitscript=True)

first_direction = flat(first_end - first_start).Normalize()

if has_vertical:
    # Horizontal + vertical: both must lie in the same vertical plane,
    # i.e. the horizontal line has to pass through the vertical's XY.
    to_vertical = flat(second_point) - flat(first_start)
    distance_to_axis = abs(to_vertical.X * first_direction.Y - to_vertical.Y * first_direction.X)

    if distance_to_axis > 0.01:
        forms.alert(
            "The vertical element must be in line with the horizontal one (same vertical plane).",
            exitscript=True
        )

    # The vertical must continue AWAY from the kick, otherwise it doubles back over it.
    if second_start.DistanceTo(second_point) <= second_end.DistanceTo(second_point):
        vertical_other_z = second_end.Z
    else:
        vertical_other_z = second_start.Z

    if (vertical_other_z - second_point.Z) * (second_point.Z - first_point.Z) < 0:
        forms.alert(
            "The vertical element extends towards the horizontal one; "
            "the kick would overlap it. Pick the other end of the vertical.",
            exitscript=True
        )

    second_direction = None
else:
    # Horizontal + horizontal: both level and perpendicular in plan.
    if abs(second_start.Z - second_end.Z) > 0.01:
        forms.alert("Both elements must be horizontal or one of them vertical.", exitscript=True)

    second_direction = flat(second_end - second_start).Normalize()

    if abs(first_direction.DotProduct(second_direction)) > 0.01:
        forms.alert("Elements must be perpendicular at 90 degrees in plan.", exitscript=True)


# ---- 4. Angle ----
# The window is shown again until there is a valid answer.
# Closing it without choosing does NOT end the script; only "Cancel" does.
# 90 degrees is not possible with a vertical: the kick would be collinear with it
# and Revit cannot place an elbow between two aligned elements.
available_angles = [a for a in STANDARD_ANGLES if not (has_vertical and a >= 90)]
max_angle = 90 if not has_vertical else 89.99
angle_options = [str(angle) for angle in available_angles] + ["Custom", "Cancel"]
angle_deg = None

while angle_deg is None:
    selected_option = forms.CommandSwitchWindow.show(
        angle_options,
        message="Select the kick offset angle:"
    )

    # Window closed without an answer: ask again.
    if not selected_option:
        continue

    if selected_option == "Cancel":
        script.exit()

    if selected_option == "Custom":
        angle_str = forms.ask_for_string(
            default="45",
            prompt="Enter the angle in degrees:",
            title="MEP Kick Offset"
        )

        # Empty/cancelled input: back to the options window.
        if not angle_str:
            continue

        try:
            angle_deg = float(angle_str.replace(",", "."))
        except ValueError:
            forms.alert("Invalid angle.")
            continue
    else:
        angle_deg = float(selected_option)

    if angle_deg <= 0 or angle_deg > max_angle:
        if has_vertical:
            forms.alert("With a vertical element the angle must be greater than 0 and less than 90.")
        else:
            forms.alert("The angle must be greater than 0 and up to 90.")
        angle_deg = None


# ---- 5. Kick points ----
adjusted_first_point, adjusted_second_point = calculate_kick_points(
    first_start,
    first_direction,
    second_start,
    second_direction,
    first_point,
    second_point,
    angle_deg
)


# ---- 6. Model changes: ONE transaction = ONE undo ----
# Library functions raise on failure; the transaction rolls back and we report it.
try:
    with revit.Transaction("Create 90 degree kick offset", doc=doc):
        move_element_end_to_point(first_element, first_point, adjusted_first_point)

        # The vertical already ends exactly at the kick end; only a horizontal needs trimming.
        if not has_vertical:
            move_element_end_to_point(second_element, second_point, adjusted_second_point)

        kick_element = create_mep_segment(
            doc, first_element, adjusted_first_point, adjusted_second_point
        )
        copy_mep_size(first_element, kick_element)

        # Connectors only update after Regenerate; needed before creating elbows.
        doc.Regenerate()
        connect_with_elbow(doc, first_element, kick_element, adjusted_first_point)

        # Elbow 1 changes the geometry the 2nd elbow reads, so regenerate again.
        doc.Regenerate()
        connect_with_elbow(doc, second_element, kick_element, adjusted_second_point)

except (NoOpenConnectorError, ElbowCreationError) as error:
    forms.alert("Could not create the kick offset:\n{}".format(error), exitscript=True)
