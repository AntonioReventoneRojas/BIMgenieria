# coding: utf8
"""MEP element creation helpers (conduit, cable tray, pipe, duct).

Scope: creation of MEP objects. Connector queries live in meputils.py.

Design rule: this module NEVER shows UI (no forms.alert, no exitscript).
Failures are raised as exceptions; the calling script decides how to
report them to the user.

CHANGELOG
2026-12-02 - Fixed duct size parameters: RBS_DUCT_WIDTH/HEIGHT/DIAMETER_PARAM do not exist,
             the real ones are RBS_CURVE_WIDTH/HEIGHT/DIAMETER_PARAM (size was never copied).
2026-12-02 - Added split_pipe_at_point, connect_with_tee and TeeCreationError (Roll In).
2026-12-02 - Added get_line_intersection_2d and connect_with_elbow
             (moved from the 90 Kick Offset script).
2026-12-02 - Initial version. Extracted from Bend RL / Bend UD scripts:
             create_mep_segment, copy_mep_size, get_reference_level_id,
             is_supported_mep_element, create_elbow_segment.
"""
from Autodesk.Revit.DB import BuiltInParameter, ElementId, XYZ
from Autodesk.Revit.DB.Electrical import Conduit, CableTray
from Autodesk.Revit.DB.Mechanical import Duct
from Autodesk.Revit.DB.Plumbing import Pipe, PlumbingUtils

from pyrevit import revit

from pyrevitmep.meputils import (
    get_connector_manager,
    get_connector_closest_to,
    get_open_connector_closest_to,
)

# Classes supported by the creation helpers.
SUPPORTED_TYPES = (Conduit, CableTray, Pipe, Duct)

# Size parameters copied from a source element to a new one.
SIZE_PARAMETERS = (
    (Conduit, ("RBS_CONDUIT_DIAMETER_PARAM",)),
    (CableTray, ("RBS_CABLETRAY_WIDTH_PARAM", "RBS_CABLETRAY_HEIGHT_PARAM")),
    (Pipe, ("RBS_PIPE_DIAMETER_PARAM",)),
    (Duct, ("RBS_CURVE_WIDTH_PARAM", "RBS_CURVE_HEIGHT_PARAM", "RBS_CURVE_DIAMETER_PARAM")),
)


# Two 2D directions with a cross product below this are considered parallel.
PARALLEL_TOLERANCE = 1e-4


class UnsupportedElementError(TypeError):
    """The element is not a conduit, cable tray, pipe or duct."""
    pass


class NoOpenConnectorError(LookupError):
    """The element has no unconnected connector."""
    pass


class ElbowCreationError(RuntimeError):
    """Revit could not create the elbow fitting."""
    pass


class TeeCreationError(RuntimeError):
    """Revit could not create the tee / wye fitting."""
    pass


def is_supported_mep_element(element):
    """True if element is a conduit, cable tray, pipe or duct."""
    return isinstance(element, SUPPORTED_TYPES)


def get_reference_level_id(element):
    """Return the ReferenceLevel ElementId of an element, or InvalidElementId."""
    reference_level = getattr(element, "ReferenceLevel", None)
    if reference_level:
        return reference_level.Id
    return ElementId.InvalidElementId


def get_mep_system(element):
    """Safely return the MEPSystem of an element, or None."""
    try:
        return element.MEPSystem
    except Exception:
        return None


def create_mep_segment(doc, source, start_point, end_point):
    """Create a segment of the same family/type/level/system as source.

    Must be called inside a transaction.
    Raises UnsupportedElementError for unsupported elements.
    """
    type_id = source.GetTypeId()
    level_id = get_reference_level_id(source)

    if isinstance(source, Conduit):
        return Conduit.Create(doc, type_id, start_point, end_point, level_id)

    if isinstance(source, CableTray):
        return CableTray.Create(doc, type_id, start_point, end_point, level_id)

    if isinstance(source, (Duct, Pipe)):
        creator = Duct if isinstance(source, Duct) else Pipe
        mep_system = get_mep_system(source)

        if mep_system:
            return creator.Create(
                doc, mep_system.GetTypeId(), type_id, level_id, start_point, end_point
            )
        return creator.Create(doc, type_id, level_id, start_point, end_point)

    raise UnsupportedElementError(
        "Unsupported element type: {}".format(type(source).__name__)
    )


