# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "Bend\nAngle"
__doc__ = """
====== How to =====
1. Click the button and choose Up or Down.
2. Choose an angle (10, 22, 30, 45, 60, 90) or Custom.
   Custom asks for a value in degrees (0 < angle <= 90).
3. Click an open-ended conduit, cable tray, pipe or duct,
   near the end where the bend should be created.

The angle is measured from the direction of the selected run:
90 = vertical, smaller angles tilt the new segment up or down
from the run direction.

====== Parameters =====
BEND_LENGTH_MM: length of the new segment (default 1000 mm).
ANGLE_OPTIONS: preset angles shown in the menu.

Note: Revit needs an elbow fitting that supports the chosen angle
in the routing preferences of the type. If none exists the command
reports the error and nothing is created.

Author: Ing. Arq. Antonio Rojas
"""
#========DEVELOPMENT NOTES========
# 1. Maintain compatibility with IronPython 2.7.
# 2. Keep the script logic primarily in MAIN FUNCTION.
# 3. Avoid unnecessary functions. Use functions for repetitive or reusable logic.
# 4. Avoid creating classes unless strictly necessary.
# 5. Keep the code simple, readable, and easy to modify.
# 6. Prioritize the pyRevit wrapper for transactions, selection, and common operations.
# 7. Use Revit Python Wrapper (RPW) to simplify collectors, parameters, and element handling.
# 8. Use the native Revit API when greater control, flexibility, or advanced operations are required.
# 9. Use pyRevit forms for user interfaces.
# 10. Use pyRevit script and output to display results.
# 11. Avoid importing revit from RPW to prevent conflicts with the pyRevit revit module.
# 12. Avoid unnecessary wrappers when the native Revit API provides an equally simple solution.
# 13. Consult Revit API, pyRevit, and RPW documentation to verify methods, properties, and compatibility.
# 14. lib/pyrevitmep never shows UI: it raises exceptions and this script reports them.

#========CHANGELOG========
# 2026-12-02 - v1.0 Initial version. Up/Down bend at preset or custom angle,
#              built on pyrevitmep.meputils and pyrevitmep.mepcreate.

#========OVERVIEW========
# What this script does (quick reminder):
#   1. Ask for Up or Down (command switch, Cancel is explicit).
#   2. Ask for the angle: preset (10/22/30/45/60/90) or Custom.
#      Custom -> ask_for_string, text is normalized to a number of degrees;
#      invalid text shows an alert and asks again.
#   3. Ask the user to click a conduit / cable tray / pipe / duct.
#   4. Find the open connector closest to the click and read its direction.
#   5. Tilt that direction up/down by the angle (angle is measured from the
#      run direction, NOT from the horizontal) and compute the end point.
#   6. Create a 1000 mm segment and join it with an elbow fitting
#      (pyrevitmep.mepcreate.create_elbow_segment).
# Library helpers never show UI; this script catches their exceptions
# and reports them with forms.alert.

#========IMPORTS========
# Python
import math

# Revit API
from Autodesk.Revit.DB import XYZ
from Autodesk.Revit.UI.Selection import ObjectType

# pyRevit
from pyrevit import revit, forms

# pyrevitmep (BIMgenieria.extension/lib)
from pyrevitmep.meputils import get_open_connector_closest_to, get_connector_direction
from pyrevitmep.mepcreate import (
    is_supported_mep_element,
    create_elbow_segment,
    UnsupportedElementError,
    NoOpenConnectorError,
    ElbowCreationError,
)


#========VARIABLES========
doc   = revit.doc
uidoc = revit.uidoc

# Revit internal units are feet.
BEND_LENGTH_MM   = 1000.0
BEND_LENGTH_FEET = BEND_LENGTH_MM / 304.8
TOLERANCE        = 1e-6

# Preset angles shown in the menu (degrees) and the maximum accepted
# for a custom value.
ANGLE_OPTIONS = [10, 22, 30, 45, 60, 90]
MAX_ANGLE     = 90.0

# Labels of the non-angle buttons in the angle command switch.
CUSTOM_LABEL = "Custom"
CANCEL_LABEL = "Cancel"


#========UTILITY FUNCTIONS========
def cancel_script(message="Operation cancelled."):
    # Show a message and stop the script (exitscript raises SystemExit).
    forms.alert(message, exitscript=True)


def ask_direction():
    """Keep the CommandSwitchWindow open until Up, Down or Cancel."""
    # show() returns None when the window is closed without a choice;
    # looping prevents an accidental cancel. Only "Cancel" exits.
    selection = None
    while selection is None:
        selection = forms.CommandSwitchWindow.show(
            ["Up", "Down", CANCEL_LABEL],
            message="Select bend direction:"
        )
        if selection == CANCEL_LABEL:
            cancel_script()
    return selection


def parse_angle(text):
    """Normalize user text to a float in degrees. Returns None if invalid.

    Accepts "45", " 22,5 ", "30°", "15 deg", "15 degrees".
    Valid range: 0 < angle <= MAX_ANGLE.
    """
    # None means the dialog was closed.
    if text is None:
        return None

    # Remove unit words/symbol first ("degrees" before "deg" so it is not
    # left half-stripped), then accept a decimal comma ("22,5" -> "22.5").
    cleaned = text.lower()
    for token in ("degrees", "degree", "deg", u"°"):
        cleaned = cleaned.replace(token, "")
    cleaned = cleaned.replace(",", ".").strip()

    # Anything that is not a number (letters, empty text) ends up here.
    try:
        value = float(cleaned)
    except ValueError:
        return None

    # Rejects nan / inf and out-of-range values.
    if not (0.0 < value <= MAX_ANGLE):
        return None

    return value


