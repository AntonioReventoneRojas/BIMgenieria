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
from pyrevit import revit, DB, forms
from pyrevit.revit import Transaction
from Autodesk.Revit.DB import BuiltInCategory, BuiltInParameter, XYZ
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


with Transaction("Create conduit and connect fittings", doc=doc):
    new_conduit = create_conduit(
        first_conduit,
        first_point,
        second_point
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
        second_point
    )