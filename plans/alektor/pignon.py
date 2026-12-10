"""La console du Pignon technique : hors de l’enclos, au-dessus de la PHE.

Repère : celui de l’Abri (voir abri.py). Le Pignon technique est le mur gauche
(x = 0). Un bras en tube acier prolonge chaque file de poteaux du châssis vers
l’extérieur (x < 0), boulonné sur la face gauche des poteaux, son dessous au
moins MARGE au-dessus de la PHE. Un plateau en caillebotis acier repose sur les
bras, au-delà du grillage qui ferme le dessous de l’Abri : le coffret
technique, le bac à fientes, le filtre et le départ d’épandage y sont posés (ce
sont des Réservations, voir reservations.py).

Le grillage du dessous de l’Abri est découpé au passage des bras (preau.py).
"""

from __future__ import annotations

from dataclasses import dataclass

import FreeCAD
import Part

from alektor import chassis
from alektor.piece import Piece, depuis_forme
from parametres import Parametres

V = FreeCAD.Vector

GROUPE = "Console du pignon technique"

BRAS = (60, 60)  # largeur, hauteur (tube carré)
BRAS_SECTION = "Tube carré 60×60×4"
PLATEAU = 30
PLATEAU_SECTION = "Caillebotis acier galvanisé 30 mm, maille 30×30, largeur {}"
MARGE = 20  # entre la PHE et le dessous des bras
# Le plateau commence au-delà du grillage du dessous de l’Abri (65 mm au-delà
# du châssis, voir preau.DEGAGEMENT_ABRI) et va jusqu’au coffret technique.
RECUL = 100  # du nu du châssis au bord intérieur du plateau
PORTEE = 1100  # du nu du châssis au bord extérieur du plateau


@dataclass(frozen=True)
class Console:
    """Les cotes de la console (mm)."""

    x0: float  # bord extérieur du plateau
    x1: float  # bord intérieur du plateau
    y0: float
    y1: float
    z_bras: float  # dessous des bras
    dessus: float  # dessus du plateau
    files: tuple[float, ...]  # y de l’axe de chaque bras

    @staticmethod
    def depuis(p: Parametres) -> Console:
        z_bras = p.phe * 1000 + MARGE
        profondeur = p.abri_profondeur * 1000
        return Console(
            x0=-PORTEE, x1=-RECUL, y0=0, y1=profondeur, z_bras=z_bras,
            dessus=z_bras + BRAS[1] + PLATEAU,
            files=tuple(chassis.positions(profondeur)),
        )

    def bras(self) -> list[Part.Shape]:
        largeur, hauteur = BRAS
        return [
            Part.makeBox(PORTEE, largeur, hauteur,
                         V(-PORTEE, y - largeur / 2, self.z_bras))
            for y in self.files
        ]


def console(p: Parametres) -> list[Piece]:
    c = Console.depuis(p)
    pieces = [
        depuis_forme(f"Bras de console {k}", GROUPE, "Bras de console",
                     chassis.ACIER, BRAS_SECTION, PORTEE, forme)
        for k, forme in enumerate(c.bras(), 1)
    ]
    plateau = Part.makeBox(c.x1 - c.x0, c.y1 - c.y0, PLATEAU,
                           V(c.x0, c.y0, c.dessus - PLATEAU))
    pieces.append(depuis_forme("Plateau de console", GROUPE, "Plateau de console",
                               chassis.ACIER, PLATEAU_SECTION.format(round(c.x1 - c.x0)),
                               c.y1 - c.y0, plateau))
    return pieces
