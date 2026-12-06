# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Family\nParameters"
__doc__   = """
====== Description =====
Creates the standard electrical family parameters (Voltage, Apparent
Load, Power Factor and, on Revit 2022 or earlier, Number of Poles,
Load Classification and Load Sub-Classification Motor) and sets
default values on them.

====== How to =====
Only works in the Family Editor.
1. Open an electrical family in the Family Editor.
2. Click the button.
3. Parameters that already exist are skipped; the result of each step
   is printed in the output window.

Author: Ing. Arq. Antonio Rojas
"""

# pyRevit Extra MetaTags (optional)
__author__= "Antonio Rojas"

#IMPORTS
#---------------------------------------------------------------
import os, sys, datetime                                    #Regular imports

import pyrevit.revit.db.query
from Autodesk.Revit import DB
from Autodesk.Revit.DB import *                             #Import DB Classes
from Autodesk.Revit.UI import *                             #Import UI Classes
from Autodesk.Revit.DB.Electrical import  *                 #Import discipline modules



#pyRevit Imports
from pyrevit import forms, revit, script

#.NET Imports
import clr


clr.AddReference('System')
clr.AddReference('RevitAPI')
clr.AddReference('RevitAPIUI')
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

#FUNCTIONS
#---------------------------------------------------------------


#CLASSES
#---------------------------------------------------------------


#MAIN
#---------------------------------------------------------------
#CODE START HERE

# Check whether we are in the Family Editor
if not doc.IsFamilyDocument:
    TaskDialog.Show("Error", "This script only works in the Family Editor")
    raise SystemExit

# Transaction to create parameters
t = Transaction(doc, "Create Electrical Parameters")
t.Start()

try:

    #Check the Revit version
    version = int(doc.Application.VersionNumber)

    if version <= 2022:
        # Define the parameters to create
        parameters_to_create = [
            {
                "name": "Number of Poles",
                "type": ParameterType.NumberOfPoles,
                "group": BuiltInParameterGroup.PG_ELECTRICAL
            },
            {
                "name": "Load Classification",
                "type": ParameterType.LoadClassification,
                "group": BuiltInParameterGroup.PG_ELECTRICAL
            },
            {
                "name": "Voltage",
                "type": ParameterType.ElectricalPotential,
                "group": BuiltInParameterGroup.PG_ELECTRICAL
            },
            {
                "name": "Apparent Load",
                "type": ParameterType.ElectricalApparentPower,
                "group": BuiltInParameterGroup.PG_ELECTRICAL
            },
            {
                "name": "Power Factor",
                "type": ParameterType.Number,
                "group": BuiltInParameterGroup.PG_ELECTRICAL
            },
            {
                "name": "Load Sub-Classification Motor",
                "type": ParameterType.YesNo,
                "group": BuiltInParameterGroup.PG_ELECTRICAL
            }
        ]

#FOR NOW I CANNOT FIND A WAY TO CREATE THE LOAD CLASSIFICATION PARAMETER, NOR THE LOAD SUB-CLASSIFICATION MOTOR PARAMETER
#THE REVIT API DOES NOT SPECIFY A SPECTYPEID FOR THOSE PARAMETER TYPES
    elif version >= 2022:
        # Define the parameters to create
        parameters_to_create = [
            # {
            #     "name": "Number of Poles",
            #     "type": SpecTypeId.Integer,
            #     "group": GroupTypeId.Electrical
            # },
            # {
            #     "name": "Load Classification",
            #     "type": ForgeType.GetTypeId("autodesk.spec.aec:number-2.0.0"),
            #     "group": GroupTypeId.Electrical
            # },
            {
                "name": "Voltage",
                "type": SpecTypeId.ElectricalPotential,
                "group": GroupTypeId.Electrical
            },
            {
                "name": "Apparent Load",
                "type": SpecTypeId.ApparentPower,
                "group": GroupTypeId.Electrical
            },
            {
                "name": "Power Factor",
                "type": SpecTypeId.Number,
                "group": GroupTypeId.Electrical
            },
            # {
            #     "name": "Load Sub-Classification Motor",
            #     "type": SpecTypeId.Boolean,
            #     "group": GroupTypeId.Electrical
            # }
        ]



    # Get the family parameter manager
    family_manager = doc.FamilyManager

    # Create each parameter
    for param in parameters_to_create:
        try:
            # Check whether the parameter already exists
            existing_param = family_manager.get_Parameter(param["name"])

            if existing_param is None:
                # Create the parameter if it does not exist
                family_manager.AddParameter(
                    param["name"],
                    param["group"],
                    param["type"],
                    False  # False for type parameters
                )
                print("Parameter created: " + param["name"])

            else:
                print("The parameter already exists: " + param["name"])

        except Exception as param_error:
            print("Error creating parameter {0}: {1}".format(param["name"],str(param_error)))


    t.Commit()
    print("Parameters created successfully")

except Exception as e:
    t.RollBack()
    print(("Error creating the parameters: " + str(e)))



# Transaction to set values
t = Transaction(doc, "Set Parameter Values")
t.Start()

try:
    family_manager = doc.FamilyManager

    # Get all available Load Classifications
    load_classifications = FilteredElementCollector(doc) \
        .OfClass(DB.Electrical.ElectricalLoadClassification) \
        .ToElements()

    # Check whether classifications are available
    if load_classifications:
        # Take the first load classification and get its Element ID
        first_load_classification = load_classifications[0]
        load_class_element_id = first_load_classification.Id

    #CONVERT VOLTAGE TO INTERNAL UNITS
    value_voltage = 127
    units = UnitTypeId.Volts
    value_voltage_internal = UnitUtils.ConvertToInternalUnits(value_voltage, units)

    # CONVERT APPARENT POWER TO INTERNAL UNITS
    value_app_load = 180
    units = UnitTypeId.Watts
    value_app_load_internal = UnitUtils.ConvertToInternalUnits(value_app_load, units)


    # Define the values to set
    parameter_values = {
        "Number of Poles": 3,
        "Load Classification": load_class_element_id,
        "Voltage": value_voltage_internal,
        "Apparent Load": value_app_load,
        "Power Factor": 0.9,
        "Load Sub-Classification Motor": False
    }

    # Set the values
    for param_name, value in parameter_values.iteritems():
        try:
            param = family_manager.get_Parameter(param_name)
            if param:
                family_manager.Set(param, value)
                # print ("Value set for {0}: {1}".format(param_name, value))
            else:
                print ("Parameter not found: {0}".format(param_name))
        except Exception as set_error:
            print ("Error setting value for {0}: {1}".format(param_name,str(set_error)))

    t.Commit()
    print ("Values set successfully")

except Exception as e:
    t.RollBack()
    print ("Error setting the values: " + str(e))

#CODE ENDS HERE
#---------------------------------------------------------------