# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Config Folder\nShortcuts"
__doc__   = """
====== Description =====
Configures the folder paths used by the Folder 1 to Folder 4 shortcut buttons.

====== How to =====
1. Click the button and choose which folder shortcut you want to configure (Folder 1 to 4).
2. Pick the folder in the dialog. The path is saved.
3. Shift + Click: shows the currently stored folder paths.

Author: Ing. Arq. Antonio Rojas
"""
# pyRevit Extra MetaTags (optional)
__author__ = "Antonio Rojas"

#========IMPORTS========
import os
import json

from Autodesk.Revit.DB import *
from Autodesk.Revit.UI import *
from Autodesk.Revit.DB.Electrical import *

# pyRevit
from pyrevit import forms, revit, script

# .NET
import clr
clr.AddReference('System')
from System.Collections.Generic import List

#========VARIABLES========
doc     = __revit__.ActiveUIDocument.Document       #type-Document
uidoc   = __revit__.ActiveUIDocument                #type-UIDocument
from Autodesk.Revit.ApplicationServices import *
app     = __revit__.Application                     #type-Application
active_view = doc.ActiveView                        # Get current view
path_scrypt = os.path.dirname(__file__)             # Absolute path to the folder where the script is located

# Allows custom prints in the output window
output = script.get_output()

#========MAIN========

# Storage name must stay unchanged so saved user settings keep working
datafile = script.get_document_data_file("FolderShortcuts1", "json")


if datafile and os.path.exists(datafile) :
    # If the file exists, load the data
    with open(datafile, 'r') as f:
        mod_data = json.load(f)
else:
    # If it does not exist, initialize the data and create the file
    path1 = path2 = path3 = path4 = None
    mod_data = {"F1": path1, "F2": path2, "F3": path3, "F4": path4}

    # Create the file and save the initial data
    with open(datafile, 'w') as f:
        json.dump(mod_data, f, indent=4)

# Ask the user which shortcut to configure
try:
    selected_option = forms.CommandSwitchWindow.show(
        ['Folder 1', 'Folder 2', 'Folder 3', 'Folder 4'],
         message='Select Option:',
    )
except:
    exit()

# Logic to select folders
if selected_option == 'Folder 1':
    mod_data["F1"] = forms.pick_folder()


elif selected_option == 'Folder 2':
    mod_data["F2"] = forms.pick_folder()


elif selected_option == 'Folder 3':
    mod_data["F3"]  = forms.pick_folder()


elif selected_option == 'Folder 4':
    mod_data["F4"] = forms.pick_folder()

# Write the information to the configuration file
try:
    f = open(datafile, 'w')
    json.dump(mod_data, f)
    f.close()
except:
    print("Error: Fail to write .json file")

# Print a confirmation
output.print_md("## Saved folder paths")
for key, value in mod_data.iteritems():
    print(key, value)
