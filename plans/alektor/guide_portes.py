"""Le guide « Poser les portes » (ticket #60) : la porte des poules et les deux
trappes des Parcs, une opération par sous-étape, chaque cote lue sur le modèle,
chaque fixation à sa place.

Comme celui des Bacs (alektor/guide_bacs.py) : les fonctions `_d_…` donnent
l’image de chaque sous-étape (cotes, trous, lots de fixations, gros plan) ; PORTES
les range dans l’ordre du montage. La porte elle-même se monte avec la notice de
Thyra, à laquelle le guide renvoie à la bonne taille (`portes.notice`) : il ne
redit que sa pose. Les vues des trappes montrent celle du Parc A ; celle du Parc B
est son miroir.
"""

from __future__ import annotations

import math

import FreeCAD
import Part

from alektor import abri, fixations, portes, preau
from alektor.chiffrage import _n
from alektor.modele import Modele
from alektor.notice import (ARRIERE, AVANT, DERRIERE, DESSUS, DROITE, FOND, GAUCHE, PIGNON, SOUS, SUR, Cote, Detail,
                            Guide, Loupe, Quincaillerie, Reperes, SousEtape, Trou, Vue, avec, depuis, entraxe,
                            fois, mm, pieces)

V = FreeCAD.Vector

_POULES, _TRAPPE_A, _TRAPPE_B = "Porte des poules", "Trappe vers le Parc A", "Trappe vers le Parc B"
_TRAPPES = (_TRAPPE_A, _TRAPPE_B)
_CADRE = fixations.CADRE_POULES
_MONTANT, _TRAVERSE = "Montant du cadre de trappe vers le ", "Traverse du cadre de trappe vers le "
_CADRE_A = (_MONTANT + "Parc A ", _TRAVERSE + "Parc A ")
_CADRES = _CADRE_A + (_MONTANT + "Parc B ", _TRAVERSE + "Parc B ")
_MONTANTS = (_MONTANT + "Parc A ", _MONTANT + "Parc B ")
# Les bois de la façade autour de la baie, et les lisses autour de la trappe du Parc A.
_OSSATURE = ("Montant façade ", "Potelet façade ", "Appui façade ", "Linteau façade ")
_DOUBLAGE = ("Lame PVC alvéolaire façade ",)
_LISSES_A = ("Lisse de clôture gauche ",)

# D’où l’on regarde : de l’intérieur de l’Abri, et du Préau vers le Parc A.
DEDANS = ARRIERE
DU_PREAU = FOND
DEDANS_BIAIS = (-1.0, 1.0, 0.7)
DU_PREAU_BIAIS = (1.4, -0.9, 0.8)
_BOUTS_DEDANS = ("← porte de service", "pignon technique →", "vu de l’intérieur de l’abri")
_BOUTS_PREAU = ("← avant du préau", "abri →", "vu depuis le préau, trappe du Parc A")

_METRE = "Mètre ruban et crayon"
_TX25 = "Visseuse et embout TX25"
_FORET_4 = "Perceuse et foret à bois Ø 4"
_FORET_5 = "Perceuse et foret à bois Ø 5"
_DEUX = "Une deuxième personne"
_ETABLI = 60  # entre deux planches posées à plat sur l’établi


class _Bloc(Reperes):
    """Les repères du bloc (mm du modèle)."""

    def __init__(self, modele: Modele):
        super().__init__(modele, fixations.portes(modele))
        imp = abri.Implantation(modele.parametres)
        (self.baie,) = [x for x in imp.baies_facade() if x.genre == "porte_poules"]
        self.sol, self.dedans = imp.sol, imp.yi0
        self.x0, self.x1, self.z0, self.z1 = self.baie.clair  # le passage des poules
        self.cadre = self.boite(_CADRE)
        self.passage = preau.Implantation(modele.parametres).porte_de_parc("Parc A").BoundBox
        self.poules, self.trappe, _ = modele.portes
        # Les bois du cadre du Parc A, de l’avant du Préau vers l’Abri, de bas en haut.
        self.montants = [p.forme.BoundBox for p in pieces(modele, (_MONTANT + "Parc A ",))]
        self.traverses = [p.forme.BoundBox for p in pieces(modele, (_TRAVERSE + "Parc A ",))]

    def trous(self, porte) -> list[tuple]:
        """Les six trous d’une porte sur son mur, colonne par colonne, de bas en haut."""
        axe = 0 if porte is self.poules else 1
        return sorted((tuple(t.centre) for t in porte.trous_fixation()),
                      key=lambda c: (round(c[axe]), c[2]))


def _cotes_portes(modele: Modele) -> dict[str, object]:
    """Les cotes que les consignes et les fiches des produits citent."""
    b = _Bloc(modele)
    c, e = b.cadre, abri.CADRE_POULES
    poules, trappe = b.poules.porte.fiche, b.trappe.porte.fiche
    xs, zs = sorted({t["x_mm"] for t in poules["trous_fixation"]}), sorted({t["z_mm"] for t in poules["trous_fixation"]})
    xt = sorted({t["x_mm"] for t in trappe["trous_fixation"]})
    zt = sorted({t["z_mm"] for t in trappe["trous_fixation"]})
    m, t = b.montants, b.traverses
    return {
        # Le cadre de la porte des poules
        "baie_large": mm(c.XLength), "baie_haut": mm(c.ZLength),
        "baie_sol": mm(c.ZMin - b.sol),
        "cadre_profondeur": mm(c.YLength), "cadre_haut": mm(c.ZLength),
        "cadre_traverse": mm(c.XLength - 2 * e), "cadre_ep": e,
        "poules_large": mm(b.x1 - b.x0), "poules_haut": mm(b.z1 - b.z0),
        "poules_seuil": mm(b.z0 - b.sol), "saillie": abri.EXT,
        "poules_diagonale": round(math.hypot(b.x1 - b.x0, b.z1 - b.z0)),
        # Les cadres des trappes
        "montant_long": mm(m[0].ZLength), "pied": mm(m[0].ZMin),
        "traverse_1": mm(t[0].YLength), "traverse_2": mm(t[2].YLength),
        "trappe_large": mm(b.passage.YLength), "trappe_haut": mm(b.passage.ZLength),
        "trappe_diagonale": round(math.hypot(b.passage.YLength, b.passage.ZLength)),
        "trappe_seuil": mm(b.passage.ZMin),
        "biais": fixations.BIAIS_RETRAIT, "biais_ecart": fixations.BIAIS_ECART,
        "cote_retrait": fixations.COTE_RETRAIT,
        "bois_ep": abri.OSS, "bois_large": preau.CADRE, "bord_trou": abri.BORD_TIRE_FOND,
        # Les portes
        "etabli": portes.ETAPES_ETABLI, "au_mur": portes.ETAPE_MUR, "boitier": portes.ETAPES_BOITIER,
        "poules_kg": f"{poules['masse_kg']:.0f}", "trappe_kg": f"{trappe['masse_kg']:.0f}",
        "trou_ferme": mm(-xs[0]), "trou_range": mm(xs[1] - poules["passage"]["largeur_mm"]),
        "trous_haut": ", ".join(mm(z) for z in zs[:-1]) + f" et {mm(zs[-1])}",
        "trou_ferme_t": mm(-xt[0]), "trou_range_t": mm(xt[1] - trappe["passage"]["largeur_mm"]),
        "trous_haut_t": ", ".join(mm(z) for z in zt[:-1]) + f" et {mm(zt[-1])}",
        "prise": fixations.TIRE_FOND_LONG - fixations.PROFIL_PORTE,
        "doublage": abri.PVC,
        "descente": mm(b.z0 - b.poules.encombrement().ZMin),
        "cable": mm(b.poules.porte.entree_cable(b.poules.pose).z - b.sol),
    }


