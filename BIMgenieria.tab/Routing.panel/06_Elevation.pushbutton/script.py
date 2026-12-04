# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Elevation"
__doc__ = """
Match the elevation of MEP elements.

====== How to =====
1. Select the elevation reference (Upper End Top, Lower End Bottom or Middle).
2. Pick one source element.
3. Pick one or more target elements.
4. Targets are moved vertically to match the source elevation.

====== Parameters =====
Works with the MEP categories supported by the lib: conduit, cable tray, pipe and duct.
- Upper End Top Elevation
- Lower End Bottom Elevation
- Middle Elevation

The target Reference Level is preserved. Pinned elements are skipped.

Author: Ing. Arq. Antonio Rojas
"""
#========DEVELOPMENT NOTES========
# 1. Maintain compatibility with IronPython 2.7.
# 2. Keep the script logic primarily in MAIN FUNCTION.
# 3. Avoid unnecessary functions. Use functions for repetitive or reusable logic.
# 4. Avoid creating classes unless strictly necessary.
# 5. Keep the code simple, readable, and easy to modify.
# 6. Prioritize the pyRevit wrapper for transactions, selection, and common operations.
# 7. Use Revit Python Wrapper (RPW) to simplify collectors, parameters, and element handling.
# 8. Use the native Revit API when greater control, flexibility, or advanced operations are required.
# 9. Use pyRevit forms for user interfaces.
# 10. Use pyRevit script and output to display results.
# 11. Avoid importing revit from RPW to prevent conflicts with the pyRevit revit module.
# 12. Avoid unnecessary wrappers when the native Revit API provides an equally simple solution.
# 13. Consult Revit API, pyRevit, and RPW documentation to verify methods, properties, and compatibility.

#========CHANGELOG========
# 2026-12-03 - Applied script template, translated to English, removed dead code.
#              Now restricted to the categories supported by the lib (conduit, cable tray,
#              pipe, duct): picks are filtered with is_supported_mep_element, so the
#              per-element category checks are gone. Fittings are no longer supported.
#              Reference Level is read with get_reference_level_id (mepcreate).
#              Removed: SUPPORTED_CATEGORIES, get_parameter_value, get_reference_levels,
#              the fitting / LocationPoint / connector fallbacks (unreachable for curves),
#              INSTANCE_REFERENCE_LEVEL_PARAM (family instances only), and the unused
#              imports and variables (app, output, clr, List).
#              The moved / skipped / errors lists were collected but never shown: they are
#              now reported when something was skipped or failed. Esc exits quietly.
#              Backup: script_backup_20261203.py

#========IMPORTS========
# Revit API
from Autodesk.Revit.DB import (
    BuiltInParameter,
    ElementTransformUtils,
    LocationCurve,
    XYZ,
)
from Autodesk.Revit.Exceptions import OperationCanceledException
from Autodesk.Revit.UI.Selection import ISelectionFilter, ObjectType

# pyRevit
from pyrevit import revit, forms, script

# BIMgenieria lib
from pyrevitmep.mepcreate import get_reference_level_id, is_supported_mep_element


#========VARIABLES========
doc    = revit.doc    # type: Document
uidoc  = revit.uidoc
output = script.get_output()

# Vertical differences smaller than this (feet) are ignored.
EPS = 1e-6

TOP    = "Upper End Top Elevation"
BOTTOM = "Lower End Bottom Elevation"
MIDDLE = "Middle Elevation"


#========UTILITY FUNCTIONS========
class MepSelectionFilter(ISelectionFilter):
    """PickObject filter: only the MEP curves supported by the lib."""

    def AllowElement(self, element):
        return is_supported_mep_element(element)

    def AllowReference(self, reference, point):
        return False


def get_element_elevation(element, elevation_type):
    """Return the elevation (feet) of a MEP curve for the given type, or None."""
    if elevation_type == MIDDLE:
        location = element.Location
        if isinstance(location, LocationCurve):
            curve = location.Curve
            return (curve.GetEndPoint(0).Z + curve.GetEndPoint(1).Z) / 2.0

    else:
        bip = BuiltInParameter.MEP_UPPER_TOP_ELEVATION if elevation_type == TOP \
            else BuiltInParameter.MEP_LOWER_BOTTOM_ELEVATION
        parameter = element.get_Parameter(bip)
        if parameter and parameter.HasValue:
            return parameter.AsDouble()

    # Geometric fallback
    bbox = element.get_BoundingBox(None)
    if bbox:
        if elevation_type == TOP:
            return bbox.Max.Z
        if elevation_type == BOTTOM:
            return bbox.Min.Z
        return (bbox.Min.Z + bbox.Max.Z) / 2.0

    return None


#========MAIN FUNCTION========
try:
    #------------------------------
    # INPUT 1: elevation type
    #------------------------------
    elevation_type = forms.CommandSwitchWindow.show(
        [TOP, BOTTOM, MIDDLE],
        message="Select the elevation type:"
    )
    if not elevation_type:
        script.exit()

    #------------------------------
    # INPUT 2: source element
    #------------------------------
    with forms.WarningBar(title="Select the source conduit, cable tray, pipe or duct"):
        source_ref = uidoc.Selection.PickObject(
            ObjectType.Element,
            MepSelectionFilter(),
            "Select the source element"
        )

    source = doc.GetElement(source_ref.ElementId)

    source_elevation = get_element_elevation(source, elevation_type)
    if source_elevation is None:
        forms.alert("Could not get the elevation of the source element.", exitscript=True)

    #------------------------------
    # INPUT 3: target elements
    #------------------------------
    with forms.WarningBar(title="Select the target conduits, cable trays, pipes or ducts"):
        target_refs = uidoc.Selection.PickObjects(
            ObjectType.Element,
            MepSelectionFilter(),
            "Select the target elements, then press Finish"
        )

    targets = [doc.GetElement(ref.ElementId) for ref in target_refs
               if ref.ElementId != source.Id]

    #------------------------------
    # MOVE TARGETS
    #------------------------------
    skipped = []    # (element, reason)
    errors  = []    # (element, message)

    with revit.Transaction("Match MEP Elevation"):
        for target in targets:
            try:
                if target.Pinned:
                    skipped.append((target, "Pinned"))
                    continue

                target_elevation = get_element_elevation(target, elevation_type)
                if target_elevation is None:
                    skipped.append((target, "Elevation could not be determined"))
                    continue

                delta_z = source_elevation - target_elevation
                if abs(delta_z) < EPS:
                    continue

                original_level_id = get_reference_level_id(target)

                ElementTransformUtils.MoveElement(doc, target.Id, XYZ(0.0, 0.0, delta_z))

                # Moving can reassign the Reference Level: restore it.
                level_param = target.get_Parameter(BuiltInParameter.RBS_START_LEVEL_PARAM)
                if (level_param and not level_param.IsReadOnly
                        and level_param.AsElementId() != original_level_id):
                    level_param.Set(original_level_id)

            except Exception as ex:
                errors.append((target, str(ex)))

    #------------------------------
    # REPORT
    #------------------------------
    if skipped or errors:
        output.print_md("## Elevation: elements not moved")
        for element, reason in skipped:
            output.print_md("- {} - skipped: {}".format(output.linkify(element.Id), reason))
        for element, message in errors:
            output.print_md("- {} - error: {}".format(output.linkify(element.Id), message))

except OperationCanceledException:
    pass
