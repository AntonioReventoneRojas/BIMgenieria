# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Clear Parameter Value"
__doc__ = """ 
====== How to =====
Preselect elements in Revit.
Run the tool.
Select the parameter to clear.

====== Parameters =====
The selected parameter can be Text, Number, Length, Area, Volume, ElementId, Yes/No, Integer, etc.

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
from pyrevit import revit, DB, forms

#========UTILITY FUNCTIONS========

#========MAIN FUNCTION========
try:
    # Get current document.
    doc = revit.doc

    # Get preselected elements from Revit.
    selection = revit.get_selection()
    elements = list(selection.elements)

    # Stop if there are no preselected elements.
    if not elements:
        forms.alert(
            "No elements were selected. Please preselect elements and run the tool again.",
            title="Clear Parameter"
        )
        raise SystemExit

    # Let the user select one available editable instance parameter.
    selected_param = forms.select_parameters(
        elements[0],
        title="Select parameter to clear",
        button_name="Clear Parameter",
        multiple=False,
        include_instance=True,
        include_type=False,
        exclude_readonly=True
    )

    # Stop if the user cancels the parameter selection.
    if not selected_param:
        forms.alert(
            "No parameter was selected. Operation cancelled.",
            title="Clear Parameter"
        )
        raise SystemExit

    # Get selected parameter name.
    param_name = selected_param.name

    cleared_count = 0
    skipped_count = 0

    # Start one transaction for all selected elements.
    with revit.Transaction("Clear Parameter Value"):

        for element in elements:

            # Find the selected parameter by name on each element.
            param = element.LookupParameter(param_name)

            # Skip if the parameter does not exist or is read-only.
            if not param or param.IsReadOnly:
                skipped_count += 1
                continue

            try:
                storage_type = param.StorageType

                # Clear text parameters.
                if storage_type == DB.StorageType.String:
                    param.Set("")

                # Clear decimal parameters: Length, Area, Volume, Number, Angle, etc.
                elif storage_type == DB.StorageType.Double:
                    param.Set(0.0)

                # Clear integer parameters, including Yes/No parameters.
                elif storage_type == DB.StorageType.Integer:
                    if param.Definition.ParameterType == DB.ParameterType.YesNo:
                        param.ClearValue()
                    else:
                        param.Set(0)

                # Clear ElementId parameters.
                elif storage_type == DB.StorageType.ElementId:
                    param.Set(DB.ElementId.InvalidElementId)

                # Skip unsupported storage types.
                else:
                    skipped_count += 1
                    continue

                cleared_count += 1

            except:
                # Skip parameters that cannot accept the cleaned value.
                skipped_count += 1

    # Show only a final result alert.
    if cleared_count:
        forms.alert(
            "Cleanup completed successfully.\n\nElements cleaned: {0}\nElements skipped: {1}".format(
                cleared_count,
                skipped_count
            ),
            title="Clear Parameter"
        )
    else:
        forms.alert(
            "The cleanup could not be completed.\n\nThe selected parameter could not be cleared on the selected elements.",
            title="Clear Parameter"
        )

except SystemExit:
    pass

except Exception as err:
    forms.alert(
        "The cleanup could not be completed.\n\nProblem:\n{0}".format(err),
        title="Clear Parameter"
    )