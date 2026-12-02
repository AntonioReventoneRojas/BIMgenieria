# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Magic 3D View"
__doc__ = """
Modify section box of the configured 3D view based on a rectangular selection.

Supports:
- Floor Plan
- Ceiling Plan
- Engineering Plan
- Section

The target 3D view is defined through the configuration command.

====== How to =====
1. Run the Configuration command and select a target 3D view.
2. Activate a supported plan or section view.
3. Run Magic 3D View.
4. Draw the rectangular area.

====== Parameters =====
Configured 3D view:
    Stored using the configuration command.

Selection:
    Rectangular area selected interactively.

View Range:
    Used for the vertical limits in plan views.

Author:
    Ing. Arq. Antonio Rojas
"""

#========IMPORTS========
from Autodesk.Revit.DB import *

#pyRevit
from pyrevit import revit, forms, script
from pyrevit.compat import get_elementid_value_func

#.NET Imports
import clr
clr.AddReference('System')
import os
import json

#========VARIABLES========
doc    = revit.doc
uidoc  = revit.uidoc
output = script.get_output()

CONFIG_FILE_ID = 'selected_3d_view_config'

# Compatibilidad Revit 2023 / 2024+
# Revit <= 2023  -> ElementId.IntegerValue
# Revit >= 2024  -> ElementId.Value
get_elementid_value = get_elementid_value_func()


#========UTILITY FUNCTIONS========

def cargar_configuracion_vista():
    """Load configured 3D view data."""

    try:
        data_file = script.get_instance_data_file(
            CONFIG_FILE_ID,
            add_cmd_name=False
        )

        if not os.path.exists(data_file):
            return None

        with open(data_file, 'r') as f:
            config_data = json.load(f)

        if 'selected_view_id' not in config_data:
            return None

        return config_data

    except Exception as ex:
        print(
            "Error loading configuration: {}".format(ex)
        )
        return None


def obtener_vista_3d_configurada():
    """Return configured View3D."""

    try:
        config_data = cargar_configuracion_vista()

        if not config_data:
            return None

        view_id = config_data.get('selected_view_id')

        if view_id is None:
            return None

        # El valor guardado debe convertirse nuevamente
        # en ElementId sin asumir IntegerValue/Value.
        #
        # Python 2 usa long cuando el número excede int.
        # Python 3 usa int de tamaño arbitrario.
        view_id_value = int(view_id)

        # El constructor ElementId recibe directamente el valor
        # numérico y evitamos depender de IntegerValue.
        element_id = ElementId(view_id_value)

        view = doc.GetElement(element_id)

        if isinstance(view, View3D):
            return view

        return None

    except Exception as ex:
        print(
            "Error getting configured 3D view: {}".format(ex)
        )
        return None


def es_vista_planta(view):
    """Return True for supported plan views."""

    return view.ViewType in (
        ViewType.FloorPlan,
        ViewType.EngineeringPlan,
        ViewType.CeilingPlan
    )


def es_vista_soportada(view):
    """Return True for supported views."""

    return view.ViewType in (
        ViewType.FloorPlan,
        ViewType.EngineeringPlan,
        ViewType.CeilingPlan,
        ViewType.Section
    )


def obtener_bbox_desde_planta(view):
    """
    Build a section box from a rectangle selected in a plan view.

    The BoundingBoxXYZ uses the plan crop-box coordinate system.
    """

    try:
        picked = uidoc.Selection.PickBox(
            Selection.PickBoxStyle.Crossing,
            "Selecciona el área para la vista 3D"
        )

        p1 = picked.Min
        p2 = picked.Max

        # View range
        view_range = view.GetViewRange()

        bottom_id = view_range.GetLevelId(
            PlanViewPlane.BottomClipPlane
        )

        top_id = view_range.GetLevelId(
            PlanViewPlane.TopClipPlane
        )

        bottom_z = None
        top_z = None

        if bottom_id != ElementId.InvalidElementId:
            bottom_level = doc.GetElement(bottom_id)

            if bottom_level:
                bottom_z = (
                    bottom_level.ProjectElevation
                    + view_range.GetOffset(
                        PlanViewPlane.BottomClipPlane
                    )
                )

        if top_id != ElementId.InvalidElementId:
            top_level = doc.GetElement(top_id)

            if top_level:
                top_z = (
                    top_level.ProjectElevation
                    + view_range.GetOffset(
                        PlanViewPlane.TopClipPlane
                    )
                )

        # Fallback values
        if bottom_z is None:
            bottom_z = min(p1.Z, p2.Z)

        if top_z is None:
            top_z = bottom_z + 9.84

        if top_z <= bottom_z:
            top_z = bottom_z + 0.01

        # Use view crop transform
        source_crop = view.CropBox

        if source_crop and source_crop.Transform:
            transform = source_crop.Transform
            inverse = transform.Inverse

            local_p1 = inverse.OfPoint(p1)
            local_p2 = inverse.OfPoint(p2)

            min_x = min(local_p1.X, local_p2.X)
            max_x = max(local_p1.X, local_p2.X)

            min_y = min(local_p1.Y, local_p2.Y)
            max_y = max(local_p1.Y, local_p2.Y)

            # Convert Z elevations into the box coordinate system
            local_bottom = inverse.OfPoint(
                XYZ(0, 0, bottom_z)
            ).Z

            local_top = inverse.OfPoint(
                XYZ(0, 0, top_z)
            ).Z

            min_z = min(local_bottom, local_top)
            max_z = max(local_bottom, local_top)

            bbox = BoundingBoxXYZ()
            bbox.Transform = transform

            bbox.Min = XYZ(
                min_x,
                min_y,
                min_z
            )

            bbox.Max = XYZ(
                max_x,
                max_y,
                max_z
            )

            return bbox

        # Fallback if crop transform is unavailable
        bbox = BoundingBoxXYZ()

        bbox.Min = XYZ(
            min(p1.X, p2.X),
            min(p1.Y, p2.Y),
            bottom_z
        )

        bbox.Max = XYZ(
            max(p1.X, p2.X),
            max(p1.Y, p2.Y),
            top_z
        )

        return bbox

    except Exception as ex:
        print(
            "Error creating plan bounding box: {}".format(ex)
        )
        return None