# --- Le passage de la porte des poules ------------------------------------------------


def _d_verifier_baie(modele):
    b = _Bloc(modele)
    c, y = b.cadre, float(abri.MUR)
    return Detail(cotes=(
        Cote("Baie", "largeur, de bois à bois", (c.XMin, y, c.ZMax), (c.XMax, y, c.ZMax), SUR, 40),
        Cote("Baie", "hauteur, de bois à bois", (c.XMax, y, c.ZMin), (c.XMax, y, c.ZMax), DROITE, 40),
        depuis("Baie", "son bas, depuis le caillebotis", (c.XMin, y, c.ZMin), 2, b.sol, GAUCHE, 34)))


def _planches(b) -> tuple[list, float]:
    """Les quatre planches du cadre, à plat côte à côte : les montants, puis les
    traverses (x : leur longueur)."""
    c, e = b.cadre, abri.CADRE_POULES
    formes, y = [], 0.0
    for longueur in (c.ZLength, c.ZLength, c.XLength - 2 * e, c.XLength - 2 * e):
        formes.append(Part.makeBox(longueur, c.YLength, e, V(0, y, 0)))
        y += c.YLength + _ETABLI
    return formes, y - _ETABLI


def _d_couper_planches(modele):
    formes, _ = _planches(_Bloc(modele))
    m, t = formes[0].BoundBox, formes[2].BoundBox
    return Detail(formes=tuple(formes), cotes=(
        Cote("Montant, deux", "longueur", (m.XMin, m.YMin, m.ZMax), (m.XMax, m.YMin, m.ZMax), AVANT, 26),
        Cote("Traverse, deux", "longueur", (t.XMin, t.YMax, t.ZMax), (t.XMax, t.YMax, t.ZMax), DERRIERE, 18),
        Cote("Les quatre planches", "largeur une fois refendues", (m.XMin, m.YMin, m.ZMax), (m.XMin, m.YMax, m.ZMax),
             GAUCHE, 36)))


def _d_percer_cadre(modele):
    b = _Bloc(modele)
    c = b.cadre
    angles = sorted(p for p in b.points("angles du cadre", fixations.VIS_CADRE) if p[0] == c.XMin)
    cotes = sorted(p for p in b.points("côtés du cadre", fixations.VIS_CADRE)
                   if abs(p[0] - c.XMin - abri.CADRE_POULES) < 0.1 and c.ZMin + 50 < p[2] < c.ZMax - 50)
    bas = [p for p in angles if p[2] < c.Center.z]
    haut = [p for p in angles if p[2] > c.Center.z]
    au_bout, au_cote = "Trous du bout bas", "Trous du milieu"
    return Detail(trous=(
        Trou(au_bout, _CADRE, 5, tuple(bas), DROITE, (
            depuis(au_bout, "centre, depuis le bout de la planche", bas[0], 2, c.ZMin, AVANT, 60, True),
            depuis(au_bout, "le premier, depuis le bord côté préau", bas[0], 1, c.YMin, SOUS, 46, True)),
            (entraxe(au_bout, "de l’un à l’autre", bas[0], bas[1], 1, SOUS, 46, True),), loupe=True),
        Trou("Trous du bout haut, pareils", _CADRE, 5, tuple(haut), DROITE, (
            depuis("Trous du bout haut", "centre, depuis le bout de la planche", haut[0], 2, c.ZMax, AVANT, 40),
            depuis("Trous du bout haut", "le premier, depuis le bord côté préau", haut[0], 1, c.YMin, SUR, 40)),
            (entraxe("Trous du bout haut", "de l’un à l’autre", haut[0], haut[1], 1, SUR, 40),)),
        Trou(au_cote, _CADRE, 5, tuple(cotes), GAUCHE, (
            depuis(au_cote, "le premier, depuis le bout de la planche", cotes[0], 2, c.ZMin, DERRIERE, 46),
            depuis(au_cote, "centre, depuis le bord côté abri", cotes[0], 1, c.YMax, SOUS, 30)),
            (entraxe(au_cote, "de l’un à l’autre", cotes[0], cotes[1], 2, DERRIERE, 46),))),
        loupe=Loupe((c.XMin, c.Center.y, c.ZMin + 30), 250, titre="Gros plan : le bout bas"))


def _d_assembler_cadre(modele):
    b = _Bloc(modele)
    c = b.cadre
    return Detail(lots=("angles du cadre",), cotes=(
        Cote("Passage", "largeur, entre les montants", (b.x0, c.YMax, b.z1), (b.x1, c.YMax, b.z1), SUR, 46),
        Cote("Passage", "hauteur, entre les traverses", (b.x0, c.YMax, b.z0), (b.x0, c.YMax, b.z1), DROITE, 66)),
        loupe=Loupe((c.XMin + 10, c.Center.y, c.ZMin + 25), 330, DEDANS_BIAIS, "Gros plan : un angle"))


