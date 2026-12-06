# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Check\nBalance"
__doc__   = """
====== Description =====
Calculates the phase unbalance percentage of the electrical panels
in the project and reports the most critical panel first.

Formula:
((Highest Current - Lowest Current) / Highest Current) * 100

====== How to =====
The tool has two modes:
1 - Click: pick one or more Electrical Equipment elements (panels).
2 - Shift-Click: process all Electrical Equipment in the model.

To avoid crashes in projects with a large number of panels, mode 1
is the default. Use Shift-Click to run mode 2.

Known issue:
The tool raises an error if a selected element does not contain
the Panel Name parameter.

Author: Ing. Arq. Antonio Rojas
"""

# pyRevit Extra MetaTags (optional)
__author__= "Antonio Rojas"

#IMPORTS
#---------------------------------------------------------------
import os, sys, datetime                                    #Regular imports
import pdb

import pyrevit.revit.db.query
from Autodesk.Revit.DB import *                             #Import DB Classes
from Autodesk.Revit.UI import *                             #Import UI Classes
from Autodesk.Revit.DB.Electrical import  *                 #Import discipline modules

#pyRevit Imports
from pyrevit import forms, revit, script, output
from pyrevit import EXEC_PARAMS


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
output = script.get_output()

#MAIN
#---------------------------------------------------------------
#CODE START HERE

if EXEC_PARAMS.config_mode:
    # METHOD 2 - ALL ELECTRICAL EQUIPMENT IN THE MODEL
    # Create the collector to get the Electrical Equipment category elements
    collector = FilteredElementCollector(doc)

    # Filter only Electrical Equipment category elements
    electrical_equipment_filter = ElementCategoryFilter(BuiltInCategory.OST_ElectricalEquipment)
    electrical_equipment_filter = collector.WherePasses(electrical_equipment_filter).ToElements()

    # Convert to a list of FamilyInstance
    elements = [element for element in electrical_equipment_filter if isinstance(element, FamilyInstance)]
else:
    with forms.WarningBar(title="Select one or more panels"):
        # METHOD 1 - SELECTED ELECTRICAL EQUIPMENT
        elements = revit.selection.pick_elements_by_category("Electrical Equipment","Select object")

data_list = []


#BUG FIX
"""FOR NOW THE SCRIPT WORKS, BUT IF THERE IS AN ELECTRICAL EQUIPMENT THAT IS NOT
A PART TYPE CONTAINING THE PANEL NAME PARAMETER, THE SCRIPT STOPS

THIS IS THE CODE THAT HELPED FIND THE PROBLEM"""
    # for i, e in enumerate(elements):
    #     try:
    #         element_id = e.Id
    #         print("Processing index {0}, value: {1}, ElementId {2}".format(i, e, element_id))  # Using .format()
    #         tab_name = e.get_Parameter(BuiltInParameter.RBS_ELEC_PANEL_NAME).AsString()
    #
    #
    #     except Exception as ex:
    #         print("Error at index {0} with value {1}: {2}".format(i, e, ex))
    #
    #
    # sys.exit()

"""HERE IS A POSSIBLE SOLUTION
WHEN STARTING THE SCRIPT WITH THE SECOND OPTION, A CHECK SHOULD BE DONE TO KNOW
WHETHER THE ELEMENT IS AN ACCEPTED PART TYPE

ANOTHER POSSIBLE SOLUTION WOULD BE TO CHECK WHETHER THE PANEL NAME OR CURRENT PHASE A
PARAMETER EXISTS AND, IF NOT, STOP THE SCRIPT
"""

    # from Autodesk.Revit.DB import BuiltInParameter, PartType
    #
    #
    # def get_family_part_type(family_instance):
    #     """
    #     Gets the PartType of a FamilyInstance.
    #
    #     :param family_instance: FamilyInstance to evaluate.
    #     :return: PartType of the FamilyInstance or PartType.Undefined if it cannot be determined.
    #     """
    #     if family_instance and family_instance.Symbol and family_instance.Symbol.Family:
    #         family = family_instance.Symbol.Family
    #         param = family.get_Parameter(BuiltInParameter.FAMILY_CONTENT_PART_TYPE)
    #         if param:
    #             return PartType(param.AsInteger())
    #     return PartType.Undefined


for e in elements:
    # Get the parameters
    tab_name = e.get_Parameter(BuiltInParameter.RBS_ELEC_PANEL_NAME).AsString()
    currentA = e.get_Parameter(BuiltInParameter.RBS_ELEC_PANEL_CURRENT_PHASEA_PARAM).AsDouble()
    currentB = e.get_Parameter(BuiltInParameter.RBS_ELEC_PANEL_CURRENT_PHASEB_PARAM).AsDouble()
    currentC = e.get_Parameter(BuiltInParameter.RBS_ELEC_PANEL_CURRENT_PHASEC_PARAM).AsDouble()
    element_id = e.Id

    #Round to 2 decimals
    currentA = round(currentA,2)
    currentB = round(currentB,2)
    currentC = round(currentC,2)

    #Get max and min values
    max_valor = max(currentA, currentB, currentC)
    min_valor = min(currentA, currentB, currentC)

    # Check that the divisor is not zero
    if max_valor != 0 :
        desb = ((max_valor - min_valor)/(max_valor)) * 100
    else:
        desb = "Cannot divide by zero"

    # Append each panel's unbalance to the list
    data_list.append([tab_name, currentA, currentB, currentC, desb, element_id])



# Keep only the entries that have a numeric value at index 4
numeric_lists = [entry for entry in data_list if isinstance(entry[4], (int, float))]

#OUTPUT DATA
# Find the entry with the largest value at index 4
max_value_list = max(numeric_lists, key=lambda x: x[4])


# Sort the entries from highest to lowest by the value at index 4
sorted_lists = sorted(numeric_lists, key=lambda x: x[4], reverse=True)

#CODE ENDS HERE
#---------------------------------------------------------------
output.print_md("# Unbalance Percentage")
output.print_md("### Formula:")
print("""((Highest Current - Lowest Current) / (Highest Current)) * 100""")
print("-"*75)

output.print_md("### Most Critical Panel")
print("Panel Name: {0}".format(max_value_list[0],max_value_list[4]))
print("% Unbalance : {0}".format(max_value_list[4]))
print("Element Id : {0}".format(max_value_list[5]))
print(output.linkify(max_value_list[5]))


output.print_md("### Unbalance per panel, sorted from highest to lowest")
for entry in sorted_lists:
    print("Panel Name: {0}".format(entry[0], entry[4]))
    print("% Unbalance : {0}".format(entry[4]))
    print("Element Id : {0}".format(entry[5]))
    print(output.linkify(entry[5]))
    print("-" * 50)
