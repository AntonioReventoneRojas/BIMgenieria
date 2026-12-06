# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Magic 3D View"
__doc__   = """
====== Description =====
Modify section box of the configured 3D view based on
a rectangular selection. Works on floor plans, ceiling and
section views.

Updated version that uses the 3D view selected in configuration.

Original idea: Pangolin Tools
Original version by: Stéphane ROSPARS DUPIN
Modified by: Ing. Arq. Antonio Rojas
Updated for configuration integration

====== How to =====
1. Run the **Configuration** command to select a target 3D view.
2. Activate a supported view (floor plan, ceiling plan, engineering plan, or section).
3. Use this command to draw a rectangle and crop the configured 3D view accordingly.

====== Parameters =====
- Configured 3D view: Defined through separate configuration script.
- Selection box: Drawn interactively by user.
- View range: Used to determine bottom and top elevations when working in floor/ceiling/engineering plans.

Author: Ing. Arq. Antonio Rojas
"""
__author__ = "Antonio Rojas"

# Required imports
from Autodesk.Revit.DB import *
from Autodesk.Revit.UI import *
from pyrevit import revit, forms, HOST_APP, script
import json
import os

# Configuration file identifier (same as config script)
CONFIG_FILE_ID = 'selected_3d_view_config'

# Cache to store found views and avoid repeated searches
_view_cache = {}

def load_view_configuration():
    """
    Loads the configuration of the previously selected 3D view.

    Returns:
        dict or None: Configuration data or None if it does not exist
    """
    try:
        # Get the data file using the same method as the configuration script
        data_file = script.get_instance_data_file(CONFIG_FILE_ID, add_cmd_name=False)

        if os.path.exists(data_file):
            with open(data_file, 'r') as f:
                config_data = json.load(f)

            # Validate that the configuration has the required data
            if 'selected_view_id' in config_data:
                # print("Configuration loaded - View: {}".format(
                #     config_data.get('selected_view_name', 'Unknown')))
                return config_data
            else:
                # print("Invalid configuration - missing view ID")
                return None
        else:
            print("Configuration file not found")
            return None

    except Exception as ex:
        print("Error loading configuration: {}".format(str(ex)))
        return None


def get_configured_3d_view():
    """
    Gets the configured 3D view from the configuration file.

    Returns:
        View3D: Configured 3D view or None if not found
    """
    try:
        # Load configuration
        config_data = load_view_configuration()

        if not config_data:
            return None

        # Get the configured view ID
        view_id = config_data.get('selected_view_id')
        if not view_id:
            print("Error: View ID not found in configuration")
            return None

        # Look up the view by ID
        element_id = ElementId(view_id)
        view_element = revit.doc.GetElement(element_id)

        if view_element and isinstance(view_element, View3D):
            # print("Configured 3D view found: {}".format(view_element.Name))
            return view_element
        else:
            print("Error: The configured view does not exist or is not valid")
            return None

    except Exception as ex:
        print("Error getting configured 3D view: {}".format(str(ex)))
        return None


def is_supported_view(view):
    """
    Checks whether the view type is compatible with the script.

    Args:
        view: Revit View object

    Returns:
        bool: True if the view is supported (plan, engineering, ceiling, section)
    """
    supported_types = {
        ViewType.FloorPlan,
        ViewType.EngineeringPlan,
        ViewType.CeilingPlan,
        ViewType.Section
    }
    return view.ViewType in supported_types


def is_plan_view(view):
    """
    Checks whether the view is a plan view (not a section).

    Args:
        view: Revit View object

    Returns:
        bool: True if it is a plan view
    """
    plan_types = {
        ViewType.FloorPlan,
        ViewType.EngineeringPlan,
        ViewType.CeilingPlan
    }
    return view.ViewType in plan_types


def zoom_to_bbox(view, bbox):
    """
    Zooms to the elements contained within a BoundingBox.
    OPTIMIZATION: Uses a more efficient filter and error handling.

    Args:
        view: View in which to zoom
        bbox: Target BoundingBox
    """
    try:
        # Create optimized intersection filter
        outline = Outline(bbox.Min, bbox.Max)
        bbox_filter = BoundingBoxIntersectsFilter(outline)

        # Use a view-specific collector (faster than the whole document)
        ids_in_box = (FilteredElementCollector(revit.doc, view.Id)
                      .WherePasses(bbox_filter)
                      .ToElementIds())

        # Only show if there are elements
        if ids_in_box and ids_in_box.Count > 0:
            revit.uidoc.ShowElements(ids_in_box)

    except Exception as ex:
        print("Error in zoom_to_bbox: {}".format(str(ex)))