def _d_poser_cadre(modele):
    b = _Bloc(modele)
    c = b.cadre
    return Detail(cotes=(
        depuis("Cadre", "dessus du seuil, depuis le caillebotis", (c.XMax, c.YMax, b.z0), 2, b.sol, DROITE, 40),
        Cote("Passage", "largeur", (b.x0, c.YMax, b.z1), (b.x1, c.YMax, b.z1), SUR, 56),
        Cote("Passage", "hauteur", (b.x0, c.YMax, b.z0), (b.x0, c.YMax, b.z1), GAUCHE, 56)))


def _d_visser_cadre(modele):
    b = _Bloc(modele)
    c = b.cadre
    vis = b.points("côtés du cadre", fixations.VIS_CADRE)
    seuil = sorted(p for p in vis if abs(p[2] - b.z0) < 0.1)
    cote = sorted((p for p in vis if abs(p[0] - b.x0) < 0.1 and b.z0 + 1 < p[2] < b.z1 - 1), key=lambda p: p[2])
    return Detail(lots=("côtés du cadre",), cotes=(
        depuis("Vis du seuil", "la première, depuis le montant", seuil[0], 0, b.x0, SOUS, 60),
        entraxe("Vis du seuil", "de l’une à l’autre", seuil[0], seuil[1], 0, SOUS, 60),
        depuis("Vis du montant", "la première, depuis le seuil", cote[0], 2, b.z0, DROITE, 96),
        entraxe("Vis du montant", "de l’une à l’autre", cote[0], cote[1], 2, DROITE, 96),
        depuis("Toutes les vis", "depuis le bord côté abri", seuil[0], 1, c.YMax, GAUCHE, 20, True)),
        loupe=Loupe((c.Center.x, c.Center.y, b.z0), 480, DESSUS, "Gros plan : le seuil, vu de dessus"))


def _d_verifier_cadre(modele):
    b = _Bloc(modele)
    y = b.cadre.YMax
    return Detail(cotes=(
        Cote("Passage", "ses deux diagonales", (b.x0, y, b.z0), (b.x1, y, b.z1)),
        depuis("Seuil", "depuis le caillebotis", (b.x1, y, b.z0), 2, b.sol, DROITE, 70)))


# --- Les cadres des trappes --------------------------------------------------------------


def _d_couper_trappes(modele):
    b = _Bloc(modele)
    m, t = b.montants, b.traverses
    x = m[0].XMax
    return Detail(cotes=(
        Cote("Montant, trois par trappe", "longueur", (x, m[0].YMin, m[0].ZMin), (x, m[0].YMin, m[0].ZMax), AVANT, 40),
        Cote("Traverse du passage, deux par trappe", "longueur", (x, t[1].YMin, t[1].ZMax), (x, t[1].YMax, t[1].ZMax),
             SUR, 30),
        Cote("Traverse côté abri, deux par trappe", "longueur", (x, t[3].YMin, t[3].ZMax), (x, t[3].YMax, t[3].ZMax),
             SUR, 30)))


def _biais(b, i: int) -> tuple[list, list]:
    """Les vis en biais d’une traverse : celles de son dessus et de son dessous, de
    l’avant vers l’Abri."""
    t = b.traverses[i]
    siennes = sorted((p for p in b.points("traverses des trappes", fixations.VIS_TRAPPE)
                      if abs(p[0] - t.Center.x) < 20 and t.YMin < p[1] < t.YMax and t.ZMin - 1 < p[2] < t.ZMax + 1),
                     key=lambda p: p[1])
    return [p for p in siennes if p[2] > t.Center.z], [p for p in siennes if p[2] < t.Center.z]


def _d_percer_traverses(modele):
    b = _Bloc(modele)
    t = b.traverses[1]
    dessus, dessous = _biais(b, 1)
    objet, sous = "Trous du dessus", "Trous du dessous, de même"
    profondeur = "à 45° vers le bout, jusqu’à ressortir au bout du bois"
    return Detail(trous=(
        Trou(objet, _TRAVERSE + "Parc A 2", 4, tuple(dessus), SOUS, (
            depuis(objet, "chacun, depuis le bout de la traverse", dessus[0], 1, t.YMin, DROITE, 44, True),
            depuis(objet, "depuis la face côté préau", dessus[0], 0, t.XMax, AVANT, 22, True)),
            (entraxe(objet, "de l’un à l’autre", dessus[0], dessus[1], 1, SUR, 40),), profondeur),
        Trou(sous, _TRAVERSE + "Parc A 2", 4, tuple(dessous), SUR, (
            depuis(sous, "chacun, depuis le bout de la traverse", dessous[0], 1, t.YMin, SOUS, 34),
            depuis(sous, "depuis la face côté parc", dessous[0], 0, t.XMin, AVANT, 22, True)),
            (entraxe(sous, "de l’un à l’autre", dessous[0], dessous[1], 1, SOUS, 60),), profondeur)),
        loupe=Loupe((t.Center.x, t.YMin + 14, t.ZMax), 250, DESSUS, "Gros plan : le bout, vu de dessus"))


def _d_assembler_trappes(modele):
    b = _Bloc(modele)
    m, t, p = b.montants, b.traverses, b.passage
    x = m[0].XMax
    vis = _biais(b, 1)[0][0]
    return Detail(lots=("traverses des trappes",), cotes=(
        Cote("Passage", "largeur, entre les montants", (x, p.YMin, p.ZMin), (x, p.YMax, p.ZMin), SOUS, 60),
        Cote("Passage", "hauteur, entre les traverses", (x, p.YMin, p.ZMin), (x, p.YMin, p.ZMax), AVANT, 70),
        Cote("Cadre", "entre le deuxième montant et le troisième", (x, m[1].YMax, p.ZMin), (x, m[2].YMin, p.ZMin),
             SOUS, 60),
        Cote("Traverse basse", "au ras du pied des montants", (x, m[0].YMin, t[0].ZMin), (x, m[0].YMin, t[0].ZMax),
             AVANT, 40),
        depuis("Vis en biais", "depuis le montant", vis, 1, t[1].YMin, SUR, 16, True)),
        loupe=Loupe((x, t[1].YMin + 10, t[1].Center.z), 360))


