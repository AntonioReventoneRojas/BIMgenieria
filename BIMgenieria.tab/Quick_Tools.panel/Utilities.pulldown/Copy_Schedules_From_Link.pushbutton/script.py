# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Copy Schedules From Link"
__doc__ = """
====== Description =====
Copies schedule views from a loaded Revit link into the current document.

====== How to =====
1. Run the tool.
2. Select a loaded Revit link.
3. Select one or more schedule views.
4. The selected schedules will be copied into the current document.
   (Existing types with duplicate names in the current document are reused.)

====== Parameters =====
- Source Revit Link: loaded Revit link instance.
- Schedule Views: non-template schedule views found in the linked document.

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
import clr

clr.AddReference("System")

from System.Collections.Generic import List

from pyrevit import revit, DB, forms, script


#========UTILITY FUNCTIONS========
class DuplicateTypeNamesHandler(DB.IDuplicateTypeNamesHandler):
    """Use destination types when duplicate type names are found."""

    def OnDuplicateTypeNamesFound(self, args):
        return DB.DuplicateTypeAction.UseDestinationTypes


def get_loaded_revit_links(current_doc):
    """Return loaded Revit link instances with their linked documents."""
    link_data = []

    link_instances = (
        DB.FilteredElementCollector(current_doc)
        .OfClass(DB.RevitLinkInstance)
        .ToElements()
    )

    for link_instance in link_instances:
        linked_doc = link_instance.GetLinkDocument()

        if linked_doc:
            display_name = "{} | {}".format(
                link_instance.Name,
                linked_doc.Title
            )

            link_data.append({
                "display_name": display_name,
                "instance": link_instance,
                "document": linked_doc
            })

    return link_data


def get_schedule_views(linked_doc):
    """Return valid schedule views from the linked document."""
    schedules = []

    all_schedules = (
        DB.FilteredElementCollector(linked_doc)
        .OfClass(DB.ViewSchedule)
        .ToElements()
    )

    for schedule in all_schedules:
        if schedule.IsTemplate:
            continue

        if schedule.ViewType != DB.ViewType.Schedule:
            continue

        # Skip internal or special schedules when the API exposes these flags.
        if hasattr(schedule, "IsInternalKeynoteSchedule"):
            if schedule.IsInternalKeynoteSchedule:
                continue

        if hasattr(schedule, "IsTitleblockRevisionSchedule"):
            if schedule.IsTitleblockRevisionSchedule:
                continue

        schedules.append(schedule)

    schedules.sort(key=lambda x: x.Name)

    return schedules


def copy_schedules(source_doc, target_doc, selected_schedules):
    """Copy selected schedule views from source document to target document."""
    copied_ids = []

    element_ids = List[DB.ElementId]()

    for schedule in selected_schedules:
        element_ids.Add(schedule.Id)

    copy_options = DB.CopyPasteOptions()
    copy_options.SetDuplicateTypeNamesHandler(DuplicateTypeNamesHandler())

    with revit.Transaction("Copy Schedules From Revit Link", doc=target_doc):
        copied_ids = DB.ElementTransformUtils.CopyElements(
            source_doc,
            element_ids,
            target_doc,
            DB.Transform.Identity,
            copy_options
        )

    return copied_ids


#========MAIN FUNCTION========
def main():
    current_doc = revit.doc
    output = script.get_output()

    link_data = get_loaded_revit_links(current_doc)

    if not link_data:
        forms.alert(
            "No loaded Revit links were found in the current document.",
            title="Copy Schedules From Link",
            exitscript=True
        )

    link_options = [item["display_name"] for item in link_data]

    selected_link_name = forms.SelectFromList.show(
        link_options,
        title="Select Revit Link",
        button_name="Select Link",
        multiselect=False
    )

    if not selected_link_name:
        forms.alert(
            "No Revit link was selected.",
            title="Copy Schedules From Link",
            exitscript=True
        )

    selected_link_data = None

    for item in link_data:
        if item["display_name"] == selected_link_name:
            selected_link_data = item
            break

    if not selected_link_data:
        forms.alert(
            "The selected Revit link could not be resolved.",
            title="Copy Schedules From Link",
            exitscript=True
        )

    source_doc = selected_link_data["document"]
    schedules = get_schedule_views(source_doc)

    if not schedules:
        forms.alert(
            "No valid schedule views were found in the selected Revit link.",
            title="Copy Schedules From Link",
            exitscript=True
        )

    schedule_names = [schedule.Name for schedule in schedules]

    selected_schedule_names = forms.SelectFromList.show(
        schedule_names,
        title="Select Schedule Views",
        button_name="Copy Selected Schedules",
        multiselect=True
    )

    if not selected_schedule_names:
        forms.alert(
            "No schedule views were selected.",
            title="Copy Schedules From Link",
            exitscript=True
        )

    selected_schedules = []

    for schedule in schedules:
        if schedule.Name in selected_schedule_names:
            selected_schedules.append(schedule)

    if not selected_schedules:
        forms.alert(
            "No valid schedule views were selected.",
            title="Copy Schedules From Link",
            exitscript=True
        )

    try:
        copied_ids = copy_schedules(source_doc, current_doc, selected_schedules)

        copied_data = []

        for copied_id in copied_ids:
            copied_element = current_doc.GetElement(copied_id)

            if copied_element:
                copied_data.append([
                    copied_element.Name,
                    output.linkify(copied_element.Id, "Open")
                ])

        if copied_data:
            output.print_table(
                table_data=copied_data,
                columns=["Copied Schedule", "Element"],
                title="Copied Schedule Views"
            )

        forms.alert(
            "{} schedule view(s) copied successfully.".format(len(copied_ids)),
            title="Copy Schedules From Link"
        )

    except Exception as error:
        forms.alert(
            "The schedule views could not be copied.\n\n{}".format(error),
            title="Copy Schedules From Link",
            exitscript=True
        )


main()