def get_crop_box_from_view_range(view):
    """
    Builds a BoundingBox from the view range of a plan view.
    OPTIMIZATION: Simplified and with better error handling.

    Args:
        view: Active plan view

    Returns:
        BoundingBoxXYZ: Configured bounding box
    """
    try:
        # User area selection
        selection_style = Selection.PickBoxStyle.Crossing
        selected_box = revit.uidoc.Selection.PickBox(
            selection_style,
            "Drag a selection box over the desired area"
        )

        # User selection coordinates
        min_point = selected_box.Min
        max_point = selected_box.Max

        # Get view range (elevations)
        view_range = view.GetViewRange()

        # Bottom and top level IDs
        bottom_level_id = view_range.GetLevelId(PlanViewPlane.BottomClipPlane)
        top_level_id = view_range.GetLevelId(PlanViewPlane.TopClipPlane)

        # Get elevations with safer default values
        bottom_elevation = 0.0
        top_elevation = 9.84  # 3 meters by default

        # Process bottom level
        if bottom_level_id != ElementId.InvalidElementId:
            bottom_level = revit.doc.GetElement(bottom_level_id)
            if bottom_level:
                bottom_offset = view_range.GetOffset(PlanViewPlane.BottomClipPlane)
                bottom_elevation = bottom_level.ProjectElevation + bottom_offset

        # Process top level
        if top_level_id != ElementId.InvalidElementId:
            top_level = revit.doc.GetElement(top_level_id)
            if top_level:
                top_offset = view_range.GetOffset(PlanViewPlane.TopClipPlane)
                top_elevation = top_level.ProjectElevation + top_offset

        # Create optimized BoundingBox
        bbox = BoundingBoxXYZ()
        # Ensure Min has the smaller values and Max the larger values
        bbox.Min = XYZ(
            min(min_point.X, max_point.X),
            min(min_point.Y, max_point.Y),
            bottom_elevation
        )
        bbox.Max = XYZ(
            max(min_point.X, max_point.X),
            max(min_point.Y, max_point.Y),
            top_elevation
        )

        return bbox

    except Exception as ex:
        print("Error getting crop box from view range: {}".format(str(ex)))
        return None


def reorient_bbox_to_world(bbox):
    """
    Transforms a BoundingBox from the local system to the world system.
    OPTIMIZATION: Uses a more efficient list comprehension.

    Args:
        bbox: BoundingBox in local coordinates

    Returns:
        BoundingBoxXYZ: BoundingBox in world coordinates
    """
    try:
        if not bbox or not bbox.Transform:
            return bbox

        # Generate the corners of the local cube more efficiently
        min_local = bbox.Min
        max_local = bbox.Max

        local_corners = [
            XYZ(x, y, z)
            for x in [min_local.X, max_local.X]
            for y in [min_local.Y, max_local.Y]
            for z in [min_local.Z, max_local.Z]
        ]

        # Transform to world coordinates
        transform = bbox.Transform
        world_corners = [transform.OfPoint(point) for point in local_corners]

        # Find global limits in an optimized way
        coords_x = [p.X for p in world_corners]
        coords_y = [p.Y for p in world_corners]
        coords_z = [p.Z for p in world_corners]

        # Create new BoundingBox
        new_bbox = BoundingBoxXYZ()
        new_bbox.Min = XYZ(min(coords_x), min(coords_y), min(coords_z))
        new_bbox.Max = XYZ(max(coords_x), max(coords_y), max(coords_z))
        new_bbox.Transform = Transform.Identity

        return new_bbox

    except Exception as ex:
        print("Error reorienting bbox: {}".format(str(ex)))
        return bbox


def apply_cropbox_to_configured_3d_view(cropbox):
    """
    Applies the cropbox as a section box to the configured 3D view.
    UPDATED: Uses the configured view instead of searching by user name.

    Args:
        cropbox: BoundingBox to apply

    Returns:
        bool: True if applied successfully
    """
    if not cropbox:
        print("Error: cropbox is None")
        return False

    # Get configured 3D view
    target_view = get_configured_3d_view()

    if not target_view:
        forms.alert(
            "❌ 3D view not configured ❌",
            title="Configuration error",
            sub_msg="No configured 3D view was found.\n\n"
                   "First run the **Configuration** button to "
                   "select a 3D view.",
            ok=True,
            exitscript=True,
            warn_icon=True
        )
        return False

    # print("Applying cropbox to configured view: {}".format(target_view.Name))

    # Apply changes in an optimized transaction
    try:
        with Transaction(revit.doc, "Apply CropBox to Configured 3D View") as transaction:
            transaction.Start()

            # Apply section box
            target_view.SetSectionBox(cropbox)

            # Remove template if it exists (to avoid conflicts)
            if target_view.ViewTemplateId != ElementId.InvalidElementId:
                target_view.ViewTemplateId = ElementId.InvalidElementId

            # Hide unwanted categories in batch
            categories_to_hide = [
                ElementId(BuiltInCategory.OST_Levels),           # Levels
                ElementId(BuiltInCategory.OST_VolumeOfInterest)  # Scope boxes
            ]

            for category_id in categories_to_hide:
                try:
                    target_view.SetCategoryHidden(category_id, True)
                except:
                    # Continue if a category cannot be hidden
                    pass

            transaction.Commit()

        # Activate view and refresh
        revit.uidoc.ActiveView = target_view
        revit.uidoc.RefreshActiveView()

        # print("✅ CropBox applied successfully to: {}".format(target_view.Name))
        return True

    except Exception as ex:
        print("Error applying cropbox: {}".format(str(ex)))
        return False


