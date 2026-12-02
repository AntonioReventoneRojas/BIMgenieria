# -*- coding: utf-8 -*-
__title__= "Tabla 1 " #Name of the button displayed in Revit UI
__doc__= """Porcentaje de la sección transversal en tubo conduit y en tubería para los conductores y cables

Fuente: NORMA Oficial Mexicana NOM-001-SEDE-2012, Instalaciones Eléctricas (utilización) 
""" #Description of the button displayed in Revit UI


#IMPORTS
#---------------------------------------------------------------
import os, sys, datetime                                    #Regular imports

import pyrevit.revit.db.query
from Autodesk.Revit.DB import *                             #Import DB Classes
from Autodesk.Revit.UI import *                             #Import UI Classes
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
doc     = __revit__.ActiveUIDocument.Document       #type: Document
uidoc   = __revit__.ActiveUIDocument                #type: UIDocument
from Autodesk.Revit.ApplicationServices import *
app     = __revit__.Application                     #type: Application
active_view = doc.ActiveView                        #Get current view
path_scrypt = os.path.dirname(__file__)             #Absolute path to folder where sript is ocated

#GLOBAL VARIABLES
output = script.get_output()

#FUNCTIONS
#---------------------------------------------------------------


#CLASSES
#---------------------------------------------------------------


#MAIN
#---------------------------------------------------------------
#CODE START HERE
output.set_width(840)
output.set_height(730)

output.print_md('#Tabla 1')
output.print_md("""###Porcentaje de la sección transversal en tubo conduit y en tubería para los conductores y cables.""")
print("""Fuente: NORMA Oficial Mexicana NOM-001-SEDE-2012, Instalaciones Eléctricas (utilización) """)
print("\n")
print("""
NOTA 1: Esta Tabla 1 se basa en las condiciones más comunes de cableado y alineación de los conductores, cuando la longitud de los tramos y el número de curvas de los cables están dentro de límites razonables. Sin embargo, en determinadas condiciones se podrá ocupar una parte mayor o menor de los conductos.
NOTA 2: Cuando se instalen tres conductores o cables dentro de una canalización, si la relación de la canalización (diámetro interno) con el conductor o cable (diámetro externo) está entre 2.8 y 3.2, los cables se podrán atascar dentro de la canalización por lo que se debe instalar una canalización de tamaño inmediato superior. Si bien puede ocurrir un atascamiento cuando se instalen cuatro o más conductores o cables dentro de una canalización, la probabilidad es muy baja.
""")


# HTML de la tabla
table_html = """

"""



output.inject_to_body('div', table_html)

#---------------------------------------------------
#CODE ENDS HERE
#---------------------------------------------------------------


