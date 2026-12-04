# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Select Scope Boxes"
__doc__ = """ 
====== How to =====
1. Run the command
2. Select the scope boxes from the list
3. Click Select

====== Parameters =====
- Scope Box Name
- Creator

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
from pyrevit import revit, forms, script
from Autodesk.Revit.DB import FilteredElementCollector, BuiltInCategory, WorksharingUtils
from System.Collections.Generic import List
from Autodesk.Revit.DB import ElementId

#========UTILITY FUNCTIONS========
def get_creator(scope_box):
    if not revit.doc.IsWorkshared:
        return "N/A - Not Workshared"

    try:
        ws_info = WorksharingUtils.GetWorksharingTooltipInfo(revit.doc, scope_box.Id)
        if ws_info.Creator:
            return ws_info.Creator
    except Exception:
        pass

    return "Unknown"

#========MAIN FUNCTION========
def main():
    doc = revit.doc
    uidoc = revit.uidoc

    scope_boxes = list(
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_VolumeOfInterest)
        .WhereElementIsNotElementType()
        .ToElements()
    )

    if not scope_boxes:
        forms.alert("No scope boxes were found in this document.", exitscript=True)

    options = {}
    for scope_box in scope_boxes:
        try:
            name = scope_box.Name
        except Exception:
            name = "<Unnamed Scope Box>"

        creator = get_creator(scope_box)
        label = "{} | {} | ID: {}".format(name, creator, scope_box.Id.IntegerValue)
        options[label] = scope_box

    selected_labels = forms.SelectFromList.show(
        sorted(options.keys()),
        title="Select Scope Boxes",
        button_name="Select",
        multiselect=True,
        width=700
    )

    if not selected_labels:
        script.exit()

    element_ids = List[ElementId]()

    for label in selected_labels:
        element_ids.Add(options[label].Id)

    uidoc.Selection.SetElementIds(element_ids)




if __name__ == "__main__":
    main()