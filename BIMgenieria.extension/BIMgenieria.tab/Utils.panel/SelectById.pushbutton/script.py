# -*- coding: utf-8 -*-
#========SCRIPT INFO========
"""Element Information Display Script
Gets element information and displays it with formatted output
"""
__title__ = "Element\nInfo"
__doc__ = """Display detailed information about currently selected Revit elements

====== How to Use =====
1- Select one or more elements in Revit.
2- Run the tool from pyRevit toolbar.
3- Review the formatted information displayed for each element.
4- Use individual linkify links to select specific elements.
5- Optionally select all processed elements in UI (if ASK_FOR_SELECTION = True).

====== Parameters Displayed =====
Name - Element name
ElementId - Unique element identifier
Category - Element category
Workset - Workset containing the element

====== Configuration =====
ASK_FOR_SELECTION - Flag to enable/disable final selection question

Author: Ing. Arq. Antonio Rojas
"""

#========IMPORTS========
from pyrevit import revit, DB
from pyrevit import script

#========CONFIGURATION========
doc = revit.doc
output = script.get_output()

ASK_FOR_SELECTION = True

#========FUNCTIONS========
def get_element_info(element):
    """Extract basic information from an element"""
    info = {}

    # Name
    try:
        if hasattr(element, 'Name') and element.Name:
            info['Name'] = element.Name
        else:
            info['Name'] = "N/A"
    except:
        info['Name'] = "N/A"

    # Element ID
    info['ElementId'] = str(element.Id.IntegerValue)

    # Category
    try:
        if element.Category:
            info['Category'] = element.Category.Name
        else:
            info['Category'] = "N/A"
    except:
        info['Category'] = "N/A"

    # Workset
    try:
        workset_id = element.WorksetId
        if workset_id != DB.WorksetId.InvalidWorksetId:
            workset_table = doc.GetWorksetTable()
            workset = workset_table.GetWorkset(workset_id)
            info['Workset'] = workset.Name
        else:
            info['Workset'] = "N/A"
    except:
        info['Workset'] = "N/A"

    return info


def print_element_info(element_info, element_id):
    """Print formatted element information using markdown"""
    output.print_md("---")
    output.print_md("#### Element ID: {}".format(element_info['ElementId']))

    for param, value in element_info.items():
        if param != 'ElementId':
            output.print_md(u"• **{}:** {}".format(param, value))

    output.print_md("**Element Link:** {}".format(output.linkify(element_id)))


def main():
    """Main function using current selection"""
    try:
        # Get current selection
        sel = revit.get_selection()
        selected_ids = list(sel.element_ids)

        if not selected_ids:
            output.print_md("❌ **Error:** No elements selected. Please select elements in Revit and run again.")
            return

        # Header
        output.print_md("# 📋 Element Information Report")
        output.print_md("**Total Selected Elements:** {}".format(len(selected_ids)))
        output.print_md("**Selected Element IDs:** {}".format(", ".join([str(eid.IntegerValue) for eid in selected_ids])))

        valid_element_ids = []

        for element_id in selected_ids:
            try:
                element = doc.GetElement(element_id)
                if element is None:
                    output.print_md("---")
                    output.print_md("⚠️ **Warning:** Element with ID `{}` not found!".format(element_id.IntegerValue))
                    continue

                element_info = get_element_info(element)
                valid_element_ids.append(element_id)

                print_element_info(element_info, element_id)

            except Exception as e:
                output.print_md("---")
                output.print_md("❌ **Error** processing Element ID `{}`: {}".format(
                    element_id.IntegerValue, str(e)
                ))

        # Summary
        if valid_element_ids:
            output.print_md("---")
            output.print_md("## 🎯 Summary")
            output.print_md("**Successfully processed:** {} elements".format(len(valid_element_ids)))
            output.print_md("**Select all processed elements:** {}".format(output.linkify(valid_element_ids)))

            if ASK_FOR_SELECTION:
                output.print_md("---")
                select_all = raw_input("Do you want to (re)select all these elements in the UI? (y/n): ").strip().lower()

                if select_all in ['y', 'yes']:
                    try:
                        revit.get_selection().set_to(valid_element_ids)
                        output.print_md("✅ **All elements have been selected in the UI!**")
                    except Exception as e:
                        output.print_md("❌ **Error selecting elements in UI:** {}".format(str(e)))
                elif select_all in ['n', 'no']:
                    output.print_md("ℹ️ **Elements not selected in UI.**")
                else:
                    output.print_md("⚠️ **Invalid response. Elements not selected in UI.**")
        else:
            output.print_md("---")
            output.print_md("❌ **No valid elements were processed.**")

    except KeyboardInterrupt:
        output.print_md("❌ **Operation cancelled by user.**")
    except Exception as e:
        output.print_md("❌ **Unexpected error:** {}".format(str(e)))


#========MAIN EXECUTION========
if __name__ == '__main__':
    main()
