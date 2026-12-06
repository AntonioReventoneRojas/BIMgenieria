# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Filter\nOwner"
__doc__ = """
====== Description =====
Filters the current selection by Worksharing Owner. The window groups the selected elements by the user who currently owns them, and lets you keep only the elements of the checked groups.

====== How to =====
1. Select elements in Revit and run the tool.
2. Check one or more Owners in the window.
3. Click Apply or OK to leave only the elements of those groups selected.

Example:
No Owner ---- 9578
Owner 1  ---- 58
Owner 2  ---- 8566

====== Parameters =====
No Owner: elements without an owner.
Owner: user who currently has ownership of the element.
The model must be workshared.

Author: Ing. Arq. Antonio Rojas
"""

#========IMPORTS========
from pyrevit import revit
from pyrevit import DB
from pyrevit import script
from pyrevit import forms
from pyrevit import framework
from pyrevit import HOST_APP


# Revit API from the pyRevit wrapper
ElementId = DB.ElementId
WorksharingUtils = DB.WorksharingUtils


# .NET / WPF from the pyRevit wrapper
Windows = framework.Windows
Media = framework.Windows.Media

Thickness = Windows.Thickness
TextAlignment = Windows.TextAlignment
Brushes = Media.Brushes

CheckBox = Windows.Controls.CheckBox
TextBlock = Windows.Controls.TextBlock
DockPanel = Windows.Controls.DockPanel
Dock = Windows.Controls.Dock

doc = revit.DOCS.doc
uidoc = HOST_APP.uiapp.ActiveUIDocument

#========UTILITY FUNCTIONS========
NO_OWNER_LABEL = "No Owner"


class OwnerGroup(object):
    def __init__(self, name):
        self.name = name
        self.element_ids = []

    @property
    def count(self):
        return len(self.element_ids)


def get_current_selection_ids(uidoc):
    return list(uidoc.Selection.GetElementIds())


def get_owner_name(doc, element_id):
    try:
        tooltip_info = WorksharingUtils.GetWorksharingTooltipInfo(doc, element_id)
        owner = tooltip_info.Owner

        if owner and owner.strip():
            return owner.strip()

    except Exception:
        pass

    return NO_OWNER_LABEL


def group_selection_by_owner(doc, selected_ids):
    groups_by_owner = {}

    for element_id in selected_ids:
        owner_name = get_owner_name(doc, element_id)

        if owner_name not in groups_by_owner:
            groups_by_owner[owner_name] = OwnerGroup(owner_name)

        groups_by_owner[owner_name].element_ids.append(element_id)

    return groups_by_owner


def sort_owner_groups(groups_by_owner):
    groups = groups_by_owner.values()

    def sort_key(group):
        if group.name == NO_OWNER_LABEL:
            return (0, group.name.lower())
        return (1, group.name.lower())

    return sorted(groups, key=sort_key)


def to_element_id_list(element_ids):
    result = framework.List[ElementId]()

    for element_id in element_ids:
        result.Add(element_id)

    return result


def set_revit_selection(uidoc, element_ids):
    uidoc.Selection.SetElementIds(to_element_id_list(element_ids))


#========MAIN FUNCTION========
class OwnerFilterWindow(forms.WPFWindow):
    def __init__(self, groups, uidoc):
        self.groups = groups
        self.uidoc = uidoc
        self.checkboxes = []
        self.selected_ids = []

        forms.WPFWindow.__init__(self, script.get_bundle_file("ui.xaml"))
        self.setup()

    def setup(self):
        self.ownerPanel.Children.Clear()
        self.checkboxes = []

        for group in self.groups:
            row = self._create_owner_row(group)
            self.ownerPanel.Children.Add(row)

        self.totalItemsText.Text = str(sum([group.count for group in self.groups]))
        self.selectedItemsText.Text = "0"

    def _create_owner_row(self, group):
        dock_panel = DockPanel()
        dock_panel.Margin = Thickness(0, 1, 0, 1)
        dock_panel.LastChildFill = True

        checkbox = CheckBox()
        checkbox.Margin = Thickness(0, 0, 5, 0)
        checkbox.Tag = group
        checkbox.Checked += self.checkbox_changed
        checkbox.Unchecked += self.checkbox_changed

        count_text = TextBlock()
        count_text.Text = str(group.count)
        count_text.Width = 65
        count_text.TextAlignment = TextAlignment.Right
        count_text.Margin = Thickness(5, 0, 5, 0)
        count_text.Foreground = Brushes.Black
        DockPanel.SetDock(count_text, Dock.Right)

        owner_text = TextBlock()
        owner_text.Text = group.name
        owner_text.Margin = Thickness(2, 0, 5, 0)

        dock_panel.Children.Add(count_text)
        dock_panel.Children.Add(checkbox)
        dock_panel.Children.Add(owner_text)

        self.checkboxes.append(checkbox)

        return dock_panel

    def get_checked_element_ids(self):
        result = []

        for checkbox in self.checkboxes:
            if checkbox.IsChecked == True:
                group = checkbox.Tag
                result.extend(group.element_ids)

        return result

    def update_selected_count(self):
        self.selectedItemsText.Text = str(len(self.get_checked_element_ids()))

    def checkbox_changed(self, sender, args):
        self.update_selected_count()

    def check_all_click(self, sender, args):
        for checkbox in self.checkboxes:
            checkbox.IsChecked = True

        self.update_selected_count()

    def check_none_click(self, sender, args):
        for checkbox in self.checkboxes:
            checkbox.IsChecked = False

        self.update_selected_count()

    def ok_click(self, sender, args):
        self.selected_ids = self.get_checked_element_ids()
        set_revit_selection(self.uidoc, self.selected_ids)
        self.DialogResult = True
        self.Close()

    def apply_click(self, sender, args):
        self.selected_ids = self.get_checked_element_ids()
        set_revit_selection(self.uidoc, self.selected_ids)

    def cancel_click(self, sender, args):
        self.selected_ids = []
        self.DialogResult = False
        self.Close()




selected_ids = get_current_selection_ids(uidoc)

if not selected_ids:
    forms.alert(
        "No elements selected.\n\nSelect elements first and run the tool again.",
        title="Filter Owner",
        exitscript=True
    )

if not doc.IsWorkshared:
    forms.alert(
        "The current model is not workshared.\n\nThe tool needs a workshared model to query Owners.",
        title="Filter Owner",
        exitscript=True
    )

groups_by_owner = group_selection_by_owner(doc, selected_ids)
groups = sort_owner_groups(groups_by_owner)

window = OwnerFilterWindow(groups, uidoc)
window.ShowDialog()