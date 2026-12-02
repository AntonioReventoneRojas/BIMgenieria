# -*- coding: utf-8 -*-

#========SCRIPT INFO========
__title__ = "Security Device\nNumbering"
__doc__ = """Renumber security devices according to selection order.

====== How to =====
1- Run the tool.
2- Select security devices in the desired order.
3- Enter starting number and prefix.
4- Check if parameters were updated correctly.

====== Parameters =====
Comments

====== Numbering Format =====
<PREFIX>-<NUMBER>

Writes to 'Comments' parameter

Author: Ing. Arq. Antonio Rojas
"""
__author__ = "Antonio Rojas"

from pyrevit import revit, DB, forms, script
from pyrevit.revit import doc
from Autodesk.Revit.UI.Selection import ObjectType, ISelectionFilter
from Autodesk.Revit.DB import Transaction, TransactionGroup, OverrideGraphicSettings

logger = script.get_logger()
uidoc = revit.uidoc

#========UTILITY FUNCTIONS========
def get_param_by_name(element, param_name):
    for param in element.Parameters:
        if param.Definition.Name == param_name:
            return param
    return None

def is_security_device(element):
    try:
        if element.Category:
            category_id = element.Category.Id.IntegerValue
            return category_id == int(DB.BuiltInCategory.OST_SecurityDevices)
        return False
    except:
        return False

def validate_selected_elements(selected_elements):
    valid_elements = []
    invalid_elements = []

    for element in selected_elements:
        if is_security_device(element):
            valid_elements.append(element)
        else:
            category_name = element.Category.Name if element.Category else "Unknown Category"
            invalid_elements.append((element, category_name))

    if not invalid_elements:
        return valid_elements, True

    # Descripción: "• Family Name - Category"
    invalid_descriptions = []
    for el, cat_name in invalid_elements:
        family_name = el.Symbol.Family.Name if hasattr(el, 'Symbol') and el.Symbol and el.Symbol.Family else "Unknown"
        invalid_descriptions.append("• {} - {}".format(family_name, cat_name))

    valid_families = sorted(set(
        el.Symbol.Family.Name if hasattr(el, 'Symbol') and el.Symbol and el.Symbol.Family else "Unknown"
        for el in valid_elements
    ))

    continue_message = "Invalid categories found and will be omitted:\n\n"
    continue_message += "\n".join(invalid_descriptions)
    continue_message += "\n\nValid security devices that will be processed:\n\n"
    continue_message += "\n".join("• {}".format(fam) for fam in valid_families)
    continue_message += "\n\nTotal valid elements: {}\n\n".format(len(valid_elements))
    continue_message += "Do you want to continue or cancel the script?"

    user_choice = forms.alert(
        continue_message,
        title="Continue or Cancel?",
        yes=True,
        no=True,
        warn_icon=False
    )

    if not user_choice:
        forms.alert("Script cancelled by user.", title="Cancelled")
        return [], False

    return valid_elements, True

class SecurityDeviceSelectionFilter(ISelectionFilter):
    def AllowElement(self, element):
        return element.Category and element.Category.Id.IntegerValue == int(DB.BuiltInCategory.OST_SecurityDevices)
    def AllowReference(self, reference, point):
        return False

def override_color(element_id, reset=False):
    t = Transaction(doc, "Selection Override")
    t.Start()
    view = doc.ActiveView
    color_rgb = DB.Color(255, 140, 0)  # Orange color for security devices
    g_settings = OverrideGraphicSettings()
    if not reset:
        g_settings.SetSurfaceForegroundPatternColor(color_rgb)
        g_settings.SetProjectionLineColor(color_rgb)
        g_settings.SetCutLineColor(color_rgb)
        g_settings.SetCutForegroundPatternColor(color_rgb)
        g_settings.SetProjectionLineWeight(4)
    view.SetElementOverrides(element_id, g_settings)
    doc.Regenerate()
    uidoc.RefreshActiveView()
    t.Commit()
    t.Dispose()

def pick_elements_in_order():
    selected_ids = []
    flag = True
    selection_filter = SecurityDeviceSelectionFilter()
    tg = TransactionGroup(doc, "Selection Process")
    tg.Start()
    while flag:
        try:
            ref = uidoc.Selection.PickObject(
                ObjectType.Element,
                selection_filter,
                'Pick security devices in desired order (re-select to remove), hit ESC to stop picking.'
            )
            element_id = ref.ElementId
            if element_id not in selected_ids:
                override_color(element_id)
                selected_ids.append(element_id)
            else:
                override_color(element_id, True)
                selected_ids.remove(element_id)
        except:
            flag = False
    tg.RollBack()
    return [doc.GetElement(x_id) for x_id in selected_ids]

def renumber_security_devices(devices, start_index=1, prefix="XXX-YYY-01"):
    with revit.Transaction("Renumber Security Devices"):
        for i, device in enumerate(devices, start=start_index):
            comments_param = get_param_by_name(device, "Mark")

            if not comments_param or comments_param.IsReadOnly:
                logger.warning("Missing or read-only Mark parameter for element ID: {}".format(device.Id))
                continue

            # Format number with leading zeros (2 digits)
            formatted_number = "{:02d}".format(i)
            new_id = "{}-{}".format(prefix, formatted_number)
            comments_param.Set(new_id)
            logger.info("Set Comments parameter to: {} for element ID: {}".format(new_id, device.Id))

def main():
    with forms.WarningBar(title='Pick security devices in the desired order. Click on the same element again to remove it. Press ESC when finished.'):
        selected_elements = pick_elements_in_order()
        if not selected_elements:
            forms.alert("No elements were selected", title="Notice")
            return

        valid_elements, should_continue = validate_selected_elements(selected_elements)
        if not should_continue or not valid_elements:
            return

        # Get starting number
        input_str = forms.ask_for_string(
            prompt="Starting number for numbering:",
            default="1",
            title="Starting Number"
        )

        if input_str is None:
            return

        try:
            start_index = int(input_str)
        except ValueError:
            forms.alert("Invalid input. Please enter a valid number.", title="Error")
            return

        # Get prefix
        input_prefix = forms.ask_for_string(
            prompt="Prefix for numbering:",
            default="XXX-YYY-01",
            title="Prefix"
        )

        if input_prefix is None or not input_prefix.strip():
            forms.alert("Invalid input. Prefix cannot be empty.", title="Error")
            return

        renumber_security_devices(valid_elements, start_index, input_prefix.strip())

        forms.alert("Numbering completed for {} security devices.".format(len(valid_elements)), title="Finished", warn_icon=False)

if __name__ == "__main__":
    main()