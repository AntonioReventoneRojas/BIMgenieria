# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Export NWC"
__doc__ = """ 
====== How to =====
1. Choose the export mode: Publication Set or Views.
2. Select the Publication Sets or Views to export.
3. Optionally type a base name. Leave it blank if not needed.
4. Select the destination folder.
5. The pyRevit output window opens once before the export starts.
6. The terminal stays visible and updates during the export process.
7. The script exports one NWC file per selected view.

====== Parameters =====
Exports selected Revit views to NWC files using NavisworksExportOptions.
Author: Ing. Arq. Antonio Rojas
"""



#========IMPORTS========
from Autodesk.Revit.DB import *

#pyRevit
from pyrevit import forms, script

#.NET Imports
import clr
clr.AddReference('System')
from System.Collections.Generic import List         # (Often Required For RevitAPI)

#Python Imports
import re
import time
from datetime import datetime

#========VARIABLES========
doc    = __revit__.ActiveUIDocument.Document #type:Document
uidoc  = __revit__.ActiveUIDocument
app    = __revit__.Application               # __revit__ is internal pyRevit variable
output = script.get_output()  

script_start_datetime = datetime.now()
script_start_time = time.time()

#========UTILITY FUNCTIONS========
def get_element_name(element):
    """Safely get Revit element name."""
    try:
        return element.Name
    except:
        return Element.Name.GetValue(element)


def clean_filename(text):
    """Remove invalid Windows filename characters."""
    if not text:
        return ""

    text = text.strip()
    text = re.sub(r'[\\/:*?"<>|]', "_", text)

    return text


def format_elapsed_time(seconds):
    """Format seconds as Hr:min:sec."""
    seconds = int(round(seconds))

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    return "{:02d}:{:02d}:{:02d}".format(hours, minutes, secs)


def format_datetime(dt_value):
    """Format datetime as readable time."""
    return dt_value.strftime("%Y-%m-%d %H:%M:%S")


def build_file_name(parts):
    """Build final file name using only non-empty parts."""
    clean_parts = []

    for part in parts:
        clean_part = clean_filename(part)
        if clean_part:
            clean_parts.append(clean_part)

    return "_".join(clean_parts)


#========MAIN FUNCTION========

# STEP 1:
# Ask the user which export mode should be used.
export_mode = forms.CommandSwitchWindow.show(
    ["Publication Set", "Views"],
    message="Select export mode"
)

if not export_mode:
    script.exit()


# STEP 2:
# Ask the user to select Publication Sets or Views depending on the selected mode.
# Both workflows fill the same list: views_to_export.
views_to_export = []

if export_mode == "Publication Set":

    # Collect all Publication Sets from the model.
    publication_sets = list(
        FilteredElementCollector(doc)
        .OfClass(ViewSheetSet)
        .WhereElementIsNotElementType()
    )

    publication_sets = sorted(publication_sets, key=lambda x: get_element_name(x))

    if not publication_sets:
        forms.alert(
            "No Publication Sets were found in this model.",
            exitscript=True
        )

    # Let the user select one or multiple Publication Sets.
    selected_sets = forms.SelectFromList.show(
        publication_sets,
        title="Select Publication Sets",
        name_attr="Name",
        button_name="Select",
        multiselect=True
    )

    if not selected_sets:
        script.exit()

    # Extract all printable views from the selected Publication Sets.
    for publication_set in selected_sets:
        set_name = get_element_name(publication_set)

        for view in publication_set.Views:
            if view and not view.IsTemplate and view.CanBePrinted:
                views_to_export.append([set_name, view])


elif export_mode == "Views":

    # Collect all printable non-template views from the model.
    all_views = list(
        FilteredElementCollector(doc)
        .OfClass(View)
        .WhereElementIsNotElementType()
    )

    available_views = []

    for view in all_views:
        if view and not view.IsTemplate and view.CanBePrinted:
            available_views.append(view)

    available_views = sorted(available_views, key=lambda x: get_element_name(x))

    if not available_views:
        forms.alert(
            "No available printable views were found in this model.",
            exitscript=True
        )

    # Let the user select one or multiple views.
    selected_views = forms.SelectFromList.show(
        available_views,
        title="Select Views",
        name_attr="Name",
        button_name="Select",
        multiselect=True
    )

    if not selected_views:
        script.exit()

    # Add selected views to the export list.
    for view in selected_views:
        views_to_export.append(["View", view])


# STEP 3:
# Stop the script if no valid views were collected.
if not views_to_export:
    forms.alert(
        "No valid views were selected for export.",
        exitscript=True
    )


# STEP 4:
# Ask for an optional base name.
# Empty text is allowed because the base name is optional.
base_name = forms.ask_for_string(
    default="",
    prompt="Optional base name for exported files.\nLeave it blank if not needed.",
    title="Optional Base Name"
)

# Cancel returns None.
# Empty string is accepted.
if base_name is None:
    script.exit()

base_name = clean_filename(base_name)


# STEP 5:
# Ask for the destination folder.
destination_folder = forms.pick_folder(
    title="Select destination folder"
)

if not destination_folder:
    script.exit()


# STEP 6:
# Show the pyRevit output window only once.
# This avoids opening multiple output windows.
# The terminal will stay visible because we do not self-destruct it or close it.
output.show()
output.set_title("NWC Export Progress")

# Hide the progress bar while the terminal header is being prepared.
output.hide_progress()

total_views = len(views_to_export)

output.print_md("# NWC Export Progress")
output.print_md("**Status:** Preparing export...")
output.print_md("**Script start time:** `{}`".format(format_datetime(script_start_datetime)))
output.print_md("**Export mode:** {}".format(export_mode))
output.print_md("**Destination folder:** `{}`".format(destination_folder))
output.print_md("**Total views to export:** {}".format(total_views))

