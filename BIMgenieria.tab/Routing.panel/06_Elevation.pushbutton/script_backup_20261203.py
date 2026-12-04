# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Elevation"
__doc__ = """
Match elevation of MEP elements.

====== How to =====
1. Select the elevation reference.
2. Select one source MEP element.
3. Select one or more target MEP elements.
4. Targets are moved vertically to match the selected elevation.

====== Parameters =====
Upper End Top Elevation
Lower End Bottom Elevation
Middle Elevation

For MEP curves, elevation parameters are used when available.
For fittings, geometric fallback is used.

The target Reference Level is preserved.
"""

#========IMPORTS========
from Autodesk.Revit.DB import *

#pyRevit
from pyrevit import revit, forms, script


#.NET Imports
import clr
clr.AddReference('System')
from System.Collections.Generic import List

#========VARIABLES========
doc    = __revit__.ActiveUIDocument.Document
uidoc  = __revit__.ActiveUIDocument
app    = __revit__.Application
output = script.get_output()

# Supported MEP categories
SUPPORTED_CATEGORIES = [
    BuiltInCategory.OST_Conduit,
    BuiltInCategory.OST_PipeCurves,
    BuiltInCategory.OST_DuctCurves,
    BuiltInCategory.OST_CableTray,

    # Fittings
    BuiltInCategory.OST_ConduitFitting,
    BuiltInCategory.OST_PipeFitting,
    BuiltInCategory.OST_DuctFitting,
    BuiltInCategory.OST_CableTrayFitting,
]

#========UTILITY FUNCTIONS========

def get_parameter_value(element, built_in_parameter):
    param = element.get_Parameter(built_in_parameter)

    if param and param.StorageType == StorageType.Double:
        return param.AsDouble()

    return None


def get_element_elevation(element, elevation_type):
    # -----------------------------------------
    # 1. Try Revit native MEP elevation params
    # -----------------------------------------

    if elevation_type == "Upper End Top Elevation":
        value = get_parameter_value(
            element,
            BuiltInParameter.MEP_UPPER_TOP_ELEVATION
        )

        if value is not None:
            return value

    elif elevation_type == "Lower End Bottom Elevation":
        value = get_parameter_value(
            element,
            BuiltInParameter.MEP_LOWER_BOTTOM_ELEVATION
        )

        if value is not None:
            return value

    # -----------------------------------------
    # 2. Middle elevation from Location
    # -----------------------------------------

    if elevation_type == "Middle Elevation":

        location = element.Location

        if isinstance(location, LocationCurve):
            curve = location.Curve

            if curve:
                p0 = curve.GetEndPoint(0)
                p1 = curve.GetEndPoint(1)

                return (p0.Z + p1.Z) / 2.0

        if isinstance(location, LocationPoint):
            return location.Point.Z

        # Fallback for fittings/family instances
        if isinstance(element, FamilyInstance):

            try:
                mep_model = element.MEPModel

                if mep_model:
                    connectors = mep_model.ConnectorManager.Connectors

                    z_values = []

                    for connector in connectors:
                        if connector.ConnectorType != ConnectorType.Logical:
                            z_values.append(connector.Origin.Z)

                    if z_values:
                        return sum(z_values) / len(z_values)

            except Exception:
                pass

    # -----------------------------------------
    # 3. Geometric fallback for fittings
    # -----------------------------------------

    bbox = element.get_BoundingBox(None)

    if bbox:
        if elevation_type == "Upper End Top Elevation":
            return bbox.Max.Z

        elif elevation_type == "Lower End Bottom Elevation":
            return bbox.Min.Z

        elif elevation_type == "Middle Elevation":
            return (bbox.Min.Z + bbox.Max.Z) / 2.0

    return None


def get_reference_levels(element):
    levels = []

    for bip in [
        BuiltInParameter.RBS_START_LEVEL_PARAM,
        BuiltInParameter.INSTANCE_REFERENCE_LEVEL_PARAM
    ]:
        try:
            param = element.get_Parameter(bip)

            if param and param.StorageType == StorageType.ElementId:
                levels.append((param, param.AsElementId()))

        except Exception:
            pass

    return levels


#========MAIN FUNCTION========

# Select elevation type
options = [
    "Upper End Top Elevation",
    "Lower End Bottom Elevation",
    "Middle Elevation"
]

selected_option = forms.CommandSwitchWindow.show(
    options,
    message="Selecciona el tipo de elevación:"
)

if not selected_option:
    script.exit()


# Select source
with forms.WarningBar(
        title="Selecciona el elemento MEP fuente:"):

    source_element = revit.pick_element(
        "Selecciona el elemento fuente"
    )

if not source_element:
    script.exit()


# Validate source
if not source_element.Category:
    forms.alert(
        "El elemento fuente no tiene categoría.",
        title="Elevation"
    )
    script.exit()

source_category = source_element.Category.BuiltInCategory

if source_category not in SUPPORTED_CATEGORIES:
    forms.alert(
        "El elemento fuente no es un MEP Curve/Fitting compatible.",
        title="Elevation"
    )
    script.exit()


# Get source elevation
source_elevation = get_element_elevation(
    source_element,
    selected_option
)

if source_elevation is None:
    forms.alert(
        "No se pudo obtener la elevación del elemento fuente.",
        title="Elevation"
    )
    script.exit()


# Select targets
with forms.WarningBar(
        title="Selecciona los elementos MEP destino:"):

    target_elements = revit.pick_elements(
        "Selecciona los elementos destino"
    )

if not target_elements:
    script.exit()


# -----------------------------------------
# Move targets
# -----------------------------------------

moved = []
skipped = []
errors = []

with revit.Transaction("Match MEP Elevation", doc=doc):

    for target in target_elements:

        try:

            # Ignore source
            if target.Id == source_element.Id:
                continue

            # Validate category
            if not target.Category:
                skipped.append((target, "No category"))
                continue

            target_category = target.Category.BuiltInCategory

            if target_category not in SUPPORTED_CATEGORIES:
                skipped.append(
                    (target, "Unsupported category")
                )
                continue

            # Pinned
            if target.Pinned:
                skipped.append(
                    (target, "Pinned")
                )
                continue

            # Current target elevation
            target_elevation = get_element_elevation(
                target,
                selected_option
            )

            if target_elevation is None:
                skipped.append(
                    (target, "Elevation could not be determined")
                )
                continue

            # Vertical difference
            delta_z = source_elevation - target_elevation

            if abs(delta_z) < 0.000001:
                continue

            # Save Reference Level
            original_levels = get_reference_levels(target)

            # Move vertically
            ElementTransformUtils.MoveElement(
                doc,
                target.Id,
                XYZ(0.0, 0.0, delta_z)
            )

            # -----------------------------------------
            # Verify / preserve Reference Level
            # -----------------------------------------

            for param, original_level_id in original_levels:

                try:
                    if not param.IsReadOnly:

                        current_level_id = param.AsElementId()

                        if current_level_id != original_level_id:
                            param.Set(original_level_id)

                except Exception:
                    pass

            moved.append(target)

        except Exception as ex:

            errors.append(
                (
                    target,
                    str(ex)
                )
            )


