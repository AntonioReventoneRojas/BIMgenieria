# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Schedule Elements"
__doc__ = """
====== Description =====
Lists the elements visible in the active schedule. If it finds Revit Link instances, it also lists the elements of the linked model (filtered by the schedule category).

====== How to =====
Run it from an active Schedule view. The results are shown in the pyRevit output window as a table (Source, Document, ElementId, Category, Name).

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
from pyrevit import revit, DB, script
from Autodesk.Revit.DB import FilteredElementCollector, ViewSchedule, RevitLinkInstance, ElementId

#========UTILITY FUNCTIONS========
def get_element_category_name(element):
    """Returns the category name, or an empty string if there is none."""
    if not element:
        return ""

    category = element.Category
    if not category:
        return ""

    return category.Name


def get_element_name(element):
    """Returns a readable name for the element."""
    if not element:
        return "<None>"

    try:
        name = element.Name
        if name:
            return name
    except Exception:
        pass

    try:
        return element.GetType().Name
    except Exception:
        return str(element)


def get_schedule_category_id(schedule):
    """Returns the main category of the schedule if it exists."""
    try:
        category_id = schedule.Definition.CategoryId
        if category_id and category_id != ElementId.InvalidElementId:
            return category_id
    except Exception:
        pass

    return None


def collect_host_schedule_elements(doc, schedule):
    """Collects the elements visible in the schedule of the host document."""
    return list(
        FilteredElementCollector(doc, schedule.Id)
        .WhereElementIsNotElementType()
        .ToElements()
    )


def collect_link_elements_by_schedule_category(link_doc, category_id):
    """Collects linked-model elements using the schedule category."""
    collector = FilteredElementCollector(link_doc).WhereElementIsNotElementType()

    if category_id:
        collector = collector.OfCategoryId(category_id)

    return list(collector.ToElements())


#========MAIN FUNCTION========
def main():
    doc = revit.doc
    output = script.get_output()

    active_view = doc.ActiveView

    if not isinstance(active_view, ViewSchedule):
        output.print_md("### Error")
        output.print_md("The active view is not a Schedule.")
        return

    schedule = active_view
    schedule_category_id = get_schedule_category_id(schedule)

    host_elements = collect_host_schedule_elements(doc, schedule)
    all_elements = []

    output.print_md("### Active schedule: `{}`".format(schedule.Name))
    output.print_md("Elements found in host: **{}**".format(len(host_elements)))

    for element in host_elements:
        if isinstance(element, RevitLinkInstance):
            link_doc = element.GetLinkDocument()

            if not link_doc:
                continue

            linked_elements = collect_link_elements_by_schedule_category(
                link_doc,
                schedule_category_id
            )

            for linked_element in linked_elements:
                all_elements.append(("LINK", link_doc.Title, linked_element))
        else:
            all_elements.append(("HOST", doc.Title, element))

    table_data = []

    for source_type, document_name, element in all_elements:
        table_data.append([
            source_type,
            document_name,
            element.Id.IntegerValue,
            get_element_category_name(element),
            get_element_name(element)
        ])

    output.print_table(
        table_data=table_data,
        title="Collected elements",
        columns=["Source", "Document", "ElementId", "Category", "Name"]
    )

    output.print_md("### Total elements listed: **{}**".format(len(all_elements)))


main()