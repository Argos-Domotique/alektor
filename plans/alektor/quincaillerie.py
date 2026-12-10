"""La quincaillerie structurelle, dessinée simplifiée à sa place dans la vue 3D.

Boulons, sabots et équerres sont des formes simples (cylindres, plaques), dans
leur propre groupe « Quincaillerie » pour être masqués d’une case. Chaque objet
porte sa Fixation : sa référence de ``plans/prix.csv``, le sous-ensemble dont
il est la quincaillerie et les pièces qu’il assemble. Pour une référence
dessinée, le chiffrage compte les objets placés (une seule source) ; les vis ne
sont pas dessinées et gardent leurs règles de calcul (chiffrage.py).

Le placement revient au module qui dessine les pièces fixées (châssis, abri,
préau, accès) : lui seul connaît leurs cotes. Ce module donne les formes et les
sortes.

Une ferrure vendue avec la pièce qu’elle équipe (gonds du portillon, crochets
des limons) est dessinée sous une Sorte sans référence : elle n’est jamais
chiffrée à part.
"""

from __future__ import annotations

from dataclasses import dataclass

import FreeCAD
import Part

from alektor.piece import Collecte, Fixation, Piece

V = FreeCAD.Vector

GROUPE = "Quincaillerie"
MATERIAU = "Acier galvanisé, quincaillerie"
# Ce qui dépasse des pièces fixées : tête, écrou, épaisseur d’une aile (mm).
SAILLIE_MAX = 10


@dataclass(frozen=True)
class Sorte:
    """Une référence de quincaillerie telle que la vue 3D la dessine."""

    reference: str
    designation: str
    section: str
    longueur_mm: int
    diametre: float = 0  # boulons seulement


BOULON_M10x160 = Sorte("BOULON-M10x160", "Boulon M10×160",
                       "Tête hexagonale, écrou et 2 rondelles", 160, 10)
BOULON_M12x40 = Sorte("BOULON-M12x40", "Boulon M12×40",
                      "Tête hexagonale classe 8.8, écrou et 2 rondelles", 40, 12)
BOULON_M12x140 = Sorte("BOULON-M12x140", "Boulon M12×140",
                       "Tête hexagonale classe 8.8, écrou et 2 rondelles", 140, 12)
SABOT_45x95 = Sorte("SABOT-45x95", "Sabot 45×95",
                    "Tôle 2 mm, ailes intérieures", 85)
EQUERRE_90 = Sorte("EQUERRE-90", "Équerre 90",
                   "Équerre renforcée, tôle 3 mm", 90)
BOULON_M10x120 = Sorte("BOULON-M10x120", "Boulon M10×120",
                       "Tête hexagonale, écrou et 2 rondelles", 120, 10)
BOULON_M12x160 = Sorte("BOULON-M12x160", "Boulon M12×160",
                       "Tête hexagonale, écrou et 2 rondelles", 160, 12)
BOULON_M12x200 = Sorte("BOULON-M12x200", "Boulon M12×200",
                       "Tête hexagonale, écrou et 2 rondelles", 200, 12)
SABOT_45x145 = Sorte("SABOT-45x145", "Sabot 45×145",
                     "Tôle 2 mm, joues et ailes sur l’appui", 100)
ETRIER_63x175 = Sorte("ETRIER-63x175", "Étrier 63×175",
                      "Tôle 2 mm, à ailes extérieures", 140)
PIED_POTEAU_U120 = Sorte("PIED-POTEAU-U120", "Pied de poteau U120",
                         "Platine et deux joues, tôle 4 mm", 200)
PIED_POTEAU_U90 = Sorte("PIED-POTEAU-U90", "Pied de poteau U90",
                        "Platine et deux joues, tôle 4 mm", 150)
GONDS_LOQUET = Sorte("GONDS-LOQUET", "Gonds et loquet",
                     "Paire de gonds et loquet", 60)
# Vendus avec la pièce qu’ils équipent : sans référence, jamais chiffrés à part.
GONDS_LOQUET_FOURNIS = Sorte("", "Gonds et loquet",
                             "Fournis avec la porte", 60)
CROCHET_LIMON = Sorte("", "Crochet d’accrochage",
                      "Fourni avec le limon, démontable", 90)

TOLE_SABOT = 2
PROFONDEUR_SABOT = 60
TOLE_EQUERRE = 3
TOLE_PIED = 4
TOLE_FERRURE = 6  # gonds, loquet, crochet : ce qui dépasse de la pièce
EQUERRE = (40, 90, 30)  # largeur, aile contre la pièce, aile sur l’appui


def collecte() -> Collecte:
    return Collecte((GROUPE,))


def ajouter(pieces: Collecte, sorte: Sorte, forme: Part.Shape,
            sous_ensemble: str, *fixees: Piece) -> Piece:
    """Range un objet dans le groupe Quincaillerie, nommé d’après la première
    pièce qu’il fixe : « Boulon M12×140 Poutre y1 2 »."""
    return pieces.ajouter(
        GROUPE, sorte.designation, MATERIAU, sorte.section, sorte.longueur_mm,
        forme, fixees[0].nom,
        Fixation(sorte.reference, sous_ensemble, tuple(p.nom for p in fixees)),
    )


