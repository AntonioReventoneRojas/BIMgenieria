# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Load Classification"
__doc__ = """ 
====== How to =====
Busca todos los elementos que tengan un valor en Load Classification.
Los ordena por Load Classification, Family y Type.
Muestra el total de instancias por Type.
====== Parameters =====
Load Classification
Author: Ing. Arq. Antonio Rojas
"""


#========IMPORTS========
from Autodesk.Revit.DB import *

#pyRevit
from pyrevit import forms, script

#.NET Imports
import clr
clr.AddReference('System')
from System.Collections.Generic import List

#========VARIABLES========
doc    = __revit__.ActiveUIDocument.Document
uidoc  = __revit__.ActiveUIDocument
app    = __revit__.Application
output = script.get_output()


#========UTILITY FUNCTIONS========


#========MAIN FUNCTION========

elements = FilteredElementCollector(doc)\
    .WhereElementIsNotElementType()\
    .ToElements()

data = {}

for el in elements:

    param = el.LookupParameter("Load Classification")

    if not param:
        continue

    # Intentar obtener el valor
    load_class = ""

    try:
        load_class = param.AsString()
    except:
        pass

    if not load_class:
        try:
            load_class = param.AsValueString()
        except:
            pass

    if not load_class:
        continue

    load_class = load_class.strip()

    if not load_class:
        continue

    # Obtener tipo
    type_id = el.GetTypeId()

    if type_id == ElementId.InvalidElementId:
        continue

    type_el = doc.GetElement(type_id)

    if not type_el:
        continue

    # Family
    family = ""

    try:
        family = type_el.FamilyName
    except:
        pass

    if not family:
        try:
            family = type_el.Family.Name
        except:
            pass

    # Type
    type_name = ""

    try:
        type_name = type_el.get_Parameter(
            BuiltInParameter.SYMBOL_NAME_PARAM
        ).AsString()
    except:
        pass

    if not type_name:
        try:
            type_name = type_el.Name
        except:
            type_name = ""

    key = (
        load_class,
        family or "",
        type_name or ""
    )

    if key not in data:
        data[key] = 0

    data[key] += 1


# -------------------------------------------------------------
# TABLA
# -------------------------------------------------------------

rows = []

for key in sorted(
        data.keys(),
        key=lambda x: (
            x[0].lower(),
            x[1].lower(),
            x[2].lower()
        )):

    rows.append([
        key[0],
        key[1],
        key[2],
        data[key]
    ])


# -------------------------------------------------------------
# RESULTADO
# -------------------------------------------------------------

if rows:

    output.print_table(
        table_data=rows,
        title="Load Classification Summary",
        columns=[
            "Load Class",
            "Family",
            "Type",
            "Total"
        ],
        formats=[
            "",
            "",
            "",
            "{}"
        ]
    )

    print("")
    print("Total de instancias: {}".format(sum(data.values())))
    print("Total de combinaciones Load Class / Family / Type: {}".format(len(rows)))

else:

    print("NO SE ENCONTRARON ELEMENTOS CON LOAD CLASSIFICATION.")
    print("")
    print("Posibles causas:")
    print("1. El parámetro 'Load Classification' no existe en los elementos.")
    print("2. El parámetro existe pero está vacío.")
    print("3. El nombre del parámetro es diferente en este modelo.")