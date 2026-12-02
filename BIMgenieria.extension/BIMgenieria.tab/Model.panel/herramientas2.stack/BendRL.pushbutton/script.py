# -*- coding: utf-8 -*-

from pyrevit import DB, forms, revit
from pyrevit.compat import get_elementid_value_func

from Autodesk.Revit.DB.Electrical import Conduit, CableTray
from Autodesk.Revit.DB.Mechanical import Duct
from Autodesk.Revit.DB.Plumbing import Pipe
from Autodesk.Revit.UI.Selection import ObjectType


# Helper de pyRevit compatible con Revit 2023-2026.
get_element_id_value = get_elementid_value_func()


# Helpers de BIMgenieria.extension/lib/pyrevitmep/meputils.py
from pyrevitmep.meputils import get_connector_manager
from pyrevitmep.meputils import get_connector_closest_to


__title__ = "Bend Left / Right"

__doc__ = """
Select Left or Right and then click an open-ended conduit,
cable tray, pipe or duct.

The command creates a 90-degree bend toward the selected side,
using the selected connector direction as reference.
"""


doc = revit.doc
uidoc = revit.uidoc


# Revit internal units are feet.
BEND_LENGTH_MM = 1000.0
BEND_LENGTH_FEET = BEND_LENGTH_MM / 304.8
TOLERANCE = 1e-6


def cancel_script(message="Operation cancelled."):
    forms.alert(message, exitscript=True)


def ask_side():
    """
    Keeps the CommandSwitchWindow visible until the user selects
    Left, Right or Cancel.
    """

    selection = None

    while selection is None:
        selection = forms.CommandSwitchWindow.show(
            ["Left", "Right", "Cancel"],
            message="Select bend direction:"
        )

        if selection == "Cancel":
            cancel_script()

    return selection


def get_open_connector_closest_to(element, point):
    """
    Returns the closest unconnected connector to the picked point.

    Helper source:
    BIMgenieria.extension/lib/pyrevitmep/meputils.py
    """

    # Helper from BIMgenieria.extension/lib/pyrevitmep/meputils.py
    connector_manager = get_connector_manager(element)

    open_connectors = [
        connector
        for connector in connector_manager.Connectors
        if not connector.IsConnected
    ]

    if not open_connectors:
        return None

    # Helper from BIMgenieria.extension/lib/pyrevitmep/meputils.py
    return get_connector_closest_to(
        open_connectors,
        point
    )


def get_reference_level_id(element):
    """
    Returns the reference level ID of the selected MEP element.
    """

    reference_level = getattr(
        element,
        "ReferenceLevel",
        None
    )

    if reference_level:
        return reference_level.Id

    return DB.ElementId.InvalidElementId


def get_mep_system(element):
    """
    Safely returns the MEP system of an element.
    """

    try:
        return element.MEPSystem
    except Exception:
        return None


# TODO(helper): Move this generic MEP creation helper to lib/pyrevitmep.
def create_side_segment(source, start_point, end_point):
    """
    Creates a new conduit, cable tray, pipe or duct.
    """

    type_id = source.GetTypeId()
    level_id = get_reference_level_id(source)

    if isinstance(source, Conduit):
        return Conduit.Create(
            doc,
            type_id,
            start_point,
            end_point,
            level_id
        )

    if isinstance(source, CableTray):
        return CableTray.Create(
            doc,
            type_id,
            start_point,
            end_point,
            level_id
        )

    mep_system = get_mep_system(source)

    if isinstance(source, Duct):
        if mep_system:
            return Duct.Create(
                doc,
                mep_system.GetTypeId(),
                type_id,
                level_id,
                start_point,
                end_point
            )

        return Duct.Create(
            doc,
            type_id,
            level_id,
            start_point,
            end_point
        )

    if isinstance(source, Pipe):
        if mep_system:
            return Pipe.Create(
                doc,
                mep_system.GetTypeId(),
                type_id,
                level_id,
                start_point,
                end_point
            )

        return Pipe.Create(
            doc,
            type_id,
            level_id,
            start_point,
            end_point
        )

    cancel_script(
        "The selected element type is not supported."
    )


# TODO(helper): Move size-copying logic to lib/pyrevitmep.
def copy_parameter(source, target, parameter_name):
    """
    Copies a numeric parameter when it exists and is writable.
    """

    parameter_id = getattr(
        DB.BuiltInParameter,
        parameter_name,
        None
    )

    if parameter_id is None:
        return

    source_parameter = source.get_Parameter(parameter_id)
    target_parameter = target.get_Parameter(parameter_id)

    if not source_parameter or not target_parameter:
        return

    if not source_parameter.HasValue:
        return

    if target_parameter.IsReadOnly:
        return

    target_parameter.Set(
        source_parameter.AsDouble()
    )


# TODO(helper): Move this MEP size helper to lib/pyrevitmep.
def copy_mep_size(source, target):
    """
    Copies conduit, cable tray, pipe or duct dimensions.
    """

    if isinstance(source, Conduit):
        copy_parameter(
            source,
            target,
            "RBS_CONDUIT_DIAMETER_PARAM"
        )

    elif isinstance(source, CableTray):
        copy_parameter(
            source,
            target,
            "RBS_CABLETRAY_WIDTH_PARAM"
        )

        copy_parameter(
            source,
            target,
            "RBS_CABLETRAY_HEIGHT_PARAM"
        )

    elif isinstance(source, Pipe):
        copy_parameter(
            source,
            target,
            "RBS_PIPE_DIAMETER_PARAM"
        )

    elif isinstance(source, Duct):
        copy_parameter(
            source,
            target,
            "RBS_DUCT_WIDTH_PARAM"
        )

        copy_parameter(
            source,
            target,
            "RBS_DUCT_HEIGHT_PARAM"
        )

        copy_parameter(
            source,
            target,
            "RBS_DUCT_DIAMETER_PARAM"
        )


