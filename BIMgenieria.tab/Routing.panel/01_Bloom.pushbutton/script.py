# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Bloom"
__doc__   = """
====== Description =====
Creates a piece of linear MEP element from each open connector
of the selected fitting. 
Works with pipes, conduits, ducts and cable trays.
====== How to =====
1- Run the tool.
2- Select desired fitting.
3- Choose Default (first available type) or pick a reference element to copy its type.

Author: Ing. Arq. Antonio Rojas
"""
__author__ = "Antonio Rojas"

# =========================================================
# IMPORTS
# =========================================================
from pyrevit import forms, revit, output, script
from rpw import db
from Autodesk.Revit import DB, UI
import sys

# =========================================================
# GLOBAL VARIABLES
# =========================================================
doc = revit.doc
uidoc = revit.uidoc

# =========================================================
# CLASSES
# =========================================================
# Selection filter that only accepts fittings
class FittingsSelectionFilter(UI.Selection.ISelectionFilter):
    def AllowElement(self, element):
        if not element.Category:
            return False
        bic = element.Category.BuiltInCategory
        if bic in [
            DB.BuiltInCategory.OST_PipeFitting,
            DB.BuiltInCategory.OST_DuctFitting,
            DB.BuiltInCategory.OST_ConduitFitting,
            DB.BuiltInCategory.OST_CableTrayFitting
        ]:
            return True
        return False

    def AllowReference(self, reference, point):
        return False

# Selection filter that only accepts MEP elements
class MEPElementsSelectionFilter(UI.Selection.ISelectionFilter):
    def AllowElement(self, element):
        if not element.Category:
            return False
        bic = element.Category.BuiltInCategory
        if bic in [
            DB.BuiltInCategory.OST_PipeCurves,
            DB.BuiltInCategory.OST_DuctCurves,
            DB.BuiltInCategory.OST_Conduit,
            DB.BuiltInCategory.OST_CableTray
        ]:
            return True
        return False

    def AllowReference(self, reference, position):
        return False    

# =========================================================
# ALLOWED CATEGORIES
# =========================================================
fitting_categories = {
    "OST_PipeFitting": DB.BuiltInCategory.OST_PipeFitting,
    "OST_DuctFitting": DB.BuiltInCategory.OST_DuctFitting,
    "OST_ConduitFitting": DB.BuiltInCategory.OST_ConduitFitting,
    "OST_CableTrayFitting": DB.BuiltInCategory.OST_CableTrayFitting
}

mep_categories = {
    "OST_PipeCurves": DB.BuiltInCategory.OST_PipeCurves,
    "OST_DuctCurves": DB.BuiltInCategory.OST_DuctCurves,
    "OST_Conduit": DB.BuiltInCategory.OST_Conduit,
    "OST_CableTray": DB.BuiltInCategory.OST_CableTray
}

mep_categories_fitting_selected = {
    "OST_PipeFitting": DB.BuiltInCategory.OST_PipeCurves,
    "OST_DuctFitting": DB.BuiltInCategory.OST_DuctCurves,
    "OST_ConduitFitting": DB.BuiltInCategory.OST_Conduit,
    "OST_CableTrayFitting": DB.BuiltInCategory.OST_CableTray
}
 

# =========================================================
# MAIN
# =========================================================
# Ask user to pick a conduit fitting
try:
    with forms.WarningBar(title='Select Pipe, Duct, Conduit or Cable Tray fitting.'):
        sel = uidoc.Selection
        fitting_filter = FittingsSelectionFilter()
        picked_ref =   uidoc.Selection.PickObject(
                            UI.Selection.ObjectType.Element,
                            fitting_filter,
                            "Select Pipe, Duct, Conduit or Cable Tray fitting."
                            )
except:
    sys.exit()  # User cancelled
    
fitting = doc.GetElement(picked_ref.ElementId)  
level_id = fitting.LevelId

# Get connectors from fitting
MEPCmgr = fitting.MEPModel
all_connectors = MEPCmgr.ConnectorManager.Connectors
disconnected_con = [conn for conn in all_connectors if not conn.IsConnected]
selected_option = None

while selected_option == None:
    selected_option = forms.CommandSwitchWindow.show(
        ['Default', 'Pick Element',"Cancel"],
        message='Use default or select reference object?'
    )

if selected_option == "Cancel":
    script.exit()

# --- Default option ---
if selected_option == "Default":
    fitting_cat = str(fitting.Category.BuiltInCategory)

    collector = (
        DB.FilteredElementCollector(doc)
        .OfCategory(mep_categories_fitting_selected[fitting_cat])
        .WhereElementIsElementType()
    )

    mep_elem_type = collector.FirstElement()

    if mep_elem_type is None:
        forms.alert(
            "No element types are available in the project.",
            exitscript=True
        )

