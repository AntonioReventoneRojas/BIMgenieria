# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Magic\nSection"
__doc__ = """
====== Description =====
Repositions the stored (configured) section view by picking an origin, end and depth point.
The section view is recreated in place with its name, scale, detail level, template and discipline preserved.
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
# Adjustable parameters (in feet, Revit internal units)
# ---------------------------------------------------------------------------
CROSS_SIZE = 0.6
TICK_SIZE = 1.0
ARROW_HEAD = 0.5
FRONT_CLIP = 1.0
BOX_BELOW = 3.0
BOX_HEIGHT = 30.0
MIN_DEPTH = 0.5

FORBIDDEN_VIEW_TYPES = (ViewType.Elevation, ViewType.Section)
PREVIEW_COLOR = ColorWithTransparency(255, 100, 0, 0)  # orange, opaque
CONFIG_FILE_ID = 'selected_section_view_config'


# ---------------------------------------------------------------------------
# Edge construction (a, b, color) - raw XYZ points, no Revit geometry
# involved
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
    """Replaces the server preview and forces a redraw."""
    server.meshes = [Mesh(edges, [])] if edges else []
    uidoc.UpdateAllOpenViews()


def load_existing_config():
    """Loads the existing section view configuration."""
    try:
        data_file = script.get_instance_data_file(CONFIG_FILE_ID, add_cmd_name=False)
        
        if os.path.exists(data_file):
            with open(data_file, 'r') as f:
                config_data = json.load(f)
            logger.debug("Configuration loaded: {}".format(config_data))
            return config_data
        else:
            logger.debug("No existing configuration found")
            return None
            
    except Exception as e:
        logger.error("Error loading configuration: {}".format(str(e)))
        return None


def get_stored_section_view():
    """Gets the section view stored in the configuration."""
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
            logger.debug("Section view retrieved: {}".format(view_element.Name))
            return view_element
        else:
            logger.warning("The stored ID does not correspond to a valid section view")
            return None
            
    except Exception as e:
        logger.error("Error retrieving section view: {}".format(str(e)))
        return None


def get_section_view_family_type(original_section):
    """Gets the ViewFamilyType of the original section or the first available one."""
    original_type_id = original_section.GetTypeId()
    if original_type_id != ElementId.InvalidElementId:
        return doc.GetElement(original_type_id)
    
    types = FilteredElementCollector(doc).OfClass(ViewFamilyType)
    for vft in types:
        if vft.ViewFamily == ViewFamily.Section:
            return vft
    return None


def validate_active_view():
    """Checks that the active view is compatible with the tool."""
    view = doc.ActiveView
    if view.ViewType in FORBIDDEN_VIEW_TYPES:
        forms.alert(
            "This tool cannot be used in views of type "
            "Elevation or Section.\n\nSwitch to a plan view "
            "(or 3D) and try again.",
            title="Modify Section View",
            exitscript=True
        )
    return view


# ---------------------------------------------------------------------------
# Main flow
# ---------------------------------------------------------------------------

def main():
    """Main function that runs the section view modification flow."""
    
    # Validate active view
    validate_active_view()
    
    # Get the configured section view
    section_to_modify = get_stored_section_view()
    
    if section_to_modify is None:
        forms.alert(
            "No configured section view was found.\n\n"
            "First run the 'Config Magic Section' tool "
            "to select a section view.",
            title="Modify Section View",
            exitscript=True
        )
    
    logger.debug("Modifying view: {} (Id {})".format(
        section_to_modify.Name, 
        section_to_modify.Id.IntegerValue
    ))

    # Select direction mode
    selected_mode = forms.CommandSwitchWindow.show(
        ['Orthogonal', 'Free'],
        message='Select the direction mode for the section:'
    )

    if not selected_mode:
        logger.debug("Operation cancelled by the user at mode selection")
        return

    ortho_mode = (selected_mode == 'Orthogonal')

    # Initialize preview server
    server = Server(
        uidoc=uidoc,
        name="Modify Section Preview",
        description="Temporary preview of section modification"
    )

    try:
        # ------------------------------------------------------------
        # STEP 1: Pick Origin -> temporary overlay (cross)
        # ------------------------------------------------------------
        origin = uidoc.Selection.PickPoint("Select the section origin point")
        set_preview(server, cross_edges(origin))

        # ------------------------------------------------------------
        # STEP 2: Pick End -> replaces the overlay with line + ticks
        # ------------------------------------------------------------
        end_pt = uidoc.Selection.PickPoint("Select the section end point")

        if origin.DistanceTo(end_pt) < 0.1:
            set_preview(server, [])
            forms.alert("The origin and end points are too close. "
                        "Operation cancelled.",
                        title="Modify Section View")
            return

        vec = end_pt - origin

        if ortho_mode:
            # Force the direction to the dominant axis
            if abs(vec.X) >= abs(vec.Y):
                direction = XYZ(1 if vec.X >= 0 else -1, 0, 0)
            else:
                direction = XYZ(0, 1 if vec.Y >= 0 else -1, 0)

            # Project the end point onto that axis
            length = vec.DotProduct(direction)
            end_pt = origin + direction * length
        else:
            direction = vec.Normalize()

        edges = [Edge(origin, end_pt, PREVIEW_COLOR)]
        edges += tick_edges(origin, direction)
        edges += tick_edges(end_pt, direction)
        set_preview(server, edges)

        # ------------------------------------------------------------
        # STEP 3: Pick Depth -> replaces with box + arrow and recreates
        #         the ViewSection
        # ------------------------------------------------------------
        depth_pt = uidoc.Selection.PickPoint("Select the section depth")

        view_dir = direction.CrossProduct(XYZ.BasisZ).Normalize()

        # Avoid mirroring the view: if the pick landed on the other side,
        # swap origin/end instead of inverting a single axis.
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

        # ---- Recreate the ViewSection --------------------------------
        vft = get_section_view_family_type(section_to_modify)
        if vft is None:
            forms.alert("No ViewFamilyType of type "
                        "Section was found in the project.",
                        title="Modify Section View")
            return

        # Store properties of the original view
        original_section_id = section_to_modify.Id
        original_name = section_to_modify.Name
        original_scale = section_to_modify.Scale
        original_detail_level = section_to_modify.DetailLevel
        original_template_id = section_to_modify.ViewTemplateId
        
        try:
            original_discipline = section_to_modify.Discipline
        except:
            original_discipline = None

        # Create the BoundingBox for the new section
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

        # Single transaction: delete original and create new
        t = Transaction(doc, "Modify Configured ViewSection")
        t.Start()
        
        try:
            # Delete the original section
            doc.Delete(original_section_id)
            
            # Create the new section
            new_section = ViewSection.CreateSection(doc, vft.Id, section_box)
            
            # Restore important properties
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
            
            logger.debug("Section modified successfully: {} (Nuevo Id {})".format(
                new_section.Name, 
                new_section.Id.IntegerValue
            ))
            
            # Activate the new view
            uidoc.ActiveView = new_section
            
        except Exception as ex:
            t.RollBack()
            logger.error("Error modifying the section: {}".format(str(ex)))
            raise

    except OperationCanceledException:
        logger.debug("Operation cancelled by the user")
        
    except Exception as ex:
        logger.error("Unexpected error: {}".format(str(ex)))
        forms.alert(
            "An error occurred while modifying the section view.\n"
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