# -*- coding: utf-8 -*-
"""Align configured section view to the position of selected detail lines or model lines."""
#pylint: disable=import-error,invalid-name,broad-except
from pyrevit import revit, DB
from pyrevit import script
from pyrevit import forms
from pyrevit.forms import WarningBar
import json
import os

# Configuration file identifier
CONFIG_FILE_ID = 'selected_section_view_config'

# Cache para almacenar vistas encontradas y evitar búsquedas repetidas
_vista_cache = {}

__author__ = 'Source: Jeremy Tammik\nAdapted by: {{author}}'

logger = script.get_logger()
output = script.get_output()

def cargar_configuracion_vista():
    """
    Carga la configuración de la vista de sección seleccionada previamente.
    
    Returns:
        dict or None: Datos de configuración o None si no existe
    """
    try:
        # Obtener el archivo de datos usando el mismo método que el script de configuración
        data_file = script.get_instance_data_file(CONFIG_FILE_ID, add_cmd_name=False)
        
        if os.path.exists(data_file):
            with open(data_file, 'r') as f:
                config_data = json.load(f)
            
            # Validar que la configuración tenga los datos necesarios
            if 'selected_view_id' in config_data:
                logger.debug("Configuración cargada - Vista: {}".format(
                    config_data.get('selected_view_name', 'Desconocida')))
                return config_data
            else:
                logger.warning("Configuración inválida - falta ID de vista")
                return None
        else:
            logger.info("No se encontró archivo de configuración")
            return None
            
    except Exception as ex:
        logger.error("Error al cargar configuración: {}".format(str(ex)))
        return None


def obtener_vista_seccion_configurada():
    """
    Obtiene la vista de sección configurada desde el archivo de configuración.
    
    Returns:
        DB.ViewSection: Vista de sección configurada o None si no se encuentra
    """
    try:
        # Cargar configuración
        config_data = cargar_configuracion_vista()
        
        if not config_data:
            return None
        
        # Obtener ID de la vista configurada
        view_id = config_data.get('selected_view_id')
        if not view_id:
            logger.error("Error: No se encontró ID de vista en configuración")
            return None
        
        # Buscar la vista por ID
        element_id = DB.ElementId(view_id)
        vista_elemento = revit.doc.GetElement(element_id)
        
        if vista_elemento and isinstance(vista_elemento, DB.ViewSection):
            logger.debug("Vista de sección configurada encontrada: {}".format(vista_elemento.Name))
            return vista_elemento
        else:
            logger.error("Error: La vista configurada no existe o no es válida")
            return None
            
    except Exception as ex:
        logger.error("Error al obtener vista de sección configurada: {}".format(str(ex)))
        return None

def align_section_to_line(section_view, line_element):
    """
    Align the configured section view to the position and orientation of the selected line.
    
    Args:
        section_view (DB.ViewSection): The section view to modify
        line_element: The line element to align to
    
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Get the curve from the line element
        curve = None
        if hasattr(line_element, 'GeometryCurve'):
            # For detail lines
            curve = line_element.GeometryCurve
        elif hasattr(line_element, 'Location') and line_element.Location:
            # For model lines
            curve = line_element.Location.Curve
        else:
            logger.error("Cannot extract curve from selected element")
            return False
        
        # Ensure we have a line curve
        if not isinstance(curve, DB.Line):
            logger.error("Selected element must be a straight line")
            return False
        
        # Get line endpoints and direction
        p = curve.GetEndPoint(0)
        q = curve.GetEndPoint(1)
        v = q - p
        
        # Get current section box to preserve dimensions
        current_section_box = section_view.CropBox
        if not current_section_box:
            logger.error("Section view does not have a crop box")
            return False
        
        # Preserve current section dimensions
        current_min = current_section_box.Min
        current_max = current_section_box.Max
        
        # Calculate current width, height, and depth
        current_width = current_max.X - current_min.X
        current_height = current_max.Y - current_min.Y
        current_depth = current_max.Z - current_min.Z
        
        # Use line length as new width if it's longer, otherwise preserve current width
        line_length = v.GetLength()
        new_width = max(line_length, current_width)
        
        # Create new bounding box with preserved dimensions
        bbox_min = DB.XYZ(-new_width/2, current_min.Y, current_min.Z)
        bbox_max = DB.XYZ(new_width/2, current_max.Y, current_max.Z)
        
        # Calculate new transformation based on line
        midpoint = p + 0.5 * v
        walldir = v.Normalize()
        up = DB.XYZ.BasisZ
        viewdir = walldir.CrossProduct(up)
        
        # Create new transform
        t = DB.Transform.Identity
        t.Origin = midpoint
        t.BasisX = walldir
        t.BasisY = up
        t.BasisZ = viewdir
        
        # Create new section box
        new_section_box = DB.BoundingBoxXYZ()
        new_section_box.Transform = t
        new_section_box.Min = bbox_min
        new_section_box.Max = bbox_max
        
        # Apply the new section box to the existing view
        section_view.CropBox = new_section_box
        
        logger.info("Section view '{}' aligned to line successfully".format(section_view.Name))
        return True
        
    except Exception as e:
        logger.error("Error aligning section view to line: {}".format(str(e)))
        return False

def pick_single_line():
    """Pick a single detail line or model line using category selection."""
    try:
        # Pick a single detail line or model line
        selected_line = revit.pick_element_by_category(
            DB.BuiltInCategory.OST_Lines, 
            message="Select a detail line or model line to align section view"
        )
        
        return selected_line
    except Exception as e:
        logger.error("Error picking line: {}".format(str(e)))
        return None

def main():
    """Main execution function."""
    with WarningBar(title='Aligning configured section view to selected line'):
        # First, check if we have a configured section view
        configured_section = obtener_vista_seccion_configurada()
        
        if not configured_section:
            forms.alert("No section view is configured. Please run the configuration script first.", 
                       title="No Configured Section View")
            return
        
        # Pick a single line using category selection
        selected_line = pick_single_line()
        
        if not selected_line:
            forms.alert("No line was selected.", 
                       title="No Line Selected")
            return
        
        # Align section view to the selected line within a transaction
        success = False
        with revit.Transaction("Align Section to Line"):
            success = align_section_to_line(configured_section, selected_line)
            
            if success:
                # Delete the line after aligning the section
                try:
                    revit.doc.Delete(selected_line.Id)
                    logger.info("Line deleted successfully")
                except Exception as e:
                    logger.error("Error deleting line: {}".format(str(e)))
        
        # Report results
        if success:
            output.print_md("✅ **Successfully aligned section view '{}' to selected line**".format(
                configured_section.Name))
            output.print_md("🗑️ **Selected line has been deleted**")
        else:
            output.print_md("❌ **Failed to align section view**")
            forms.alert("Failed to align section view. Check the console for details.", 
                       title="Alignment Failed")

# Execute main function
if __name__ == "__main__":
    main()