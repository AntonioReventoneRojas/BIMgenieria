# -*- coding: utf-8 -*-
__title__= "Parameter\nInspector" #Name of the button displayed in Revit UI
__doc__= """ 
A pyRevit script to inspect parameters of selected elements, organized by category.
""" #Description of the button displayed in Revit UI

# pyRevit Extra MetaTags (optional)
__author__= "Antonio Rojas"


# -*- coding: utf-8 -*-
"""
Element Parameter Inspector
A pyRevit script to inspect element parameters with formatted output
"""

from pyrevit import revit, script, forms, EXEC_PARAMS
from collections import defaultdict
import sys
import datetime

# Initialize output
output = script.get_output()

def get_parameter_value(element, param):
    """Get parameter value as string, handling different parameter types"""
    try:
        if param.HasValue:
            storage_type = param.StorageType
            if storage_type == DB.StorageType.String:
                return param.AsString() or ""
            elif storage_type == DB.StorageType.Integer:
                return str(param.AsInteger())
            elif storage_type == DB.StorageType.Double:
                return str(param.AsDouble())
            elif storage_type == DB.StorageType.ElementId:
                elem_id = param.AsElementId()
                if elem_id and elem_id != DB.ElementId.InvalidElementId:
                    return str(elem_id.IntegerValue)
                return ""
        return ""
    except:
        return ""

def get_element_parameters(element):
    """Extract all parameters from an element"""
    instance_params = {}
    type_params = {}
    
    # Get instance parameters
    for param in element.Parameters:
        param_name = param.Definition.Name
        param_value = get_parameter_value(element, param)
        instance_params[param_name] = param_value
    
    # Get type parameters if element has a type
    try:
        element_type = revit.doc.GetElement(element.GetTypeId())
        if element_type:
            for param in element_type.Parameters:
                param_name = param.Definition.Name
                param_value = get_parameter_value(element_type, param)
                type_params[param_name] = param_value
    except:
        pass
    
    return instance_params, type_params

def get_family_name(element):
    """Get the family name of an element"""
    try:
        element_type = revit.doc.GetElement(element.GetTypeId())
        if element_type and hasattr(element_type, 'FamilyName'):
            return element_type.FamilyName
        elif hasattr(element, 'Name'):
            return element.Name
        return "N/A"
    except:
        return "N/A"

def get_type_name(element):
    """Get the type name of an element"""
    try:
        element_type = revit.doc.GetElement(element.GetTypeId())
        if element_type and hasattr(element_type, 'Name'):
            return element_type.Name
        elif hasattr(element, 'Name'):
            return element.Name
        return "N/A"
    except:
        return "N/A"

def get_category_name(element):
    """Get the category name of an element"""
    try:
        if element.Category:
            return element.Category.Name
        return "No Category"
    except:
        return "Unknown Category"

def do_task_A(elements):
    """Task A: Print all parameters (full analysis)"""
    # Group elements by category
    elements_by_category = defaultdict(list)
    for element in elements:
        category_name = get_category_name(element)
        elements_by_category[category_name].append(element)
    
    # Process each category
    for category_name in sorted(elements_by_category.keys()):
        category_elements = elements_by_category[category_name]
        
        output.print_md('# Category: {}'.format(category_name))
        output.print_md('*Found {} elements*'.format(len(category_elements)))
        output.print_md('---')
        
        for element in category_elements:
            # Get element info
            family_name = get_family_name(element)
            type_name = get_type_name(element)
            
            # Get parameters
            instance_params, type_params = get_element_parameters(element)
            
            # Print element header
            print(output.linkify(element.Id))
            output.print_md('## **Family Name:** {}'.format(family_name))
            output.print_md('### **Type:** {}'.format(type_name))
            
            # Print instance parameters
            if instance_params:
                output.print_md('**Instance Parameters:**')
                for param_name in sorted(instance_params.keys()):
                    param_value = instance_params[param_name]
                    if param_value:  # Only show parameters with values
                        output.print_md('- {}: {}'.format(param_name, param_value))
            
            # Print type parameters
            if type_params:
                output.print_md('**Type Parameters:**')
                for param_name in sorted(type_params.keys()):
                    param_value = type_params[param_name]
                    if param_value:  # Only show parameters with values
                        output.print_md('- {}: {}'.format(param_name, param_value))
            
            # Separator
            output.print_md('=' * 50)
        
        # Category separator
        output.print_md('')
        output.print_md('')

def do_task_B(elements):
    """Task B: Print only summary (no detailed parameters)"""
    output.print_md('**Summary mode - detailed parameters not shown**')
    output.print_md('*Use SHIFT + CLICK to see all parameters*')
    output.print_md('')

def main():
    # Get title from user
    selection_title = forms.ask_for_string(
        default='Element Selection',
        prompt='Enter title for your selection:',
        title='Selection Inspector'
    )
    
    # If user cancels title input, exit
    if not selection_title:
        output.print_md('**Operation cancelled.**')
        return
    
    # Print main title
    output.print_md('# {}'.format(selection_title))
    output.print_md('*Generated on: {}*'.format(str(datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))))
    
    # Check for preselection
    selection = revit.get_selection()
    elements = []
    
    if selection:
        output.print_md('## Using preselected elements')
        elements = selection
    else:
        output.print_md('## No preselection found. Please select elements...')
        try:
            elements = revit.select_elements()
            if not elements:
                output.print_md('**No elements selected. Script terminated.**')
                return
        except:
            output.print_md('**Selection cancelled. Script terminated.**')
            return
    
    if not elements:
        output.print_md('**No elements to process.**')
        return
    
    # Create linkify button with all element IDs
    element_ids = [element.Id for element in elements]
    print(output.linkify(element_ids))
    
    output.print_md('---')
    
    # Check for preselection
    selection = revit.get_selection()
    elements = []
    
    if selection:
        output.print_md('## Using preselected elements')
        elements = selection
    else:
        output.print_md('## No preselection found. Please select elements...')
        try:
            elements = revit.select_elements()
            if not elements:
                output.print_md('**No elements selected. Script terminated.**')
                return
        except:
            output.print_md('**Selection cancelled. Script terminated.**')
            return
    
    if not elements:
        output.print_md('**No elements to process.**')
        return
    
    # Create summary list of all selected elements
    output.print_md('## Selected Elements Summary')
    output.print_md('**Total elements selected: {}**'.format(len(elements)))
    output.print_md('')
    
    for i, element in enumerate(elements, 1):
        family_name = get_family_name(element)
        type_name = get_type_name(element)
        category_name = get_category_name(element)
        print('{}. {} - {} - {} - {}'.format(
            i, 
            output.linkify(element.Id), 
            category_name, 
            family_name, 
            type_name
        ))
    
    output.print_md('---')
    output.print_md('')
    
    # Execute based on config mode
    if EXEC_PARAMS.config_mode:
        do_task_A(elements)
    else:
        do_task_B(elements)

# Import Revit API
try:
    from Autodesk.Revit.DB import *
    import Autodesk.Revit.DB as DB
except ImportError:
    output.print_md('**Error: Unable to import Revit API**')
    sys.exit(1)

# Run the script
if __name__ == '__main__':
    output.indeterminate_progress(True)
    main()
    output.indeterminate_progress(False)