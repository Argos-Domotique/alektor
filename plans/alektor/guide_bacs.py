"""Le guide des Bacs à fientes et du filtre (tickets #46 et #51) : une opération
par sous-étape, chaque cote lue sur le modèle, chaque fixation à sa place.

Comme celui du Tapis (alektor/guide_tapis.py) : les fonctions `_d_…` donnent
l’image de chaque sous-étape (cotes, trous, lots de fixations, gros plan) ; BACS
les range dans l’ordre du montage. Les vues montrent la bande 1, côté façade ;
les cotes se prennent depuis ce qu’on voit du chantier : le bout ou le flanc
d’un bras de la console, le bout de l’auge, jamais la PHE.
"""

from __future__ import annotations

import math

import FreeCAD
import Part

from alektor import fixations, nettoyage as n, pignon
from alektor.chiffrage import _n, boulons_des_bras, boulons_des_deflecteurs
from alektor.illustrations import _n as _nombre
from alektor.modele import Modele
from alektor.notice import (AVANT, COTE_PIGNON, DERRIERE, DESSOUS, DESSUS, DROITE, FACADE, FOND, GAUCHE,
                            PIGNON, SOUS, SUR, Cote, Detail, Guide, Loupe, Quincaillerie, SousEtape, Trou,
                            Vue, avec, depuis, entraxe, fois, mm, pieces, section_largeur)

V = FreeCAD.Vector

_B1 = "bande 1 "
_TRAVERSE = "Traverse de berceau 1"
_TRAVERSES = (_TRAVERSE, "Traverse de berceau 2")
_BRAS = ("Bras de console 1", "Bras de console 2")
_GLISSIERE = "Glissière de bac à fientes bande 1 1"
_GLISSIERES_B1 = ("Glissière de bac à fientes " + _B1,)
_BACS_B1 = ("Bac à fientes " + _B1,)
_CAPOT_B1 = ("Capot des bacs à fientes " + _B1,)
_GRILLE_B1 = ("Grille filtrante " + _B1,)
_CHAUSSETTE_B1 = ("Chaussette filtrante " + _B1,)
_DEFLECTEURS_B1 = ("Déflecteur de grille " + _B1,)
_COLLECTEUR = ("Collecteur d’eau filtrée ",)
_VANNE = ("Vanne 3 voies motorisée ",)
_DRAINS = ("Drain d’épandage ",)
_DRAIN = _n("Drain d’épandage")
_TOUS_BRAS = ("Bras de console ",)

# Sous le collecteur, vu d’en bas : depuis la façade et le bout des bras.
PAR_DESSOUS = (-1.0, -1.4, -0.7)

# L’équerre d’un bout de traverse, vue d’en bas : le bras derrière elle.
SOUS_LA_TRAVERSE = (-1.0, 1.1, -0.75)

BOUT_BRAS = "depuis le bout des bras"
FLANC_BRAS = "depuis le flanc du bras côté façade"


class _Bloc:
    """Les repères du bloc (mm du modèle)."""

    def __init__(self, modele: Modele):
        self.modele = modele
        p = modele.parametres
        self.co = co = n.Console.depuis(p, n.Plenum.depuis(p))
        self.lots = fixations.bacs(modele)
        self.bout = -pignon.PORTEE  # le bout des bras
        self.xt = fixations.axes_des_traverses(co)
        self.dessus_traverse = co.phe + n.BAC_DESSOUS
        self.bras0 = co.bras[0]

    def boite(self, nom: str):
        return pieces(self.modele, (nom,))[0].forme.BoundBox

    def points(self, lot: str, reference: str, sur: str | None = None) -> tuple:
        return tuple(e.point for e in self.lots[lot]
                     if e.reference == reference and (sur is None or e.sur == sur))

    def formes(self, lot: str) -> tuple:
        return tuple(e.forme for e in self.lots[lot] if e.forme is not None)

    def flanc_avant(self, y: float) -> float:
        """Le flanc, tourné vers l’arrière, du dernier bras avant y."""
        return max(b1 for _, b1 in self.co.bras if b1 <= y)


def _cotes_bacs(modele: Modele) -> dict[str, object]:
    """Les cotes que les consignes et les fiches des produits citent, lues sur
    les pièces du modèle."""
    b = _Bloc(modele)
    co = b.co
    traverses = pieces(modele, ("Traverse de berceau ",))
    bacs = pieces(modele, ("Bac à fientes ",))
    grille = pieces(modele, _GRILLE_B1)[0]
    chaussettes = [p.forme.BoundBox for p in pieces(modele, ("Chaussette filtrante ",))]
    capot = pieces(modele, _CAPOT_B1)[0].forme.BoundBox
    bg, bch = grille.forme.BoundBox, chaussettes[0]
    longueur, largeur, hauteur = n.BAC_FIENTES
    pente = math.cos(math.radians(n.PENTE_GRILLE))
    bord_fente = n.CAPOT_JEU[1] + n.CAPOT
    (x0, x1), (y0, y1), (z0, z1) = co.x_collecteur, co.y_collecteur, co.z_collecteur
    xv, yv = co.vanne
    bords = [f"{round(c.Center.y - co.grille(k)[2])} mm (bande {k + 1})" for k, c in enumerate(chaussettes)]
    embout, tube, reduction, manchon, drain, bout = n.RACCORDS_DRAIN
    return {
        "bandes": len(pieces(modele, ("Grille filtrante ",))),
        # Le berceau
        "bras": len(co.bras),
        "traverses": len(traverses),
        "traverse_long": traverses[0].longueur_mm,
        "intervalle": round(co.bras[1][0] - co.bras[0][1]),
        "equerres": 2 * len(traverses),
        "equerre_ep": n.BERCEAU_EQUERRE[2],
        "traverse_vis": n.BERCEAU_BOULON_TRAVERSE,
        "equerre_vis": n.BERCEAU_EQUERRE[2] + n.BERCEAU_BOULON_TRAVERSE,
        "equerre_haut": round(b.points("boulons des bras", "INOX-TH-M8x80")[0][2] - b.dessus_traverse
                              + n.TRAVERSE + n.BERCEAU_EQUERRE[2]),
        "traverse_1": round(b.xt[0] - b.bout),
        "traverse_2": round(b.xt[1] - b.bout),
        "boulon_bras": n.BERCEAU_BOULON_BRAS,
        "traverse_bras": n.BAC_DESSOUS - pignon.MARGE,
        # Les glissières
        "glissieres": len(pieces(modele, ("Glissière de bac à fientes ",))),
        "glissiere_long": pieces(modele, (_GLISSIERE,))[0].longueur_mm,
        "glissiere_bout": round(b.xt[0] - co.x_bacs[0]),
        "glissiere_vis": n.GLISSIERE_VIS,
        "glissieres_autres": " ; ".join(
            f"bande {k}, " + " et ".join(f"{mm(y0 - n.GLISSIERE[2] - b.flanc_avant(y0))} mm" for y0, _ in bande)
            for k, bande in enumerate(co.bacs[1:], 2)),
        "retrait": n.TRAVERSE_RETRAIT,
        # Les bacs et leur capot
        "bacs": len(bacs),
        "bacs_par_bande": _en_lettres([len(bande) for bande in co.bacs]),
        "deflecteurs": sum(len(co.deflecteurs(k)) for k in range(len(co.bacs))),
        "deflecteur_long": pieces(modele, _DEFLECTEURS_B1)[0].longueur_mm,
        "deflecteur_pied": n.DEFLECTEUR_PIED,
        "deflecteur_types": _types_de_deflecteurs(co),
        "deflecteur_places": _places_des_deflecteurs(co),
        "bac_long": longueur,
        "bac_largeur": largeur,
        "bac_haut": hauteur,
        "bac_bout": round(co.x_bacs[0] - b.bout),
        "bac_plateau": round(b.boite("Plateau de console").ZMin - co.z_bacs[1]),
        "capot_jeu": n.CAPOT_JEU[0],
        "fente": n.FENTE[1] - n.FENTE[0],
        "fente_long": round(capot.YLength - 2 * bord_fente),
        "fente_recul": round(capot.XMax - bg.XMin - n.FENTE[1]),
        "capot_long": round(capot.YLength),
        "capot_largeur": round(capot.XLength),
        "capot_jupe": n.CAPOT_JUPE,
        "capot_patte": n.CAPOT_PATTE[0],
        "capot_patte_1": round(capot.XMax - b.xt[1]),
        "capot_patte_2": round(capot.XMax - b.xt[0]),
        "capot_patte_haut": _virgule(capot.ZMin - b.dessus_traverse),
        "capot_patte_pied": n.CAPOT_PATTE[1],
        "capot_patte_vis": n.CAPOT_PATTE_VIS,
        # Le collecteur, la vanne et les drains
        "collecteur_long": round(y1 - y0),
        "collecteur_largeur": round(x1 - x0),
        "collecteur_haut": round(z1 - z0),
        "collecteur_recul": n.COLLECTEUR_RECUL,
        "collecteur_mur": mm(-x1),
        "collecteur_patte_large": n.COLLECTEUR_PATTE[0],
        "collecteur_patte": round(y0 - co.bras_du_collecteur[0] + n.COLLECTEUR_PATTE[1]),
        "collecteur_vis": round(y0 - co.bras_du_collecteur[0]),
        "sortie_bout": round(yv - y0),
        "sortie_bord": round(xv - x0),
        "vanne_bras": round(yv - b.flanc_avant(yv)),
        "drains": len(pieces(modele, _DRAINS)),
        "drain": n.DRAIN_DIAMETRE,
        "drain_long": _virgule(pieces(modele, _DRAINS)[0].longueur_mm / 1000),
        "troncon": n.TRONCON[1],
        "emboitement": n.EMBOUT[2],
        "excentrement": n.REDUCTION[4],
        "manchon_prise": n.MANCHON[2],
        # La chaussette et la grille
        "grille_long": grille.longueur_mm,
        "grille_largeur": section_largeur(grille.section),
        "virole": n.CHAUSSETTE[0] - 2,
        "virole_bout": round((bg.XMax - bch.Center.x) / pente),
        "chaussette": n.CHAUSSETTE[0],
        "chaussette_long": n.CHAUSSETTE[1],
        "chaussettes_bords": " et ".join(bords),
        "chaussette_jeu": round(bch.ZMin - z0 - n.COLLECTEUR_PAROI),
        "grille_patte": n.GRILLE_PATTE[1],
        "grille_patte_haut": round(co.dessous_grille(co.grille(0)[1]) - z1 + 2 * n.GRILLE_PATTE_VIS[1]),
        "grille_vis": n.GRILLE_PATTE_VIS[1],
        "grille_auge": round(co.grille(0)[2] - y0),
        "grille_trou": round(co.grille(0)[2] + n.GRILLE_PATTE[1] - y0),
        "grille_pente": _virgule(n.PENTE_GRILLE),
        "grille_descente": round(100 * math.tan(math.radians(n.PENTE_GRILLE))),
        "grille_chassis": n.EVACUATION_DESSOUS + n.GRILLE_JEU,
        "grille_jeu": n.GRILLE_JEU,
        "collecteur_jeu": n.COLLECTEUR_JEU,
    }


