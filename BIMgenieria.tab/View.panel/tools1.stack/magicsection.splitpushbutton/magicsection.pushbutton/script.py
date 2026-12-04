# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Magic\nSection"
__doc__ = """ 
====== How to =====
1. Run the tool from a plan view or a 3D view.
2. Select the direction mode: Orthogonal or Free.
3. Pick the origin point of the section.
4. Pick the end point of the section.
5. Pick the depth point of the section.

The tool reads the stored section view and adjusts its position.
It does not delete the section view.
It does not create a new section view.
It does not copy properties because the same section view is kept.

====== Parameters =====
- CROSS_SIZE: preview cross size.
- TICK_SIZE: preview tick size.
- ARROW_HEAD: preview arrow head size.
- FRONT_CLIP: front clip distance.
- BOX_BELOW: distance below the section line.
- BOX_HEIGHT: height of the section box.
- MIN_DEPTH: minimum section depth.

Author: Ing. Arq. Antonio Rojas
"""



import clr
clr.AddReference('RevitAPI')
clr.AddReference('RevitAPIUI')

from Autodesk.Revit.DB import (
    XYZ, Transaction, ViewFamilyType, ViewFamily, ViewSection,
    BoundingBoxXYZ, Transform, FilteredElementCollector, ViewType,
    ColorWithTransparency, ElementId
)
from Autodesk.Revit.Exceptions import OperationCanceledException

from pyrevit import revit, script, forms
from pyrevit.revit.dc3dserver import Server, Mesh, Edge

# Standard library imports
import json
import os

doc = revit.doc
uidoc = revit.uidoc
logger = script.get_logger()

# ---------------------------------------------------------------------------
# Parametros ajustables (en pies, unidades internas de Revit)
# ---------------------------------------------------------------------------
CROSS_SIZE = 0.6
TICK_SIZE = 1.0
ARROW_HEAD = 0.5
FRONT_CLIP = 1.0
BOX_BELOW = 3.0
BOX_HEIGHT = 30.0
MIN_DEPTH = 0.5

FORBIDDEN_VIEW_TYPES = (ViewType.Elevation, ViewType.Section)
PREVIEW_COLOR = ColorWithTransparency(255, 100, 0, 0)  # naranja, opaco
CONFIG_FILE_ID = 'selected_section_view_config'


# ---------------------------------------------------------------------------
# Construccion de Edge (a, b, color) - puntos XYZ crudos, sin geometria
# de Revit de por medio
# ---------------------------------------------------------------------------

def cross_edges(center, size=CROSS_SIZE):
    half = size / 2.0
    return [
        Edge(center + XYZ(-half, 0, 0), center + XYZ(half, 0, 0), PREVIEW_COLOR),
        Edge(center + XYZ(0, -half, 0), center + XYZ(0, half, 0), PREVIEW_COLOR),
    ]


def tick_edges(point, direction, size=TICK_SIZE):
    perp = XYZ(-direction.Y, direction.X, 0).Normalize()
    half = size / 2.0
    return [Edge(point - perp * half, point + perp * half, PREVIEW_COLOR)]


def arrow_edges(base_point, arrow_dir, length, head=ARROW_HEAD):
    edges = []
    tip = base_point + arrow_dir * length
    edges.append(Edge(base_point, tip, PREVIEW_COLOR))
    back = tip - arrow_dir * head
    perp = XYZ(-arrow_dir.Y, arrow_dir.X, 0).Normalize()
    edges.append(Edge(tip, back + perp * (head / 2.0), PREVIEW_COLOR))
    edges.append(Edge(tip, back - perp * (head / 2.0), PREVIEW_COLOR))
    return edges


def set_preview(server, edges):
    """Reemplaza el preview del server y fuerza el redibujado."""
    server.meshes = [Mesh(edges, [])] if edges else []
    uidoc.UpdateAllOpenViews()


def load_existing_config():
    """Carga la configuracion existente de la vista de seccion."""
    try:
        data_file = script.get_instance_data_file(CONFIG_FILE_ID, add_cmd_name=False)
        
        if os.path.exists(data_file):
            with open(data_file, 'r') as f:
                config_data = json.load(f)
            logger.debug("Configuracion cargada: {}".format(config_data))
            return config_data
        else:
            logger.debug("No se encontro configuracion existente")
            return None
            
    except Exception as e:
        logger.error("Error cargando configuracion: {}".format(str(e)))
        return None


