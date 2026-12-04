# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Offset"
__doc__ = """
====== How to =====
1. Click the button and select two horizontal MEP elements.
2. Finish the selection.

The elevation difference (first element minus second element) is
printed in meters and copied to the clipboard.

====== Parameters =====
Works with Conduit, Cable Tray, Duct and Pipe.
Elevation = "Middle Elevation" parameter.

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
# 2026-12-03 - Applied script template, translated to English, removed dead code.
#              Allowed elements are validated with is_supported_mep_element
#              (lib/pyrevitmep/mepcreate.py) instead of a local category list.
#              Fixed selection validation (it was inside a bare except and the
#              category check never ran for a valid selection) and the crash /
#              None result when "Middle Elevation" is missing or equals 0.
#              Units now use UnitUtils instead of the hard-coded 0.3048 factor.
#              Backup: script_backup_20261203.py

#========IMPORTS========
# Revit API
from Autodesk.Revit.DB import *

# pyRevit
from pyrevit import revit, forms, script

# BIMgenieria lib
from pyrevitmep.mepcreate import is_supported_mep_element

# .NET Imports
import clr
clr.AddReference('System')


#========VARIABLES========
doc    = revit.doc                          # type: Document
uidoc  = revit.uidoc
output = script.get_output()

ELEVATION_PARAM = "Middle Elevation"


#========MAIN FUNCTION========
with forms.WarningBar(title="Select two elements:"):
    selected = revit.pick_elements()

if not selected:
    script.exit()

if len(selected) != 2:
    forms.alert("Select exactly two elements.", exitscript=True)

if not all(is_supported_mep_element(el) for el in selected):
    forms.alert("Select only Conduit, Cable Tray, Duct or Pipe elements.", exitscript=True)

results = []
for el in selected:
    param = el.LookupParameter(ELEVATION_PARAM)
    if not param or not param.HasValue:
        forms.alert("Element {} has no '{}' value.".format(el.Id, ELEVATION_PARAM),
                    exitscript=True)
    meters = round(UnitUtils.ConvertFromInternalUnits(param.AsDouble(), UnitTypeId.Meters), 7)
    results.append((el.Category.Name, el.Id, meters))

offset = results[0][2] - results[1][2]

script.clipboard_copy(str(offset))
output.print_md("## Result copied to clipboard")
output.print_md("### Offset between elements is:")
print("{} meters".format(offset))
output.print_md("### Selected elements:")
for name, element_id, meters in results:
    print("--------------------------------------")
    print("Element: {}".format(name))
    print("Middle Elevation: {} meters".format(meters))
    print("Element Id: {}".format(element_id))
