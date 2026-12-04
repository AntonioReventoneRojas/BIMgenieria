# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Conduit 90 Kick Offset"
__doc__ = """
====== How to =====
Pick first conduit near endpoint.
Pick second conduit near endpoint.
Select kick angle.
The script trims/extends both picked conduit ends and creates a sloped kick
between the first conduit and the second conduit at 90 degrees in plan.

====== Parameters =====
Angle: greater than 0 and up to 90 degrees.
       90 creates a vertical kick (two 90 degree elbows).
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



#========IMPORTS========
import math

from Autodesk.Revit.DB import XYZ, Line
from Autodesk.Revit.DB.Electrical import Conduit
from Autodesk.Revit.Exceptions import OperationCanceledException
from Autodesk.Revit.UI.Selection import ObjectType

#pyRevit
from pyrevit import forms, revit, script

#Library (BIMgenieria.extension/lib/pyrevitmep)
from pyrevitmep.meputils import get_connector_manager, get_connector_closest_to
from pyrevitmep.mepcreate import (
    create_mep_segment,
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


def move_conduit_end_to_point(conduit, old_endpoint, new_endpoint):
    """Move the end of the conduit closest to old_endpoint to new_endpoint."""
    curve = conduit.Location.Curve
    start = curve.GetEndPoint(0)
    end = curve.GetEndPoint(1)

    if start.DistanceTo(old_endpoint) <= end.DistanceTo(old_endpoint):
        conduit.Location.Curve = Line.CreateBound(new_endpoint, end)
    else:
        conduit.Location.Curve = Line.CreateBound(start, new_endpoint)


def calculate_kick_points(first_start, first_direction, second_start, second_direction,
                          first_point, second_point, angle_deg):
    """Return (adjusted_first_point, adjusted_second_point) for the kick segment."""
    intersection_2d = get_line_intersection_2d(
        flat(first_start),
        first_direction,
        flat(second_start),
        second_direction
    )

    if not intersection_2d:
        forms.alert("Could not calculate conduit intersection in plan.", exitscript=True)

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

# ---- 1. First conduit ----
try:
    with forms.WarningBar(title="Pick first conduit near the endpoint to connect"):
        first_reference = uidoc.Selection.PickObject(ObjectType.Element)
except OperationCanceledException:
    script.exit()

first_conduit = doc.GetElement(first_reference.ElementId)

if not isinstance(first_conduit, Conduit):
    forms.alert("First selected element is not a conduit.", exitscript=True)

# Closest connector to the pick. It must be free, otherwise we would trim a connected end.
first_connector = get_connector_closest_to(
    get_connector_manager(first_conduit).Connectors,
    first_reference.GlobalPoint
)

if not first_connector:
    forms.alert("Could not find connector closest to first picked point.", exitscript=True)

if first_connector.IsConnected:
    forms.alert("The closest connector on the first conduit is already connected.", exitscript=True)

first_point = first_connector.Origin


# ---- 2. Second conduit ----
try:
    with forms.WarningBar(title="Pick second conduit near the endpoint to connect"):
        second_reference = uidoc.Selection.PickObject(ObjectType.Element)
except OperationCanceledException:
    script.exit()

second_conduit = doc.GetElement(second_reference.ElementId)

if not isinstance(second_conduit, Conduit):
    forms.alert("Second selected element is not a conduit.", exitscript=True)

if first_conduit.Id == second_conduit.Id:
    forms.alert("Select two different conduits.", exitscript=True)

second_connector = get_connector_closest_to(
    get_connector_manager(second_conduit).Connectors,
    second_reference.GlobalPoint
)

if not second_connector:
    forms.alert("Could not find connector closest to second picked point.", exitscript=True)

if second_connector.IsConnected:
    forms.alert("The closest connector on the second conduit is already connected.", exitscript=True)

second_point = second_connector.Origin


# ---- 3. Validate geometry (read each curve once) ----
first_curve = first_conduit.Location.Curve
second_curve = second_conduit.Location.Curve

first_start = first_curve.GetEndPoint(0)
first_end = first_curve.GetEndPoint(1)
second_start = second_curve.GetEndPoint(0)
second_end = second_curve.GetEndPoint(1)

if abs(first_start.Z - first_end.Z) > 0.01:
    forms.alert("First conduit must be horizontal for this version.", exitscript=True)

if abs(second_start.Z - second_end.Z) > 0.01:
    forms.alert("Second conduit must be horizontal for this version.", exitscript=True)

# Unit direction of each conduit in plan.
first_vector = flat(first_end - first_start)
second_vector = flat(second_end - second_start)

if first_vector.GetLength() < TOL or second_vector.GetLength() < TOL:
    forms.alert("Could not read conduit directions.", exitscript=True)

first_direction = first_vector.Normalize()
second_direction = second_vector.Normalize()

if abs(first_direction.DotProduct(second_direction)) > 0.01:
    forms.alert("Conduits must be perpendicular at 90 degrees in plan.", exitscript=True)


# ---- 4. Angle ----
angle_options = [str(angle) for angle in STANDARD_ANGLES] + ["Custom"]

selected_option = forms.CommandSwitchWindow.show(
    angle_options,
    message="Select the kick offset angle:"
)

if not selected_option:
    forms.alert("Operation cancelled.", exitscript=True)

if selected_option == "Custom":
    angle_str = forms.ask_for_string(
        default="45",
        prompt="Enter the angle in degrees:",
        title="Conduit Kick Offset"
    )

    if not angle_str:
        forms.alert("Operation cancelled.", exitscript=True)

    try:
        angle_deg = float(angle_str.replace(",", "."))
    except ValueError:
        forms.alert("Invalid angle.", exitscript=True)
else:
    angle_deg = float(selected_option)

if angle_deg <= 0 or angle_deg > 90:
    forms.alert("The angle must be greater than 0 and up to 90.", exitscript=True)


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
    with revit.Transaction("Create 90 degree conduit kick offset", doc=doc):
        move_conduit_end_to_point(first_conduit, first_point, adjusted_first_point)
        move_conduit_end_to_point(second_conduit, second_point, adjusted_second_point)

        kick_conduit = create_mep_segment(
            doc, first_conduit, adjusted_first_point, adjusted_second_point
        )
        copy_mep_size(first_conduit, kick_conduit)

        # Connectors only update after Regenerate; needed before creating elbows.
        doc.Regenerate()
        connect_with_elbow(doc, first_conduit, kick_conduit, adjusted_first_point)

        # Elbow 1 changes the geometry the 2nd elbow reads, so regenerate again.
        doc.Regenerate()
        connect_with_elbow(doc, second_conduit, kick_conduit, adjusted_second_point)

except (NoOpenConnectorError, ElbowCreationError) as error:
    forms.alert("Could not create the kick offset:\n{}".format(error), exitscript=True)