def _d_dresser_trappe(modele):
    b = _Bloc(modele)
    m, p = b.montants, b.passage
    x = m[0].XMax
    return Detail(cotes=(
        Cote("Cadre", "pied, au-dessus du terrain", (x, m[2].YMax, 0.0), (x, m[2].YMax, m[2].ZMin), DERRIERE, 60,
             True),
        depuis("Passage", "son seuil, depuis le terrain", (x, p.YMin, p.ZMin), 2, 0.0, AVANT, 130),
        Cote("Cadre", "hauteur, jusque sous la lisse du milieu", (x, m[2].YMax, m[2].ZMin), (x, m[2].YMax, m[2].ZMax),
             DERRIERE, 50)),
        decor=(Part.makeBox(60, 1500, 4, V(x - 60, m[0].YMin - 150, -4)),),
        loupe=Loupe((x, m[2].YMax - 20, m[2].ZMin + 8), 110, titre="Gros plan : le pied"))


def _tetes(b, k: int) -> list:
    """Les deux vis de la tête d’un montant du Parc A, de l’avant vers l’Abri."""
    m = b.montants[k]
    return sorted((p for p in b.points("têtes des montants", fixations.VIS_TRAPPE)
                   if abs(p[0] - m.Center.x) < 20 and m.YMin - 1 < p[1] < m.YMax + 1), key=lambda p: p[1])


def _d_percer_tetes(modele):
    b = _Bloc(modele)
    m = b.montants[0]
    avant, derriere = _tetes(b, 0)
    trous = []
    for centre, cote, sens, face, bord, vers in (
            (avant, "côté avant", DERRIERE, "préau", m.XMax, 60), (derriere, "côté abri", AVANT, "parc", m.XMin, 60)):
        objet = f"Trou {cote} du montant"
        trous.append(Trou(objet, _MONTANT + "Parc A 1", 4, (centre,), sens, (
            depuis(objet, "depuis le dessous de la lisse", centre, 2, m.ZMax, tuple(-c for c in sens), vers, True),
            depuis(objet, f"depuis la face côté {face}", centre, 0, bord, SOUS, 24, True)),
            (), f"à 45° vers le haut, {fixations.BIAIS_PERCAGE} mm de long"))
    return Detail(trous=tuple(trous), loupe=Loupe((m.XMax, m.Center.y, m.ZMax - 20), 330, DU_PREAU_BIAIS))


def _d_visser_tetes(modele):
    b = _Bloc(modele)
    m = b.montants[0]
    avant, _ = _tetes(b, 0)
    return Detail(lots=("têtes des montants",), cotes=(
        depuis("Vis en biais", "sous la lisse du milieu", avant, 2, m.ZMax, AVANT, 44, True),),
        loupe=Loupe((m.XMax, m.Center.y, m.ZMax - 12), 260))


# --- Les portes -----------------------------------------------------------------------------


def _d_assembler_portes(modele):
    b = _Bloc(modele)
    e = b.poules.encombrement()
    return Detail(cotes=(
        Cote("Porte 350 × 450", "longueur du cadre", (e.XMin, e.YMax, e.ZMin), (e.XMax, e.YMax, e.ZMin), SOUS, 30),
        Cote("Porte 350 × 450", "hauteur, boîtier compris", (e.XMin, e.YMax, e.ZMin), (e.XMin, e.YMax, e.ZMax),
             DROITE, 40)))


def _colonnes(b, porte, vers: tuple) -> tuple[Trou, Trou]:
    """Les six trous d’une porte sur son mur, une colonne de chaque côté du passage :
    celui du milieu depuis le seuil, puis d’un trou au suivant."""
    poules = porte is b.poules
    axe, bords = (0, (b.x0, b.x1)) if poules else (1, (b.passage.YMin, b.passage.YMax))
    seuil = b.z0 if poules else b.passage.ZMin
    trous = b.trous(porte)
    sens = tuple(float(round(c)) for c in porte.trous_fixation()[0].sens)
    colonnes = []
    for cote, centres, bord, hors in zip(("fermeture", "rangement"), (trous[:3], trous[3:]), bords, vers):
        nom = f"Trous côté {cote}"
        colonnes.append(Trou(nom, _CADRE if poules else _MONTANT + "Parc A 1", 4, tuple(centres), sens, (
            depuis(nom, "depuis le bord du passage", centres[0], axe, bord, SOUS, 64),
            depuis(nom, "celui du milieu, depuis le seuil du passage", centres[1], 2, seuil, hors, 30)),
            (entraxe(nom, "d’un trou au suivant", centres[1], centres[2], 2, hors, 30),),
            f"{fixations.TIRE_FOND_LONG - fixations.PROFIL_PORTE} mm de profond"))
    return tuple(colonnes)


def _tracer(trous, axe) -> Detail:
    """Les mêmes cotes que pour percer, et au crayon un trait d’aplomb par colonne, coupé
    d’un petit trait à chaque trou."""
    traits = [(avec(t.centres[0], 2, t.centres[0][2] - 40), avec(t.centres[-1], 2, t.centres[-1][2] + 40))
              for t in trous]
    traits += [(avec(c, axe, c[axe] - 30), avec(c, axe, c[axe] + 30)) for t in trous for c in t.centres]
    return Detail(axes=tuple(traits), cotes=tuple(c for t in trous for c in t.cotes))


def _d_tracer_poules(modele):
    b = _Bloc(modele)
    return _tracer(_colonnes(b, b.poules, (GAUCHE, DROITE)), 0)


def _d_tracer_trappes(modele):
    b = _Bloc(modele)
    return _tracer(_colonnes(b, b.trappe, (AVANT, DERRIERE)), 1)


def _d_percer_poules(modele):
    b = _Bloc(modele)
    return Detail(trous=_colonnes(b, b.poules, (GAUCHE, DROITE)))


