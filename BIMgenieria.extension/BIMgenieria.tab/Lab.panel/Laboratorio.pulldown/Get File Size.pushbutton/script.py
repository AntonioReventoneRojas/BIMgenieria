# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "View Discipline"
__doc__ = """ 
====== How to =====
Selecciona la disciplina de la vista activa.
====== Parameters =====
Author: Ing. Arq. Antonio Rojas
"""


#========IMPORTS========
from Autodesk.Revit.DB import *

#pyRevit
from pyrevit import forms, script, revit

#.NET Imports
import clr
clr.AddReference('System')
from System.Collections.Generic import List         # (Often Required For RevitAPI)

#========VARIABLES========
doc    = __revit__.ActiveUIDocument.Document #type:Document
uidoc  = __revit__.ActiveUIDocument
app    = __revit__.Application
output = script.get_output()

view = doc.ActiveView

options = [
    "Architecture",
    "Structural",
    "Mechanical",
    "Electrical",
    "Plumbing",
    "Coordination",
    "Cancelar"
]

#========UTILITY FUNCTIONS========


#========MAIN FUNCTION========

selected = None

while selected is None:

    selected = forms.CommandSwitchWindow.show(
        options,
        message="Selecciona la disciplina de la vista"
    )


if selected == "Cancelar":
    script.exit()


if selected == "Architecture":
    discipline = ViewDiscipline.Architectural

elif selected == "Structural":
    discipline = ViewDiscipline.Structural

elif selected == "Mechanical":
    discipline = ViewDiscipline.Mechanical

elif selected == "Electrical":
    discipline = ViewDiscipline.Electrical

elif selected == "Plumbing":
    discipline = ViewDiscipline.Plumbing

elif selected == "Coordination":
    discipline = ViewDiscipline.Coordination


with revit.Transaction("Change View Discipline"):
    view.Discipline = discipline