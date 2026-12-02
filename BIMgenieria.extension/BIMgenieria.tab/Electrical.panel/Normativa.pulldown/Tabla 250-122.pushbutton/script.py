# -*- coding: utf-8 -*-
__title__= "Tabla 250-122" #Name of the button displayed in Revit UI
__doc__= """Tamaño mínimo de los conductores de 
puesta a tierra para canalizaciones y equipos.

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
output.set_width(830)


output.print_md('#Tabla 250-122')
output.print_md('###Tamaño mínimo de los conductores de puesta a tierra para canalizaciones y equipos')
print("""####Fuente: NORMA Oficial Mexicana NOM-001-SEDE-2012, Instalaciones Eléctricas (utilización) """)


# HTML de la tabla
table_html = """
<style type="text/css">
.tg  {border-collapse:collapse;border-color:#ccc;border-spacing:0;}
.tg td{background-color:#fff;border-color:#ccc;border-style:solid;border-width:1px;color:#333;
  font-family:Arial, sans-serif;font-size:14px;overflow:hidden;padding:10px 5px;word-break:normal;}
.tg th{background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:1px;color:#333;
  font-family:Arial, sans-serif;font-size:14px;font-weight:normal;overflow:hidden;padding:10px 5px;word-break:normal;}
.tg .tg-3gx3{background-color:#f2f2f2;border-color:#f2f2f2;font-family:"Lucida Console", Monaco, monospace !important;
  text-align:center;vertical-align:top}
.tg .tg-7z1g{background-color:#233749;border-color:#ffffff;color:#ffffff;font-family:"Lucida Console", Monaco, monospace !important;
  font-weight:bold;text-align:center;vertical-align:top}
.tg .tg-bj9o{background-color:#233749;border-color:inherit;color:#ffffff;font-family:"Lucida Console", Monaco, monospace !important;
  font-weight:bold;text-align:center;vertical-align:top}
.tg .tg-eavw{border-color:#ffffff;font-family:"Lucida Console", Monaco, monospace !important;text-align:center;vertical-align:top}
@media screen and (max-width: 767px) {.tg {width: auto !important;}.tg col {width: auto !important;}.tg-wrap {overflow-x: auto;-webkit-overflow-scrolling: touch;}}</style>
<div class="tg-wrap"><table class="tg"><tbody>
  <tr>
    <td class="tg-7z1g" rowspan="3">Capacidad o ajuste del<br>     dispositivo automático de<br>     protección contra<br>     sobrecorriente en el circuito<br>     antes de los equipos,<br>     canalizaciones, etc., sin<br>     exceder de:<br>     (amperes)</td>
    <td class="tg-7z1g" colspan="4">Tamaño</td>
  </tr>
  <tr>
    <td class="tg-7z1g" colspan="2">Cobre</td>
    <td class="tg-7z1g" colspan="2">Cable de aluminio   o<br>     aluminio con cobre</td>
  </tr>
  <tr>
    <td class="tg-bj9o">mm2</td>
    <td class="tg-bj9o">AWG o kcmil</td>
    <td class="tg-bj9o">mm2</td>
    <td class="tg-bj9o">AWG o kcmil</td>
  </tr>
  <tr>
    <td class="tg-3gx3">15</td>
    <td class="tg-3gx3">2.08</td>
    <td class="tg-3gx3">14</td>
    <td class="tg-3gx3">-</td>
    <td class="tg-3gx3">-</td>
  </tr>
  <tr>
    <td class="tg-eavw">20</td>
    <td class="tg-eavw">3.31</td>
    <td class="tg-eavw">12</td>
    <td class="tg-eavw">-</td>
    <td class="tg-eavw">-</td>
  </tr>
  <tr>
    <td class="tg-3gx3">60</td>
    <td class="tg-3gx3">5.26</td>
    <td class="tg-3gx3">10</td>
    <td class="tg-3gx3">-</td>
    <td class="tg-3gx3">-</td>
  </tr>
  <tr>
    <td class="tg-eavw">100</td>
    <td class="tg-eavw">8.37</td>
    <td class="tg-eavw">8</td>
    <td class="tg-eavw">-</td>
    <td class="tg-eavw">-</td>
  </tr>
  <tr>
    <td class="tg-3gx3">200</td>
    <td class="tg-3gx3">13.3</td>
    <td class="tg-3gx3">6</td>
    <td class="tg-3gx3">21.2</td>
    <td class="tg-3gx3">4</td>
  </tr>
  <tr>
    <td class="tg-eavw">300</td>
    <td class="tg-eavw">21.2</td>
    <td class="tg-eavw">4</td>
    <td class="tg-eavw">33.6</td>
    <td class="tg-eavw">2</td>
  </tr>
  <tr>
    <td class="tg-3gx3">400</td>
    <td class="tg-3gx3">33.6</td>
    <td class="tg-3gx3">2</td>
    <td class="tg-3gx3">42.4</td>
    <td class="tg-3gx3">1</td>
  </tr>
  <tr>
    <td class="tg-eavw">500</td>
    <td class="tg-eavw">33.6</td>
    <td class="tg-eavw">2</td>
    <td class="tg-eavw">53.5</td>
    <td class="tg-eavw">1/0</td>
  </tr>
  <tr>
    <td class="tg-3gx3">600</td>
    <td class="tg-3gx3">42.4</td>
    <td class="tg-3gx3">1</td>
    <td class="tg-3gx3">67.4</td>
    <td class="tg-3gx3">2/0</td>
  </tr>
  <tr>
    <td class="tg-eavw">800</td>
    <td class="tg-eavw">53.5</td>
    <td class="tg-eavw">1/0</td>
    <td class="tg-eavw">85</td>
    <td class="tg-eavw">3/0</td>
  </tr>
  <tr>
    <td class="tg-3gx3">1000</td>
    <td class="tg-3gx3">67.4</td>
    <td class="tg-3gx3">2/0</td>
    <td class="tg-3gx3">107</td>
    <td class="tg-3gx3">4/0</td>
  </tr>
  <tr>
    <td class="tg-eavw">1200</td>
    <td class="tg-eavw">85</td>
    <td class="tg-eavw">3/0</td>
    <td class="tg-eavw">127</td>
    <td class="tg-eavw">250</td>
  </tr>
  <tr>
    <td class="tg-3gx3">1600</td>
    <td class="tg-3gx3">107</td>
    <td class="tg-3gx3">4/0</td>
    <td class="tg-3gx3">177</td>
    <td class="tg-3gx3">350</td>
  </tr>
  <tr>
    <td class="tg-eavw">2000</td>
    <td class="tg-eavw">127</td>
    <td class="tg-eavw">250</td>
    <td class="tg-eavw">203</td>
    <td class="tg-eavw">400</td>
  </tr>
  <tr>
    <td class="tg-3gx3">2500</td>
    <td class="tg-3gx3">177</td>
    <td class="tg-3gx3">350</td>
    <td class="tg-3gx3">304</td>
    <td class="tg-3gx3">600</td>
  </tr>
  <tr>
    <td class="tg-eavw">3000</td>
    <td class="tg-eavw">203</td>
    <td class="tg-eavw">400</td>
    <td class="tg-eavw">304</td>
    <td class="tg-eavw">600</td>
  </tr>
  <tr>
    <td class="tg-3gx3">4000</td>
    <td class="tg-3gx3">253</td>
    <td class="tg-3gx3">500</td>
    <td class="tg-3gx3">380</td>
    <td class="tg-3gx3">750</td>
  </tr>
  <tr>
    <td class="tg-eavw">5000</td>
    <td class="tg-eavw">355</td>
    <td class="tg-eavw">700</td>
    <td class="tg-eavw">608</td>
    <td class="tg-eavw">1200</td>
  </tr>
  <tr>
    <td class="tg-3gx3">6000</td>
    <td class="tg-3gx3">405</td>
    <td class="tg-3gx3">800</td>
    <td class="tg-3gx3">608</td>
    <td class="tg-3gx3">1200</td>
  </tr>
  <tr>
    <td class="tg-eavw">5000</td>
    <td class="tg-eavw">355</td>
    <td class="tg-eavw">700</td>
    <td class="tg-eavw">608</td>
    <td class="tg-eavw">1200</td>
  </tr>
  <tr>
    <td class="tg-3gx3">6000</td>
    <td class="tg-3gx3">405</td>
    <td class="tg-3gx3">800</td>
    <td class="tg-3gx3">608</td>
    <td class="tg-3gx3">1200</td>
  </tr>
</tbody></table></div>

"""



output.inject_to_body('div', table_html)





#---------------------------------------------------

#CODE ENDS HERE
#---------------------------------------------------------------
