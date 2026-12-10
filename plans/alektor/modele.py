"""Le modèle complet, construit depuis les paramètres."""

from __future__ import annotations

from dataclasses import dataclass

import FreeCAD

from alektor.abri import abri
from alektor.acces import acces
from alektor.chassis import chassis
from alektor.pignon import console
from alektor.piece import Piece
from alektor.preau import preau
from alektor.reservations import reservations
from parametres import Parametres


@dataclass(frozen=True)
class Modele:
    parametres: Parametres
    pieces: tuple[Piece, ...]

    def groupe(self, nom: str) -> list[Piece]:
        return [piece for piece in self.pieces if piece.groupe == nom]

    def groupes(self) -> list[str]:
        """Les groupes, dans l’ordre de première apparition."""
        return list(dict.fromkeys(piece.groupe for piece in self.pieces))

    def boite(self, groupe: str) -> FreeCAD.BoundBox:
        boite = FreeCAD.BoundBox()
        for piece in self.groupe(groupe):
            boite.add(piece.forme.BoundBox)
        return boite


def construire(parametres: Parametres) -> Modele:
    p = parametres
    pieces = chassis(
        p.abri_largeur * 1000, p.abri_profondeur * 1000, p.hauteur_plancher * 1000
    )
    pieces += abri(p)
    pieces += preau(p)
    pieces += acces(p)
    pieces += console(p)
    pieces += reservations(p)
    return Modele(p, tuple(pieces))
