# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Set\nSwitch ID"
__doc__   = """
====== Description =====
Version 1.0
Renames the Switch ID of all Lighting Devices in the model
sequentially: a...z, then aa, ab... and so on.

====== How to =====
Click the button. All Lighting Devices in the model receive a
sequential Switch ID and the number of edited elements is printed.

To do:
Handle three way switches
Ignore switches that already have a Switch Id

Author: Ing. Arq. Antonio Rojas
"""


#---------------------------------------------------------------
import os, sys, datetime                                    #Regular imports
import pyrevit.revit.db.query
from Autodesk.Revit.DB import *                             #Import DB Classes
from Autodesk.Revit.UI import *                             #Import UI Classes
from Autodesk.Revit.DB.Electrical import  *                 #Import discipline modules
import string

#pyRevit Imports
from pyrevit import forms, revit, script
output = script.get_output()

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


#FUNCTIONS
#---------------------------------------------------------------
def sucesion_abecedario(longitud):
    abecedario = string.ascii_lowercase  # 'abcdefghijklmnopqrstuvwxyz'
    sucesion = []

    for i in range(longitud):
        # Once past 'z', start with two-letter combinations
        if i < 26:
            sucesion.append(abecedario[i])
        else:
            # Compute the combination index, starting from 'aa'
            combinacion = abecedario[(i - 26) // 26] + abecedario[(i - 26) % 26]
            sucesion.append(combinacion)

    return sucesion

#MAIN
#---------------------------------------------------------------

#Create a collector with the switches of the model
all_switch = FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_LightingDevices).WhereElementIsNotElementType()

#Create a list with all the switches
elements = all_switch.ToElements()

#Get the length of the list
longitud_list = len(elements)

#Create the list of switch IDs
list_SwitchId = sucesion_abecedario(longitud_list)


#Start transaction to change the parameter
t = Transaction(doc, "Set Switch ID")
t.Start()

for e, id in zip(elements, list_SwitchId):
    param_switchid = e.get_Parameter(BuiltInParameter.RBS_ELEC_SWITCH_ID_PARAM)
    param_switchid.Set(str(id))

t.Commit()

output.print_md("## Switch ID's Updated")
output.print_md("### Number of elements edited:")
print(longitud_list)

