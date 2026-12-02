# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Floor Plan"
__doc__ = """ 
Modifica el crop view de la vista activa en Revit usando una caja de selección hecha por el usuario.

====== How to =====
1. Activa una vista en Revit (planta, sección, etc.).
2. Ejecuta el comando desde pyRevit.
3. Dibuja una caja de selección sobre el área deseada.
4. El crop view se ajustará automáticamente a la caja seleccionada.

====== Parameters =====
- Active View: Vista activa en el documento.
- Selection Box: Caja de selección creada por el usuario.
- Crop Region: Se activa y se hace visible si no lo está.

Author: Ing. Arq. Antonio Rojas
"""
__author__ = "Antonio Rojas"


#========IMPORTS========
from pyrevit import revit, DB, UI, forms
from pyrevit.framework import List
from Autodesk.Revit.UI.Selection import Selection

#========UTILITY FUNCTIONS========
def verificar_crop_view_activo(vista):
    """
    Verifica si el crop view está activo en la vista.
    
    Args:
        vista: La vista de Revit a verificar
        
    Returns:
        bool: True si el crop view está activo, False en caso contrario
    """
    try:
        return vista.CropBoxActive
    except:
        return False

def activar_crop_view(vista):
    """
    Intenta activar el crop view en la vista.
    
    Args:
        vista: La vista de Revit donde activar el crop view
        
    Returns:
        bool: True si se pudo activar, False en caso contrario
    """
    try:
        with revit.Transaction("Activar Crop View"):
            vista.CropBoxActive = False
        return True
    except Exception as e:
        print("Error al activar crop view: {}".format(str(e)))
        return False

def verificar_crop_region_visible(vista):
    """
    Verifica si el crop region está visible en la vista.
    
    Args:
        vista: La vista de Revit a verificar
        
    Returns:
        bool: True si el crop region está visible, False en caso contrario
    """
    try:
        return vista.CropBoxVisible
    except:
        return False

def activar_crop_region_visible(vista):
    """
    Activa la visibilidad del crop region en la vista.
    
    Args:
        vista: La vista de Revit donde activar la visibilidad
        
    Returns:
        bool: True si se pudo activar, False en caso contrario
    """
    try:
        with revit.Transaction("Activar Crop Region Visible"):
            vista.CropBoxVisible = True
        return True
    except Exception as e:
        print("Error al activar visibilidad del crop region: {}".format(str(e)))
        return False

def obtener_seleccion_usuario():
    """
    Pide al usuario que haga una selección con ventana de selección.
    
    Returns:
        tuple: (min_point, max_point) de la selección o (None, None) si se cancela
    """
    with forms.WarningBar(title = "Arrastra una caja de selección sobre el área deseada"):
        try:
            estilo_seleccion = UI.Selection.PickBoxStyle.Crossing
            caja_seleccionada = revit.uidoc.Selection.PickBox(
                estilo_seleccion, 
                "Arrastra una caja de selección sobre el área deseada"
            )
            
            return caja_seleccionada.Min, caja_seleccionada.Max
        except Exception as e:
            forms.alert("Error en selección: {}".format(str(e)))
            return None, None

def modificar_crop_view(vista, min_point, max_point):
    """
    Modifica el crop view de la vista con los puntos de selección del usuario.
    
    Args:
        vista: La vista de Revit a modificar
        min_point: Punto mínimo de la selección
        max_point: Punto máximo de la selección
        
    Returns:
        bool: True si se modificó exitosamente, False en caso contrario
    """
    try:
        # Crear el nuevo crop shape
        crop_manager = vista.GetCropRegionShapeManager()
        
        # Crear una lista de puntos para definir el rectángulo
        puntos = List[DB.XYZ]()
        
        # Definir los 4 puntos del rectángulo en sentido horario
        puntos.Add(DB.XYZ(min_point.X, min_point.Y, 0))
        puntos.Add(DB.XYZ(max_point.X, min_point.Y, 0))
        puntos.Add(DB.XYZ(max_point.X, max_point.Y, 0))
        puntos.Add(DB.XYZ(min_point.X, max_point.Y, 0))
        
        # Crear las líneas del rectángulo
        lines = List[DB.Curve]()
        for i in range(len(puntos)):
            start_point = puntos[i]
            end_point = puntos[(i + 1) % len(puntos)]
            line = DB.Line.CreateBound(start_point, end_point)
            lines.Add(line)
        
        # Crear el curve loop
        curve_loop = DB.CurveLoop.Create(lines)
        
        # Aplicar el nuevo crop shape - pasar directamente el CurveLoop
        crop_manager.SetCropShape(curve_loop)
        
        return True
        
    except Exception as e:
        print("Error al modificar crop view: {}".format(str(e)))
        return False


#========MAIN FUNCTION========
def main():
    """
    Función principal del script.
    """
    # Obtener la vista activa
    vista_activa = revit.doc.ActiveView
    
    if not vista_activa:
        forms.alert("No hay una vista activa.", title="Error")
        return
    
    # print("Vista activa: {}".format(vista_activa.Name))
    
    # Verificar si el crop view está activo
    if not verificar_crop_view_activo(vista_activa):
        if not activar_crop_view(vista_activa):
            forms.alert("No se pudo activar el crop view en esta vista.", title="Error")
            return
    
    # Verificar si el crop region está visible
    if not verificar_crop_region_visible(vista_activa):
        if not activar_crop_region_visible(vista_activa):
            forms.alert("No se pudo activar la visibilidad del crop region.", title="Error")
            return
    
    # Pedir al usuario que haga la selección
    min_point, max_point = obtener_seleccion_usuario()
    
    if min_point is None or max_point is None:
        return
    
    # Modificar el crop view con la selección del usuario
    with revit.Transaction("Aplicar Nuevo Crop View"):
        if not modificar_crop_view(vista_activa, min_point, max_point):
            forms.alert("Error al modificar el crop view.", title="Error")

if __name__ == "__main__":
    main()