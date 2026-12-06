# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Config Shortcuts"
__doc__   = """
====== Description =====
Shows the folder paths currently stored for the Folder 1 to Folder 4 shortcut buttons.

====== How to =====
Shift + Click on the "Config Shortcuts" button to list the stored paths in the output window.

Author: Ing. Arq. Antonio Rojas
"""
# pyRevit Extra MetaTags (optional)
__author__ = "Antonio Rojas"

#========IMPORTS========
import os
import json

# pyRevit
from pyrevit import forms, revit, script, output

# .NET
import clr
clr.AddReference('System')

#========VARIABLES========
doc     = __revit__.ActiveUIDocument.Document       #type: Document
uidoc   = __revit__.ActiveUIDocument                #type: UIDocument
from Autodesk.Revit.ApplicationServices import *
app     = __revit__.Application                     #type: Application
active_view = doc.ActiveView                        # Get current view
path_scrypt = os.path.dirname(__file__)             # Absolute path to the folder where the script is located

# Allows custom prints in the output window
output = script.get_output()
path01 = None

#========MAIN========

# Load the configuration file (storage name must stay unchanged)
datafile = script.get_document_data_file("FolderShortcuts1", "json")

if datafile and os.path.exists(datafile) :
    # If the file exists, load the data
    with open(datafile, 'r') as f:
        mod_data = json.load(f)

# Print the paths currently stored in the configuration file
output.print_md("## Current folder paths")
for key, value in mod_data.iteritems():
    print(key, value)
