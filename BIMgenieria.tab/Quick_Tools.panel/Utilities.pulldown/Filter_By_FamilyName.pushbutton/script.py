# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Filter By Family Name"
__doc__ = """
====== Description =====
Filters the current selection by Family and Family Type. Elements are grouped by Family and Type so you can keep or remove whole groups from the selection.

====== How to =====
Step 1: Select elements in Revit.
Step 2: Run this tool.
Step 3: Review the selected elements grouped by Family and Family Type.
Step 4: Use the checkboxes to keep or remove groups from the selection.
Step 5: Click Apply Selection.

====== Parameters =====
Input: Current Revit selection.
Output: Updated Revit selection.

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
from pyrevit import revit, DB, forms, script

from System.Collections.Generic import List
from System.Windows import Thickness
from System.Windows.Controls import TreeViewItem, CheckBox


#========UTILITY FUNCTIONS========
def get_symbol(element):
    # Step 1:
    # Get the element type id.
    # For loadable families, this usually points to a FamilySymbol.
    # For system families, this can point to WallType, FloorType, ConduitType, etc.
    type_id = element.GetTypeId()

    # Step 2:
    # Some elements do not have a valid type id.
    # If the type id is invalid, return None.
    if type_id == DB.ElementId.InvalidElementId:
        return None

    # Step 3:
    # Return the actual ElementType from the document.
    return element.Document.GetElement(type_id)


def get_family_name(element):
    # Step 1:
    # Get the element type.
    # For loadable families, this is usually a FamilySymbol.
    # For system families, this can be a WallType, FloorType, ConduitType, etc.
    symbol = get_symbol(element)

    # Step 2:
    # Loadable families usually expose the Family object.
    # Example:
    # Lighting Fixture Type -> Family.Name
    # Door Type -> Family.Name
    # Furniture Type -> Family.Name
    if symbol and hasattr(symbol, "Family") and symbol.Family:
        return symbol.Family.Name

    # Step 3:
    # System families do not usually expose symbol.Family.
    # Instead, they expose FamilyName directly on the type.
    #
    # This is the important part for Conduits:
    # It should return names like:
    # "Conduit with Fittings"
    # "Conduit without Fittings"
    #
    # Instead of only returning the category name:
    # "Conduit"
    if symbol and hasattr(symbol, "FamilyName"):
        family_name = symbol.FamilyName
        if family_name:
            return family_name

    # Step 4:
    # Fallback method using built-in parameters on the element type.
    # This helps when the FamilyName property is not available
    # or does not return a valid value.
    if symbol:
        builtin_params = [
            DB.BuiltInParameter.SYMBOL_FAMILY_NAME_PARAM,
            DB.BuiltInParameter.ALL_MODEL_FAMILY_NAME,
        ]

        for bip in builtin_params:
            try:
                param = symbol.get_Parameter(bip)
                if param and param.HasValue:
                    value = param.AsString()
                    if value:
                        return value
            except Exception:
                pass

    # Step 5:
    # Second fallback method using built-in parameters directly
    # on the selected element instance.
    builtin_params = [
        DB.BuiltInParameter.ELEM_FAMILY_PARAM,
        DB.BuiltInParameter.ALL_MODEL_FAMILY_NAME,
    ]

    for bip in builtin_params:
        try:
            param = element.get_Parameter(bip)
            if param and param.HasValue:
                value = param.AsValueString() or param.AsString()
                if value:
                    return value
        except Exception:
            pass

    # Step 6:
    # Final fallback.
    # If no family name was found, use the element category name.
    # This is less precise, but prevents the script from failing.
    category = element.Category
    if category:
        return category.Name

    # Step 7:
    # Last return value when the element has no category
    # or no readable family information.
    return "No Family"


def get_type_name(element):
    # Step 1:
    # Get the element type.
    symbol = get_symbol(element)

    # Step 2:
    # Try to read the type name from the ElementType.
    if symbol:
        try:
            return DB.Element.Name.GetValue(symbol)
        except Exception:
            pass

    # Step 3:
    # Fallback: try to read the element name directly.
    try:
        return DB.Element.Name.GetValue(element)
    except Exception:
        return "No Type"


def get_current_selection_elements(doc, uidoc):
    # Step 1:
    # Get current selected ElementIds from Revit UI.
    selected_ids = list(uidoc.Selection.GetElementIds())

    # Step 2:
    # Convert ElementIds into real Revit elements.
    elements = []
    for element_id in selected_ids:
        element = doc.GetElement(element_id)
        if element:
            elements.append(element)

    # Step 3:
    # Return valid selected elements only.
    return elements


def build_family_type_index(elements):
    # Step 1:
    # Create a nested dictionary:
    # {
    #     Family Name: {
    #         Type Name: [ElementId, ElementId, ...]
    #     }
    # }
    data = {}

    # Step 2:
    # Read family and type from every selected element.
    for element in elements:
        family_name = get_family_name(element)
        type_name = get_type_name(element)

        if family_name not in data:
            data[family_name] = {}

        if type_name not in data[family_name]:
            data[family_name][type_name] = []

        data[family_name][type_name].append(element.Id)

    # Step 3:
    # Return the grouped data.
    return data


def make_checkbox(text, tag, is_checked=True, margin_left=0):
    # Step 1:
    # Create a WPF CheckBox.
    checkbox = CheckBox()

    # Step 2:
    # Set visible text.
    checkbox.Content = text

    # Step 3:
    # Store ElementIds inside Tag.
    # This allows us to recover the selected ids later.
    checkbox.Tag = tag

    # Step 4:
    # Set checkbox state and margin.
    checkbox.IsChecked = is_checked
    checkbox.Margin = Thickness(margin_left, 1, 0, 1)

    return checkbox


def make_tree_item(checkbox):
    # Step 1:
    # Create a TreeViewItem.
    item = TreeViewItem()

    # Step 2:
    # Use the checkbox as the item header.
    item.Header = checkbox

    # Step 3:
    # Expand items by default.
    item.IsExpanded = True

    return item


def get_checked_ids(window):
    # Step 1:
    # Prepare a list for all checked element ids.
    checked_ids = []

    # Step 2:
    # Go through all Family nodes.
    for family_item in window.family_tree.Items:

        # Step 3:
        # Go through all Type nodes inside each Family node.
        for type_item in family_item.Items:
            type_checkbox = type_item.Header

            # Step 4:
            # If the Type checkbox is checked, collect all ids stored in Tag.
            if type_checkbox.IsChecked:
                for element_id in type_checkbox.Tag:
                    checked_ids.append(element_id)

    # Step 5:
    # Return all checked ElementIds.
    return checked_ids


def update_count_text(window):
    # Step 1:
    # Count currently checked elements.
    checked_count = len(get_checked_ids(window))

    # Step 2:
    # Update UI label.
    window.count_txt.Text = "{0} elements checked".format(checked_count)


def set_family_children_state(window, parent_checkbox, state):
    # Step 1:
    # Find the TreeViewItem that owns the clicked Family checkbox.
    for family_item in window.family_tree.Items:
        if family_item.Header == parent_checkbox:

            # Step 2:
            # Set all child Type checkboxes to the same state.
            for type_item in family_item.Items:
                type_checkbox = type_item.Header
                type_checkbox.IsChecked = state

            break

    # Step 3:
    # Update element count.
    update_count_text(window)


def build_tree(window, data):
    # Step 1:
    # Clear existing UI items.
    window.family_tree.Items.Clear()

    # Step 2:
    # Create one top-level node per Family.
    for family_name in sorted(data.keys()):
        type_dict = data[family_name]

        family_ids = []
        for type_name in type_dict:
            family_ids.extend(type_dict[type_name])

        family_label = "{0} ({1})".format(family_name, len(family_ids))
        family_checkbox = make_checkbox(family_label, family_ids, True, 0)
        family_item = make_tree_item(family_checkbox)

        # Step 3:
        # Create the event handlers for this family checkbox.
        # These handlers sync child Type checkboxes when the Family is checked/unchecked.
        def family_checked(sender, args, current_window=window):
            set_family_children_state(current_window, sender, True)

        def family_unchecked(sender, args, current_window=window):
            set_family_children_state(current_window, sender, False)

        family_checkbox.Checked += family_checked
        family_checkbox.Unchecked += family_unchecked

        # Step 4:
        # Create child nodes for each Family Type.
        for type_name in sorted(type_dict.keys()):
            type_ids = type_dict[type_name]

            type_label = "{0} ({1})".format(type_name, len(type_ids))
            type_checkbox = make_checkbox(type_label, type_ids, True, 18)
            type_item = make_tree_item(type_checkbox)

            # Step 5:
            # Update count when any Type checkbox changes.
            def type_changed(sender, args, current_window=window):
                update_count_text(current_window)

            type_checkbox.Checked += type_changed
            type_checkbox.Unchecked += type_changed

            family_item.Items.Add(type_item)

        # Step 6:
        # Add the Family node to the TreeView.
        window.family_tree.Items.Add(family_item)

    # Step 7:
    # Update initial count.
    update_count_text(window)


def check_all(window):
    # Step 1:
    # Check every Family and Type checkbox.
    for family_item in window.family_tree.Items:
        family_checkbox = family_item.Header
        family_checkbox.IsChecked = True

        for type_item in family_item.Items:
            type_checkbox = type_item.Header
            type_checkbox.IsChecked = True

    # Step 2:
    # Update count.
    update_count_text(window)


def uncheck_all(window):
    # Step 1:
    # Uncheck every Family and Type checkbox.
    for family_item in window.family_tree.Items:
        family_checkbox = family_item.Header
        family_checkbox.IsChecked = False

        for type_item in family_item.Items:
            type_checkbox = type_item.Header
            type_checkbox.IsChecked = False

    # Step 2:
    # Update count.
    update_count_text(window)


#========MAIN FUNCTION========
doc = revit.doc
uidoc = revit.uidoc

# Step 1:
# Get the current Revit selection.
elements = get_current_selection_elements(doc, uidoc)

# Step 2:
# Stop the script if there is no active selection.
if not elements:
    forms.alert(
        "No elements are currently selected.\n\nPlease select elements first and run the tool again.",
        title="Filter Current Selection"
    )
    script.exit()

# Step 3:
# Group selected elements by Family and Family Type.
data = build_family_type_index(elements)

# Step 4:
# Load the WPF window from ui.xaml.
xaml_file = script.get_bundle_file("ui.xaml")
window = forms.WPFWindow(xaml_file)

# Step 5:
# This variable will store the final ElementIds selected from the UI.
selected_ids = []

# Step 6:
# Build the checkbox tree.
build_tree(window, data)

# Step 7:
# Connect top buttons.
def on_check_all(sender, args):
    check_all(window)


def on_uncheck_all(sender, args):
    uncheck_all(window)


def on_apply(sender, args):
    global selected_ids

    # Step 1:
    # Get checked ids from the TreeView.
    selected_ids = get_checked_ids(window)

    # Step 2:
    # Close the window and return True.
    window.DialogResult = True
    window.Close()


def on_cancel(sender, args):
    global selected_ids

    # Step 1:
    # Clear selected ids.
    selected_ids = []

    # Step 2:
    # Close the window and return False.
    window.DialogResult = False
    window.Close()


window.check_all_btn.Click += on_check_all
window.uncheck_all_btn.Click += on_uncheck_all
window.apply_btn.Click += on_apply
window.cancel_btn.Click += on_cancel

# Step 8:
# Show the window as modal.
# This is safer for a normal pyRevit command because the script waits for user input.
result = window.show_dialog()

# Step 9:
# If the user clicked Apply, update the active Revit selection.
if result:
    revit_selection = List[DB.ElementId]()

    for element_id in selected_ids:
        revit_selection.Add(element_id)

    uidoc.Selection.SetElementIds(revit_selection)