def _d_percer_trappes(modele):
    b = _Bloc(modele)
    return Detail(trous=_colonnes(b, b.trappe, (AVANT, DERRIERE)))


def _d_fixer_poules(modele):
    b = _Bloc(modele)
    tetes = sorted(b.points("tire-fonds de la porte des poules", fixations.TIRE_FOND))
    e = b.poules.encombrement()
    return Detail(lots=("tire-fonds de la porte des poules",), cotes=(
        depuis("Porte", "son dessous, sous le seuil du passage", (e.XMax, e.YMax, e.ZMin), 2, b.z0, DROITE, 40),
        depuis("Porte", "son bout côté fermeture, depuis le bord du passage", (e.XMin, e.YMax, e.ZMin), 0, b.x0,
               SOUS, 40)),
        loupe=Loupe(tetes[0], 150))


def _d_fixer_trappes(modele):
    b = _Bloc(modele)
    tetes = sorted((p for p in b.points("tire-fonds des trappes", fixations.TIRE_FOND)
                    if abs(p[0] - b.passage.XMax) < 300), key=lambda p: (round(p[1]), p[2]))
    e, p = b.trappe.encombrement(), b.passage
    return Detail(lots=("tire-fonds des trappes",), cotes=(
        depuis("Porte", "son dessous, sous le seuil du passage", (e.XMin, e.YMax, e.ZMin), 2, p.ZMin, DERRIERE, 40),
        depuis("Porte", "son bout côté fermeture, depuis le bord du passage", (e.XMin, e.YMin, e.ZMin), 1, p.YMin,
               SOUS, 40)),
        loupe=Loupe(tetes[0], 150))


def _d_boitiers(modele):
    b = _Bloc(modele)
    cable = tuple(b.poules.porte.entree_cable(b.poules.pose))
    e = b.poules.encombrement()
    return Detail(cotes=(
        depuis("Câble du bus", "son entrée, depuis le caillebotis", cable, 2, b.sol, DROITE, 40),
        Cote("Porte", "son dessus, depuis le caillebotis", (e.XMax, e.YMax, b.sol), (e.XMax, e.YMax, e.ZMax), DROITE,
             40)))


# --- Les sous-étapes ---------------------------------------------------------------------------

_BAIE, _CADRE_POULES, _CADRES_TRAPPES = "Vérifier la baie", "Le cadre de la porte des poules", "Les cadres des trappes"
_MONTER, _FIXER_POULES, _FIXER_TRAPPES, _FINIR = (
    "Assembler les portes", "Fixer la porte des poules", "Fixer les trappes", "Finir les portes")
_TOUTES = (_POULES, *_TRAPPES)
_LIENS = tuple((f"Notice de Thyra, porte {taille} : {quoi}", portes.notice(taille))
               for taille, quoi in (("350 × 450", "la porte des poules"), ("400 × 500", "les deux trappes")))
_VUE_BAIE = dict(cadre=(_CADRE,), marge=330, direction=DEDANS, bouts=_BOUTS_DEDANS)
_VUE_TRAPPE = dict(cadre=_CADRE_A, marge=90, direction=DU_PREAU, bouts=_BOUTS_PREAU)


def _tire_fonds(compte) -> Quincaillerie:
    """Six par porte, livrés avec elle."""
    nom, n = (_POULES, 1) if compte == 1 else (_TRAPPE_A, 2)
    return Quincaillerie("Tire-fond inox 6×120 et sa rondelle, six par porte", None, lambda _: 6 * n, fournie_avec=nom)


