# -*- coding: utf-8 -*-
#========SCRIPT INFO========
__title__ = "One Line Diagram\nWiki"
__doc__   = """
====== Description =====
Opens the wiki / user guide of the One Line Diagram tools.

The wiki is currently under construction and development.

====== How to =====
Click the button. For now a message is shown stating that the
wiki is not available yet.

Author: Ing. Arq. Antonio Rojas
"""

#========IMPORTS========
from pyrevit import script, forms


forms.alert(
    "The One Line Diagram wiki is currently under construction and development.",
    title="One Line Diagram Wiki"
)
# Edit the script to add a link to a usage guide
#script.open_url(PUT URL HERE)
