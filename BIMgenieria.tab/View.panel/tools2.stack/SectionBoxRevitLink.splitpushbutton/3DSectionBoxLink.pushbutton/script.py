# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Section Box\nLink"
__doc__   = """
====== Description =====
Creates a section box around the selected elements of a linked model.
The section box is applied to the active 3D view, or to the 3D view
stored with the Config Section Box Link tool when the active view is not 3D.

====== How to =====
1- Run Config Section Box Link once to choose the target 3D view.
2- Run the tool.
3- Select the linked elements and press Finish.
4- The target 3D view is activated with the section box applied.

Author: Ing. Arq. Antonio Rojas
"""
__author__ = "Antonio Rojas"

import pyrevit
import os
import json
from pyrevit import script, revit, DB, UI
from pyrevit import forms

from Autodesk.Revit.DB import *
from Autodesk.Revit.UI import *
from System.Collections.Generic import List

doc = revit.doc
uidoc = __revit__.ActiveUIDocument
username = __revit__.Application.Username
BIC = DB.BuiltInCategory

# Configuration file identifier
CONFIG_FILE_ID = 'selected_3d_linked_file_view_config'

# Cache to store found views and avoid repeated searches
_view_cache = {}

def load_view_configuration():
    """
    Loads the configuration of the previously selected 3D view.
    
    Returns:
        dict or None: Configuration data or None if it does not exist
    """
    try:
        # Get the data file using the same method as the configuration script
        data_file = script.get_instance_data_file(CONFIG_FILE_ID, add_cmd_name=False)
        
        if os.path.exists(data_file):
            with open(data_file, 'r') as f:
                config_data = json.load(f)
            
            # Validate that the configuration has the required data
            if 'selected_view_id' in config_data:
                # print("Configuration loaded - View: {}".format(
                #     config_data.get('selected_view_name', 'Unknown')))
                return config_data
            else:
                # print("Invalid configuration - missing view ID")
                return None
        else:
            print("Configuration file not found")
            return None
            
    except Exception as ex:
        print("Error loading configuration: {}".format(str(ex)))
        return None


def get_configured_3d_view():
    """
    Gets the configured 3D view from the configuration file.
    
    Returns:
        View3D: Configured 3D view or None if not found
    """
    try:
        # Load configuration
        config_data = load_view_configuration()
        
        if not config_data:
            return None
        
        # Get the configured view ID
        view_id = config_data.get('selected_view_id')
        if not view_id:
            print("Error: View ID not found in configuration")
            return None
        
        # Look up the view by ID
        element_id = ElementId(view_id)
        view_element = revit.doc.GetElement(element_id)
        
        if view_element and isinstance(view_element, View3D):
            # print("Configured 3D view found: {}".format(view_element.Name))
            return view_element
        else:
            print("Error: The configured view does not exist or is not valid")
            return None
            
    except Exception as ex:
        print("Error getting configured 3D view: {}".format(str(ex)))
        return None


#DEFINITIONS
tolist = lambda x : x if hasattr(x, '__iter__') else [x]

def f_bb_min(boundingboxes):
	min_x = min([bb.Min.X for bb in boundingboxes])
	min_y = min([bb.Min.Y for bb in boundingboxes])
	min_z = min([bb.Min.Z for bb in boundingboxes])
	return DB.XYZ(min_x, min_y, min_z)

def f_bb_max(boundingboxes):
	max_x = max([bb.Max.X for bb in boundingboxes])
	max_y = max([bb.Max.Y for bb in boundingboxes])
	max_z = max([bb.Max.Z for bb in boundingboxes])
	return DB.XYZ(max_x, max_y, max_z)

def get_3d_views():
	"""Get all 3D views in the document"""
	views_3D = DB.FilteredElementCollector(doc).OfClass(DB.View3D).ToElements()
	return [v for v in views_3D if not v.IsTemplate]

def get_current_view():
	"""Get the current active view"""
	return doc.ActiveView

#INPUTS
offset = 0.02 #scale percentage

# Check if current view is 3D
current_view = get_current_view()
target_view = None

if isinstance(current_view, DB.View3D) and not current_view.IsTemplate:
	# Current view is a 3D view, use it
	target_view = current_view
else:
	# Current view is not 3D, ask user to select one
	#INSTEAD OF USING A SELECTION WE NEED TO WORK WITH THE PREVIOUSLY CONFIGURED VIEW
	target_view = get_configured_3d_view()
	
	# if not available_3d_views:
	# 	forms.alert("No 3D views found in the project. Please create a 3D view first.", exitscript=True)
	
	# # Create list of view names for selection
	# view_names = [v.Name for v in available_3d_views]
	
	# selected_view_name = forms.SelectFromList.show(
	# 	view_names, 
	# 	button_name='Select 3D View',
	# 	title='Select 3D View for Section Box'
	# )
	
	# if not available_3d_views:
	# 	script.exit()
	
	# # Find the selected view object
	# target_view = next((v for v in available_3d_views if v.Name == selected_view_name), None)
	
	if not target_view:
		forms.alert("Selected view not found.", exitscript=True)

##Select linked elements
with forms.WarningBar(title='Select linked elements and then press Finish'):
	try:
		elem_refs = tolist(uidoc.Selection.PickObjects(UI.Selection.ObjectType.LinkedElement, "Select linked elements"))
	except:
		script.exit()

#CODE
bboxes = []
for er in elem_refs:
	link_inst = doc.GetElement(er.ElementId)
	link_inst_transform = link_inst.GetTotalTransform()
	link_doc = link_inst.GetLinkDocument()
	link_elem = link_doc.GetElement(er.LinkedElementId)
	link_elem_geom = link_elem.get_Geometry(DB.Options()).GetTransformed(link_inst_transform)
	bb = link_elem_geom.GetBoundingBox()
	bboxes.append(bb)

##Find BoundingBox for selected linked elements
bbox_min = f_bb_min(bboxes)
bbox_max = f_bb_max(bboxes)
new_outline = DB.Outline(bbox_min,bbox_max)
new_outline.Scale(1+offset)
no_min = new_outline.MinimumPoint
no_max = new_outline.MaximumPoint

new_bbox = DB.BoundingBoxXYZ()
new_bbox.Min = no_min
new_bbox.Max = no_max

new_outline.Dispose()

##Apply SectionBox to the target view
with revit.Transaction('SectionBox_RevitLink'):
	target_view.SetSectionBox(new_bbox)

#Switch to target 3D view and zoom to fit
uidoc.RefreshActiveView()
uidoc.RequestViewChange(target_view)

for uiv in uidoc.GetOpenUIViews():
	if uiv.ViewId == target_view.Id:
		uiv.ZoomToFit()
		break

# print("Section box applied to view: {}".format(target_view.Name))