# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Model Coordinates"
__doc__ = """ 
====== How to =====
Imprime Project Base Point, Survey Point y rotación
del modelo actual y vínculos Revit.
====== Parameters =====
Coordenadas en metros.
Rotaciones en grados.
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

import math


#========VARIABLES========
doc    = __revit__.ActiveUIDocument.Document #type:Document
uidoc  = __revit__.ActiveUIDocument
app    = __revit__.Application
output = script.get_output()

FT_TO_M = 0.3048


#========UTILITY FUNCTIONS========
def get_base_points(model_doc):

    project_bp = None
    survey_bp = None

    points = FilteredElementCollector(model_doc)\
        .OfClass(BasePoint)\
        .ToElements()

    for point in points:
        if point.IsShared:
            survey_bp = point
        else:
            project_bp = point

    return project_bp, survey_bp


def xyz_to_m(point):
    if point is None:
        return ["-", "-", "-"]

    p = point.Position

    return [
        round(p.X * FT_TO_M, 4),
        round(p.Y * FT_TO_M, 4),
        round(p.Z * FT_TO_M, 4)
    ]


def get_rotation(transform):

    basis_x = transform.BasisX

    angle = math.atan2(basis_x.Y, basis_x.X)

    return round(math.degrees(angle), 4)


#========MAIN FUNCTION========

data = []


# --------------------------------------------------
# CURRENT MODEL
# --------------------------------------------------

project_bp, survey_bp = get_base_points(doc)

pbp = xyz_to_m(project_bp)
sp  = xyz_to_m(survey_bp)

data.append([
    "Current Model",
    pbp[0],
    pbp[1],
    pbp[2],
    sp[0],
    sp[1],
    sp[2],
    0.0
])


# --------------------------------------------------
# REVIT LINKS
# --------------------------------------------------

links = FilteredElementCollector(doc)\
    .OfClass(RevitLinkInstance)\
    .ToElements()


for link in links:

    link_doc = link.GetLinkDocument()

    if link_doc is None:
        continue

    project_bp, survey_bp = get_base_points(link_doc)

    pbp = xyz_to_m(project_bp)
    sp  = xyz_to_m(survey_bp)

    transform = link.GetTotalTransform()
    rotation = get_rotation(transform)

    data.append([
        link.Name,
        pbp[0],
        pbp[1],
        pbp[2],
        sp[0],
        sp[1],
        sp[2],
        rotation
    ])


# --------------------------------------------------
# OUTPUT
# --------------------------------------------------

output.print_table(
    table_data=data,
    title="Model Coordinates",
    columns=[
        "Model",
        "PBP X (m)",
        "PBP Y (m)",
        "PBP Z (m)",
        "Survey X (m)",
        "Survey Y (m)",
        "Survey Z (m)",
        "Rotation (°)"
    ]
)