# --- Pick Element option ---
elif selected_option == "Pick Element":
    try:
        with forms.WarningBar(
            title='Select reference Pipe, Duct, Conduit or Cable Tray'
        ):
            mep_filter = MEPElementsSelectionFilter()
            mep_ref = uidoc.Selection.PickObject(
                UI.Selection.ObjectType.Element,
                mep_filter,
                "Select reference Pipe, Duct, Conduit or Cable Tray"
            )

    except:
        forms.alert("Selection cancelled.", exitscript=True)

    if not mep_ref:
        forms.alert(
            "Could not access the selected element.",
            exitscript=True
        )

    # Get type of the selected element
    mep_pipe = doc.GetElement(mep_ref.ElementId)
    mep_elem_type = doc.GetElement(mep_pipe.GetTypeId())



created = []
# Transaction handling with rpw
with db.Transaction("Create and Connect Conduits"):
    for conn in disconnected_con:
        # --- Connector shape ---
        if conn.Shape == DB.ConnectorProfileType.Round:
            diameter = conn.Radius * 2
            length = diameter * 20
            origin = conn.Origin
            direction = conn.CoordinateSystem.BasisZ
            endpoint = origin + direction.Multiply(length)

        elif conn.Shape == DB.ConnectorProfileType.Rectangular:
            width = conn.Width
            height = conn.Height
            length = max(width, height) * 20
            origin = conn.Origin
            direction = conn.CoordinateSystem.BasisZ
            endpoint = origin + direction.Multiply(length)

        else:
            continue

        # --- Detect fitting category ---
        fitting_category = fitting.Category.BuiltInCategory 
        
        element = None

        if fitting_category == DB.BuiltInCategory.OST_ConduitFitting:
            element = DB.Electrical.Conduit.Create(
                doc, mep_elem_type.Id, origin, endpoint, level_id
            )

        elif fitting_category == DB.BuiltInCategory.OST_PipeFitting:
            element = DB.Plumbing.Pipe.Create(
                doc, mep_elem_type.Id, level_id, conn, endpoint
            )

        elif fitting_category == DB.BuiltInCategory.OST_DuctFitting:
            element = DB.Mechanical.Duct.Create(
                doc, mep_elem_type.Id, level_id, conn, endpoint
            )

        elif fitting_category == DB.BuiltInCategory.OST_CableTrayFitting:
            element = DB.Electrical.CableTray.Create(
                doc, mep_elem_type.Id, origin, endpoint, level_id
            )

        

        if not element:
            continue


        # --- Find nearest connector of the new element ---
        new_connectors = element.ConnectorManager.Connectors
        nearest = None
        min_dist = None
        for c in new_connectors:
            dist = c.Origin.DistanceTo(origin)
            if min_dist is None or dist < min_dist:
                min_dist = dist
                nearest = c

        # --- Adjust parameters by category ---
        if fitting_category == DB.BuiltInCategory.OST_ConduitFitting:
            diam_param = element.get_Parameter(DB.BuiltInParameter.RBS_CONDUIT_DIAMETER_PARAM)
            if diam_param and not diam_param.IsReadOnly:
                diam_param.Set(diameter)

        elif fitting_category == DB.BuiltInCategory.OST_PipeFitting:
            diam_param = element.get_Parameter(DB.BuiltInParameter.RBS_PIPE_DIAMETER_PARAM)
            if diam_param and not diam_param.IsReadOnly:
                diam_param.Set(diameter)

        elif fitting_category == DB.BuiltInCategory.OST_DuctFitting and conn.Shape == DB.ConnectorProfileType.Rectangular:
            w_param = element.get_Parameter(DB.BuiltInParameter.RBS_CURVE_WIDTH_PARAM)
            h_param = element.get_Parameter(DB.BuiltInParameter.RBS_CURVE_HEIGHT_PARAM)
            if w_param and not w_param.IsReadOnly:
                w_param.Set(width)
            if h_param and not h_param.IsReadOnly:
                h_param.Set(height)

        elif fitting_category == DB.BuiltInCategory.OST_CableTrayFitting and conn.Shape == DB.ConnectorProfileType.Rectangular:
            w_param = element.get_Parameter(DB.BuiltInParameter.RBS_CABLETRAY_WIDTH_PARAM)
            h_param = element.get_Parameter(DB.BuiltInParameter.RBS_CABLETRAY_HEIGHT_PARAM)
            if w_param and not w_param.IsReadOnly:
                w_param.Set(width)
            if h_param and not h_param.IsReadOnly:
                h_param.Set(height)

