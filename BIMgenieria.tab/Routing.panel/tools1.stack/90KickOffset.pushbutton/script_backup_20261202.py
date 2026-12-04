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
Angle: greater than 0 and less than 90 degrees.

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
import math

from pyrevit import forms
from pyrevit import revit
from pyrevit.revit import Transaction

from Autodesk.Revit.DB import XYZ, Line , BuiltInParameter
from Autodesk.Revit.UI.Selection import ObjectType
from Autodesk.Revit.DB.Electrical import Conduit


#========UTILITY FUNCTIONS========
TOL = 0.0001

#NO UNA FUNCION, SE PUEDE COLOCAR DENTRO DE MAIN?
def cancel_script(message):
    forms.alert(message, exitscript=True)

#PODRIA IR EN LA LIBRERIA DE MODELADO?
def get_conduit_curve(conduit):
    location = conduit.Location
    if not location:
        return None

    curve = location.Curve
    if not curve:
        return None

    return curve

#PODRIA IR EN LA LIBRERIA DE MODELADO?
def get_curve_endpoints(conduit):
    curve = get_conduit_curve(conduit)
    if not curve:
        return None, None

    return curve.GetEndPoint(0), curve.GetEndPoint(1)

#PUEDE IR DENTRO DE MAIN?
def flatten_vector(vector):
    return XYZ(vector.X, vector.Y, 0.0)

#DENTRO DE MAIN?
def flatten_point(point):
    return XYZ(point.X, point.Y, 0.0)

#PODRIA IR EN MAIN?
def get_unit_horizontal_direction(conduit):
    start, end = get_curve_endpoints(conduit)
    if not start or not end:
        return None

    vector = flatten_vector(end - start)

    if vector.GetLength() < TOL:
        return None

    return vector.Normalize()

#PODRIA IR EN MAIN?
def is_almost_equal(value_a, value_b, tolerance):
    return abs(value_a - value_b) <= tolerance

#PODRIA IR EN LA LIBRERIA DE MODELADO?
def validate_horizontal_conduit(conduit, label):
    start, end = get_curve_endpoints(conduit)
    if not start or not end:
        cancel_script(label + " conduit does not have a valid LocationCurve.")

    if abs(start.Z - end.Z) > 0.01:
        cancel_script(label + " conduit must be horizontal for this version.")

#PODRIA IR EN LA LIBRERIA DE MODELADO?
def validate_perpendicular_conduits(first_conduit, second_conduit):
    first_direction = get_unit_horizontal_direction(first_conduit)
    second_direction = get_unit_horizontal_direction(second_conduit)

    if not first_direction or not second_direction:
        cancel_script("Could not read conduit directions.")

    dot_value = abs(first_direction.DotProduct(second_direction))

    if dot_value > 0.01:
        cancel_script("Conduits must be perpendicular at 90 degrees in plan.")

#PODEMOS USAR YA UNA FUCNIÓN DE LA LIBRERIA DE PYREVIT MEP?
def get_connector_at_point(conduit, picked_point):
    connectors = conduit.ConnectorManager.Connectors
    closest_connector = None
    closest_distance = None

    for connector in connectors:
        distance = connector.Origin.DistanceTo(picked_point)

        if closest_distance is None or distance < closest_distance:
            closest_distance = distance
            closest_connector = connector

    return closest_connector

#PODEMOS USAR YA UNA FUCNIÓN DE LA LIBRERIA DE PYREVIT MEP?
def get_other_endpoint(conduit, endpoint):
    start, end = get_curve_endpoints(conduit)

    if start.DistanceTo(endpoint) <= end.DistanceTo(endpoint):
        return end

    return start

#PODRIA IR EN LA LIBRERIA DE MODELADO?
def get_line_intersection_2d(point_a, dir_a, point_b, dir_b):
    """
    Returns intersection of two infinite 2D lines:
    point_a + t * dir_a
    point_b + u * dir_b
    """

    ax = point_a.X
    ay = point_a.Y
    bx = point_b.X
    by = point_b.Y

    dax = dir_a.X
    day = dir_a.Y
    dbx = dir_b.X
    dby = dir_b.Y

    denominator = (dax * dby) - (day * dbx)

    if abs(denominator) < TOL:
        return None

    dx = bx - ax
    dy = by - ay

    t = ((dx * dby) - (dy * dbx)) / denominator

    return XYZ(
        ax + (t * dax),
        ay + (t * day),
        0.0
    )

