# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Asignar\nTAG Circuitos"
__doc__ = """ 
====== How to Use =====
Este script asigna un TAG único de 5 dígitos a cada circuito eléctrico 
en el modelo de Revit.

El TAG se compone del nombre del Panel + "_" + 5 dígitos aleatorios.
Ejemplo: "Tablero Principal_15478"

====== Features =====
- Lee el parámetro "Panel" de cada circuito eléctrico
- Genera números aleatorios de 5 dígitos (10000 - 99999)
- Verifica unicidad contra tags existentes en el parámetro "E_Circuit TAG"
- Evita duplicados dentro de la misma ejecución
- Escribe el TAG generado en el parámetro "E_Circuit TAG"

====== Parameters Required =====
- Parámetro de proyecto: "Panel" (texto)
- Parámetro de proyecto: "E_Circuit TAG" (texto)

====== Categories =====
- Categoría: OST_ElectricalCircuit

Author: Ing. Arq. Antonio Rojas
"""

from pyrevit import revit, UI
from Autodesk.Revit.DB import StorageType

# Obtener el documento activo
doc = revit.doc
uidoc = revit.uidoc

# ============================================================================
# PASO 1: Obtener el circuito pre-seleccionado
# ============================================================================
# Obtener los IDs de los elementos seleccionados actualmente en Revit
selection_ids = uidoc.Selection.GetElementIds()

if not selection_ids:
    UI.TaskDialog.Show("Error", "Por favor, selecciona un circuito eléctrico antes de ejecutar el script.")
    sys.exit(0)  # Salir del script si no hay nada seleccionado

# Tomamos el primer elemento seleccionado (el circuito)
circuito = doc.GetElement(selection_ids[0])

# ============================================================================
# PASO 2: Leer el valor del parámetro 'E_Circuit TAG'
# ============================================================================
# Buscar el parámetro por su nombre
param_tag = circuito.LookupParameter("E_Circuit TAG")

if param_tag is None:
    UI.TaskDialog.Show("Error", "El elemento seleccionado no tiene el parámetro 'E_Circuit TAG'.")
    sys.exit(0)

# Verificar el tipo de almacenamiento y obtener el valor como string
if param_tag.StorageType == StorageType.String:
    tag_value = param_tag.AsString()
else:
    # Si por alguna razón no es String, lo convertimos de todas formas
    tag_value = param_tag.AsValueString()

if not tag_value:
    tag_value = ""  # Valor vacío si no hay nada

#print("Valor obtenido del circuito: {}".format(tag_value))

# ============================================================================
# PASO 3: Pedir al usuario que seleccione un nuevo elemento
# ============================================================================
try:
    # Usar la función de pyRevit para seleccionar un elemento
    from pyrevit.revit.selection import pick_element
    
    nuevo_elemento = pick_element("Selecciona el elemento donde quieres escribir el TAG:")
    
    if nuevo_elemento is None:
        UI.TaskDialog.Show("Info", "No se seleccionó ningún elemento. Script cancelado.")
        sys.exit(0)
        
except ImportError:
    # Fallback usando la API nativa de Revit si pick_element no está disponible
    from Autodesk.Revit.UI.Selection import ObjectType
    
    try:
        ref = uidoc.Selection.PickObject(ObjectType.Element, "Selecciona el elemento donde quieres escribir el TAG:")
        nuevo_elemento = doc.GetElement(ref.ElementId)
    except:
        # El usuario canceló la selección
        UI.TaskDialog.Show("Info", "Selección cancelada.")
        sys.exit(0)

# ============================================================================
# PASO 4: Escribir el valor en el parámetro del nuevo elemento
# ============================================================================
# Buscar el parámetro en el nuevo elemento
param_destino = nuevo_elemento.LookupParameter("E_Circuit TAG")

if param_destino is None:
    UI.TaskDialog.Show("Error", 
                       "El elemento seleccionado no tiene el parámetro 'E_Circuit TAG'.\n"
                       "No se puede escribir el valor.")
    sys.exit(0)

# Iniciar transacción para escribir el valor
with revit.Transaction("Escribir E_Circuit TAG"):
    try:
        if param_destino.StorageType == StorageType.String:
            param_destino.Set(tag_value)
        else:
            # Intentar establecer como string de todas formas
            param_destino.Set(tag_value)
        
        UI.TaskDialog.Show("Éxito", 
                           "Valor '{}' copiado correctamente al elemento seleccionado.".format(tag_value))
        #print("Valor escrito en el nuevo elemento: {}".format(tag_value))
        
    except Exception as e:
        UI.TaskDialog.Show("Error", "No se pudo escribir el valor: {}".format(str(e)))