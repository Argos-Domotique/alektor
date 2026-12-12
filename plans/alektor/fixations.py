"""Où va chaque fixation du Tapis et des bacs de rétention (ticket #50) : un
emplacement par vis, boulon, écrou, rondelle, équerre, charnière, ressort…,
calculé depuis les cotes du modèle (alektor/nettoyage.py).

Le modèle ne dessine pas la visserie du nettoyage, et la liste chiffrée la
compte par règles ; le guide de montage, lui, la montre à sa place. Un test
compare les deux, référence par référence, et vérifie qu’aucune vis ne touche
l’acier, une autre vis ni une pièce qui tourne.

Les emplacements sont rangés par **lot** : ce qu’une sous-étape du guide pose
en une opération.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import FreeCAD
import Part

from alektor import nettoyage as n
from alektor.modele import Modele
from alektor.notice import Point

V = FreeCAD.Vector
BAS: Point = (0.0, 0.0, -1.0)
HAUT: Point = (0.0, 0.0, 1.0)
VERS_FOND: Point = (1.0, 0.0, 0.0)
VERS_PIGNON: Point = (-1.0, 0.0, 0.0)

VIS_60 = "VIS-INOX-5x60"
VIS_100 = "VIS-INOX-6x100"
VIS_30 = "VIS-INOX-4x30"
EQUERRE = "EQUERRE-40x60x60"
ECROU_M10 = (17, 8)  # sur plats, hauteur
RONDELLE_M10 = (27, 2)  # diamètre, épaisseur


@dataclass(frozen=True)
class Emplacement:
    reference: str  # de plans/prix.csv
    point: Point  # sous la tête, ou sous l’écrou
    sens: Point  # où elle s’enfonce (vers la pièce, pour un écrou)
    sur: str  # le nom de la pièce où elle entre
    forme: Part.Shape | None = None  # ce qui se dessine ; None : un symbole


def _ecrou(x: float, y: float, z: float, sens: int) -> Part.Shape:
    plats, hauteur = ECROU_M10
    rayon = plats / math.sqrt(3)
    coins = [V(x, y + rayon * math.cos(math.radians(60 * k)), z + rayon * math.sin(math.radians(60 * k)))
             for k in range(6)]
    return Part.Face(Part.makePolygon(coins + coins[:1])).extrude(V(sens * hauteur, 0, 0))


def equerre_moteur(x0: float, y_pli: float, z_pli: float) -> Part.Shape:
    """Une équerre du moteur : une aile à plat sous la patte (dessus à z_pli),
    l’autre qui descend contre la cale (face à y_pli)."""
    _, largeur, _, ep = n.TENDEUR_EQUERRE
    aile = 60
    return Part.makeBox(largeur, aile, ep, V(x0, y_pli, z_pli - ep)).fuse(
        Part.makeBox(largeur, ep, aile, V(x0, y_pli, z_pli - aile))).removeSplitter()


def tapis(modele: Modele) -> dict[str, tuple[Emplacement, ...]]:
    """Les emplacements du bloc « Tapis et bacs de rétention », par lot."""
    pl = n.Plenum.depuis(modele.parametres)
    r = n.RIVE[0]
    lots: dict[str, list[Emplacement]] = {}
    connues = {p.nom for p in modele.groupe(n.GROUPE_TAPIS)}

    def poser(lot, reference, point, sens, sur, forme=None):
        if sur not in connues:
            raise KeyError(f"aucune pièce « {sur} » dans le modèle")
        lots.setdefault(lot, []).append(
            Emplacement(reference, tuple(round(c, 3) for c in point), sens, sur, forme))

    for k, (y0, y1) in enumerate(pl.bandes, 1):
        b = f"bande {k}"
        longueur = pl.x_haut - pl.x_bas
        # Le fond : une rangée sur l’axe de chaque tasseau.
        for y in n._positions_tasseaux(y0, y1):
            for s, reference in n.vis_du_fond(longueur):
                x = pl.x_bas + s
                poser("fond", reference, (x, y + n.TASSEAU / 2, pl.dessous_fond(x) + n.FOND), BAS,
                      f"Fond de bac {b} 1")
        # Les rives : deux le long, deux en bout.
        for i, y in ((1, y0 + r / 2), (2, y1 - r / 2)):
            for s in n.rangee(longueur, n.VIS_RIVE_RETRAIT, n.VIS_PAS):
                x = pl.x_bas + s
                poser("rives", VIS_60, (x, y, pl.dessus_rive(x)), BAS, f"Rive de bac {b} {i}")
        for i, x in ((3, pl.x_bas + r / 2), (4, pl.x_haut - r / 2)):
            for s in n.rangee(y1 - y0 - 2 * r, n.VIS_RIVE_RETRAIT, n.VIS_PAS):
                poser("rives", VIS_60, (x, y0 + r + s, pl.dessus_rive(x)), BAS, f"Rive de bac {b} {i}")
        # Le rouleau du fond et ses axes, ses cales, ses paliers.
        _axes(poser, "axes du fond", pl, pl.x_fond, y0 + r + n.ROULEAU_JEU, y1 - r - n.ROULEAU_JEU,
              f"Rouleau du fond {b} 1")
        for i, y in ((1, y0 + r / 2), (2, y1 - r / 2)):
            if pl.cale_au_fond:
                _cale(poser, pl, "fond", pl.x_fond - n.CALE_PALIER["fond"] / 2, y,
                      f"Cale de palier {b} {i}")
            _palier(poser, "paliers du fond", pl, pl.x_fond, y, f"Palier {b} {i}")
            _tendeur(poser, pl, y, f"Tendeur à vis {b} {i}")
        _racleur(poser, pl, y0, y1, b)

    y_a, y_b = pl.bandes[0][0], pl.bandes[-1][1]
    _axes(poser, "axes du rouleau extérieur", pl, pl.x_exterieur, y_a + r, y_b - r,
          "Rouleau extérieur 1")
    for i, y in ((1, y_a + r / 2), (2, y_b - r / 2)):
        _cale(poser, pl, "extérieur", pl.x_bas, y, f"Cale de palier extérieur {i}")
        _palier(poser, "paliers extérieurs", pl, pl.x_exterieur, y, f"Palier extérieur {i}")
    _moteur(poser, pl, y_b)
    _capteur(poser, pl, y_a)
    return {lot: tuple(places) for lot, places in lots.items()}


def _axes(poser, lot, pl, x, y0, y1, sur) -> None:
    """Les deux axes soudés aux bouts d’un rouleau."""
    for y, sens in ((y0, -1.0), (y1, 1.0)):
        poser(lot, "AXE-INOX-20", (x, y, pl.axe), (0.0, sens, 0.0), sur)


def _cale(poser, pl, bout, x0, y, sur) -> None:
    for s in n.CALE_VIS[bout]:
        poser(f"cales {bout}", VIS_100, (x0 + s, y, pl.assise_palier - n.CALE_VIS_NOYEE[bout]), BAS, sur)


def _palier(poser, lot, pl, x, y, sur) -> None:
    demi = n.PALIER_TROUS[0] / 2
    for dx in (-demi, demi):
        poser(lot, VIS_100, (x + dx, y, pl.assise_palier + 3), BAS, sur)


def _tendeur(poser, pl, y, sur) -> None:
    x_aile = pl.x_fond - n.TENDEUR_RECUL
    ep = n.TENDEUR_EQUERRE[3]
    z0 = pl.dessus_rive(x_aile) + ep
    for s in n.TENDEUR_VIS:
        poser("équerres des tendeurs", VIS_60, (x_aile - s, y, z0), BAS, sur)
    longueur = n.TENDEUR_TIGE[1]
    bout = pl.x_fond - n.PALIER_HAUT / 2
    poser("tiges", "TIGE-FILETEE-M10", (bout - longueur, y, pl.axe), VERS_FOND, sur)
    d, e = RONDELLE_M10
    # Une rondelle et un écrou de chaque côté de l’aile : celui du côté du
    # palier tend la bande, l’autre bloque.
    for x, vers, dehors in ((x_aile, VERS_PIGNON, 1), (x_aile - ep, VERS_FOND, -1)):
        rondelle = Part.makeCylinder(d / 2, e, V(x, y, pl.axe), V(dehors, 0, 0))
        poser("tiges", "INOX-RONDELLE-M10", (x, y, pl.axe), vers, sur, rondelle)
        x_ecrou = x + dehors * e
        poser("tiges", "INOX-ECROU-M10", (x_ecrou, y, pl.axe), vers, sur,
              _ecrou(x_ecrou, y, pl.axe, dehors))


def _racleur(poser, pl, y0, y1, b) -> None:
    r = n.RIVE[0]
    epaisseur, hauteur = n.LAME
    sur, rive = f"Racleur {b} 1", f"Rive de bac {b} 3"
    dos = pl.x_exterieur - n.ROULEAU / 2 - n.BANDE  # la face de la lame côté bande
    face = dos - epaisseur - n.CORNIERE[1]  # celle de la cornière, dehors
    bas = pl.axe - hauteur
    largeur = y1 - y0 - 2 * r
    retrait, pas, h = n.LAME_VIS

    def boulon(lot, y, z):
        poser(lot, "INOX-TH-M4x25", (dos, y, z), VERS_PIGNON, sur)
        poser(lot, "INOX-ECROU-FREIN-M4", (face, y, z), VERS_FOND, sur)

    for s in n.rangee(largeur, retrait, pas):
        boulon("lames", y0 + r + s, bas + h)
    # Les charnières : la broche juste sous le dessus de la rive de bout, une
    # aile sur la rive, l’autre au dos de la lame.
    ouverte, ep = n.CHARNIERE
    le_long, travers = n.CHARNIERE_TROUS
    broche = pl.dessus_rive(pl.x_bas) - n.CHARNIERE_SOUS
    for s in (n.CHARNIERE_BOUT, largeur - n.CHARNIERE_BOUT):
        y = y0 + r + s
        coin = V(pl.x_bas - ep, y - ouverte / 2, broche - ouverte / 2)
        forme = Part.makeBox(ep, ouverte, ouverte, coin).fuse(
            Part.makeCylinder(1.5, ouverte, V(pl.x_bas - ep, y - ouverte / 2, broche), V(0, 1, 0)))
        poser("charnières", "CHARNIERE-INOX-40", (pl.x_bas - ep, y, broche), VERS_PIGNON, sur, forme)
        for dy in (-le_long / 2, le_long / 2):
            boulon("charnières", y + dy, broche + travers / 2)
            poser("articulation", VIS_30, (pl.x_bas - ep, y + dy, broche - travers / 2), VERS_FOND, rive)
    # Les ressorts : du premier boulon de la cornière au flanc de la rive
    # longue, sous le rouleau.
    du_bout, dessous = n.RESSORT_VIS
    x = pl.x_bas + du_bout
    z = pl.dessus_rive(x) - dessous
    for i, flanc, vers, s in ((1, y0 + r, -1.0, retrait), (2, y1 - r, 1.0, largeur - retrait)):
        vis = (x, flanc - vers * (10 + n.MEMBRANE), z)  # sa tête dépasse de 10 mm
        longue = f"Rive de bac {b} {i}"
        poser("ressorts", VIS_30, vis, (0.0, vers, 0.0), longue)
        depart = (dos + 4, y0 + r + s, bas + h)
        corps = V(*vis) - V(*depart)
        poser("ressorts", "RESSORT-TRACTION-10", depart, VERS_FOND, sur,
              Part.makeCylinder(n.RESSORT / 2, corps.Length, V(*depart), corps))


def _moteur(poser, pl, y_b) -> None:
    moteur, cale = "Motoréducteur du tapis 1", "Cale de palier extérieur 2"
    largeur, ep = n.TENDEUR_EQUERRE[1], n.TENDEUR_EQUERRE[3]
    dx, dy = n.MOTEUR_PATTES
    z = pl.axe - n.MOTEUR_AXE  # le dessous du carter
    y = y_b + n.MOTEUR_JEU + n.MOTEUR_CARTER[1] / 2 - dy / 2
    bord = n.MOTEUR_EQUERRE_BORD
    for signe in (-1, 1):
        # Le trou de la patte près d’un bord de l’équerre, les vis près de
        # l’autre : celles de la patte extérieure tombent ainsi dans la cale.
        x = pl.x_exterieur + signe * dx / 2
        x0 = x - bord
        poser("pattes du moteur", EQUERRE, (x0 + largeur / 2, y_b, z), HAUT, moteur,
              equerre_moteur(x0, y_b, z))
        poser("pattes du moteur", "INOX-TH-M6x20", (x, y, z - ep), HAUT, moteur)
        poser("pattes du moteur", "INOX-ECROU-FREIN-M6", (x, y, z + 8), BAS, moteur)
        for sous in n.MOTEUR_EQUERRE_VIS:
            poser("équerres du moteur", VIS_30, (x0 + largeur - bord, y_b + ep, z - sous),
                  (0.0, -1.0, 0.0), cale)


def _capteur(poser, pl, y_a) -> None:
    ep = n.CAPTEUR_CALE[0]
    x = pl.x_fond - n.CAPTEUR_CALE_X - ep  # sa face côté pignon
    haut, ys = n.CAPTEUR_CALE_VIS
    biais = round(math.sqrt(0.5), 6)
    for y in ys:
        poser("cale du capteur", VIS_60, (x, y_a + y, pl.dessus_rive(x + ep) + haut),
              (biais, 0.0, -biais), "Cale du capteur 1")
    d, e = n.AIMANT
    x_rouleau = pl.x_fond - n.ROULEAU / 2
    poser("aimant", "AIMANT-10x3", (x_rouleau, y_a + n.CAPTEUR_Y, pl.axe), VERS_FOND,
          "Rouleau du fond bande 1 1",
          Part.makeCylinder(d / 2, e, V(x_rouleau - e, y_a + n.CAPTEUR_Y, pl.axe), V(1, 0, 0)))
