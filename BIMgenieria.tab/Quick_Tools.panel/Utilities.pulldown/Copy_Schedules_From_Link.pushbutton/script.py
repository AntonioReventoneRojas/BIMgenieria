# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Copy Schedules From Link"
__doc__ = """ 
====== How to =====
1. Run the tool.
2. Select a loaded Revit link.
3. Select one or more schedule views.
4. The selected schedules will be copied into the current document.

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


#========MAIN FUNCTION========
def main():
    current_doc = revit.doc
    output = script.get_output()

    # STEP 1: Collect loaded Revit links from the current document.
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
                "document": linked_doc
            })

    if not link_data:
        forms.alert(
            "No loaded Revit links were found in the current document.",
            title="Copy Schedules From Link",
            exitscript=True
        )

    # STEP 2: Let the user select the source Revit link.
    link_options = []

    for item in link_data:
        link_options.append(item["display_name"])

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

    # STEP 3: Collect valid schedule views from the selected linked document.
    schedules = []

    all_schedules = (
        DB.FilteredElementCollector(source_doc)
        .OfClass(DB.ViewSchedule)
        .ToElements()
    )

    for schedule in all_schedules:
        if schedule.IsTemplate:
            continue

        if schedule.ViewType != DB.ViewType.Schedule:
            continue

        try:
            if schedule.IsInternalKeynoteSchedule:
                continue
        except:
            pass

        try:
            if schedule.IsTitleblockRevisionSchedule:
                continue
        except:
            pass

        schedules.append(schedule)

    schedules.sort(key=lambda x: x.Name)

    if not schedules:
        forms.alert(
            "No valid schedule views were found in the selected Revit link.",
            title="Copy Schedules From Link",
            exitscript=True
        )

    # STEP 4: Let the user select one or more schedules to copy.
    schedule_names = []

    for schedule in schedules:
        schedule_names.append(schedule.Name)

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

    # STEP 5: Convert selected schedules into a .NET ElementId list.
    element_ids = List[DB.ElementId]()

    for schedule in selected_schedules:
        element_ids.Add(schedule.Id)

    # STEP 6: Copy the selected schedules into the current document.
    copy_options = DB.CopyPasteOptions()

    try:
        with revit.Transaction("Copy Schedules From Revit Link", doc=current_doc):
            copied_ids = DB.ElementTransformUtils.CopyElements(
                source_doc,
                element_ids,
                current_doc,
                DB.Transform.Identity,
                copy_options
            )

        # STEP 7: Show copied schedules in the pyRevit output window.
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