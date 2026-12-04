# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Conduit\nOffset"
__doc__ = """ 
EXPERIMENTAL
====== How to =====
1. Select a conduit near the desired end.
2. Select the offset angle.
3. Select whether the offset goes up or down.
4. Enter the Z offset height.
5. The script creates a diagonal conduit calculated by hypotenuse and a horizontal segment at the new elevation.

====== Parameters =====
- Angle
- Vertical Direction
- Offset Z

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
import math

from Autodesk.Revit.DB import (
    BuiltInCategory,
    BuiltInParameter,
    XYZ
)
from Autodesk.Revit.DB.Electrical import Conduit
from Autodesk.Revit.UI.Selection import ISelectionFilter, ObjectType

from pyrevit import revit, forms

from pyrevitmep.meputils import get_connector_manager, get_connector_closest_to


#========UTILITY FUNCTIONS========
# Get the active Revit document and UI document from pyRevit.
doc = revit.doc
uidoc = revit.uidoc

# Revit internal units are feet.
# ONE_METER converts 1 meter into feet.
# MM_TO_FT converts millimeters into feet.
ONE_METER = 1000.0 / 304.8
MM_TO_FT = 1.0 / 304.8


class ConduitSelectionFilter(ISelectionFilter):
    """
    Selection filter used by Revit PickObject.

    Step by step:
    1. Revit asks this filter if each hovered element is allowed.
    2. The filter rejects invalid elements.
    3. The filter only allows elements from the Conduit category.
    """

    def AllowElement(self, element):
        # Reject empty or invalid elements.
        if not element:
            return False

        # Reject elements without category.
        if not element.Category:
            return False

        # Allow only conduit elements.
        return element.Category.Id.IntegerValue == int(BuiltInCategory.OST_Conduit)

    def AllowReference(self, reference, point):
        # This script only allows selecting the element itself,
        # not geometry references such as faces or edges.
        return False


def get_open_connectors(element):
    """
    Return all connectors from an element that are not connected.

    Step by step:
    1. Get the connector manager from the conduit.
    2. Loop through all connectors.
    3. Keep only the connectors that are open.
    """

    manager = get_connector_manager(element)
    result = []

    for conn in manager.Connectors:
        if not conn.IsConnected:
            result.append(conn)

    return result


def get_connector_at_point(element, point):
    """
    Return the connector closest to a picked point.

    This is used because the user selects the conduit near one end,
    and the script needs to know which end should receive the offset.
    """

    manager = get_connector_manager(element)
    return get_connector_closest_to(manager.Connectors, point)


def copy_conduit_size(source_elem, target_elem):
    """
    Copy the conduit diameter from the original conduit to a new conduit.

    Step by step:
    1. Read the diameter parameter from the source conduit.
    2. Read the diameter parameter from the target conduit.
    3. If both parameters exist, copy the value.
    """

    src_param = source_elem.get_Parameter(BuiltInParameter.RBS_CONDUIT_DIAMETER_PARAM)
    dst_param = target_elem.get_Parameter(BuiltInParameter.RBS_CONDUIT_DIAMETER_PARAM)

    if src_param and dst_param and src_param.HasValue:
        dst_param.Set(src_param.AsDouble())


def ask_angle():
    """
    Ask the user for the offset angle.

    Step by step:
    1. Show common angle options.
    2. If the user chooses Custom, ask for a custom angle.
    3. Validate that the angle is greater than 0 and less than 90 degrees.
    4. Return the angle in degrees.
    """

    options = ["10", "22", "30", "45", "60", "Custom"]

    selected_option = forms.CommandSwitchWindow.show(
        options,
        message="Select the slope angle:"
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

        try:
            angle_deg = float(angle_str)
        except:
            forms.alert("Invalid angle.", exitscript=True)
    else:
        angle_deg = float(selected_option)

    if angle_deg <= 0 or angle_deg >= 90:
        forms.alert("The angle must be greater than 0 and less than 90.", exitscript=True)

    return angle_deg


def ask_vertical_direction():
    """
    Ask if the offset should go up or down.

    Returns:
    - "Up"
    - "Down"
    """

    selected_option = forms.CommandSwitchWindow.show(
        ["Up", "Down"],
        message="Select the vertical direction:"
    )

    if not selected_option:
        forms.alert("Operation cancelled.", exitscript=True)

    return selected_option


def ask_offset_z():
    """
    Ask the user for the vertical offset in millimeters.

    Step by step:
    1. Ask for a numeric value in mm.
    2. Convert the text input into a float.
    3. Validate that the value is greater than zero.
    4. Convert millimeters to Revit internal feet.
    """

    offset_str = forms.ask_for_string(
        default="300",
        prompt="Enter the Z offset in mm:",
        title="Conduit Offset"
    )

    if not offset_str:
        forms.alert("Operation cancelled.", exitscript=True)

    try:
        offset_mm = float(offset_str)
    except:
        forms.alert("Invalid offset.", exitscript=True)

    if offset_mm <= 0:
        forms.alert("The Z offset must be greater than 0.", exitscript=True)

    return offset_mm * MM_TO_FT


def pick_conduit_and_connector():
    """
    Let the user select a conduit and determine the closest connector.

    Step by step:
    1. Ask the user to pick a conduit near the desired end.
    2. Validate that the selected element is a Conduit.
    3. Get the clicked point.
    4. Find the connector closest to that clicked point.
    5. Return the conduit and the selected connector.
    """

    with forms.WarningBar(title="Select a conduit near the desired end"):
        try:
            ref = uidoc.Selection.PickObject(
                ObjectType.Element,
                ConduitSelectionFilter(),
                "Select a conduit near the end where the offset will be created"
            )
        except:
            forms.alert("Selection cancelled.", exitscript=True)

    conduit = doc.GetElement(ref.ElementId)

    if not isinstance(conduit, Conduit):
        forms.alert("The selected element is not a Conduit.", exitscript=True)

    click_point = ref.GlobalPoint
    connector = get_connector_at_point(conduit, click_point)

    if not connector:
        forms.alert("Could not determine the closest connector to the selected point.", exitscript=True)

    return conduit, connector


def get_connector_direction(connector):
    """
    Get the horizontal direction of the selected connector.

    Step by step:
    1. Read the connector coordinate system BasisZ.
    2. Remove the Z component to force a horizontal vector.
    3. Validate that the horizontal vector has length.
    4. Normalize and return the direction.
    """

    direction = connector.CoordinateSystem.BasisZ

    if not direction:
        return None

    horizontal = XYZ(direction.X, direction.Y, 0.0)

    if horizontal.GetLength() < 1e-9:
        return None

    return horizontal.Normalize()


def create_elbow_between(element_a, point_a, element_b, point_b, error_message):
    """
    Create an elbow fitting between two conduit elements.

    Step by step:
    1. Find the closest connector on element A to point A.
    2. Find the closest connector on element B to point B.
    3. Ask Revit to create a new elbow fitting between both connectors.
    4. If Revit fails, show a clear error message.
    """

    conn_a = get_connector_at_point(element_a, point_a)
    conn_b = get_connector_at_point(element_b, point_b)

    if not conn_a or not conn_b:
        forms.alert(error_message, exitscript=True)

    try:
        doc.Create.NewElbowFitting(conn_a, conn_b)
    except Exception as ex:
        forms.alert(
            "{}\n\nDetail:\n{}".format(error_message, str(ex)),
            exitscript=True
        )


def create_offset_conduits(source_conduit, source_connector, angle_deg, vertical_mode, offset_z):
    """
    Create the complete conduit offset.

    Geometry logic:
    - The selected connector is the start point.
    - The vertical offset is the opposite side of a right triangle.
    - The selected angle is used to calculate the diagonal length.
    - diagonal_length = vertical_offset / sin(angle)
    - horizontal_run = diagonal_length * cos(angle)
    - A diagonal conduit is created first.
    - A 1-meter horizontal conduit is created after the diagonal.
    - Elbow fittings connect:
        1. Original conduit to diagonal conduit.
        2. Diagonal conduit to new horizontal conduit.
    """

    # Start from the selected connector origin.
    start_pt = source_connector.Origin

    # Get the horizontal direction from the selected connector.
    horiz_dir = get_connector_direction(source_connector)
    if not horiz_dir:
        forms.alert(
            "Could not get a valid horizontal direction from the connector.\n"
            "This usually happens when the connector has an unexpected orientation.",
            exitscript=True
        )

    # Convert angle from degrees to radians for Python math functions.
    angle_rad = math.radians(angle_deg)
    sin_angle = math.sin(angle_rad)
    cos_angle = math.cos(angle_rad)

    # Avoid invalid geometry when sine is almost zero.
    if abs(sin_angle) < 1e-9:
        forms.alert("The angle cannot generate a valid vertical offset.", exitscript=True)

    # Decide whether the offset goes up or down.
    vertical_delta = offset_z
    if vertical_mode == "Down":
        vertical_delta = -offset_z

    # Calculate the diagonal conduit length using trigonometry.
    diagonal_length = abs(offset_z) / sin_angle

    # Calculate the horizontal projection of the diagonal.
    horizontal_run = diagonal_length * cos_angle

    # Calculate the end point of the diagonal conduit.
    diagonal_end_pt = start_pt.Add(
        horiz_dir.Multiply(horizontal_run)
    ).Add(
        XYZ(0, 0, vertical_delta)
    )

    # Create a fixed 1-meter horizontal segment after the diagonal.
    horizontal_length = ONE_METER
    horizontal_end_pt = diagonal_end_pt.Add(horiz_dir.Multiply(horizontal_length))

    # Use a TransactionGroup so the whole operation is grouped in Revit undo history.
    with revit.TransactionGroup("Create Conduit Offset"):

        # First transaction: create the two new conduit segments.
        with revit.Transaction("Create Diagonal And Horizontal Conduits"):

            # Create the diagonal conduit from the original connector to the new elevation.
            diagonal_conduit = Conduit.Create(
                doc,
                source_conduit.GetTypeId(),
                start_pt,
                diagonal_end_pt,
                source_conduit.ReferenceLevel.Id
            )
            copy_conduit_size(source_conduit, diagonal_conduit)

            # Create the horizontal conduit at the new elevation.
            horizontal_conduit = Conduit.Create(
                doc,
                source_conduit.GetTypeId(),
                diagonal_end_pt,
                horizontal_end_pt,
                source_conduit.ReferenceLevel.Id
            )
            copy_conduit_size(source_conduit, horizontal_conduit)

        # Second transaction: connect the conduits with elbow fittings.
        with revit.Transaction("Create Elbow Fittings"):

            # Connect the original conduit to the diagonal conduit.
            create_elbow_between(
                source_conduit,
                start_pt,
                diagonal_conduit,
                start_pt,
                "Could not create the elbow fitting between the original conduit and the diagonal conduit.\n"
                "Check routing preferences, conduit type, and geometry."
            )

            # Connect the diagonal conduit to the new horizontal conduit.
            create_elbow_between(
                diagonal_conduit,
                diagonal_end_pt,
                horizontal_conduit,
                diagonal_end_pt,
                "Could not create the elbow fitting between the diagonal conduit and the horizontal segment.\n"
                "Check routing preferences, conduit type, and geometry."
            )


#========MAIN FUNCTION========
def main():
    """
    Main execution flow.

    Step by step:
    1. User selects the conduit and the desired connector end.
    2. User selects the offset angle.
    3. User selects Up or Down.
    4. User enters the vertical offset in mm.
    5. The script creates the diagonal conduit, horizontal conduit, and elbow fittings.
    """

    conduit, connector = pick_conduit_and_connector()
    angle_deg = ask_angle()
    vertical_mode = ask_vertical_direction()
    offset_z = ask_offset_z()

    create_offset_conduits(
        conduit,
        connector,
        angle_deg,
        vertical_mode,
        offset_z
    )



main()