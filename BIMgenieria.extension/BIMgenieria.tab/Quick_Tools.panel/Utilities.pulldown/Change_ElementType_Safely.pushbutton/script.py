# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Change Element Types"
__doc__ = """ 
====== How to =====
1. Select the destination elements before running the script.
2. Run the tool.
3. Pick a source element with the type you want to copy.
4. The script changes the selected elements to the source element type.
5. Before changing the type, it stores editable parameter values from each destination element.
6. After changing the type, it tries to restore those parameter values.

====== Parameters =====
- Excludes family, type, image, and other problematic built-in parameters.
- Only copies parameters that are not read-only.
- Parameters are copied by name.

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
from pyrevit import revit, DB, script, forms

#========UTILITY FUNCTIONS========
# No functions are used by request.
# The logic is written directly in the main block.

#========MAIN FUNCTION========

logger = script.get_logger()
doc = revit.doc

# Built-in parameters that should NOT be copied.
# These parameters control family, type, image, or other values managed
# internally by Revit. Trying to restore them can fail or produce unwanted changes.
exclude_biparams = [
    DB.BuiltInParameter.ELEM_FAMILY_PARAM,                 # Family
    DB.BuiltInParameter.SYMBOL_FAMILY_NAME_PARAM,          # Family Name
    DB.BuiltInParameter.ALL_MODEL_FAMILY_NAME,             # Family and Type
    DB.BuiltInParameter.SYMBOL_FAMILY_AND_TYPE_NAMES_PARAM,
    DB.BuiltInParameter.ELEM_FAMILY_AND_TYPE_PARAM,
    DB.BuiltInParameter.ELEM_TYPE_PARAM,                   # Type
    DB.BuiltInParameter.SYMBOL_NAME_PARAM,                 # Type Name
    DB.BuiltInParameter.ALL_MODEL_TYPE_NAME,
    DB.BuiltInParameter.ALL_MODEL_IMAGE,                   # Image
    DB.BuiltInParameter.RBS_CONDUIT_BENDRADIUS
]

# Get the current selection.
# These are the destination elements that will receive the new type.
selection = revit.get_selection()

if not selection or not selection.elements:
    logger.warning("No elements selected.")
    script.exit()

# Ask the user to pick a source element.
# Only the TypeId is taken from this element, not its parameters.
with forms.WarningBar(title='Pick source object:'):
    src_element = revit.pick_element("Pick object with source element type")

if src_element is None:
    script.exit()

if not src_element:
    logger.warning("No source element was selected.")
    script.exit()

src_type_id = src_element.GetTypeId()

# Any model modification must happen inside a transaction.
with revit.Transaction("Change Element Types"):

    # Iterate through each selected element.
    for dest_element in selection.elements:
        logger.debug("Converting: {} | {}".format(dest_element.Id, dest_element))

        # Temporary dictionary used to store editable parameter values.
        # The key is the parameter name and the value is its current value.
        value_dict = {}

        # Read the destination element parameters BEFORE changing its type.
        # This allows the script to restore the values after the type change.
        for param in dest_element.Parameters:
            param_name = param.Definition.Name

            # Some parameters may fail when reading BuiltInParameter,
            # depending on whether they are shared, project, or internal parameters.
            try:
                biparam = param.Definition.BuiltInParameter
            except Exception:
                biparam = None

            # Store only parameters that are:
            # 1. Editable
            # 2. Not excluded
            # 3. Named
            if not param.IsReadOnly and biparam not in exclude_biparams:
                try:
                    logger.debug("Getting param value: {}".format(param_name))
                    value_dict[param_name] = revit.db.query.get_param_value(param)
                except Exception as read_error:
                    logger.debug(
                        "Could not read param: {} | {}"
                        .format(param_name, read_error)
                    )
            else:
                logger.debug("Skipping param: {}".format(param_name))

        # Change the destination element type to the source element type.
        # In some cases Revit returns a new ElementId.
        # In other cases it returns InvalidElementId and keeps the same element.
        new_element_id = dest_element.ChangeTypeId(src_type_id)

        if new_element_id != DB.ElementId.InvalidElementId:
            target_element = doc.GetElement(new_element_id)
        else:
            target_element = dest_element

        # Restore the stored parameters AFTER the type change.
        # The parameter list is checked again because changing the type can modify
        # which parameters exist or how they behave.
        for param in target_element.Parameters:
            param_name = param.Definition.Name

            try:
                biparam = param.Definition.BuiltInParameter
            except Exception:
                biparam = None

            # Try to write only if the parameter:
            # 1. Is not read-only
            # 2. Is not excluded
            # 3. Was stored before the type change
            if (
                not param.IsReadOnly
                and biparam not in exclude_biparams
                and param_name in value_dict
            ):
                param_value = value_dict[param_name]

                try:
                    logger.debug(
                        "Setting param: {} to value: {}"
                        .format(param_name, param_value)
                    )
                    param.Set(param_value)
                except Exception as set_error:
                    logger.debug(
                        "Param not settable: {} | Value: {} | Error: {}"
                        .format(param_name, param_value, set_error)
                    )