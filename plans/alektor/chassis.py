"""Châssis acier galvanisé de l’Abri, sur pieux vissés.

Dimensionnement selon les règles de l’art, sans note de calcul certifiée.
Hypothèses : neige 45 daN/m² (région A2, altitude < 200 m), vent 60 daN/m²
(région 2, rase campagne), plancher 150 daN/m² (poules, caillebotis, tapis,
une personne). Entraxe des pieux au plus 1,50 m dans les deux sens. Le nombre et
la longueur des pieux sont à confirmer par le fournisseur selon le sol.

Aucune fosse, aucune dalle, aucun remblai : seuls les pieux entrent dans le sol.
"""

from __future__ import annotations

import math

import FreeCAD
import Part

from alektor import quincaillerie as q
from alektor.piece import Piece

ACIER = "Acier S235 galvanisé à chaud"
GROUPE_CHASSIS = "Châssis"
GROUPE_PIEUX = "Pieux"

ENTRAXE_MAX = 1500

# Pieu vissé : tube, hélice près de la pointe, platine en tête.
PIEU_DIAMETRE = 76.1
PIEU_SOUS_SOL = 1500
PIEU_HORS_SOL = 100  # dessus de la platine au-dessus du terrain
PIEU_PLATINE = (200, 10)  # côté, épaisseur
PIEU_HELICE = (250, 8)  # diamètre, épaisseur
PIEU_SECTION = "Tube Ø76,1×3,6, hélice Ø250, platine 200×200×10"

POTEAU = 80  # tube carré
POTEAU_SECTION = "Tube carré 80×80×3"
POUTRE = (60, 120)  # largeur, hauteur
POUTRE_SECTION = "Tube rectangulaire 120×60×4"
DIAGONALE = 50
DIAGONALE_SECTION = "Cornière 50×50×5"


def positions(longueur: float) -> list[float]:
    """Centres des files de poteaux sur une longueur : la première et la
    dernière au ras de l’emprise, entraxe au plus ENTRAXE_MAX."""
    utile = longueur - POTEAU
    intervalles = max(1, math.ceil(utile / ENTRAXE_MAX - 1e-9))
    return [POTEAU / 2 + i * utile / intervalles for i in range(intervalles + 1)]


def _boite(nom, groupe, designation, section, x, y, z, dx, dy, dz, longueur):
    return Piece(nom, groupe, designation, ACIER, section, round(longueur),
                 Part.makeBox(dx, dy, dz), FreeCAD.Vector(x, y, z))


def pieu(nom: str, x: float, y: float) -> Piece:
    """Un pieu vissé dont l’axe est en (x, y), platine en tête."""
    bas = -PIEU_SOUS_SOL
    platine_cote, platine_ep = PIEU_PLATINE
    helice_d, helice_ep = PIEU_HELICE
    tube = Part.makeCylinder(
        PIEU_DIAMETRE / 2,
        PIEU_SOUS_SOL + PIEU_HORS_SOL - platine_ep,
        FreeCAD.Vector(0, 0, bas),
    )
    helice = Part.makeCylinder(
        helice_d / 2, helice_ep, FreeCAD.Vector(0, 0, bas + 100)
    )
    platine = Part.makeBox(
        platine_cote,
        platine_cote,
        platine_ep,
        FreeCAD.Vector(
            -platine_cote / 2, -platine_cote / 2, PIEU_HORS_SOL - platine_ep
        ),
    )
    forme = tube.fuse([helice, platine]).removeSplitter()
    return Piece(
        nom,
        GROUPE_PIEUX,
        "Pieu vissé",
        ACIER,
        PIEU_SECTION,
        PIEU_SOUS_SOL + PIEU_HORS_SOL,
        forme,
        FreeCAD.Vector(x, y, 0),
    )


def _diagonale(nom, x0, x1, y, z0, z1,
               le_long_de_x: bool) -> tuple[Piece, list[Part.Shape]]:
    """Contreventement d’une travée de rive, du pied d’un poteau à la tête du
    suivant, entre leurs faces ; et ses deux boulons, un à chaque about, à leur
    place dans le modèle."""
    portee, montee = x1 - x0, z1 - z0
    longueur = math.hypot(portee, montee)
    forme = Part.makeBox(longueur, DIAGONALE, DIAGONALE)
    # Les boulons sur l’axe de la cornière, à BOULON_DU_BOUT de chaque bout,
    # au travers de son épaisseur (le long de y avant rotation).
    boulons = [
        q.boulon(q.BOULON_M12x40.diametre, FreeCAD.Vector(t, 0, DIAGONALE / 2),
                 FreeCAD.Vector(t, DIAGONALE, DIAGONALE / 2))
        for t in (BOULON_DU_BOUT, longueur - BOULON_DU_BOUT)
    ]
    origine = FreeCAD.Vector(0, 0, 0)
    if le_long_de_x:
        position = FreeCAD.Vector(x0, y, z0)
    else:
        position = FreeCAD.Vector(y + DIAGONALE, x0, z0)
    for f in [forme, *boulons]:
        # Rotation autour de y d’un angle négatif : l’extrémité monte.
        f.rotate(origine, FreeCAD.Vector(0, 1, 0),
                 -math.degrees(math.atan2(montee, portee)))
        if not le_long_de_x:
            f.rotate(origine, FreeCAD.Vector(0, 0, 1), 90)
    for b in boulons:
        b.translate(position)
    return (Piece(nom, GROUPE_CHASSIS, "Diagonale de contreventement", ACIER,
                  DIAGONALE_SECTION, round(longueur), forme, position), boulons)


