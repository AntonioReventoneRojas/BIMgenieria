# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Diagrama\nUnifilar"
__doc__ = """ 
====== How to =====
Selecciona una schedule válida del proyecto y el script escribirá
los datos de la tabla en los Detail Components que tengan el parámetro
"E_Circuit TAG" coincidente.

====== Parameters =====
- E_Circuit TAG
- Parámetros definidos en params_to_write

Author: Ing. Arq. Antonio Rojas
"""

__author__ = "Antonio Rojas & Isaac Manzano"

#========IMPORTS========
from pyrevit import revit, forms, DB, script
from Autodesk.Revit.DB import StorageType
import re

doc = revit.doc

#========CONFIGURACIÓN========
# Esquema de tipos esperados para castear los valores extraídos de la schedule.
schema = {
    'E_Circuit TAG': str,
    'E_MS': str,
    'E_SW': float,
    'E_SM': float,
    'E_DHI': int,
    'E_DWS': str,
    'E_WG': int,
    'E_DWG': str,
    'E_DPO': int,
    'E_ICC': float,
    'E_LT': int,
    'E_DIN': float,
    'E_DLN': float,
    'E_ZC': int,
    'E_DPV': float,
    'E_DEC': str,
    'E_DWT': float,
}

# Lista de parámetros que se escribirán en los Detail Components.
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
    """
    Obtiene todas las instancias de una categoría del documento activo.

    Args:
        ost_category (DB.BuiltInCategory): Categoría OST de Revit.
        doc (DB.Document, optional): Documento de Revit. Si no se envía,
            se usa el documento activo.

    Returns:
        list[DB.Element]: Lista de elementos instancia de esa categoría.
    """
    doc = doc or revit.doc

    if ost_category is None:
        return []

    collector = (
        DB.FilteredElementCollector(doc)
        .OfCategory(ost_category)
        .WhereElementIsNotElementType()
    )

    return list(collector.ToElements())


def get_param_value_by_name(elem, param_name):
    """
    Obtiene el valor de un parámetro por nombre según su StorageType.

    Args:
        elem (DB.Element): Elemento de Revit.
        param_name (str): Nombre del parámetro.

    Returns:
        any: Valor del parámetro en su tipo correspondiente, o None si no existe.
    """
    param = elem.LookupParameter(param_name)
    if not param:
        return None

    storage_type = param.StorageType

    if storage_type == StorageType.String:
        return param.AsString()

    elif storage_type == StorageType.Double:
        # Devuelve el valor en unidades internas de Revit.
        return param.AsDouble()

    elif storage_type == StorageType.Integer:
        return param.AsInteger()

    elif storage_type == StorageType.ElementId:
        return param.AsElementId()

    return None


def get_project_schedules(doc):
    """
    Obtiene las schedules válidas del proyecto, excluyendo:
    - Revision schedules
    - Internal keynote schedules
    - Keynote legends

    Args:
        doc (DB.Document): Documento activo de Revit.

    Returns:
        list[DB.ViewSchedule]: Lista de schedules válidas ordenadas por nombre.
    """
    schedules = []
    views = DB.FilteredElementCollector(doc).OfClass(DB.View).ToElements()

    for view in views:
        if isinstance(view, DB.ViewSchedule) and not view.IsTemplate:
            is_revision = view.IsTitleblockRevisionSchedule
            is_internal_keynote = view.IsInternalKeynoteSchedule
            is_keynote_legend = False

            try:
                is_keynote_legend = (
                    view.Definition.CategoryId.IntegerValue ==
                    int(DB.BuiltInCategory.OST_KeynoteTags)
                )
            except Exception:
                is_keynote_legend = False

            if not (is_revision or is_internal_keynote or is_keynote_legend):
                schedules.append(view)

    schedules.sort(key=lambda x: x.Name)
    return schedules


