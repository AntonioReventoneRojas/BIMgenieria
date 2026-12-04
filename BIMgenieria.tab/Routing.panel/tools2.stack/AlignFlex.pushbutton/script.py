# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Align Flex"
__doc__ = """
====== How to =====
1. Select a face of the Flex Duct or Flex Pipe you want to align.
2. Select the target face. It can be a face of the active model or of a Revit Link.
3. Choose the direction. Two temporary arrows are drawn from the target face:
   GREEN = target face normal, RED = inverse normal.

The selected flex face is used as reference. The closest free endpoint of the
flex is moved to the target face and its tangent is aligned with the target
face normal.

====== Parameters =====
Works only with Flex Duct and Flex Pipe.
No output and no dialogs: invalid picks exit silently.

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
#              Restricted to FlexDuct / FlexPipe by class (no category id helpers).
#              Open connector lookup now comes from lib/pyrevitmep/meputils.py.
#              Merged the link / active-model face branches into one.
#              Direction prompt now loops until an option is chosen; added Cancel option.
#              Added temporary arrows (green = normal, red = inverse) from the target
#              face point using pyrevit.revit.dc3dserver; the prompt options are color-coded.

#========IMPORTS========
# Revit API
from Autodesk.Revit.DB import *
from Autodesk.Revit.DB.Mechanical import FlexDuct
from Autodesk.Revit.DB.Plumbing import FlexPipe
from Autodesk.Revit.UI.Selection import ObjectType
from Autodesk.Revit.Exceptions import OperationCanceledException

# pyRevit
from pyrevit import revit, forms, script
from pyrevit.revit import dc3dserver

# BIMgenieria lib
from pyrevitmep.meputils import get_open_connector_closest_to

# .NET Imports
import clr
clr.AddReference('System')
import math
from System.Collections.Generic import List


#========VARIABLES========
doc   = revit.doc    # type: Document
uidoc = revit.uidoc

EPS = 1e-6

ARROW_LENGTH  = 2.0    # feet, total length of the preview arrows
ARROW_HEAD    = 0.25   # head length, as a fraction of ARROW_LENGTH
SHAFT_RADIUS  = 0.025  # feet
HEAD_RADIUS   = 0.10   # feet
ARROW_SIDES   = 6      # sides of the shaft prism and of the head cone

GREEN = ColorWithTransparency(0, 200, 0, 0)    # last value: transparency (0 = opaque)
RED   = ColorWithTransparency(230, 0, 0, 0)

OPTION_GREEN  = u"\U0001F7E2 GREEN - Use target face normal"
OPTION_RED    = u"\U0001F534 RED - Use inverse normal"
OPTION_CANCEL = u"Cancel"


#========UTILITY FUNCTIONS========
def normalize_vector(vector):
    """Return the unit vector, or None if it is null or zero length."""
    if not vector or vector.GetLength() < EPS:
        return None
    return vector.Normalize()


def get_face_data(face_ref):
    """Return (point, normal) of a picked face, in active model coordinates.

    Works for faces of the active model and of Revit Links. Returns
    (None, None) if the reference is not a valid face.
    """
    element   = doc.GetElement(face_ref.ElementId)
    geom_ref  = face_ref
    transform = Transform.Identity

    if isinstance(element, RevitLinkInstance):
        link_doc = element.GetLinkDocument()
        if not link_doc or face_ref.LinkedElementId == ElementId.InvalidElementId:
            return None, None

        transform = element.GetTotalTransform()
        element   = link_doc.GetElement(face_ref.LinkedElementId)
        geom_ref  = face_ref.CreateReferenceInLink()

    if not element:
        return None, None

    face = element.GetGeometryObjectFromReference(geom_ref)
    if not isinstance(face, Face):
        return None, None

    # Project the pick point onto the face, in the face own coordinates
    local_point = transform.Inverse.OfPoint(face_ref.GlobalPoint)
    projection  = face.Project(local_point)
    if not projection:
        return None, None

    local_point  = projection.XYZPoint
    local_normal = face.ComputeNormal(projection.UVPoint)

    return transform.OfPoint(local_point), normalize_vector(transform.OfVector(local_normal))


def make_triangle(a, b, c, outward, color):
    """Return a dc3dserver Triangle whose normal points toward `outward`."""
    normal = dc3dserver.Mesh.calculate_triangle_normal(a, b, c)
    if normal.DotProduct(outward) < 0:
        b, c = c, b
        normal = normal.Negate()
    return dc3dserver.Triangle(a, b, c, normal.Normalize(), color)


def get_arrow_mesh(origin, direction, color):
    """Return a dc3dserver Mesh of an arrow: thin prism shaft plus a cone head."""
    head_len = ARROW_LENGTH * ARROW_HEAD
    tip      = origin + direction * ARROW_LENGTH
    base_c   = tip - direction * head_len

    helper = XYZ.BasisX if abs(direction.Z) > 0.9 else XYZ.BasisZ
    u = direction.CrossProduct(helper).Normalize()
    v = direction.CrossProduct(u).Normalize()

    # Unit radial vectors around the axis
    radial = []
    for k in range(ARROW_SIDES):
        angle = 2.0 * math.pi * k / ARROW_SIDES
        radial.append(u * math.cos(angle) + v * math.sin(angle))

    shaft_start = [origin + r * SHAFT_RADIUS for r in radial]
    shaft_end   = [base_c + r * SHAFT_RADIUS for r in radial]
    head_ring   = [base_c + r * HEAD_RADIUS for r in radial]

    triangles = []
    edges     = [dc3dserver.Edge(origin, tip, color)]    # center line (wireframe views)

    for k in range(ARROW_SIDES):
        n = (k + 1) % ARROW_SIDES
        mid = radial[k] + radial[n]

        # Shaft side
        triangles.append(make_triangle(shaft_start[k], shaft_start[n], shaft_end[k], mid, color))
        triangles.append(make_triangle(shaft_start[n], shaft_end[n], shaft_end[k], mid, color))
        # Shaft start cap
        triangles.append(make_triangle(origin, shaft_start[k], shaft_start[n], direction.Negate(), color))
        # Head cone
        triangles.append(make_triangle(head_ring[k], head_ring[n], tip, mid, color))
        # Head base cap
        triangles.append(make_triangle(base_c, head_ring[k], head_ring[n], direction.Negate(), color))

        edges.append(dc3dserver.Edge(head_ring[k], head_ring[n], color))
        edges.append(dc3dserver.Edge(head_ring[k], tip, color))

    return dc3dserver.Mesh(edges, triangles)


#========MAIN FUNCTION========
try:
    #------------------------------
    # INPUT 1: face of the flex duct / flex pipe
    #------------------------------
    with forms.WarningBar(title="1/2  Select a Flex Duct or Flex Pipe face"):
        flex_face_ref = uidoc.Selection.PickObject(
            ObjectType.Face,
            "Select a Flex Duct or Flex Pipe face"
        )

    flex_el = doc.GetElement(flex_face_ref.ElementId)

    if not isinstance(flex_el, (FlexDuct, FlexPipe)):
        script.exit()

    source_point, source_normal = get_face_data(flex_face_ref)
    if not source_point or not source_normal:
        script.exit()

    connector = get_open_connector_closest_to(flex_el, source_point)
    if not connector:
        script.exit()

    #------------------------------
    # INPUT 2: target face
    #------------------------------
    # PointOnElement allows faces of the active model and faces inside a Revit Link.
    with forms.WarningBar(title="2/2  Select the target face"):
        target_face_ref = uidoc.Selection.PickObject(
            ObjectType.PointOnElement,
            "Select the target face"
        )

    target_point, target_normal = get_face_data(target_face_ref)
    if not target_point or not target_normal:
        script.exit()

    # The window can close unexpectedly (returns None): ask again until the
    # user picks an option. "Cancel" is the only way out.
    # Preview both directions as temporary arrows from the target face point:
    # green = target face normal, red = inverse normal.
    arrow_server = dc3dserver.Server(uidoc=uidoc, name="Align Flex Arrows")
    arrow_server.meshes = [
        get_arrow_mesh(target_point, target_normal, GREEN),
        get_arrow_mesh(target_point, target_normal.Negate(), RED)
    ]
    uidoc.RefreshActiveView()

    try:
        normal_option = None
        while normal_option is None:
            normal_option = forms.CommandSwitchWindow.show(
                [OPTION_GREEN, OPTION_RED, OPTION_CANCEL],
                message="Alignment direction"
            )
    finally:
        arrow_server.remove_server()
        uidoc.RefreshActiveView()

    if normal_option == OPTION_CANCEL:
        script.exit()

    target_direction = target_normal
    if normal_option == OPTION_RED:
        target_direction = target_normal.Negate()

    #------------------------------
    # FLEX ENDPOINT
    #------------------------------
    flex_points = list(flex_el.Points)
    if len(flex_points) < 2:
        script.exit()

    use_start = (connector.Origin.DistanceTo(flex_points[0]) <=
                 connector.Origin.DistanceTo(flex_points[-1]))

    if use_start:
        old_tangent = (normalize_vector(flex_el.StartTangent) or
                       normalize_vector(flex_points[1] - flex_points[0]))
    else:
        old_tangent = (normalize_vector(flex_el.EndTangent) or
                       normalize_vector(flex_points[-1] - flex_points[-2]))

    # Keep the tangent pointing the same way relative to the picked flex face
    target_tangent = target_direction
    if old_tangent and old_tangent.DotProduct(source_normal) < 0:
        target_tangent = target_direction.Negate()

    flex_points[0 if use_start else -1] = target_point

    #------------------------------
    # MODIFY
    #------------------------------
    with revit.Transaction("Align Flex Face To Face"):
        flex_el.Points = List[XYZ](flex_points)

        if use_start:
            flex_el.StartTangent = target_tangent
        else:
            flex_el.EndTangent = target_tangent

except OperationCanceledException:
    pass
