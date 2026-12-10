"""Une pièce du modèle : sa forme FreeCAD et ce qu’il faut pour la débiter."""

from __future__ import annotations

from dataclasses import dataclass

import FreeCAD
import Part


@dataclass(frozen=True)
class Piece:
    nom: str  # unique dans le modèle, ex. « Poteau x1 y2 »
    groupe: str  # ce que la vue 3D affiche ou masque, ex. « Châssis »
    designation: str  # ligne de la liste des pièces, ex. « Poteau »
    materiau: str
    section: str  # profil ou dimensions, ex. « Tube carré 80×80×3 »
    longueur_mm: int  # longueur de découpe
    locale: Part.Shape  # la forme dans son propre repère
    position: FreeCAD.Vector  # où son repère est posé dans le modèle (mm)

    @property
    def forme(self) -> Part.Shape:
        """La forme à sa place dans le modèle."""
        forme = self.locale.copy()
        forme.translate(self.position)
        return forme
