# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Elementos en Schedule"
__doc__ = """ 
====== How to =====
Ejecutar desde una vista de Schedule activa.
El script lista los elementos visibles en el schedule activo.
Si encuentra instancias de Revit Link, intenta revisar el documento vinculado.

====== Parameters =====
No requiere parámetros.

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
from pyrevit import revit, DB, script
from Autodesk.Revit.DB import FilteredElementCollector, ViewSchedule, RevitLinkInstance, ElementId

#========UTILITY FUNCTIONS========
def get_element_category_name(element):
    """Devuelve el nombre de categoría o texto vacío si no existe."""
    if not element:
        return ""

    category = element.Category
    if not category:
        return ""

    return category.Name


def get_element_name(element):
    """Devuelve un nombre legible del elemento."""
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
    """Devuelve la categoría principal del schedule si existe."""
    try:
        category_id = schedule.Definition.CategoryId
        if category_id and category_id != ElementId.InvalidElementId:
            return category_id
    except Exception:
        pass

    return None


def collect_host_schedule_elements(doc, schedule):
    """Colecta elementos visibles en el schedule del documento host."""
    return list(
        FilteredElementCollector(doc, schedule.Id)
        .WhereElementIsNotElementType()
        .ToElements()
    )


def collect_link_elements_by_schedule_category(link_doc, category_id):
    """Colecta elementos del link usando la categoría del schedule."""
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
        output.print_md("La vista activa no es un Schedule.")
        return

    schedule = active_view
    schedule_category_id = get_schedule_category_id(schedule)

    host_elements = collect_host_schedule_elements(doc, schedule)
    all_elements = []

    output.print_md("### Schedule activo: `{}`".format(schedule.Name))
    output.print_md("Elementos encontrados en host: **{}**".format(len(host_elements)))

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
        title="Elementos recolectados",
        columns=["Origen", "Documento", "ElementId", "Categoría", "Nombre"]
    )

    output.print_md("### Total elementos listados: **{}**".format(len(all_elements)))


main()