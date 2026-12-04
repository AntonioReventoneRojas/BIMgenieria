# -*- coding: utf-8 -*-
__title__= "Get 3D Section Box" #Name of the button displayed in Revit UI
__doc__= """ 

""" #Description of the button displayed in Revit UI

# pyRevit Extra MetaTags (optional)
__author__= "Antonio Rojas"


#IMPORTS
#---------------------------------------------------------------
import os, sys, datetime                                    #Regular imports
import json
import pyrevit.revit.db.query
import Autodesk
from Autodesk.Revit.DB import *                             #Import DB Classes
from Autodesk.Revit.UI import Selection                             #Import UI Classes
from Autodesk.Revit.DB.Electrical import  *                 #Import discipline modules

#pyRevit Imports
from pyrevit import forms, revit, script

#.NET Imports
import clr
clr.AddReference('System')
from System.Collections.Generic import List
#List_example = List[ElementId]()

#VARIABLES
#---------------------------------------------------------------
doc     = __revit__.ActiveUIDocument.Document       #type-Document
uidoc   = __revit__.ActiveUIDocument                #type-UIDocument
from Autodesk.Revit.ApplicationServices import *
app     = __revit__.Application                     #type-Application
active_view = doc.ActiveView                        #Get current view
path_scrypt = os.path.dirname(__file__)             #Absolute path to folder where sript is ocated

#GLOBAL VARIABLES
#VARIABLE QUE PERMITE UTILIZAR IMPRESIONES CUSTOM EN LA TERMINAL
output = script.get_output()


#FUNCTIONS
#---------------------------------------------------------------


#CLASSES
#---------------------------------------------------------------


#MAIN
#---------------------------------------------------------------
#CODE START HERE

# Create the selection style for PickBox
pboxS = Autodesk.Revit.UI.Selection.PickBoxStyle.Enclosing

# Select the box with the Directional style
pickedBox = uidoc.Selection.PickBox(pboxS, "Drag a selection box")

# Print the point coordinates
point1 = pickedBox.Min
point2 = pickedBox.Max

if point1 and point2:
    print("Point 1: ", point1)
    print(point1.X, point1.Y, point1.Z)
    print("Point 2: ", point2)
    print(point2.X, point2.Y, point2.Z)

# Look for the 3D view named "Magic_3D_View"
view_name = "Magic_3D_View"
view_3d = None

# Loop through all views in the project
for view in FilteredElementCollector(revit.doc).OfClass(View3D):
    if view.Name == view_name:
        view_3d = view
        break

# If the view was not found, create it
if view_3d is None:
    # Look for the first 3D view type in the model
    first_3d_view_type = None
    for view_type in FilteredElementCollector(revit.doc).OfClass(View3D):
        first_3d_view_type = view_type.GetTypeId()
        break

    if first_3d_view_type:
        with revit.Transaction('Create 3D view Magic_3D_View'):
            # Create a new 3D view with the 3D view type found
            view_3d = View3D.CreateIsometric(revit.doc, first_3d_view_type)
            view_3d.Name = view_name
           

        print("3D view 'Magic_3D_View' created.")
    else:
        print("No 3D view type was found in the project.")
else:
    print(view_3d.GetSectionBox())

# If the 3D view is found, modify its Bounding Box
if view_3d:
    with revit.Transaction('Modify BoundingBox of Magic_3D_View'):

        # Create a new BoundingBoxXYZ object
        bounding_box = BoundingBoxXYZ()

        # Assign the new values to Min and Max
        bounding_box.Min = XYZ(point1.X, point1.Y, 36)
        bounding_box.Max = XYZ(point2.X, point2.Y, 25)

        # Get the current Section Box (BoundingBox)
        section_box = view_3d.GetSectionBox()

        # Set the new BoundingBox as the SectionBox of the 3D view
        view_3d.SetSectionBox(bounding_box)

    print("BoundingBox of 'Magic_3D_View' modified.")
else:
    print("3D view 'Magic_3D_View' was not found.")

#CODE ENDS HERE
#---------------------------------------------------------------