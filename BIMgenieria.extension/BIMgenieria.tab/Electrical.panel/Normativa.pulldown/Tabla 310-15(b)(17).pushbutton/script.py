# -*- coding: utf-8 -*-
__title__= "Tabla 310-15(b)(17)" #Name of the button displayed in Revit UI
__doc__= """- Ampacidades permisibles de conductores individuales aislados para tensiones hasta e
incluyendo 2000 volts al aire libre, basadas en una temperatura ambiente de 30 °C*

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
output.set_width(830)


output.print_md('#Tabla 310-15(b)(17)')
output.print_md("""###Ampacidades permisibles de conductores individuales aislados para tensiones hasta e incluyendo 2000
                    volts al aire libre, basadas en una temperatura ambiente de 30 °C""")
print("""####Fuente: NORMA Oficial Mexicana NOM-001-SEDE-2012, Instalaciones Eléctricas (utilización) """)


# HTML de la tabla
table_html = """


"""



output.inject_to_body('div', table_html)

#---------------------------------------------------
#CODE ENDS HERE
#---------------------------------------------------------------
