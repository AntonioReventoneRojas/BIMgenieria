# coding: utf8
"""Connector and ConnectorManager helpers.

Scope: everything related to connectors. Element creation lives in mepcreate.py.
This module never shows UI (no forms.alert): it returns None or raises.

CHANGELOG
2026-12-02 - Added get_open_connectors, get_open_connector_closest_to and
             get_connector_direction (moved from the Bend RL / Bend UD scripts).
"""
from Autodesk.Revit.DB import Element, ConnectorManager, ConnectorSet, Connector, XYZ

# Vectors shorter than this (feet) are considered zero length.
TOLERANCE = 1e-6


class NoConnectorManagerError(LookupError):
    pass


def get_connector_manager(element):
    # type: (Element) -> ConnectorManager
    """Return element connector manager"""
    try:
        # Return ConnectorManager for pipes, ducts etc…
        return element.ConnectorManager
    except AttributeError:
        pass

    try:
        # Return ConnectorManager for family instances etc…
        return element.MEPModel.ConnectorManager
    except AttributeError:
        raise NoConnectorManagerError("Cannot find connector manager in given element")


def get_connector_closest_to(connectors, xyz):
    # type: (ConnectorSet, XYZ) -> Connector
    """Get connector from connector set or any iterable closest to an XYZ point"""
    min_distance = float("inf")
    closest_connector = None
    for connector in connectors:
        distance = connector.Origin.DistanceTo(xyz)
        if distance < min_distance:
            min_distance = distance
            closest_connector = connector
    return closest_connector


def get_open_connectors(element):
    # type: (Element) -> list
    """Return the connectors of an element that are not connected."""
    connector_manager = get_connector_manager(element)
    return [c for c in connector_manager.Connectors if not c.IsConnected]


def get_open_connector_closest_to(element, xyz):
    # type: (Element, XYZ) -> Connector
    """Return the unconnected connector closest to xyz, or None if there is none."""
    open_connectors = get_open_connectors(element)
    if not open_connectors:
        return None
    return get_connector_closest_to(open_connectors, xyz)


def get_connector_direction(connector):
    # type: (Connector) -> XYZ
    """Return the normalized outward direction (BasisZ) of a connector.

    Returns None if the direction cannot be determined.
    """
    try:
        direction = connector.CoordinateSystem.BasisZ
    except Exception:
        return None

    if not direction or direction.GetLength() <= TOLERANCE:
        return None

    return direction.Normalize()
