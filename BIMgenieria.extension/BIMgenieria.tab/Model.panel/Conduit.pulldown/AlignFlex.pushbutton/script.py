# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Align Flex\nTo Face"
__doc__ = """ 
====== How to =====
1. Selecciona la cara del Flex Duct o Flex Pipe que quieres alinear.
2. Selecciona la cara destino. Puede ser cara del modelo activo o de un Revit Link.

El script toma la cara seleccionada del flex como referencia.
Luego mueve el endpoint libre mas cercano a esa cara hacia la cara destino
y ajusta la tangente del flex para alinearla con la normal de la cara destino.

====== Parameters =====
No imprime nada en terminal.
No usa TaskDialog.

Author: Ing. Arq. Antonio Rojas
"""


#========IMPORTS========
from Autodesk.Revit.DB import *
from Autodesk.Revit.UI.Selection import ObjectType
from Autodesk.Revit.Exceptions import OperationCanceledException

#pyRevit
from pyrevit import forms, script, revit

#.NET Imports
import clr
clr.AddReference('System')
from System.Collections.Generic import List         # (Often Required For RevitAPI)


#========VARIABLES========
doc    = __revit__.ActiveUIDocument.Document #type:Document
uidoc  = __revit__.ActiveUIDocument
app    = __revit__.Application               # __revit__ is internal pyRevit variable
output = script.get_output()

EPS = 0.000001


#========UTILITY FUNCTIONS========
def get_id_value(element_id):
    try:
        return element_id.Value
    except:
        return element_id.IntegerValue


FLEX_CAT_IDS = [
    get_id_value(ElementId(BuiltInCategory.OST_FlexDuctCurves)),
    get_id_value(ElementId(BuiltInCategory.OST_FlexPipeCurves))
]


def is_flex_element(element):
    if not element:
        return False

    cat = element.Category
    if not cat:
        return False

    return get_id_value(cat.Id) in FLEX_CAT_IDS


def normalize_vector(vector):
    if not vector:
        return None

    try:
        if vector.GetLength() < EPS:
            return None
        return vector.Normalize()
    except:
        return None


def get_connector_manager(element):
    conn_manager = None

    try:
        conn_manager = element.ConnectorManager
    except:
        pass

    if not conn_manager:
        try:
            if element.MEPModel:
                conn_manager = element.MEPModel.ConnectorManager
        except:
            pass

    return conn_manager


def get_closest_free_connector(element, point):
    conn_manager = get_connector_manager(element)
    if not conn_manager:
        return None

    closest = None

    for conn in conn_manager.Connectors:
        try:
            if conn.ConnectorType == ConnectorType.Logical:
                continue

            if conn.IsConnected:
                continue

            dist = conn.Origin.DistanceTo(point)

            if closest is None or dist < closest[0]:
                closest = (dist, conn)
        except:
            continue

    if closest:
        return closest[1]

    return None


def get_face_data(face_ref):
    face_el = doc.GetElement(face_ref.ElementId)
    if not face_el:
        return None, None

    face_point = face_ref.GlobalPoint
    if not face_point:
        return None, None

    face = None
    face_normal = None

    #------------------------------
    # CASO 1: cara en Revit Link
    #------------------------------
    if isinstance(face_el, RevitLinkInstance):
        link_inst = face_el
        link_doc = link_inst.GetLinkDocument()
        if not link_doc:
            return None, None

        linked_id = None
        try:
            linked_id = face_ref.LinkedElementId
        except:
            linked_id = None

        if not linked_id or get_id_value(linked_id) == -1:
            return None, None

        linked_el = link_doc.GetElement(linked_id)
        if not linked_el:
            return None, None

        transform = link_inst.GetTotalTransform()
        inverse_transform = transform.Inverse

        try:
            link_face_ref = face_ref.CreateReferenceInLink()
            face = linked_el.GetGeometryObjectFromReference(link_face_ref)
        except:
            face = None

        if not face:
            return None, None

        try:
            local_pick_point = inverse_transform.OfPoint(face_point)
            face_projection = face.Project(local_pick_point)

            if face_projection:
                local_point = face_projection.XYZPoint
                local_normal = face.ComputeNormal(face_projection.UVPoint)

                face_point = transform.OfPoint(local_point)
                face_normal = normalize_vector(transform.OfVector(local_normal))
        except:
            pass

        if not face_normal:
            try:
                face_normal = normalize_vector(transform.OfVector(face.FaceNormal))
            except:
                pass

        return face_point, face_normal

    #------------------------------
    # CASO 2: cara en modelo activo
    #------------------------------
    try:
        face = face_el.GetGeometryObjectFromReference(face_ref)
    except:
        face = None

    if not face:
        return None, None

    try:
        face_projection = face.Project(face_point)

        if face_projection:
            face_point = face_projection.XYZPoint
            face_normal = normalize_vector(face.ComputeNormal(face_projection.UVPoint))
    except:
        pass

    if not face_normal:
        try:
            face_normal = normalize_vector(face.FaceNormal)
        except:
            pass

    return face_point, face_normal