def _en_lettres(comptes) -> str:
    """Le nombre de bacs, en tête de phrase : « Trois bacs par bande »."""
    mots = {1: "Un bac", 2: "Deux bacs", 3: "Trois bacs", 4: "Quatre bacs"}
    if len(set(comptes)) == 1:
        return f"{mots.get(comptes[0], f'{comptes[0]} bacs')} par bande"
    return ", ".join(f"{c} bac{'s' if c > 1 else ''} pour la bande {k}" for k, c in enumerate(comptes, 1))


def _types_de_deflecteurs(co) -> str:
    """Ce que le plieur doit faire, une phrase par modèle de déflecteur."""
    comptes: dict[tuple, int] = {}
    for k in range(len(co.bacs)):
        for place in co.deflecteurs(k):
            haut = n.forme_deflecteur(co, place).BoundBox.ZLength - (co.x_racleur - co.x_grille[0]) * math.tan(
                math.radians(n.PENTE_GRILLE)) - n.DEFLECTEUR
            cle = (place[2], round(n._pan(place)), round(haut))
            comptes[cle] = comptes.get(cle, 0) + 1
    dits = []
    for (sens, largeur, haut), combien in sorted(comptes.items(), key=lambda c: (c[0][0] != 0, c[0])):
        if sens:
            dits.append(f"{combien} à un seul pan de {largeur} mm de large qui monte de {haut} mm, un pied en bas, "
                        + ("le pied à droite" if sens > 0 else "le pied à gauche") + " vu du bout des bras")
        else:
            dits.append(f"{combien} en toit, deux pans de {largeur} mm de large qui montent de {haut} mm, un pied en "
                        "bas de chacun")
    return " ; ".join(dits)


def _places_des_deflecteurs(co) -> str:
    return " ; ".join(
        f"bande {k + 1}, à " + ", ".join(mm(n.forme_deflecteur(co, p).BoundBox.YMin - co.racleurs[k][0])
                                        for p in co.deflecteurs(k)) + " mm"
        for k in range(1, len(co.bacs)))


def _virgule(valeur: float) -> str:
    return _nombre(valeur).replace(".", ",")


# --- Le berceau ---------------------------------------------------------------------


def _d_couper_traverses(modele):
    b = _Bloc(modele).boite(_TRAVERSE)
    return Detail(cotes=(
        Cote("Traverse", "longueur", (b.XMin, b.YMin, b.ZMin), (b.XMin, b.YMax, b.ZMin), SOUS, 40),
        Cote("Traverse", "côté du tube", (b.XMin, b.YMin, b.ZMin), (b.XMin, b.YMin, b.ZMax), AVANT, 30)))


def _d_percer_traverses(modele):
    b = _Bloc(modele)
    t = b.boite(_TRAVERSE)
    trous = [avec(p, 2, t.ZMax) for p in b.points("équerres des traverses", "INOX-TH-M8x50", _TRAVERSE)]
    objet = "Trous de la traverse"
    return Detail(trous=(Trou(objet, _TRAVERSE, n.BERCEAU_PERCAGE, tuple(trous), SOUS, (
        depuis(objet, "chacun, depuis le bout de la traverse", trous[0], 1, t.YMin, DROITE, 130, True),
        depuis(objet, "chacun, depuis le bord de la traverse", trous[0], 0, t.XMin, AVANT, 66, True)),
        (entraxe(objet, "d’un trou à l’autre", trous[0], trous[1], 1, DROITE, 40),),
        "de part en part, les deux parois du tube"),),
        loupe=Loupe((t.Center.x, t.YMin + 18, t.ZMax), 150))


def _autour_de_l_equerre(b, long=190):
    """Le bout façade de la traverse 1, son équerre et le bras où elle se fixe, coupés
    court : (équerre, bras, traverse)."""
    equerres = [e for e in b.lots["équerres des traverses"]
                if e.reference == fixations.EQUERRE and e.sur == _TRAVERSE]
    equerre = min(equerres, key=lambda e: e.point[1]).forme
    c, x = equerre.BoundBox, b.xt[0]
    boite = Part.makeBox(long, long + 80, 400, V(x - long / 2, c.YMin - 62, c.Center.z - 200))
    bras, traverse = (pieces(b.modele, (nom,))[0].forme.common(boite) for nom in (_BRAS[0], _TRAVERSE))
    return equerre, bras, traverse


def _d_place_equerres(modele):
    b = _Bloc(modele)
    equerre, bras, traverse = _autour_de_l_equerre(b)
    e, w, tr = equerre.BoundBox, bras.BoundBox, traverse.BoundBox
    ep = n.BERCEAU_EQUERRE[2]
    x = e.XMin
    return Detail(formes=(equerre,), decor=(bras, traverse), cotes=(
        Cote("Aile à plat", "ce qui touche le dessous de la traverse", (x, e.YMin + ep, e.ZMin), (x, e.YMax, e.ZMin),
             SOUS, 50),
        Cote("Aile debout", "ce qui touche le flanc du bras", (x, e.YMin, e.ZMin), (x, e.YMin, e.ZMax), GAUCHE, 60),
        Cote("Traverse", "largeur du tube", (tr.XMin, tr.YMax, tr.ZMin), (tr.XMax, tr.YMax, tr.ZMin),
             SOUS, 40),
        Cote("Bras", "largeur du tube", (w.XMin, w.YMin, w.ZMin), (w.XMin, w.YMax, w.ZMin), SOUS, 40)))


def _equerre_seule(b):
    """Celle du bout arrière de la traverse 1 : son aile à plat vient vers nous."""
    equerres = [e for e in b.lots["équerres des traverses"]
                if e.reference == fixations.EQUERRE and e.sur == _TRAVERSE]
    return max(equerres, key=lambda e: e.point[1])


def _d_percer_equerres(modele):
    b = _Bloc(modele)
    forme = _equerre_seule(b).forme
    e = forme.BoundBox
    ep = n.BERCEAU_EQUERRE[2]
    a_plat = (b.xt[0], e.YMax - ep - n.BERCEAU_BOULON_TRAVERSE, e.ZMin + ep)
    debout = (b.xt[0], e.YMax - ep, b.points("boulons des bras", "INOX-TH-M8x80")[0][2])
    o1, o2 = "Trou de l’aile à plat", "Trou de l’aile debout"
    return Detail(formes=(forme,), trous=(
        Trou(o1, "Équerre", n.BERCEAU_PERCAGE, (a_plat,), SOUS, (
            depuis(o1, "depuis le dos de l’aile debout", a_plat, 1, e.YMax, DROITE, 130),
            depuis(o1, "depuis le bord de l’équerre", a_plat, 0, e.XMin, AVANT, 120))),
        Trou(o2, "Équerre", n.BERCEAU_PERCAGE, (debout,), DERRIERE, (
            depuis(o2, "depuis le dessous de l’aile à plat", debout, 2, e.ZMin, GAUCHE, 130),
            depuis(o2, "depuis le bord de l’équerre", debout, 0, e.XMax, SUR, 60)))))


def _bras_perces(b):
    """La forme du premier bras, et ses deux trous sur son flanc côté façade."""
    bras = pieces(b.modele, (_BRAS[0],))[0].forme
    y = bras.BoundBox.YMin
    z = b.points("boulons des bras", "INOX-TH-M8x80")[0][2]
    return bras, tuple((x, y, z) for x in b.xt)


def _d_tracer_bras(modele):
    b = _Bloc(modele)
    bras, (p1, p2) = _bras_perces(b)
    e = bras.BoundBox
    return Detail(formes=(bras,), cotes=(
        depuis("Trait", f"le premier, {BOUT_BRAS}", avec(p1, 2, e.ZMax), 0, e.XMin, SUR, 34),
        depuis("Trait", f"le second, {BOUT_BRAS}", avec(p2, 2, e.ZMax), 0, e.XMin, SUR, 76),
        depuis("Croix", "sur chaque trait, depuis le dessous du bras", p1, 2, e.ZMin, GAUCHE, 70, True)),
        axes=tuple(((x, e.YMin, e.ZMin), (x, e.YMin, e.ZMax)) for x in b.xt)
        + (((p1[0] - 15, p1[1], p1[2]), (p1[0] + 15, p1[1], p1[2])),
           ((p2[0] - 15, p2[1], p2[2]), (p2[0] + 15, p2[1], p2[2]))),
        loupe=Loupe((p1[0], p1[1], (e.ZMin + e.ZMax) / 2), 190))


def _d_percer_bras(modele):
    b = _Bloc(modele)
    bras, (p1, p2) = _bras_perces(b)
    e = bras.BoundBox
    objet = "Trous d’un bras"
    return Detail(formes=(bras,), trous=(Trou(objet, _BRAS[0], n.BERCEAU_PERCAGE, (p1, p2), DERRIERE, (
        depuis(objet, f"le premier, {BOUT_BRAS}", p1, 0, e.XMin, SOUS, 60),
        depuis(objet, "leur ligne, depuis le dessous du bras", p1, 2, e.ZMin, GAUCHE, 70, True)),
        (entraxe(objet, "d’un trou à l’autre", p1, p2, 0, SOUS, 60),),
        "de part en part, les deux flancs du tube"),),
        loupe=Loupe((p1[0], p1[1], (e.ZMin + e.ZMax) / 2), 190))


def _d_equerres(modele):
    b = _Bloc(modele)
    t = b.boite(_TRAVERSE)
    ep = n.BERCEAU_EQUERRE[2]
    y, z = t.YMin + n.BERCEAU_BOULON_TRAVERSE, t.ZMax
    return Detail(cotes=(
        Cote("Traverse et ses équerres", "d’un dos d’équerre à l’autre", (t.XMin, t.YMin - ep, t.ZMin - ep),
             (t.XMin, t.YMax + ep, t.ZMin - ep), SOUS, 70),
        Cote("Boulon", "son axe, depuis le bout de la traverse", (t.XMin, t.YMin, z), (t.XMin, y, z), SUR, 44, True)),
        lots=("équerres des traverses",),
        loupe=Loupe((t.XMin + 15, t.YMin + 20, t.ZMin + 12), 300, SOUS_LA_TRAVERSE,
                    "Le bout côté façade, vu d’en bas"))


