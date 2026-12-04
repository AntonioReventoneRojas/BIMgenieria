# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Multi-Run Select"
__doc__ = """ 
====== How to =====
Pre-select one or more MEP elements, then run the script.
If nothing is pre-selected, the script will ask you to select elements.

The script will find every element connected through connectors
to the networks that contain the selected elements.

At the end, the active Revit selection is replaced with all found elements.

====== Parameters =====
Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
from pyrevit import revit, DB, script, forms
from pyrevit.compat import get_elementid_value_func
from Autodesk.Revit.Exceptions import OperationCanceledException
from System.Collections.Generic import List


#========UTILITY FUNCTIONS========
get_element_id_value = get_elementid_value_func()


def get_connectors(element):
    """Return element connectors when available."""
    if not element:
        return []

    try:
        if hasattr(element, "ConnectorManager") and element.ConnectorManager:
            return list(element.ConnectorManager.Connectors)
    except:
        pass

    try:
        if hasattr(element, "MEPModel") and element.MEPModel and element.MEPModel.ConnectorManager:
            return list(element.MEPModel.ConnectorManager.Connectors)
    except:
        pass

    return []


def get_connected_owners(element):
    """Return unique elements physically connected to the given element."""
    connected = []

    for conn in get_connectors(element):
        try:
            for ref in conn.AllRefs:
                owner = ref.Owner

                if owner and owner.Id != element.Id:
                    connected.append(owner)
        except:
            continue

    unique = {}
    for el in connected:
        try:
            unique[get_element_id_value(el.Id)] = el
        except:
            continue

    return unique.values()


def get_connected_network(start_elements):
    """Return all elements connected to the networks of the start elements."""
    network = {}
    queue = []

    for el in start_elements:
        try:
            el_id_value = get_element_id_value(el.Id)
            network[el_id_value] = el
            queue.append(el)
        except:
            continue

    while queue:
        current = queue.pop(0)

        for connected in get_connected_owners(current):
            try:
                connected_id_value = get_element_id_value(connected.Id)
            except:
                continue

            if connected_id_value in network:
                continue

            network[connected_id_value] = connected
            queue.append(connected)

    return network.values()


def get_preselected_elements():
    """Return current Revit pre-selected elements."""
    elements = []

    try:
        selected_ids = revit.uidoc.Selection.GetElementIds()
    except:
        return elements

    if not selected_ids or selected_ids.Count == 0:
        return elements

    for element_id in selected_ids:
        try:
            element = revit.doc.GetElement(element_id)
            if element:
                elements.append(element)
        except:
            continue

    return elements


def get_user_start_elements():
    """Use pre-selection first. If empty, ask user to select elements."""
    preselected_elements = get_preselected_elements()

    if preselected_elements:
        return preselected_elements

    try:
        with forms.WarningBar(title="Select elements to collect their connected networks"):
            return revit.pick_elements(
                "Select elements to collect their connected networks."
            )

    except OperationCanceledException:
        script.exit()
    except:
        return []


#========MAIN FUNCTION========
def main():
    output = script.get_output()

    picked_elements = get_user_start_elements()

    if not picked_elements:
        print("No elements were selected.")
        return

    network_elements = get_connected_network(picked_elements)

    element_ids = List[DB.ElementId]()

    for el in network_elements:
        try:
            element_ids.Add(el.Id)
        except:
            continue

    if element_ids.Count == 0:
        print("No connected elements were found.")
        return

    revit.uidoc.Selection.SetElementIds(element_ids)

    #print("Originally selected elements: {}".format(len(picked_elements)))
    #print("Elements found in connected networks: {}".format(element_ids.Count))
    #print(output.linkify(list(element_ids), "Show connected network selection"))


main()