#========MAIN FUNCTION========
try:
    #------------------------------
    # INPUT 1: face from flex duct / flex pipe
    #------------------------------
    with forms.WarningBar(title="1/2  Selecciona la cara del Flex Duct o Flex Pipe"):
        flex_face_ref = uidoc.Selection.PickObject(
            ObjectType.Face,
            "Selecciona la cara del Flex Duct o Flex Pipe"
        )

    flex_el = doc.GetElement(flex_face_ref.ElementId)

    if not is_flex_element(flex_el):
        script.exit()

    source_point, source_normal = get_face_data(flex_face_ref)

    if not source_point or not source_normal:
        script.exit()

    connector = get_closest_free_connector(flex_el, source_point)
    if not connector:
        script.exit()

    #------------------------------
    # INPUT 2: target face
    #------------------------------
    # Se mantiene PointOnElement para permitir caras del modelo activo y caras dentro de Revit Link.
    with forms.WarningBar(title="2/2  Selecciona la cara destino"):
        target_face_ref = uidoc.Selection.PickObject(
            ObjectType.PointOnElement,
            "Selecciona la cara destino"
        )

    target_point, target_normal = get_face_data(target_face_ref)

    if not target_point or not target_normal:
        script.exit()

    #------------------------------
    # FLEX ENDPOINT
    #------------------------------
    try:
        flex_points = list(flex_el.Points)
    except:
        script.exit()

    if len(flex_points) < 2:
        script.exit()

    conn_origin = connector.Origin

    start_dist = conn_origin.DistanceTo(flex_points[0])
    end_dist   = conn_origin.DistanceTo(flex_points[-1])
    use_start  = start_dist <= end_dist

    # Preguntar al usuario que normal usar
    normal_option = forms.CommandSwitchWindow.show(
        [
            "Usar normal de cara destino",
            "Usar normal inversa"
        ],
        message="Direccion de alineacion"
    )

    if not normal_option:
        script.exit()

    target_direction = target_normal

    if normal_option == "Usar normal inversa":
        target_direction = target_normal.Negate()

    if use_start:
        old_tangent = normalize_vector(flex_el.StartTangent)
        if not old_tangent:
            old_tangent = normalize_vector(flex_points[1] - flex_points[0])
    else:
        old_tangent = normalize_vector(flex_el.EndTangent)
        if not old_tangent:
            old_tangent = normalize_vector(flex_points[-1] - flex_points[-2])

    if not old_tangent:
        old_tangent = source_normal

    target_tangent = target_direction

    try:
        if old_tangent.DotProduct(source_normal) < 0:
            target_tangent = target_direction.Negate()
    except:
        pass

    new_points = List[XYZ]()
    last_index = len(flex_points) - 1

    for i, pt in enumerate(flex_points):
        if use_start and i == 0:
            new_points.Add(target_point)
        elif not use_start and i == last_index:
            new_points.Add(target_point)
        else:
            new_points.Add(pt)

    #------------------------------
    # MODIFY
    #------------------------------
    with revit.Transaction("Align Flex Face To Face", doc=doc):
        flex_el.Points = new_points

        if use_start:
            flex_el.StartTangent = target_tangent
        else:
            flex_el.EndTangent = target_tangent

except OperationCanceledException:
    pass

except:
    # Intencional: no terminal, no TaskDialog, no output.
    pass