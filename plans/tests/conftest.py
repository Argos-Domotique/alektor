"""Les tests tournent avec l’interpréteur Python de FreeCAD (``.venv`` créé
depuis lui, ou ``freecadcmd``) : on rend ses modules importables."""

import os
import sys

_lib = os.environ.get("FREECAD_LIB") or os.path.join(sys.base_prefix, "lib")
if os.path.isdir(_lib) and _lib not in sys.path:
    sys.path.append(_lib)
