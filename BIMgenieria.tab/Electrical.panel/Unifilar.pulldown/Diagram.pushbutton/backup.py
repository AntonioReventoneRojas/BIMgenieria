# -*- coding: utf-8 -*-
__title__= "Diagrama\nUnifilar" 
__doc__= """
Autors: Ing. Arq. Antonio Rojas
Ing. Arq. Isaac Manzano
"""

# pyRevit Extra MetaTags (optional)
__author__= "Antonio Rojas & Isaac Manzano"

#Imports
import sys
import os
from pyrevit import revit,  forms
from pyrevit.interop import xl
from Autodesk.Revit.DB import *
from Autodesk.Revit.DB.Electrical import ElectricalSystem
from electrical.formulas import *

#Variables Globales

doc = revit.doc




ckt_params = {
    "circuit_tag": "E_Circuit TAG",
    "circuit_number": "Circuit Number",
    "load_name": "Load Name", 
    "panel": "Panel",
    "system_type": "System Type",
    "num_poles": "Number of Poles",
    "rating": "Rating", 
    "frame": "Frame", 
    "voltage": "Voltage",
    "apparent_load": "Apparent Load",
    "apparent_current": "Apparent Current",
    "true_load": "True Load",
    "true_current": "True Current",
    "length" : "Length",
    "num_elements" : "Number of Elements",
    "switch_model" : "E_MS",
    "f_utilizacion":"E_FU",
    "f_agrupamiento" : "E_FA",
    "f_temperatura" : "E_FT",
    "hilos_x_fase" : "E_WF"
}

detail_item_params = {
    "circuit_tag": "E_Circuit TAG",
    "model_switch": "E_MS",  
    "switch_rate": "E_SW", 
    "switch_frame": "E_SM",
    "x": "E_DHI",
    "xxxxx_DWG": "E_DWG",       
    "xxxxx_DWS": "E_DWS",       
    "0.0_DPO": "E_DPO",       
    "xxxxx_DTU": "E_DTU",       
    "0.0_ICC": "E_ICC",       
    "0.0_DIN": "E_DIN",       
    "0.0_DLN": "E_DLN",       
    "0.0_DPV": "E_DPV",       
    "0": "E_DEC",
    "0.0_DWT": "E_DWT",       
    "1.0_CA": "E_CA"
}

calc_params = {}

detail_item_params = {}


#Funciones
def get_param_value_by_name(elem, param_name):
    p = elem.LookupParameter(param_name)
    if not p:
        return None
    
    st = p.StorageType

    if st == StorageType.String:
        return p.AsString()

    elif st == StorageType.Double:
         #Devuelve unidades internas (pies/decimales)
        return p.AsDouble() 

    elif st == StorageType.Integer:
        return p.AsInteger()

    elif st == StorageType.ElementId:
        # Devuelve el objeto ElementId, útil para obtener el nombre del tipo
        return p.AsElementId()
    
    return None


def is_power_system(circuit):
    """Valida si el circuito es de System Type Power."""
    #Convertimos a str el SystemType para comparar el objeto con un texto
    #Tenemos que realizarlo asi ya que sistem type no es un parametro es un objeto
    if str(circuit.SystemType) == "PowerCircuit":
        return True
    else:
        return False


def has_circuit_tag(element):
    tag = get_param_value_by_name(element, ckt_params["circuit_tag"])
    if tag : # Si tag no es None ni vacío
        return True
    else:
        return False
    
def get_parameters_of_element(elem):
    if not elem:
        print("No element input")
        return []
    
    print("\n>>> Parámetros del Elemento: {} [ID: {}]".format(elem.Name, elem.Id))
    # 2. Obtener la colección de parámetros ordenada (como en la UI de Revit)
    params = elem.GetOrderedParameters()
    for p in params:
        name = p.Definition.Name
        spec = p.Definition.GetDataType()
        value = get_param_value_by_name(elem, name)
        print("{} / {} / {}".format(name, value,spec.S))
    print("--- Fin del escaneo ---\n")