def obtener_bbox_desde_seccion(view):
    """
    Build an oriented section box from a rectangle selected
    in a section view.
    """

    try:
        picked = uidoc.Selection.PickBox(
            Selection.PickBoxStyle.Crossing,
            "Selecciona el área en la vista de corte"
        )

        p1 = picked.Min
        p2 = picked.Max

        crop = view.CropBox

        if not crop or not crop.Transform:
            return None

        transform = crop.Transform
        inverse = transform.Inverse

        # Transform selected points into the view coordinate system
        local_p1 = inverse.OfPoint(p1)
        local_p2 = inverse.OfPoint(p2)

        min_x = min(local_p1.X, local_p2.X)
        max_x = max(local_p1.X, local_p2.X)

        min_y = min(local_p1.Y, local_p2.Y)
        max_y = max(local_p1.Y, local_p2.Y)

        # Keep the full depth of the section view
        min_z = crop.Min.Z
        max_z = crop.Max.Z

        if max_x <= min_x:
            max_x = min_x + 0.01

        if max_y <= min_y:
            max_y = min_y + 0.01

        if max_z <= min_z:
            max_z = min_z + 0.01

        bbox = BoundingBoxXYZ()
        bbox.Transform = transform

        bbox.Min = XYZ(
            min_x,
            min_y,
            min_z
        )

        bbox.Max = XYZ(
            max_x,
            max_y,
            max_z
        )

        return bbox

    except Exception as ex:
        print(
            "Error creating section bounding box: {}".format(ex)
        )
        return None


def aplicar_section_box(view_3d, bbox):
    """Apply section box to configured 3D view."""

    try:
        if not view_3d:
            return False

        if not bbox:
            return False

        # Validate box dimensions in local coordinates
        if bbox.Max.X <= bbox.Min.X:
            return False

        if bbox.Max.Y <= bbox.Min.Y:
            return False

        if bbox.Max.Z <= bbox.Min.Z:
            return False

        with revit.Transaction(
            "Magic 3D View - Apply Section Box",
            doc
        ):
            view_3d.SetSectionBox(bbox)
            view_3d.IsSectionBoxActive = True

        uidoc.ActiveView = view_3d
        uidoc.RefreshActiveView()

        return True

    except Exception as ex:
        print(
            "Error applying section box: {}".format(ex)
        )
        return False


#========MAIN FUNCTION========

def ejecutar_script_principal():

    try:

        # Check configuration
        config_data = cargar_configuracion_vista()

        if not config_data:
            forms.alert(
                "No hay una vista 3D configurada.",
                title="Magic 3D View",
                sub_msg=(
                    "Ejecuta primero el comando de "
                    "Configuración y selecciona una vista 3D."
                ),
                ok=True,
                exitscript=True,
                warn_icon=True
            )
            return

        # Get target 3D view
        vista_3d = obtener_vista_3d_configurada()

        if not vista_3d:
            forms.alert(
                "La vista 3D configurada no es válida.",
                title="Magic 3D View",
                sub_msg=(
                    "La vista guardada no existe en el documento "
                    "actual o no es una View3D."
                ),
                ok=True,
                exitscript=True,
                warn_icon=True
            )
            return

        # Active view
        vista_activa = revit.active_view

        if not es_vista_soportada(vista_activa):
            forms.alert(
                "Vista no compatible.",
                title="Magic 3D View",
                sub_msg=(
                    "Usa el comando desde:\n\n"
                    "• Floor Plan\n"
                    "• Ceiling Plan\n"
                    "• Engineering Plan\n"
                    "• Section"
                ),
                ok=True,
                exitscript=True,
                warn_icon=True
            )
            return

        # Create bounding box
        bbox = None

        if es_vista_planta(vista_activa):

            bbox = obtener_bbox_desde_planta(
                vista_activa
            )

        elif vista_activa.ViewType == ViewType.Section:

            bbox = obtener_bbox_desde_seccion(
                vista_activa
            )

        if not bbox:
            forms.alert(
                "No se pudo crear la Section Box.",
                title="Magic 3D View",
                ok=True,
                warn_icon=True
            )
            return

        # Apply
        if aplicar_section_box(
            vista_3d,
            bbox
        ):

            # Comprobación explícita del ElementId usando compat
            print(
                "Magic 3D View aplicado a: {}".format(
                    vista_3d.Name
                )
            )

            print(
                "View ElementId: {}".format(
                    get_elementid_value(vista_3d.Id)
                )
            )

        else:

            forms.alert(
                "No se pudo aplicar la Section Box.",
                title="Magic 3D View",
                ok=True,
                warn_icon=True
            )

    except Exception as ex:

        print(
            "Error crítico: {}".format(ex)
        )

        forms.alert(
            "Se produjo un error inesperado:\n\n{}".format(ex),
            title="Magic 3D View",
            ok=True,
            warn_icon=True
        )


# ================================================================
# PUNTO DE ENTRADA
# ================================================================

if __name__ == "__main__":
    ejecutar_script_principal()