def get_transformed_crop_box_for_section(view):
    """
    Gets a transformed cropbox for section views.
    OPTIMIZATION: Simplified process and better error handling.

    Args:
        view: Active section view

    Returns:
        BoundingBoxXYZ: Transformed box
    """
    try:
        # User selection
        selection_style = Selection.PickBoxStyle.Crossing
        selected_box = revit.uidoc.Selection.PickBox(
            selection_style,
            "Select the area in the section view"
        )

        user_min_point = selected_box.Min
        user_max_point = selected_box.Max

        # Get the current cropbox of the view
        view_bbox = view.CropBox
        if not view_bbox or not view_bbox.Enabled:
            print("Warning: CropBox not available, using user selection")
            # Create a basic bbox from the selection
            transformed_bbox = BoundingBoxXYZ()
            transformed_bbox.Min = user_min_point
            transformed_bbox.Max = user_max_point
            return transformed_bbox

        # Apply transformation to the global system
        transform = view_bbox.Transform
        view_min_point = transform.OfPoint(view_bbox.Min)
        view_max_point = transform.OfPoint(view_bbox.Max)

        # Combine view coordinates and user selection
        transformed_bbox = BoundingBoxXYZ()
        transformed_bbox.Min = XYZ(
            min(view_min_point.X, view_max_point.X),
            min(user_min_point.Y, user_max_point.Y),
            min(view_min_point.Z, view_max_point.Z)
        )
        transformed_bbox.Max = XYZ(
            max(view_min_point.X, view_max_point.X),
            max(user_min_point.Y, user_max_point.Y),
            max(view_min_point.Z, view_max_point.Z)
        )

        return transformed_bbox

    except Exception as ex:
        print("Error getting transformed crop box: {}".format(str(ex)))
        return None


def show_configuration_info():
    """
    Shows information about the current configuration before running.
    """
    config_data = load_view_configuration()

    if config_data:
        view_name = config_data.get('selected_view_name', 'Unknown')
        # print("📋 Current configuration:")
        # print("   3D View: {}".format(view_name))
        # print("   Configured: {}".format(config_data.get('timestamp', 'N/A')))
    else:
        print("⚠️  No configuration available")


def run_main_script():
    """
    Optimized main function of the script.
    UPDATED: Verifies configuration before proceeding.
    """
    try:
        # Show configuration information
        show_configuration_info()

        # Verify that a configuration exists
        if not load_view_configuration():
            forms.alert(
                "❌ No configuration ❌",
                title="Configuration required",
                sub_msg="Before using Magic 3D View, you must:\n\n"
                       "1. Run the **Configuration** button\n"
                       "2. Select a 3D view\n"
                       "3. Then run this command",
                ok=True,
                exitscript=True,
                warn_icon=True
            )
            return

        # Get active view
        active_view = revit.active_view

        # Early validation of the view type
        if not is_supported_view(active_view):
            forms.alert(
                "Unsupported view type",
                title="View format error",
                sub_msg="Run the command from:\n• Floor plan\n• Ceiling plan\n• Engineering view\n• Section view",
                ok=True,
                exitscript=True,
                warn_icon=True
            )
            return

        # print("Processing view: {} - Type: {}".format(
        #     active_view.Name,
        #     active_view.ViewType
        # ))

        # Process according to view type
        result_bbox = None

        if is_plan_view(active_view):
            # print("Processing as plan view...")
            result_bbox = get_crop_box_from_view_range(active_view)
        else:
            # print("Processing as section view...")
            result_bbox = get_transformed_crop_box_for_section(active_view)

        # Validate result
        if not result_bbox:
            forms.alert(
                "Error processing the selection",
                title="Processing error",
                sub_msg="The bounding box could not be created from the selection",
                ok=True,
                warn_icon=True
            )
            return

        # Apply to configured 3D view
        # print("Applying cropbox to configured 3D view...")
        success = apply_cropbox_to_configured_3d_view(result_bbox)

        if success:
            # print("✅ Script executed successfully")

            # Show additional confirmation
            config_data = load_view_configuration()
            view_name = config_data.get('selected_view_name', 'Configured')

            # forms.alert(
            #     "✅ Magic 3D View applied ✅",
            #     title="Operation completed",
            #     sub_msg="The 3D view **{}** has been updated "
            #            "with the selection made.".format(view_name),
            #     ok=True
            # )
        else:
            print("❌ Error applying cropbox")

    except Exception as ex:
        print("Critical error in main script: {}".format(str(ex)))
        forms.alert(
            "Critical error",
            title="Execution error",
            sub_msg="An unexpected error occurred:\n{}".format(str(ex)),
            ok=True,
            warn_icon=True
        )


def clear_cache():
    """Clears the view cache."""
    global _view_cache
    _view_cache.clear()


# ================================================================
# 🚀 MAIN ENTRY POINT
# ================================================================
if __name__ == "__main__":
    try:
        run_main_script()
    finally:
        # Clear cache regardless of the result
        clear_cache()