#PODRIA IR EN LA LIBRERIA DE MODELADO?
def get_point_on_same_side(reference_point, center_point, direction, distance, elevation):
    reference_vector = flatten_point(reference_point) - flatten_point(center_point)

    if reference_vector.GetLength() < TOL:
        candidate = flatten_point(center_point) - direction.Multiply(distance)
    else:
        side_value = reference_vector.DotProduct(direction)

        if side_value >= 0:
            candidate = flatten_point(center_point) + direction.Multiply(distance)
        else:
            candidate = flatten_point(center_point) - direction.Multiply(distance)

    return XYZ(candidate.X, candidate.Y, elevation)

#SACAR LOS ANGULOS PARA QUE SEA UNA VARIABLE GLOBAL
#EL COMMAND SWITCH PODRIA IR EN EL MAIN Y AGREGAR UN CANCEL PARA ASEGURAR QUE NO SE CIERRE
#SE PUEDE IMPLKEMENTAR ESTO EN EL MAIN?
def get_angle_degrees():
    options = ["10", "15", "22.5", "30", "45", "60", "Custom"]

    selected_option = forms.CommandSwitchWindow.show(
        options,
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

        angle_str = angle_str.replace(",", ".")

        try:
            angle_deg = float(angle_str)
        except:
            forms.alert("Invalid angle.", exitscript=True)
    else:
        angle_deg = float(selected_option)

    if angle_deg <= 0 or angle_deg >= 90:
        forms.alert(
            "The angle must be greater than 0 and less than 90.",
            exitscript=True
        )

    return angle_deg

#DEBERIA IR EN LA LIBRERÍA DE MODELADO O NO VALE LA PENA Y DEJARLO AQUI?
def move_conduit_end_to_point(conduit, old_endpoint, new_endpoint):
    start, end = get_curve_endpoints(conduit)

    if start.DistanceTo(old_endpoint) <= end.DistanceTo(old_endpoint):
        new_curve = Line.CreateBound(new_endpoint, end)
    else:
        new_curve = Line.CreateBound(start, new_endpoint)

    conduit.Location.Curve = new_curve

#ESTO VA A LIBRERIA DE MODELADO 
def create_conduit_like(source_conduit, start_point, end_point):
    conduit_type_id = source_conduit.GetTypeId()
    level_id = source_conduit.ReferenceLevel.Id

    new_conduit = Conduit.Create(
        doc,
        conduit_type_id,
        start_point,
        end_point,
        level_id
    )

    diameter_param = source_conduit.get_Parameter(
        BuiltInParameter.RBS_CONDUIT_DIAMETER_PARAM
    )

    new_diameter_param = new_conduit.get_Parameter(
        BuiltInParameter.RBS_CONDUIT_DIAMETER_PARAM
    )

    if diameter_param and new_diameter_param:
        new_diameter_param.Set(diameter_param.AsDouble())

    return new_conduit

#ESTE HELPER YA EXISTE EN LA LIBRERIA NO?
def get_connector_closest_to_point(conduit, point):
    closest_connector = None
    closest_distance = None

    for connector in conduit.ConnectorManager.Connectors:
        distance = connector.Origin.DistanceTo(point)

        if closest_distance is None or distance < closest_distance:
            closest_distance = distance
            closest_connector = connector

    return closest_connector

#ESTE HELPER LO MOVEMOS A LA LIBRERIA DE CONECTORES?
def connect_conduits_with_elbow(first_conduit, second_conduit, connection_point):
    first_connector = get_connector_closest_to_point(first_conduit, connection_point)
    second_connector = get_connector_closest_to_point(second_conduit, connection_point)

    if not first_connector or not second_connector:
        cancel_script("Could not find connectors for elbow.")

    doc.Create.NewElbowFitting(first_connector, second_connector)

#ESTA LA DEJAMOS AQUI=? O CREES QUE SERIA MEJOR MOVERLA A LA LIBRERIA?
def calculate_kick_points(first_conduit, second_conduit, first_point, second_point, angle_deg):
    first_direction = get_unit_horizontal_direction(first_conduit)
    second_direction = get_unit_horizontal_direction(second_conduit)

    first_start, first_end = get_curve_endpoints(first_conduit)
    second_start, second_end = get_curve_endpoints(second_conduit)

    intersection_2d = get_line_intersection_2d(
        flatten_point(first_start),
        first_direction,
        flatten_point(second_start),
        second_direction
    )

    if not intersection_2d:
        cancel_script("Could not calculate conduit intersection in plan.")

    delta_z = second_point.Z - first_point.Z

    if abs(delta_z) < TOL:
        cancel_script("Both selected connectors are at the same elevation. Kick offset is not needed.")

    angle_rad = math.radians(angle_deg)
    horizontal_run = abs(delta_z) / math.tan(angle_rad)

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
        cancel_script("Calculated kick segment is too short.")

    return adjusted_first_point, adjusted_second_point


#========MAIN FUNCTION========
doc = revit.doc
uidoc = revit.uidoc

with forms.WarningBar(title="Pick first conduit near the endpoint to connect"):
    first_reference = uidoc.Selection.PickObject(ObjectType.Element)

first_conduit = doc.GetElement(first_reference.ElementId)

if not first_conduit:
    cancel_script("No first conduit was selected.")

if not isinstance(first_conduit, Conduit):
    cancel_script("First selected element is not a conduit.")

first_pick_point = first_reference.GlobalPoint
first_connector = get_connector_at_point(first_conduit, first_pick_point)

if not first_connector:
    cancel_script("Could not find connector closest to first picked point.")

if first_connector.IsConnected:
    cancel_script("The closest connector on the first conduit is already connected.")

first_point = first_connector.Origin


with forms.WarningBar(title="Pick second conduit near the endpoint to connect"):
    second_reference = uidoc.Selection.PickObject(ObjectType.Element)

second_conduit = doc.GetElement(second_reference.ElementId)

if not second_conduit:
    cancel_script("No second conduit was selected.")

if not isinstance(second_conduit, Conduit):
    cancel_script("Second selected element is not a conduit.")

if first_conduit.Id == second_conduit.Id:
    cancel_script("Select two different conduits.")

second_pick_point = second_reference.GlobalPoint
second_connector = get_connector_at_point(second_conduit, second_pick_point)

if not second_connector:
    cancel_script("Could not find connector closest to second picked point.")

if second_connector.IsConnected:
    cancel_script("The closest connector on the second conduit is already connected.")

second_point = second_connector.Origin


validate_horizontal_conduit(first_conduit, "First")
validate_horizontal_conduit(second_conduit, "Second")
validate_perpendicular_conduits(first_conduit, second_conduit)


options = ["10", "22", "30", "45", "60", "Custom"]

selected_option = forms.CommandSwitchWindow.show(
    options,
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

    angle_str = angle_str.replace(",", ".")

    try:
        angle_deg = float(angle_str)
    except:
        forms.alert("Invalid angle.", exitscript=True)
else:
    angle_deg = float(selected_option)

if angle_deg <= 0 or angle_deg >= 90:
    forms.alert(
        "The angle must be greater than 0 and less than 90.",
        exitscript=True
    )


adjusted_first_point, adjusted_second_point = calculate_kick_points(
    first_conduit,
    second_conduit,
    first_point,
    second_point,
    angle_deg
)


with Transaction("Create 90 degree conduit kick offset", doc=doc):
    move_conduit_end_to_point(
        first_conduit,
        first_point,
        adjusted_first_point
    )

    move_conduit_end_to_point(
        second_conduit,
        second_point,
        adjusted_second_point
    )

    doc.Regenerate()

    kick_conduit = create_conduit_like(
        first_conduit,
        adjusted_first_point,
        adjusted_second_point
    )

    doc.Regenerate()

    connect_conduits_with_elbow(
        first_conduit,
        kick_conduit,
        adjusted_first_point
    )

    doc.Regenerate()

    connect_conduits_with_elbow(
        second_conduit,
        kick_conduit,
        adjusted_second_point
    )