def _d_traverses(modele):
    b = _Bloc(modele)
    t1, t2 = (b.boite(nom) for nom in _TRAVERSES)
    z = t1.ZMax
    flanc = b.bras0[1]
    dessous = b.co.dessus_bras - pignon.BRAS[1]
    zb = dessous + n.BERCEAU_BOULON_BRAS
    return Detail(cotes=(
        Cote("Première traverse", f"son axe, {BOUT_BRAS}", (b.bout, b.bras0[0], z), (b.xt[0], b.bras0[0], z), AVANT, 36),
        Cote("Traverses", "d’axe en axe", (b.xt[0], b.bras0[0], z), (b.xt[1], b.bras0[0], z), AVANT, 36),
        Cote("Traverse", "du dessous du bras au dessus de la traverse", (t1.XMin, flanc + 60, dessous),
             (t1.XMin, flanc + 60, z), DERRIERE, 40, True),
        Cote("Boulon", "du dessous du bras à son axe", (t1.XMin, b.bras0[0], dessous), (t1.XMin, b.bras0[0], zb),
             AVANT, 70, True)),
        lots=("boulons des bras",), lots_poses=("équerres des traverses",),
        loupe=Loupe((t1.XMin + 15, flanc + 12, b.co.phe + 34), 330, SOUS_LA_TRAVERSE,
                    "Le bout façade, vu d’en bas : bras, équerre, traverse"))


# --- Les glissières ------------------------------------------------------------------


def _d_couper_glissieres(modele):
    g = _Bloc(modele).boite(_GLISSIERE)
    return Detail(cotes=(
        Cote("Glissière", "longueur", (g.XMin, g.YMin, g.ZMin), (g.XMax, g.YMin, g.ZMin), SOUS, 40),
        Cote("Glissière", "aile", (g.XMax, g.YMin, g.ZMin), (g.XMax, g.YMin, g.ZMax), DROITE, 34)))


def _trous_glissiere(b, objet, diametre, profondeur):
    g = b.boite(_GLISSIERE)
    trous = b.points("vis des glissières", "VIS-AUTOFOREUSE-4.8x19", _GLISSIERE)
    return (Trou(objet, _GLISSIERE, diametre, trous, SOUS, (
        depuis(objet, "chacun, depuis le bout de la glissière", trous[0], 0, g.XMin, DERRIERE, 60),
        depuis(objet, "leur ligne, depuis le dos de l’aile debout", trous[0], 1, g.YMin, GAUCHE, 60)),
        (entraxe(objet, "d’un trou à l’autre", trous[0], trous[1], 0, DERRIERE, 60),), profondeur),)


def _d_percer_glissieres(modele):
    return Detail(trous=_trous_glissiere(_Bloc(modele), "Trous de l’aile à plat", n.GLISSIERE_PERCAGE[0],
                                         "de part en part"))


def _d_fraiser_glissieres(modele):
    return Detail(trous=_trous_glissiere(_Bloc(modele), "Fraisures de l’aile à plat", n.GLISSIERE_PERCAGE[1],
                                         "jusqu’à ce que la tête de la vis affleure"))


def _places_glissieres(b, z, recul=34):
    """Pour chaque bac de la bande 1 : sa première glissière depuis le flanc du
    bras, la seconde depuis la première."""
    ep = n.GLISSIERE[2]
    x = b.co.x_bacs[0]
    cotes = []
    for j, (y0, y1) in enumerate(b.co.bacs[0], 1):
        cotes += [
            Cote(f"Bac {j}", f"dos de sa première glissière, {FLANC_BRAS}", (x, b.flanc_avant(y0), z), (x, y0 - ep, z),
                 GAUCHE, recul + 46 * (j - 1)),
            Cote(f"Bac {j}", "du dos d’une glissière au dos de l’autre", (b.co.x_bacs[1], y0 - ep, z),
                 (b.co.x_bacs[1], y1 + ep, z), DROITE, 40)]
    return tuple(cotes)


def _d_tracer_glissieres(modele):
    b = _Bloc(modele)
    ep, z = n.GLISSIERE[2], b.dessus_traverse
    traits = [y for y0, y1 in b.co.bacs[0] for y in (y0 - ep, y1 + ep)]
    return Detail(cotes=_places_glissieres(b, z),
                  axes=tuple(((b.xt[0] - 45, y, z), (b.xt[1] + 45, y, z)) for y in traits))


def _d_visser_glissieres(modele):
    b = _Bloc(modele)
    z = b.co.z_bacs[0]
    y0, y1 = b.co.bacs[0][0]
    xa, xt = b.co.x_bacs[0], b.boite(_TRAVERSE)
    return Detail(cotes=(
        *(c for c in _places_glissieres(b, z) if FLANC_BRAS in c.quoi),
        Cote("Glissières d’un bac", "entre leurs ailes debout, à chaque bout", (b.co.x_bacs[1], y0, z),
             (b.co.x_bacs[1], y1, z), DROITE, 40),
        Cote("Glissière", "ce que son bout dépasse de la traverse", (xa, y0 + 45, z), (xt.XMin, y0 + 45, z), AVANT, 0, True),
        Cote("Vis", "son axe, depuis le bout de la glissière", (xa, y0 - 3, z), (b.xt[0], y0 - 3, z), AVANT, 24, True)),
        lots=("vis des glissières",),
        loupe=Loupe((b.xt[0] + 15, y0 + 14, z), 220, titre="Gros plan du bout côté bout des bras"))


# --- Les bacs et leur capot --------------------------------------------------------------


def _d_poser_bacs(modele):
    b = _Bloc(modele)
    x0, x1 = b.co.x_bacs
    z = b.co.z_bacs[1]
    y0, y1 = b.co.bacs[0][0]
    haut = b.bras0[0]
    return Detail(cotes=(
        Cote("Bac", f"son bout, {BOUT_BRAS}", (b.bout, haut, z), (x0, haut, z), AVANT, 40),
        Cote("Bac", "longueur, celle des glissières", (x0, haut, z), (x1, haut, z), AVANT, 40),
        Cote("Bac", "largeur", (x1, y0, z), (x1, y1, z), DROITE, 60)))


def _d_glissement(modele):
    b = _Bloc(modele)
    plateau = b.boite("Plateau de console")
    y = b.co.bacs[0][0][0]
    x = plateau.XMin + 60
    sorti = [p.forme.translated(V(-n.BAC_FIENTES[0] / 2, 0, 0)) for p in pieces(modele, _BACS_B1)[:1]]
    return Detail(cotes=(
        Cote("Bac", "du bord du bac au dessous du plateau", (x, y, b.co.z_bacs[1]), (x, y, plateau.ZMin), GAUCHE, 110),),
        formes=tuple(sorti))


def _capot(b):
    return pieces(b.modele, _CAPOT_B1)[0].forme.BoundBox


def _d_presenter_capot(modele):
    b = _Bloc(modele)
    c, z = _capot(b), _capot(b).ZMax
    y0 = b.co.bacs[0][0][0]
    xf = b.co.grille(0)[0] + n.FENTE[1]
    return Detail(cotes=(
        Cote("Capot", f"sa jupe, {FLANC_BRAS}", (c.XMax, b.flanc_avant(y0), z), (c.XMax, c.YMin, z), DROITE, 40),
        Cote("Fente", "largeur", (xf - n.FENTE[1] + n.FENTE[0], c.YMax, z), (xf, c.YMax, z), DERRIERE, 34),
        Cote("Capot", "ce qu’il dépasse du bout des bacs", (c.XMin, c.YMin, z), (b.co.x_bacs[0], c.YMin, z),
             AVANT, 28, True),
        Cote("Capot", "du flanc des bacs au dehors de sa jupe", (c.XMin, c.YMin, z), (c.XMin, y0, z), GAUCHE, 50, True)),
        loupe=Loupe((c.XMin + 25, c.YMin + 14, z), 180, titre="Gros plan du coin côté bout des bras"))


def _d_visser_capot(modele):
    b = _Bloc(modele)
    c = _capot(b)
    vis = [p for p in b.points("vis du capot", fixations.VIS_CAPOT, pieces(modele, _CAPOT_B1)[0].nom)
           if p[1] < c.YMin]
    v1 = min(vis)
    y0 = b.co.bacs[0][0][0]
    return Detail(cotes=(
        Cote("Pattes", "d’axe en axe, au droit des traverses", (b.xt[0], c.YMin - n.CAPOT_PATTE[1], v1[2]),
             (b.xt[1], c.YMin - n.CAPOT_PATTE[1], v1[2]), AVANT, 60),
        Cote("Vis", "son axe, depuis la jupe", (b.xt[0], c.YMin, v1[2]), v1, SOUS, 10, True),
        Cote("Capot", "jeu au-dessus du bord des bacs", (b.xt[0], y0 + 22, b.co.z_bacs[1]),
             (b.xt[0], y0 + 22, b.co.z_bacs[1] + n.CAPOT_JEU[0]), DERRIERE, 0, True)),
        lots=("pattes du capot", "vis du capot"),
        loupe=Loupe((c.XMin, c.YMin + 20, b.co.phe + 86), 360, PIGNON, "Gros plan, vu du bout des bras"))


# --- Le collecteur ------------------------------------------------------------------------


def _d_poser_collecteur(modele):
    b = _Bloc(modele)
    (x0, x1), (y0, y1) = b.co.x_collecteur, b.co.y_collecteur
    z = b.co.dessus_bras
    by = b.co.bacs[0][0][0] + 30
    zc = b.co.z_bacs[1]
    return Detail(cotes=(
        Cote("Auge", "longueur", (x1, y0, z), (x1, y1, z), DROITE, 130),
        Cote("Auge", f"son bout, {FLANC_BRAS}", (x0, b.bras0[1], z), (x0, y0, z), GAUCHE, 60),
        Cote("Auge", "du mur du pignon technique à son bord", (0.0, b.bras0[0], z), (x1, b.bras0[0], z), AVANT, 30),
        Cote("Auge", "du bout des bacs à son bord", (b.co.x_bacs[1], by, zc), (x0, by, zc), AVANT, 0, True)),
        loupe=Loupe((x0 - 10, by, zc), 150, titre="Gros plan du bord côté bacs"))


