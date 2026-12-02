# -*- coding: utf-8 -*-
from pyrevit import forms
from pyrevit import revit, DB
from rpw import db
import sys

# Documento activo
doc = __revit__.ActiveUIDocument.Document

# Crear un colector para todos los circuitos eléctricos
collector = DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_ElectricalCircuit).WhereElementIsNotElementType()

# Diccionario para agrupar por panel
circuits_by_panel = {}

for c in collector:
    # Verificar si el tipo es "Fire Alarm"
    circuit = db.Element(c)
    circuit_type_param = circuit.parameters["System Type"].value_string
    if circuit_type_param == "Power":
        # Obtener parámetros de panel y número de circuito
        panel_name = circuit.parameters["Panel"].value 
        circuit_number = circuit.parameters["Circuit Number"].value 
        print("{} - {}".format(panel_name , circuit_number))

        # panel_name = panel_param.AsString() if panel_param else "Sin Panel"
        # circuit_number = number_param.AsString() if number_param else "Sin Número"

        # Agrupar por panel
        if panel_name not in circuits_by_panel:
            circuits_by_panel[panel_name] = []
        circuits_by_panel[panel_name].append(circuit_number)

# Mostrar resultados con SelectFromList
if circuits_by_panel:
    forms.SelectFromList.show(
        circuits_by_panel,
        title='Circuitos Fire Alarm por Panel',
        group_selector_title='Selecciona un Panel:',
        multiselect=True
    )
else:
    forms.alert("No se encontraron circuitos de tipo Power en el modelo.", title="Sin resultados")
