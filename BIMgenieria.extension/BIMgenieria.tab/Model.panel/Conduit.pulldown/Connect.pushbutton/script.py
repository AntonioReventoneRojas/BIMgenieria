# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Connect Conduits"
__doc__ = """ 
====== How to =====
Select first conduit.
Select second conduit.
The script finds the free connector on each conduit, creates a conduit between them,
and connects both ends with elbow fittings.

====== Parameters =====
Uses same conduit type, level, and diameter from the first selected conduit.

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
import math

from pyrevit import revit, DB, forms
from pyrevit.revit import Transaction

from Autodesk.Revit.UI.Selection import ObjectType
from Autodesk.Revit.DB.Electrical import Conduit
from Autodesk.Revit.DB import BuiltInCategory, BuiltInParameter, XYZ, Line
from Autodesk.Revit.UI.Selection import ObjectType
from Autodesk.Revit.DB.Electrical import Conduit
from pyrevitmep.meputils import  get_connector_manager, get_connector_closest_to

doc = revit.doc
uidoc = revit.uidoc


#========UTILITY FUNCTIONS========
def cancel_script(message):
    forms.alert(message, exitscript=True)


def get_connector_at_point(element, point):
    """
    Get the connector closest to a picked point.

    This is used twice:
    1. To identify which endpoint of the selected conduit the user intended.
    2. To find the matching connector after the new conduit is created.
    """
    connector_manager = get_connector_manager(element)
    return get_connector_closest_to(connector_manager.Connectors, point)


def get_free_connector(element):
    """
    Get the first disconnected connector from an element.

    Replace this helper with your previous project helper if you already have one.
    """
    connector_manager = get_connector_manager(element)

    for connector in connector_manager.Connectors:
        if not connector.IsConnected:
            return connector

    return None


def copy_conduit_diameter(source_conduit, target_conduit):
    """
    Copy conduit diameter from source conduit to target conduit.
    """
    source_param = source_conduit.get_Parameter(BuiltInParameter.RBS_CONDUIT_DIAMETER_PARAM)
    target_param = target_conduit.get_Parameter(BuiltInParameter.RBS_CONDUIT_DIAMETER_PARAM)

    if not source_param or not target_param:
        return

    if target_param.IsReadOnly:
        return

    target_param.Set(source_param.AsDouble())


def create_conduit(source_conduit, start_point, end_point):
    """
    Create a new conduit using the same type and level as the source conduit.
    Then copy the conduit diameter.
    """
    new_conduit = Conduit.Create(
        doc,
        source_conduit.GetTypeId(),
        start_point,
        end_point,
        source_conduit.ReferenceLevel.Id
    )

    copy_conduit_diameter(source_conduit, new_conduit)

    return new_conduit


def connect_conduits_with_elbow(source_conduit, new_conduit, connection_point):
    """
    Connect the source conduit and the new conduit using an elbow fitting.

    Both connectors are resolved again after conduit creation because Revit
    creates new connector objects during the transaction.
    """
    source_connector = get_connector_at_point(source_conduit, connection_point)
    new_connector = get_connector_at_point(new_conduit, connection_point)

    if not source_connector or not new_connector:
        cancel_script("Could not resolve the connectors required to create the fitting.")

    try:
        doc.Create.NewElbowFitting(source_connector, new_connector)
    except Exception as error:
        cancel_script(
            "Could not create the elbow fitting.\n\n"
            "Possible causes:\n"
            "- There is no compatible routing/fitting for this angle.\n"
            "- The conduit type does not allow this connection.\n"
            "- The geometry or orientation is not valid.\n\n"
            "Details:\n{}".format(str(error))
        )

def ask_angle():
    """
    Ask the user for the offset angle.

    Step by step:
    1. Show common angle options.
    2. If the user chooses Custom, ask for a custom angle.
    3. Validate that the angle is greater than 0 and less than 90 degrees.
    4. Return the angle in degrees.
    """

    options = ["10", "15", "22.5", "30", "45", "60", "Custom"]

    selected_option = forms.CommandSwitchWindow.show(
        options,
        message="Select the offset angle:"
    )
    print("selected_option:", selected_option)

    if selected_option is None:
        forms.alert("Operation cancelled.", exitscript=True)

    if selected_option == "Custom":
        angle_str = forms.ask_for_string(
            default="45",
            prompt="Enter the angle in degrees:",
            title="Conduit Offset"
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


def get_conduit_curve(conduit):
    """
    Return the Location.Curve of a conduit.
    """

    location = conduit.Location

    if not location:
        cancel_script("Could not get conduit location.")

    curve = location.Curve

    if not curve:
        cancel_script("Could not get conduit curve.")

    return curve


def get_conduit_direction(conduit):
    """
    Return normalized direction of a conduit curve.
    """

    curve = get_conduit_curve(conduit)
    start_point = curve.GetEndPoint(0)
    end_point = curve.GetEndPoint(1)

    direction = end_point - start_point

    if direction.GetLength() <= 0.0001:
        cancel_script("Conduit has invalid length.")

    return direction.Normalize()


def get_aligned_direction(reference_direction, direction_to_align):
    """
    Return direction_to_align oriented in the same general direction
    as reference_direction.
    """

    if reference_direction.DotProduct(direction_to_align) < 0:
        return direction_to_align.Multiply(-1)

    return direction_to_align


def validate_parallel_conduits(first_conduit, second_conduit):
    """
    Validate that two conduits are parallel enough for this offset logic.
    """

    first_direction = get_conduit_direction(first_conduit)
    second_direction = get_conduit_direction(second_conduit)

    dot_value = abs(first_direction.DotProduct(second_direction))

    if dot_value < 0.99:
        cancel_script(
            "Selected conduits are not parallel enough for an angle-based offset."
        )


def get_curve_end_index_closest_to_point(conduit, point):
    """
    Return the conduit curve endpoint index closest to a given point.
    """

    curve = get_conduit_curve(conduit)

    start_point = curve.GetEndPoint(0)
    end_point = curve.GetEndPoint(1)

    start_distance = start_point.DistanceTo(point)
    end_distance = end_point.DistanceTo(point)

    if start_distance <= end_distance:
        return 0

    return 1


def move_conduit_end_to_point(conduit, original_connector_point, new_connector_point):
    """
    Move the conduit endpoint closest to original_connector_point
    to new_connector_point.

    This is necessary because the user-selected angle changes the real point
    where the new diagonal conduit must connect to the second conduit.
    """

    curve = get_conduit_curve(conduit)

    start_point = curve.GetEndPoint(0)
    end_point = curve.GetEndPoint(1)

    end_index = get_curve_end_index_closest_to_point(
        conduit,
        original_connector_point
    )

    if end_index == 0:
        new_start_point = new_connector_point
        new_end_point = end_point
    else:
        new_start_point = start_point
        new_end_point = new_connector_point

    if new_start_point.DistanceTo(new_end_point) <= 0.0001:
        cancel_script("Adjusted conduit length is too short.")

    conduit.Location.Curve = Line.CreateBound(
        new_start_point,
        new_end_point
    )


def calculate_angle_adjusted_second_point(
    first_conduit,
    second_conduit,
    first_point,
    second_point,
    angle_deg
):
    """
    Calculate the adjusted second connection point so the new conduit
    is created at the selected angle.

    Formula:
    run = offset / tan(angle)

    The adjusted point is placed on the axis of the second conduit.
    """

    angle_rad = math.radians(angle_deg)

    first_direction = get_conduit_direction(first_conduit)
    second_direction = get_conduit_direction(second_conduit)
    second_direction = get_aligned_direction(first_direction, second_direction)

    delta = second_point - first_point

    current_parallel_distance = delta.DotProduct(second_direction)
    current_parallel_vector = second_direction.Multiply(current_parallel_distance)

    perpendicular_vector = delta - current_parallel_vector
    offset_distance = perpendicular_vector.GetLength()

    if offset_distance <= 0.0001:
        cancel_script(
            "The selected conduit endpoints do not have enough perpendicular offset."
        )

    required_parallel_distance = offset_distance / math.tan(angle_rad)

    if current_parallel_distance < 0:
        required_parallel_distance = -required_parallel_distance

    adjusted_second_point = (
        first_point
        + perpendicular_vector
        + second_direction.Multiply(required_parallel_distance)
    )

    return adjusted_second_point




#========MAIN FUNCTION========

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


validate_parallel_conduits(
    first_conduit,
    second_conduit
)


options = ["10", "22", "30", "45", "60", "Custom"]

selected_option = None
while not selected_option:
    selected_option = forms.CommandSwitchWindow.show(
        options,
        message="Select the offset angle:"
    )


if not selected_option:
    forms.alert("Operation cancelled.", exitscript=True)

if selected_option == "Custom":
    angle_str = forms.ask_for_string(
        default="45",
        prompt="Enter the angle in degrees:",
        title="Conduit Offset"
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



adjusted_second_point = calculate_angle_adjusted_second_point(
    first_conduit,
    second_conduit,
    first_point,
    second_point,
    angle_deg
)


with Transaction("Create angled conduit offset and connect fittings", doc=doc):
    move_conduit_end_to_point(
        second_conduit,
        second_point,
        adjusted_second_point
    )

    doc.Regenerate()

    new_conduit = create_conduit(
        first_conduit,
        first_point,
        adjusted_second_point
    )

    doc.Regenerate()

    connect_conduits_with_elbow(
        first_conduit,
        new_conduit,
        first_point
    )

    doc.Regenerate()

    connect_conduits_with_elbow(
        second_conduit,
        new_conduit,
        adjusted_second_point
    )