def get_schedule_raw_data(schedule):
    """
    Extrae el contenido crudo de la sección Body de una schedule.

    Args:
        schedule (DB.ViewSchedule): Schedule seleccionada.

    Returns:
        list[list[str]]: Tabla 2D con el texto de cada celda.
    """
    data = []
    table_data = schedule.GetTableData()
    body = table_data.GetSectionData(DB.SectionType.Body)

    first_row = body.FirstRowNumber
    last_row = body.LastRowNumber
    first_col = body.FirstColumnNumber
    last_col = body.LastColumnNumber

    for row in range(first_row, last_row + 1):
        row_data = []

        for col in range(first_col, last_col + 1):
            try:
                cell_text = schedule.GetCellText(DB.SectionType.Body, row, col)
                cell_text = cell_text.strip() if cell_text else ""
            except Exception:
                cell_text = ""

            row_data.append(cell_text)

        data.append(row_data)

    return data


def clean_schedule_2d(data):
    """
    Limpia la tabla 2D removiendo:
    - filas completamente vacías
    - filas sin valor en la columna 'E_Circuit TAG'

    También normaliza la longitud de cada fila para que coincida
    con la cantidad de columnas del encabezado.

    Args:
        data (list[list[str]]): Tabla cruda extraída de la schedule.

    Returns:
        tuple:
            cleaned_data (list[list[str]]): Tabla limpia conservando encabezado.
            ignored_rows (int): Cantidad de filas ignoradas.
    """
    if not data or len(data) < 2:
        return [], 0

    headers = data[0]

    if "E_Circuit TAG" not in headers:
        forms.alert(msg="No se encontró la columna 'E_Circuit TAG'")
        script.exit()

    tag_index = headers.index("E_Circuit TAG")

    cleaned_data = [headers]
    ignored_rows = 0

    for row in data[1:]:
        # Normaliza la longitud de la fila por seguridad.
        row = row + [""] * (len(headers) - len(row))

        # Ignora filas completamente vacías.
        if not any(cell.strip() for cell in row):
            ignored_rows += 1
            continue

        tag_value = row[tag_index].strip() if row[tag_index] else ""

        # Ignora filas sin Circuit Tag.
        if not tag_value:
            ignored_rows += 1
            continue

        cleaned_data.append(row)

    return cleaned_data, ignored_rows


def cast_value(value, to_type):
    """
    Convierte un valor de texto al tipo esperado definido en el schema.

    Reglas:
    - str   -> devuelve texto limpio
    - int   -> intenta extraer el número y convertirlo a entero
    - float -> intenta extraer el número y convertirlo a flotante
    - bool  -> interpreta variantes comunes de verdadero/falso

    Args:
        value (any): Valor original.
        to_type (type): Tipo esperado.

    Returns:
        any: Valor convertido o None si no se pudo convertir.
    """
    if value is None or value == "":
        return None

    text = str(value).strip()

    if to_type == str:
        return text

    if to_type in (int, float):
        match = re.match(r'^[-+]?\d*\.?\d+\s*[A-Za-z]*$', text)
        if not match:
            return None

        number = re.search(r'[-+]?\d*\.?\d+', text).group()

        if to_type == int:
            return int(float(number))

        return float(number)

    if to_type == bool:
        low = text.lower()

        if low in ("true", "1", "yes", "y", "si", "sí"):
            return True

        if low in ("false", "0", "no", "n"):
            return False

        return None

    return text


def build_ckt_dict(data, schema, key_column):
    """
    Construye un diccionario usando una columna como llave principal.

    Ejemplo de salida:
    {
        "TAG-01": {
            "E_DHI": 1,
            "E_DWG": "X",
            ...
        }
    }

    Args:
        data (list[list]): Tabla 2D con encabezados.
        schema (dict): Diccionario con tipos esperados.
        key_column (str): Nombre de la columna que será la llave.

    Returns:
        dict: Diccionario indexado por el valor de key_column.
    """
    headers = data[0]
    rows = data[1:]

    result = {}

    for row in rows:
        row_dict = {
            header: cast_value(value, schema.get(header, str))
            for header, value in zip(headers, row)
        }

        key = row_dict[key_column]
        row_dict.pop(key_column, None)

        result[key] = row_dict

    return result


