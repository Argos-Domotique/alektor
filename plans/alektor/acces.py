"""Les accès à l’Abri, sous le Préau : la Rampe des poules et l’escalier de
meunier de la porte de service.

Repère : celui de l’Abri (voir abri.py). Les deux partent de la façade (y = 0)
vers l’avant du Préau (y < 0) ; rien ne les relie au toit du Préau.

Rampe : droite, dans l’axe de la porte des poules, elle arrive au niveau du Sol
contre le bardage, 5 cm sous le seuil de la porte. 40 cm de large entre deux garde-corps grillagés de 30 cm, pente de
30° (au plus), tasseaux tous les 15 cm. Elle monte par volées égales d’au plus
1,20 m de hauteur, séparées par des paliers de 60 × 60 cm portés par quatre
poteaux sur pieux vissés. Son haut s’accroche à la façade sous la porte des poules,
son pied repose sur le terrain.

Escalier : un palier de 1 × 1 m au niveau du Sol devant la porte de service,
garde-corps sur ses deux côtés, porté par quatre poteaux sur pieux vissés
(ceux de l’arrière en retrait, hors des platines du châssis). L’escalier de
meunier s’y accroche et descend vers l’avant du Préau : on le décroche et on
l’emporte (démontable). Ses contremarches sont égales, d’au plus 20 cm, le
palier faisant la dernière marche.

Quincaillerie (quincaillerie.py) : un pied de poteau en U sur chaque pieu des
paliers, boulonné au poteau ; les sommiers boulonnés d’aplomb sur les poteaux ;
un sabot à chaque croisement d’une solive et d’un sommier ; deux boulons par
montant de garde-corps, au travers de la solive de rive ; un crochet en haut de
chaque limon de l’escalier, fourni avec lui.

La Rampe est la plus longue des deux : le Préau s’allonge pour qu’elle y tienne
avec DEGAGEMENT libre devant son pied (voir preau.Implantation).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import FreeCAD
import Part

from alektor import abri
from alektor import quincaillerie as q
from alektor.chassis import PIEU_HORS_SOL, PIEU_PLATINE, pieu
from alektor.chassis import POTEAU as POTEAU_CHASSIS
from alektor.piece import Collecte, Piece
from parametres import Parametres

V = FreeCAD.Vector

GROUPE = "Accès"

BOIS = abri.BOIS
BOIS_POTEAU = "Résineux traité autoclave classe 4"
GRILLAGE_GC = "Grillage soudé galvanisé maille 13 mm, agrafé sur cadre 27×40"

# Devant le pied de la Rampe et de l’escalier : de quoi les aborder.
DEGAGEMENT = 500

# Rampe des poules.
PENTE_RAMPE = 30.0  # degrés, au plus 30
RAMPE_LARGEUR = 400  # libre entre les garde-corps
MONTEE_MAX = 1200  # de hauteur entre deux paliers
PALIER_RAMPE = 600  # côté
PLATEAU = 22  # contreplaqué de la Rampe et des paliers
LONGERON = (45, 95)
TASSEAU = 20  # section carrée
ENTRAXE_TASSEAUX = 150  # le long de la pente
GARDE_CORPS = (27, 300)  # épaisseur, hauteur au-dessus du plateau
CADRE_PALIER = (45, 95)
POTEAU_RAMPE = 70

# Palier et escalier de meunier de la porte de service.
PALIER_SERVICE = 1000  # côté
JOUR = 10  # entre le palier et le bardage
LAME = (27, 145)
JEU_LAMES = 5
SOLIVE = (45, 145)
ENTRAXE_SOLIVES = 400
SOMMIER = (75, 200)
POTEAU_SERVICE = 90
MAIN_COURANTE = 1000  # hauteur au-dessus du palier
LISSE_GC = (45, 95)
PENTE_ESCALIER = 65.0  # degrés : escalier de meunier
CONTREMARCHE_MAX = 200
ESCALIER_LARGEUR = 600  # libre entre les limons
LIMON = (45, 195)
LIMON_AU_DESSUS = 80  # du dessus des limons à la ligne des nez de marche
MARCHE = (30, 160)  # épaisseur, profondeur

TOL = 1e-6
GRAND = 50_000


def _boite(x0, x1, y0, y1, z0, z1) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _profil(x0, x1, points) -> Part.Shape:
    """Un prisme : le polygone (y, z) extrudé de x0 à x1, rogné au terrain."""
    contour = Part.makePolygon([V(x0, y, z) for y, z in [*points, points[0]]])
    prisme = Part.Face(contour).extrude(V(x1 - x0, 0, 0))
    return prisme.common(_boite(-GRAND, GRAND, -GRAND, GRAND, 0, GRAND))


@dataclass(frozen=True)
class Troncon:
    """Une volée (de y_bas, z_bas à y_haut, z_haut) ou un palier (z_bas =
    z_haut) de la Rampe."""

    genre: str  # volee, palier
    y_bas: float
    y_haut: float
    z_bas: float
    z_haut: float


def troncons(sol: float) -> list[Troncon]:
    """La Rampe du Sol de l’Abri (y = −bardage, z = sol) au terrain, du haut vers le
    bas : volées égales d’au plus MONTEE_MAX, un palier entre deux volées."""
    volees = max(1, math.ceil(sol / MONTEE_MAX - 1e-9))
    montee = sol / volees
    course = montee / math.tan(math.radians(PENTE_RAMPE))
    y, z = -abri.EXT, sol
    liste = []
    for k in range(volees):
        liste.append(Troncon("volee", y - course, y, z - montee, z))
        y, z = y - course, z - montee
        if k < volees - 1:
            liste.append(Troncon("palier", y - PALIER_RAMPE, y, z, z))
            y -= PALIER_RAMPE
    return liste


def longueur_rampe(sol: float) -> float:
    """L’emprise au sol de la Rampe, de la façade (bardage) à son pied."""
    return -abri.EXT - troncons(sol)[-1].y_bas


def course_escalier(sol: float) -> float:
    """L’emprise au sol de l’escalier de meunier, du palier à son pied."""
    return (sol + LIMON_AU_DESSUS) / math.tan(math.radians(PENTE_ESCALIER))


def emprise(sol: float) -> float:
    """La profondeur qu’il faut devant la façade (depuis le bardage) pour la
    Rampe, le palier et l’escalier, pied abordable compris."""
    escalier = JOUR + PALIER_SERVICE + course_escalier(sol)
    return max(longueur_rampe(sol), escalier) + DEGAGEMENT


# --- Rampe -------------------------------------------------------------------


def _rampe(imp: abri.Implantation, pieces: Collecte) -> list[Piece]:
    (porte,) = [b for b in imp.baies_facade() if b.genre == "porte_poules"]
    axe = (porte.clair[0] + porte.clair[1]) / 2
    x0, x1 = axe - RAMPE_LARGEUR / 2, axe + RAMPE_LARGEUR / 2
    alpha = math.radians(PENTE_RAMPE)
    pieux = []
    numero = 0
    for t in troncons(imp.sol):
        if t.genre == "volee":
            _volee(t, x0, x1, alpha, pieces)
        else:
            numero += 1
            pieux += _palier_rampe(t, axe, x0, x1, numero, pieces)
    return pieux


def _volee(t: Troncon, x0, x1, alpha, pieces: Collecte) -> None:
    epaisseur = PLATEAU / math.cos(alpha)  # mesurée d’aplomb
    longueur = (t.y_haut - t.y_bas) / math.cos(alpha)
    bas, haut = (t.y_bas, t.z_bas), (t.y_haut, t.z_haut)

    def sous(points, de, a):
        """La bande entre de et a sous la ligne de marche (mesures d’aplomb)."""
        return [(y, z - de) for y, z in points] + [(y, z - a) for y, z in reversed(points)]

    pieces.ajouter(GROUPE, "Plateau de rampe", "Contreplaqué extérieur CTBX 22 mm",
                   f"22×{RAMPE_LARGEUR}", longueur,
                   _profil(x0, x1, sous([bas, haut], 0, epaisseur)))
    hauteur_longeron = LONGERON[1] / math.cos(alpha)
    for lieu, (a, b) in (("gauche", (x0, x0 + LONGERON[0])),
                         ("droite", (x1 - LONGERON[0], x1))):
        pieces.ajouter(GROUPE, "Longeron de rampe", BOIS, "45×95", longueur,
                       _profil(a, b, sous([bas, haut], epaisseur,
                                          epaisseur + hauteur_longeron)), lieu)
    epaisseur_gc, hauteur_gc = GARDE_CORPS
    for lieu, (a, b) in (("gauche", (x0 - epaisseur_gc, x0)),
                         ("droite", (x1, x1 + epaisseur_gc))):
        pieces.ajouter(GROUPE, "Garde-corps de rampe", GRILLAGE_GC,
                       f"hauteur {hauteur_gc}", longueur,
                       _profil(a, b, sous([bas, haut], -hauteur_gc, epaisseur)),
                       lieu)
    # Tasseaux répartis au milieu de la volée, un tous les 15 cm.
    n = math.floor((longueur - 2 * TASSEAU) / ENTRAXE_TASSEAUX) + 1
    debut = (longueur - (n - 1) * ENTRAXE_TASSEAUX) / 2
    for k in range(n):
        s = debut + k * ENTRAXE_TASSEAUX
        tasseau = Part.makeBox(x1 - x0, TASSEAU, TASSEAU, V(x0, -TASSEAU / 2, 0))
        tasseau.rotate(V(0, 0, 0), V(1, 0, 0), PENTE_RAMPE)
        tasseau.translate(V(0, t.y_bas + s * math.cos(alpha),
                            t.z_bas + s * math.sin(alpha)))
        pieces.ajouter(GROUPE, "Tasseau de rampe", BOIS, f"{TASSEAU}×{TASSEAU}",
                       x1 - x0, tasseau)


def _palier_rampe(t: Troncon, axe, x0, x1, numero, pieces: Collecte) -> list[Piece]:
    cote = PALIER_RAMPE / 2
    lx0, lx1 = axe - cote, axe + cote
    y0, y1, z = t.y_bas, t.y_haut, t.z_haut
    lieu = f"palier {numero}"
    pieces.ajouter(GROUPE, "Plateau de palier de rampe",
                   "Contreplaqué extérieur CTBX 22 mm",
                   f"22×{PALIER_RAMPE}", PALIER_RAMPE,
                   _boite(lx0, lx1, y0, y1, z - PLATEAU, z), lieu)
    # Cadre sous le plateau, sur quatre poteaux.
    e, h = CADRE_PALIER
    z1 = z - PLATEAU
    z0 = z1 - h
    for forme, longueur in (
        (_boite(lx0, lx1, y0, y0 + e, z0, z1), PALIER_RAMPE),
        (_boite(lx0, lx1, y1 - e, y1, z0, z1), PALIER_RAMPE),
        (_boite(lx0, lx0 + e, y0 + e, y1 - e, z0, z1), PALIER_RAMPE - 2 * e),
        (_boite(lx1 - e, lx1, y0 + e, y1 - e, z0, z1), PALIER_RAMPE - 2 * e),
    ):
        pieces.ajouter(GROUPE, "Cadre de palier de rampe", BOIS, "45×95",
                       longueur, forme, lieu)
    # Garde-corps sur les côtés, et de part et d’autre des volées aux bouts.
    eg, hg = GARDE_CORPS
    for cote_lieu, (a, b) in (("gauche", (lx0 - eg, lx0)), ("droite", (lx1, lx1 + eg))):
        pieces.ajouter(GROUPE, "Garde-corps de rampe", GRILLAGE_GC, f"hauteur {hg}",
                       PALIER_RAMPE, _boite(a, b, y0, y1, z - PLATEAU, z + hg),
                       f"{lieu} {cote_lieu}")
    for bout, (b0, b1) in (("avant", (y0, y0 + eg)), ("arrière", (y1 - eg, y1))):
        for cote_lieu, (a, b) in (("gauche", (lx0, x0 - eg)), ("droite", (x1 + eg, lx1))):
            pieces.ajouter(GROUPE, "Garde-corps de rampe", GRILLAGE_GC,
                           f"hauteur {hg}", b - a, _boite(a, b, b0, b1, z, z + hg),
                           f"{lieu} {bout} {cote_lieu}")
    pieux, _ = _poteaux(f"palier de rampe {numero}", lx0, lx1, y0 + POTEAU_RAMPE / 2,
                        y1 - POTEAU_RAMPE / 2, POTEAU_RAMPE, z0, "70×70", pieces)
    return pieux


BOULONS_PIED_Z = (90, 125)  # au-dessus du dessous du poteau


def _poteaux(lieu, x0, x1, yc_avant, yc_arriere, cote, haut, section,
             pieces: Collecte) -> tuple[list[Piece], dict[str, list[Piece]]]:
    """Quatre poteaux (aux coins en x, centrés en yc_avant et yc_arriere) sur
    pieux vissés, du dessus des platines à `haut`, chacun dans un pied en U
    boulonné. Rend les pieux, et les poteaux de chaque ligne (avant, arrière)."""
    pieux, poteaux = [], {}
    for ligne, yc in (("avant", yc_avant), ("arrière", yc_arriere)):
        for cote_lieu, xa in (("gauche", x0), ("droite", x1 - cote)):
            poteau = pieces.ajouter(GROUPE, "Poteau de palier", BOIS_POTEAU,
                                    section, haut - PIEU_HORS_SOL,
                                    _boite(xa, xa + cote, yc - cote / 2, yc + cote / 2,
                                           PIEU_HORS_SOL, haut),
                                    f"{lieu} {ligne} {cote_lieu}")
            sous = pieu(f"Pieu du {lieu} {ligne} {cote_lieu}", xa + cote / 2, yc)
            pieux.append(sous)
            poteaux.setdefault(ligne, []).append(poteau)
            _pied_de_poteau(poteau, sous, pieces)
    return pieux, poteaux


def _pied_de_poteau(poteau: Piece, sous: Piece, pieces: Collecte) -> None:
    b = poteau.forme.BoundBox
    pied = q.ajouter(pieces, q.PIED_POTEAU_U90,
                     q.pied_de_poteau(b.XMin, b.XMax, b.YMin, b.YMax, PIEU_HORS_SOL,
                                      q.PIED_POTEAU_U90.longueur_mm),
                     GROUPE, poteau, sous)
    t = q.TOLE_PIED
    for dz in BOULONS_PIED_Z:
        z = PIEU_HORS_SOL + dz
        q.ajouter(pieces, q.BOULON_M10x120,
                  q.boulon(10, V(b.XMin - t, b.Center.y, z),
                           V(b.XMax + t, b.Center.y, z)),
                  GROUPE, poteau, pied)


# --- Palier et escalier de service --------------------------------------------


def _escalier(imp: abri.Implantation, pieces: Collecte) -> list[Piece]:
    (porte,) = [b for b in imp.baies_facade() if b.genre == "porte_service"]
    xc = (porte.clair[0] + porte.clair[1]) / 2
    sol = imp.sol
    px0, px1 = xc - PALIER_SERVICE / 2, xc + PALIER_SERVICE / 2
    y1 = -abri.EXT - JOUR
    y0 = y1 - PALIER_SERVICE
    lieu = "palier de service"

    # Platelage, solives, sommiers.
    z_lames = sol - LAME[0]
    k, y = 0, y1
    while y > y0 + 1:
        bas = max(y0, y - LAME[1])
        lame_avant = pieces.ajouter(GROUPE, "Lame de platelage", BOIS, "27×145",
                                    PALIER_SERVICE,
                                    _boite(px0, px1, bas, y, z_lames, sol), lieu)
        y -= LAME[1] + JEU_LAMES
    z_solives = z_lames - SOLIVE[1]
    n = max(1, math.ceil((PALIER_SERVICE - SOLIVE[0]) / ENTRAXE_SOLIVES - 1e-9))
    solives = []
    for i in range(n + 1):
        x = px0 + i * (PALIER_SERVICE - SOLIVE[0]) / n
        solives.append(pieces.ajouter(
            GROUPE, "Solive de palier", BOIS, "45×145", PALIER_SERVICE,
            _boite(x, x + SOLIVE[0], y0, y1, z_solives, z_lames), lieu))
    # Les poteaux arrière en retrait : leur platine reste hors de celles du
    # châssis.
    platine = PIEU_PLATINE[0] / 2
    yc_arriere = POTEAU_CHASSIS / 2 - platine - 10 - platine
    yc_avant = y0 + POTEAU_SERVICE / 2
    z_sommiers = z_solives - SOMMIER[1]
    sommiers = {}
    for ligne, yc in (("avant", yc_avant), ("arrière", yc_arriere)):
        sommiers[ligne] = pieces.ajouter(
            GROUPE, "Sommier de palier", BOIS, "75×200", PALIER_SERVICE,
            _boite(px0, px1, yc - SOMMIER[0] / 2, yc + SOMMIER[0] / 2,
                   z_sommiers, z_solives), f"{lieu} {ligne}")
    pieux, poteaux = _poteaux(lieu, px0, px1, yc_avant, yc_arriere, POTEAU_SERVICE,
                              z_sommiers, "90×90", pieces)
    _boulons_sommiers(sommiers, poteaux, pieces)
    _sabots_solives(solives, sommiers, pieces)

    # Garde-corps sur les deux côtés : montants, lisse, main courante.
    e, h = LISSE_GC
    haut = sol + MAIN_COURANTE
    for cote, (a, b) in (("gauche", (px0 - e, px0)), ("droite", (px1, px1 + e))):
        rive = solives[0] if cote == "gauche" else solives[-1]
        for bout, (b0, b1) in (("avant", (y0, y0 + h)), ("arrière", (y1 - h, y1))):
            montant = pieces.ajouter(GROUPE, "Montant de garde-corps", BOIS, "45×95",
                                     haut - h - z_solives,
                                     _boite(a, b, b0, b1, z_solives, haut - h),
                                     f"{lieu} {cote} {bout}")
            _boulons_montant(montant, rive, pieces)
        pieces.ajouter(GROUPE, "Lisse de garde-corps", BOIS, "45×95",
                       PALIER_SERVICE - 2 * h,
                       _boite(a, b, y0 + h, y1 - h, sol + 450, sol + 450 + h),
                       f"{lieu} {cote}")
        pieces.ajouter(GROUPE, "Main courante de palier", BOIS, "45×95",
                       PALIER_SERVICE, _boite(a, b, y0, y1, haut - h, haut),
                       f"{lieu} {cote}")

    # Escalier de meunier, accroché au palier, vers l’avant du Préau.
    contremarches = math.ceil(sol / CONTREMARCHE_MAX - 1e-9)
    montee = sol / contremarches
    tan = math.tan(math.radians(PENTE_ESCALIER))
    giron = montee / tan
    sx0, sx1 = xc - ESCALIER_LARGEUR / 2, xc + ESCALIER_LARGEUR / 2
    for k in range(1, contremarches):
        nez = y0 - (contremarches - k) * giron
        z = k * montee
        pieces.ajouter(GROUPE, "Marche d’escalier de meunier", BOIS,
                       f"30×{MARCHE[1]}", ESCALIER_LARGEUR,
                       _boite(sx0, sx1, nez, min(nez + MARCHE[1], y0),
                              z - MARCHE[0], z))
    pied = y0 - sol / tan  # nez de la ligne de foulée au terrain

    def ligne(y):
        return (y - pied) * tan + LIMON_AU_DESSUS

    debut = pied - LIMON_AU_DESSUS / tan
    retombee = LIMON[1] / math.cos(math.radians(PENTE_ESCALIER))
    for cote, (a, b) in (("gauche", (sx0 - LIMON[0], sx0)),
                         ("droite", (sx1, sx1 + LIMON[0]))):
        limon = _profil(a, b, [(debut, 0), (y0, ligne(y0)),
                               (y0, ligne(y0) - retombee),
                               (debut, ligne(debut) - retombee)])
        piece = pieces.ajouter(GROUPE, "Limon d’escalier de meunier",
                               f"{BOIS}, crochets d’accrochage au palier (démontable)",
                               "45×195", max(arete.Length for arete in limon.Edges),
                               limon, cote)
        exterieur = a if cote == "gauche" else b
        _crochet(piece, lame_avant, exterieur, -1 if cote == "gauche" else 1,
                 y0, sol, pieces)
    return pieux


# --- Quincaillerie du palier et de l’escalier -----------------------------------

ENTRAXE_BOULONS_SOMMIER = 40
BOULONS_MONTANT_Z = (45, 100)  # au-dessus du dessous de la solive


def _boulons_sommiers(sommiers, poteaux, pieces: Collecte) -> None:
    """Deux boulons d’aplomb par poteau, tête noyée dans le dessus du sommier,
    écrou dans une mortaise en tête du poteau."""
    for ligne, sommier in sommiers.items():
        b = sommier.forme.BoundBox
        for poteau in poteaux[ligne]:
            xc = poteau.forme.BoundBox.Center.x
            for dx in (-ENTRAXE_BOULONS_SOMMIER / 2, ENTRAXE_BOULONS_SOMMIER / 2):
                q.ajouter(pieces, q.BOULON_M10x120,
                          q.boulon(10, V(xc + dx, b.Center.y, b.ZMax),
                                   V(xc + dx, b.Center.y, b.ZMin), tete="noyee"),
                          GROUPE, sommier, poteau)


def _sabots_solives(solives, sommiers, pieces: Collecte) -> None:
    """Un sabot à chaque croisement d’une solive et d’un sommier ; les solives
    de rive n’ont pas de joue côté garde-corps (ses montants les longent)."""
    for i, solive in enumerate(solives):
        joues = (i > 0, i < len(solives) - 1)
        bs = solive.forme.BoundBox
        for sommier in sommiers.values():
            b = sommier.forme.BoundBox
            forme = q.sabot_sur_appui(bs.XLength, q.SABOT_45x145.longueur_mm,
                                      b.YLength, joues)
            forme.translate(V(bs.XMin, b.YMin, b.ZMax))
            q.ajouter(pieces, q.SABOT_45x145, forme, GROUPE, solive, sommier)


def _boulons_montant(montant: Piece, rive: Piece, pieces: Collecte) -> None:
    """Deux boulons au travers du montant et de la solive de rive."""
    bm, br = montant.forme.BoundBox, rive.forme.BoundBox
    dehors, dedans = ((bm.XMin, br.XMax) if bm.XMin < br.XMin
                      else (bm.XMax, br.XMin))
    for dz in BOULONS_MONTANT_Z:
        z = br.ZMin + dz
        q.ajouter(pieces, q.BOULON_M10x120,
                  q.boulon(10, V(dehors, bm.Center.y, z), V(dedans, bm.Center.y, z)),
                  GROUPE, montant, rive)


CROCHET = (40, 50)  # contre le limon, sur le platelage (le long de y)


def _crochet(limon: Piece, lame: Piece, face: float, sens: int, y0: float,
             sol: float, pieces: Collecte) -> None:
    """Le crochet d’accrochage en haut d’un limon : une patte contre sa face
    extérieure (en x = face, vers x·sens), retournée sur la lame avant du
    palier."""
    t = q.TOLE_FERRURE
    x0, x1 = sorted((face, face + sens * t))
    contre, dessus = CROCHET
    forme = q.plaques(q.boite(x0, x1, y0 - contre, y0, sol - 40, sol + t),
                      q.boite(x0, x1, y0, y0 + dessus, sol, sol + t))
    q.ajouter(pieces, q.CROCHET_LIMON, forme, GROUPE, limon, lame)


def acces(p: Parametres) -> list[Piece]:
    imp = abri.Implantation(p)
    pieces = Collecte((GROUPE, q.GROUPE))
    pieux = _rampe(imp, pieces)
    pieux += _escalier(imp, pieces)
    return pieux + pieces.liste()
