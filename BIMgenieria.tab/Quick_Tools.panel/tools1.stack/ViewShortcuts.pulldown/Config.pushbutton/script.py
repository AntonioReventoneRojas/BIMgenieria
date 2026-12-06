# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Config View\nShortcuts"
__doc__   = """
====== Description =====
Stores the active view in one of the 5 view shortcut slots, so it can be opened later with the Shortcut buttons.

====== How to =====
1. Open the view you want to store (it must be the active view).
2. Click the button and choose the shortcut slot (Shortcut 1 to 5).
3. A confirmation dialog shows the view saved in that slot.
4. Use the Shortcut 1-4 buttons to jump back to the stored views.
Tip: assign keyboard shortcuts to the Shortcut buttons for fast navigation.

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========

import os
import json
from pyrevit import script, forms
from Autodesk.Revit.UI import TaskDialog, TaskDialogCommonButtons

# Get the current document and active view
doc = __revit__.ActiveUIDocument.Document
uidoc = __revit__.ActiveUIDocument
active_view = doc.ActiveView

def validate_and_load_data():
    """
    Validate the existence of the JSON file and load/initialize data
    """
    # Get the data file path using pyRevit's script module
    datafile = script.get_document_data_file("ViewShortcuts", "json")
    
    if datafile and os.path.exists(datafile):
        # If file exists, load the data
        try:
            with open(datafile, 'r') as f:
                mod_data = json.load(f)
            # print("✓ Configuration file loaded successfully")
        except Exception as e:
            print("Error loading JSON file: {}".format(str(e)))
            # Initialize default data if file is corrupted
            mod_data = initialize_default_data()
    else:
        # If file doesn't exist, initialize data and create file
        print("Configuration file not found. Creating new one...")
        mod_data = initialize_default_data()
        
        # Create the file and save initial data
        try:
            with open(datafile, 'w') as f:
                json.dump(mod_data, f, indent=4)
            # print("✓ Configuration file created successfully")
        except Exception as e:
            print("Error creating JSON file: {}".format(str(e)))
            return None, None
    
    return datafile, mod_data

def initialize_default_data():
    """
    Initialize default data structure for shortcuts
    """
    return {
        "Shortcut1": None,
        "Shortcut2": None, 
        "Shortcut3": None,
        "Shortcut4": None,
        "Shortcut5": None
    }

def get_current_view_info():
    """
    Get the Element ID and name of the current view
    """
    if active_view:
        view_id = active_view.Id.IntegerValue
        view_name = active_view.Name
        view_type = active_view.ViewType
        
        return {
            "id": view_id,
            "name": view_name,
            "type": str(view_type)
        }
    else:
        return None

def ask_user_shortcut_selection():
    """
    Ask user which shortcut they want to configure
    """
    try:
        selected_option = forms.CommandSwitchWindow.show(
            ['Shortcut 1', 'Shortcut 2', 'Shortcut 3', 'Shortcut 4', 'Shortcut 5'],
            message='Select which shortcut to configure:',
        )
        return selected_option
    except:
        return None

def save_shortcut_data(datafile, mod_data, shortcut_key, view_info):
    """
    Save the shortcut data to JSON file
    """
    # Update the data with current view info
    mod_data[shortcut_key] = view_info
    
    # Write the information to the configuration file
    try:
        with open(datafile, 'w') as f:
            json.dump(mod_data, f, indent=4)
        return True
    except Exception as e:
        print("Error: Failed to write .json file - {}".format(str(e)))
        return False

def show_confirmation_dialog(shortcut_name, view_name, success):
    """
    Show confirmation dialog to user
    """
    if success:
        message = "✓ SUCCESS\n\n{} has been configured with:\nView: {}\n\nConfiguration saved successfully!".format(
            shortcut_name, view_name)
        title = "Shortcut Configured"
    else:
        message = "✗ ERROR\n\nFailed to save {} configuration.\nPlease try again.".format(shortcut_name)
        title = "Configuration Error"
    
    dialog = TaskDialog(title)
    dialog.MainInstruction = message
    dialog.CommonButtons = TaskDialogCommonButtons.Ok
    dialog.Show()

def main():
    """
    Main function to execute the tool
    """
    # print("=" * 50)
    # print("VIEW SHORTCUTS CONFIGURATOR")
    # print("=" * 50)
    
    # Step 1: Validate and load JSON data
    datafile, mod_data = validate_and_load_data()
    if not datafile or not mod_data:
        show_confirmation_dialog("", "", False)
        return
    
    # Step 2: Get current view information
    current_view_info = get_current_view_info()
    if not current_view_info:
        print("Error: No active view found")
        show_confirmation_dialog("", "", False)
        return
    
    # print("Current View: {} (ID: {})".format(
    #     current_view_info["name"], current_view_info["id"]))
    
    # Step 3: Ask user which shortcut to configure
    selected_option = ask_user_shortcut_selection()
    if not selected_option:
        print("Operation cancelled by user")
        return
    
    # Map user selection to data key
    shortcut_mapping = {
        'Shortcut 1': 'Shortcut1',
        'Shortcut 2': 'Shortcut2', 
        'Shortcut 3': 'Shortcut3',
        'Shortcut 4': 'Shortcut4',
        'Shortcut 5': 'Shortcut5'
    }
    
    shortcut_key = shortcut_mapping[selected_option]
    
    # Step 4: Save the configuration
    success = save_shortcut_data(datafile, mod_data, shortcut_key, current_view_info)
    
    # Step 5: Show confirmation
    show_confirmation_dialog(selected_option, current_view_info["name"], success)
    
    # if success:
    # #     print("✓ {} configured with view: {}".format(selected_option, current_view_info["name"]))
    # #     print("Data file location: {}".format(datafile))
    
    # print("=" * 50)

# Execute the main function
if __name__ == '__main__':
    main()