PORTES = Guide(
    bloc=portes.GROUPE,
    fichier="guide-portes.json",
    prefixe="guide-portes",
    titre="Poser les portes",
    introduction=(
        "Ce guide pose les trois portes automatiques à l’étape « {etape} » du chantier : la porte des poules, dans la "
        "façade de l’abri, et les deux trappes vers les parcs, dans la clôture du préau. On prépare d’abord les bois "
        "qui les portent, puis on assemble chaque porte sur l’établi avec la notice de Thyra, et on la fixe. Dans "
        "l’abri, le doublage est déjà posé ; dehors, les lisses de la clôture le sont, le grillage pas encore."
    ),
    sous_etapes=(
        # --- La baie
        SousEtape(
            partie=_BAIE, operation="vérifier", pose=False,
            titre="Mesurer la baie",
            consignes=(
                "La baie est le trou laissé dans la façade, entre deux bois debout. Mesurer sa largeur et sa hauteur, "
                "à chaque bout.",
                "Poser le niveau sur son bas, puis contre ses deux côtés.",
            ),
            pieces=(_CADRE,),
            outils=(_METRE, "Niveau à bulle"),
            reglage="La baie fait {baie_large} × {baie_haut} mm, d’aplomb et de niveau. Le doublage s’arrête au ras "
                    "de ses bords.",
            vue=Vue(montrees=_OSSATURE, **_VUE_BAIE),
            detail=_d_verifier_baie,
        ),
        # --- Le cadre de la porte des poules
        SousEtape(
            partie=_CADRE_POULES, operation="couper", pose=False,
            titre="Couper les quatre planches",
            consignes=(
                "Scier d’abord la planche en longueur : deux montants de {cadre_haut} mm et deux traverses de "
                "{cadre_traverse} mm.",
                "Puis les refendre (les scier dans la longueur) à {cadre_profondeur} mm de large, la scie contre son "
                "guide. Un magasin de bricolage peut faire ces coupes.",
                "Poncer les arêtes : les poules passeront contre.",
            ),
            pieces=(_CADRE,),
            outils=("Scie circulaire et son guide", "Lunettes de protection", "Papier de verre", _METRE),
            reglage="Les deux montants ont la même longueur, les deux traverses aussi, et chaque coupe est d’équerre.",
            vue=Vue(montrees=(), direction=DESSUS, bouts=()),
            detail=_d_couper_planches,
        ),
        SousEtape(
            partie=_CADRE_POULES, operation="percer", pose=False,
            titre="Percer les montants et les traverses",
            consignes=(
                "Percer à Ø 5, de part en part, les six trous de chaque montant : deux à chaque bout, pour les angles, "
                "et deux au milieu, pour fixer le cadre à la façade.",
                "Percer de même deux trous dans chaque traverse, sur la même ligne que ceux du milieu, à "
                "{cote_retrait} mm de chaque bout.",
                "Fraiser chaque trou du côté où la vis entre : dehors aux angles, dans le passage au milieu.",
            ),
            pieces=(_CADRE,),
            outils=(_FORET_5, "Fraise à bois", _METRE),
            reglage="La tête d’une vis posée dans chaque trou ne dépasse pas du bois.",
            vue=Vue(montrees=(_CADRE,), direction=PIGNON,
                    bouts=("← côté abri", "côté préau →", "un montant, sa face extérieure")),
            detail=_d_percer_cadre,
        ),
        SousEtape(
            partie=_CADRE_POULES, operation="fixer", pose=False,
            titre="Assembler le cadre",
            consignes=(
                "Poser les quatre planches debout sur l’établi, les traverses entre les montants, au ras de leurs bouts.",
                "Visser chaque angle par deux vis 5 × 60, à travers le montant.",
                "Mesurer les deux diagonales du passage avant de bloquer les vis : si elles diffèrent, pousser l’angle "
                "le plus long.",
            ),
            pieces=(_CADRE,),
            quincaillerie=(
                Quincaillerie("Vis 5×60, deux par angle", fixations.VIS_CADRE, fois(8, _n("Cadre de porte des poules"))),
            ),
            outils=(_TX25, "Équerre de menuisier", "Serre-joints", _METRE),
            reglage="Le passage fait {poules_large} × {poules_haut} mm, et ses deux diagonales {poules_diagonale} mm.",
            vue=Vue(montrees=(_CADRE,), direction=DEDANS, bouts=()),
            detail=_d_assembler_cadre,
        ),
        SousEtape(
            partie=_CADRE_POULES, operation="poser",
            titre="Poser le cadre dans la baie",
            consignes=(
                "De l’intérieur de l’abri, enfoncer le cadre dans la baie. S’il force, raboter un peu ses montants.",
                "Le pousser jusqu’à ce que son bord soit au ras du doublage : posée dessus, une règle ne bascule pas. La "
                "porte s’appuiera sur les deux.",
            ),
            pieces=(_CADRE,),
            outils=("Maillet et cale de bois", "Règle de 1 m", _METRE),
            reglage="Dehors, le cadre dépasse de {saillie} mm de l’ossature, au ras du bardage. Le dessus du seuil est à "
                    "{poules_seuil} mm du caillebotis.",
            vue=Vue(montrees=(_CADRE,), contexte=_OSSATURE + _DOUBLAGE, **_VUE_BAIE),
            detail=_d_poser_cadre,
        ),
        SousEtape(
            partie=_CADRE_POULES, operation="fixer", pose=False,
            titre="Visser le cadre dans l’ossature",
            consignes=(
                "Du passage, visser une vis 5 × 60 dans chaque trou du milieu : deux par côté, seuil et dessus compris.",
                "Ne pas mettre de vis plus longue : derrière, le bois n’a que {bois_ep} mm d’épaisseur.",
            ),
            pieces=(_CADRE,),
            quincaillerie=(
                Quincaillerie("Vis 5×60, deux par côté", fixations.VIS_CADRE, fois(8, _n("Cadre de porte des poules"))),
            ),
            outils=(_TX25, "Niveau à bulle"),
            reglage="Le cadre ne bouge plus, et aucune tête de vis ne dépasse dans le passage.",
            vue=Vue(montrees=(_CADRE,), contexte=_OSSATURE, **_VUE_BAIE),
            detail=_d_visser_cadre,
        ),
        SousEtape(
            partie=_CADRE_POULES, operation="vérifier", pose=False,
            titre="Vérifier le passage des poules",
            consignes=("Mesurer de nouveau les deux diagonales du passage, et la hauteur du seuil.",),
            pieces=(_CADRE,),
            outils=(_METRE, "Niveau à bulle"),
            reglage="Les deux diagonales font {poules_diagonale} mm, à 2 mm près, et le seuil est de niveau.",
            vue=Vue(montrees=(_CADRE,), contexte=_OSSATURE + _DOUBLAGE, **_VUE_BAIE),
            detail=_d_verifier_cadre,
        ),
        # --- Les cadres des trappes
        SousEtape(
            partie=_CADRES_TRAPPES, operation="couper", pose=False,
            titre="Couper les bois des deux cadres",
            consignes=(
                "Le cadre d’une trappe est en bois 45 × 95 traité classe 4, fait pour rester près du sol. L’autre trappe "
                "a les mêmes bois.",
                "Pour chaque trappe : trois montants de {montant_long} mm, deux traverses de {traverse_1} mm et deux de "
                "{traverse_2} mm.",
                "Badigeonner chaque coupe de produit de traitement : la scie a mis à nu du bois non traité.",
            ),
            pieces=_CADRES,
            outils=("Scie à onglet ou scie circulaire", "Produit de traitement des coupes et pinceau", _METRE),
            reglage="Les trois montants d’une trappe, posés côte à côte, ont la même longueur.",
            vue=Vue(montrees=_CADRE_A, direction=DU_PREAU, bouts=()),
            detail=_d_couper_trappes,
        ),
        SousEtape(
            partie=_CADRES_TRAPPES, operation="percer", pose=False,
            titre="Percer les traverses en biais",
            consignes=(
                "Une vis droite devrait traverser les {bois_large} mm du montant : on visse donc en biais, de la traverse vers le "
                "montant.",
                "À {biais} mm de chaque bout, sur le dessus et sur le dessous, commencer le trou droit, puis pencher la "
                "perceuse à 45° vers le bout.",
                "Décaler chaque trou de {biais_ecart} mm du milieu du bois : celui du dessus vers le préau, celui du "
                "dessous vers le parc. Les deux vis se croiseront sans se toucher.",
            ),
            pieces=(_TRAVERSE + "Parc A ", _TRAVERSE + "Parc B "),
            outils=(_FORET_4, "Fausse équerre réglée à 45°", _METRE),
            reglage="Le foret ressort au bout de la traverse, à {biais} mm de l’arête.",
            vue=Vue(montrees=(_TRAVERSE + "Parc A 2",), direction=DU_PREAU, bouts=()),
            detail=_d_percer_traverses,
        ),
        SousEtape(
            partie=_CADRES_TRAPPES, operation="fixer",
            titre="Assembler les cadres à plat",
            consignes=(
                "Poser les bois à plat sur un sol plan, aux cotes de l’image. Les deux traverses basses sont au ras du "
                "pied des montants.",
                "Le cadre du Parc B se monte en miroir : vus du préau, les deux grands vides sont du côté de l’avant.",
                "Serrer, puis visser deux vis 6 × 100 en biais à chaque bout de traverse, une dessus, une dessous.",
            ),
            pieces=_CADRES,
            quincaillerie=(
                Quincaillerie("Vis 6×100, deux par bout de traverse", fixations.VIS_TRAPPE,
                              fois(4, _n("Traverse du cadre de trappe"))),
            ),
            outils=(_TX25, "Serre-joints longs", "Équerre de menuisier", _METRE),
            reglage="Le passage fait {trappe_large} × {trappe_haut} mm, et ses deux diagonales {trappe_diagonale} mm.",
            vue=Vue(montrees=_CADRE_A, direction=DU_PREAU, bouts=()),
            detail=_d_assembler_trappes,
        ),
        SousEtape(
            partie=_CADRES_TRAPPES, operation="présenter", pose=False,
            titre="Dresser chaque cadre entre les lisses",
            consignes=(
                "Dresser le cadre dans l’ouverture de la clôture, à plat dans l’épaisseur des lisses : entre les deux "
                "lisses basses, sous celle du milieu. Le passage est du côté de l’avant du préau.",
                "Glisser des cales de {pied} mm sous ses montants, puis le bloquer aux serre-joints contre la lisse.",
            ),
            pieces=_CADRES,
            outils=("Cales de 5 mm", "Serre-joints", "Niveau à bulle", _DEUX),
            reglage="Les montants sont d’aplomb et touchent la lisse du milieu. Le seuil est à {trappe_seuil} mm du terrain.",
            vue=Vue(montrees=_CADRE_A, contexte=_LISSES_A, **_VUE_TRAPPE),
            detail=_d_dresser_trappe,
        ),
        SousEtape(
            partie=_CADRES_TRAPPES, operation="percer", pose=False,
            titre="Percer la tête des montants",
            consignes=(
                "À {biais} mm sous la lisse, percer un trou de chaque côté du montant, à 45° vers le haut, jusque dans la "
                "lisse.",
                "Les décaler de {biais_ecart} mm du milieu, l’un vers le préau, l’autre vers le parc. Faire de même sur "
                "les trois montants.",
            ),
            pieces=_MONTANTS,
            outils=(_FORET_4, "Fausse équerre réglée à 45°", _METRE),
            reglage="Le foret est entré dans la lisse, sans ressortir dessus.",
            vue=Vue(montrees=(_MONTANT + "Parc A 1",), contexte=_LISSES_A + (_TRAVERSE + "Parc A ",), cadre=_CADRE_A,
                    marge=90, direction=DU_PREAU_BIAIS),
            detail=_d_percer_tetes,
        ),
        SousEtape(
            partie=_CADRES_TRAPPES, operation="fixer", pose=False,
            titre="Visser les cadres aux lisses",
            consignes=(
                "Visser deux vis 6 × 100 en biais en tête de chaque montant, dans la lisse du milieu.",
                "Visser le bout libre de chaque lisse basse contre le montant qu’il touche, en biais aussi, avec les deux "
                "vis 6 × 120 gardées pour lui à l’étape de la clôture.",
                "Retirer les cales : le pied reste en l’air, il ne boit pas l’eau du sol.",
            ),
            pieces=_CADRES,
            quincaillerie=(
                Quincaillerie("Vis 6×100, deux par tête de montant", fixations.VIS_TRAPPE,
                              fois(2, _n("Montant du cadre de trappe"))),
            ),
            outils=(_TX25, "Niveau à bulle"),
            reglage="Poussé à la main, le cadre ne bouge pas, et les diagonales du passage font toujours "
                    "{trappe_diagonale} mm.",
            vue=Vue(montrees=_CADRE_A, contexte=_LISSES_A, **_VUE_TRAPPE),
            detail=_d_visser_tetes,
        ),
        # --- Les portes, avec la notice de Thyra
        SousEtape(
            partie=_MONTER, operation="présenter", pose=False,
            titre="Assembler les trois portes sur l’établi",
            consignes=(
                "C’est le moment : les bois sont prêts. Ouvrir la notice de Thyra de la bonne taille : 350 × 450 pour la "
                "porte des poules, 400 × 500 pour les deux trappes.",
                "Suivre ses étapes {etabli}, et s’arrêter là : son étape {au_mur} (fixer au mur) est remplacée par la "
                "suite de ce guide, et le boîtier se monte sur la porte déjà fixée.",
                "La notice montre le vantail rangé à droite : c’est la trappe du Parc A. La porte des poules et la trappe "
                "du Parc B se rangent à gauche : les monter en miroir.",
            ),
            pieces=_TOUTES,
            outils=("Ceux de la notice de Thyra", _DEUX),
            reglage="Sur l’établi, chaque vantail coulisse à la main d’un bout à l’autre sans frotter.",
            vue=Vue(montrees=(_POULES,), direction=DEDANS, bouts=()),
            detail=_d_assembler_portes,
            liens=_LIENS,
        ),
        # --- Fixer la porte des poules
        SousEtape(
            partie=_FIXER_POULES, operation="tracer", pose=False,
            titre="Tracer les six trous sur le doublage",
            consignes=(
                "Dans l’abri, tracer un trait d’aplomb de chaque côté du passage : à {trou_ferme} mm de son bord vers le "
                "pignon technique, à {trou_range} mm de l’autre bord vers la porte de service.",
                "Sur chaque trait, marquer trois croix, à {trous_haut} mm au-dessus du seuil.",
            ),
            pieces=(_CADRE,),
            outils=("Niveau à bulle", _METRE),
            reglage="Les croix des deux côtés sont de niveau deux à deux.",
            vue=Vue(montrees=(_CADRE,), contexte=_DOUBLAGE, cadre=(_POULES,), marge=60, direction=DEDANS,
                    bouts=_BOUTS_DEDANS),
            detail=_d_tracer_poules,
        ),
        SousEtape(
            partie=_FIXER_POULES, operation="percer", pose=False,
            titre="Percer les avant-trous dans la façade",
            consignes=(
                "Coller un ruban sur le foret à {prise} mm de sa pointe. Percer chaque croix à Ø 4 jusqu’au ruban : les "
                "{doublage} mm du doublage, puis le bois.",
                "Derrière chaque trait, un bois debout de l’ossature attend les tire-fonds. Si le foret s’enfonce d’un "
                "coup après le doublage, il est à côté : reprendre les cotes.",
            ),
            pieces=(_CADRE,),
            outils=(_FORET_4, "Ruban adhésif", _METRE),
            reglage="De la sciure de bois sort de chacun des six trous.",
            vue=Vue(montrees=(_CADRE,), contexte=("Montant façade ", "Potelet façade "), cadre=(_POULES,), marge=60,
                    direction=DEDANS, bouts=_BOUTS_DEDANS),
            detail=_d_percer_poules,
        ),
        SousEtape(
            partie=_FIXER_POULES, operation="fixer",
            titre="Visser la porte des poules",
            consignes=(
                "À deux (elle pèse {poules_kg} kg finie), présenter la porte contre le doublage, le vantail rangé vers la "
                "porte de service. Elle descend de {descente} mm sous le seuil, sans toucher le caillebotis.",
                "Passer un tire-fond et sa rondelle dans chaque trou des deux montants en aluminium, sans serrer. Vérifier "
                "le niveau, puis serrer les six, sans écraser l’aluminium. Pas de cheville : c’est du bois.",
            ),
            pieces=(_POULES,),
            quincaillerie=(_tire_fonds(1),),
            outils=("Clé plate ou douille de 10", "Niveau à bulle", _DEUX),
            reglage="La porte est de niveau et plaquée partout. Le vantail coulisse encore à la main, et le caillebotis se "
                    "soulève sans la toucher.",
            vue=Vue(montrees=(_POULES,), contexte=(_CADRE,), direction=DEDANS, bouts=_BOUTS_DEDANS),
            detail=_d_fixer_poules,
        ),
        # --- Fixer les trappes
        SousEtape(
            partie=_FIXER_TRAPPES, operation="tracer", pose=False,
            titre="Tracer les six trous de chaque trappe",
            consignes=(
                "Côté préau, tracer un trait d’aplomb sur les deux montants des bouts : à {trou_ferme_t} mm du bord du "
                "passage vers l’avant, à {trou_range_t} mm de l’autre bord vers l’abri.",
                "Sur chaque trait, marquer trois croix, à {trous_haut_t} mm au-dessus du seuil. Faire de même pour l’autre "
                "trappe.",
            ),
            pieces=_MONTANTS,
            outils=("Niveau à bulle", _METRE),
            reglage="Chaque croix est vers le milieu d’un montant, à {bord_trou} mm au moins de ses bords.",
            vue=Vue(montrees=_CADRE_A, contexte=_LISSES_A, **_VUE_TRAPPE),
            detail=_d_tracer_trappes,
        ),
        SousEtape(
            partie=_FIXER_TRAPPES, operation="percer", pose=False,
            titre="Percer les avant-trous des trappes",
            consignes=(
                "Percer chaque croix à Ø 4, bien droit, sur {prise} mm de profondeur : le ruban sur le foret l’arrête "
                "avant l’autre face.",
            ),
            pieces=_MONTANTS,
            outils=(_FORET_4, "Ruban adhésif", _METRE),
            reglage="Aucun trou ne ressort côté parc.",
            vue=Vue(montrees=_CADRE_A, contexte=_LISSES_A, **_VUE_TRAPPE),
            detail=_d_percer_trappes,
        ),
        SousEtape(
            partie=_FIXER_TRAPPES, operation="fixer",
            titre="Visser les deux trappes",
            consignes=(
                "À deux ({trappe_kg} kg finie), présenter chaque trappe contre son cadre, du côté du préau, le vantail "
                "rangé vers l’abri.",
                "Passer les six tire-fonds et leurs rondelles, vérifier le niveau, puis serrer sans écraser l’aluminium. "
                "Pas de cheville ici non plus.",
            ),
            pieces=_TRAPPES,
            quincaillerie=(_tire_fonds(2),),
            outils=("Clé plate ou douille de 10", "Niveau à bulle", _DEUX),
            reglage="Chaque trappe est de niveau et plaquée sur ses montants. Son vantail coulisse à la main sans frotter.",
            vue=Vue(montrees=(_TRAPPE_A,), contexte=_CADRE_A, direction=DU_PREAU, bouts=_BOUTS_PREAU),
            detail=_d_fixer_trappes,
        ),
        # --- Finir
        SousEtape(
            partie=_FINIR, operation="régler", pose=False,
            titre="Monter les boîtiers et essayer",
            consignes=(
                "Reprendre la notice de Thyra aux étapes {boitier} : le boîtier, le moteur, le câblage, puis les réglages "
                "du premier essai.",
                "Le câble du bus entre par-dessous le boîtier, à {cable} mm du caillebotis pour la porte des poules. Laisser "
                "chaque câble en attente, sa boucle d’égouttage faite : il se branchera avec le coffret technique.",
                "Le grillage de la clôture s’agrafe ensuite sur les cadres des trappes, côté parc.",
            ),
            pieces=_TOUTES,
            outils=("Ceux de la notice de Thyra",),
            reglage="Levier levé, chaque vantail s’ouvre et se ferme à la main. Les essais à la commande attendent le "
                    "courant.",
            vue=Vue(montrees=(_POULES,), contexte=(_CADRE,) + _DOUBLAGE, cadre=(_POULES,), marge=60, direction=DEDANS,
                    bouts=_BOUTS_DEDANS),
            detail=_d_boitiers,
            liens=_LIENS,
        ),
    ),
    cotes=_cotes_portes,
    lots=fixations.portes,
    situe=("Montant façade ", "Potelet façade ", "Linteau façade ", "Lisse de clôture "),
)