def pick_element():
    """
    Selects any element first.
    The category is validated after selection.
    """

    with forms.WarningBar(
        title=(
            "Select an open-ended conduit, cable tray, pipe or duct"
        )
    ):
        try:
            reference = uidoc.Selection.PickObject(
                ObjectType.Element,
                "Select a conduit, cable tray, pipe or duct"
            )

        except Exception:
            cancel_script("Selection cancelled.")

    element = doc.GetElement(
        reference.ElementId
    )

    if not element or not element.Category:
        cancel_script(
            "The selected element has no valid category."
        )

    possible_categories = [
        int(DB.BuiltInCategory.OST_Conduit),
        int(DB.BuiltInCategory.OST_CableTray),
        int(DB.BuiltInCategory.OST_PipeCurves),
        int(DB.BuiltInCategory.OST_DuctCurves),
    ]

    # Compatible with Revit versions before and after Revit 2024.
    selected_category_id = get_element_id_value(
        element.Category.Id
    )

    if selected_category_id not in possible_categories:
        cancel_script(
            "Select a conduit, cable tray, pipe or duct."
        )

    return element, reference.GlobalPoint


def get_connector_direction(connector):
    """
    Gets the outward direction of the selected connector.
    """

    try:
        direction = connector.CoordinateSystem.BasisZ
    except Exception:
        return None

    if not direction:
        return None

    if direction.GetLength() <= TOLERANCE:
        return None

    return direction.Normalize()


def get_reference_up_direction(forward_direction):
    """
    Gets a stable Up direction.

    Global Z is preferred. If the connector is vertical,
    the active view orientation is used.
    """

    global_up = DB.XYZ.BasisZ

    if abs(
        forward_direction.DotProduct(global_up)
    ) < 0.999:
        return global_up

    active_view = doc.ActiveView

    try:
        view_up = active_view.UpDirection

        if abs(
            forward_direction.DotProduct(view_up)
        ) < 0.999:
            return view_up.Normalize()

    except Exception:
        pass

    try:
        view_right = active_view.RightDirection

        if abs(
            forward_direction.DotProduct(view_right)
        ) < 0.999:
            return view_right.Normalize()

    except Exception:
        pass

    # Final fallback.
    return DB.XYZ.BasisY


def get_left_or_right_direction(connector, side):
    """
    Calculates the side direction using the connector direction.

    Left  = Up x Forward
    Right = Forward x Up
    """

    forward_direction = get_connector_direction(
        connector
    )

    if not forward_direction:
        cancel_script(
            "Could not determine the connector direction."
        )

    up_direction = get_reference_up_direction(
        forward_direction
    )

    if side == "Left":
        side_direction = up_direction.CrossProduct(
            forward_direction
        )
    else:
        side_direction = forward_direction.CrossProduct(
            up_direction
        )

    if side_direction.GetLength() <= TOLERANCE:
        cancel_script(
            "Could not calculate the left/right direction."
        )

    return side_direction.Normalize()


def create_bend(source, picked_point, side):
    """
    Creates a side segment and connects it with an elbow fitting.
    """

    source_connector = get_open_connector_closest_to(
        source,
        picked_point
    )

    if not source_connector:
        cancel_script(
            "The selected element has no open connector."
        )

    start_point = source_connector.Origin

    side_direction = get_left_or_right_direction(
        source_connector,
        side
    )

    end_point = start_point.Add(
        side_direction.Multiply(
            BEND_LENGTH_FEET
        )
    )

    with revit.TransactionGroup(
        "Create {} Bend".format(side)
    ):

        with revit.Transaction(
            "Create side MEP segment"
        ):
            new_segment = create_side_segment(
                source,
                start_point,
                end_point
            )

            copy_mep_size(
                source,
                new_segment
            )

            doc.Regenerate()

        with revit.Transaction(
            "Create elbow fitting"
        ):
            source_connector = get_open_connector_closest_to(
                source,
                start_point
            )

            # Helper from BIMgenieria.extension/lib/pyrevitmep/meputils.py
            new_connector = get_connector_closest_to(
                get_connector_manager(
                    new_segment
                ).Connectors,
                start_point
            )

            if not source_connector or not new_connector:
                cancel_script(
                    "Could not resolve the connectors."
                )

            try:
                doc.Create.NewElbowFitting(
                    source_connector,
                    new_connector
                )

            except Exception as error:
                cancel_script(
                    "Could not create the elbow fitting.\n\n"
                    "Possible causes:\n"
                    "- The selected element is not routable.\n"
                    "- No compatible fitting is available.\n"
                    "- The connector direction is invalid.\n\n"
                    "Details:\n{}".format(error)
                )


def main():
    side = ask_side()
    source, picked_point = pick_element()
    create_bend(
        source,
        picked_point,
        side
    )


if __name__ == "__main__":
    main()