def _d_visser_collecteur(modele):
    b = _Bloc(modele)
    y0 = b.co.y_collecteur[0]
    vis = min(b.points("vis du collecteur", fixations.VIS_COLLECTEUR), key=lambda p: p[1])
    xp = vis[0] + n.COLLECTEUR_PATTE[0] / 2
    return Detail(cotes=(
        Cote("Vis", "son axe, depuis le flanc du bras", (xp, b.bras0[1], vis[2]), (xp, vis[1], vis[2]), DROITE, 50, True),
        Cote("Vis", "son axe, depuis le bout de l’auge", (vis[0] - 20, y0, vis[2]), (vis[0] - 20, vis[1], vis[2]),
             GAUCHE, 60, True)),
        lots=("vis du collecteur",),
        loupe=Loupe((vis[0], (b.bras0[0] + y0) / 2 - 5, vis[2]), 470, titre="Gros plan de la patte côté façade"))


# --- La vanne, ses raccords et les drains ------------------------------------------------------


def _d_vanne(modele):
    b = _Bloc(modele)
    xv, yv = b.co.vanne
    (x0, _), (y0, _) = b.co.x_collecteur, b.co.y_collecteur
    z = b.boite("Vanne 3 voies motorisée 1").ZMin
    return Detail(vignette=PAR_DESSOUS, cotes=(
        Cote("Vanne", f"son axe, {FLANC_BRAS}", (x0, b.flanc_avant(yv), z), (x0, yv, z), GAUCHE, 60),
        Cote("Vanne", "son axe, depuis le bord de l’auge côté bacs", (x0, yv, z), (xv, yv, z), SOUS, 18, True)),
        loupe=Loupe((xv + 15, yv, b.co.dessus_bras - 25), 330, FACADE, "Gros plan, vu de la façade"))


def _d_essai_vanne(modele):
    return Detail(vignette=PAR_DESSOUS)


def _train(b):
    """Les points de la ligne de raccords, du côté de la façade (Parc A)."""
    xv, yv = b.co.vanne
    return lambda recul, z: (xv - 60, yv - recul, z)


def _d_couper_troncons(modele):
    b = _Bloc(modele)
    tube = b.formes("tronçons")[0]
    t = tube.BoundBox
    return Detail(vignette=PAR_DESSOUS, formes=(tube,), cotes=(
        Cote("Tronçon", "longueur", (t.XMin, t.YMin, t.ZMin), (t.XMin, t.YMax, t.ZMin), SOUS, 40),
        Cote("Tronçon", "diamètre du tube", (t.XMin, t.YMin, t.ZMin), (t.XMin, t.YMin, t.ZMax), AVANT, 40)))


def _d_embouts(modele):
    b = _Bloc(modele)
    p, z = _train(b), b.co.z_vanne
    return Detail(vignette=PAR_DESSOUS, cotes=(
        Cote("Embout", "ce qui reste dehors, une fois vissé", p(n.VANNE_3V[1] / 2, z), p(n.RACCORDS_DRAIN[0], z),
             SOUS, 80),), lots=("embouts",))


def _d_troncons(modele):
    b = _Bloc(modele)
    p, z = _train(b), b.co.z_vanne
    embout, tube = n.RACCORDS_DRAIN[:2]
    return Detail(vignette=PAR_DESSOUS, cotes=(
        Cote("Tronçon", "de la vanne à son bout", p(n.VANNE_3V[1] / 2, z), p(tube + n.TRONCON[1], z), SOUS, 80),
        Cote("Tronçon", "ce qui entre dans l’embout", p(tube, z), p(embout, z), SOUS, 70, True)),
        lots=("tronçons",), lots_poses=("embouts",),
        loupe=Loupe(p(embout + 20, z), 220))


def _d_reductions(modele):
    b = _Bloc(modele)
    p, z, zd = _train(b), b.co.z_vanne, b.co.z_drain
    _, tube, reduction = n.RACCORDS_DRAIN[:3]
    fin = reduction + n.REDUCTION[1]
    return Detail(vignette=PAR_DESSOUS, cotes=(
        Cote("Réduction", "de la vanne à son bout", p(n.VANNE_3V[1] / 2, zd), p(fin, zd), SOUS, 90),
        Cote("Réduction", "du tube, ce qui y entre", p(reduction, z), p(tube + n.TRONCON[1], z), SUR, 80, True),
        Cote("Réduction", "son gros bout, plus bas que le tube", p(fin, z), p(fin, zd), AVANT, 60, True)),
        lots=("réductions",), lots_poses=("embouts", "tronçons"),
        loupe=Loupe(p(reduction + 40, zd + 6), 240),
        axes=((p(tube, z), p(fin + 40, z)), (p(reduction + 30, zd), p(fin + 40, zd))))


def _d_manchons(modele):
    b = _Bloc(modele)
    p, zd = _train(b), b.co.z_drain
    reduction, manchon, bout = n.RACCORDS_DRAIN[2], n.RACCORDS_DRAIN[3], n.RACCORDS_DRAIN[5]
    fin = reduction + n.REDUCTION[1]
    return Detail(vignette=PAR_DESSOUS, cotes=(
        Cote("Manchon", "de la vanne à son bout", p(n.VANNE_3V[1] / 2, zd), p(bout, zd), SOUS, 90),
        Cote("Manchon", "de la réduction, ce qui y entre", p(manchon, zd), p(fin, zd), SOUS, 30, True)),
        lots=("manchons",), lots_poses=("embouts", "tronçons", "réductions"),
        loupe=Loupe(p((manchon + bout) / 2, zd), 240))


def _d_drains(modele):
    b = _Bloc(modele)
    p, zd = _train(b), b.co.z_drain
    drain, bout = n.RACCORDS_DRAIN[-2:]
    return Detail(vignette=PAR_DESSOUS, cotes=(
        Cote("Drain", "ce qui entre dans le manchon", p(drain, zd), p(bout, zd), SUR, 25, True),
        Cote("Drain", "de la vanne à son départ", p(n.VANNE_3V[1] / 2, zd), p(drain, zd), SOUS, 130)),
        lots_poses=("embouts", "tronçons", "réductions", "manchons"),
        loupe=Loupe(p(bout, zd - 10), 280))


def _d_pente_drains(modele):
    return Detail(vignette=PAR_DESSOUS, lots_poses=("embouts", "tronçons", "réductions", "manchons"))


# --- La chaussette et la grille --------------------------------------------------------------


def _d_couper_chaussette(modele):
    c = pieces(modele, _CHAUSSETTE_B1)[0].forme.BoundBox
    return Detail(cotes=(
        Cote("Chaussette", "hauteur, ourlet replié", (c.XMax, c.YMin, c.ZMin), (c.XMax, c.YMin, c.ZMax), DROITE, 40),
        Cote("Chaussette", "diamètre", (c.XMin, c.YMin, c.ZMin), (c.XMax, c.YMin, c.ZMin), SOUS, 40)))


def _d_collier(modele):
    b = _Bloc(modele)
    co = b.co
    c = pieces(modele, _CHAUSSETTE_B1)[0].forme.BoundBox
    x1, y0 = co.grille(0)[1], co.grille(0)[2]
    xs, ys = c.Center.x, c.Center.y
    collier = b.lots["colliers"][0].forme.BoundBox
    return Detail(cotes=(
        Cote("Virole", "son axe, depuis le bord de la grille côté façade", (x1, y0, c.ZMax), (x1, ys, c.ZMax), DROITE, 40),
        Cote("Virole", "son axe, depuis le bout haut, mesuré sur la tôle", (x1, ys, co.dessous_grille(x1)),
             (xs, ys, co.dessous_grille(xs)), AVANT, 110),
        Cote("Collier", "du haut de la chaussette au bas du collier", (c.XMax, ys, c.ZMax), (c.XMax, ys, collier.ZMin),
             DROITE, 70, True)),
        lots=("colliers",),
        loupe=Loupe((xs, ys, c.ZMax - 12), 260, FACADE, "Gros plan, la grille à l’endroit, vu de la façade"))


def _deflecteurs_b1(modele):
    return [p.forme.BoundBox for p in pieces(modele, _DEFLECTEURS_B1)]


def _d_percer_deflecteurs(modele):
    b = _Bloc(modele)
    co = b.co
    y0 = co.grille(0)[2]
    nom = "Déflecteur de grille " + _B1 + "1"
    trous = tuple(b.points("boulons des déflecteurs", fixations.M4, nom))
    trous = tuple(sorted(trous, key=lambda p: (p[1], p[0])))
    x0 = co.x_grille[0]
    z = trous[0][2]
    premier = _deflecteurs_b1(modele)[0]
    bord = min((premier.YMin, premier.YMax), key=lambda y: abs(y - trous[0][1]))
    # Les deux trous se mesurent au réglet, le long de la tôle en pente.
    pente = (trous[1][2] - z) / (trous[1][0] - trous[0][0])
    bout = (x0, trous[0][1], z - pente * (trous[0][0] - x0))
    objet = "Trous des pieds"
    cotes = [Cote(f"Déflecteur {i}", "son bord, depuis le bord de la grille côté façade", (x0, y0, z),
                  (x0, d.YMin, z), GAUCHE, 30 + 44 * (i - 1)) for i, d in enumerate(_deflecteurs_b1(modele), 1)
             if d.YMin - y0 > 1]
    return Detail(cotes=tuple(cotes), trous=(Trou(objet, nom, 4.5, trous, SOUS, (
        Cote(objet, "le premier, le long de la pente, depuis le bout bas de la grille", bout, trous[0], AVANT, 24, True),
        depuis(objet, "leur ligne, depuis le bord du pied", trous[0], 1, bord, DROITE, 110,
               True)),
        (Cote(objet, "du premier au second, le long de la pente", trous[0], trous[1], AVANT, 24, True),),
        "à travers la grille, par les trous du pied", loupe=True),),
        loupe=Loupe((x0 + 60, trous[0][1] + (18 if bord < trous[0][1] else -8), z), 250))


def _d_boulonner_deflecteurs(modele):
    b = _Bloc(modele)
    co = b.co
    d = _deflecteurs_b1(modele)[0]
    bac = co.bacs[0][0]
    x, z = co.x_grille[0], d.ZMin
    return Detail(cotes=(
        Cote("Déflecteur", "du bord du bac au pied du pan", (x, bac[1], z),
             (x, bac[1] - n.DEFLECTEUR_DANS_LE_BAC, z), SOUS, 40, True),
        Cote("Déflecteur", "longueur, à l’horizontale", (d.XMin, d.YMin, d.ZMin), (d.XMax, d.YMin, d.ZMin), AVANT, 40)),
        lots=("boulons des déflecteurs",),
        loupe=Loupe((x, bac[1] + 8, z + 12), 300, PIGNON, "Vu du bout des bras : le toit au-dessus du jour"))


