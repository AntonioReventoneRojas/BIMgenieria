# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Conduit Bend"
__doc__ = """ 
EXPERIMENTAL

====== How to =====
1. Run the tool.
2. Select an existing conduit near the endpoint where the new sloped conduit should start.
3. Choose the slope angle.
4. Choose the vertical direction: Up or Down.
5. The script creates a 1-meter sloped conduit and connects it to the selected conduit using an elbow fitting.

====== Parameters =====
- Conduit type: copied from the selected conduit.
- Conduit diameter: copied from the selected conduit.
- New conduit length: 1 meter.
- Angle: selected by the user.
- Vertical direction: Up or Down.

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

from pyrevitmep.meputils import (
    get_connector_manager,
    get_connector_closest_to
)


#========GLOBAL VARIABLES========
doc = revit.doc
uidoc = revit.uidoc


#========CONSTANTS========
# Revit internal length units are feet.
# 1 meter = 1000 mm / 304.8 mm per foot.
ONE_METER_IN_FEET = 1000.0 / 304.8

MIN_ALLOWED_ANGLE = 0.0
MAX_ALLOWED_ANGLE = 90.0

POINT_TOLERANCE = 1e-9


#========SELECTION FILTERS========
class ConduitSelectionFilter(ISelectionFilter):
    """Allows the user to select only conduit elements."""

    def AllowElement(self, element):
        """Return True only when the selected element is a conduit."""
        if not element:
            return False

        if not element.Category:
            return False

        return element.Category.Id.IntegerValue == int(BuiltInCategory.OST_Conduit)

    def AllowReference(self, reference, point):
        """References are not allowed because this tool only needs the element."""
        return False


#========UTILITY FUNCTIONS========
def cancel_script(message):
    """Show an alert and stop script execution."""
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


def copy_conduit_diameter(source_conduit, target_conduit):
    """Copy the conduit diameter parameter from the source conduit to the new conduit."""
    source_param = source_conduit.get_Parameter(
        BuiltInParameter.RBS_CONDUIT_DIAMETER_PARAM
    )
    target_param = target_conduit.get_Parameter(
        BuiltInParameter.RBS_CONDUIT_DIAMETER_PARAM
    )

    if source_param and target_param and source_param.HasValue:
        target_param.Set(source_param.AsDouble())


def ask_angle():
    """
    Ask the user for the slope angle.

    The angle must be greater than 0 and less than 90 degrees because:
    - 0 degrees would create a horizontal conduit.
    - 90 degrees would create a vertical conduit, which is not valid for this logic.
    """
    angle_options = ["10", "22", "30", "45", "60", "Custom"]

    selected_option = forms.CommandSwitchWindow.show(
        angle_options,
        message="Select the slope angle:"
    )

    if not selected_option:
        cancel_script("Operation cancelled.")

    if selected_option == "Custom":
        angle_text = forms.ask_for_string(
            default="45",
            prompt="Enter the angle in degrees:",
            title="Conduit Slope"
        )

        if not angle_text:
            cancel_script("Operation cancelled.")

        try:
            angle_degrees = float(angle_text)
        except:
            cancel_script("Invalid angle.")
    else:
        angle_degrees = float(selected_option)

    if angle_degrees <= MIN_ALLOWED_ANGLE or angle_degrees >= MAX_ALLOWED_ANGLE:
        cancel_script("The angle must be greater than 0 and less than 90 degrees.")

    return angle_degrees


def ask_vertical_direction():
    """Ask if the new conduit should slope upward or downward."""
    selected_option = forms.CommandSwitchWindow.show(
        ["Up", "Down"],
        message="Select the vertical direction:"
    )

    if not selected_option:
        cancel_script("Operation cancelled.")

    return selected_option


def pick_conduit_and_connector():
    """
    Let the user pick a conduit and resolve the closest connector.

    Step-by-step logic:
    1. The user clicks a conduit near the endpoint where the new sloped segment should start.
    2. The script gets the selected conduit element.
    3. The script uses the picked point to find the closest conduit connector.
    4. That connector becomes the start point and direction reference.
    """
    with forms.WarningBar(title="Select a conduit near the desired endpoint"):
        try:
            reference = uidoc.Selection.PickObject(
                ObjectType.Element,
                ConduitSelectionFilter(),
                "Select a conduit near the endpoint where the new segment should be created"
            )
        except:
            cancel_script("Selection cancelled.")

    conduit = doc.GetElement(reference.ElementId)

    if not isinstance(conduit, Conduit):
        cancel_script("The selected element is not a conduit.")

    picked_point = reference.GlobalPoint
    connector = get_connector_at_point(conduit, picked_point)

    if not connector:
        cancel_script("Could not determine the closest connector to the selected point.")

    return conduit, connector


def get_horizontal_connector_direction(connector):
    """
    Get the horizontal direction from the selected connector.

    Connector.CoordinateSystem.BasisZ gives the connector direction.
    The Z component is removed because the new slope is calculated manually
    using horizontal distance plus vertical rise/drop.
    """
    connector_direction = connector.CoordinateSystem.BasisZ

    if not connector_direction:
        return None

    horizontal_direction = XYZ(
        connector_direction.X,
        connector_direction.Y,
        0.0
    )

    if horizontal_direction.GetLength() < POINT_TOLERANCE:
        return None

    return horizontal_direction.Normalize()


def calculate_sloped_end_point(start_point, horizontal_direction, angle_degrees, vertical_direction):
    """
    Calculate the endpoint of the new sloped conduit.

    Geometry logic:
    - The new conduit has a real length of 1 meter.
    - Horizontal component = cos(angle) * length.
    - Vertical component = sin(angle) * length.
    - If direction is Down, the vertical component becomes negative.
    """
    angle_radians = math.radians(angle_degrees)

    conduit_length = ONE_METER_IN_FEET
    horizontal_length = math.cos(angle_radians) * conduit_length
    vertical_length = math.sin(angle_radians) * conduit_length

    if vertical_direction == "Down":
        vertical_length = -vertical_length

    end_point = (
        start_point
        .Add(horizontal_direction.Multiply(horizontal_length))
        .Add(XYZ(0, 0, vertical_length))
    )

    return end_point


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


def create_sloped_conduit_from_connector(source_conduit, source_connector, angle_degrees, vertical_direction):
    """
    Create and connect the sloped conduit.

    Step-by-step logic:
    1. Use the selected connector origin as the start point.
    2. Get the horizontal direction from the selected connector.
    3. Calculate the sloped endpoint from angle and direction.
    4. Create the new conduit in a transaction.
    5. Create the elbow fitting in a separate transaction.
    6. Wrap both transactions in a TransactionGroup so they behave as one operation.
    """
    start_point = source_connector.Origin

    horizontal_direction = get_horizontal_connector_direction(source_connector)
    if not horizontal_direction:
        cancel_script(
            "Could not get a valid horizontal direction from the connector.\n"
            "This usually happens when the connector has an unexpected orientation."
        )

    end_point = calculate_sloped_end_point(
        start_point,
        horizontal_direction,
        angle_degrees,
        vertical_direction
    )

    with revit.TransactionGroup("Create Sloped Conduit"):
        with revit.Transaction("Create New Conduit"):
            new_conduit = create_conduit(
                source_conduit,
                start_point,
                end_point
            )

        with revit.Transaction("Connect With Elbow"):
            connect_conduits_with_elbow(
                source_conduit,
                new_conduit,
                start_point
            )


#========MAIN FUNCTION========
def main():
    """
    Main execution flow.

    The main function only coordinates the workflow:
    - Selection
    - User inputs
    - Geometry creation
    - Fitting connection
    """
    conduit, connector = pick_conduit_and_connector()
    angle_degrees = ask_angle()
    vertical_direction = ask_vertical_direction()

    create_sloped_conduit_from_connector(
        conduit,
        connector,
        angle_degrees,
        vertical_direction
    )


if __name__ == "__main__":
    main()