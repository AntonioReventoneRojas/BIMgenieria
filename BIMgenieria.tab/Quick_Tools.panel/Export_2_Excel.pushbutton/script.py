# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Schedules\nto Excel"
__doc__ = """ 
====== How to =====
Select one or multiple schedules from the project.
Then choose the export mode:
1. One file - one sheet
2. One file - multiple sheets
3. Separate files

====== Parameters =====
No parameters required.
Author: Ing. Arq. Antonio Rojas
"""



#========IMPORTS========
from Autodesk.Revit.DB import *

#pyRevit
from pyrevit import forms, script, revit
from pyrevit.forms import ProgressBar
from pyrevit.interop import xl

#.NET Imports
import clr
clr.AddReference('System')
from System.Collections.Generic import List         # (Often Required For RevitAPI)

# Python
import os
import re
import codecs
import tempfile

#========VARIABLES========
doc    = __revit__.ActiveUIDocument.Document #type:Document
uidoc  = __revit__.ActiveUIDocument
app    = __revit__.Application               # __revit__ is internal pyRevit variable
output = script.get_output()  

#========UTILITY FUNCTIONS========


#========MAIN FUNCTION========

#----------------------------------------------------------
# 1. Collect all schedules from the project
#----------------------------------------------------------
all_schedules = list(revit.query.get_all_schedules(doc))

if not all_schedules:
    forms.alert("No schedules were found in the project.", exitscript=True)

all_schedules = sorted(all_schedules, key=lambda x: x.Name)


#----------------------------------------------------------
# 2. Select schedules
#----------------------------------------------------------
selected_schedules = forms.SelectFromList.show(
    all_schedules,
    title="Select schedules to export",
    button_name="Export",
    width=600,
    multiselect=True,
    name_attr="Name"
)

if not selected_schedules:
    script.exit()


#----------------------------------------------------------
# 3. Choose export mode
#----------------------------------------------------------
mode_one_file_one_sheet = "One file - one sheet"
mode_one_file_multiple_sheets = "One file - multiple sheets"
mode_separate_files = "Separate files"

export_mode = forms.CommandSwitchWindow.show(
    [
        mode_one_file_one_sheet,
        mode_one_file_multiple_sheets,
        mode_separate_files
    ],
    message="How do you want to export the schedules?"
)

if not export_mode:
    script.exit()


#----------------------------------------------------------
# 4. Prepare destination
#----------------------------------------------------------
excel_path = None
folder_path = None
default_book_name = ""

if export_mode == mode_separate_files:
    folder_path = forms.pick_folder(title="Select destination folder")
    if not folder_path:
        script.exit()

else:
    # If only one schedule is selected, use the schedule name as the file name.
    # If multiple schedules are selected, ask the user for the Excel file name.
    if len(selected_schedules) == 1:
        default_book_name = selected_schedules[0].Name
    else:
        default_book_name = forms.ask_for_string(
            default="Schedules Export",
            prompt="Excel file name:",
            title="File Name"
        )

        if not default_book_name:
            script.exit()

    # Clean file name
    default_book_name = re.sub(r'[<>:"/\\|?*\[\]]', "_", default_book_name)
    default_book_name = default_book_name.strip().rstrip(".")

    if not default_book_name:
        default_book_name = "Schedules Export"

    excel_path = forms.save_file(
        file_ext="xlsx",
        default_name=default_book_name,
        title="Save Excel File"
    )

    if not excel_path:
        script.exit()

    if not excel_path.lower().endswith(".xlsx"):
        excel_path = excel_path + ".xlsx"


#----------------------------------------------------------
# 5. Export schedules to temporary TXT files and collect data
#----------------------------------------------------------
temp_folder = tempfile.gettempdir()

all_data = {}
one_sheet_data = []
exported_files = []
error_list = []
processed_count = 0
was_cancelled = False

max_value = len(selected_schedules)

