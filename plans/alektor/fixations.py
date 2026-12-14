"""Où va chaque fixation du Tapis et des bacs de rétention (`tapis`, ticket #50),
des Bacs à fientes et du filtre (`bacs`, ticket #51), du Lavage (`lavage`, ticket
#52), et de la pose des portes (`portes`, ticket #60) : un emplacement par vis, boulon, écrou, rondelle, équerre, charnière, ressort,
raccord, collier…, calculé depuis
les cotes du modèle (alektor/nettoyage.py).

Le modèle ne dessine pas la visserie du nettoyage, et la liste chiffrée la
compte par règles ; le guide de montage, lui, la montre à sa place. Un test
compare les deux, référence par référence, et vérifie qu’aucune vis ne touche
l’acier, une autre vis ni une pièce qui tourne.

Les emplacements sont rangés par **lot** : ce qu’une sous-étape du guide pose
en une opération. Une fixation livrée avec sa pièce (les pattes du capot et
leurs vis) a pour référence son nom, dans FOURNIES : elle n’est pas chiffrée à
part.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import FreeCAD
import Part

from alektor import abri, nettoyage as n, pignon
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
VIS_ACIER = "VIS-BOIS-ACIER-5.5x60"
AGRAFE = "AGRAFES-INOX-140"
M4, ECROU_M4 = "INOX-TH-M4x25", "INOX-ECROU-FREIN-M4"
# Livrées avec le capot, le collecteur et les grilles, faits sur devis.
PATTE_CAPOT, VIS_CAPOT = "patte du capot", "vis du capot"
VIS_COLLECTEUR = "vis du collecteur"
CROCHET_GRILLE, PATTE_GRILLE = "crochet de la grille", "patte de la grille"
BOULON_GRILLE = "boulon de la grille"
# Livré avec chaque porte Thyra, sa rondelle avec lui.
TIRE_FOND = "tire-fond"
FOURNIES = frozenset({PATTE_CAPOT, VIS_CAPOT, VIS_COLLECTEUR, CROCHET_GRILLE, PATTE_GRILLE, BOULON_GRILLE,
                      TIRE_FOND})
# Ce qui s’applique sans avoir de place à soi : ni dessiné ni compté ici.
CONSOMMABLES = frozenset({"RUBAN-PTFE", "COLLE-PVC-RIGIDE"})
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


def _collecte(connues: set[str]):
    """Les lots à remplir, et de quoi y poser une fixation sur une pièce connue."""
    lots: dict[str, list[Emplacement]] = {}

    def poser(lot, reference, point, sens, sur, forme=None):
        if sur not in connues:
            raise KeyError(f"aucune pièce « {sur} » dans le modèle")
        lots.setdefault(lot, []).append(
            Emplacement(reference, tuple(round(c, 3) for c in point), sens, sur, forme))

    return lots, poser


def tapis(modele: Modele) -> dict[str, tuple[Emplacement, ...]]:
    """Les emplacements du bloc « Tapis et bacs de rétention », par lot."""
    pl = n.Plenum.depuis(modele.parametres)
    r = n.RIVE[0]
    lots, poser = _collecte({p.nom for p in modele.groupe(n.GROUPE_TAPIS)})

    ep, haut = n.APPUI
    retrait, pas, decale = n.APPUI_VIS
    x_appui = n.x_des_appuis(modele.parametres)
    for k, (y0, y1) in enumerate(n.travees_du_chassis(modele.parametres), 1):
        for rang, reference, noyee, dy in ((1, VIS_ACIER, ep - n.VIS_CHASSIS[1], 0), (2, VIS_60, 0, decale)):
            for s in n.rangee(y1 - y0 - 2 * decale, retrait - decale, pas):
                poser(f"appuis {rang}", reference,
                      (x_appui - rang * ep + noyee, y0 + decale + s + dy, pl.z_chassis - haut / 2), VERS_FOND,
                      f"Appui des tasseaux travée {k} {rang}")
    for k, (y0, y1) in enumerate(pl.bandes, 1):
        b = f"bande {k}"
        longueur = pl.x_haut - pl.x_bas
        # Les tasseaux sur le châssis, puis le fond : une rangée sur l’axe de chacun.
        for i, y in enumerate(n._positions_tasseaux(y0, y1), 1):
            for x, noyee in n.vis_du_chassis(pl, modele.parametres.abri_largeur * 1000):
                poser("tasseaux", VIS_ACIER, (x, y + n.TASSEAU / 2, pl.dessous_fond(x) - noyee), BAS,
                      f"Tasseau de bac {b} {i}")
            for s, reference in n.vis_du_fond(longueur):
                x = pl.x_bas + s
                poser("fond", reference, (x, y + n.TASSEAU / 2, pl.dessous_fond(x) + n.FOND), BAS,
                      f"Fond de bac {b} 1")
        # Les rives : deux le long, deux en bout.
        for i, y in ((1, y0 + r / 2), (2, y1 - r / 2)):
            for s in n.rangee(longueur, n.VIS_RIVE_RETRAIT, n.VIS_PAS):
                x = pl.x_bas + s
                poser("rives", VIS_60, (x, y, pl.dessus_bois_rive(x)), BAS, f"Rive de bac {b} {i}")
        for i, x in ((3, pl.x_bas + r / 2), (4, pl.x_haut - r / 2)):
            for s in n.rangee(y1 - y0 - 2 * r, n.VIS_RIVE_RETRAIT, n.VIS_PAS):
                poser("rives", VIS_60, (x, y0 + r + s, pl.dessus_bois_rive(x)), BAS, f"Rive de bac {b} {i}")
        # La membrane, agrafée sur le dessus des rives, près de leur bord extérieur.
        bord, retrait, pas = n.AGRAFE
        membrane = f"Membrane de bac {b} 1"
        for y in (y0 + bord, y1 - bord):
            for s in n.rangee(longueur, retrait, pas):
                x = pl.x_bas + s
                poser("agrafes", AGRAFE, (x, y, pl.dessus_rive(x)), BAS, membrane)
        for x in (pl.x_bas + bord, pl.x_haut - bord):
            for s in n.rangee(y1 - y0 - 2 * r, retrait, pas):
                poser("agrafes", AGRAFE, (x, y0 + r + s, pl.dessus_rive(x)), BAS, membrane)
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
        _cale(poser, pl, "extérieur", pl.x_bas - n.CALE_DEPASSE, y, f"Cale de palier extérieur {i}")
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
    dos = pl.x_lame  # la face de la lame côté bande
    devant = dos - epaisseur
    bas = pl.axe - hauteur
    largeur = y1 - y0 - 2 * r
    retrait, pas, h = n.LAME_VIS

    def boulon(lot, y, z, derriere):
        """La tête devant, où tombent les fientes ; l’écrou au dos."""
        poser(lot, M4, (devant, y, z), VERS_FOND, sur)
        poser(lot, ECROU_M4, (dos + derriere, y, z), VERS_PIGNON, sur)

    for s in n.rangee(largeur, retrait, pas):
        boulon("lames", y0 + r + s, bas + h, n.CORNIERE[1])
    # Les charnières : la broche juste sous le dessus de la rive de bout, une
    # aile sur la rive, l’autre au dos de la lame.
    ouverte, ep = n.CHARNIERE
    le_long, travers = n.CHARNIERE_TROUS
    broche = pl.dessus_rive(pl.x_bas) - n.CHARNIERE_SOUS
    face = pl.x_bas - n.MEMBRANE  # la membrane couvre la rive de bout
    for s in (n.CHARNIERE_BOUT, largeur - n.CHARNIERE_BOUT):
        y = y0 + r + s
        coin = V(face - ep, y - ouverte / 2, broche - ouverte / 2)
        forme = Part.makeBox(ep, ouverte, ouverte, coin).fuse(
            Part.makeCylinder(1.4, ouverte, V(face - ep / 2, y - ouverte / 2, broche), V(0, 1, 0)))
        poser("charnières", "CHARNIERE-INOX-40", (face - ep, y, broche), VERS_PIGNON, sur, forme)
        for dy in (-le_long / 2, le_long / 2):
            boulon("charnières", y + dy, broche + travers / 2, ep)
            poser("articulation", VIS_30, (face - ep, y + dy, broche - travers / 2), VERS_FOND, rive)
    # Les ressorts : d’un trou au bord de l’aile couchée de la cornière au flanc de
    # la rive longue, sous le rouleau.
    du_bout, dessous = n.RESSORT_VIS
    x = pl.x_bas + du_bout
    z = pl.dessus_rive(x) - dessous
    for i, flanc, vers, s in ((1, y0 + r, -1.0, retrait), (2, y1 - r, 1.0, largeur - retrait)):
        vis = (x, flanc - vers * (10 + n.MEMBRANE), z)  # sa tête dépasse de 10 mm
        longue = f"Rive de bac {b} {i}"
        poser("ressorts", VIS_30, vis, (0.0, vers, 0.0), longue)
        depart = (dos + n.CORNIERE[0] - n.RESSORT_TROU, y0 + r + s, bas + n.CORNIERE_BAS)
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
        poser("pattes du moteur", "INOX-TH-M6x20", (x, y, z - ep - n.CAPOT), HAUT, moteur)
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


# --- Les Bacs à fientes et le filtre -------------------------------------------------

VERS_ARRIERE: Point = (0.0, 1.0, 0.0)
VERS_FACADE: Point = (0.0, -1.0, 0.0)


def _boite(x0, x1, y0, y1, z0, z1) -> Part.Shape:
    (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def bacs(modele: Modele) -> dict[str, tuple[Emplacement, ...]]:
    """Les emplacements du bloc « Bacs à fientes et filtre », par lot."""
    p = modele.parametres
    co = n.Console.depuis(p, n.Plenum.depuis(p))
    # Le berceau se boulonne aux bras de la console, un autre bloc.
    lots, poser = _collecte({x.nom for x in modele.pieces})
    xt = axes_des_traverses(co)
    _berceau(poser, modele, co)
    _raccords(poser, co)
    for k, bande in enumerate(co.bacs, 1):
        b = f"bande {k}"
        for j, (y0, y1) in enumerate(bande):
            for i, (bord, vers) in enumerate(((y0 - n.GLISSIERE[2], 1), (y1 + n.GLISSIERE[2], -1)), 2 * j + 1):
                for x in xt:
                    poser("vis des glissières", "VIS-AUTOFOREUSE-4.8x19",
                          (x, bord + vers * n.GLISSIERE_VIS, co.z_bacs[0]), BAS,
                          f"Glissière de bac à fientes {b} {i}")
        _capot(poser, co, bande, xt, f"Capot des bacs à fientes {b} 1")
        _grille(poser, co, k - 1, b)
        _deflecteurs(poser, co, k - 1, b)
    xc = sum(co.x_collecteur) / 2
    for y in co.bras_du_collecteur:
        poser("vis du collecteur", VIS_COLLECTEUR, (xc, y, co.dessus_bras + n.COLLECTEUR_PAROI), BAS,
              "Collecteur d’eau filtrée 1")
    return {lot: tuple(places) for lot, places in lots.items()}


def axes_des_traverses(co: n.Console) -> tuple[float, float]:
    """x de l’axe des deux files de traverses du berceau."""
    x0, x1 = co.x_bacs
    de_bout = n.TRAVERSE_RETRAIT + n.TRAVERSE / 2
    return x0 + de_bout, x1 - de_bout


def equerre_berceau(x: float, flanc: float, vers: int, dessous: float) -> Part.Shape:
    """Une équerre du berceau : une aile sous la traverse (son dessus à
    `dessous`), l’autre contre le flanc du bras, qui monte."""
    aile, largeur, ep = n.BERCEAU_EQUERRE
    x0, x1 = x - largeur / 2, x + largeur / 2
    return _boite(x0, x1, flanc, flanc + vers * aile, dessous - ep, dessous).fuse(
        _boite(x0, x1, flanc, flanc + vers * ep, dessous - ep, dessous - ep + aile)).removeSplitter()


def _berceau(poser, modele, co) -> None:
    ep = n.BERCEAU_EQUERRE[2]
    d, e = n.RONDELLE_M8
    dessus = co.phe + n.BAC_DESSOUS
    dessous = dessus - n.TRAVERSE
    z = co.dessus_bras - pignon.BRAS[1] + n.BERCEAU_BOULON_BRAS

    def rondelle(lot, point, dehors, sur):
        """`point` sur la face serrée, la rondelle du côté `dehors`."""
        poser(lot, "INOX-RONDELLE-M8", point, tuple(-c for c in dehors), sur,
              Part.makeCylinder(d / 2, e, V(*point), V(*dehors)))

    equerres: dict[tuple[float, float], set[int]] = {}  # (x, flanc façade ou arrière d’un bras)
    for t in modele.groupe(n.GROUPE_BACS):
        if t.designation != "Traverse de berceau":
            continue
        boite = t.forme.BoundBox
        x = boite.Center.x
        for bout, vers in ((boite.YMin, 1), (boite.YMax, -1)):
            flanc = bout - vers * ep
            lot = "équerres des traverses"
            y = bout + vers * n.BERCEAU_BOULON_TRAVERSE
            poser(lot, EQUERRE, (x, flanc, dessous), HAUT, t.nom, equerre_berceau(x, flanc, vers, dessous))
            poser(lot, "INOX-TH-M8x50", (x, y, dessus + e), BAS, t.nom)
            rondelle(lot, (x, y, dessus), HAUT, t.nom)
            rondelle(lot, (x, y, dessous - ep), BAS, t.nom)
            poser(lot, "INOX-ECROU-FREIN-M8", (x, y, dessous - ep - e), HAUT, t.nom)
            equerres.setdefault((x, round(flanc, 3)), set()).add(vers)
    for i, (b0, b1) in enumerate(co.bras, 1):
        bras = f"Bras de console {i}"
        for x in axes_des_traverses(co):
            avant, apres = (x, round(b0, 3)) in equerres, (x, round(b1, 3)) in equerres
            if not avant and not apres:
                continue
            # D’une équerre à l’autre, ou jusqu’au flanc nu d’un bras de rive.
            ya, yb = b0 - (ep if avant else 0), b1 + (ep if apres else 0)
            lot = "boulons des bras"
            rondelle(lot, (x, ya, z), VERS_FACADE, bras)
            rondelle(lot, (x, yb, z), VERS_ARRIERE, bras)
            poser(lot, "INOX-TH-M8x80", (x, ya - e, z), VERS_ARRIERE, bras)
            poser(lot, "INOX-ECROU-FREIN-M8", (x, yb + e, z), VERS_FACADE, bras)


def _capot(poser, co, bande, xt, sur) -> None:
    """Quatre pattes soudées au bas des jupes, leur pied sur les traverses."""
    largeur, pied, ep = n.CAPOT_PATTE
    dehors = n.CAPOT_JEU[1] + n.CAPOT
    z0 = co.phe + n.BAC_DESSOUS
    z1 = co.z_bacs[1] + n.CAPOT_JEU[0] + n.CAPOT - n.CAPOT_JUPE + 15
    for jupe, vers in ((bande[0][0] - dehors, -1), (bande[-1][1] + dehors, 1)):
        for x in xt:
            a, b = x - largeur / 2, x + largeur / 2
            forme = _boite(a, b, jupe, jupe + vers * ep, z0, z1).fuse(
                _boite(a, b, jupe, jupe + vers * pied, z0, z0 + ep)).removeSplitter()
            poser("pattes du capot", PATTE_CAPOT, (x, jupe, z1), (0.0, float(-vers), 0.0), sur, forme)
            poser("vis du capot", VIS_CAPOT, (x, jupe + vers * n.CAPOT_PATTE_VIS, z0 + ep), BAS, sur)


def _raccords(poser, co) -> None:
    """De chaque sortie de la vanne à son drain."""
    x, y = co.vanne
    embout, tube, reduction, manchon, drain, bout = n.RACCORDS_DRAIN
    vanne = "Vanne 3 voies motorisée 1"
    for parc, vers in (("Parc A", -1), ("Parc B", 1)):
        sens = (0.0, float(vers), 0.0)
        retour = (0.0, float(-vers), 0.0)

        def rond(diametre, a, b, z):
            return Part.makeCylinder(diametre / 2, b - a, V(x, y + vers * a, z), V(*sens))

        du_drain = f"Drain d’épandage {parc} 1"
        sortie = n.VANNE_3V[1] / 2
        poser("embouts", "EMBOUT-PVC-40-M33x42", (x, y + vers * sortie, co.z_vanne), retour, vanne,
              rond(n.EMBOUT[0], sortie, embout, co.z_vanne))
        poser("tronçons", "TUBE-PVC-40", (x, y + vers * tube, co.z_vanne), retour, vanne,
              rond(n.TRONCON[0], tube, tube + n.TRONCON[1], co.z_vanne))
        petit, longueur, male = n.REDUCTION[:3]
        fin = reduction + longueur
        poser("réductions", "REDUCTION-PVC-80-40", (x, y + vers * fin, co.z_drain), retour, du_drain,
              rond(petit, reduction, fin - male, co.z_vanne).fuse(
                  rond(n.DRAIN_DIAMETRE, fin - male, fin, co.z_drain)).removeSplitter())
        poser("manchons", "MANCHON-PVC-80", (x, y + vers * drain, co.z_drain), retour, du_drain,
              rond(n.MANCHON[0], manchon, bout, co.z_drain))


def _grille(poser, co, k, b) -> None:
    """Le collier de la chaussette, sur sa virole, et les appuis de la grille sur
    les bords du collecteur."""
    chaussette, sur = f"Chaussette filtrante {b} 1", f"Grille filtrante {b} 1"
    rayon = n.CHAUSSETTE[0] / 2
    xs = co.x_bas - n.CHAUSSETTE_DEPUIS
    y, z = co.evacuations[k], co.dessous_grille(xs - rayon)
    collier = Part.makeCylinder(rayon + 1, 12, V(xs, y, z - 14)).cut(
        Part.makeCylinder(rayon, 12, V(xs, y, z - 14)))
    poser("colliers", "COLLIER-INOX-90-110", (xs, y, z), BAS, chaussette, collier)

    x0, x1, y0, y1 = co.grille(k)
    xa, xb = co.x_collecteur
    bord = co.z_collecteur[1]
    largeur, retrait = n.GRILLE_PATTE
    paroi, sous = n.COLLECTEUR_PAROI, n.GRILLE_PATTE_VIS[1]
    for yp in (y0 + retrait, y1 - retrait):
        ya, yb = yp - largeur / 2, yp + largeur / 2
        # À cheval sur le bord côté bacs : une aile de chaque côté de la paroi.
        crochet = _boite(xa - 1, xa + paroi + 1, ya, yb, bord, co.dessous_grille(xa - 1)).fuse(
            [_boite(xa - 1, xa, ya, yb, bord - sous, bord),
             _boite(xa + paroi, xa + paroi + 1, ya, yb, bord - sous, bord)]).removeSplitter()
        poser("appuis des grilles", CROCHET_GRILLE, (xa, yp, bord), BAS, sur, crochet)
        # Contre le bord côté abri, dehors, jusqu’au bout haut de la grille.
        haut = co.dessous_grille(x1)
        patte = _boite(xb, xb + 1.5, ya, yb, bord - 2 * sous, haut).fuse(
            _boite(x1, xb + 1.5, ya, yb, haut - 1.5, haut)).removeSplitter()
        poser("appuis des grilles", PATTE_GRILLE, (x1, yp, haut), BAS, sur, patte)
        poser("boulons des grilles", BOULON_GRILLE, (xb + 1.5, yp, bord - sous), VERS_PIGNON, sur)


# --- Le Lavage --------------------------------------------------------------------------

RACCORD_PE = "RACCORD-PE-25-M34"
COFFRET = "Coffret de la nourrice 1"


def _deflecteurs(poser, co, k, b) -> None:
    """Deux boulons par pied couché sur la grille, l’écrou dessous, dans l’auge."""
    e = n.DEFLECTEUR
    for i, (y0, y1, sens) in enumerate(co.deflecteurs(k), 1):
        pieds = [y1 + n.DEFLECTEUR_PIED / 2] * (sens >= 0) + [y0 - n.DEFLECTEUR_PIED / 2] * (sens <= 0)
        for y in pieds:
            for s in n.DEFLECTEUR_BOULONS:
                x = co.x_bacs[1] + s
                z = co.dessous_grille(x)
                sur = f"Déflecteur de grille {b} {i}"
                poser("boulons des déflecteurs", M4, (x, y, z + n.GRILLE_EPAISSEUR + e), BAS, sur)
                poser("boulons des déflecteurs", ECROU_M4, (x, y, z), HAUT, sur)


def _cylindre(centre, rayon, longueur, axe, creux=0.0) -> Part.Shape:
    """Un cylindre, ou une bague, posé sur `centre` et tourné vers `axe`."""
    forme = Part.makeCylinder(rayon, longueur, V(*centre), V(*axe))
    return forme.cut(Part.makeCylinder(creux, longueur, V(*centre), V(*axe))) if creux else forme


def nourrice(modele: Modele) -> n.Nourrice:
    p = modele.parametres
    return n.Nourrice.depuis(n.Console.depuis(p, n.Plenum.depuis(p)))


def lavage(modele: Modele) -> dict[str, tuple[Emplacement, ...]]:
    """Les emplacements du bloc « Lavage », par lot."""
    nr = nourrice(modele)
    bloc = modele.groupe(n.GROUPE_LAVAGE)
    lots, poser = _collecte({x.nom for x in modele.pieces})
    _coffret(poser, nr)
    _arrivee(poser, nr)
    _organes(poser, nr)
    _supports(poser, bloc)
    for lot, places in colliers_des_lignes(bloc).items():
        for point, vers, axe, sur in places:
            poser(lot, "COLLIER-PE-25", point, vers, sur, _collier_de_tube(point, vers, axe))
            pied = tuple(c + v * (n.LIGNE_RECUL - 4) for c, v in zip(point, vers))
            poser(lot, VIS_30, pied, vers, sur)
    return {lot: tuple(places) for lot, places in lots.items()}


def colliers_des_lignes(bloc) -> dict[str, list]:
    """Les colliers des lignes, par lot : (point de l’axe, sens vers le mur, sens du
    tube, pièce qui le porte). Dehors, sur les supports ; dedans, une montée à part."""
    boites = {p.nom: p.forme.BoundBox for p in bloc}
    lots: dict[str, list] = {}
    for point, vers, sur in n.colliers(bloc):
        b = boites[sur]
        if sur.startswith("Support"):
            lot, axe = "colliers dehors", HAUT
        elif b.ZLength > max(b.XLength, b.YLength):
            lot, axe = "colliers des montées", HAUT
        else:
            lot = "colliers façade" if " façade " in sur else "colliers arrière"
            axe = VERS_ARRIERE if vers[0] else VERS_FOND
        lots.setdefault(lot, []).append((point, vers, axe, sur))
    return lots


def _collier_de_tube(point, vers, axe) -> Part.Shape:
    """Un collier clip : sa bague autour du tube, son pied jusqu’au mur."""
    largeur, diametre = n.COLLIER
    depart = tuple(c - a * largeur / 2 for c, a in zip(point, axe))
    bague = _cylindre(depart, diametre / 2, largeur, axe, n.LIGNE / 2)
    coins = []
    for c, v, a in zip(point, vers, axe):
        if v:
            coins.append(sorted((c + v * diametre / 2, c + v * n.LIGNE_RECUL)))
        else:
            coins.append((c - largeur / 2, c + largeur / 2))
    (x0, x1), (y0, y1), (z0, z1) = coins
    return bague.fuse(_boite(x0, x1, y0, y1, z0, z1)).removeSplitter()


def _coffret(poser, nr) -> None:
    x0, x1, y0, y1, z0, z1 = nr.coffret
    e = n.COFFRET_PAROI

    def boulon(lot, dehors, dedans, sens, sur=COFFRET):
        poser(lot, M4, dehors, sens, sur)
        poser(lot, ECROU_M4, dedans, tuple(-c for c in sens), sur)

    # Les charnières, sur le flanc côté pignon : une aile sur le corps, l’autre sur
    # le retour de la porte, la broche au milieu du joint.
    ouverte, ep = n.CHARNIERE
    le_long, travers = n.CHARNIERE_TROUS
    xb, yb = n.broche_des_charnieres(nr)
    for h in n.CHARNIERE_Z:
        z = z0 + h
        forme = _boite(xb, xb + ep, yb - ouverte / 2, yb + ouverte / 2, z - ouverte / 2, z + ouverte / 2).fuse(
            Part.makeCylinder(1.5, ouverte, V(xb + ep, yb, z - ouverte / 2)))
        poser("charnières", "CHARNIERE-INOX-40", (xb + ep, yb, z), VERS_PIGNON, COFFRET, forme)
        for y in (yb - travers / 2, yb + travers / 2):
            for dz in (-le_long / 2, le_long / 2):
                boulon("charnières", (xb + ep, y, z + dz), (xb - e, y, z + dz), VERS_PIGNON)
    # Les grenouillères, dessus et dessous.
    longueur, largeur, haut = n.GRENOUILLERE
    xg = x0 + n.GRENOUILLERE_X
    for z, dehors in ((z1, 1), (z0, -1)):
        forme = _boite(xg - largeur / 2, xg + largeur / 2, yb - 57, yb - 57 + longueur, z, z + dehors * haut)
        sens = (0.0, 0.0, float(-dehors))
        poser("grenouillères", "GRENOUILLERE-INOX-90", (xg, yb, z), sens, COFFRET, forme)
        for s in n.GRENOUILLERE_TROUS:
            boulon("grenouillères", (xg, yb + s, z + dehors * ep), (xg, yb + s, z - dehors * e), sens)
    # Le joint, sur la tranche du corps.
    yj = y1 - n.COFFRET_PORTE - n.COFFRET_JOINT
    joint = _boite(x0, x1, yj, yj + n.COFFRET_JOINT, z0, z1).cut(
        _boite(x0 + e, x1 - e, yj, yj + n.COFFRET_JOINT, z0 + e, z1 - e))
    poser("joint", "JOINT-EPDM-15x5", (x0, yj, (z0 + z1) / 2), VERS_FACADE, COFFRET, joint)
    # Les presse-étoupes : le corps dehors, le contre-écrou dedans.
    diametre, dehors_h, ecrou = n.PRESSE_ETOUPE_CORPS
    passages = [(xv, z1, 1) for xv, _, _ in nr.vannes().values()] + [(nr.x_colonne, z0, -1)]
    for x, z, dehors in passages:
        forme = _cylindre((x, nr.y, z), diametre / 2, dehors_h, (0, 0, dehors), n.LIGNE / 2 + 0.5).fuse(
            _cylindre((x, nr.y, z - dehors * e), diametre / 2, ecrou, (0, 0, -dehors), n.LIGNE / 2 + 0.5))
        poser("presse-étoupes", "PRESSE-ETOUPE-M40", (x, nr.y, z), (0.0, 0.0, float(-dehors)), COFFRET, forme)
    # Les deux équerres : une aile au mur, l’autre dessus, ou dessous.
    for z, dehors in ((z1, 1), (z0, -1)):
        _equerre_du_coffret(poser, nr, z, dehors)


def equerre_du_coffret(nr, z: float, dehors: int) -> Part.Shape:
    largeur, aile, ep = n.COFFRET_EQUERRE
    mur, y0 = -abri.EXT, nr.coffret[2]
    return _boite(mur - aile, mur, y0, y0 + largeur, z, z + dehors * ep).fuse(
        _boite(mur - ep, mur, y0, y0 + largeur, z, z + dehors * aile)).removeSplitter()


def _equerre_du_coffret(poser, nr, z, dehors) -> None:
    ep = n.COFFRET_EQUERRE[2]
    mur, y0 = -abri.EXT, nr.coffret[2]
    y_mur, y_coffret = (y0 + s for s in n.COFFRET_EQUERRE_Y)
    poser("équerres du coffret", EQUERRE, (mur, y_mur, z + dehors * 15), VERS_FOND, COFFRET,
          equerre_du_coffret(nr, z, dehors))
    for s in n.COFFRET_EQUERRE_MUR:
        poser("vis du coffret", VIS_100, (mur - ep, y_mur, z + dehors * s), VERS_FOND, COFFRET)
    sens = (0.0, 0.0, float(-dehors))
    for s in n.COFFRET_EQUERRE_COFFRET:
        poser("équerres du coffret", M4, (mur - s, y_coffret, z + dehors * ep), sens, COFFRET)
        poser("équerres du coffret", ECROU_M4, (mur - s, y_coffret, z - dehors * n.COFFRET_PAROI),
              (0.0, 0.0, float(dehors)), COFFRET)


def _arrivee(poser, nr) -> None:
    diametre, longueur = n.RACCORD
    (x, y, bas), (_, _, haut) = nr.arrivee()
    poser("raccord du réducteur", RACCORD_PE, (x, y, haut), HAUT, "Réducteur de pression 1",
          _cylindre((x, y, haut), diametre / 2, longueur, BAS))
    poser("bouchon de l’arrivée", "BOUCHON-PE-25", (x, y, bas), HAUT, "Arrivée de la nourrice 1",
          _cylindre((x, y, bas + n.EMBOITEMENT - n.BOUCHON[1]), n.BOUCHON[0] / 2, n.BOUCHON[1], HAUT))


def _organes(poser, nr) -> None:
    xc, y, z, z0 = nr.x_colonne, nr.y, nr.z, nr.dessous
    parties = n.parties_de_la_nourrice(nr)
    demi = n.TE_REDUIT[0] / 2
    zm, zp = z0 + n.MANOMETRE_Z, z0 + n.PURGE_Z
    sur = "Nourrice 1"
    for nom, zt in (("té du manomètre", zm), ("té de la purge", zp)):
        poser("tés réduits", "TE-LAITON-34-12", (xc, y, zt), BAS, sur, parties[nom])
        poser("tés réduits", "MAMELON-LAITON-34", (xc, y, zt - demi - n.MAMELON / 2), HAUT, sur)
    poser("té égal", "MAMELON-LAITON-34", (xc, y, z - n.NOURRICE_DEPART - n.MAMELON / 2), HAUT, sur)
    x2 = nr.x + n.VANNES_X["arrière"]
    poser("second départ", "MAMELON-LAITON-34x60", (nr.x, y, z), VERS_PIGNON, sur, parties["tube de 60"])
    poser("second départ", "COUDE-LAITON-34", (x2, y, z), VERS_PIGNON, sur, parties["coude"])
    branche = n.TE_REDUIT[1]
    poser("réduction", "REDUCTION-LAITON-12-14", (xc, y + branche, zm), VERS_FACADE, sur,
          _cylindre((xc, y + branche, zm), 11.5, 10, VERS_ARRIERE))
    largeur, longueur, hauteur = n.VANNE_CORPS
    mx, mz, my = n.VANNE_MOTEUR
    for mur, (xv, yv, zv) in nr.vannes().items():
        vanne = f"Vanne à bille motorisée zone {mur} 1"
        poser("mamelons des vannes", "MAMELON-LAITON-34", (xv, yv, zv - longueur - n.MAMELON / 2), HAUT, vanne)
        milieu, ym = zv - longueur / 2, yv - n.VANNE_PIED + hauteur
        poser("servomoteurs", "SERVOMOTEUR-24V-S90", (xv, ym, milieu), VERS_FACADE, vanne,
              _boite(xv - mx / 2, xv + mx / 2, ym, ym + my, milieu - mz / 2, milieu + mz / 2))
        bas = milieu - mz / 2
        poser("câbles", "CABLE-M12-5", (xv, ym + my / 2, bas), HAUT, vanne,
              _cylindre((xv, ym + my / 2, bas - 40), 7.5, 40, HAUT))
    # Les colliers : la tête du boulon derrière le dos du coffret, l’écrou contre la
    # plaque, l’embase du collier au bout.
    d, e = n.RONDELLE_M8
    dos, face = nr.coffret[2], nr.coffret[2] + n.COFFRET_PAROI + n.COFFRET_PLAQUE
    lot = "colliers de la nourrice"
    for h in n.NOURRICE_COLLIERS:
        zc = z0 + h
        rayon = n.NOURRICE_TUBE / 2
        forme = _cylindre((xc, y, zc - 10), rayon + 6, 20, HAUT, rayon).fuse(
            _cylindre((xc, y - rayon - 18, zc), 7, 13, VERS_ARRIERE))
        poser(lot, "COLLIER-ISO-33", (xc, y, zc), VERS_FACADE, sur, forme)
        poser(lot, "INOX-TH-M8x50", (xc, dos - e, zc), VERS_ARRIERE, COFFRET)
        for yr, sens in ((dos, VERS_FACADE), (face, VERS_ARRIERE)):
            poser(lot, "INOX-RONDELLE-M8", (xc, yr, zc), tuple(-c for c in sens), COFFRET,
                  _cylindre((xc, yr, zc), d / 2, e, sens))
        poser(lot, "INOX-ECROU-FREIN-M8", (xc, face + e, zc), VERS_FACADE, COFFRET)


def equerre_de_support(support) -> Part.Shape:
    """Derrière le support : une aile contre son dos, l’autre au mur, vers la façade.
    `support` : la boîte de la planche."""
    largeur, aile, ep = n.COFFRET_EQUERRE
    mur, dos = support.XMax, support.YMin
    z = support.Center.z + n.SUPPORT_EQUERRE
    return _boite(mur - aile, mur, dos - ep, dos, z - largeur / 2, z + largeur / 2).fuse(
        _boite(mur - ep, mur, dos - aile, dos, z - largeur / 2, z + largeur / 2)).removeSplitter()


def _supports(poser, bloc) -> None:
    ep = n.COFFRET_EQUERRE[2]
    du_dos, ecart = n.SUPPORT_VIS_MUR
    du_mur, demi = n.SUPPORT_VIS
    for p in bloc:
        if p.designation != "Support des lignes":
            continue
        b = p.forme.BoundBox
        z = b.Center.z + n.SUPPORT_EQUERRE
        poser("équerres des supports", EQUERRE, (b.XMax, b.YMin - 30, z), VERS_FOND, p.nom,
              equerre_de_support(b))
        for dz in (-ecart, ecart):
            poser("vis des supports", VIS_100, (b.XMax - ep, b.YMin - du_dos, z + dz), VERS_FOND, p.nom)
        for dz in (-demi, demi):
            poser("équerres des supports", M4, (b.XMax - du_mur, b.YMax, z + dz), VERS_FACADE, p.nom)
            poser("équerres des supports", ECROU_M4, (b.XMax - du_mur, b.YMin - ep, z + dz), VERS_ARRIERE, p.nom)


# --- Les portes (ticket #60) -----------------------------------------------------------------

CADRE_POULES = "Cadre de porte des poules façade 1"
VIS_CADRE, VIS_TRAPPE = "VIS-INOX-5x60", "VIS-INOX-6x100"
ANGLE_RETRAIT = 30  # d’une vis d’angle au bord du cadre
COTE_RETRAIT = 100  # d’une vis de côté au coin du passage
BIAIS_RETRAIT = 35  # d’une vis en biais au bout de la traverse, ou à la tête du montant
BIAIS_PERCAGE = 90  # la longueur de l’avant-trou d’une vis en biais de 100
BIAIS_ECART = 10  # de l’axe du bois : deux vis qui se croisent ne se touchent pas
TIRE_FOND_LONG = 120
PROFIL_PORTE = 80  # l’épaisseur du montant alu que traverse un tire-fond
_BIAIS = math.sqrt(0.5)  # à 45°


def portes(modele: Modele) -> dict[str, tuple[Emplacement, ...]]:
    """Les emplacements de la pose des portes, par lot : les vis de leurs cadres en
    bois, et les tire-fonds livrés avec chaque porte."""
    lots, poser = _collecte({x.nom for x in modele.pieces})
    _cadre_des_poules(poser, modele)
    for p in modele.pieces:
        b = p.forme.BoundBox
        x = b.Center.x
        if p.designation == "Traverse du cadre de trappe":
            for y, vers in ((b.YMin + BIAIS_RETRAIT, -1), (b.YMax - BIAIS_RETRAIT, 1)):
                for z, descend, ecart in ((b.ZMax, -1, BIAIS_ECART), (b.ZMin, 1, -BIAIS_ECART)):
                    poser("traverses des trappes", VIS_TRAPPE, (x + ecart, y, z),
                          (0, vers * _BIAIS, descend * _BIAIS), p.nom)
        elif p.designation == "Montant du cadre de trappe":
            for y, vers, ecart in ((b.YMin, 1, BIAIS_ECART), (b.YMax, -1, -BIAIS_ECART)):
                poser("têtes des montants", VIS_TRAPPE, (x + ecart, y, b.ZMax - BIAIS_RETRAIT),
                      (0, vers * _BIAIS, _BIAIS), p.nom)
    for porte in modele.portes:
        lot = "tire-fonds de la porte des poules" if porte is modele.portes[0] else "tire-fonds des trappes"
        for trou in porte.trous_fixation():
            tete = trou.centre - trou.sens * PROFIL_PORTE
            montant = min((p for p in modele.pieces if p.kit == porte.nom and p.designation == "Montant"),
                          key=lambda p: (p.forme.BoundBox.Center - tete).Length)
            poser(lot, TIRE_FOND, tuple(tete), tuple(round(c) for c in trou.sens), montant.nom)
    return {lot: tuple(places) for lot, places in lots.items()}


def _cadre_des_poules(poser, modele) -> None:
    """Ses quatre planches : deux montants, les traverses entre eux."""
    b = next(p for p in modele.pieces if p.nom == CADRE_POULES).forme.BoundBox
    e = abri.CADRE_POULES
    for x, vers in ((b.XMin, 1), (b.XMax, -1)):
        for z in (b.ZMin + e / 2, b.ZMax - e / 2):
            for y in (b.YMin + ANGLE_RETRAIT, b.YMax - ANGLE_RETRAIT):
                poser("angles du cadre", VIS_CADRE, (x, y, z), (vers, 0, 0), CADRE_POULES)
    y = abri.MUR / 2
    for x, vers in ((b.XMin + e, -1), (b.XMax - e, 1)):
        for z in (b.ZMin + e + COTE_RETRAIT, b.ZMax - e - COTE_RETRAIT):
            poser("côtés du cadre", VIS_CADRE, (x, y, z), (vers, 0, 0), CADRE_POULES)
    for z, vers in ((b.ZMin + e, -1), (b.ZMax - e, 1)):
        for x in (b.XMin + e + COTE_RETRAIT, b.XMax - e - COTE_RETRAIT):
            poser("côtés du cadre", VIS_CADRE, (x, y, z), (0, 0, vers), CADRE_POULES)
