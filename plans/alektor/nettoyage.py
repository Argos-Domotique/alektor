"""Le Nettoyage : sous-ensemble autonome du modèle (spec `choix-nettoyage`).

Il pourra sortir dans son propre dépôt-produit, comme la porte Thyra : tout ce
qu’il dessine vit ici, dans un seul groupe, avec sa section dans la liste
chiffrée. Ce qu’il demande au reste du poulailler :

- **place** : dans le plénum, une travée par bande entre deux lisses d’appui,
  du dessus du châssis au dessous des lambourdes (195 mm), et le passage de
  chaque bande dans le Pignon technique (abri.py) ; dehors, au-dessus de la
  console (pignon.py), au-dessus de la PHE ;
- **alimentation** : 24 V continu pour le motoréducteur (moins d’une minute de
  marche par jour) ; le coffret la fournit (`choix-coffret`) ;
- **capteurs** : un capteur de rotation à effet Hall sur un rouleau du fond,
  lu par le boîtier du poulailler (tapis bloqué ou qui patine).

Repère : celui de l’Abri (voir abri.py), le Pignon technique est le mur gauche
(x = 0). Par bande, du bas vers le haut :

- des **tasseaux** posés sur le châssis le long de la bande, taillés à 2 %, qui
  portent sur toute sa surface un **fond** en contreplaqué extérieur : il
  descend vers le Pignon technique et sort de l’Abri, en porte-à-faux, jusqu’au
  bout du tapis au-dessus de la console ;
- une **membrane** EPDM 1,14 mm sur le fond, relevée sur des **rives** en
  tasseau tout autour : c’est le Bac de rétention ; l’eau du lavage sort à son
  point bas par le **trop-plein**, un tube PVC qui déverse sur le filtre ;
- la **bande**, une boucle sans fin en polypropylène 1 mm, tendue entre le
  **rouleau du fond** (dans l’Abri, deux **tendeurs à vis**) et le **rouleau
  extérieur**, commun aux bandes et entraîné par le **motoréducteur** 24 V posé
  au bout ; les rouleaux tournent dans des **paliers** posés sur les rives ;
- au bout, dehors, le **racleur** (lame plaquée par deux ressorts contre la
  bande sur le rouleau extérieur) fait tomber les fientes dans le bac à fientes
  de la console (ADR 0004).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import FreeCAD
import Part

from alektor import abri, pignon
from alektor.chassis import ACIER
from alektor.piece import Collecte, Piece
from parametres import Parametres

V = FreeCAD.Vector

GROUPE = "Nettoyage"

# Matériaux réels (un rendu chacun dans export.MATERIAUX).
BOIS = abri.BOIS
CONTREPLAQUE = "Contreplaqué extérieur CTBX 15 mm"
EPDM = "Membrane EPDM 1,14 mm"
PVC = "PVC gris d’évacuation"
POLYPROPYLENE = "Polypropylène blanc 1 mm, boucle soudée en usine"
POLYMERE = "Polymère sans graissage (palier igus)"
INOX = "Inox A2"
RACLEUR = "Lame polyuréthane sur cornière galvanisée, deux ressorts"
MOTEUR = "Motoréducteur à vis sans fin, carter aluminium"
CAPTEUR = "Boîtier plastique étanche, aimant"

# Le Bac de rétention.
PENTE = 0.02  # vers le Pignon technique
SORTIE = 300  # du bord intérieur de la console au bout du fond (sous lui, le filtre)
JEU = 10  # entre le fond et le mur opposé au Pignon technique
TASSEAU = 45  # largeur d’un tasseau taillé dans un 45×95
TASSEAU_BAS = 10  # hauteur du tasseau au point bas
TASSEAU_PAS = 300  # entraxe au plus, sous le fond
FOND = 15
MEMBRANE = 1.14
RIVE = (27, 40)  # largeur, hauteur
TROP_PLEIN = 40  # diamètre
TROP_PLEIN_DESSOUS = 8  # sous le dessus du châssis (le filtre est 10 mm plus bas)

# Le tapis.
ROULEAU = 60.3  # diamètre (tube galvanisé Ø60,3×2,9)
ROULEAU_SECTION = "Tube Ø60,3×2,9, axes Ø20"
BANDE = 1
BANDE_RETRAIT = 20  # de chaque bout du rouleau au bord de la bande
JEU_HAUT = 4  # sous les lambourdes
JEU_ROULEAU = 7  # entre un rouleau et la rive de bout
PALIER = 50  # le long de x
PALIER_DESSUS = 25  # au-dessus de l’axe
TENDEUR_TIGE = 12  # diamètre
TENDEUR_DESSUS = 15  # de la patte de tension, au-dessus de l’axe

# Le racleur : lame, cornière, ressorts, devant le rouleau extérieur.
LAME = (8, 45)  # épaisseur, hauteur (le bas sous l’axe)
CORNIERE = (40, 4)
RESSORT = (11, 16)  # longueur, diamètre

# Le motoréducteur, au bout du rouleau extérieur, et le capteur.
MOTEUR_CORPS = (120, 200, 80)  # le long de x, de y, hauteur
MOTEUR_JEU = 5
CAPTEUR_CORPS = (28, 30)  # le long de x, hauteur


@dataclass(frozen=True)
class Plenum:
    """Les cotes du Nettoyage dans le plénum (mm)."""

    bandes: tuple[tuple[float, float], ...]
    x_bas: float  # bout extérieur du fond, au-dessus de la console
    x_haut: float  # bout intérieur du fond
    z_chassis: float  # dessus du châssis
    z_lambourdes: float  # dessous des lambourdes
    axe: float  # z de l’axe des rouleaux

    @staticmethod
    def depuis(p: Parametres) -> Plenum:
        imp = abri.Implantation(p)
        c = pignon.Console.depuis(p)
        z_lambourdes = imp.H + abri.LISSE_APPUI[1]
        return Plenum(
            bandes=tuple(imp.bandes()),
            x_bas=c.x1 - SORTIE,
            x_haut=imp.L - abri.MUR - JEU,
            z_chassis=imp.H,
            z_lambourdes=z_lambourdes,
            axe=z_lambourdes - JEU_HAUT - BANDE - ROULEAU / 2,
        )

    def dessous_fond(self, x: float) -> float:
        return self.z_chassis + TASSEAU_BAS + PENTE * (x - self.x_bas)

    def dessus_membrane(self, x: float) -> float:
        return self.dessous_fond(x) + FOND + MEMBRANE

    def dessus_rive(self, x: float) -> float:
        return self.dessus_membrane(x) + RIVE[1]

    @property
    def x_exterieur(self) -> float:
        """Axe du rouleau extérieur, au-dessus du bout du fond."""
        return self.x_bas + ROULEAU / 2

    @property
    def x_fond(self) -> float:
        """Axe du rouleau du fond, devant la rive de bout."""
        return self.x_haut - RIVE[0] - JEU_ROULEAU - ROULEAU / 2


def _rampe(pl: Plenum, x0, x1, y0, y1, dessous, epaisseur) -> Part.Shape:
    """Une plaque en pente de x0 à x1 : son dessous suit `dessous(x)`."""
    a, b = dessous(x0), dessous(x1)
    contour = Part.makePolygon([V(x0, y0, a), V(x1, y0, b), V(x1, y0, b + epaisseur),
                                V(x0, y0, a + epaisseur), V(x0, y0, a)])
    return Part.Face(contour).extrude(V(0, y1 - y0, 0))


def _tasseau(pl: Plenum, y0: float) -> Part.Shape:
    """Un tasseau posé à plat sur le châssis, taillé à la pente du fond."""
    x0, x1, z = pl.x_bas, pl.x_haut, pl.z_chassis
    contour = Part.makePolygon([V(x0, y0, z), V(x1, y0, z), V(x1, y0, pl.dessous_fond(x1)),
                                V(x0, y0, pl.dessous_fond(x0)), V(x0, y0, z)])
    return Part.Face(contour).extrude(V(0, TASSEAU, 0))


def _cylindre_y(x, y0, y1, z, diametre) -> Part.Shape:
    return Part.makeCylinder(diametre / 2, y1 - y0, V(x, y0, z), V(0, 1, 0))


def _boite(x0, x1, y0, y1, z0, z1) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _positions_tasseaux(y0: float, y1: float) -> list[float]:
    n = max(2, math.ceil((y1 - y0 - TASSEAU) / TASSEAU_PAS) + 1)
    pas = (y1 - y0 - TASSEAU) / (n - 1)
    return [y0 + k * pas for k in range(n)]


def _bac(pl: Plenum, y0: float, y1: float, lieu: str, pieces: Collecte) -> None:
    longueur = pl.x_haut - pl.x_bas
    tasseaux = _positions_tasseaux(y0, y1)
    for y in tasseaux:
        pieces.ajouter(GROUPE, "Tasseau de bac", BOIS, "45×95, taillé à 2 %", longueur,
                       _tasseau(pl, y), lieu)
    # Le trop-plein, au point bas, entre les deux tasseaux du milieu.
    k = (len(tasseaux) - 1) // 2
    y_tp = (tasseaux[k] + TASSEAU + tasseaux[k + 1]) / 2
    x_tp = pl.x_bas + RIVE[0] + TROP_PLEIN
    z_tp = pl.z_chassis - TROP_PLEIN_DESSOUS
    trou = Part.makeCylinder(TROP_PLEIN / 2, 500, V(x_tp, y_tp, z_tp))

    def dessus_fond(x):
        return pl.dessous_fond(x) + FOND

    fond = _rampe(pl, pl.x_bas, pl.x_haut, y0, y1, pl.dessous_fond, FOND).cut(trou)
    pieces.ajouter(GROUPE, "Fond de bac", CONTREPLAQUE,
                   f"CTBX 15 mm, largeur {round(y1 - y0)}", longueur, fond, lieu)

    # La membrane : sur tout le fond, relevée contre les rives.
    r, h = RIVE
    nappe = _rampe(pl, pl.x_bas, pl.x_haut, y0, y1, dessus_fond, MEMBRANE)
    releves = [
        _rampe(pl, pl.x_bas + r, pl.x_haut - r, y0 + r, y0 + r + MEMBRANE,
               pl.dessus_membrane, h),
        _rampe(pl, pl.x_bas + r, pl.x_haut - r, y1 - r - MEMBRANE, y1 - r,
               pl.dessus_membrane, h),
        _rampe(pl, pl.x_bas + r, pl.x_bas + r + MEMBRANE, y0 + r, y1 - r,
               pl.dessus_membrane, h),
        _rampe(pl, pl.x_haut - r - MEMBRANE, pl.x_haut - r, y0 + r, y1 - r,
               pl.dessus_membrane, h),
    ]
    membrane = nappe.fuse(releves).removeSplitter().cut(trou)
    developpe = 2 * (r + h)
    pieces.ajouter(GROUPE, "Membrane de bac", EPDM,
                   f"EPDM 1,14 mm, largeur {round(y1 - y0 + developpe)}",
                   longueur + developpe, membrane, lieu)

    # Les rives, posées sur la membrane : deux le long, deux en bout.
    for ya, yb in ((y0, y0 + r), (y1 - r, y1)):
        pieces.ajouter(GROUPE, "Rive de bac", BOIS, "27×40", longueur,
                       _rampe(pl, pl.x_bas, pl.x_haut, ya, yb, pl.dessus_membrane, h),
                       lieu)
    for xa, xb in ((pl.x_bas, pl.x_bas + r), (pl.x_haut - r, pl.x_haut)):
        pieces.ajouter(GROUPE, "Rive de bac", BOIS, "27×40", y1 - y0 - 2 * r,
                       _rampe(pl, xa, xb, y0 + r, y1 - r, pl.dessus_membrane, h), lieu)

    hauteur = pl.dessus_membrane(x_tp) - z_tp
    pieces.ajouter(GROUPE, "Trop-plein", PVC, "Tube PVC Ø40 et collerette", hauteur,
                   Part.makeCylinder(TROP_PLEIN / 2, hauteur, V(x_tp, y_tp, z_tp)), lieu)


def _palier(pl: Plenum, x: float, ya: float, yb: float) -> Part.Shape:
    """Un palier sur la rive (ya, yb), centré sur l’axe x : du dessus de la rive
    à PALIER_DESSUS au-dessus de l’axe."""
    x0, x1 = x - PALIER / 2, x + PALIER / 2
    return _boite(x0, x1, ya, yb, pl.dessus_rive(x1), pl.axe + PALIER_DESSUS)


def _tapis(pl: Plenum, y0: float, y1: float, lieu: str, pieces: Collecte) -> None:
    r = RIVE[0]
    xe, xf, z = pl.x_exterieur, pl.x_fond, pl.axe
    # La bande : une boucle autour des deux rouleaux.
    b0, b1 = y0 + r + BANDE_RETRAIT, y1 - r - BANDE_RETRAIT
    rayon = ROULEAU / 2

    def stade(ray):
        corps = _boite(xe, xf, b0, b1, z - ray, z + ray)
        return corps.fuse([_cylindre_y(xe, b0, b1, z, 2 * ray),
                           _cylindre_y(xf, b0, b1, z, 2 * ray)])

    boucle = stade(rayon + BANDE).cut(stade(rayon)).removeSplitter()
    developpe = 2 * (xf - xe) + math.pi * ROULEAU
    pieces.ajouter(GROUPE, "Bande du tapis", POLYPROPYLENE,
                   f"PP 1 mm, largeur {round(b1 - b0)}", developpe, boucle, lieu)

    # Le rouleau du fond, ses paliers et ses tendeurs.
    pieces.ajouter(GROUPE, "Rouleau du fond", ACIER, ROULEAU_SECTION, y1 - y0 - 2 * r,
                   _cylindre_y(xf, y0 + r, y1 - r, z, ROULEAU), lieu)
    for ya, yb in ((y0, y0 + r), (y1 - r, y1)):
        pieces.ajouter(GROUPE, "Palier", POLYMERE, "Palier à rotule, alésage 20 mm",
                       PALIER, _palier(pl, xf, ya, yb), lieu)
        # Tige filetée du palier à la patte de tension, sur la rive de bout.
        x_tige = xf + PALIER / 2
        tige = Part.makeCylinder(TENDEUR_TIGE / 2, pl.x_haut - x_tige,
                                 V(x_tige, (ya + yb) / 2, z), V(1, 0, 0))
        patte = _boite(pl.x_haut - r, pl.x_haut, ya, yb, pl.dessus_rive(pl.x_haut),
                       z + TENDEUR_DESSUS)
        pieces.ajouter(GROUPE, "Tendeur à vis", INOX, "Tige M12 et patte de tension",
                       pl.x_haut - x_tige, tige.fuse(patte).removeSplitter(), lieu)

    # Le racleur, devant la bande sur le rouleau extérieur.
    devant = xe - rayon - BANDE
    epaisseur, hauteur = LAME
    aile, ep = CORNIERE
    longueur, diametre = RESSORT
    lame = _boite(devant - epaisseur, devant, y0 + r, y1 - r, z - hauteur, z)
    x_c = devant - epaisseur
    corniere = _boite(x_c - aile, x_c, y0 + r, y1 - r, z - hauteur, z - hauteur + ep).fuse(
        _boite(x_c - ep, x_c, y0 + r, y1 - r, z - hauteur, z - hauteur + aile))
    ressorts = [Part.makeCylinder(diametre / 2, longueur,
                                  V(x_c - aile - longueur, y, z - hauteur + aile / 2),
                                  V(1, 0, 0))
                for y in (y0 + r + 150, y1 - r - 150)]
    racleur = lame.fuse([corniere, *ressorts]).removeSplitter()
    pieces.ajouter(GROUPE, "Racleur", RACLEUR, f"Lame de {round(y1 - y0 - 2 * r)}",
                   y1 - y0 - 2 * r, racleur, lieu)


def _commun(pl: Plenum, pieces: Collecte) -> None:
    r = RIVE[0]
    y_a, y_b = pl.bandes[0][0], pl.bandes[-1][1]
    xe, z = pl.x_exterieur, pl.axe
    pieces.ajouter(GROUPE, "Rouleau extérieur", ACIER, ROULEAU_SECTION,
                   y_b - y_a - 2 * r, _cylindre_y(xe, y_a + r, y_b - r, z, ROULEAU))
    for ya, yb in ((y_a, y_a + r), (y_b - r, y_b)):
        pieces.ajouter(GROUPE, "Palier", POLYMERE, "Palier à rotule, alésage 20 mm",
                       PALIER, _palier(pl, xe, ya, yb), "extérieur")
    mx, my, mz = MOTEUR_CORPS
    y0 = y_b + MOTEUR_JEU
    pieces.ajouter(GROUPE, "Motoréducteur du tapis", MOTEUR, "24 V, 25 N·m", my,
                   _boite(xe - mx / 2, xe + mx / 2, y0, y0 + my, z - mz / 2, z + mz / 2))
    # Le capteur sur la rive, contre le palier du rouleau du fond de la bande 1.
    cx, cz = CAPTEUR_CORPS
    x1 = pl.x_fond - PALIER / 2 - 2
    pieces.ajouter(GROUPE, "Capteur de rotation", CAPTEUR, "Effet Hall, 24 V", cx,
                   _boite(x1 - cx, x1, y_a, y_a + r, pl.dessus_rive(x1),
                          pl.dessus_rive(x1) + cz))


def nettoyage(p: Parametres) -> list[Piece]:
    pl = Plenum.depuis(p)
    pieces = Collecte((GROUPE,))
    for k, (y0, y1) in enumerate(pl.bandes, 1):
        lieu = f"bande {k}"
        _bac(pl, y0, y1, lieu, pieces)
        _tapis(pl, y0, y1, lieu, pieces)
    _commun(pl, pieces)
    return pieces.liste()
