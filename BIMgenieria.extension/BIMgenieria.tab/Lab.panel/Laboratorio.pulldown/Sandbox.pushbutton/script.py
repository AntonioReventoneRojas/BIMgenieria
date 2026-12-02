# -*- coding: utf-8 -*-
"""Asignar TAG único de 5 dígitos a circuitos eléctricos sin repetir."""

from Autodesk.Revit.DB import Electrical, FilteredElementCollector, BuiltInCategory
from Autodesk.Revit.DB import Transaction
from pyrevit import revit, DB
from random import randint
import sys

doc = revit.doc



# Obtener todos los circuitos eléctricos por categoría
circuits = FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_ElectricalCircuit)

# Diccionario para almacenar tags existentes
tags_existentes = set()

# Recopilar tags existentes del parámetro E_Circuit TAG
for circuit in circuits:
    tag = circuit.LookupParameter("E_Circuit TAG")
    if tag and tag.AsString():
        tags_existentes.add(tag.AsString())

# Recopilar datos de circuitos sin tag o para actualizar
circuitos_a_procesar = []
for circuit in circuits:
    panel_param = circuit.LookupParameter("Panel")
    tag_param = circuit.LookupParameter("E_Circuit TAG")
    
    if not panel_param or not tag_param:
        continue
    
    panel_name = panel_param.AsValueString()
    if not panel_name:
        panel_name = "NO_PANEL"
    
    # Si ya tiene tag válido (formato <Panel>_XXXXX) se respeta opcionalmente
    # Aquí se decide si reasignar o no. En este ejemplo REASIGNA todos.
    circuitos_a_procesar.append({
        "circuit": circuit,
        "panel_name": panel_name,
        "tag_param": tag_param
    })

#print("Procesando {} circuitos...".format(len(circuitos_a_procesar)))

# Generar nuevos tags
nuevos_tags = []
for circuito in circuitos_a_procesar:
    panel_name = circuito["panel_name"]
    while True:
        # Generar número random de 5 dígitos (10000 a 99999)
        num_random = randint(10000, 99999)
        nuevo_tag = "{}_{}".format(panel_name, num_random)
        
        # Verificar que no exista en tags anteriores ni en los que ya generamos hoy
        if nuevo_tag not in tags_existentes and nuevo_tag not in nuevos_tags:
            nuevos_tags.append(nuevo_tag)
            tags_existentes.add(nuevo_tag)
            break

# Transacción para escribir los tags
t = Transaction(doc, "Asignar Tags únicos E_Circuit TAG")
t.Start()

for i, circuito in enumerate(circuitos_a_procesar):
    nuevo_tag = nuevos_tags[i]
    tag_param = circuito["tag_param"]
    tag_param.Set(nuevo_tag)

t.Commit()

#print("\n✅ Tags asignados correctamente.")
#for i, circuito in enumerate(circuitos_a_procesar):
#    print("Circuito en panel {} → {}".format(
#        circuito["panel_name"], nuevos_tags[i]
#    ))