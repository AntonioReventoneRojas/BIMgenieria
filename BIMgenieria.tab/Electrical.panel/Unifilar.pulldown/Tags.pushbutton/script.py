# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Asignar TAG Circuitos"
__doc__ = """
====== How to =====
Asigna un TAG único a Electrical Circuits.

El usuario puede elegir entre:

1. Preselección
   Procesa únicamente los Electrical Circuits seleccionados.

2. Todo el proyecto
   Procesa todos los Electrical Circuits del modelo.

Formato del TAG:

Panel-12345

Ejemplo:

TABLERO PRINCIPAL-15478

====== Parameters =====
Panel               : Texto
E_Circuit TAG       : Texto

====== Categories =====
OST_ElectricalCircuit

Author: Ing. Arq. Antonio Rojas
"""


#========IMPORTS========
from Autodesk.Revit.DB import *

#pyRevit
from pyrevit import forms, script, revit

#.NET Imports
import clr
clr.AddReference('System')
from System.Collections.Generic import List

import random


#========VARIABLES========
doc    = __revit__.ActiveUIDocument.Document
uidoc  = __revit__.ActiveUIDocument
app    = __revit__.Application
output = script.get_output()


#========UTILITY FUNCTIONS========


#========MAIN FUNCTION========


#==============================================================================
# 1. COMMAND SWITCH
#==============================================================================
opcion = forms.CommandSwitchWindow.show(
    [
        "Preselección",
        "Todo el proyecto"
    ],
    message="¿Dónde deseas asignar los TAG de los circuitos?"
)

if not opcion:
    script.exit()


#==============================================================================
# 2. OBTENER LOS CIRCUITOS A PROCESAR
#==============================================================================

if opcion == "Preselección":

    selection_ids = uidoc.Selection.GetElementIds()

    if not selection_ids:
        forms.alert(
            "No existe ninguna preselección.\n\n"
            "Selecciona uno o varios Electrical Circuits "
            "y vuelve a ejecutar el comando.",
            title="Asignar TAG Circuitos"
        )
        script.exit()

    circuitos = []

    for element_id in selection_ids:

        element = doc.GetElement(element_id)

        if element is None:
            continue

        # Verificar que sea Electrical Circuit
        if element.Category is not None:

            if element.Category.Id == ElementId(
                    BuiltInCategory.OST_ElectricalCircuit):

                circuitos.append(element)

    if not circuitos:
        forms.alert(
            "La preselección no contiene Electrical Circuits.",
            title="Asignar TAG Circuitos"
        )
        script.exit()


else:

    circuitos = (
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_ElectricalCircuit)
        .WhereElementIsNotElementType()
        .ToElements()
    )

    if not circuitos:
        forms.alert(
            "No se encontraron Electrical Circuits en el proyecto.",
            title="Asignar TAG Circuitos"
        )
        script.exit()


#==============================================================================
# 3. OBTENER TODOS LOS TAG EXISTENTES EN EL MODELO
#
# IMPORTANTE:
# La búsqueda se hace sobre TODO el proyecto, independientemente de si
# estamos trabajando con preselección o con todo el proyecto.
#==============================================================================

todos_los_circuitos = (
    FilteredElementCollector(doc)
    .OfCategory(BuiltInCategory.OST_ElectricalCircuit)
    .WhereElementIsNotElementType()
    .ToElements()
)

tags_existentes = set()

for circuito in todos_los_circuitos:

    param_tag = circuito.LookupParameter("E_Circuit TAG")

    if param_tag is None:
        continue

    if param_tag.StorageType != StorageType.String:
        continue

    tag = param_tag.AsString()

    if tag:
        tag = tag.strip()

        if tag:
            tags_existentes.add(tag)


#==============================================================================
# 4. PROCESAR CIRCUITOS
#==============================================================================

asignados = 0
ya_tenian_tag = 0
sin_panel = 0
sin_parametro = 0
errores = []


with revit.Transaction("Asignar TAG Circuitos"):

    for circuito in circuitos:

        #----------------------------------------------------------------------
        # Parámetro TAG
        #----------------------------------------------------------------------
        param_tag = circuito.LookupParameter("E_Circuit TAG")

        if param_tag is None:
            sin_parametro += 1
            continue

        if param_tag.StorageType != StorageType.String:

            errores.append(
                "Circuito {}: E_Circuit TAG no es un parámetro String."
                .format(circuito.Id)
            )

            continue


        #----------------------------------------------------------------------
        # Si ya tiene TAG, conservarlo
        #----------------------------------------------------------------------
        tag_actual = param_tag.AsString()

        if tag_actual and tag_actual.strip():

            ya_tenian_tag += 1
            continue


        #----------------------------------------------------------------------
        # Parámetro Panel
        #----------------------------------------------------------------------
        param_panel = circuito.LookupParameter("Panel")

        if param_panel is None:

            sin_panel += 1

            errores.append(
                "Circuito {}: no existe el parámetro Panel."
                .format(circuito.Id)
            )

            continue


        panel = param_panel.AsString()

        if not panel:
            sin_panel += 1

            errores.append(
                "Circuito {}: Panel está vacío."
                .format(circuito.Id)
            )

            continue

        panel = panel.strip()

        if not panel:
            sin_panel += 1

            errores.append(
                "Circuito {}: Panel está vacío."
                .format(circuito.Id)
            )

            continue


        #----------------------------------------------------------------------
        # Generar un número de 5 dígitos
        #----------------------------------------------------------------------
        numero = random.randint(10000, 99999)

        nuevo_tag = "{}-{}".format(panel, numero)


        #----------------------------------------------------------------------
        # Verificar contra TODOS los TAG del modelo
        #
        # Si ya existe, generar otro número hasta encontrar uno libre.
        #----------------------------------------------------------------------
        while nuevo_tag in tags_existentes:

            numero = random.randint(10000, 99999)

            nuevo_tag = "{}-{}".format(panel, numero)


        #----------------------------------------------------------------------
        # Escribir TAG
        #----------------------------------------------------------------------
        try:

            param_tag.Set(nuevo_tag)

            # Registrar inmediatamente el nuevo TAG
            # para evitar duplicados durante esta misma ejecución.
            tags_existentes.add(nuevo_tag)

            asignados += 1

        except Exception as e:

            errores.append(
                "Circuito {}: {}"
                .format(circuito.Id, str(e))
            )


#==============================================================================
# 5. REPORTE
#==============================================================================

output.print_md("# Asignar TAG Circuitos")
output.print_md("")

output.print_md(
    "**Modo:** {}".format(opcion)
)

output.print_md(
    "**Circuitos procesados:** {}".format(len(circuitos))
)

output.print_md(
    "**TAG nuevos asignados:** {}".format(asignados)
)

output.print_md(
    "**Circuitos que ya tenían TAG:** {}".format(ya_tenian_tag)
)

output.print_md(
    "**Circuitos sin Panel:** {}".format(sin_panel)
)

output.print_md(
    "**Sin parámetro E_Circuit TAG:** {}".format(sin_parametro)
)

if errores:

    output.print_md("")
    output.print_md("## Incidencias")

    for error in errores:
        output.print_md("- {}".format(error))

else:

    output.print_md("")
    output.print_md("### ✓ Proceso completado correctamente")