def boite(x0, x1, y0, y1, z0, z1) -> Part.Shape:
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def boulon(diametre: float, debut: FreeCAD.Vector, fin: FreeCAD.Vector,
           tete: str = "saillante", ecrou: bool = True) -> Part.Shape:
    """Une tige de `debut` à `fin` (le serrage), la tête côté `debut` et
    l’écrou au-delà de `fin`. Une tête « noyée » est logée dans un lamage, sous
    la face de `debut` ; « aucune » : la tête est cachée dans le tube."""
    axe = fin - debut
    u = FreeCAD.Vector(axe)
    u.normalize()
    rayon, hauteur = 0.85 * diametre, 0.7 * diametre
    morceaux = [Part.makeCylinder(diametre / 2, axe.Length, debut, u)]
    if tete == "saillante":
        morceaux.append(Part.makeCylinder(rayon, hauteur, debut - u * hauteur, u))
    elif tete == "noyee":
        morceaux.append(Part.makeCylinder(rayon, hauteur, debut, u))
    if ecrou:
        morceaux.append(Part.makeCylinder(rayon, hauteur, fin, u))
    forme = morceaux[0].fuse(morceaux[1:]) if len(morceaux) > 1 else morceaux[0]
    return forme.removeSplitter()


def sabot(largeur: float, hauteur: float, sens: int,
          joues: tuple[bool, bool] = (True, True)) -> Part.Shape:
    """Un sabot sur le bout d’une solive de `largeur`, repère : bout de la
    solive en y = 0 contre son appui, solive vers y·sens, x de 0 à `largeur`,
    dessous en z = 0, rien en dessous. Le fond et les joues l’enveloppent ; les ailes
    intérieures sont vissées sur l’appui. Une solive contre un mur n’a pas de
    joue de ce côté (`joues` : côté x = 0, côté x = largeur)."""
    t, p = TOLE_SABOT, sens * PROFONDEUR_SABOT
    x0 = -t if joues[0] else 0
    x1 = largeur + t if joues[1] else largeur
    morceaux = [boite(0, largeur, 0, sens * t, 0, hauteur)]
    if joues[0]:
        morceaux.append(boite(-t, 0, 0, p, 0, hauteur))
    if joues[1]:
        morceaux.append(boite(largeur, largeur + t, 0, p, 0, hauteur))
    # Dessiné sans rien sous la solive (le Tapis court dessous) : le fond est
    # logé dans ses 2 derniers millimètres.
    return boite(x0, x1, 0, p, 0, t).fuse(morceaux).removeSplitter()


def equerre(sens: int) -> Part.Shape:
    """Une équerre, repère : face de la pièce fixée dans le plan y = 0, la pièce
    du côté y·(−sens), dessus de l’appui en z = 0. Une aile monte contre la
    pièce, l’autre repose sur l’appui, vers y·sens ; largeur le long de x."""
    largeur, aile_piece, aile_appui = EQUERRE
    t = TOLE_EQUERRE
    return boite(0, largeur, 0, sens * t, 0, aile_piece).fuse(
        boite(0, largeur, 0, sens * aile_appui, 0, t)
    ).removeSplitter()



def plaques(*boites: Part.Shape) -> Part.Shape:
    """Une ferrure faite de plaques (gonds et loquet, crochet) : un seul objet."""
    return boites[0].fuse(list(boites[1:])).removeSplitter() if len(boites) > 1 \
        else boites[0]


def pied_de_poteau(x0, x1, y0, y1, z0, hauteur) -> Part.Shape:
    """Les deux joues d’un pied de poteau en U, contre les faces x0 et x1 d’un
    poteau qui pose en z0 ; sa platine, sous le poteau, n’est pas dessinée."""
    t = TOLE_PIED
    return plaques(boite(x0 - t, x0, y0, y1, z0, z0 + hauteur),
                   boite(x1, x1 + t, y0, y1, z0, z0 + hauteur))


AILE_SABOT = 30  # aile d’un sabot posée sur l’appui, à côté de la solive


def sabot_sur_appui(largeur, hauteur, profondeur,
                    joues: tuple[bool, bool] = (True, True)) -> Part.Shape:
    """Un sabot qui tient une solive posée sur son appui, repère : solive de
    x = 0 à `largeur`, appui de y = 0 à `profondeur`, dessus de l’appui en
    z = 0. Une joue contre chaque côté de la solive, son aile sur l’appui ;
    pas de joue du côté d’une pièce voisine (`joues` : côté x = 0, côté
    x = largeur)."""
    t, a = TOLE_SABOT, AILE_SABOT
    morceaux = []
    if joues[0]:
        morceaux += [boite(-t, 0, 0, profondeur, 0, hauteur),
                     boite(-t - a, -t, 0, profondeur, 0, t)]
    if joues[1]:
        morceaux += [boite(largeur, largeur + t, 0, profondeur, 0, hauteur),
                     boite(largeur + t, largeur + t + a, 0, profondeur, 0, t)]
    return plaques(*morceaux)