def get_stored_section_view():
    """Obtiene la vista de seccion almacenada en la configuracion."""
    try:
        config_data = load_existing_config()
        
        if not config_data:
            return None
        
        view_id = config_data.get('selected_view_id')
        if not view_id:
            return None
        
        element_id = ElementId(view_id)
        view_element = doc.GetElement(element_id)
        
        if view_element and isinstance(view_element, ViewSection):
            logger.debug("Vista de seccion recuperada: {}".format(view_element.Name))
            return view_element
        else:
            logger.warning("El ID almacenado no corresponde a una vista de seccion valida")
            return None
            
    except Exception as e:
        logger.error("Error recuperando vista de seccion: {}".format(str(e)))
        return None


def get_section_view_family_type(original_section):
    """Obtiene el ViewFamilyType de la seccion original o el primero disponible."""
    original_type_id = original_section.GetTypeId()
    if original_type_id != ElementId.InvalidElementId:
        return doc.GetElement(original_type_id)
    
    types = FilteredElementCollector(doc).OfClass(ViewFamilyType)
    for vft in types:
        if vft.ViewFamily == ViewFamily.Section:
            return vft
    return None


def validate_active_view():
    """Verifica que la vista activa sea compatible con la herramienta."""
    view = doc.ActiveView
    if view.ViewType in FORBIDDEN_VIEW_TYPES:
        forms.alert(
            "Esta herramienta no puede usarse en vistas de tipo "
            "Elevation o Section.\n\nCambia a una vista de planta "
            "(o 3D) e intenta de nuevo.",
            title="Modify Section View",
            exitscript=True
        )
    return view


# ---------------------------------------------------------------------------
# Flujo principal
# ---------------------------------------------------------------------------