with ProgressBar(title="Exporting schedules... {value} of {max_value}", cancellable=True) as pb:

    for counter, sched in enumerate(selected_schedules):

        if pb.cancelled:
            was_cancelled = True
            break

        pb.update_progress(counter, max_value)

        schedule_name = sched.Name

        safe_file_name = re.sub(r'[<>:"/\\|?*\[\]]', "_", schedule_name)
        safe_file_name = safe_file_name.strip().rstrip(".")

        if not safe_file_name:
            safe_file_name = "Schedule"

        safe_sheet_name = re.sub(r'[\[\]\:\*\?\/\\]', "_", schedule_name)
        safe_sheet_name = safe_sheet_name.strip()

        if not safe_sheet_name:
            safe_sheet_name = "Schedule"

        if len(safe_sheet_name) > 31:
            safe_sheet_name = safe_sheet_name[:31]

        temp_txt_name = "pyrevit_schedule_export_{}.txt".format(sched.Id.IntegerValue)
        temp_txt_path = os.path.join(temp_folder, temp_txt_name)

        if os.path.exists(temp_txt_path):
            try:
                os.remove(temp_txt_path)
            except:
                pass

        export_options = ViewScheduleExportOptions()

        try:
            export_options.FieldDelimiter = ExportFieldDelimiter.Tab
        except:
            try:
                export_options.FieldDelimiter = "\t"
            except:
                pass

        try:
            export_options.TextQualifier = ExportTextQualifier.DoubleQuote
        except:
            pass

        try:
            export_options.ColumnHeaders = ExportColumnHeaders.OneRow
        except:
            pass

        try:
            export_options.Title = True
        except:
            pass

        try:
            sched.Export(temp_folder, temp_txt_name, export_options)
        except Exception as ex:
            error_list.append("{} | {}".format(schedule_name, ex))
            pb.update_progress(counter + 1, max_value)
            continue

        raw_text = None

        for enc in ["utf-16", "utf-8-sig", "utf-8", "latin-1"]:
            try:
                with codecs.open(temp_txt_path, "r", enc) as f:
                    raw_text = f.read()
                break
            except:
                raw_text = None

        if raw_text is None:
            try:
                with open(temp_txt_path, "r") as f:
                    raw_text = f.read()
            except Exception as ex:
                error_list.append("{} | Could not read temporary TXT file: {}".format(schedule_name, ex))
                pb.update_progress(counter + 1, max_value)
                continue

        rows = []

        for line in raw_text.splitlines():
            cells = line.split("\t")
            clean_cells = []

            for cell in cells:
                cell = cell.strip()

                if len(cell) >= 2 and cell[0] == '"' and cell[-1] == '"':
                    cell = cell[1:-1]
                    cell = cell.replace('""', '"')

                clean_cells.append(cell)

            rows.append(clean_cells)

        if not rows:
            rows = [["No data"]]

        try:
            os.remove(temp_txt_path)
        except:
            pass

        #--------------------------------------------------
        # Mode 1: One file, one sheet
        # All schedules are placed in the same worksheet.
        #--------------------------------------------------
        if export_mode == mode_one_file_one_sheet:

            if len(selected_schedules) > 1:
                one_sheet_data.append([schedule_name])
                one_sheet_data.append([])

            for row in rows:
                one_sheet_data.append(row)

            if len(selected_schedules) > 1:
                one_sheet_data.append([])
                one_sheet_data.append([])

        #--------------------------------------------------
        # Mode 2: One file, multiple sheets
        # Each schedule becomes one worksheet.
        #--------------------------------------------------
        elif export_mode == mode_one_file_multiple_sheets:

            sheet_name = safe_sheet_name
            count = 1

            while sheet_name in all_data:
                suffix = "_{}".format(count)
                sheet_name = safe_sheet_name[:31 - len(suffix)] + suffix
                count += 1

            all_data[sheet_name] = rows

        #--------------------------------------------------
        # Mode 3: Separate files
        # Each schedule becomes its own Excel file.
        #--------------------------------------------------
        elif export_mode == mode_separate_files:

            xlsx_path = os.path.join(folder_path, safe_file_name + ".xlsx")
            sheet_name = safe_sheet_name

            try:
                xl.dump(xlsx_path, {sheet_name: rows})
                exported_files.append(xlsx_path)
            except Exception as ex:
                error_list.append("{} | {}".format(schedule_name, ex))

        processed_count += 1
        pb.update_progress(counter + 1, max_value)


#----------------------------------------------------------
# 6. Write Excel file depending on export mode
#----------------------------------------------------------
if not was_cancelled:

    if export_mode == mode_one_file_one_sheet:

        if len(selected_schedules) == 1:
            sheet_name = re.sub(r'[\[\]\:\*\?\/\\]', "_", selected_schedules[0].Name)
        else:
            sheet_name = default_book_name

        sheet_name = sheet_name.strip()

        if not sheet_name:
            sheet_name = "Schedules"

        if len(sheet_name) > 31:
            sheet_name = sheet_name[:31]

        try:
            xl.dump(excel_path, {sheet_name: one_sheet_data})
            exported_files.append(excel_path)
        except Exception as ex:
            error_list.append("Error writing Excel file | {}".format(ex))


    elif export_mode == mode_one_file_multiple_sheets:

        try:
            xl.dump(excel_path, all_data)
            exported_files.append(excel_path)
        except Exception as ex:
            error_list.append("Error writing Excel file | {}".format(ex))


#----------------------------------------------------------
# 7. Final report
#----------------------------------------------------------
# output.print_md("## Schedule Export Report")

# if was_cancelled:
    # output.print_md("### Process cancelled by user.")

# if exported_files:
    # output.print_md("### Exported files:")
    # for fpath in exported_files:
        # output.print_md("- `{}`".format(fpath))

# if error_list:
    # output.print_md("### Errors:")
    # for err in error_list:
        # output.print_md("- {}".format(err))

# if exported_files:
    # try:
        # script.show_file_in_explorer(exported_files[0])
    # except:
        # pass

# forms.alert(
    # "Process finished.\nSchedules processed: {}\nFiles exported: {}\nErrors: {}".format(
        # processed_count,
        # len(exported_files),
        # len(error_list)
    # ),
    # title="Export Schedules"
# )