# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Shared Params Info to CSV"
__doc__ = """
====== Description =====
Lists all shared parameter names, worksharing info, and GUID,
and exports them to a CSV file on the Desktop.

====== How to =====
Click the button. The CSV file (shared_params_info_with_guid.csv) is saved on the Desktop and the folder opens automatically.
Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
from pyrevit import revit, script, forms
from Autodesk.Revit.DB import FilteredElementCollector, SharedParameterElement, WorksharingUtils
import System
import os

#========MAIN========

doc = revit.doc

# CSV headers (list of lists)
data = [
    ["ElementId", "UniqueId", "GuidValue", "ParameterName", "Creator", "LastChangedBy"]
]

collector = FilteredElementCollector(doc).OfClass(SharedParameterElement)

for param_elem in collector:
    param_name = param_elem.GetDefinition().Name

    # Ids
    eid = param_elem.Id.IntegerValue                 # int
    unique_id = param_elem.UniqueId                  # string
    guid_value = param_elem.GuidValue                # System.Guid

    # convert GUID to a readable string
    guid_str = str(guid_value) if guid_value else "N/A"

    # Worksharing info
    wti = WorksharingUtils.GetWorksharingTooltipInfo(doc, param_elem.Id)
    creator = wti.Creator if wti else "N/A"
    last_changed = wti.LastChangedBy if wti else "N/A"

    # CSV row
    data.append([
        eid,
        unique_id,
        guid_str,
        param_name,
        creator,
        last_changed
    ])

#=== DESKTOP PATH ===#
desktop_dir = System.Environment.GetFolderPath(System.Environment.SpecialFolder.Desktop)
csv_filename = "shared_params_info_with_guid.csv"
filepath = os.path.join(desktop_dir, csv_filename)

#=== EXPORT WITH ERROR HANDLING ===#
try:
    script.dump_csv(data, filepath)
    forms.alert("✅CSV exported successfully to:\n\n{}".format(filepath),warn_icon=False)
    # Open the folder in Explorer
    os.startfile(desktop_dir)
except Exception as e:
    forms.alert("Error exporting CSV:\n{}".format(str(e)))