def _d_poser_grille(modele):
    b = _Bloc(modele)
    co = b.co
    g = pieces(modele, _GRILLE_B1)[0].forme.BoundBox
    x0, y = co.x_collecteur[0], g.YMin
    zb, bord = co.dessus_bras, co.z_collecteur[1]
    return Detail(cotes=(
        Cote("Grille", "son bout haut, au-dessus des bras", (g.XMax, y, zb), (g.XMax, y, g.ZMax), DROITE, 60),
        Cote("Grille", "son bout bas, au-dessus des bras", (g.XMin, y, zb), (g.XMin, y, g.ZMin), GAUCHE, 70),
        Cote("Grille", "son bout bas, au-delà du bord de l’auge", (g.XMin, y, g.ZMin), (x0, y, g.ZMin), SOUS, 20, True),
        Cote("Grille", "jeu au-dessus du bord de l’auge", (x0, y, bord), (x0, y, bord + n.COLLECTEUR_JEU), GAUCHE, 60, True)),
        lots=("appuis des grilles",),
        loupe=Loupe((x0 + 6, y, bord - 2), 130, titre="Gros plan du crochet, sur le bord côté bacs"))


def _bord_auge(b):
    """Les boulons de la grille de la bande 1, sur le bord de l’auge côté pignon
    technique."""
    nom = pieces(b.modele, _GRILLE_B1)[0].nom
    return sorted(b.points("boulons des grilles", fixations.BOULON_GRILLE, nom), key=lambda p: p[1])


def _d_percer_bord(modele):
    b = _Bloc(modele)
    trous = tuple(_bord_auge(b))
    y0, bord = b.co.y_collecteur[0], b.co.z_collecteur[1]
    objet = "Trous du bord de l’auge"
    return Detail(trous=(Trou(objet, "Collecteur d’eau filtrée 1", n.GRILLE_PATTE_VIS[0], trous, GAUCHE, (
        depuis(objet, "le premier, depuis le bout de l’auge côté façade", trous[0], 1, y0, SOUS, 60, True),
        depuis(objet, "leur ligne, depuis le dessus du bord", trous[0], 2, bord, DERRIERE, 60, True)),
        (entraxe(objet, "d’un trou à l’autre", trous[0], trous[1], 1, SOUS, 100),),
        "à travers le bord, par le trou de la patte"),),
        lots_poses=("appuis des grilles",),
        loupe=Loupe((trous[0][0], trous[0][1] - 35, bord - 10), 260))


def _d_fixer_grille(modele):
    b = _Bloc(modele)
    places = _bord_auge(b)
    y0, y1 = b.co.grille(0)[2:]
    z = b.co.z_collecteur[1]
    return Detail(cotes=(
        Cote("Grille", "son bord, depuis le bout de l’auge côté façade", (places[0][0], b.co.y_collecteur[0], z),
             (places[0][0], y0, z), SUR, 90, True),
        Cote("Boulon", "son axe, depuis le bord de la grille", (places[0][0], y0, z), avec(places[0], 2, z), SOUS, 70, True),
        entraxe("Boulons", "d’un boulon à l’autre", places[0], places[1], 1, SOUS, 100)),
        lots=("boulons des grilles",), lots_poses=("appuis des grilles",),
        loupe=Loupe((places[0][0], places[0][1] - 35, z), 280))


def _d_pente_grille(modele):
    g = pieces(modele, _GRILLE_B1)[0].forme.BoundBox
    y = g.YMin
    return Detail(cotes=(
        Cote("Grille", "longueur à l’horizontale", (g.XMin, y, g.ZMin), (g.XMax, y, g.ZMin), SOUS, 40),
        Cote("Grille", "ce qu’elle descend sur cette longueur", (g.XMax, y, g.ZMin), (g.XMax, y, g.ZMax), DROITE, 40)))


def _d_essai(modele):
    return Detail(lots_poses=("pattes du capot", "appuis des grilles", "embouts", "tronçons", "réductions", "manchons"))


# --- Le guide ------------------------------------------------------------------------------------

_METRE = "Mètre ruban et crayon"
_BERCEAU, _GLISSIERES, _BACS, _AUGE = "Le berceau", "Les glissières", "Les bacs et leur capot", "Le collecteur"
_EAU, _FILTRE = "La vanne et les drains", "La chaussette et la grille"
_EQUERRES = fois(2, _n("Traverse de berceau"))
_GRILLES = _n("Grille filtrante")
_VUE_LIGNE = dict(contexte=_COLLECTEUR + _TOUS_BRAS, direction=PIGNON)

