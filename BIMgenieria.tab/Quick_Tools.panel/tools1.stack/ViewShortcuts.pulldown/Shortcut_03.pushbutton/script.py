# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Shortcut 3"
__doc__   = """
====== Description =====
Opens and makes active the view stored in view shortcut 3.

====== How to =====
1. First store a view in slot 3 with the "Config Shortcuts" button of this pulldown (open the view, then pick Shortcut 3).
2. Click this button to jump to that view.
If the stored view was deleted from the project, a message asks you to reconfigure the shortcut.
Tip: assign a keyboard shortcut to this button for fast navigation.

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========

import os
import json
from pyrevit import script
from Autodesk.Revit.UI import TaskDialog, TaskDialogCommonButtons
from Autodesk.Revit.DB import ElementId

# Get the current document and UI document
doc = __revit__.ActiveUIDocument.Document
uidoc = __revit__.ActiveUIDocument

def load_shortcut_data():
    """
    Load the shortcut data from JSON file
    """
    # Get the data file path (same as configurator)
    datafile = script.get_document_data_file("ViewShortcuts", "json")
    
    if datafile and os.path.exists(datafile):
        try:
            with open(datafile, 'r') as f:
                mod_data = json.load(f)
            return mod_data
        except Exception as e:
            print("Error loading configuration file: {}".format(str(e)))
            return None
    else:
        print("Configuration file not found. Please configure shortcuts first.")
        return None

def get_view_by_id(view_id):
    """
    Get view element by ID
    """
    try:
        element_id = ElementId(int(view_id))
        view_element = doc.GetElement(element_id)
        
        # Check if element exists and is a view
        if view_element and hasattr(view_element, 'ViewType'):
            return view_element
        else:
            return None
    except:
        return None

def open_shortcut_view(shortcut_data):
    """
    Open the view stored in the shortcut
    """
    if not shortcut_data:
        show_error_dialog("Shortcut 3 is not configured", 
                         "Please configure Shortcut 1 first using the configurator tool.")
        return False
    
    view_id = shortcut_data.get("id")
    view_name = shortcut_data.get("name", "Unknown")
    
    if not view_id:
        show_error_dialog("Invalid shortcut data", 
                         "Shortcut 1 contains invalid data. Please reconfigure.")
        return False
    
    # Get the view element
    target_view = get_view_by_id(view_id)
    
    if not target_view:
        show_error_dialog("View not found", 
                         "The view '{}' (ID: {}) no longer exists in the project.\n\nPlease reconfigure Shortcut 1.".format(
                             view_name, view_id))
        return False
    
    try:
        # Set the view as active
        uidoc.ActiveView = target_view
        
        # Alternative method if the above doesn't work in some Revit versions
        # uidoc.RequestViewChange(target_view)
        
        return True
        
    except Exception as e:
        show_error_dialog("Error opening view", 
                         "Failed to open view '{}'.\n\nError: {}".format(view_name, str(e)))
        return False

def show_success_dialog(title, message):
    """
    Show success dialog to user
    """
    dialog = TaskDialog(title)
    dialog.MainInstruction = "✓ SUCCESS"
    dialog.MainContent = message
    dialog.CommonButtons = TaskDialogCommonButtons.Ok
    dialog.Show()

def show_error_dialog(title, message):
    """
    Show error dialog to user
    """
    dialog = TaskDialog(title)
    dialog.MainInstruction = "⚠ ERROR"
    dialog.MainContent = message
    dialog.CommonButtons = TaskDialogCommonButtons.Ok
    dialog.Show()

def main():
    """
    Main function to execute the shortcut opener
    """
    # Step 1: Load shortcut data
    shortcut_data = load_shortcut_data()
    if not shortcut_data:
        show_error_dialog("Configuration Not Found", 
                         "No shortcut configuration found.\n\nPlease run the configurator tool first.")
        return
    
    # Step 2: Get Shortcut 3 data
    shortcut3_data = shortcut_data.get("Shortcut3")
    
    if not shortcut3_data:
        show_error_dialog("Shortcut 3 Not Configured", 
                         "Shortcut 3 is not configured.\n\nPlease configure it using the configurator tool.")
        return
    
    # Step 3: Open the view
    open_shortcut_view(shortcut3_data)

# Execute the main function
if __name__ == '__main__':
    main()
    