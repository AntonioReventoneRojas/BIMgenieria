# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Diagrama\nUnifilar"
__doc__ = """
====== How to =====
Selecciona una schedule válida del proyecto y el script escribirá
los datos de la tabla en los Detail Components que tengan el parámetro
"E_Circuit TAG" coincidente.

Los valores se toman directamente del texto visible de la Schedule
y se escriben con SetValueString(), permitiendo que Revit interprete
las unidades según las unidades/formato del proyecto.

====== Parameters =====
- E_Circuit TAG
- Parámetros definidos en params_to_write

Author: Ing. Arq. Antonio Rojas
"""

#========IMPORTS========
from Autodesk.Revit.DB import *

#pyRevit
from pyrevit import revit, forms, script

#.NET Imports
import clr
clr.AddReference('System')
from System.Collections.Generic import List

#========VARIABLES========
doc    = __revit__.ActiveUIDocument.Document
uidoc  = __revit__.ActiveUIDocument
app    = __revit__.Application
output = script.get_output()

#========CONFIGURACIÓN========

params_to_write = [
    "E_DHI",
    "E_DWG",
    "E_DWS",
    "E_DPO",
    "E_DTU",
    "E_ICC",
    "E_DIN",
    "E_DLN",
    "E_DPV",
    "E_DEC",
    "E_DWT",
    "E_MS",
    "E_SW",
    "E_SM"
]

#========UTILITY FUNCTIONS========

def get_all_instances_by_category(ost_category, doc=None):
    doc = doc or revit.doc

    collector = (
        FilteredElementCollector(doc)
        .OfCategory(ost_category)
        .WhereElementIsNotElementType()
    )

    return list(collector.ToElements())


def get_param_value_by_name(elem, param_name):
    param = elem.LookupParameter(param_name)

    if not param:
        return None

    try:
        if param.StorageType == StorageType.String:
            return param.AsString()

        elif param.StorageType == StorageType.Integer:
            return param.AsInteger()

        elif param.StorageType == StorageType.Double:
            return param.AsDouble()

        elif param.StorageType == StorageType.ElementId:
            return param.AsElementId()

    except Exception:
        return None

    return None


def get_project_schedules(doc):
    schedules = []

    views = (
        FilteredElementCollector(doc)
        .OfClass(View)
        .ToElements()
    )

    for view in views:

        if not isinstance(view, ViewSchedule):
            continue

        if view.IsTemplate:
            continue

        is_revision = view.IsTitleblockRevisionSchedule
        is_internal_keynote = view.IsInternalKeynoteSchedule

        is_keynote_legend = False

        try:
            is_keynote_legend = (
                view.Definition.CategoryId.IntegerValue
                == int(BuiltInCategory.OST_KeynoteTags)
            )
        except Exception:
            is_keynote_legend = False

        if not (
            is_revision
            or is_internal_keynote
            or is_keynote_legend
        ):
            schedules.append(view)

    schedules.sort(key=lambda x: x.Name)

    return schedules


def get_schedule_raw_data(schedule):
    """
    Obtiene exactamente el texto visible de cada celda
    de la sección Body de la Schedule.
    """

    data = []

    table_data = schedule.GetTableData()
    body = table_data.GetSectionData(SectionType.Body)

    first_row = body.FirstRowNumber
    last_row = body.LastRowNumber
    first_col = body.FirstColumnNumber
    last_col = body.LastColumnNumber

    for row in range(first_row, last_row + 1):

        row_data = []

        for col in range(first_col, last_col + 1):

            try:
                cell_text = schedule.GetCellText(
                    SectionType.Body,
                    row,
                    col
                )

                cell_text = cell_text.strip() if cell_text else ""

            except Exception:
                cell_text = ""

            row_data.append(cell_text)

        data.append(row_data)

    return data


def clean_schedule_2d(data):

    if not data or len(data) < 2:
        return [], 0

    headers = data[0]

    if "E_Circuit TAG" not in headers:
        forms.alert(
            "No se encontró la columna 'E_Circuit TAG'.",
            exitscript=True
        )

    tag_index = headers.index("E_Circuit TAG")

    cleaned_data = [headers]
    ignored_rows = 0

    for row in data[1:]:

        # Normalizar longitud
        row = row + [""] * (len(headers) - len(row))

        # Eliminar filas completamente vacías
        if not any(cell.strip() for cell in row):
            ignored_rows += 1
            continue

        tag_value = row[tag_index].strip() if row[tag_index] else ""

        # Eliminar filas sin TAG
        if not tag_value:
            ignored_rows += 1
            continue

        cleaned_data.append(row)

    return cleaned_data, ignored_rows