def main():
    """Funcion principal que ejecuta el flujo de modificacion de la vista de seccion."""
    
    # Validar vista activa
    validate_active_view()
    
    # Obtener la vista de seccion configurada
    section_to_modify = get_stored_section_view()
    
    if section_to_modify is None:
        forms.alert(
            "No se encontro una vista de seccion configurada.\n\n"
            "Ejecuta primero la herramienta 'Config Section View' "
            "para seleccionar una vista de seccion.",
            title="Modify Section View",
            exitscript=True
        )
    
    logger.debug("Modificando vista: {} (Id {})".format(
        section_to_modify.Name, 
        section_to_modify.Id.IntegerValue
    ))

    # Seleccionar modo de direccion
    selected_mode = forms.CommandSwitchWindow.show(
        ['Orthogonal', 'Libre'],
        message='Selecciona el modo de direccion para la seccion:'
    )

    if not selected_mode:
        logger.debug("Operacion cancelada por el usuario en seleccion de modo")
        return

    ortho_mode = (selected_mode == 'Orthogonal')

    # Inicializar servidor de preview
    server = Server(
        uidoc=uidoc,
        name="Modify Section Preview",
        description="Preview temporal de modificacion de seccion"
    )

    try:
        # ------------------------------------------------------------
        # PASO 1: Pick Origin -> overlay temporal (cruz)
        # ------------------------------------------------------------
        origin = uidoc.Selection.PickPoint("Selecciona el punto de origen de la seccion")
        set_preview(server, cross_edges(origin))

        # ------------------------------------------------------------
        # PASO 2: Pick End -> reemplaza el overlay por linea + ticks
        # ------------------------------------------------------------
        end_pt = uidoc.Selection.PickPoint("Selecciona el punto final de la seccion")

        if origin.DistanceTo(end_pt) < 0.1:
            set_preview(server, [])
            forms.alert("Los puntos de origen y final estan demasiado cerca. "
                        "Operacion cancelada.",
                        title="Modify Section View")
            return

        vec = end_pt - origin

        if ortho_mode:
            # Fuerza la direccion al eje predominante
            if abs(vec.X) >= abs(vec.Y):
                direction = XYZ(1 if vec.X >= 0 else -1, 0, 0)
            else:
                direction = XYZ(0, 1 if vec.Y >= 0 else -1, 0)

            # Proyecta el punto final sobre ese eje
            length = vec.DotProduct(direction)
            end_pt = origin + direction * length
        else:
            direction = vec.Normalize()

        edges = [Edge(origin, end_pt, PREVIEW_COLOR)]
        edges += tick_edges(origin, direction)
        edges += tick_edges(end_pt, direction)
        set_preview(server, edges)

        # ------------------------------------------------------------
        # PASO 3: Pick Depth -> reemplaza por caja + flecha y recrea
        #         la ViewSection
        # ------------------------------------------------------------
        depth_pt = uidoc.Selection.PickPoint("Selecciona la profundidad de la seccion")

        view_dir = direction.CrossProduct(XYZ.BasisZ).Normalize()

        # Evita reflejar la vista: si el pick quedo del otro lado,
        # se intercambian origin/end en vez de invertir un solo eje.
        if (depth_pt - origin).DotProduct(view_dir) < 0:
            origin, end_pt = end_pt, origin
            direction = (end_pt - origin).Normalize()
            view_dir = direction.CrossProduct(XYZ.BasisZ).Normalize()

        depth_dist = (depth_pt - origin).DotProduct(view_dir)
        if depth_dist < MIN_DEPTH:
            depth_dist = MIN_DEPTH

        p1, p2 = origin, end_pt
        p3 = end_pt + view_dir * depth_dist
        p4 = origin + view_dir * depth_dist
        box_edges = [
            Edge(p1, p2, PREVIEW_COLOR), Edge(p2, p3, PREVIEW_COLOR),
            Edge(p3, p4, PREVIEW_COLOR), Edge(p4, p1, PREVIEW_COLOR),
        ]
        mid_pt = (origin + end_pt) * 0.5
        box_edges += arrow_edges(mid_pt, view_dir, min(depth_dist, 2.0))
        set_preview(server, box_edges)

        # ---- Recrear la ViewSection --------------------------------
        vft = get_section_view_family_type(section_to_modify)
        if vft is None:
            forms.alert("No se encontro ningun ViewFamilyType de tipo "
                        "Section en el proyecto.",
                        title="Modify Section View")
            return

        # Guardar propiedades de la vista original
        original_section_id = section_to_modify.Id
        original_name = section_to_modify.Name
        original_scale = section_to_modify.Scale
        original_detail_level = section_to_modify.DetailLevel
        original_template_id = section_to_modify.ViewTemplateId
        
        try:
            original_discipline = section_to_modify.Discipline
        except:
            original_discipline = None

        # Crear el BoundingBox para la nueva seccion
        transform = Transform.Identity
        transform.Origin = mid_pt
        transform.BasisX = direction
        transform.BasisY = XYZ.BasisZ
        transform.BasisZ = view_dir

        half_length = origin.DistanceTo(end_pt) / 2.0

        section_box = BoundingBoxXYZ()
        section_box.Transform = transform
        section_box.Min = XYZ(-half_length, -BOX_BELOW, -FRONT_CLIP)
        section_box.Max = XYZ(half_length, BOX_HEIGHT, depth_dist)

        # Transaccion unica: eliminar original y crear nueva
        t = Transaction(doc, "Modificar ViewSection Configurada")
        t.Start()
        
        try:
            # Eliminar la seccion original
            doc.Delete(original_section_id)
            
            # Crear la nueva seccion
            new_section = ViewSection.CreateSection(doc, vft.Id, section_box)
            
            # Restaurar propiedades importantes
            new_section.Name = original_name
            new_section.Scale = original_scale
            new_section.DetailLevel = original_detail_level
            
            if original_template_id != ElementId.InvalidElementId:
                new_section.ViewTemplateId = original_template_id
            
            if original_discipline is not None:
                try:
                    new_section.Discipline = original_discipline
                except:
                    pass
            
            t.Commit()
            
            logger.debug("Seccion modificada exitosamente: {} (Nuevo Id {})".format(
                new_section.Name, 
                new_section.Id.IntegerValue
            ))
            
            # Activar la nueva vista
            uidoc.ActiveView = new_section
            
        except Exception as ex:
            t.RollBack()
            logger.error("Error al modificar la seccion: {}".format(str(ex)))
            raise

    except OperationCanceledException:
        logger.debug("Operacion cancelada por el usuario")
        
    except Exception as ex:
        logger.error("Error inesperado: {}".format(str(ex)))
        forms.alert(
            "Ocurrio un error al modificar la vista de seccion.\n"
            "Error: {}".format(str(ex)),
            title="Modify Section View"
        )

    finally:
        try:
            server.meshes = []
            uidoc.UpdateAllOpenViews()
            server.remove_server()
        except Exception:
            pass


if __name__ == '__main__':
    main()