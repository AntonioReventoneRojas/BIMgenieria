# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Copy parameters"
__doc__ = """
====== Description =====
Copies parameter values from one parameter to another, element by element, for the selected elements. Works with instance and type parameters. Supports Text, Number, Integer, Yes/No, ElementId and number-as-string values.

====== How to =====
1. Select the elements in the model.
2. Run the tool.
3. Choose the source parameter (values to copy from) and the target parameter (to write).
4. Click Rewrite.

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
from pyrevit import DB, revit, forms, script
from pyrevit.compat import safe_strtype, get_elementid_value_func


#========UTILITY FUNCTIONS========
get_id_value = get_elementid_value_func()


def get_param_value(param):
    if not param:
        return None

    storage = param.StorageType

    if storage == DB.StorageType.String:
        return param.AsString() or ""

    if storage == DB.StorageType.Integer:
        return param.AsInteger()

    if storage == DB.StorageType.Double:
        return param.AsDouble()

    if storage == DB.StorageType.ElementId:
        return param.AsElementId()

    return None


def get_param_display_value(param):
    if not param:
        return ""

    try:
        value_string = param.AsValueString()
        if value_string:
            return value_string
    except Exception:
        pass

    storage = param.StorageType

    if storage == DB.StorageType.String:
        return param.AsString() or ""

    if storage == DB.StorageType.Integer:
        return safe_strtype(param.AsInteger())

    if storage == DB.StorageType.Double:
        return safe_strtype(param.AsDouble())

    if storage == DB.StorageType.ElementId:
        elid = param.AsElementId()
        try:
            return safe_strtype(get_id_value(elid))
        except Exception:
            return safe_strtype(elid)

    return ""


def set_param_value(target_param, source_param):
    if not target_param or not source_param or target_param.IsReadOnly:
        return False

    target_storage = target_param.StorageType
    source_storage = source_param.StorageType
    source_value = get_param_value(source_param)

    try:
        source_text = source_param.AsString()
    except Exception:
        source_text = None

    try:
        source_value_string = source_param.AsValueString()
    except Exception:
        source_value_string = None

    if target_storage == DB.StorageType.String:
        if source_storage == DB.StorageType.String:
            target_param.Set(source_text or "")
        elif source_value_string:
            target_param.Set(source_value_string)
        elif source_value is None:
            target_param.Set("")
        else:
            target_param.Set(safe_strtype(source_value))
        return True

    if target_storage == DB.StorageType.Integer:
        if source_storage == DB.StorageType.Integer:
            target_param.Set(source_param.AsInteger())
            return True

        raw_text = source_text or source_value_string or safe_strtype(source_value or "")
        clean_text = raw_text.strip().lower()

        if clean_text in ["yes", "true", "1"]:
            target_param.Set(1)
            return True

        if clean_text in ["no", "false", "0"]:
            target_param.Set(0)
            return True

        try:
            target_param.Set(int(float(clean_text.replace(",", "."))))
            return True
        except Exception:
            return False

    if target_storage == DB.StorageType.Double:
        if source_storage == DB.StorageType.Double:
            target_param.Set(source_param.AsDouble())
            return True

        raw_text = source_text or source_value_string or safe_strtype(source_value or "")

        if raw_text:
            try:
                if target_param.SetValueString(raw_text):
                    return True
            except Exception:
                pass

            try:
                target_param.Set(float(raw_text.replace(",", ".")))
                return True
            except Exception:
                return False

    if target_storage == DB.StorageType.ElementId:
        if source_storage == DB.StorageType.ElementId:
            target_param.Set(source_param.AsElementId())
            return True

        raw_text = source_text or source_value_string or safe_strtype(source_value or "")

        try:
            target_param.Set(DB.ElementId(int(raw_text)))
            return True
        except Exception:
            return False

    return False


#========MAIN FUNCTION========
class CopyParamsWindow(forms.WPFWindow):
    def __init__(self, xaml_file, elements, item_by_label):
        self.elements = elements
        self.item_by_label = item_by_label
        forms.WPFWindow.__init__(self, xaml_file)
        self.setup()

    def setup(self):
        self.source_cb = self.FindName("source_cb")
        self.target_cb = self.FindName("target_cb")
        self.rewrite_btn = self.FindName("rewrite_btn")

        if not self.source_cb:
            forms.alert("The ComboBox source_cb was not found in ui.xaml.", exitscript=True)

        if not self.target_cb:
            forms.alert("The ComboBox target_cb was not found in ui.xaml.", exitscript=True)

        if not self.rewrite_btn:
            forms.alert("The button rewrite_btn was not found in ui.xaml.", exitscript=True)

        labels = sorted(self.item_by_label.keys())

        self.source_cb.ItemsSource = labels
        self.target_cb.ItemsSource = [
            label for label in labels
            if not self.item_by_label[label]["readonly"]
        ]

        if self.source_cb.Items.Count:
            self.source_cb.SelectedIndex = 0

        if self.target_cb.Items.Count:
            self.target_cb.SelectedIndex = 0

        self.rewrite_btn.Click += self.rewrite_click

    def rewrite_click(self, sender, args):
        source_label = self.source_cb.SelectedItem
        target_label = self.target_cb.SelectedItem

        if not source_label or not target_label:
            forms.alert("Select a source parameter and a target parameter.", exitscript=False)
            return

        source_info = self.item_by_label[source_label]
        target_info = self.item_by_label[target_label]

        copied = 0
        failed = 0
        type_write_tracker = {}

        with revit.Transaction("Copy parameter values"):
            for element in self.elements:
                source_owner = element
                target_owner = element

                if source_info["scope"] == "TYPE":
                    source_owner = revit.doc.GetElement(element.GetTypeId())

                if target_info["scope"] == "TYPE":
                    target_owner = revit.doc.GetElement(element.GetTypeId())

                if not source_owner or not target_owner:
                    failed += 1
                    continue

                source_param = None
                target_param = None

                for param in source_owner.Parameters:
                    if not param or not param.Definition:
                        continue

                    if (
                        param.Definition.Name == source_info["name"] and
                        get_id_value(param.Id) == source_info["param_id_value"]
                    ):
                        source_param = param
                        break

                for param in target_owner.Parameters:
                    if not param or not param.Definition:
                        continue

                    if (
                        param.Definition.Name == target_info["name"] and
                        get_id_value(param.Id) == target_info["param_id_value"]
                    ):
                        target_param = param
                        break

                if not source_param or not target_param or target_param.IsReadOnly:
                    failed += 1
                    continue

                if target_info["scope"] == "TYPE":
                    type_key = get_id_value(target_owner.Id)
                    current_value = get_param_display_value(source_param)

                    if type_key in type_write_tracker and type_write_tracker[type_key] != current_value:
                        failed += 1
                        continue

                    type_write_tracker[type_key] = current_value

                if set_param_value(target_param, source_param):
                    copied += 1
                else:
                    failed += 1

        forms.alert(
            "Process finished.\n\nCopied: {0}\nFailed / skipped: {1}".format(copied, failed),
            exitscript=False
        )

        self.Close()


selection = list(revit.get_selection())

if not selection:
    forms.alert("Select elements before running the script.", exitscript=True)

doc = revit.doc
common_keys = None
params_by_element = {}

for element in selection:
    element_param_data = {}
    owners = [("INSTANCE", element)]

    type_id = element.GetTypeId()
    if type_id and type_id != DB.ElementId.InvalidElementId:
        type_element = doc.GetElement(type_id)
        if type_element:
            owners.append(("TYPE", type_element))

    for scope, owner in owners:
        for param in owner.Parameters:
            if not param or not param.Definition:
                continue

            param_name = param.Definition.Name
            param_id_value = get_id_value(param.Id)
            key = (scope, param_name, param_id_value)

            element_param_data[key] = {
                "scope": scope,
                "name": param_name,
                "param_id_value": param_id_value,
                "readonly": param.IsReadOnly,
                "value": get_param_display_value(param)
            }

    params_by_element[get_id_value(element.Id)] = element_param_data
    element_keys = set(element_param_data.keys())

    if common_keys is None:
        common_keys = element_keys
    else:
        common_keys = common_keys.intersection(element_keys)

if not common_keys:
    forms.alert("There are no common parameters among all the selected elements.", exitscript=True)

item_by_label = {}

for key in common_keys:
    values = []
    first_data = None

    for element in selection:
        data = params_by_element[get_id_value(element.Id)][key]
        first_data = first_data or data
        values.append(data["value"])

    final_value = values[0]

    for value in values:
        if value != final_value:
            final_value = "<varies>"
            break

    label = "{0} : {1} - [{2}]".format(
        first_data["name"],
        final_value,
        first_data["param_id_value"]
    )

    if first_data["scope"] == "TYPE":
        label = "[TYPE] " + label
    else:
        label = "[INSTANCE] " + label

    item_by_label[label] = first_data

xaml_file = script.get_bundle_file("ui.xaml")
window = CopyParamsWindow(xaml_file, selection, item_by_label)
window.show_dialog()