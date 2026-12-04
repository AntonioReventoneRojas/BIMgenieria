# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Roll In"
__doc__ = """
====== How to =====
1. Pick the branch pipe (1) near the free end you want to connect.
2. Pick the main pipe (2) on the side where the wye should go.
The script trims/extends the branch to the axis of the main, adds a 90 degree
elbow at its end, drops a pipe from the elbow to the main and connects it with
a 45 degree wye placed on the main. Works in 2D and 3D views.

====== Parameters =====
Elements: two PIPES, both level, perpendicular in plan and NOT coplanar
          (different elevation). The branch free end may be short or long.
Drop:     the pipe between elbow and wye lies in the vertical plane of the main,
          at WYE_ANGLE (45) degrees with the main. Its horizontal run equals
          the elevation difference / tan(WYE_ANGLE).
Side:     the wye is placed on the side of the main where pick 2 was made.
Fittings: Revit routing preferences decide the elbow and the wye family.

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
# 2026-12-02 - Initial version. Math based on 90 Kick Offset (plan intersection, trim/extend
#              of the picked end, one transaction). New lib helpers: split_pipe_at_point,
#              connect_with_tee (mepcreate).

#========IMPORTS========
import math

# Revit API
from Autodesk.Revit.DB import XYZ, Line
from Autodesk.Revit.DB.Plumbing import Pipe
from Autodesk.Revit.Exceptions import OperationCanceledException
from Autodesk.Revit.UI.Selection import ObjectType

# pyRevit
from pyrevit import forms, revit, script

# Library (BIMgenieria.extension/lib/pyrevitmep)
from pyrevitmep.meputils import get_connector_manager, get_connector_closest_to
from pyrevitmep.mepcreate import (
    create_mep_segment,
    copy_mep_size,
    connect_with_elbow,
    connect_with_tee,
    split_pipe_at_point,
    get_line_intersection_2d,
    NoOpenConnectorError,
    ElbowCreationError,
    TeeCreationError,
)

#========VARIABLES========
doc    = __revit__.ActiveUIDocument.Document  # type: Document
uidoc  = __revit__.ActiveUIDocument
output = script.get_output()

# Angle between the drop pipe and the main (degrees). 45 = standard wye.
WYE_ANGLE = 45.0

# Tolerances. Lengths are in feet (Revit internal units).
LEVEL_TOL = 0.01    # ~3 mm. Max Z difference to be "level" / min Z difference to be "not coplanar"
MIN_LENGTH = 0.01   # ~3 mm. Smallest acceptable length after trim / margin from the main ends
DOT_TOL = 0.01      # Dimensionless. Max |dot product| of two directions to be "perpendicular"


#========UTILITY FUNCTIONS========

def flat(point):
    """Project a point/vector to plan (Z = 0)."""
    return XYZ(point.X, point.Y, 0.0)


def move_element_end_to_point(element, old_endpoint, new_endpoint):
    """Move the end of the element closest to old_endpoint to new_endpoint."""
    curve = element.Location.Curve
    start = curve.GetEndPoint(0)
    end = curve.GetEndPoint(1)

    if start.DistanceTo(old_endpoint) <= end.DistanceTo(old_endpoint):
        element.Location.Curve = Line.CreateBound(new_endpoint, end)
    else:
        element.Location.Curve = Line.CreateBound(start, new_endpoint)


#========MAIN FUNCTION========
forms.alert("UNDER CONSTRUCTION", title="Roll In")
script.exit()


# ---- 1. Branch pipe (1) ----
try:
    with forms.WarningBar(title="Pick 1: branch pipe, near the free end to connect"):
        branch_reference = uidoc.Selection.PickObject(ObjectType.Element)
except OperationCanceledException:
    script.exit()

branch = doc.GetElement(branch_reference.ElementId)

if not isinstance(branch, Pipe):
    forms.alert("The first element must be a pipe.", exitscript=True)

# Closest connector to the pick. It must be free, otherwise we would trim a connected end.
branch_connector = get_connector_closest_to(
    get_connector_manager(branch).Connectors,
    branch_reference.GlobalPoint
)

if not branch_connector:
    forms.alert("Could not find connector closest to the first picked point.", exitscript=True)

if branch_connector.IsConnected:
    forms.alert("The closest connector on the branch pipe is already connected.", exitscript=True)

branch_point = branch_connector.Origin


# ---- 2. Main pipe (2) ----
try:
    with forms.WarningBar(title="Pick 2: main pipe, on the side where the wye goes"):
        main_reference = uidoc.Selection.PickObject(ObjectType.Element)
except OperationCanceledException:
    script.exit()

main = doc.GetElement(main_reference.ElementId)

if not isinstance(main, Pipe):
    forms.alert("The second element must be a pipe.", exitscript=True)

if branch.Id == main.Id:
    forms.alert("Select two different pipes.", exitscript=True)


# ---- 3. Validate geometry ----
branch_curve = branch.Location.Curve
main_curve = main.Location.Curve

branch_start = branch_curve.GetEndPoint(0)
branch_end = branch_curve.GetEndPoint(1)
main_start = main_curve.GetEndPoint(0)
main_end = main_curve.GetEndPoint(1)

# Both pipes must be level and have length in plan (no verticals, no slopes).
for pipe_start, pipe_end in ((branch_start, branch_end), (main_start, main_end)):
    if abs(pipe_start.Z - pipe_end.Z) > LEVEL_TOL or flat(pipe_end - pipe_start).GetLength() < LEVEL_TOL:
        forms.alert("Both pipes must be horizontal (level, no slope).", exitscript=True)

branch_direction = flat(branch_end - branch_start).Normalize()
main_direction = flat(main_end - main_start).Normalize()

if abs(branch_direction.DotProduct(main_direction)) > DOT_TOL:
    forms.alert("Pipes must be perpendicular at 90 degrees in plan.", exitscript=True)

branch_z = branch_point.Z
main_z = main_start.Z
delta_z = branch_z - main_z

if abs(delta_z) < LEVEL_TOL:
    forms.alert("Both pipes are at the same elevation (coplanar). Roll In is not needed.", exitscript=True)

# Corner = where both axes cross in plan.
corner = get_line_intersection_2d(
    flat(branch_start), branch_direction,
    flat(main_start), main_direction
)

if not corner:
    forms.alert("Could not calculate intersection in plan.", exitscript=True)


# ---- 4. Roll In points ----
# Elbow point: end of the branch, moved onto the vertical plane of the main.
elbow_point = XYZ(corner.X, corner.Y, branch_z)

# Wye point: on the main, offset along it so the drop makes WYE_ANGLE with the main.
horizontal_run = abs(delta_z) / math.tan(math.radians(WYE_ANGLE))

# Side of the main = side of the second pick, measured from the corner.
side_value = (flat(main_reference.GlobalPoint) - corner).DotProduct(main_direction)
side = 1.0 if side_value >= 0 else -1.0

wye_point = XYZ(
    corner.X + side * horizontal_run * main_direction.X,
    corner.Y + side * horizontal_run * main_direction.Y,
    main_z
)

# The wye must fall inside the main, with room left on both sides.
main_length = flat(main_end - main_start).GetLength()
wye_distance = (flat(wye_point) - flat(main_start)).DotProduct(main_direction)

if wye_distance < MIN_LENGTH or wye_distance > main_length - MIN_LENGTH:
    forms.alert("The wye falls outside the main pipe. The main is too short for this drop.", exitscript=True)

# Trimming/extending must not push the branch end past its own far end.
if branch_start.DistanceTo(branch_point) <= branch_end.DistanceTo(branch_point):
    branch_other_end = branch_end
else:
    branch_other_end = branch_start

to_picked_end = flat(branch_point - branch_other_end).Normalize()

if (flat(elbow_point) - flat(branch_other_end)).DotProduct(to_picked_end) < MIN_LENGTH:
    forms.alert("The branch pipe is too short for Roll In.", exitscript=True)


# ---- 5. Model changes: ONE transaction = ONE undo ----
# Library functions raise on failure; the transaction rolls back and we report it.
try:
    with revit.Transaction("Roll In", doc=doc):
        move_element_end_to_point(branch, branch_point, elbow_point)

        drop = create_mep_segment(doc, branch, elbow_point, wye_point)
        copy_mep_size(branch, drop)

        main_after_wye = split_pipe_at_point(doc, main, wye_point)

        # Connectors only update after Regenerate; needed before creating fittings.
        doc.Regenerate()
        connect_with_elbow(doc, branch, drop, elbow_point)

        # The elbow changes the geometry the wye reads, so regenerate again.
        doc.Regenerate()
        connect_with_tee(doc, main, main_after_wye, drop, wye_point)

except (NoOpenConnectorError, ElbowCreationError, TeeCreationError) as error:
    forms.alert(
        "Could not create the Roll In:\n{}\n\n"
        "Check that the drop is long enough for an elbow plus a wye, and that the "
        "pipe type routing preferences include a 45 degree wye.".format(error),
        exitscript=True
    )
