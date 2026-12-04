# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = ""
__doc__ = """
====== How to =====

====== Parameters =====

Author: Ing. Arq. Antonio Rojas
"""
#========DEVELOPMENT NOTES========
# 1. Maintain compatibility with IronPython 2.7.
# 2. Keep the script logic primarily in MAIN FUNCTION.
# 3. Avoid unnecessary functions. Use functions for repetitive or reusable logic.
# 4. Avoid creating classes unless strictly necessary.
# 5. Keep the code simple, readable, and easy to modify.
# 6. Prioritize the pyRevit wrapper for transactions, selection, and common operations.
# 7. Use Revit Python Wrapper (RPW) to simplify collectors, parameters, and element handling.
# 8. Use the native Revit API when greater control, flexibility, or advanced operations are required.
# 9. Use pyRevit forms for user interfaces.
# 10. Use pyRevit script and output to display results.
# 11. Avoid importing revit from RPW to prevent conflicts with the pyRevit revit module.
# 12. Avoid unnecessary wrappers when the native Revit API provides an equally simple solution.
# 13. Consult Revit API, pyRevit, and RPW documentation to verify methods, properties, and compatibility.

#========CHANGELOG========

#========IMPORTS========
# Revit API
from Autodesk.Revit.DB import *

# pyRevit
from pyrevit import revit, forms, script

# Revit Python Wrapper (RPW)
from rpw import db, ui

# .NET Imports
import clr
clr.AddReference('System')
from System.Collections.Generic import List


#========VARIABLES========
doc    = revit.doc                          # type: Document
uidoc  = revit.uidoc
app    = __revit__.Application
output = script.get_output()


#========UTILITY FUNCTIONS========




#========MAIN FUNCTION========