# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Folder 2"
__doc__   = """
====== Description =====
Opens in Windows Explorer the folder (or any Windows location) assigned to shortcut 2. Set a keyboard shortcut to this button for quick access.

====== How to =====
1. First assign the path with the "Config Shortcuts" button of this pulldown.
2. Click this button to open the saved folder.
Tip: assign a keyboard shortcut to this button for easy access.

Author: Ing. Arq. Antonio Rojas
"""
# pyRevit Extra MetaTags (optional)
__author__ = "Antonio Rojas"
__helpurl  = ""

#========IMPORTS========
import os
import json

from pyrevit.coreutils import open_folder_in_explorer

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
doc     = __revit__.ActiveUIDocument.Document       #type: Document
uidoc   = __revit__.ActiveUIDocument                #type: UIDocument
from Autodesk.Revit.ApplicationServices import *
app     = __revit__.Application                     #type: Application
active_view = doc.ActiveView                        # Get current view
path_scrypt = os.path.dirname(__file__)             # Absolute path to the folder where the script is located

# Storage name must stay unchanged so saved user settings keep working
datafile = script.get_document_data_file("FolderShortcuts1", "json")

#========MAIN========
try:
    with open(datafile, "r") as f:
        mod_data = json.load(f)
except:
    mod_data = None

if mod_data:
    path = mod_data.get("F2")
    path = os.path.realpath(path)
    os.startfile(path)
