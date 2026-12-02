# -*- coding: utf-8 -*-
__title__= "Tabla 430-150 " #Name of the button displayed in Revit UI
__doc__= """Corriente eléctrica a plena carga de motores trifásicos de c.a.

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

output.print_md('#Tabla 430-150')
output.print_md("""###Corriente eléctrica a plena carga de motores trifásicos de c.a.""")
print("""Fuente: NORMA Oficial Mexicana NOM-001-SEDE-2012, Instalaciones Eléctricas (utilización) """)
print("\n")
print("""
Los siguientes valores de corriente eléctrica a plena carga son típicos para motores que funcionen a 
velocidades normales para transmisión por banda y con características de par también normales. Los 
motores de velocidad especialmente baja o de alto par pueden requerir corrientes a plena carga 
mayores, y los de velocidades múltiples deben tener una corriente a plena carga que varía con la 
velocidad; en estos casos debe usarse la corriente a plena carga indicada en la placa de datos. Las 
tensiones eléctricas listadas son nominales de motores. Las corrientes listadas deben usarse para 
sistemas de tensiones eléctricas nominales de 110 V hasta 120 V, 220 V hasta 240 V, 440 V hasta 
480 V y 550 V hasta 600 V.
""")


# HTML de la tabla
table_html = """

"""



output.inject_to_body('div', table_html)

#---------------------------------------------------
#CODE ENDS HERE
#---------------------------------------------------------------