def copy_parameter(source, target, parameter_name):
    """Copy a numeric BuiltInParameter (by name) when it exists and is writable."""
    parameter_id = getattr(BuiltInParameter, parameter_name, None)
    if parameter_id is None:
        return

    source_parameter = source.get_Parameter(parameter_id)
    target_parameter = target.get_Parameter(parameter_id)

    if not source_parameter or not target_parameter:
        return
    if not source_parameter.HasValue or target_parameter.IsReadOnly:
        return

    target_parameter.Set(source_parameter.AsDouble())


def copy_mep_size(source, target):
    """Copy conduit / cable tray / pipe / duct dimensions from source to target.

    Must be called inside a transaction.
    """
    for element_type, parameter_names in SIZE_PARAMETERS:
        if isinstance(source, element_type):
            for name in parameter_names:
                copy_parameter(source, target, name)
            return


def get_line_intersection_2d(point_a, dir_a, point_b, dir_b):
    """Return the plan (XY) intersection of two infinite lines as XYZ with Z = 0.

        point_a + t * dir_a
        point_b + u * dir_b

    Only X and Y are used. Returns None if the lines are parallel.
    """
    denominator = (dir_a.X * dir_b.Y) - (dir_a.Y * dir_b.X)

    if abs(denominator) < PARALLEL_TOLERANCE:
        return None

    delta_x = point_b.X - point_a.X
    delta_y = point_b.Y - point_a.Y

    t = ((delta_x * dir_b.Y) - (delta_y * dir_b.X)) / denominator

    return XYZ(point_a.X + (t * dir_a.X), point_a.Y + (t * dir_a.Y), 0.0)


def connect_with_elbow(doc, element_a, element_b, point):
    """Join element_a and element_b with an elbow fitting at point.

    Uses the connector of each element closest to point.
    Must be called inside a transaction, after Regenerate if the elements
    were just moved or created.

    Raises:
        NoOpenConnectorError, ElbowCreationError
    """
    connector_a = get_connector_closest_to(get_connector_manager(element_a).Connectors, point)
    connector_b = get_connector_closest_to(get_connector_manager(element_b).Connectors, point)

    if not connector_a or not connector_b:
        raise NoOpenConnectorError("Could not find connectors for the elbow.")

    try:
        return doc.Create.NewElbowFitting(connector_a, connector_b)
    except Exception as error:
        raise ElbowCreationError(str(error))


def split_pipe_at_point(doc, pipe, point):
    """Break a pipe in two at point and return the NEW pipe (the part after point).

    The original pipe keeps its start and now ends at point.
    Must be called inside a transaction. Pipes only.
    """
    new_pipe_id = PlumbingUtils.BreakCurve(doc, pipe.Id, point)
    return doc.GetElement(new_pipe_id)


def connect_with_tee(doc, run_a, run_b, branch, point):
    """Join two collinear runs and a branch with a tee/wye fitting at point.

    Revit picks tee or wye from the routing preferences and the branch angle.
    Uses the connector of each element closest to point.
    Must be called inside a transaction, after Regenerate.

    Raises:
        NoOpenConnectorError, TeeCreationError
    """
    connectors = []

    for element in (run_a, run_b, branch):
        connector = get_connector_closest_to(get_connector_manager(element).Connectors, point)
        if not connector:
            raise NoOpenConnectorError("Could not find connectors for the tee.")
        connectors.append(connector)

    try:
        return doc.Create.NewTeeFitting(connectors[0], connectors[1], connectors[2])
    except Exception as error:
        raise TeeCreationError(str(error))


def create_elbow_segment(doc, source, source_connector, end_point, name="Create Bend"):
    """Create a new segment from source_connector to end_point and join it
    to source with an elbow fitting.

    Opens its own TransactionGroup + 2 transactions (pyRevit wrappers).
    If anything raises, the whole group is rolled back.

    Raises:
        UnsupportedElementError, NoOpenConnectorError, ElbowCreationError
    """
    start_point = source_connector.Origin

    with revit.TransactionGroup(name):

        with revit.Transaction("Create MEP segment"):
            new_segment = create_mep_segment(doc, source, start_point, end_point)
            copy_mep_size(source, new_segment)
            doc.Regenerate()

        with revit.Transaction("Create elbow fitting"):
            # Connectors are re-read after Regenerate.
            fresh_source_connector = get_open_connector_closest_to(source, start_point)
            new_connector = get_connector_closest_to(
                get_connector_manager(new_segment).Connectors, start_point
            )

            if not fresh_source_connector or not new_connector:
                raise NoOpenConnectorError("Could not resolve the connectors.")

            try:
                doc.Create.NewElbowFitting(fresh_source_connector, new_connector)
            except Exception as error:
                raise ElbowCreationError(str(error))

    return new_segment
