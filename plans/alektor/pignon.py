"""La console du Pignon technique : hors de l’enclos, au-dessus de la PHE.

Repère : celui de l’Abri (voir abri.py). Le Pignon technique est le mur gauche
(x = 0). Un bras en tube acier prolonge chaque file de poteaux du châssis vers
l’extérieur (x < 0), boulonné sur la face gauche des poteaux, son dessous au
moins MARGE au-dessus de la PHE. Un plateau en caillebotis acier repose sur le
bout des bras, rehaussé par un tube debout sur chacun (ticket #37) : les bacs à
fientes, tirés sur leurs glissières vers le bout des bras, passent dessous. Le
coffret technique (une Réservation, voir reservations.py) y est posé ; la
nourrice du lavage n’y est plus, elle est dans son coffret sur le Pignon
technique, dans son angle arrière (nettoyage.py). Entre le plateau et le
grillage qui ferme
le dessous de l’Abri, les bras portent le Nettoyage de la console (bacs à
fientes pendus plus bas que le plateau, grilles, collecteur, vanne 3 voies :
voir nettoyage.py).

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
# La console commence au-delà du grillage du dessous de l’Abri (65 mm au-delà
# du châssis, voir preau.DEGAGEMENT_ABRI). Le Nettoyage occupe son premier
# mètre (grilles et collecteur sous les racleurs, puis bacs à fientes de
# 600 mm) ; le plateau en occupe le bout, pour le coffret technique. Les bras
# passent de 1,30 à 1,40 m quand le collecteur s’étend sous la chute des
# racleurs et repousse les bacs (ticket #36).
RECUL = 100  # du nu du châssis au bord intérieur de la console
PORTEE = 1400  # du nu du châssis au bout des bras (bord extérieur du plateau)
PLATEAU_LARGEUR = 290  # le long des bras, depuis leur bout
# Sous le plateau, sur le bout de chaque bras, un tube debout : le dessous du
# plateau passe au-dessus des bacs à fientes qu’on sort (ticket #37).
REHAUSSE = (60, 120)  # largeur, hauteur
REHAUSSE_SECTION = "Tube rectangulaire 120×60×4"


@dataclass(frozen=True)
class Console:
    """Les cotes de la console (mm)."""

    x0: float  # bord extérieur du plateau, bout des bras
    x1: float  # bord intérieur de la console (le Nettoyage y commence)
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
            dessus=z_bras + BRAS[1] + REHAUSSE[1] + PLATEAU,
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
    largeur, hauteur = REHAUSSE
    for k, y in enumerate(c.files, 1):
        rehausse = Part.makeBox(PLATEAU_LARGEUR, largeur, hauteur,
                                V(c.x0, y - largeur / 2, c.z_bras + BRAS[1]))
        pieces.append(depuis_forme(f"Rehausse du plateau {k}", GROUPE, "Rehausse du plateau",
                                   chassis.ACIER, REHAUSSE_SECTION, PLATEAU_LARGEUR, rehausse))
    plateau = Part.makeBox(PLATEAU_LARGEUR, c.y1 - c.y0, PLATEAU,
                           V(c.x0, c.y0, c.dessus - PLATEAU))
    pieces.append(depuis_forme("Plateau de console", GROUPE, "Plateau de console",
                               chassis.ACIER, PLATEAU_SECTION.format(PLATEAU_LARGEUR),
                               c.y1 - c.y0, plateau))
    return pieces
