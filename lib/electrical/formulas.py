# coding: utf8
from Autodesk.Revit.DB import UnitUtils, UnitTypeId


def from_internal(value, unit_type_id):
    if value is None:
        return None
    try:
        return UnitUtils.ConvertFromInternalUnits(float(value), unit_type_id)
    except:
        return None


def to_amperes(value):
    return from_internal(value, UnitTypeId.Amperes)


def to_volts(value):
    return from_internal(value, UnitTypeId.Volts)


def to_meters(value):
    return from_internal(value, UnitTypeId.Meters)




def calculate_in_nominal(apparent_current, e_fu, e_fa, e_ft, e_wf):
    """
    Calculates the nominal current E_DIN.

    Formula:
        ((Apparent Current * E_FU * 1.25) / (E_FA * E_FT)) / E_WF
    """
    try:
        apparent_current = float(apparent_current)
        e_fu = float(e_fu)
        e_fa = float(e_fa)
        e_ft = float(e_ft)
        e_wf = float(e_wf)

        if e_fa == 0 or e_ft == 0 or e_wf == 0:
            return None

        return ((apparent_current * e_fu * 1.25) / (e_fa * e_ft)) / e_wf

    except:
        return None