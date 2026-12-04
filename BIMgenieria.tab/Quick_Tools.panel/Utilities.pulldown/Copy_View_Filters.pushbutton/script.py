# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Copy View Filters"
__doc__ = """ 
====== How to =====
1. Select a source project document.
2. Select a source view or view template with filters.
3. Select the filters to copy.
4. Select destination views or view templates.
5. The script copies the filters and applies the same overrides.

====== Parameters =====
No parameters required.

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
from pyrevit import revit, DB
from pyrevit import forms, script
from System.Collections.Generic import List


#========UTILITY FUNCTIONS========
def get_all_views(document):
    """Collect all views and view templates from a document."""
    return DB.FilteredElementCollector(document) \
        .OfCategory(DB.BuiltInCategory.OST_Views) \
        .WhereElementIsNotElementType() \
        .ToElements()


#========MAIN FUNCTION========
def main():
    """Copy selected view filters and their overrides to destination views."""
    doc = revit.doc
    logger = script.get_logger()

    # Step 1: Select and validate the source document.
    doc_from = forms.select_open_docs(
        title="Select the source document",
        button_name="Select",
        width=500,
        multiple=False
    )

    if not doc_from:
        forms.alert("No Revit document selected.", exitscript=True)

    if doc_from.IsFamilyDocument:
        forms.alert("You must choose a non-family document.", exitscript=True)

    # Step 2: Collect source views that already have filters.
    all_source_views = get_all_views(doc_from)

    views_with_filters = []
    for view in all_source_views:
        try:
            if view.GetFilters():
                views_with_filters.append(view)
        except Exception:
            pass

    if not views_with_filters:
        forms.alert("The source document has no views with filters.", exitscript=True)

    source_views_by_name = dict((view.Name, view) for view in views_with_filters)

    selected_source_view_name = forms.SelectFromList.show(
        sorted(source_views_by_name.keys()),
        title="Select the source View/View Template",
        multiselect=False,
        button_name="Select source View/View Template"
    )

    if not selected_source_view_name:
        script.exit()

    source_view = source_views_by_name[selected_source_view_name]

    # Step 3: Select the filters from the selected source view.
    source_filters = []
    for filter_id in source_view.GetFilters():
        view_filter = doc_from.GetElement(filter_id)
        if view_filter:
            source_filters.append(view_filter)

    source_filters = sorted(source_filters, key=lambda view_filter: view_filter.Name)

    selected_filters = forms.SelectFromList.show(
        source_filters,
        title="Select source filters",
        multiselect=True,
        button_name="Select source filters",
        name_attr="Name"
    )

    if not selected_filters:
        script.exit()

    # Step 4: Select destination views or view templates.
    all_destination_views = get_all_views(doc)
    destination_views_by_name = dict(
        (view.Name, view)
        for view in all_destination_views
    )

    selected_destination_view_names = forms.SelectFromList.show(
        sorted(destination_views_by_name.keys()),
        title="Select the destination View/View Template",
        multiselect=True,
        button_name="Select destination View/View Template"
    )

    if not selected_destination_view_names:
        script.exit()

    selected_destination_views = [
        destination_views_by_name[name]
        for name in selected_destination_view_names
    ]

    # Step 5: Copy selected filters into the active document.
    selected_filter_ids = List[DB.ElementId](
        [view_filter.Id for view_filter in selected_filters]
    )

    transform = DB.Transform.Identity
    copy_options = DB.CopyPasteOptions()

    with revit.Transaction("Copy view filters"):
        copied_filter_ids = DB.ElementTransformUtils.CopyElements(
            doc_from,
            selected_filter_ids,
            doc,
            transform,
            copy_options
        )

        copied_filter_ids = list(copied_filter_ids)

        # Step 6: Apply the same filter overrides to each destination view.
        applied_count = 0
        skipped_count = 0

        for index, source_filter in enumerate(selected_filters):
            source_filter_id = source_filter.Id
            copied_filter_id = copied_filter_ids[index]
            filter_overrides = source_view.GetFilterOverrides(source_filter_id)

            for destination_view in selected_destination_views:
                try:
                    destination_view.SetFilterOverrides(
                        copied_filter_id,
                        filter_overrides
                    )
                    applied_count += 1
                except Exception as error:
                    skipped_count += 1
                    logger.warning(
                        "Could not apply filter \"{0}\" to view \"{1}\". Error: {2}"
                        .format(source_filter.Name, destination_view.Name, error)
                    )

    forms.alert(
        "Process completed.\n\n"
        "Filters copied: {0}\n"
        "Overrides applied: {1}\n"
        "Skipped applications: {2}".format(
            len(copied_filter_ids),
            applied_count,
            skipped_count
        )
    )


main()