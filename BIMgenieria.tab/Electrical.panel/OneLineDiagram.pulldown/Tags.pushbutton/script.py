# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Assign Circuit TAGs"
__doc__   = """
====== Description =====
Assigns a unique TAG to Electrical Circuits by writing it into the
"E_Circuit TAG" parameter. Circuits that already have a TAG are kept
unchanged.

TAG format:
Panel-12345

Example:
MAIN PANEL-15478

The 5-digit number is random and checked against ALL existing TAGs
in the model, so duplicates are never created.

====== How to =====
1. Click the button.
2. Choose where to assign the TAGs:
   - Preselection: only the Electrical Circuits selected beforehand
     (select them before running the command).
   - Whole project: all Electrical Circuits in the model.
3. A report shows the TAGs assigned, circuits skipped and any issues.

====== Parameters =====
Panel               : Text
E_Circuit TAG       : Text

====== Categories =====
OST_ElectricalCircuit

Author: Ing. Arq. Antonio Rojas
"""


#========IMPORTS========
from Autodesk.Revit.DB import *

#pyRevit
from pyrevit import forms, script, revit

#.NET Imports
import clr
clr.AddReference('System')
from System.Collections.Generic import List

import random


#========VARIABLES========
doc    = __revit__.ActiveUIDocument.Document
uidoc  = __revit__.ActiveUIDocument
app    = __revit__.Application
output = script.get_output()


#========UTILITY FUNCTIONS========


#========MAIN FUNCTION========


#==============================================================================
# 1. COMMAND SWITCH
#==============================================================================
opcion = forms.CommandSwitchWindow.show(
    [
        "Preselection",
        "Whole project"
    ],
    message="Where do you want to assign the circuit TAGs?"
)

if not opcion:
    script.exit()


#==============================================================================
# 2. GET THE CIRCUITS TO PROCESS
#==============================================================================

if opcion == "Preselection":

    selection_ids = uidoc.Selection.GetElementIds()

    if not selection_ids:
        forms.alert(
            "There is no preselection.\n\n"
            "Select one or more Electrical Circuits "
            "and run the command again.",
            title="Assign Circuit TAGs"
        )
        script.exit()

    circuitos = []

    for element_id in selection_ids:

        element = doc.GetElement(element_id)

        if element is None:
            continue

        # Check that it is an Electrical Circuit
        if element.Category is not None:

            if element.Category.Id == ElementId(
                    BuiltInCategory.OST_ElectricalCircuit):

                circuitos.append(element)

    if not circuitos:
        forms.alert(
            "The preselection does not contain Electrical Circuits.",
            title="Assign Circuit TAGs"
        )
        script.exit()


else:

    circuitos = (
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_ElectricalCircuit)
        .WhereElementIsNotElementType()
        .ToElements()
    )

    if not circuitos:
        forms.alert(
            "No Electrical Circuits were found in the project.",
            title="Assign Circuit TAGs"
        )
        script.exit()


#==============================================================================
# 3. GET ALL EXISTING TAGS IN THE MODEL
#
# IMPORTANT:
# The search covers the WHOLE project, regardless of whether we are
# working with a preselection or with the whole project.
#==============================================================================

todos_los_circuitos = (
    FilteredElementCollector(doc)
    .OfCategory(BuiltInCategory.OST_ElectricalCircuit)
    .WhereElementIsNotElementType()
    .ToElements()
)

tags_existentes = set()

for circuito in todos_los_circuitos:

    param_tag = circuito.LookupParameter("E_Circuit TAG")

    if param_tag is None:
        continue

    if param_tag.StorageType != StorageType.String:
        continue

    tag = param_tag.AsString()

    if tag:
        tag = tag.strip()

        if tag:
            tags_existentes.add(tag)


#==============================================================================
# 4. PROCESS CIRCUITS
#==============================================================================

asignados = 0
ya_tenian_tag = 0
sin_panel = 0
sin_parametro = 0
errores = []


with revit.Transaction("Assign Circuit TAGs"):

    for circuito in circuitos:

        #----------------------------------------------------------------------
        # TAG parameter
        #----------------------------------------------------------------------
        param_tag = circuito.LookupParameter("E_Circuit TAG")

        if param_tag is None:
            sin_parametro += 1
            continue

        if param_tag.StorageType != StorageType.String:

            errores.append(
                "Circuit {}: E_Circuit TAG is not a String parameter."
                .format(circuito.Id)
            )

            continue


        #----------------------------------------------------------------------
        # If it already has a TAG, keep it
        #----------------------------------------------------------------------
        tag_actual = param_tag.AsString()

        if tag_actual and tag_actual.strip():

            ya_tenian_tag += 1
            continue


        #----------------------------------------------------------------------
        # Panel parameter
        #----------------------------------------------------------------------
        param_panel = circuito.LookupParameter("Panel")

        if param_panel is None:

            sin_panel += 1

            errores.append(
                "Circuit {}: the Panel parameter does not exist."
                .format(circuito.Id)
            )

            continue


        panel = param_panel.AsString()

        if not panel:
            sin_panel += 1

            errores.append(
                "Circuit {}: Panel is empty."
                .format(circuito.Id)
            )

            continue

        panel = panel.strip()

        if not panel:
            sin_panel += 1

            errores.append(
                "Circuit {}: Panel is empty."
                .format(circuito.Id)
            )

            continue


        #----------------------------------------------------------------------
        # Generate a 5-digit number
        #----------------------------------------------------------------------
        numero = random.randint(10000, 99999)

        nuevo_tag = "{}-{}".format(panel, numero)


        #----------------------------------------------------------------------
        # Check against ALL TAGs in the model
        #
        # If it already exists, generate another number until a free one is found.
        #----------------------------------------------------------------------
        while nuevo_tag in tags_existentes:

            numero = random.randint(10000, 99999)

            nuevo_tag = "{}-{}".format(panel, numero)


        #----------------------------------------------------------------------
        # Write TAG
        #----------------------------------------------------------------------
        try:

            param_tag.Set(nuevo_tag)

            # Register the new TAG immediately
            # to avoid duplicates during this same run.
            tags_existentes.add(nuevo_tag)

            asignados += 1

        except Exception as e:

            errores.append(
                "Circuit {}: {}"
                .format(circuito.Id, str(e))
            )


#==============================================================================
# 5. REPORT
#==============================================================================

output.print_md("# Assign Circuit TAGs")
output.print_md("")

output.print_md(
    "**Mode:** {}".format(opcion)
)

output.print_md(
    "**Circuits processed:** {}".format(len(circuitos))
)

output.print_md(
    "**New TAGs assigned:** {}".format(asignados)
)

output.print_md(
    "**Circuits that already had a TAG:** {}".format(ya_tenian_tag)
)

output.print_md(
    "**Circuits without Panel:** {}".format(sin_panel)
)

output.print_md(
    "**Without E_Circuit TAG parameter:** {}".format(sin_parametro)
)

if errores:

    output.print_md("")
    output.print_md("## Issues")

    for error in errores:
        output.print_md("- {}".format(error))

else:

    output.print_md("")
    output.print_md("### ✓ Process completed successfully")
