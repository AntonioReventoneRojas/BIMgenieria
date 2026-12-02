# -*- coding: utf-8 -*-

from pyrevit import DB, forms, revit
from Autodesk.Revit.DB.Electrical import Conduit, CableTray
from Autodesk.Revit.DB.Mechanical import Duct
from Autodesk.Revit.DB.Plumbing import Pipe
from Autodesk.Revit.UI.Selection import ObjectType

# Helper de pyRevit para ElementId compatible entre versiones de Revit.
from pyrevit.compat import get_elementid_value_func

get_element_id_value = get_elementid_value_func()


# Helper from BIMgenieria.extension/lib/pyrevitmep/meputils.py
from pyrevitmep.meputils import get_connector_manager

# Helper from BIMgenieria.extension/lib/pyrevitmep/meputils.py
from pyrevitmep.meputils import get_connector_closest_to


__title__ = "Bend Up / Down"

doc = revit.doc
uidoc = revit.uidoc

DROP_LENGTH_MM = 1000.0
DROP_LENGTH_FEET = DROP_LENGTH_MM / 304.8


def cancel_script(message="Operation cancelled."):
    forms.alert(message, exitscript=True)


def ask_direction():
    """
    Keeps displaying the CommandSwitchWindow until the user selects
    Up, Down or explicitly chooses Cancel.
    """

    selection = None

    while selection is None:
        selection = forms.CommandSwitchWindow.show(
            ["Up", "Down", "Cancel"],
            message="Select bend direction:"
        )

        if selection == "Cancel":
            cancel_script()

    return selection


def get_open_connector_closest_to(element, point):
    """
    Returns the closest unconnected connector to the picked point.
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
    return get_connector_closest_to(open_connectors, point)


def get_reference_level_id(element):
    reference_level = getattr(element, "ReferenceLevel", None)

    if reference_level:
        return reference_level.Id

    return DB.ElementId.InvalidElementId


# TODO(helper): Move this generic MEP creation helper to lib/pyrevitmep.
def create_vertical_segment(source, start_point, end_point):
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

    if isinstance(source, Duct):
        mep_system = getattr(source, "MEPSystem", None)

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
        mep_system = getattr(source, "MEPSystem", None)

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

    cancel_script("Unsupported element type.")


# TODO(helper): Move MEP size-copying helper to lib/pyrevitmep.
def copy_parameter(source, target, parameter_name):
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

    target_parameter.Set(source_parameter.AsDouble())


# TODO(helper): Move this MEP size helper to lib/pyrevitmep.
def copy_mep_size(source, target):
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
    The category is validated only after selection.
    """

    with forms.WarningBar(
        title=(
            "Select a conduit, cable tray, pipe or duct "
            "near an open end"
        )
    ):
        try:
            reference = uidoc.Selection.PickObject(
                ObjectType.Element,
                "Select a conduit, cable tray, pipe or duct"
            )

        except Exception:
            cancel_script("Selection cancelled.")

    element = doc.GetElement(reference.ElementId)

    if not element or not element.Category:
        cancel_script(
            "The selected element does not have a valid category."
        )

    # Possible categories supported by this command.
    possible_categories = [
        int(DB.BuiltInCategory.OST_Conduit),
        int(DB.BuiltInCategory.OST_CableTray),
        int(DB.BuiltInCategory.OST_PipeCurves),
        int(DB.BuiltInCategory.OST_DuctCurves),
    ]

    # Compatible ElementId value for Revit versions before and after 2024.
    selected_category_id = get_element_id_value(
        element.Category.Id
    )

    if selected_category_id not in possible_categories:
        cancel_script(
            "Select a conduit, cable tray, pipe or duct."
        )

    return element, reference.GlobalPoint

def create_bend(source, picked_point, direction):
    connector = get_open_connector_closest_to(
        source,
        picked_point
    )

    if not connector:
        cancel_script(
            "The selected element has no unconnected end."
        )

    start_point = connector.Origin

    vertical_value = DROP_LENGTH_FEET

    if direction == "Down":
        vertical_value = -DROP_LENGTH_FEET

    end_point = start_point.Add(
        DB.XYZ(0, 0, vertical_value)
    )

    with revit.TransactionGroup(
        "Create {} Bend".format(direction)
    ):

        with revit.Transaction(
            "Create vertical MEP segment"
        ):
            new_segment = create_vertical_segment(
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
                get_connector_manager(new_segment).Connectors,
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
                    "Details:\n{}".format(error)
                )


def main():
    direction = ask_direction()
    source, picked_point = pick_element()
    create_bend(source, picked_point, direction)


if __name__ == "__main__":
    main()