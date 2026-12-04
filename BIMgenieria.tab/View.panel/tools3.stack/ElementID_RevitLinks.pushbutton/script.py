# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "IDs of Selection\nLinks"
__doc__ = """ 
====== How to =====
Select elements from links and display their IDs grouped by each link
====== Parameters =====
Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
from pyrevit import script, forms
from pyrevit.revit import uidoc, doc
from Autodesk.Revit.UI.Selection import ObjectType
#========UTILITY FUNCTIONS========

#========MAIN FUNCTION========

# Show warning while the user is selecting
with forms.WarningBar(title='Select linked elements and then press Finish'):
    try:
        refs = uidoc.Selection.PickObjects(ObjectType.LinkedElement,
                                           "Select linked elements")
    except:
        script.exit()

# Dictionary to group IDs by link
grouped = {}

# Process each selected reference
for ref in refs:
    # ref.ElementId is the RevitLinkInstance
    link_inst = doc.GetElement(ref.ElementId)
    # get the link document
    link_doc = link_inst.GetLinkDocument()
    # link name (title of the linked document)
    link_name = link_doc.Title
    
    # ID of the element inside the link
    eid = ref.LinkedElementId.IntegerValue
    
    # add to group
    if link_name in grouped:
        grouped[link_name].append(str(eid))
    else:
        grouped[link_name] = [str(eid)]

# Print grouped results
for link_name, ids in grouped.items():
    print link_name
    print ", ".join(ids)
    print  # blank line