BOULON_DU_BOUT = 40  # axe d’un boulon depuis le bout de la pièce
BOULONS_POUTRE_Z = (30, 90)  # hauteur des deux boulons d’un about, depuis le dessous


def boulons_des_pieux(pieux: list[Piece]) -> list[Piece]:
    """Quatre boulons par platine de pieu, aux coins, hors de ce qu’elle porte
    (poteau du châssis, du préau ou d’un palier) : tête sous la platine. Rien
    n’est dessiné au-dessus : l’écrou serre la platine de ce que le pieu porte,
    sur laquelle se posent aussi les lisses de clôture du préau."""
    pieces = q.collecte()
    dessous = PIEU_HORS_SOL - PIEU_PLATINE[1]
    d = DECALAGE_BOULONS_PIEU
    for pieu in pieux:
        x, y = pieu.position.x, pieu.position.y
        for dx, dy in ((-d, -d), (d, -d), (-d, d), (d, d)):
            forme = q.boulon(q.BOULON_M12x40.diametre,
                             FreeCAD.Vector(x + dx, y + dy, dessous),
                             FreeCAD.Vector(x + dx, y + dy, PIEU_HORS_SOL),
                             ecrou=False)
            q.ajouter(pieces, q.BOULON_M12x40, forme, GROUPE_PIEUX, pieu)
    return pieces.liste()


DECALAGE_BOULONS_PIEU = 72  # de l’axe du pieu, dans les deux sens


def chassis(largeur: float, profondeur: float, plancher: float) -> list[Piece]:
    """Pieux, poteaux, poutres, traverses et diagonales sous un plancher de
    largeur × profondeur (mm) dont le dessus du châssis est à `plancher` (mm)."""
    xs, ys = positions(largeur), positions(profondeur)
    largeur_poutre, hauteur_poutre = POUTRE
    z_poutre = plancher - hauteur_poutre
    pieces: list[Piece] = []
    boulons = q.collecte()

    def boulonner(piece, sorte, debut, fin):
        q.ajouter(boulons, sorte, q.boulon(sorte.diametre, debut, fin),
                  GROUPE_CHASSIS, piece)

    for j, y in enumerate(ys, 1):
        for i, x in enumerate(xs, 1):
            pieces.append(_boite(
                f"Poteau x{i} y{j}", GROUPE_CHASSIS, "Poteau", POTEAU_SECTION,
                x - POTEAU / 2, y - POTEAU / 2, PIEU_HORS_SOL,
                POTEAU, POTEAU, z_poutre - PIEU_HORS_SOL, z_poutre - PIEU_HORS_SOL,
            ))

    # Poutres le long de x sur chaque file de poteaux ; celles de rive au ras.
    bandes_y = []
    for j, y in enumerate(ys, 1):
        y0 = min(max(y - largeur_poutre / 2, 0), profondeur - largeur_poutre)
        bandes_y.append((y0, y0 + largeur_poutre))
        poutre = _boite(
            f"Poutre y{j}", GROUPE_CHASSIS, "Poutre", POUTRE_SECTION,
            0, y0, z_poutre, largeur, largeur_poutre, hauteur_poutre, largeur,
        )
        pieces.append(poutre)
        # Deux boulons à chaque about, au travers de la poutre.
        for x in (BOULON_DU_BOUT, largeur - BOULON_DU_BOUT):
            for dz in BOULONS_POUTRE_Z:
                boulonner(poutre, q.BOULON_M12x140,
                          FreeCAD.Vector(x, y0, z_poutre + dz),
                          FreeCAD.Vector(x, y0 + largeur_poutre, z_poutre + dz))

    # Traverses le long de y, entre les poutres, sur chaque file de poteaux.
    for i, x in enumerate(xs, 1):
        x0 = min(max(x - largeur_poutre / 2, 0), largeur - largeur_poutre)
        for j, ((_, fin), (debut, _)) in enumerate(zip(bandes_y, bandes_y[1:]), 1):
            traverse = _boite(
                f"Traverse x{i} travée {j}", GROUPE_CHASSIS, "Traverse",
                POUTRE_SECTION, x0, fin, z_poutre,
                largeur_poutre, debut - fin, hauteur_poutre, debut - fin,
            )
            pieces.append(traverse)
            for y in (fin + BOULON_DU_BOUT, debut - BOULON_DU_BOUT):
                for dz in BOULONS_POUTRE_Z:
                    boulonner(traverse, q.BOULON_M12x140,
                              FreeCAD.Vector(x0, y, z_poutre + dz),
                              FreeCAD.Vector(x0 + largeur_poutre, y, z_poutre + dz))

    # Contreventement : une diagonale par travée sur les quatre faces.
    z_pied, z_tete = PIEU_HORS_SOL, z_poutre
    for face, (coords, le_long_de_x, plan) in {
        "avant": (xs, True, 0),
        "arrière": (xs, True, profondeur - DIAGONALE),
        "gauche": (ys, False, 0),
        "droite": (ys, False, largeur - DIAGONALE),
    }.items():
        for k, (a, b) in enumerate(zip(coords, coords[1:]), 1):
            diagonale, formes = _diagonale(
                f"Diagonale {face} travée {k}",
                a + POTEAU / 2, b - POTEAU / 2, plan, z_pied, z_tete, le_long_de_x,
            )
            pieces.append(diagonale)
            for forme in formes:
                q.ajouter(boulons, q.BOULON_M12x40, forme, GROUPE_CHASSIS, diagonale)
    pieces += [
        pieu(f"Pieu x{i} y{j}", x, y)
        for j, y in enumerate(ys, 1)
        for i, x in enumerate(xs, 1)
    ]
    return pieces + boulons.liste()
