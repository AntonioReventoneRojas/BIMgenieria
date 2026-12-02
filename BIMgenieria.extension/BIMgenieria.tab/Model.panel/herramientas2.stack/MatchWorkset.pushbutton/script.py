"""Match Workset parameter between elements.

Shift+Click:
Reapply the previous matched workset.

"""
#pylint: disable=import-error,invalid-name,broad-except
import pickle

from pyrevit import revit, DB
from pyrevit import forms
from pyrevit import script
from pyrevit.compat import get_elementid_value_func


logger = script.get_logger()
output = script.get_output()


class PropKeyValue(object):
    """Storage class for matched property info and value."""
    def __init__(self, name, datatype, value, istype):
        self.name = name
        self.datatype = datatype
        self.value = value
        self.istype = istype

    def __repr__(self):
        return str(self.__dict__)


MEMFILE = script.get_document_data_file(
    file_id='MatchWorkset',
    file_ext='pym',
    add_cmd_name=False
    )


def match_workset(dest_inst, dest_type, src_workset_prop):
    """Match workset property on target instance"""
    logger.debug("Applying %s", src_workset_prop.name)

    # Workset is always an instance parameter
    target = dest_inst
    logger.debug("Target is %s", target)

    # find parameter
    dparam = target.LookupParameter(src_workset_prop.name)
    if dparam and src_workset_prop.datatype == dparam.StorageType:
        try:
            if dparam.StorageType == DB.StorageType.Integer:
                dparam.Set(src_workset_prop.value or 0)
            elif dparam.StorageType == DB.StorageType.Double:
                dparam.Set(src_workset_prop.value or 0.0)
            elif dparam.StorageType == DB.StorageType.ElementId:
                dparam.Set(DB.ElementId(src_workset_prop.value))
            else:
                dparam.Set(src_workset_prop.value or "")
        except Exception as setex:
            logger.warning(
                "Error applying value to: %s | %s",
                src_workset_prop.name, setex)
    else:
        logger.debug("Parameter \"%s\" not found on target.", src_workset_prop.name)


def get_workset_property(src_element):
    """Return info on workset parameter."""
    workset_param = src_element.LookupParameter("Workset")
    if not workset_param:
        logger.error("Workset parameter not found on source element")
        return None

    if workset_param.StorageType == DB.StorageType.Integer:
        value = workset_param.AsInteger()
    elif workset_param.StorageType == DB.StorageType.Double:
        value = workset_param.AsDouble()
    elif workset_param.StorageType == DB.StorageType.ElementId:
        get_elementid_value = get_elementid_value_func()
        value = get_elementid_value(workset_param.AsElementId())
    else:
        value = workset_param.AsString()

    return PropKeyValue(
        name="Workset",
        datatype=workset_param.StorageType,
        value=value,
        istype=False  # Workset is always instance parameter
    )


def recall():
    """Load last matched workset from memory."""
    data = None
    try:
        with open(MEMFILE, 'rb') as mf:
            data = pickle.load(mf)
    except Exception as ex:
        logger.debug(
            "Failed loading matched workset from memory | %s", str(ex)
            )
    return data


def remember(src_workset_prop):
    """Save selected workset property to memory."""
    with open(MEMFILE, 'wb') as mf:
        pickle.dump(src_workset_prop, mf)


# main
source_workset_prop = None

if __shiftclick__:    #pylint: disable=undefined-variable
    source_workset_prop = recall()
    logger.debug("Recalled workset data: %s", source_workset_prop)

if not source_workset_prop:
    # Check if there are previously selected elements
    selected_elements = revit.get_selection().elements
    target_elements = []
    
    if selected_elements:
        # If there are selected elements, ask user for source
        with forms.WarningBar(title="Pick source object for workset:"):
            source_element = revit.pick_element()
        target_elements = selected_elements
    else:
        # If no selected elements, ask user to select target elements first
        target_elements = revit.pick_elements()
        if not target_elements:
            script.exit()
        
        # Then ask for source element
        with forms.WarningBar(title="Pick source object for workset:"):
            source_element = revit.pick_element()

    # Get workset property from source element
    if source_element:
        source_workset_prop = get_workset_property(source_element)
        if source_workset_prop:
            remember(source_workset_prop)
        else:
            forms.alert("Source element does not have a Workset parameter")
            script.exit()

# Apply workset to target elements
if source_workset_prop and target_elements:
    with revit.Transaction("Match Workset"):
        for dest_element in target_elements:
            dest_type = revit.query.get_type(dest_element)
            match_workset(dest_element, dest_type, source_workset_prop)
    
    # output.print_md("**Workset matched successfully!**")
    # output.print_md("Applied workset '{}' to {} elements".format(
    #     source_workset_prop.value, len(target_elements)))
elif not source_workset_prop:
    forms.alert("No workset property available")
else:
    forms.alert("No target elements selected")