def write_to_xl(sheet_name, file_name, data):
    """
    Exporta un dict de dicts a Excel usando pyRevit.

    Args:
        sheet_name (str): Nombre de la hoja
        file_name (str): Nombre del archivo (sin o con .xlsx)
        data (dict): Estructura tipo:
            {
                "TAG-001": {"param1": val1, "param2": val2},
                ...
            }
    """

    # ---------------------------
    # 1. Validaciones básicas
    # ---------------------------
    if not data:
        forms.alert("No hay datos para exportar.", exitscript=True)

    # Asegurar extensión
    if not file_name.lower().endswith(".xlsx"):
        file_name += ".xlsx"

    # ---------------------------
    # 2. Seleccionar carpeta
    # ---------------------------
    folder = forms.pick_folder()

    if not folder:
        forms.alert("No se seleccionó carpeta.", exitscript=True)

    output_path = os.path.join(folder, file_name)

    # ---------------------------
    # 3. Determinar columnas
    # ---------------------------
    # Tomamos el primer elemento como referencia
    first_key = next(iter(data))
    columns = list(data[first_key].keys())

    # ⚠️ Riesgo: si otros dicts tienen keys distintas, se pierden datos
    # Alternativa más robusta (descomenta si lo necesitas):
    #
    # columns = set()
    # for item in data.values():
    #     columns.update(item.keys())
    # columns = list(columns)

    # ---------------------------
    # 4. Crear filas
    # ---------------------------
    rows = []

    # encabezados
    rows.append(columns)

    # datos
    for _, item_data in data.items():
        row = []
        for col in columns:
            val = item_data.get(col, "")
            if val is None:
                val = ""
            row.append(val)
        rows.append(row)

    # ---------------------------
    # 5. Estructura final
    # ---------------------------
    excel_data = {
        sheet_name: rows
    }

    # ---------------------------
    # 6. Exportar
    # ---------------------------
    xl.dump(output_path, excel_data)

    forms.alert("Archivo creado en:\n{}".format(output_path))


def normalize_circuit_data(circuit_data):
    """
    Agrega al diccionario valores convertidos a unidades de cálculo.
    """
    circuit_data["apparent_current_a"] = to_amperes(
        circuit_data.get("apparent_current")
    )

    circuit_data["voltage_v"] = to_volts(
        circuit_data.get("voltage")
    )

    return circuit_data



# =========================
# MAIN
# =========================

# Se recolectan todos los elementos de tipo Detail Items del documento
dt_items = (
    FilteredElementCollector(doc)
    .OfCategory(BuiltInCategory.OST_DetailComponents)
    .ToElements()
)

# Lista donde se almacenarán los detail items que pasen los filtros
filtered_dt_items = []

# Iterar sobre todos los detail items encontrados
for dt in dt_items:
    # Validar que:
    # 1. Tenga un "circuit tag"
    if has_circuit_tag(dt):
        # Si cumple se agrega a la lista filtrada
        filtered_dt_items.append(dt)

for dt in filtered_dt_items:
    get_parameters_of_element(dt)

# Se recolectan todos los elementos de tipo ElectricalSystem del documento
circuits = (
    FilteredElementCollector(doc)
    .OfClass(ElectricalSystem)
    .ToElements()
)

#Detener script si no hay ningún circuito
if len(circuits) == 0:
    print("No circuits fopund. Script stops")
    sys.exit()

# Lista donde se almacenarán los circuitos que pasen los filtros
filtered_circuits = []

# Iterar sobre todos los circuitos encontrados
for circuit in circuits:

    # Validar que:
    # 1. Sea un sistema de potencia
    # 2. Tenga un "circuit tag"
    if is_power_system(circuit) and has_circuit_tag(circuit):

        # Si cumple ambas condiciones, se agrega a la lista filtrada
        filtered_circuits.append(circuit)


# Diccionario final donde:
# Key   -> circuit_tag
# Value -> diccionario con todos los parámetros definidos en revit_params
circuits_dict = {}

# Iterar sobre los circuitos ya filtrados
for circuit in circuits:

    # Obtener el valor del parámetro que se usará como clave principal
    circuit_tag_value = get_param_value_by_name(
        circuit,
        ckt_params["circuit_tag"]
    )

    # Diccionario donde se guardarán los parámetros del circuito actual
    circuit_data = {}

    # Recorrer todos los parámetros definidos en revit_params
    # y guardarlos dinámicamente en el diccionario
    for key, param_name in ckt_params.items():
        circuit_data[key] = get_param_value_by_name(circuit, param_name)

    #Normalizar unidades
    #Voltage
    normalize_circuit_data()


    # Asignar el diccionario de datos al tag correspondiente
    circuits_dict[circuit_tag_value] = circuit_data

#Escribir resultados en excel
# write_to_xl("Datos","Diagrama Unifilar", circuits_dict)

in_nom = calculate_in_nominal(78, 45, 69, 78, 52)

print(in_nom)



# print("\n================= CIRCUITS DICTIONARY =================\n")

# # Iterar sobre cada circuito en el diccionario
# for tag, data in circuits_dict.items():

#     # Imprimir encabezado del circuito
#     print("\n\nCIRCUIT TAG: {}".format(tag))
#     print("-" * 50)

#     # Imprimir cada parámetro y su valor
#     for key, value in data.items():
#         print("  {}: {}".format(key, value))

#     print("\n")