BACS = Guide(
    bloc=n.GROUPE_BACS,
    fichier="guide-bacs-a-fientes-et-filtre.json",
    prefixe="guide-bacs",
    titre="Bacs à fientes et filtre",
    introduction=(
        "Ce bloc se monte à l’étape « {etape} », juste après la console : les bras sont posés et le plateau "
        "rehaussé ; le plénum, lui, n’est pas encore monté. On monte d’abord ce qui reçoit les fientes "
        "(berceau, glissières, bacs, capot), puis le chemin de l’eau filtrée (collecteur, vanne 3 voies, "
        "drains), enfin la chaussette et la grille. Faire chaque geste pour chacune des {bandes} bandes ; les "
        "images montrent la bande 1, côté façade."
    ),
    sous_etapes=(
        # --- Le berceau
        SousEtape(
            partie=_BERCEAU, operation="couper", pose=False,
            titre="Couper les traverses",
            consignes=(
                "Les bacs à fientes pendent entre les bras de la console, sur {traverses} traverses en tube "
                "carré 30×30. Mesurer l’intervalle entre deux bras ({intervalle} mm) et l’épaisseur d’une "
                "équerre ({equerre_ep} mm).",
                "Couper chaque traverse à la longueur de l’intervalle moins deux épaisseurs d’équerre : "
                "{traverse_long} mm. Limer les arêtes.",
            ),
            pieces=("Traverse de berceau ",),
            outils=("Scie à métaux ou meuleuse, disque à métaux", "Lime", _METRE),
            reglage="Une équerre tenue à chaque bout, la traverse entre à la main entre les deux bras, sans forcer.",
            vue=Vue(montrees=(_TRAVERSE,), direction=PIGNON),
            detail=_d_couper_traverses,
        ),
        SousEtape(
            partie=_BERCEAU, operation="percer", pose=False,
            titre="Percer les bouts des traverses",
            consignes=(
                "À chaque bout, sur la même face, marquer au pointeau le milieu de la largeur, à {traverse_vis} "
                "mm du bout.",
                "Percer à Ø 9 de part en part, les deux parois du tube, bien d’aplomb.",
            ),
            pieces=("Traverse de berceau ",),
            outils=("Perceuse et foret à métaux Ø 9", "Pointeau", "Huile de coupe", _METRE),
            reglage="Une vis M8 entre dans chaque trou et en ressort dessous, sans forcer.",
            vue=Vue(montrees=(_TRAVERSE,), direction=DESSUS),
            detail=_d_percer_traverses,
        ),
        SousEtape(
            partie=_BERCEAU, operation="présenter", pose=False,
            titre="Repérer la place des équerres",
            consignes=(
                "Chaque équerre joint deux pièces : le bout d’une traverse et le flanc d’un bras de la console. "
                "Il y en a une à chaque bout de chaque traverse, {equerres} en tout. L’image montre la première, "
                "côté façade, vue d’en bas ; les autres se placent pareil, en miroir à l’autre bout.",
                "L’aile à plat va sous la traverse : un boulon M8×50 l’y tient, de haut en bas. L’aile debout monte "
                "entre le bout de la traverse et le bras : un boulon M8×80 la tient, à travers le bras.",
                "On peut aussi souder les traverses aux bras, sans équerres ni boulons : c’est acier sur acier. Il "
                "faut alors meuler le zinc sur 3 cm autour de chaque joint, souder dehors avec un masque à fumées "
                "(le zinc brûlé est toxique), puis repeindre le joint à la galvanisation à froid. C’est plus "
                "raide, mais le berceau ne se démonte plus. Les équerres restent la solution prévue ici.",
            ),
            pieces=("Traverse de berceau ",),
            outils=("Aucun",),
            reglage="L’équerre tenue en place touche la traverse par une aile et le bras par l’autre, sans jour.",
            vue=Vue(montrees=(), direction=SOUS_LA_TRAVERSE),
            detail=_d_place_equerres,
        ),
        SousEtape(
            partie=_BERCEAU, operation="percer", pose=False,
            titre="Percer les équerres",
            consignes=(
                "Les {equerres} équerres sont toutes pareilles. Dans l’aile à plat, celle qui ira sous la traverse, "
                "marquer un trou à {equerre_vis} mm du dos de l’aile debout ; dans l’aile debout, celle qui ira contre le bras, un trou à "
                "{equerre_haut} mm du dessous de l’aile à plat ; tous deux au milieu de la largeur.",
                "Percer à Ø 9. Si un trou Ø 9 de l’équerre tombe déjà à cette place, s’en servir.",
            ),
            pieces=("Traverse de berceau ",),
            outils=("Perceuse et foret à métaux Ø 9", "Pointeau", "Étau", _METRE),
            reglage="Posées l’une sur l’autre, les équerres ont leurs trous en face.",
            vue=Vue(montrees=()),
            detail=_d_percer_equerres,
        ),
        SousEtape(
            partie=_BERCEAU, operation="tracer", pose=False,
            titre="Tracer les trous sur les bras",
            consignes=(
                "Sur le flanc de chacun des {bras} bras, tracer deux traits verticaux, à {traverse_1} mm et à "
                "{traverse_2} mm du bout du bras.",
                "Sur chaque trait, marquer une croix à {boulon_bras} mm du dessous du bras. Reporter les mêmes "
                "croix sur l’autre flanc.",
            ),
            pieces=("Traverse de berceau ",),
            outils=(_METRE, "Équerre", "Pointeau"),
            reglage="Une règle posée en travers des bras, contre les traits, les touche tous : ils sont alignés.",
            vue=Vue(montrees=(), direction=FACADE),
            detail=_d_tracer_bras,
        ),
        SousEtape(
            partie=_BERCEAU, operation="percer", pose=False,
            titre="Percer les bras",
            consignes=(
                "Percer à Ø 9 sur chaque croix, d’abord un flanc, puis l’autre : le foret ne dévie pas en "
                "traversant le tube.",
                "Ébavurer, et enlever les copeaux : ils rouillent.",
            ),
            pieces=("Traverse de berceau ",),
            outils=("Perceuse et foret à métaux Ø 9", "Huile de coupe", "Lime"),
            reglage="Une vis M8×80 traverse le bras à la main et en sort d’aplomb.",
            vue=Vue(montrees=(), direction=FACADE),
            detail=_d_percer_bras,
        ),
        SousEtape(
            partie=_BERCEAU, operation="fixer", pose=False,
            titre="Boulonner les équerres sous les traverses",
            consignes=(
                "Poser l’aile percée de l’équerre sous le bout de la traverse, l’aile debout contre le bout du "
                "tube, vers le haut.",
                "Passer la vis M8×50 par le dessus, une rondelle sous sa tête ; dessous, une rondelle et "
                "l’écrou frein. Serrer à la main seulement.",
            ),
            pieces=("Traverse de berceau ",),
            quincaillerie=(
                Quincaillerie("Équerre galvanisée, une par bout de traverse", fixations.EQUERRE, _EQUERRES),
                Quincaillerie("Vis M8×50, une par équerre", "INOX-TH-M8x50", _EQUERRES),
                Quincaillerie("Rondelle M8, deux par vis", "INOX-RONDELLE-M8", fois(2, _EQUERRES)),
                Quincaillerie("Écrou frein M8, un par vis", "INOX-ECROU-FREIN-M8", _EQUERRES),
            ),
            outils=("Deux clés plates de 13",),
            reglage="L’aile debout touche le bout du tube. Les deux équerres d’une traverse montent du même côté.",
            vue=Vue(montrees=(_TRAVERSE,), direction=PIGNON),
            detail=_d_equerres,
        ),
        SousEtape(
            partie=_BERCEAU, operation="fixer",
            titre="Boulonner les traverses entre les bras",
            consignes=(
                "Monter chaque traverse entre deux bras, les équerres contre leurs flancs, leurs trous en face "
                "de ceux des bras.",
                "Passer une vis M8×80 à travers le bras, une rondelle sous la tête ; de l’autre côté, une "
                "rondelle et l’écrou frein. Sur un bras du milieu, la même vis serre les deux équerres qui se "
                "font face.",
                "Serrer tous les boulons, ceux des bras puis ceux des équerres.",
            ),
            pieces=("Traverse de berceau ",),
            quincaillerie=(
                Quincaillerie("Vis M8×80, une par bras et par file de traverses", "INOX-TH-M8x80", boulons_des_bras),
                Quincaillerie("Rondelle M8, deux par vis", "INOX-RONDELLE-M8", fois(2, boulons_des_bras)),
                Quincaillerie("Écrou frein M8, un par vis", "INOX-ECROU-FREIN-M8", boulons_des_bras),
            ),
            outils=("Deux clés plates de 13", "Niveau à bulle"),
            reglage=(
                "Le dessus des traverses est à {traverse_bras} mm au-dessus du dessous des bras. Le niveau posé "
                "en travers des deux traverses, puis sur chacune, a sa bulle au milieu."
            ),
            vue=Vue(montrees=_TRAVERSES, contexte=_BRAS, direction=DESSUS),
            detail=_d_traverses,
        ),
        # --- Les glissières
        SousEtape(
            partie=_GLISSIERES, operation="couper", pose=False,
            titre="Couper les glissières",
            consignes=(
                "Chaque bac glisse sur deux cornières d’aluminium 30×30×3. En couper {glissieres}, de "
                "{glissiere_long} mm, la longueur d’un bac.",
                "Limer les bouts : une bavure rayerait les bacs.",
            ),
            pieces=("Glissière de bac à fientes ",),
            outils=("Scie à métaux", "Lime", _METRE),
            reglage="Toutes les glissières côte à côte sont de la même longueur, à 1 mm près.",
            vue=Vue(montrees=(_GLISSIERE,), direction=FACADE),
            detail=_d_couper_glissieres,
        ),
        SousEtape(
            partie=_GLISSIERES, operation="percer", pose=False,
            titre="Percer les glissières",
            consignes=(
                "Dans une aile, marquer deux trous : à {glissiere_bout} mm de chaque bout et à {glissiere_vis} "
                "mm du dos de l’autre aile. Ils tombent sur l’axe des traverses.",
                "Percer à Ø 5 de part en part.",
            ),
            pieces=("Glissière de bac à fientes ",),
            outils=("Perceuse et foret à métaux Ø 5", "Pointeau", _METRE),
            reglage="Posée sur les deux traverses, la glissière a ses trous au milieu de chacune.",
            vue=Vue(montrees=(_GLISSIERE,), direction=DESSUS),
            detail=_d_percer_glissieres,
        ),
        SousEtape(
            partie=_GLISSIERES, operation="percer", pose=False,
            titre="Fraiser les trous des glissières",
            consignes=(
                "Du côté de l’aile debout, élargir l’entrée de chaque trou à la fraise conique, jusqu’au "
                "diamètre de la tête de la vis (Ø 10 environ : mesurer celle de la vis reçue).",
                "Essayer la vis à la main après chaque tour de fraise.",
            ),
            pieces=("Glissière de bac à fientes ",),
            outils=("Perceuse et fraise conique à métaux 90°, au moins Ø 10", "Pied à coulisse"),
            reglage="La tête de la vis ne dépasse pas de l’aile : un doigt passé dessus n’accroche rien.",
            vue=Vue(montrees=(_GLISSIERE,), direction=DESSUS),
            detail=_d_fraiser_glissieres,
        ),
        SousEtape(
            partie=_GLISSIERES, operation="tracer", pose=False,
            titre="Tracer la place des glissières",
            consignes=(
                "Sur les deux traverses, marquer le dos de chaque glissière, en mesurant depuis le flanc du "
                "bras côté façade : les cotes sont sur l’image.",
                "Pour l’autre bande, la première glissière de chaque bac est à une autre distance du bras qui la "
                "précède côté façade : {glissieres_autres} ; la seconde est toujours à la même distance de la première.",
                "Tirer chaque trait d’une traverse à l’autre, à la règle.",
            ),
            pieces=("Traverse de berceau ",),
            outils=(_METRE, "Règle de 1 m"),
            reglage="Chaque trait est à la même distance du bras sur les deux traverses, à 1 mm près.",
            vue=Vue(montrees=("Traverse de berceau ",), contexte=_TOUS_BRAS, cadre=_GLISSIERES_B1 + _BRAS[:1], marge=60,
                    direction=DESSUS),
            detail=_d_tracer_glissieres,
        ),
        SousEtape(
            partie=_GLISSIERES, operation="fixer",
            titre="Visser les glissières",
            consignes=(
                "Poser chaque glissière sur son trait : l’aile percée à plat sur les traverses, l’aile debout "
                "contre le trait, à l’extérieur du bac. Chaque bout dépasse la traverse de {retrait} mm.",
                "Visser une vis autoforeuse dans chaque trou : elle perce elle-même la traverse.",
            ),
            pieces=("Glissière de bac à fientes ",),
            quincaillerie=(
                Quincaillerie("Vis autoforeuse tête fraisée 4,8×19, deux par glissière", "VIS-AUTOFOREUSE-4.8x19",
                              fois(2, _n("Glissière de bac à fientes"))),
            ),
            outils=("Visseuse, embout TX25", _METRE),
            reglage=(
                "{bac_largeur} mm entre les deux ailes debout d’un bac, aux deux bouts, à 1 mm près. Aucune tête "
                "ne dépasse : le bac glissera dessus."
            ),
            vue=Vue(montrees=_GLISSIERES_B1, contexte=("Traverse de berceau ",) + _TOUS_BRAS,
                    cadre=_GLISSIERES_B1 + _BRAS[:1], marge=60, direction=DESSUS),
            detail=_d_visser_glissieres,
        ),
        # --- Les bacs et leur capot
        SousEtape(
            partie=_BACS, operation="poser",
            titre="Glisser les bacs à fientes",
            consignes=(
                "{bacs_par_bande}, {bacs} en tout, de {bac_long} × {bac_largeur} × {bac_haut} mm, le grand côté le "
                "long des bras. Ils couvrent toute la largeur de la grille qu’ils peuvent ; des déflecteurs, posés "
                "plus loin, font le reste.",
                "Engager chaque bac sur ses glissières depuis le bout des bras et le pousser jusqu’au bout des "
                "glissières, côté pignon technique.",
            ),
            pieces=("Bac à fientes ",),
            outils=(_METRE,),
            reglage="Le bout du bac est au ras de celui des glissières, à {bac_bout} mm du bout des bras.",
            vue=Vue(montrees=_BACS_B1, contexte=_TOUS_BRAS + ("Traverse de berceau ",) + _GLISSIERES_B1,
                    cadre=_BACS_B1 + _BRAS[:1], marge=60, direction=DESSUS),
            detail=_d_poser_bacs,
        ),
        SousEtape(
            partie=_BACS, operation="vérifier", pose=False,
            titre="Vérifier que les bacs coulissent",
            consignes=(
                "Tirer chaque bac vers le bout des bras, sous le plateau, jusqu’à l’avoir en main ; le remettre.",
                "Les poignées de ces bacs sont ouvertes sur les petits côtés : les vider avant que les fientes "
                "n’arrivent au bas des poignées.",
            ),
            pieces=("Bac à fientes ",),
            outils=(_METRE,),
            reglage="Le bac sort et revient sans forcer ; il passe à {bac_plateau} mm sous le plateau.",
            vue=Vue(montrees=("Bac à fientes bande 1 1",),
                    contexte=("Plateau de console", _GLISSIERE) + _TRAVERSES, direction=FACADE),
            detail=_d_glissement,
        ),
        SousEtape(
            partie=_BACS, operation="présenter", pose=False,
            titre="Présenter le capot",
            consignes=(
                "Le capot couvre tous les bacs d’une bande. Le descendre par-dessus, sa fente du côté du pignon "
                "technique : le bout bas de la grille viendra au-dessus.",
                "Poser le pied de ses quatre pattes sur les traverses, une jupe de chaque côté des bacs.",
            ),
            pieces=("Capot des bacs à fientes ",),
            outils=(_METRE,),
            reglage="Les quatre pieds portent sur les traverses, et les deux jupes laissent le même jour le long des bacs.",
            vue=Vue(montrees=_CAPOT_B1, contexte=_TOUS_BRAS + _BACS_B1 + ("Traverse de berceau ",),
                    cadre=_CAPOT_B1 + _BRAS[:1], marge=60, direction=DESSUS),
            detail=_d_presenter_capot,
        ),
        SousEtape(
            partie=_BACS, operation="fixer",
            titre="Visser le capot sur les traverses",
            consignes=(
                "Visser une vis autoperceuse dans le pied de chaque patte, droit dans la traverse. Ne jamais "
                "visser dans une glissière : la pointe arrêterait le bac.",
            ),
            pieces=("Capot des bacs à fientes ",),
            quincaillerie=(
                Quincaillerie("Patte du capot, déjà soudée, quatre par capot", None,
                              fois(4, _n("Capot des bacs à fientes")), fournie_avec="Capot des bacs à fientes"),
                Quincaillerie("Vis du capot, une par patte", None, fois(4, _n("Capot des bacs à fientes")),
                              fournie_avec="Capot des bacs à fientes"),
            ),
            outils=("Visseuse et l’embout des vis fournies",),
            reglage=(
                "{capot_jeu} mm entre le bord des bacs et le dessous du capot. Chaque bac se tire et revient sans "
                "toucher le capot, et le capot ne bouge pas."
            ),
            vue=Vue(montrees=_CAPOT_B1,
                    contexte=_BACS_B1 + _GLISSIERES_B1 + ("Traverse de berceau ",),
                    cadre=_CAPOT_B1, marge=75, direction=COTE_PIGNON),
            detail=_d_visser_capot,
        ),
        # --- Le collecteur
        SousEtape(
            partie=_AUGE, operation="poser", pose=False,
            titre="Poser le collecteur sur les bras",
            consignes=(
                "Le collecteur est une auge de {collecteur_long} mm, commune aux {bandes} bandes : il reçoit l’eau "
                "qui traverse les grilles. Le poser à plat sur les bras, sa sortie filetée vers le bas.",
                "Le placer à {collecteur_mur} mm du mur du pignon technique, ses deux pattes sur les bras de ses "
                "bouts. Son bord reste à {collecteur_recul} mm du bout des bacs.",
            ),
            pieces=_COLLECTEUR,
            outils=(_METRE, "Niveau à bulle"),
            reglage="L’auge est de niveau, et un bac se tire sans l’accrocher.",
            vue=Vue(montrees=_COLLECTEUR,
                    contexte=_TOUS_BRAS + ("Capot des bacs à fientes ", "Bac à fientes "), direction=DESSUS),
            detail=_d_poser_collecteur,
        ),
        SousEtape(
            partie=_AUGE, operation="fixer",
            titre="Visser les pattes du collecteur",
            consignes=(
                "À chaque bout, visser la vis fournie par le trou de la patte, dans le dessus du bras : elle "
                "perce elle-même l’acier.",
            ),
            pieces=_COLLECTEUR,
            quincaillerie=(
                Quincaillerie("Vis du collecteur, une à chaque bout", None, fois(2, _n("Collecteur d’eau filtrée")),
                              fournie_avec="Collecteur d’eau filtrée"),
            ),
            outils=("Visseuse et l’embout des vis fournies",),
            reglage="L’auge ne glisse ni ne bascule quand on appuie sur un bord. Elle se dévisse pour être lavée.",
            vue=Vue(montrees=_COLLECTEUR, contexte=_TOUS_BRAS, direction=DESSUS),
            detail=_d_visser_collecteur,
        ),
        # --- La vanne et les drains
        SousEtape(
            partie=_EAU, operation="fixer",
            titre="Visser la vanne 3 voies sous le collecteur",
            consignes=(
                "À réception, relever le filetage des voies de la vanne et laquelle est l’entrée (celle du "
                "milieu, en principe) : sa page ne le dit pas, et le collecteur se commande après elle.",
                "Enrouler huit tours de ruban PTFE sur la sortie filetée 33×42 du collecteur, dans le sens du "
                "vissage.",
                "Visser l’entrée de la vanne à la main, puis d’un quart de tour à la pince, ses deux sorties "
                "dans l’axe de l’auge : une vers la façade (Parc A), l’autre vers l’arrière (Parc B).",
            ),
            pieces=_VANNE,
            quincaillerie=(
                Quincaillerie("Ruban PTFE, pour l’entrée et les deux sorties", "RUBAN-PTFE",
                              _n("Vanne 3 voies motorisée")),
            ),
            outils=("Pince multiprise",),
            reglage="La vanne est au milieu de l’intervalle entre deux bras et ne tourne plus à la main.",
            vue=Vue(montrees=_VANNE, contexte=_COLLECTEUR + _TOUS_BRAS, cadre=_VANNE, marge=760, direction=DESSOUS),
            detail=_d_vanne,
        ),
        SousEtape(
            partie=_EAU, operation="vérifier", pose=False,
            titre="Vérifier le sens de la vanne",
            consignes=(
                "Brancher la vanne en 24 V au coffret technique, jamais sur le secteur.",
                "Un seau dessous, verser de l’eau dans le collecteur ; commander la vanne et recommencer.",
            ),
            pieces=_VANNE,
            outils=("Deux seaux d’eau",),
            reglage=(
                "Aucune goutte au raccord : l’eau sort toute par la vanne. En semaine paire, le Parc A est ouvert "
                "et l’eau sort du côté du Parc B ; en semaine impaire, du côté du Parc A."
            ),
            vue=Vue(montrees=_VANNE, contexte=_COLLECTEUR + _TOUS_BRAS, cadre=_VANNE, marge=200, direction=PAR_DESSOUS),
            detail=_d_essai_vanne,
        ),
        SousEtape(
            partie=_EAU, operation="couper", pose=False,
            titre="Couper les tronçons de tube",
            consignes=(
                "Dans le tube PVC Ø 40, couper {drains} tronçons de {troncon} mm, un par drain, bien d’équerre.",
                "Ébavurer les bouts au cutter : une bavure racle la colle.",
            ),
            pieces=_DRAINS,
            outils=("Scie à métaux", "Cutter", _METRE),
            reglage="Debout sur la table, chaque tronçon ne penche pas.",
            vue=Vue(montrees=(), direction=PIGNON),
            detail=_d_couper_troncons,
        ),
        SousEtape(
            partie=_EAU, operation="fixer", pose=False,
            titre="Visser un embout sur chaque sortie",
            consignes=(
                "Enrouler huit tours de ruban PTFE sur le filetage 33×42 de chaque embout.",
                "Visser un embout dans chaque sortie de la vanne, à la main, puis d’un quart de tour, en tenant "
                "la vanne.",
            ),
            pieces=_VANNE,
            quincaillerie=(
                Quincaillerie("Embout PVC Ø 40 × 33×42, un par drain", "EMBOUT-PVC-40-M33x42", _DRAIN),
            ),
            outils=("Pince multiprise", _METRE),
            reglage="Les deux embouts sont dans le même axe, et la vanne n’a pas tourné.",
            vue=Vue(montrees=_VANNE, cadre=_VANNE, marge=130, **_VUE_LIGNE),
            detail=_d_embouts,
        ),
        SousEtape(
            partie=_EAU, operation="fixer", pose=False,
            titre="Coller les tronçons dans les embouts",
            consignes=(
                "Marquer au feutre, sur un bout de chaque tronçon, la profondeur de l’embout ({emboitement} mm, à "
                "mesurer).",
                "Encoller le bout du tube et l’intérieur de l’embout, emboîter jusqu’au trait d’un seul geste, "
                "sans tourner, et tenir une minute.",
            ),
            pieces=_VANNE,
            quincaillerie=(
                Quincaillerie("Tronçon de tube PVC Ø 40 de 20 cm, un par drain", "TUBE-PVC-40", _DRAIN),
                Quincaillerie("Colle pour PVC rigide, pour tous les collages", "COLLE-PVC-RIGIDE", lambda _: 1),
            ),
            outils=("Papier de verre fin", "Chiffon", "Feutre"),
            reglage="Le trait touche le bord de l’embout.",
            vue=Vue(montrees=_VANNE, cadre=_VANNE, marge=260, **_VUE_LIGNE),
            detail=_d_troncons,
        ),
        SousEtape(
            partie=_EAU, operation="fixer", pose=False,
            titre="Coller les réductions",
            consignes=(
                "Encoller, puis emboîter le petit bout de chaque réduction sur le tronçon.",
                "Avant que la colle ne prenne, la tourner pour que son gros bout soit décalé vers le bas : l’eau "
                "n’y restera pas.",
            ),
            pieces=_VANNE,
            quincaillerie=(
                Quincaillerie("Réduction PVC 80×40, une par drain", "REDUCTION-PVC-80-40", _DRAIN),
            ),
            outils=("Papier de verre fin", "Chiffon", "Niveau à bulle"),
            reglage="L’axe du gros bout est à {excentrement} mm environ sous celui du tube.",
            vue=Vue(montrees=_VANNE, cadre=_VANNE, marge=320, **_VUE_LIGNE),
            detail=_d_reductions,
        ),
        SousEtape(
            partie=_EAU, operation="fixer", pose=False,
            titre="Coller les manchons",
            consignes=(
                "Encoller, puis emboîter un manchon Ø 80 sur le gros bout de chaque réduction, jusqu’à sa butée.",
                "Laisser sécher le temps écrit sur le pot avant d’y verser de l’eau.",
            ),
            pieces=_VANNE,
            quincaillerie=(
                Quincaillerie("Manchon PVC Ø 80, un par drain", "MANCHON-PVC-80", _DRAIN),
            ),
            outils=("Papier de verre fin", "Chiffon"),
            reglage="Le manchon ne tourne plus. Il s’arrête avant le bras de la console, sans le toucher.",
            vue=Vue(montrees=_VANNE, cadre=_VANNE, marge=370, **_VUE_LIGNE),
            detail=_d_manchons,
        ),
        SousEtape(
            partie=_EAU, operation="poser",
            titre="Emmancher les drains",
            consignes=(
                "Enfoncer le drain annelé Ø {drain} dans son manchon, sans colle, jusqu’à la butée "
                "({manchon_prise} mm).",
                "Le courber doucement vers le bas, sous le bras de la console, et le dérouler jusque dans son "
                "parc : {drain_long} m, vers la façade pour le Parc A, vers l’arrière pour le Parc B. S’il glisse hors "
                "du manchon, le bloquer par une vis.",
            ),
            pieces=_DRAINS,
            outils=("Feutre", _METRE),
            reglage="Tiré à la main, le drain ne sort pas du manchon. Il passe sous le bras sans s’écraser.",
            vue=Vue(montrees=_DRAINS, contexte=_VANNE + _COLLECTEUR + _TOUS_BRAS, cadre=_DRAINS, marge=70,
                    direction=PIGNON),
            detail=_d_drains,
        ),
        SousEtape(
            partie=_EAU, operation="vérifier", pose=False,
            titre="Vérifier la pente des drains",
            consignes=(
                "Poser le niveau sur la règle, la règle sur le drain, tous les mètres.",
                "Verser un seau d’eau dans le collecteur, la vanne tournée vers ce parc, puis vers l’autre.",
            ),
            pieces=_DRAINS,
            outils=("Niveau à bulle et règle de 1 m", "Seau d’eau"),
            reglage=(
                "Chaque drain descend sur toute sa longueur, sans point haut : l’eau sort par ses perforations, "
                "et rien ne revient vers la vanne."
            ),
            vue=Vue(montrees=_DRAINS + _VANNE, contexte=_COLLECTEUR + _TOUS_BRAS, cadre=_DRAINS, marge=70,
                    direction=PAR_DESSOUS),
            detail=_d_pente_drains,
        ),
        # --- La chaussette et la grille
        SousEtape(
            partie=_FILTRE, operation="couper", pose=False,
            titre="Raccourcir les chaussettes",
            consignes=(
                "La chaussette filtrante, en nylon 200 µm, retient ce que la grille laisse passer.",
                "La mesurer. Si elle dépasse {chaussette_long} mm, la couper en gardant 10 mm de plus, replier "
                "ces 10 mm vers l’intérieur et les coudre.",
            ),
            pieces=("Chaussette filtrante ",),
            outils=("Ciseaux", "Aiguille et fil nylon", _METRE),
            reglage="La chaussette à plat mesure {chaussette_long} mm, ourlet replié.",
            vue=Vue(montrees=_CHAUSSETTE_B1, direction=FACADE),
            detail=_d_couper_chaussette,
        ),
        SousEtape(
            partie=_FILTRE, operation="fixer",
            titre="Serrer la chaussette sous la grille",
            consignes=(
                "Retourner la grille sur l’établi, la virole en l’air. Enfiler la chaussette sur la virole, "
                "jusqu’à la tôle.",
                "Passer le collier par-dessus, sa vis tournée vers le bout haut de la grille, et le serrer au "
                "tournevis.",
            ),
            pieces=("Chaussette filtrante ",),
            quincaillerie=(
                Quincaillerie("Collier inox 90–110 mm, un par chaussette", "COLLIER-INOX-90-110",
                              _n("Chaussette filtrante")),
            ),
            outils=("Tournevis plat",),
            reglage="Tirée à la main, la chaussette ne glisse pas. Aucun pli sous le collier : l’eau y passerait à côté.",
            vue=Vue(montrees=_CHAUSSETTE_B1, contexte=_GRILLE_B1, direction=DESSOUS),
            detail=_d_collier,
        ),
        SousEtape(
            partie=_FILTRE, operation="percer", pose=False,
            titre="Percer la grille pour les déflecteurs",
            consignes=(
                "Entre deux bacs, et sur un bord, il reste un jour où les fientes tomberaient par terre. Un "
                "déflecteur, petit toit de tôle posé sur la grille, les renvoie au-dessus d’un bac.",
                "À l’établi, poser les déflecteurs sur la grille, au ras de son bout bas, aux cotes de l’image. "
                "Pour l’autre bande, mesurés de même depuis le bord de sa grille côté façade : {deflecteur_places}.",
                "Percer la grille à Ø 4,5 par les trous de leurs pieds.",
            ),
            pieces=("Déflecteur de grille ",),
            outils=("Perceuse et foret à métaux Ø 4,5, au cobalt", "Serre-joints", _METRE),
            reglage="Chaque pied est à plat sur la grille, et les bouts bas sont au ras du sien.",
            vue=Vue(montrees=_DEFLECTEURS_B1, contexte=_GRILLE_B1, cadre=_GRILLE_B1, marge=20, direction=DESSUS),
            detail=_d_percer_deflecteurs,
        ),
        SousEtape(
            partie=_FILTRE, operation="fixer",
            titre="Boulonner les déflecteurs",
            consignes=(
                "Passer une vis M4 dans chaque trou par le dessus, l’écrou frein sous la grille, et serrer.",
            ),
            pieces=("Déflecteur de grille ",),
            quincaillerie=(
                Quincaillerie("Vis M4×25, deux par pied", fixations.M4, boulons_des_deflecteurs),
                Quincaillerie("Écrou frein M4, un par vis", fixations.ECROU_M4, boulons_des_deflecteurs),
            ),
            outils=("Deux clés plates de 7",),
            reglage="Aucun jour sous les pieds : rien ne peut glisser dessous. Une fois la grille en place, le pied de "
                    "chaque pan tombe au-dessus d’un bac, jamais au-dessus d’un jour.",
            vue=Vue(montrees=_DEFLECTEURS_B1, contexte=_GRILLE_B1 + _BACS_B1, cadre=_GRILLE_B1, marge=130),
            detail=_d_boulonner_deflecteurs,
        ),
        SousEtape(
            partie=_FILTRE, operation="poser",
            titre="Accrocher les grilles au collecteur",
            consignes=(
                "Présenter la grille au-dessus du collecteur, la chaussette dedans, le bout bas au-dessus de la "
                "fente du capot.",
                "Poser ses deux crochets à cheval sur le bord de l’auge côté bacs, puis rabattre ses deux "
                "pattes contre l’autre bord, par dehors.",
            ),
            pieces=("Grille filtrante ",),
            quincaillerie=(
                Quincaillerie("Crochet de la grille, déjà soudé, deux par grille", None, fois(2, _GRILLES),
                              fournie_avec="Grille filtrante"),
                Quincaillerie("Patte de la grille, déjà soudée, deux par grille", None, fois(2, _GRILLES),
                              fournie_avec="Grille filtrante"),
            ),
            outils=(_METRE,),
            reglage=(
                "La grille passe à {collecteur_jeu} mm au-dessus du bord de l’auge, sans le toucher ; le fond de la "
                "chaussette reste à {chaussette_jeu} mm au-dessus du fond."
            ),
            vue=Vue(montrees=_GRILLE_B1,
                    contexte=_COLLECTEUR + _CHAUSSETTE_B1 + _CAPOT_B1 + _BACS_B1 + (_BRAS[0],),
                    cadre=_GRILLE_B1, marge=120, direction=FACADE),
            detail=_d_poser_grille,
        ),
        SousEtape(
            partie=_FILTRE, operation="percer", pose=False,
            titre="Percer le bord du collecteur",
            consignes=(
                "Pousser la grille à {grille_auge} mm du bout de l’auge de son côté (la façade pour la bande 1, "
                "l’arrière pour l’autre) : son premier trou tombe à {grille_trou} mm de ce bout, à {grille_vis} mm "
                "sous le bord.",
                "Percer le bord de l’auge à Ø 5, par le trou de chaque patte.",
            ),
            pieces=_COLLECTEUR,
            outils=("Perceuse et foret à métaux Ø 5", _METRE),
            reglage="Les copeaux sont sortis de l’auge : ils boucheraient la vanne.",
            vue=Vue(montrees=_COLLECTEUR, contexte=_GRILLE_B1, cadre=_GRILLE_B1, marge=90, direction=FOND),
            detail=_d_percer_bord,
        ),
        SousEtape(
            partie=_FILTRE, operation="fixer", pose=False,
            titre="Boulonner les grilles",
            consignes=(
                "Passer un boulon M5 dans chaque patte, la tête dehors, et serrer son écrou dans l’auge.",
                "Pour laver le filtre, on retire ces deux boulons et on soulève la grille.",
            ),
            pieces=("Grille filtrante ",),
            quincaillerie=(
                Quincaillerie("Boulon de la grille M5 et son écrou, deux par grille", None, fois(2, _GRILLES),
                              fournie_avec="Grille filtrante"),
            ),
            outils=("Deux clés plates de 8",),
            reglage="La grille ne bouge plus, et ses crochets portent toujours sur le bord de l’auge.",
            vue=Vue(montrees=_GRILLE_B1, contexte=_COLLECTEUR, cadre=_GRILLE_B1, marge=90, direction=FOND),
            detail=_d_fixer_grille,
        ),
        SousEtape(
            partie=_FILTRE, operation="vérifier", pose=False,
            titre="Vérifier la pente des grilles",
            consignes=(
                "Poser le niveau numérique ou le rapporteur d’angle sur la grille, dans le sens de la pente, à "
                "chaque bout.",
            ),
            pieces=("Grille filtrante ",),
            outils=("Niveau numérique ou rapporteur d’angle", _METRE),
            reglage=(
                "Pente de {grille_pente}° (de 30 à 35°, à confirmer au banc d’essai) : {grille_descente} mm plus bas "
                "pour 10 cm mesurés à l’horizontale. Le bout haut est à {grille_chassis} mm sous le dessus du châssis : "
                "l’évacuation du bac de rétention passera {grille_jeu} mm au-dessus."
            ),
            vue=Vue(montrees=_GRILLE_B1, contexte=_COLLECTEUR, cadre=_GRILLE_B1, marge=60, direction=FACADE),
            detail=_d_pente_grille,
        ),
        SousEtape(
            partie=_FILTRE, operation="vérifier", pose=False,
            titre="Essayer le filtre",
            consignes=(
                "Verser un seau d’eau mêlée d’une poignée de sciure humide sur le haut de chaque grille, d’un bord à "
                "l’autre.",
                "Regarder où tout va : la sciure dans les bacs, l’eau dans le drain.",
            ),
            pieces=("Grille filtrante ", "Chaussette filtrante ") + _COLLECTEUR + _VANNE,
            outils=("Seau d’eau", "Sciure"),
            reglage=(
                "La sciure glisse jusqu’au bout bas de la grille et tombe par la fente dans un bac. L’eau traverse "
                "la grille, la chaussette et le collecteur, et sort toute par le drain du parc au repos : rien ne "
                "déborde, rien ne coule à côté des bacs."
            ),
            # La chaussette, cachée sous la grille, n’y est pas repérée.
            vue=Vue(montrees=_GRILLE_B1 + _COLLECTEUR + _VANNE, contexte=_CAPOT_B1 + _BACS_B1 + _DEFLECTEURS_B1,
                    cadre=_GRILLE_B1 + _VANNE, marge=150),
            detail=_d_essai,
        ),
    ),
    cotes=_cotes_bacs,
    lots=fixations.bacs,
    situe=("Bras de console ", "Plateau de console", "Poutre "),
    bouts=("bout des bras", "pignon technique"),
)
