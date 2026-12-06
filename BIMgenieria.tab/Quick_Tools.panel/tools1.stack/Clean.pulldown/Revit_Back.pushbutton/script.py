# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Clean Revit back files"
__doc__   = """
====== Description =====
Deletes Revit backup files (e.g. Model.0001.rvt, Family.0002.rfa) from a selected folder, optionally including its subfolders.

====== How to =====
1. Click the button and pick the folder to clean.
2. Choose whether subfolders should be searched too.
3. Review the number of files found and confirm the deletion.
Warning: deleted files are permanently removed.

Author: Ing. Arq. Antonio Rojas
"""
# pyRevit Extra MetaTags (optional)
__author__ = "Antonio Rojas"

#========IMPORTS========
import os, sys, datetime, re

import pyrevit.revit.db.query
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

#========MAIN========

# Ask the user for the folder path
folder_path = forms.pick_folder()

# Check that the path is valid
if folder_path:
    # Ask the user whether to search subfolders too
    include_subfolders = forms.alert("Do you want to search subfolders too?", yes=True, no=True)

    # Revit backup files: name.0001.rvt, name.0001.rfa, name.0001.rte, name.0001.rft
    backup_pattern = re.compile(r"\.\d{4}\.(rvt|rfa|rte|rft)$", re.IGNORECASE)

    # Find files with the specified extensions
    files_to_delete = []
    if include_subfolders:
        # Search the folder and its subfolders
        for root, _, files in os.walk(folder_path):
            files_to_delete.extend(
                os.path.join(root, f) for f in files if backup_pattern.search(f)
            )
    else:
        # Search only the selected folder, without subfolders
        files_to_delete = [
            os.path.join(folder_path, f) for f in os.listdir(folder_path)
            if os.path.isfile(os.path.join(folder_path, f)) and backup_pattern.search(f)
        ]

    # Show the number of files found
    file_count = len(files_to_delete)
    if file_count > 0:
        # Ask the user for confirmation
        confirmation = forms.alert("{0} files were found to delete. Do you want to continue?".format(file_count),
                                    ok=False,
                                    yes=True,
                                    no=True)

        # If the user confirms, delete the files
        if confirmation:
            for file_path in files_to_delete:
                os.remove(file_path)
            forms.alert("Files deleted successfully.")
        else:
            forms.alert("Operation cancelled by the user.")
    else:
        forms.alert("No Revit backup files were found in the folder.")
else:
    forms.alert("No folder was selected.")
