# -*- coding: utf-8 -*-
__title__ = "Smart Align Info"
__doc__ = """
Smart Align
Provides Aligning functionality for various Revit Objects.

TESTED REVIT API: 2015 | 2016 | 2017

@gtalarico
This script is part of PyRevitPlus: Extensions for PyRevit
github.com/gtalarico | @gtalarico
"""

#IMPORTS
#---------------------------------------------------------------
import os, sys, datetime                                    #Regular imports
from Autodesk.Revit.DB import *                             #Import DB Classes
from Autodesk.Revit.UI import *                             #Import UI Classes
from Autodesk.Revit.DB.Electrical import  *                 #Import discipline modules

#pyRevit Imports
from pyrevit import forms, revit, script
output = script.get_output()


#.NET Imports
import clr
clr.AddReference('System')
from System.Collections.Generic import List

#MAIN
#---------------------------------------------------------------
#CODE START HERE

output.print_md("#Smart Align")
print( """Provides Aligning functionality for various Revit Objects.

TESTED REVIT API: 2015 | 2016 | 2017

@gtalarico
This script is part of PyRevitPlus: Extensions for PyRevit
github.com/gtalarico | @gtalarico
""")
output.print_html('<a href=https://github.com/gtalarico/pyrevitplus/tree/master">pyRevit Plus:</a>')
output.print_html('<a href=https://github.com/gtalarico">Gui Talarico </a>')






