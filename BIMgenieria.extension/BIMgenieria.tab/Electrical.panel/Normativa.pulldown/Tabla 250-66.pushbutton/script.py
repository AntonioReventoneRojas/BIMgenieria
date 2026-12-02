# -*- coding: utf-8 -*-
__title__= "Tabla 250-66" #Name of the button displayed in Revit UI
__doc__= """Conductor del electrodo de puesta a tierra para sistemas de corriente alterna

Fuente: NORMA Oficial Mexicana NOM-001-SEDE-2012, Instalaciones Eléctricas (utilización) 
""" #Description of the button displayed in Revit UI


#IMPORTS
#---------------------------------------------------------------
import os, sys, datetime                                    #Regular imports

import pyrevit.revit.db.query
from Autodesk.Revit.DB import *                             #Import DB Classes
from Autodesk.Revit.UI import *                             #Import UI Classes
from Autodesk.Revit.DB.Electrical import  *                 #Import discipline modules

#pyRevit Imports
from pyrevit import forms, revit, script

#.NET Imports
import clr
clr.AddReference('System')
from System.Collections.Generic import List
#List_example = List[ElementId]()

#VARIABLES
#---------------------------------------------------------------
doc     = __revit__.ActiveUIDocument.Document       #type: Document
uidoc   = __revit__.ActiveUIDocument                #type: UIDocument
from Autodesk.Revit.ApplicationServices import *
app     = __revit__.Application                     #type: Application
active_view = doc.ActiveView                        #Get current view
path_scrypt = os.path.dirname(__file__)             #Absolute path to folder where sript is ocated

#GLOBAL VARIABLES
output = script.get_output()

#FUNCTIONS
#---------------------------------------------------------------


#CLASSES
#---------------------------------------------------------------


#MAIN
#---------------------------------------------------------------
#CODE START HERE
output.set_width(840)
output.set_height(730)

output.print_md('#Tabla 250-66')
output.print_md("""###Conductor del electrodo de puesta a tierra para sistemas de corriente alterna""")
print("""Fuente: NORMA Oficial Mexicana NOM-001-SEDE-2012, Instalaciones Eléctricas (utilización) """)


