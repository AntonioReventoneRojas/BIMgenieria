# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Config Magic Section"
__doc__   = """
====== Description =====
Select and store the section view that the Magic Section tool will modify.
The selection is saved per model and reused by Magic Section.

====== How to =====
1- Run the tool.
2- Choose the section view from the list.
3- Run Magic Section to reposition that view.

Author: Ing. Arq. Antonio Rojas
"""
__author__ = "Antonio Rojas"

# pyRevit imports
from pyrevit import revit, DB, UI
from pyrevit import script
from pyrevit import forms
from pyrevit.userconfig import user_config

# Standard library imports
import json
import os

# Get current document and logger
doc = revit.doc
logger = script.get_logger()

# Configuration file identifier
CONFIG_FILE_ID = 'selected_section_view_config'

def get_all_section_views():
    """
    Collect all section views from the current model.
    
    Returns:
        list: List of Section View elements
    """
    try:
        # Create a filtered element collector for section views
        collector = DB.FilteredElementCollector(doc)
        
        # Filter for ViewType.Section
        section_views = collector.OfClass(DB.ViewSection).ToElements()
        
        # Filter out templates and non-accessible views
        valid_views = []
        for view in section_views:
            if not view.IsTemplate and view.CanBePrinted:
                valid_views.append(view)
        
        logger.debug("Found {} valid section views".format(len(valid_views)))
        return valid_views
        
    except Exception as e:
        logger.error("Error collecting section views: {}".format(str(e)))
        return []

def create_view_selection_list(views):
    """
    Create a list of view names with their IDs for selection.
    
    Args:
        views (list): List of Section View elements
        
    Returns:
        list: List of dictionaries with view info
    """
    view_options = []
    
    for view in views:
        view_info = {
            'name': view.Name,
            'id': view.Id.IntegerValue,
            'element': view,
            'view_type': 'Section'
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
        data_file = script.get_instance_data_file(CONFIG_FILE_ID, add_cmd_name=False)
        
        if os.path.exists(data_file):
            with open(data_file, 'r') as f:
                config_data = json.load(f)
            logger.debug("Loaded existing configuration: {}".format(config_data))
            return config_data
        else:
            logger.debug("No existing configuration found")
            return None
            
    except Exception as e:
        logger.error("Error loading configuration: {}".format(str(e)))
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
            'selected_view_type': selected_view['view_type'],
            'model_path': doc.PathName            
        }
        
        # Get the data file path
        data_file = script.get_instance_data_file(CONFIG_FILE_ID, add_cmd_name=False)
        
        # Ensure directory exists
        data_dir = os.path.dirname(data_file)
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
        
        # Write configuration data
        with open(data_file, 'w') as f:
            json.dump(config_data, f, indent=2)
        
        logger.debug("Configuration stored successfully: {}".format(data_file))
        return True
        
    except Exception as e:
        logger.error("Error storing configuration: {}".format(str(e)))
        return False

def get_stored_section_view():
    """
    Get the stored section view from configuration.
    
    Returns:
        DB.ViewSection or None: The stored section view element or None if not found
    """
    try:
        config_data = load_existing_config()
        
        if not config_data:
            logger.debug("No configuration data found")
            return None
        
        view_id = config_data.get('selected_view_id')
        if not view_id:
            logger.debug("No view ID found in configuration")
            return None
        
        # Try to get the view by ID
        element_id = DB.ElementId(view_id)
        view_element = doc.GetElement(element_id)
        
        if view_element and isinstance(view_element, DB.ViewSection):
            logger.debug("Successfully retrieved stored section view: {}".format(view_element.Name))
            return view_element
        else:
            logger.warning("Stored view ID does not correspond to a valid section view")
            return None
            
    except Exception as e:
        logger.error("Error retrieving stored section view: {}".format(str(e)))
        return None

def main():
    """
    Main execution function for the configuration button.
    """
    try:
        # Step 1: Check for existing configuration
        existing_config = load_existing_config()
        
        if existing_config:
            logger.info("Found existing configuration for view: {}".format(
                existing_config.get('selected_view_name', 'Unknown')))
        
        # Step 2: Collect all section views from the model
        all_section_views = get_all_section_views()
        
        if not all_section_views:
            forms.alert("No section views found in the current model.", 
                       title="Configuration Error", 
                       exitscript=True)
        
        # Step 3: Create selection options
        view_options = create_view_selection_list(all_section_views)
        view_names = [view['name'] for view in view_options]
        
        # Step 4: Ask user for selection using SelectFromList
        selected_view_name = forms.SelectFromList.show(
            view_names,
            title="Select Section View for Configuration",
            message="Choose the section view to store in configuration:",
            multiselect=False
        )
        
        if not selected_view_name:
            # User cancelled selection
            logger.info("User cancelled view selection")
            return
        
        # Step 5: Find the selected view data
        selected_view = None
        for view_option in view_options:
            if view_option['name'] == selected_view_name:
                selected_view = view_option
                break
        
        if not selected_view:
            forms.alert("Error: Could not find selected view data.", 
                       title="Configuration Error")
            return
        
        # Step 6: Store the selected view data
        storage_success = store_data(selected_view)
        
        # Step 7: Show confirmation to user
        if storage_success:
            forms.alert(
                "Configuration completed successfully!\n\n"
                "Selected Section View: {}\n"
                "View ID: {}".format(
                    selected_view['name'], 
                    selected_view['id']
                ),
                title="Configuration Completed",
                sub_msg="The section view selection has been saved.",
                warn_icon=False
            )
        else:
            forms.alert(
                "Error: Configuration could not be completed.\n"
                "Please check the console for more details.",
                title="Configuration Error"
            )
    
    except Exception as e:
        logger.error("Main execution error: {}".format(str(e)))
        forms.alert(
            "An unexpected error occurred during configuration.\n"
            "Error: {}".format(str(e)),
            title="Configuration Error"
        )

# Execute main function
if __name__ == '__main__':
    main()