def ask_custom_angle():
    """Ask for degrees until the value is valid.

    Returns the angle, or None if the user closes the input dialog
    (the caller then shows the angle menu again).
    """
    default_text = ""

    while True:
        text = forms.ask_for_string(
            default=default_text,
            prompt="Enter the bend angle in degrees (0 < angle <= {:g}):".format(MAX_ANGLE),
            title="Custom angle"
        )

        # Dialog closed -> back to the angle menu (handled by ask_angle).
        if text is None:
            return None

        angle = parse_angle(text)
        if angle is not None:
            return angle

        # Invalid text: tell the user and ask again, keeping what they typed
        # as the default so it can be corrected instead of retyped.
        forms.alert(
            "'{}' is not a valid angle.\n\n"
            "Enter a number in degrees greater than 0 "
            "and up to {:g}.".format(text, MAX_ANGLE)
        )
        default_text = text


def ask_angle():
    """Keep the angle menu open until a valid angle is chosen or Cancel."""
    # Button text ("45°") -> numeric angle (45).
    labels = [u"{}°".format(a) for a in ANGLE_OPTIONS]
    presets = dict(zip(labels, ANGLE_OPTIONS))

    while True:
        selection = forms.CommandSwitchWindow.show(
            labels + [CUSTOM_LABEL, CANCEL_LABEL],
            message="Select bend angle:"
        )

        # Window closed without a choice: show it again.
        if selection is None:
            continue

        if selection == CANCEL_LABEL:
            cancel_script()

        if selection == CUSTOM_LABEL:
            angle = ask_custom_angle()
            if angle is None:
                continue
            return angle

        return float(presets[selection])


def pick_element():
    """Pick one element and validate it is a conduit, cable tray, pipe or duct."""
    with forms.WarningBar(
        title="Select a conduit, cable tray, pipe or duct near an open end"
    ):
        try:
            reference = uidoc.Selection.PickObject(
                ObjectType.Element,
                "Select a conduit, cable tray, pipe or duct"
            )
        except Exception:
            cancel_script("Selection cancelled.")

    element = doc.GetElement(reference.ElementId)

    # Any element can be picked; the type is validated afterwards.
    if not element or not is_supported_mep_element(element):
        cancel_script("Select a conduit, cable tray, pipe or duct.")

    # GlobalPoint is the click location; it is used later to decide
    # which end of the element the user meant.
    return element, reference.GlobalPoint


def get_angled_direction(forward_direction, angle_degrees, direction):
    """Rotate the connector direction up or down by angle_degrees.

    new = forward * cos(a) +/- up * sin(a), where up is global Z made
    perpendicular to forward. Returns None if the connector is vertical
    (up cannot be defined).
    """
    # "up" = global Z minus its component along the run, i.e. the part of Z
    # perpendicular to the connector direction (Gram-Schmidt step).
    up = XYZ.BasisZ.Subtract(
        forward_direction.Multiply(forward_direction.DotProduct(XYZ.BasisZ))
    )

    # Zero length -> connector is vertical, "up" is undefined.
    if up.GetLength() <= TOLERANCE:
        return None

    up = up.Normalize()
    angle = math.radians(angle_degrees)
    sign = 1.0 if direction == "Up" else -1.0

    # forward and up are perpendicular unit vectors, so this is a rotation
    # of "forward" by the angle inside the vertical plane of the run:
    #   0 deg  -> continues straight, 90 deg -> straight up/down.
    new_direction = forward_direction.Multiply(math.cos(angle)).Add(
        up.Multiply(sign * math.sin(angle))
    )

    return new_direction.Normalize()


#========MAIN FUNCTION========
def main():
    # 1. User input: direction, angle and element.
    direction = ask_direction()
    angle = ask_angle()
    source, picked_point = pick_element()

    # 2. Open end closest to the click (None if every end is connected).
    source_connector = get_open_connector_closest_to(source, picked_point)
    if not source_connector:
        cancel_script("The selected element has no unconnected end.")

    # 3. Direction the run points to at that end (outward from the element).
    forward_direction = get_connector_direction(source_connector)
    if not forward_direction:
        cancel_script("Could not determine the connector direction.")

    # 4. Tilt that direction up/down by the chosen angle.
    new_direction = get_angled_direction(forward_direction, angle, direction)
    if not new_direction:
        cancel_script(
            "The selected connector is vertical, so an up/down angle "
            "cannot be defined. Use Bend Left / Right instead."
        )

    # 5. End point: connector origin + tilted direction * length.
    end_point = source_connector.Origin.Add(new_direction.Multiply(BEND_LENGTH_FEET))

    # 6. Create segment + elbow in one transaction group. The lib raises
    #    exceptions; they are translated into user messages here.
    #    A failure at odd angles usually means the type has no fitting
    #    for that angle in its routing preferences.
    try:
        create_elbow_segment(
            doc, source, source_connector, end_point,
            name="Create {:g} deg {} Bend".format(angle, direction)
        )
    except UnsupportedElementError:
        cancel_script("The selected element type is not supported.")
    except NoOpenConnectorError:
        cancel_script("Could not resolve the connectors.")
    except ElbowCreationError as error:
        cancel_script(
            "Could not create the {:g} degree elbow fitting.\n\n"
            "Possible causes:\n"
            "- No fitting for this angle in the routing preferences.\n"
            "- The selected element is not routable.\n\n"
            "Details:\n{}".format(angle, error)
        )


if __name__ == "__main__":
    main()
