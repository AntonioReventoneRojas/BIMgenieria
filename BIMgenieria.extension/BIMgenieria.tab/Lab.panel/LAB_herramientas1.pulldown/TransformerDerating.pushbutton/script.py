# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "3D Views by Scope Boxes"
__doc__ = """ 
====== How to =====
1. Ejecuta el script
2. Selecciona uno o varios Scope Boxes
3. Selecciona una vista 3D de referencia
4. El script duplicará la vista una vez por cada Scope Box
5. Asignará a cada nueva vista su Scope Box correspondiente

====== Parameters =====
- Scope Boxes seleccionados por el usuario
- Vista 3D base seleccionada por el usuario

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
from pyrevit import revit, DB, forms, script
from Autodesk.Revit.DB import (
    FilteredElementCollector,
    BuiltInCategory,
    BuiltInParameter,
    View3D,
    ViewDuplicateOption,
    ElementId
)

#========UTILITY FUNCTIONS========
def get_all_scope_boxes(doc):
    return sorted(
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_VolumeOfInterest)
        .WhereElementIsNotElementType()
        .ToElements(),
        key=lambda x: x.Name
    )


def get_all_3d_views(doc):
    views = []
    all_views = FilteredElementCollector(doc).OfClass(View3D).ToElements()

    for view in all_views:
        if view.IsTemplate:
            continue

        # Evitar la vista 3D interna del sistema si aplica
        try:
            if view.Name.startswith("{"):
                continue
        except:
            pass

        views.append(view)

    return sorted(views, key=lambda x: x.Name)


def ask_user_to_select_scope_boxes(scope_boxes):
    return forms.SelectFromList.show(
        scope_boxes,
        title='Select Scope Boxes',
        button_name='Select Scope Boxes',
        name_attr='Name',
        multiselect=True
    )


def ask_user_to_select_reference_3d_view(views_3d):
    return forms.SelectFromList.show(
        views_3d,
        title='Select Reference 3D View',
        button_name='Select 3D View',
        name_attr='Name',
        multiselect=False
    )


def duplicate_view(doc, source_view):
    new_view_id = source_view.Duplicate(ViewDuplicateOption.Duplicate)
    return doc.GetElement(new_view_id)


def set_scope_box_on_view(view, scope_box):
    param = view.get_Parameter(BuiltInParameter.VIEWER_VOLUME_OF_INTEREST_CROP)

    if not param:
        return False

    if param.IsReadOnly:
        return False

    param.Set(scope_box.Id)
    return True


def build_view_name(base_name, scope_box_name, used_names):
    candidate = "{} - {}".format(base_name, scope_box_name)

    if candidate not in used_names:
        used_names.add(candidate)
        return candidate

    index = 1
    while True:
        new_candidate = "{} - {} ({})".format(base_name, scope_box_name, index)
        if new_candidate not in used_names:
            used_names.add(new_candidate)
            return new_candidate
        index += 1


def get_all_view_names(doc):
    names = set()
    all_views = FilteredElementCollector(doc).OfClass(DB.View).ToElements()

    for view in all_views:
        try:
            names.add(view.Name)
        except:
            pass

    return names

#========MAIN FUNCTION========
def main():
    doc = revit.doc
    output = script.get_output()

    scope_boxes = get_all_scope_boxes(doc)
    if not scope_boxes:
        forms.alert("No scope boxes were found in this document.", exitscript=True)
        return

    selected_scope_boxes = ask_user_to_select_scope_boxes(scope_boxes)
    if not selected_scope_boxes:
        forms.alert("No scope boxes were selected.", exitscript=True)
        return

    views_3d = get_all_3d_views(doc)
    if not views_3d:
        forms.alert("No 3D views were found in this document.", exitscript=True)
        return

    reference_view = ask_user_to_select_reference_3d_view(views_3d)
    if not reference_view:
        forms.alert("No reference 3D view was selected.", exitscript=True)
        return

    used_names = get_all_view_names(doc)
    created_views = []
    failed_scope_boxes = []

    with revit.Transaction("Create 3D Views by Scope Boxes"):
        for scope_box in selected_scope_boxes:
            try:
                new_view = duplicate_view(doc, reference_view)

                new_name = build_view_name(reference_view.Name, scope_box.Name, used_names)
                new_view.Name = new_name

                success = set_scope_box_on_view(new_view, scope_box)

                if success:
                    created_views.append((new_view, scope_box))
                else:
                    failed_scope_boxes.append(scope_box.Name)

            except Exception as ex:
                failed_scope_boxes.append("{} | {}".format(scope_box.Name, str(ex)))

    print("Reference View: {}".format(reference_view.Name))
    print("Selected Scope Boxes: {}".format(len(selected_scope_boxes)))
    print("Created Views: {}".format(len(created_views)))

    if created_views:
        print("\n=== CREATED VIEWS ===")
        for view, scope_box in created_views:
            print("{} -> {}".format(view.Name, scope_box.Name))

    if failed_scope_boxes:
        print("\n=== FAILURES ===")
        for item in failed_scope_boxes:
            print(item)


if __name__ == "__main__":
    main()