# HTML de la tabla
table_html = """

<style type="text/css">
.tg  {border-collapse:collapse;border-spacing:0;}
.tg td{border-color:black;border-style:solid;border-width:1px;font-family:Arial, sans-serif;font-size:14px;
  overflow:hidden;padding:10px 5px;word-break:normal;}
.tg th{border-color:black;border-style:solid;border-width:1px;font-family:Arial, sans-serif;font-size:14px;
  font-weight:normal;overflow:hidden;padding:10px 5px;word-break:normal;}
.tg .tg-e7rt{background-color:#f2f2f2;border-color:#f2f2f2;font-family:"Lucida Console", Monaco, monospace !important;
  text-align:center;vertical-align:middle}
.tg .tg-j5g9{background-color:#ffffff;border-color:#ffffff;font-family:"Lucida Console", Monaco, monospace !important;
  text-align:center;vertical-align:middle}
.tg .tg-li8u{background-color:#233749;border-color:#c8c3bc;color:#ffffff;font-family:"Lucida Console", Monaco, monospace !important;
  font-weight:bold;text-align:center;vertical-align:middle}
@media screen and (max-width: 767px) {.tg {width: auto !important;}.tg col {width: auto !important;}.tg-wrap {overflow-x: auto;-webkit-overflow-scrolling: touch;}}</style>
<div class="tg-wrap"><table class="tg"><tbody>
  <tr>
    <td class="tg-li8u" colspan="4">   Tamaño del mayor conductor de entrada a la acometida o área equivalente<br>para conductores en paraleloa</td>
    <td class="tg-li8u" colspan="4">Tamaño del conductor al electrodo <br>de puesta a tierra</td>
  </tr>
  <tr>
    <td class="tg-li8u" colspan="2">Cobre</td>
    <td class="tg-li8u" colspan="2">Aluminio</td>
    <td class="tg-li8u" colspan="2">Cobre</td>
    <td class="tg-li8u" colspan="2">Aluminio</td>
  </tr>
  <tr>
    <td class="tg-li8u">mm2</td>
    <td class="tg-li8u">AWG o kcmil</td>
    <td class="tg-li8u">mm2</td>
    <td class="tg-li8u">AWG o kcmil</td>
    <td class="tg-li8u">mm2</td>
    <td class="tg-li8u">AWG o kcmil</td>
    <td class="tg-li8u">mm2</td>
    <td class="tg-li8u">AWG o kcmil</td>
  </tr>
  <tr>
    <td class="tg-e7rt">33.6 o menor</td>
    <td class="tg-e7rt">2 o menor</td>
    <td class="tg-e7rt">53.50 o menor</td>
    <td class="tg-e7rt">1/0 o menor</td>
    <td class="tg-e7rt">8.37</td>
    <td class="tg-e7rt">8</td>
    <td class="tg-e7rt">13.3</td>
    <td class="tg-e7rt">6</td>
  </tr>
  <tr>
    <td class="tg-j5g9">42.4 o 53.5</td>
    <td class="tg-j5g9">1 o 1/0</td>
    <td class="tg-j5g9">67.40 o 85.00</td>
    <td class="tg-j5g9">2/0 o 3/0</td>
    <td class="tg-j5g9">13.3</td>
    <td class="tg-j5g9">6</td>
    <td class="tg-j5g9">21.2</td>
    <td class="tg-j5g9">4</td>
  </tr>
  <tr>
    <td class="tg-e7rt">67.4 o 85.0</td>
    <td class="tg-e7rt">2/0 o 3/0</td>
    <td class="tg-e7rt">107 o 127</td>
    <td class="tg-e7rt">4/0 o 250</td>
    <td class="tg-e7rt">21.2</td>
    <td class="tg-e7rt">4</td>
    <td class="tg-e7rt">33.6</td>
    <td class="tg-e7rt">2</td>
  </tr>
  <tr>
    <td class="tg-j5g9">Más de 85.0 a 177</td>
    <td class="tg-j5g9">Más de 3/0 a   350</td>
    <td class="tg-j5g9">Más de 127 a   253</td>
    <td class="tg-j5g9">Más de 250 a   500</td>
    <td class="tg-j5g9">33.6</td>
    <td class="tg-j5g9">2</td>
    <td class="tg-j5g9">53.5</td>
    <td class="tg-j5g9">1/0</td>
  </tr>
  <tr>
    <td class="tg-e7rt">Más de 177 a 304</td>
    <td class="tg-e7rt">Más de 350 a 600</td>
    <td class="tg-e7rt">Más de 253 a 456</td>
    <td class="tg-e7rt">Más de 500 a 900</td>
    <td class="tg-e7rt">53.5</td>
    <td class="tg-e7rt">1/0</td>
    <td class="tg-e7rt">85</td>
    <td class="tg-e7rt">3/0</td>
  </tr>
  <tr>
    <td class="tg-j5g9">Más de 304 a 557.38</td>
    <td class="tg-j5g9">Más de 600 a 1100</td>
    <td class="tg-j5g9">Más de 456 a   887</td>
    <td class="tg-j5g9">Más de 900 a 1750</td>
    <td class="tg-j5g9">67.4</td>
    <td class="tg-j5g9">2/0</td>
    <td class="tg-j5g9">107</td>
    <td class="tg-j5g9">4/0</td>
  </tr>
  <tr>
    <td class="tg-e7rt">Más de 557.38</td>
    <td class="tg-e7rt">Más de 1100</td>
    <td class="tg-e7rt">Más de 887</td>
    <td class="tg-e7rt">Más de 1750</td>
    <td class="tg-e7rt">85</td>
    <td class="tg-e7rt">3/0</td>
    <td class="tg-e7rt">127</td>
    <td class="tg-e7rt">250</td>
  </tr>
</tbody></table></div>

"""



output.inject_to_body('div', table_html)

print ("""1. Cuando se utilicen varios juegos de conductores de entrada de acometida como se permite en 230-40, Excepción 2, el tamaño equivalente del conductor más grande de entrada de acometida se deberá determinar por la suma más grande de las áreas de los conductores que correspondan a cada juego.
2. Cuando no hay conductores de entrada de acometida, el tamaño del conductor del electrodo de puesta a tierra se deberá determinar por el tamaño equivalente del conductor más grande de entrada de acometida requerido para la carga a alimentar.
a Esta tabla también aplica para los conductores derivados de sistemas derivados separadamente de corriente alterna.
b Ver 250-64(a) para restricciones de la instalación.""")



#---------------------------------------------------

#CODE ENDS HERE
#---------------------------------------------------------------