def build_ckt_dict(data, key_column):

    """
    Conserva TODOS los valores exactamente como texto
    provenientes de GetCellText().

    No convierte:
    - mm
    - cm
    - m
    - %
    - grados
    - números decimales
    - etc.
    """

    headers = data[0]
    rows = data[1:]

    result = {}

    for row in rows:

        row_dict = dict(zip(headers, row))

        key = row_dict.get(key_column, "")

        if not key:
            continue

        key = key.strip()

        row_dict.pop(key_column, None)

        result[key] = row_dict

    return result


def set_param_value_by_name(element, param_name, value):

    param = element.LookupParameter(param_name)

    if not param:
        return False

    if param.IsReadOnly:
        return False

    if value is None or value == "":
        return False

    try:

        # Texto
        if param.StorageType == StorageType.String:
            return param.Set(str(value))

        # Valores numéricos:
        # se escribe el texto visible de la Schedule.
        # Revit interpreta las unidades según el proyecto.
        elif (
            param.StorageType == StorageType.Double
            or param.StorageType == StorageType.Integer
        ):
            return param.SetValueString(str(value))

        return False

    except Exception as ex:

        print(
            "Error escribiendo {}: {}".format(
                param_name,
                ex
            )
        )

        return False


#========MAIN FUNCTION========

def main():

    #---------------------------------------------
    # 1. Obtener schedules
    #---------------------------------------------

    schedules = get_project_schedules(doc)

    if not schedules:
        forms.alert(
            "No se encontraron schedules válidas en el proyecto.",
            exitscript=True
        )

    schedule_dict = {
        u"{}".format(schedule.Name): schedule
        for schedule in schedules
    }

    selected_name = forms.SelectFromList.show(
        sorted(schedule_dict.keys()),
        title="Selecciona una Schedule",
        multiselect=False,
        button_name="Leer Schedule"
    )

    if not selected_name:
        script.exit()

    selected_schedule = schedule_dict[selected_name]

    #---------------------------------------------
    # 2. Leer Schedule
    #---------------------------------------------

    data = get_schedule_raw_data(selected_schedule)

    if not data:
        forms.alert(
            "La schedule seleccionada no contiene datos.",
            exitscript=True
        )

    #---------------------------------------------
    # 3. Limpiar Schedule
    #---------------------------------------------

    data_clean, ignored_data = clean_schedule_2d(data)

    #---------------------------------------------
    # 4. Crear diccionario
    #
    # IMPORTANTE:
    # Los valores permanecen como STRING.
    #---------------------------------------------

    dict_ckt_clean = build_ckt_dict(
        data_clean,
        "E_Circuit TAG"
    )

    #---------------------------------------------
    # 5. Obtener Detail Components
    #---------------------------------------------

    detail_items = get_all_instances_by_category(
        BuiltInCategory.OST_DetailComponents
    )

    filtered_detail_items = []

    for detail_item in detail_items:

        tag = get_param_value_by_name(
            detail_item,
            "E_Circuit TAG"
        )

        if tag:

            tag = str(tag).strip()

            filtered_detail_items.append(
                (detail_item, tag)
            )

    #---------------------------------------------
    # 6. Variables de control
    #---------------------------------------------

    not_found = []
    written_tags = set()
    errors = []

    #---------------------------------------------
    # 7. Escribir
    #---------------------------------------------

    with revit.Transaction(
        "Write schedule data to detail items"
    ):

        for element, tag in filtered_detail_items:

            # TAG no encontrado
            if tag not in dict_ckt_clean:

                not_found.append(tag)

                continue

            tag_data = dict_ckt_clean[tag]

            wrote_something = False

            #-----------------------------------------
            # Escribir cada parámetro
            #-----------------------------------------

            for param_name in params_to_write:

                value = tag_data.get(
                    param_name
                )

                if value is None or value == "":
                    continue

                try:

                    ok = set_param_value_by_name(
                        element,
                        param_name,
                        value
                    )

                    if ok:
                        wrote_something = True

                    else:
                        errors.append(
                            "Tag: {} | Param: {} | "
                            "No se pudo escribir | Valor: {}".format(
                                tag,
                                param_name,
                                value
                            )
                        )

                except Exception as ex:

                    errors.append(
                        "Tag: {} | Param: {} | "
                        "Valor: {} | Error: {}".format(
                            tag,
                            param_name,
                            value,
                            ex
                        )
                    )

            if wrote_something:
                written_tags.add(tag)

    #---------------------------------------------
    # 8. Reporte
    #---------------------------------------------

    print("-" * 100)

    print(
        "Cantidad de tags escritos: {}".format(
            len(written_tags)
        )
    )

    print("Tags escritos:")

    for tag in sorted(written_tags):
        print(tag)

    print("-" * 100)

    print(
        "Tags no encontrados: {}".format(
            len(set(not_found))
        )
    )

    for tag in sorted(set(not_found)):
        print(tag)

    print("-" * 100)

    print(
        "Errores: {}".format(
            len(errors)
        )
    )

    for err in errors:
        print(err)

    print("-" * 100)

    print(
        "Filas ignoradas de la Schedule: {}".format(
            ignored_data
        )
    )


main()