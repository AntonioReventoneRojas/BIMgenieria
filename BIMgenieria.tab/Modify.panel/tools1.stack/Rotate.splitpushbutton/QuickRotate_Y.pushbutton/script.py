# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Y Axis"
__doc__ = """ 
Gira los elementos seleccionados alrededor del eje seleccionado.
====== How to =====
Selecciona uno o varios elementos en el modelo y ejecuta el script.

Author: Ing. Arq. Antonio Rojas
"""
#========IMPORTS========
import math
from pyrevit import revit, forms, script      
from Autodesk.Revit.DB import (
    Line,
    XYZ,
    ElementTransformUtils,
    Transaction
)

#========MAIN SCRIPT========

# --- Definir documento y UI document ---
doc = revit.doc
uidoc = revit.uidoc

# --- Parámetros de usuario ---
grados = 90      # Ángulo en grados
basis_map = {
    "X Axis": XYZ.BasisX,
    "Y Axis": XYZ.BasisY,
    "Z Axis": XYZ.BasisZ
}

selected_axis = forms.CommandSwitchWindow.show(
    list(basis_map.keys()),
    title="Selecciona el eje de rotación"
)

# Si no hay selección, salimos
if not selected_axis:
    script.exit()

# Aquí sí buscamos en basis_map usando la clave exacta que devolvió el diálogo
basis_vec = basis_map.get(selected_axis, XYZ.BasisZ)

# --- Conversión a radianes ---
angulo_rad = math.radians(grados)

# --- Obtener selección actual ---
sel_ids = uidoc.Selection.GetElementIds()
if not sel_ids:
    forms.alert("No hay elementos seleccionados.")



# --- Iniciar transacción y rotar ---
t = Transaction(doc, "Rotar selección alrededor de Z")
t.Start()
for el_id in sel_ids:
    el = doc.GetElement(el_id)
    # Punto de pivote (origin)
    try:
        origin = el.GetTransform().Origin
    except:
        # Si no tiene Transform, usar centro de su BoundingBox en la vista activa
        bb = el.get_BoundingBox(doc.ActiveView)
        origin = (bb.Min + bb.Max) / 2
    # Definir línea de eje Z en ese origen
    axis_line = Line.CreateBound(origin, origin + basis_vec)
    # Rotar el elemento
    ElementTransformUtils.RotateElement(doc, el_id, axis_line, angulo_rad)
t.Commit()