if base_name:
    output.print_md("**Base name:** `{}`".format(base_name))
else:
    output.print_md("**Base name:** Not used")

output.print_md("---")


# STEP 7:
# Prepare Navisworks export options.
# ExportScope.View means every selected view will be exported individually.
try:
    nwc_options = NavisworksExportOptions()
    nwc_options.ExportScope = NavisworksExportScope.View
except Exception as ex:
    output.print_md("## Export stopped")
    output.print_md("Navisworks export options could not be created.")
    output.print_md("`{}`".format(str(ex)))
    output.print_md("The output window will remain visible.")
    script.exit()


# STEP 8:
# Start the progress bar and export each selected view.
# The progress bar is unhidden when the real export process starts.
output.unhide_progress()
output.update_progress(0, total_views)

output.print_md("## Export Started")
output.print_md("**Status:** Export process is running...")
output.print_md("---")

export_start_datetime = datetime.now()
export_start_time = time.time()

exported_data = []
error_data = []

for index, item in enumerate(views_to_export):

    source_name = item[0]
    view = item[1]
    view_name = get_element_name(view)

    # File naming logic:
    # Publication Set mode:
    #   BaseName_SetName_ViewName.nwc
    #
    # Views mode:
    #   BaseName_ViewName.nwc
    #
    # If base name is blank, it will be ignored.
    if export_mode == "Publication Set":
        file_name = build_file_name([base_name, source_name, view_name])
    else:
        file_name = build_file_name([base_name, view_name])

    # Update the same terminal before exporting the current view.
    output.print_md("### View {}/{}".format(index + 1, total_views))
    output.print_md("**Status:** Exporting view `{}`...".format(view_name))
    output.print_md("**Target file:** `{}`".format(file_name + ".nwc"))

    # Update progress at the start of this view.
    output.update_progress(index, total_views)

    view_start_datetime = datetime.now()
    view_start_time = time.time()

    try:
        # Set the current view as the export target.
        nwc_options.ViewId = view.Id

        # Export the current view.
        # Revit automatically adds the .nwc extension.
        doc.Export(destination_folder, file_name, nwc_options)

        view_end_datetime = datetime.now()
        view_end_time = time.time()
        elapsed_time = view_end_time - view_start_time
        elapsed_time_text = format_elapsed_time(elapsed_time)

        exported_data.append([
            index + 1,
            source_name,
            view_name,
            file_name + ".nwc",
            format_datetime(view_start_datetime),
            format_datetime(view_end_datetime),
            elapsed_time_text
        ])

        # Update terminal after successful export.
        output.print_md("**Status:** Completed view `{}`".format(view_name))
        output.print_md("**View start time:** `{}`".format(format_datetime(view_start_datetime)))
        output.print_md("**View end time:** `{}`".format(format_datetime(view_end_datetime)))
        output.print_md("**Elapsed time:** `{}`".format(elapsed_time_text))

    except Exception as ex:
        view_end_datetime = datetime.now()
        view_end_time = time.time()
        elapsed_time = view_end_time - view_start_time
        elapsed_time_text = format_elapsed_time(elapsed_time)

        error_data.append([
            index + 1,
            source_name,
            view_name,
            str(ex),
            format_datetime(view_start_datetime),
            format_datetime(view_end_datetime),
            elapsed_time_text
        ])

        # Update terminal if the current view fails.
        output.print_md("**Status:** Failed view `{}`".format(view_name))
        output.print_md("**View start time:** `{}`".format(format_datetime(view_start_datetime)))
        output.print_md("**View end time:** `{}`".format(format_datetime(view_end_datetime)))
        output.print_md("**Elapsed time:** `{}`".format(elapsed_time_text))
        output.print_md("**Error:** `{}`".format(str(ex)))

    # Update progress after finishing the current view.
    output.update_progress(index + 1, total_views)

    # Print current process status.
    output.print_md("**Progress:** {}/{} views processed.".format(index + 1, total_views))
    output.print_md("---")


# STEP 9:
# Finish the export process.
# The output terminal remains visible.
# The progress bar remains visible at 100%.
export_end_datetime = datetime.now()
export_end_time = time.time()

script_end_datetime = datetime.now()
script_end_time = time.time()

export_elapsed_time = export_end_time - export_start_time
script_elapsed_time = script_end_time - script_start_time

output.update_progress(total_views, total_views)
output.unhide_progress()

output.print_md("# NWC Export Completed")
output.print_md("**Final status:** Process completed.")
output.print_md("**Script start time:** `{}`".format(format_datetime(script_start_datetime)))
output.print_md("**Script end time:** `{}`".format(format_datetime(script_end_datetime)))
output.print_md("**Script total time:** `{}`".format(format_elapsed_time(script_elapsed_time)))
output.print_md("**Export start time:** `{}`".format(format_datetime(export_start_datetime)))
output.print_md("**Export end time:** `{}`".format(format_datetime(export_end_datetime)))
output.print_md("**Export total time:** `{}`".format(format_elapsed_time(export_elapsed_time)))
output.print_md("**Exported views:** {}".format(len(exported_data)))
output.print_md("**Errors:** {}".format(len(error_data)))
output.print_md("---")

if exported_data:
    output.print_table(
        table_data=exported_data,
        columns=[
            "#",
            "Source",
            "View",
            "File",
            "Start Time",
            "End Time",
            "Time Hr:min:sec"
        ],
        title="Exported Views"
    )

if error_data:
    output.print_table(
        table_data=error_data,
        columns=[
            "#",
            "Source",
            "View",
            "Error",
            "Start Time",
            "End Time",
            "Time Hr:min:sec"
        ],
        title="Export Errors"
    )

output.print_md("## Done")
output.print_md("The NWC export process has finished.")