def set_param_value_by_name(element, param_name, value):
    """
    Escribe un valor en un parámetro del elemento según su StorageType.

    Restricciones:
    - No escribe si el parámetro no existe.
    - No escribe si el parámetro es ReadOnly.
    - No escribe si el valor es None.

    Args:
        element (DB.Element): Elemento de Revit.
        param_name (str): Nombre del parámetro.
        value (any): Valor a escribir.

    Returns:
        bool: True si se escribió correctamente, False si no.
    """
    param = element.LookupParameter(param_name)
    if not param:
        return False

    if param.IsReadOnly:
        return False

    if value is None:
        return False

    storage_type = param.StorageType

    try:
        if storage_type == DB.StorageType.String:
            param.Set(str(value))

        elif storage_type == DB.StorageType.Double:
            param.Set(float(value))

        elif storage_type == DB.StorageType.Integer:
            param.Set(int(value))

        else:
            return False

        return True

    except:
        return False


#========MAIN FUNCTION========
def main():
    # Obtener todas las schedules válidas del proyecto.
    schedules = get_project_schedules(doc)
    if not schedules:
        forms.alert(
            "No se encontraron schedules válidas en el proyecto.",
            exitscript=True
        )

    # Crear diccionario para seleccionar schedule por nombre.
    schedule_dict = {u"{}".format(s.Name): s for s in schedules}

    selected_name = forms.SelectFromList.show(
        sorted(schedule_dict.keys()),
        title="Selecciona una Schedule",
        multiselect=False,
        button_name="Exportar CSV"
    )

    # Si el usuario cancela la selección.
    if not selected_name:
        print("La schedule seleccionada no contiene datos para exportar.")
        script.exit()

    # Obtener la schedule elegida.
    selected_schedule = schedule_dict[selected_name]

    # Extraer datos crudos de la tabla.
    data = get_schedule_raw_data(selected_schedule)
    if not data:
        forms.alert(
            "La schedule seleccionada no contiene datos para exportar.",
            exitscript=True
        )

    # Limpiar tabla y construir diccionario por Circuit Tag.
    data_clean, ignored_data = clean_schedule_2d(data)
    dict_ckt_clean = build_ckt_dict(data_clean, schema, "E_Circuit TAG")

    # Obtener todos los Detail Components del proyecto.
    detail_items = get_all_instances_by_category(
        DB.BuiltInCategory.OST_DetailComponents
    )

    # Filtrar solo los elementos que sí tienen valor en "E_Circuit TAG".
    filtered_detail_items = []
    for detail_item in detail_items:
        tag = get_param_value_by_name(detail_item, "E_Circuit TAG")
        if tag:
            filtered_detail_items.append((detail_item, tag))

    # Variables de control/debug.
    not_found = []
    written_tags = set()
    errors = []

    # Escribir parámetros dentro de una transacción.
    with revit.Transaction("Write schedule data to detail items"):
        for element, tag in filtered_detail_items:

            # Si el tag del elemento no existe en la tabla, se registra.
            if tag not in dict_ckt_clean:
                not_found.append(tag)
                continue

            tag_data = dict_ckt_clean[tag]
            wrote_something = False

            # Escribir todos los parámetros configurados.
            for param_name in params_to_write:
                value = tag_data.get(param_name)

                try:
                    ok = set_param_value_by_name(element, param_name, value)
                    if ok:
                        wrote_something = True

                except Exception as ex:
                    errors.append(
                        "Tag: {} | Param: {} | Error: {}".format(
                            tag, param_name, ex
                        )
                    )

            # Si al menos un parámetro fue escrito correctamente,
            # se guarda el tag como escrito.
            if wrote_something:
                written_tags.add(tag)

    # =========================
    #    REPORTE FINAL
    # =========================
    print("-" * 100)
    print("Cantidad de tags escritos: {}".format(len(written_tags)))

    print("Tags escritos:")
    for tag in sorted(written_tags):
        print(tag)

    print("-" * 100)
    print("Tags no encontrados:")
    for tag in sorted(set(not_found)):
        print(tag)

    print("-" * 100)
    print("Errores:")
    for err in errors:
        print(err)


main()