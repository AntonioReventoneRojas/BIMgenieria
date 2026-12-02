# -*- coding: utf-8 -*-
__title__= "Transformer Derated" #Name of the button displayed in Revit UI
__doc__= """ 

""" #Description of the button displayed in Revit UI

# pyRevit Extra MetaTags (optional)
__author__= "Antonio Rojas"


# -*- coding: utf-8 -*-
from pyrevit import forms

import clr
clr.AddReference('PresentationFramework')
clr.AddReference('PresentationCore')

from System.Windows import Window
from System.Windows.Controls import TextBox
from System import Double, Int32

import os

# Tabla de datos
tableAltitud = [0.4, 0.0, 0.5, 0.5, 0.0]
tableTemperature = [[1.5, 1.5, 1.0, 1.0, 1.0], [1.0, 1.0, 0.75, 0.75, 0.75]]

# Cargar UI
xaml_path = os.path.join(os.path.dirname(__file__), 'form.xaml')
form = forms.WPFWindow(xaml_path)

def calcular(sender, args):
    try:
        # Obtener datos
        decimals = int(form.decimalsBox.Text)
        size = float(form.sizeBox.Text)
        cooling = int(form.coolingBox.Text)
        altitud = float(form.altitudBox.Text)
        temperature = float(form.temperatureBox.Text)

        # Validaciones
        flag = False
        if temperature < -30 or temperature > 50:
            temperature = 30
            flag = True
        if altitud < 1000:
            altitud = 1000
            flag = True

        # Actualizar UI si hubo cambios
        if flag:
            form.temperatureBox.Text = str(round(temperature, decimals-2))
            form.altitudBox.Text = str(round(altitud, decimals-2))

        # Cálculo de derating por temperatura
        if temperature < 30:
            auxtemp = 1
        elif temperature > 30:
            auxtemp = 0
        else:
            auxtemp = -1

        if auxtemp == -1:
            temperatureDerating = 100.0
        else:
            temperatureDerating = 100.0 - (temperature - 30) * tableTemperature[auxtemp][cooling]

        # Cálculo de derating por altitud
        altitudDerating = 100.0 - (altitud - 1000) / 100 * tableAltitud[cooling]

        # Resultado final
        derating = altitudDerating * temperatureDerating / 100.0
        sizeDerating = size * derating / 100.0

        # Mostrar resultados
        form.altitudDeratingBox.Text = str(round(altitudDerating, decimals))
        form.temperatureDeratingBox.Text = str(round(temperatureDerating, decimals))
        form.deratingBox.Text = str(round(derating, decimals))
        form.sizeDeratingBox.Text = str(round(sizeDerating, decimals))

    except Exception as e:
        forms.alert("Error: {}".format(e), title="Error")

form.calculateBtn.Click += calcular
form.ShowDialog()
