# -*- coding: utf-8 -*-

#========SCRIPT INFO========
__title__ = "Config 3D View"
__doc__ = """
This tool allows users to select a 3D view from the model and store it as a configuration
for later use. The configuration is saved in the user’s instance data and can be recalled
to maintain a consistent 3D view setup across sessions.

====== How to =====

1. Run the script from pyRevit.
2. Select a 3D view from the presented list.
3. The selection is saved and can be referenced in future sessions.

====== Parameters =====

- Selected 3D View: Name and ID of the view stored in configuration.
- Model Path: The full path of the current Revit model.

Author: Ing. Arq. Antonio Rojas
"""
__author__ = "Antonio Rojas"

# pyRevit imports
from pyrevit import revit, DB, UI
from pyrevit import script
from pyrevit import forms
from pyrevit.userconfig import user_config
from pyrevit.compat import get_elementid_value_func

# Standard library imports
import json
import os

# Get current document and logger
doc = revit.doc
logger = script.get_logger()

# Configuration file identifier
CONFIG_FILE_ID = 'selected_3d_view_config'

# ElementId compatibility
get_elementid_value = get_elementid_value_func()


def get_all_3d_views():
    """
    Collect all 3D views from the current model.

    Returns:
        list: List of 3D View elements
    """
    try:
        # Create a filtered element collector for 3D views
        collector = DB.FilteredElementCollector(doc)

        # Filter for ViewType.ThreeD
        three_d_views = collector.OfClass(DB.View3D).ToElements()

        # Filter out templates and non-accessible views
        valid_views = []
        for view in three_d_views:
            if not view.IsTemplate and view.CanBePrinted:
                valid_views.append(view)

        logger.debug(
            "Found {} valid 3D views".format(
                len(valid_views)
            )
        )

        return valid_views

    except Exception as e:
        logger.error(
            "Error collecting 3D views: {}".format(str(e))
        )
        return []


def create_view_selection_list(views):
    """
    Create a list of view names with their IDs for selection.

    Args:
        views (list): List of 3D View elements

    Returns:
        list: List of dictionaries with view info
    """
    view_options = []

    for view in views:
        view_info = {
            'name': view.Name,
            'id': get_elementid_value(view.Id),
            'element': view
        }

        view_options.append(view_info)

    return view_options


def load_existing_config():
    """
    Load existing configuration data if it exists.

    Returns:
        dict or None: Configuration data or None if not found
    """
    try:
        # Get the data file path
        data_file = script.get_instance_data_file(
            CONFIG_FILE_ID,
            add_cmd_name=False
        )

        if os.path.exists(data_file):
            with open(data_file, 'r') as f:
                config_data = json.load(f)

            logger.debug(
                "Loaded existing configuration: {}".format(
                    config_data
                )
            )

            return config_data

        else:
            logger.debug(
                "No existing configuration found"
            )
            return None

    except Exception as e:
        logger.error(
            "Error loading configuration: {}".format(str(e))
        )
        return None


def store_data(selected_view):
    """
    Store the selected view data to configuration file.

    Args:
        selected_view (dict): Dictionary containing view information

    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Prepare data to store
        config_data = {
            'selected_view_id': selected_view['id'],
            'selected_view_name': selected_view['name'],
            'model_path': doc.PathName
        }

        # Get the data file path
        data_file = script.get_instance_data_file(
            CONFIG_FILE_ID,
            add_cmd_name=False
        )

        # Ensure directory exists
        data_dir = os.path.dirname(data_file)

        if not os.path.exists(data_dir):
            os.makedirs(data_dir)

        # Write configuration data
        with open(data_file, 'w') as f:
            json.dump(config_data, f, indent=2)

        logger.debug(
            "Configuration stored successfully: {}".format(
                data_file
            )
        )

        return True

    except Exception as e:
        logger.error(
            "Error storing configuration: {}".format(str(e))
        )
        return False


def main():
    """
    Main execution function for the configuration button.
    """
    try:
        # Step 1: Check for existing configuration
        existing_config = load_existing_config()

        if existing_config:
            logger.info(
                "Found existing configuration for view: {}".format(
                    existing_config.get(
                        'selected_view_name',
                        'Unknown'
                    )
                )
            )

        # Step 2: Collect all 3D views from the model
        all_3d_views = get_all_3d_views()

        if not all_3d_views:
            forms.alert(
                "No 3D views found in the current model.",
                title="Configuration Error",
                exitscript=True
            )

        # Step 3: Create selection options
        view_options = create_view_selection_list(
            all_3d_views
        )

        view_names = [
            view['name']
            for view in view_options
        ]

        # Step 4: Ask user for selection using SelectFromList
        selected_view_name = forms.SelectFromList.show(
            view_names,
            title="Select 3D View for Configuration",
            message="Choose the 3D view to store in configuration:",
            multiselect=False
        )

        if not selected_view_name:
            # User cancelled selection
            logger.info(
                "User cancelled view selection"
            )
            return

        # Step 5: Find the selected view data
        selected_view = None

        for view_option in view_options:
            if view_option['name'] == selected_view_name:
                selected_view = view_option
                break

        if not selected_view:
            forms.alert(
                "Error: Could not find selected view data.",
                title="Configuration Error"
            )
            return

        # Step 6: Store the selected view data
        storage_success = store_data(
            selected_view
        )

        # Step 7: Show confirmation to user
        if storage_success:
            forms.alert(
                "Configuration completed successfully!\n\n"
                "Selected 3D View: {}\n"
                "View ID: {}".format(
                    selected_view['name'],
                    selected_view['id']
                ),
                title="Configuration Completed",
                sub_msg="The 3D view selection has been saved.",
                warn_icon=False
            )

        else:
            forms.alert(
                "Error: Configuration could not be completed.\n"
                "Please check the console for more details.",
                title="Configuration Error"
            )

    except Exception as e:
        logger.error(
            "Main execution error: {}".format(
                str(e)
            )
        )

        forms.alert(
            "An unexpected error occurred during configuration.\n"
            "Error: {}".format(str(e)),
            title="Configuration Error"
        )


# Execute main function
if __name__ == '__main__':
    main()