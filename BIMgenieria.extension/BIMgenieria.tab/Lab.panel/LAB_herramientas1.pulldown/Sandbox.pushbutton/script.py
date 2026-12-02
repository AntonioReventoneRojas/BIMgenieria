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

# Crear el estilo de selección para PickBox
pboxS = Autodesk.Revit.UI.Selection.PickBoxStyle.Enclosing

# Seleccionar la caja con el estilo Directional
pickedBox = uidoc.Selection.PickBox(pboxS, "Arrastra una caja de selección")

# Imprimir las coordenadas de los puntos
point1 = pickedBox.Min
point2 = pickedBox.Max

if point1 and point2:
    print("Punto 1: ", point1)
    print(point1.X, point1.Y, point1.Z)
    print("Punto 2: ", point2)
    print(point2.X, point2.Y, point2.Z)

# Buscar la vista 3D llamada "Magic_3D_View"
view_name = "Magic_3D_View"
view_3d = None

# Recorrer todas las vistas en el proyecto
for view in FilteredElementCollector(revit.doc).OfClass(View3D):
    if view.Name == view_name:
        view_3d = view
        break

# Si no se encontró la vista, crearla
if view_3d is None:
    # Buscar el primer tipo de vista 3D en el modelo
    first_3d_view_type = None
    for view_type in FilteredElementCollector(revit.doc).OfClass(View3D):
        first_3d_view_type = view_type.GetTypeId()
        break

    if first_3d_view_type:
        with revit.Transaction('Crear vista 3D Magic_3D_View'):
            # Crear una nueva vista 3D con el tipo de vista 3D encontrado
            view_3d = View3D.CreateIsometric(revit.doc, first_3d_view_type)
            view_3d.Name = view_name
           

        print("Vista 3D 'Magic_3D_View' creada.")
    else:
        print("No se encontró un tipo de vista 3D en el proyecto.")
else:
    print(view_3d.GetSectionBox())

# Si encontramos la vista 3D, modificar su Bounding Box
if view_3d:
    with revit.Transaction('Modificar BoundingBox de Magic_3D_View'):

        # Crear un nuevo objeto BoundingBoxXYZ
        bounding_box = BoundingBoxXYZ()

        # Asignar los nuevos valores a Min y Max
        bounding_box.Min = XYZ(point1.X, point1.Y, 36)
        bounding_box.Max = XYZ(point2.X, point2.Y, 25)

        # Obtener la Section Box (BoundingBox) actual
        section_box = view_3d.GetSectionBox()

        # Establecer el nuevo BoundingBox en la SectionBox de la vista 3D
        view_3d.SetSectionBox(bounding_box)

    print("BoundingBox de 'Magic_3D_View' modificada.")
else:
    print("No se encontró la vista 3D 'Magic_3D_View'.")

#CODE ENDS HERE
#---------------------------------------------------------------