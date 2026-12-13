"""Le guide de montage du Tapis et des bacs de rétention (tickets #45 et #50) :
une opération par sous-étape, chacune avec son image cotée.

Les cotes, les trous et les fixations d’une sous-étape viennent d’une fonction
`_d_…` qui lit le modèle (alektor/nettoyage.py, alektor/fixations.py) : aucune
n’est écrite à la main. Les images montrent la bande 1, côté façade ; les
consignes valent pour chaque bande.
"""

from __future__ import annotations

import FreeCAD
import Part

from alektor import chassis, fixations, nettoyage as n
from alektor.chiffrage import (AGRAFES, BOULONS_CHARNIERES, BOULONS_LAMES, VIS_RIVES, _metres, _n, vis_des_appuis,
                               vis_du_fond)
from alektor.illustrations import _n as _nombre
from alektor.modele import Modele
from alektor.notice import (ARRIERE, AVANT, COTE_PIGNON, DERRIERE, DESSUS, DROITE, FACADE, FOND, GAUCHE,
                            PIGNON, SOUS, SUR, Cote, Detail, Guide, Loupe, Quincaillerie, SousEtape, Trou,
                            Vue, avec, depuis, entraxe, fois, mm, pieces, prefixe, section_largeur)

V = FreeCAD.Vector

_B1 = "bande 1 "
_RIVES_B1 = ("Rive de bac bande 1 ",)
_RIVE_LONGUE, _RIVE_BOUT = "Rive de bac bande 1 1", "Rive de bac bande 1 3"
_RIVE_FOND = "Rive de bac bande 1 4"
_VIS_60, _VIS_100, _VIS_30 = fixations.VIS_60, fixations.VIS_100, fixations.VIS_30
_LISSES = ("Lisse basse façade 1", "Lisse d’appui 1")

BORD_FACADE = "depuis le bord côté façade"
BOUT_PIGNON = "depuis le bout côté pignon technique"


class _Bande1:
    """Les repères de la bande 1 (mm du modèle)."""

    def __init__(self, modele: Modele):
        self.modele = modele
        self.pl = pl = n.Plenum.depuis(modele.parametres)
        self.y0, self.y1 = pl.bandes[0]
        self.x0, self.x1 = pl.x_bas, pl.x_haut
        self.longueur = self.x1 - self.x0
        self.largeur = self.y1 - self.y0
        self.r = n.RIVE[0]
        self.tasseaux = n._positions_tasseaux(self.y0, self.y1)
        self.ev = pieces(modele, ("Évacuation de bac " + _B1,))[0].forme.BoundBox.Center
        self.lots = fixations.tapis(modele)

    def boite(self, nom: str):
        return pieces(self.modele, (nom,))[0].forme.BoundBox

    def dessus_fond(self, x: float) -> float:
        return self.pl.dessous_fond(x) + n.FOND

    def points(self, lot: str, reference: str, sur: str) -> tuple:
        return tuple(e.point for e in self.lots[lot] if e.reference == reference and e.sur == sur)


# --- Les états d’une pièce pendant le montage -------------------------------------


def _fond(modele, trou=True, logement=True):
    """Le fond en ses deux panneaux, avant ou après ses perçages."""
    b = _Bande1(modele)

    def forme(piece):
        boite = piece.forme.BoundBox
        outils = []
        ev = next(p.forme.BoundBox.Center for p in pieces(modele, ("Évacuation de bac ",))
                  if boite.YMin < p.forme.BoundBox.Center.y < boite.YMax)
        z = b.dessus_fond(ev.x)
        if trou:
            outils.append(Part.makeCylinder(n.EVACUATION_PERCAGE / 2, 200, V(ev.x, ev.y, z - 100)))
        if logement:
            d, ep = n.EVACUATION_COLLERETTE
            outils.append(Part.makeCylinder(d / 2, 100, V(ev.x, ev.y, z - ep)))
        panneaux = [n._rampe(b.pl, b.x0 + u, b.x0 + w, boite.YMin, boite.YMax, b.pl.dessous_fond, n.FOND)
                    for u, w in n.panneaux_du_fond(b.longueur)]
        return Part.makeCompound([p.cut(outils) if outils else p for p in panneaux])
    return {"Fond de bac": forme}


DEBORD = n.RIVE[1]  # de la membrane à plat au-delà du bac : la hauteur d’une rive
DEBORD_PIGNON = 2 * n.RIVE[1] + n.FOND  # là, elle retombe en plus devant la rive et le fond


def _membrane_a_plat(modele, sur_les_rives=False):
    b = _Bande1(modele)
    dessus = b.pl.dessus_bois_rive if sur_les_rives else b.dessus_fond

    def forme(piece):
        boite = piece.forme.BoundBox
        return n._rampe(b.pl, b.x0 - DEBORD_PIGNON, b.x1 + DEBORD, boite.YMin - DEBORD, boite.YMax + DEBORD,
                        dessus, n.MEMBRANE)
    return {"Membrane de bac": forme}


def _membrane_entiere(modele):
    """La membrane en place, pas encore incisée au-dessus du trou."""
    b = _Bande1(modele)

    def forme(piece):
        boite = piece.forme.BoundBox
        return n._membrane(b.pl, boite.YMin, boite.YMax)
    return {"Membrane de bac": forme}


def _coupe(modele, x):
    """Le bac coupé en travers à x, son bout pignon retiré : on voit la membrane
    passer par-dessus la rive."""
    b = _Bande1(modele)
    garde = Part.makeBox(5000, 5000, 5000, V(x, -1000, -1000))
    entiere = _membrane_entiere(modele)["Membrane de bac"]
    return {"Membrane de bac": lambda p: entiere(p).common(garde),
            **{d: lambda p: p.forme.common(garde) for d in ("Rive de bac", "Fond de bac", "Tasseau de bac")}}


def _seulement(indice):
    """L’équerre (0) ou la tige (1) d’un tendeur."""
    return {"Tendeur à vis": lambda p: p.forme.Solids[indice]}


def _cale_capteur_brute(piece):
    b = piece.forme.BoundBox
    return Part.makeBox(b.XLength, b.YLength, b.ZLength, V(b.XMin, b.YMin, b.ZMin))


def _parties_racleur(modele):
    """La lame et la cornière du racleur de la bande 1."""
    b = _Bande1(modele)
    return n.parties_du_racleur(b.pl, b.y0, b.y1)


# --- Les tasseaux ---------------------------------------------------------------------


_APPUI_1, _APPUI_2 = "Appui des tasseaux travée 1 1", "Appui des tasseaux travée 1 2"


def _d_percer_appuis(modele):
    """Les creux où se noient les têtes des boulons de la traverse."""
    b = _Bande1(modele)
    a = b.boite(_APPUI_1)
    d, creux = n.APPUI_LOGEMENT
    bas = b.pl.z_chassis - chassis.POUTRE[1]
    zs = [bas + z for z in chassis.BOULONS_POUTRE_Z]
    ys = (a.YMin - n.APPUI_JEU + chassis.BOULON_DU_BOUT, a.YMax + n.APPUI_JEU - chassis.BOULON_DU_BOUT)
    centres = tuple((a.XMax, y, z) for y in ys for z in zs)
    o = "Creux des têtes de boulon"
    return Detail(
        cotes=(Cote("Appui", "longueur", (a.XMax, a.YMin, a.ZMin), (a.XMax, a.YMax, a.ZMin), SOUS, 40),),
        trous=(Trou(o, _APPUI_1, d, centres, GAUCHE, (
            depuis(o, "leur centre, depuis le bout", centres[0], 1, a.YMin, SOUS, 22, True),
            depuis(o, "le premier, depuis le dessous", centres[0], 2, a.ZMin, DERRIERE, 40, True)),
            (entraxe(o, "de l’un à l’autre, en hauteur", centres[0], centres[1], 2, DERRIERE, 80, True),),
            f"{creux} mm de profondeur", loupe=True),),
        loupe=Loupe((a.XMax, a.YMin + 60, a.Center.z - 8), 320))


def _d_visser_appuis(modele):
    b = _Bande1(modele)
    a = b.boite(_APPUI_2)
    z = b.pl.z_chassis
    un = b.points("appuis 1", fixations.VIS_ACIER, _APPUI_1)
    deux = b.points("appuis 2", _VIS_60, _APPUI_2)
    t = b.boite("Tasseau de bac " + _B1 + "1")
    return Detail(cotes=(
        Cote("Appui", "ce qui dépasse de la traverse, pour porter les tasseaux", (a.XMin, a.YMin, z),
             (n.x_des_appuis(modele.parametres), a.YMin, z), AVANT, 40),
        depuis("Vis du premier", "la première, depuis le bout", avec(un[0], 2, z), 1, a.YMin, GAUCHE, 60),
        entraxe("Vis du premier", "de l’une à la suivante", avec(un[0], 2, z), avec(un[1], 2, z), 1, GAUCHE, 60),
        depuis("Vis du second", "la première, depuis le bout", avec(deux[0], 2, z), 1, a.YMin, GAUCHE, 110)),
        lots=("appuis 1", "appuis 2"),
        loupe=Loupe((a.XMin + 60, a.YMin, z - 45), 260, FACADE, "Les deux bois contre la traverse, vus de la façade"))


def _hauteurs_tasseau(b, y, loupe):
    """Les deux hauteurs d’un tasseau, à ses bouts."""
    z = b.pl.z_chassis
    return (
        Cote("Tasseau", "hauteur du bout côté pignon technique", (b.x0, y, z),
             (b.x0, y, b.pl.dessous_fond(b.x0)), GAUCHE, 22, loupe),
        Cote("Tasseau", "hauteur du bout côté fond de l’abri", (b.x1, y, z),
             (b.x1, y, b.pl.dessous_fond(b.x1)), DROITE, 22))


def _d_tracer_tasseaux(modele):
    b = _Bande1(modele)
    z = b.pl.z_chassis
    chevron = Part.makeBox(b.longueur, n.TASSEAU, 95, V(b.x0, b.y0, z))
    reste = chevron.cut(n._tasseau(b.pl, b.y0))
    return Detail(
        cotes=(Cote("Tasseau", "longueur", (b.x0, b.y0, z), (b.x1, b.y0, z), SOUS, 34),
               *_hauteurs_tasseau(b, b.y0, True)),
        decor=(reste,), loupe=Loupe((b.x0 + 80, b.y0, z + 45), 330))


def _d_scier_tasseaux(modele):
    b = _Bande1(modele)
    z = b.pl.z_chassis
    return Detail(
        cotes=(Cote("Tasseau", "longueur", (b.x0, b.y0, z), (b.x1, b.y0, z), SOUS, 34),
               *_hauteurs_tasseau(b, b.y0, True)),
        loupe=Loupe((b.x0 + 60, b.y0, z + 20), 260))


def _d_poser_tasseaux(modele):
    b = _Bande1(modele)
    z = b.pl.z_chassis
    t = b.tasseaux
    lisse = b.boite("Lisse basse façade 1").YMax
    poutre = b.boite("Poutre y1").XMin
    axe = [(b.x1, y + n.TASSEAU / 2, b.pl.dessous_fond(b.x1)) for y in t]
    return Detail(cotes=(
        Cote("Premier tasseau", "de la lisse basse de la façade à son bord", (b.x1 - 400, lisse, z),
             (b.x1 - 400, t[0], z)),
        Cote("Tasseaux", "d’axe en axe", axe[2], axe[3], DROITE, 34),
        Cote("Tasseaux", "dépassement au-delà du châssis, côté pignon technique", (b.x0, t[-1] + n.TASSEAU, z),
             (poutre, t[-1] + n.TASSEAU, z), DERRIERE, 34)))


def _d_pente(modele):
    b = _Bande1(modele)
    y = b.tasseaux[0]
    return Detail(cotes=(
        Cote("Pente", "longueur des tasseaux", (b.x0, y, b.pl.z_chassis), (b.x1, y, b.pl.z_chassis), AVANT, 34),
        *_hauteurs_tasseau(b, y, True)),
        loupe=Loupe((b.x0 + 60, y, b.pl.z_chassis + 20), 260, FACADE, "Le bout mince, vu de la façade"))


def _logements_tasseau(b):
    """Les vis d’un tasseau dans le châssis : (point sous la tête, dessus du bois)."""
    vis = b.points("tasseaux", fixations.VIS_ACIER, "Tasseau de bac " + _B1 + "1")
    return vis, tuple(avec(p, 2, b.pl.dessous_fond(p[0])) for p in vis)


def _d_percer_tasseaux(modele):
    b = _Bande1(modele)
    tetes, dessus = _logements_tasseau(b)
    sur = "Tasseau de bac " + _B1 + "1"
    o, y = "Trous des vis", b.tasseaux[0]
    logements = [round(p[2] - tete[2]) for p, tete in zip(dessus, tetes)]
    noyee = "".join(f", puis un logement Ø {n.VIS_CHASSIS[2]} de {h} mm pour la tête {ou}"
                    if h else f", puis une fraisure pour la tête {ou}"
                    for h, ou in zip(logements, ("du premier", "du second")))
    return Detail(trous=(Trou(o, sur, 6, dessus, SOUS, (
        depuis(o, "le premier, " + BOUT_PIGNON, dessus[0], 0, b.x0, AVANT, 60),
        depuis(o, "leur ligne, depuis un flanc du tasseau", dessus[0], 1, y, GAUCHE, 40, True)),
        (entraxe(o, "du premier au second", dessus[0], dessus[1], 0, AVANT, 60),),
        "de part en part" + noyee),),
        loupe=Loupe((dessus[0][0] + 10, y + n.TASSEAU / 2, dessus[0][2]), 240, DESSUS, "Le premier trou, vu de dessus"))


def _d_visser_tasseaux(modele):
    b = _Bande1(modele)
    tetes, dessus = _logements_tasseau(b)
    x, y, z = tetes[0]
    bord = b.boite("Poutre y1").XMin
    z0 = b.pl.z_chassis
    return Detail(cotes=(
        Cote("Vis côté pignon technique", "du bord du châssis à son axe", (bord, y, z0), (x, y, z0), SOUS, 24, True),
        depuis("Vis côté pignon technique", "depuis le bout du tasseau", (x, y, z0), 0, b.x0, AVANT, 60),
        depuis("Vis côté fond de l’abri", "depuis le bout du tasseau", (tetes[1][0], y, z0), 0, b.x1, AVANT, 60)),
        lots=("tasseaux",),
        loupe=Loupe((x + 10, b.tasseaux[0], z0 + 5), 230, FACADE, "Le tasseau sur la traverse, vu de la façade"))


# --- Le fond --------------------------------------------------------------------------


def _dimensions_fond(b, recul=34):
    z = b.dessus_fond(b.x0)
    return (Cote("Fond", "longueur", (b.x0, b.y0, z), (b.x1, b.y0, z), AVANT, recul + 30),
            Cote("Fond", "largeur", (b.x1, b.y0, b.dessus_fond(b.x1)), (b.x1, b.y1, b.dessus_fond(b.x1)),
                 DROITE, recul))


def _panneaux(b, vers=AVANT, recul=30):
    morceaux = n.panneaux_du_fond(b.longueur)
    if len(morceaux) < 2:
        return ()
    y = b.y0 if vers == AVANT else b.y1
    return tuple(Cote(f"{nom} panneau", "longueur", (b.x0 + u, y, b.dessus_fond(b.x0 + u)),
                      (b.x0 + w, y, b.dessus_fond(b.x0 + u)), vers, recul)
                 for nom, (u, w) in zip(("Grand", "Petit"), morceaux))


def _trou_evacuation(b, objet, diametre, profondeur, loupe, vers_bout=DERRIERE, recul=34):
    centre = (b.ev.x, b.ev.y, b.dessus_fond(b.ev.x))
    return Trou(objet, "Fond de bac " + _B1 + "1", diametre, (centre,), SOUS, (
        depuis(objet, "centre, " + BOUT_PIGNON, centre, 0, b.x0, vers_bout, recul, loupe),
        depuis(objet, "centre, " + BORD_FACADE, centre, 1, b.y0, GAUCHE, 40)), profondeur=profondeur, loupe=loupe)


def _d_couper_fond(modele):
    b = _Bande1(modele)
    largeur = _dimensions_fond(b)[1]
    entier = (_dimensions_fond(b)[0],) if len(n.panneaux_du_fond(b.longueur)) < 2 else ()
    return Detail(cotes=(*_panneaux(b), largeur, *entier), retouches=_fond(modele, False, False))


def _d_percer_fond(modele):
    b = _Bande1(modele)
    return Detail(cotes=_dimensions_fond(b),
                  trous=(_trou_evacuation(b, "Trou de l’évacuation", n.EVACUATION_PERCAGE, "de part en part", True,
                                          recul=70),),
                  retouches=_fond(modele, True, False),
                  loupe=Loupe((b.ev.x + 60, b.ev.y, b.dessus_fond(b.ev.x)), 330))


def _d_logement(modele):
    b = _Bande1(modele)
    d, ep = n.EVACUATION_COLLERETTE
    return Detail(
        trous=(_trou_evacuation(b, "Logement de la collerette", d,
                                f"{mm(ep)} mm de profondeur (l’épaisseur mesurée de la collerette)", True, recul=80),),
        retouches=_fond(modele), loupe=Loupe((b.ev.x + 60, b.ev.y, b.dessus_fond(b.ev.x)), 330))


def _d_poser_fond(modele):
    b = _Bande1(modele)
    lisse = b.boite("Lisse basse façade 1").YMax
    poutre = b.boite("Poutre y1").XMin
    z = b.pl.z_chassis
    return Detail(cotes=(
        *_panneaux(b, DERRIERE, 30),
        Cote("Fond", "de la lisse basse de la façade à son bord", (b.x1 - 400, lisse, z), (b.x1 - 400, b.y0, z)),
        Cote("Fond", "dépassement au-delà du châssis, côté pignon technique", (b.x0, b.y0, z),
             (poutre, b.y0, z), AVANT, 34)), retouches=_fond(modele))


def _d_visser_fond(modele):
    b = _Bande1(modele)
    sur = "Fond de bac " + _B1 + "1"
    tous = sorted((e.point for e in b.lots["fond"] if e.sur == sur), key=lambda p: (p[1], p[0]))
    ligne = [p for p in tous if p[1] == tous[0][1]]
    lignes = sorted({p[1] for p in tous})
    derniere = [p for p in tous if p[1] == lignes[-1]]
    ev = _trou_evacuation(b, "Trou de l’évacuation", n.EVACUATION_PERCAGE, "déjà percé", False)
    return Detail(
        cotes=(*_dimensions_fond(b),
               depuis("Ligne de vissage", "la première, " + BORD_FACADE, ligne[0], 1, b.y0, GAUCHE, 30, True),
               entraxe("Lignes de vissage", "de l’une à l’autre, sur l’axe des tasseaux",
                        (b.x1, lignes[2], b.dessus_fond(b.x1)), (b.x1, lignes[3], 0), 1, GAUCHE, 60),
               depuis("Vis", "la première, " + BOUT_PIGNON, ligne[0], 0, b.x0, AVANT, 40, True),
               entraxe("Vis", "de l’une à la suivante, sur chaque ligne", derniere[3], derniere[4], 0, DERRIERE, 30)),
        trous=(ev,), lots=("fond",), retouches=_fond(modele),
        axes=tuple(((b.x0, y, b.dessus_fond(b.x0)), (b.x1, y, b.dessus_fond(b.x1))) for y in lignes),
        loupe=Loupe((b.x0 + 130, b.y0 + 45, b.dessus_fond(b.x0)), 420))


# --- L’évacuation et la membrane ------------------------------------------------------


def _d_presenter_evacuation(modele):
    b = _Bande1(modele)
    d, ep = n.EVACUATION_COLLERETTE
    z = b.boite("Évacuation de bac " + _B1 + "1").ZMax
    return Detail(cotes=(
        Cote("Collerette", "diamètre", (b.ev.x - d / 2, b.ev.y, z), (b.ev.x + d / 2, b.ev.y, z), AVANT, 60),
        Cote("Collerette", "son bord, " + BOUT_PIGNON + " du fond", (b.x0, b.ev.y, z),
             (b.ev.x - d / 2, b.ev.y, z), DERRIERE, 60)), retouches=_fond(modele))


def _d_couper_membrane(modele):
    b = _Bande1(modele)
    z = b.dessus_fond(b.x0)
    xa, xb, ya, yb = b.x0 - DEBORD_PIGNON, b.x1 + DEBORD, b.y0 - DEBORD, b.y1 + DEBORD
    return Detail(cotes=(Cote("Membrane", "longueur", (xa, ya, z), (xb, ya, z), AVANT, 34),
                         Cote("Membrane", "largeur", (xb, ya, z), (xb, yb, z), DROITE, 34)),
                  retouches=_membrane_a_plat(modele))


def _d_derouler_membrane(modele):
    b = _Bande1(modele)
    z = b.pl.dessus_rive(b.x1)
    coins = [(b.x0, b.y0, z), (b.x1, b.y0, z), (b.x1, b.y1, z), (b.x0, b.y1, z)]
    return Detail(cotes=(
        Cote("Membrane", "débord côté façade, le même côté arrière", (b.x1 - 60, b.y0 - DEBORD, z),
             (b.x1 - 60, b.y0, z), GAUCHE, 40, True),
        Cote("Membrane", "débord au bout côté pignon technique", (b.x0 - DEBORD_PIGNON, b.y0 + 500, z),
             (b.x0, b.y0 + 500, z)),
        Cote("Membrane", "débord au bout côté fond de l’abri", (b.x1, b.y0 + 30, z),
             (b.x1 + DEBORD, b.y0 + 30, z), SUR, 20, True)),
        loupe=Loupe((b.x1 - 10, b.y0 + 5, z), 330, DESSUS, "Le coin côté façade et fond de l’abri"),
        axes=tuple(zip(coins, coins[1:] + coins[:1])), retouches=_membrane_a_plat(modele, True))


X_COUPE = 420  # du bout pignon, où l’image coupe le bac


def _d_relever_membrane(modele):
    b = _Bande1(modele)
    x = b.x0 + X_COUPE
    z = b.pl.dessus_rive(x)
    yi = b.y0 + b.r + n.MEMBRANE
    return Detail(cotes=(
        Cote("Membrane", "ce qui monte contre la rive", (x, yi, b.pl.dessus_membrane(x)), (x, yi, z), DROITE, 60, True),
        Cote("Membrane", "ce qui couvre son dessus", (x, b.y0, z), (x, b.y0 + b.r, z), SUR, 40, True)),
        retouches=_coupe(modele, x),
        loupe=Loupe((x, b.y0 + 45, z - 15), 220, PIGNON, "La coupe : la membrane passe par-dessus la rive"))


def _d_agrafer_membrane(modele):
    b = _Bande1(modele)
    agrafes = b.points("agrafes", fixations.AGRAFE, "Membrane de bac " + _B1 + "1")
    longue = [p for p in agrafes if abs(p[1] - b.y0 - n.AGRAFE[0]) < 1]
    bout = [p for p in agrafes if abs(p[0] - b.x1 + n.AGRAFE[0]) < 1]
    return Detail(cotes=(
        depuis("Agrafes", "la première, " + BOUT_PIGNON, longue[0], 0, b.x0, AVANT, 34, True),
        entraxe("Agrafes", "de l’une à la suivante", longue[2], longue[3], 0, AVANT, 34),
        depuis("Agrafes", "leur ligne, depuis le bord extérieur de la rive", longue[0], 1, b.y0, GAUCHE, 40, True),
        entraxe("Agrafes", "de l’une à la suivante, sur les rives de bout", bout[2], bout[3], 1, DROITE, 34)),
        lots=("agrafes",), retouches=_membrane_entiere(modele),
        loupe=Loupe((b.x0 + 70, b.y0 + 30, b.pl.dessus_rive(b.x0)), 300))


def _d_inciser_membrane(modele):
    b = _Bande1(modele)
    z = b.pl.dessus_membrane(b.ev.x)
    rayon = n.EVACUATION_PERCAGE / 2
    k = rayon * 0.7071
    centre = (b.ev.x, b.ev.y, z)
    return Detail(cotes=(
        depuis("Croix", "son centre, " + BOUT_PIGNON + " du fond", centre, 0, b.x0, DERRIERE, 95),
        depuis("Croix", "son centre, " + BORD_FACADE + " du fond", centre, 1, b.y0),
        Cote("Croix", "longueur de chaque entaille", (b.ev.x - k, b.ev.y - k, z), (b.ev.x + k, b.ev.y + k, z),
             loupe=True)),
        axes=(((b.ev.x - k, b.ev.y - k, z), (b.ev.x + k, b.ev.y + k, z)),
              ((b.ev.x - k, b.ev.y + k, z), (b.ev.x + k, b.ev.y - k, z))),
        retouches=_membrane_entiere(modele), loupe=Loupe(centre, 200))


def _d_serrer_evacuation(modele):
    b = _Bande1(modele)
    e = b.boite("Évacuation de bac " + _B1 + "1")
    d = n.EVACUATION / 2
    x = b.ev.x + d
    return Detail(cotes=(
        Cote("Évacuation", "sortie sous le fond", (x, b.ev.y, b.pl.dessous_fond(x)), (x, b.ev.y, e.ZMin),
             DROITE, 130, True),
        Cote("Évacuation", "son axe, " + BOUT_PIGNON + " du fond", (b.x0, b.ev.y, e.ZMin),
             (b.ev.x, b.ev.y, e.ZMin), SOUS, 24, True),
        depuis("Évacuation", "son axe, " + BORD_FACADE + " du fond", (b.ev.x, b.ev.y, e.ZMax), 1, b.y0, GAUCHE, 60)),
        loupe=Loupe((b.ev.x + 10, b.ev.y, b.dessus_fond(b.ev.x) - 14), 230, FACADE, "Gros plan, vu de la façade"),
        retouches=_fond(modele))


# --- Les rives -------------------------------------------------------------------------


def _d_couper_rives(modele):
    b = _Bande1(modele)
    zb, zh = b.pl.dessus_bois_rive(b.x0), b.pl.dessus_bois_rive(b.x1)
    return Detail(cotes=(
        Cote("Rive longue", "longueur", (b.x0, b.y0, zb), (b.x1, b.y0, zb), AVANT, 34),
        Cote("Rive de bout", "longueur, entre les deux rives longues", (b.x1 - b.r, b.y0 + b.r, zh),
             (b.x1 - b.r, b.y1 - b.r, zh), GAUCHE, 40)))


def _trous_rives(b, diametre, fait):
    longue = b.points("rives", _VIS_60, _RIVE_LONGUE)
    bout = b.points("rives", _VIS_60, _RIVE_BOUT)
    return (
        Trou("Trous d’une rive longue", _RIVE_LONGUE, diametre, longue, SOUS, (
            depuis("Trous d’une rive longue", "le premier, " + BOUT_PIGNON, longue[0], 0, b.x0, AVANT, 30, True),
            depuis("Trous d’une rive longue", "leur ligne, depuis le bord extérieur de la rive", longue[0], 1,
                    b.y0, DROITE, 50, True)),
            (entraxe("Trous d’une rive longue", "du premier au suivant, et ainsi de suite", longue[2], longue[3],
                      0, AVANT, 34),), fait),
        Trou("Trous d’une rive de bout", _RIVE_BOUT, diametre, bout, SOUS, (
            depuis("Trous d’une rive de bout", "le premier, depuis le bout de la rive", bout[0], 1, b.y0 + b.r,
                    DROITE, 120, True),
            depuis("Trous d’une rive de bout", "leur ligne, depuis le bord extérieur de la rive", bout[0], 0,
                    b.x0, DERRIERE, 26, True)),
            (entraxe("Trous d’une rive de bout", "du premier au suivant, et ainsi de suite", bout[1], bout[2],
                      1, GAUCHE, 34),), fait))


def _d_percer_rives(modele):
    b = _Bande1(modele)
    return Detail(trous=_trous_rives(b, 3, "de part en part"),
                  loupe=Loupe((b.x0 + 130, b.y0 + 55, b.pl.dessus_bois_rive(b.x0)), 460))


def _d_visser_rives(modele):
    b = _Bande1(modele)
    longue = b.points("rives", _VIS_60, _RIVE_LONGUE)
    bout = b.points("rives", _VIS_60, _RIVE_BOUT)
    return Detail(cotes=(
        depuis("Rives longues", "la première vis, " + BOUT_PIGNON, longue[0], 0, b.x0, AVANT, 34),
        entraxe("Rives longues", "d’une vis à la suivante", longue[2], longue[3], 0, AVANT, 34),
        entraxe("Rives de bout", "d’une vis à la suivante", bout[1], bout[2], 1, GAUCHE, 34),
        Cote("Rives de bout", "longueur, entre les deux rives longues", (b.x1, b.y0 + b.r, b.pl.dessus_bois_rive(b.x1)),
             (b.x1, b.y1 - b.r, b.pl.dessus_bois_rive(b.x1)), DROITE, 34)), lots=("rives",))


def _d_essai_eau(modele):
    b = _Bande1(modele)
    centre = (b.ev.x, b.ev.y, b.pl.dessus_membrane(b.ev.x))
    return Detail(cotes=(
        depuis("Évacuation", "son centre, " + BORD_FACADE + " du bac", centre, 1, b.y0, GAUCHE, 70),))


# --- Les cales des paliers ----------------------------------------------------------------

_CALE_EXT, _CALE_FOND = "Cale de palier extérieur 1", "Cale de palier bande 1 1"


def _hauteurs_cale(b, xa, xb, y, loupe=False):
    z = b.pl.assise_palier
    return (Cote("Cale", "longueur", (xa, y, z), (xb, y, z), SUR, 26, loupe),
            Cote("Cale", "hauteur du bout côté pignon technique", (xa, y, b.pl.dessus_rive(xa)), (xa, y, z),
                 GAUCHE, 28, loupe),
            Cote("Cale", "hauteur du bout côté fond de l’abri", (xb, y, b.pl.dessus_rive(xb)), (xb, y, z),
                 DROITE, 28, loupe))


def _d_couper_cales_ext(modele):
    b = _Bande1(modele)
    xa = b.x0 - n.CALE_DEPASSE
    xb = xa + n.CALE_PALIER["extérieur"]
    z = b.pl.assise_palier
    return Detail(cotes=(*_hauteurs_cale(b, xa, xb, b.y0),
                         Cote("Cale", "largeur, celle de la rive", (b.x0 + 40, b.y0, z), (b.x0 + 40, b.y0 + b.r, z),
                              GAUCHE, 130, True)),
                  loupe=Loupe((b.x0 + 55, b.y0 + b.r / 2, z), 200, DESSUS, "La cale, vue de dessus"))


def _d_percer_cales_ext(modele):
    b = _Bande1(modele)
    xa = b.x0 - n.CALE_DEPASSE
    vis = b.points("cales extérieur", _VIS_100, _CALE_EXT)
    paliers = tuple(avec(p, 2, b.pl.assise_palier) for p in b.points("paliers extérieurs", _VIS_100,
                                                                      "Palier extérieur 1"))
    vis = tuple(avec(p, 2, b.pl.assise_palier) for p in vis)
    logement, avant_trou = "Logements des têtes", "Avant-trous du palier"
    return Detail(trous=(
        Trou(logement, _CALE_EXT, 14, vis, SOUS, (
            depuis(logement, "le premier, " + BOUT_PIGNON, vis[0], 0, xa, AVANT, 100),
            depuis(logement, "leur ligne, depuis le bord extérieur", vis[0], 1, b.y0, GAUCHE, 180)),
            (entraxe(logement, "du premier au second", vis[0], vis[1], 0, AVANT, 100),),
            f"{n.CALE_VIS_NOYEE['extérieur']} mm de profondeur, puis Ø 4 de part en part"),
        Trou(avant_trou, _CALE_EXT, 4, paliers, SOUS, (
            depuis(avant_trou, "le premier, " + BOUT_PIGNON, paliers[0], 0, xa, DERRIERE, 95),
            depuis(avant_trou, "leur ligne, depuis le bord extérieur", paliers[1], 1, b.y0, DROITE, 180)),
            (entraxe(avant_trou, "du premier au second", paliers[0], paliers[1], 0, DERRIERE, 95),),
            "de part en part")))


def _d_visser_cales_ext(modele):
    b = _Bande1(modele)
    xa = b.x0 - n.CALE_DEPASSE
    xb = xa + n.CALE_PALIER["extérieur"]
    z = b.pl.assise_palier
    vis = [avec(p, 2, z) for p in b.points("cales extérieur", _VIS_100, _CALE_EXT)]
    return Detail(cotes=(
        Cote("Cale", "ce qu’elle dépasse du bout de la rive", (xa, b.y0, z), (b.x0, b.y0, z), SOUS, 190),
        depuis("Vis", "la première, " + BOUT_PIGNON, vis[0], 0, xa, SUR, 40),
        entraxe("Vis", "de la première à la seconde", vis[0], vis[1], 0, SUR, 40)), lots=("cales extérieur",))


def _bouts_cale_fond(b):
    demi = n.CALE_PALIER["fond"] / 2
    return b.pl.x_fond - demi, b.pl.x_fond + demi


def _d_couper_cales_fond(modele):
    b = _Bande1(modele)
    xa, xb = _bouts_cale_fond(b)
    z = b.pl.assise_palier
    if b.pl.cale_au_fond:
        return Detail(cotes=_hauteurs_cale(b, xa, xb, b.y0))
    return Detail(cotes=(Cote("Entaille", "longueur", (xa, b.y0, z), (xb, b.y0, z), SUR, 26),
                         Cote("Entaille", "de son bout à celui de la rive", (xb, b.y0, z), (b.x1, b.y0, z),
                              SUR, 60)))


def _d_percer_cales_fond(modele):
    b = _Bande1(modele)
    xa, xb = _bouts_cale_fond(b)
    if not b.pl.cale_au_fond:
        return _d_couper_cales_fond(modele)
    vis = b.points("cales fond", _VIS_100, _CALE_FOND)
    objet = "Avant-trou de la cale"
    return Detail(trous=(Trou(objet, _CALE_FOND, 4, vis, SOUS, (
        depuis(objet, BOUT_PIGNON, vis[0], 0, xa, AVANT, 90),
        depuis(objet, "depuis le bord extérieur", vis[0], 1, b.y0, DROITE, 60))),))


def _d_visser_cales_fond(modele):
    b = _Bande1(modele)
    xa, xb = _bouts_cale_fond(b)
    z = b.pl.assise_palier
    return Detail(cotes=(
        Cote("Cale", "longueur" if b.pl.cale_au_fond else "longueur de l’entaille", (xa, b.y0, z), (xb, b.y0, z),
             SUR, 50),
        Cote("Cale" if b.pl.cale_au_fond else "Entaille", "de son bout à celui de la rive", (xb, b.y0, z),
             (b.x1, b.y0, z), SUR, 50)), lots=("cales fond",))


# --- La bande et le rouleau du fond -------------------------------------------------------


def _d_etaler_bande(modele):
    b = _Bande1(modele)
    t = b.boite("Bande du tapis " + _B1 + "1")
    return Detail(cotes=(
        Cote("Bande", "largeur", (t.XMax - 500, t.YMin, t.ZMax), (t.XMax - 500, t.YMax, t.ZMax)),
        Cote("Bande", "de son bord à la face intérieure de la rive", (b.x0 + 900, b.y0 + b.r, t.ZMin),
             (b.x0 + 900, t.YMin, t.ZMin), GAUCHE, 30, True)),
        loupe=Loupe((b.x0 + 900, b.y0 + 35, t.ZMin), 260))


def _d_rouleau_fond(modele):
    b = _Bande1(modele)
    t = b.boite("Bande du tapis " + _B1 + "1")
    bouts = b.points("axes du fond", "AXE-INOX-20", "Rouleau du fond " + _B1 + "1")
    x, z = b.pl.x_fond, b.pl.axe
    dehors = avec(bouts[0], 1, bouts[0][1] - n.AXE_DEPASSE)
    return Detail(cotes=(
        Cote("Rouleau du fond", "longueur du tube", bouts[0], bouts[1], DROITE, 44),
        Cote("Rouleau du fond", "ce que son axe dépasse du tube", dehors, bouts[0], DROITE, 110, True),
        Cote("Bande", "du bord de la bande au bout du tube", bouts[0], (x, t.YMin, z), DROITE, 110, True)),
        lots=("axes du fond",), loupe=Loupe((x, b.y0 + 45, z), 250))


# --- Les paliers et les tendeurs du fond ------------------------------------------------------

_PALIER_FOND, _TENDEUR = "Palier bande 1 1", "Tendeur à vis bande 1 1"


def _d_presenter_paliers(modele):
    b = _Bande1(modele)
    p = b.boite(_PALIER_FOND)
    x, y, z = b.pl.x_fond, b.y0, b.pl.assise_palier
    return Detail(cotes=(
        Cote("Palier", "son axe, depuis le bout du fond", (b.x1, y, z), (x, y, z), AVANT, 40),
        Cote("Palier", "de son bord à celui de la rive, des deux côtés", (p.XMin, b.y0, z), (p.XMin, p.YMin, z),
             GAUCHE, 70)))


_CALE_CAPTEUR = "Cale du capteur 1"


def _d_couper_cale_capteur(modele):
    c = _Bande1(modele).boite(_CALE_CAPTEUR)
    return Detail(cotes=(
        Cote("Cale du capteur", "largeur", (c.XMin, c.YMin, c.ZMin), (c.XMin, c.YMax, c.ZMin), SOUS, 34),
        Cote("Cale du capteur", "épaisseur", (c.XMin, c.YMin, c.ZMin), (c.XMax, c.YMin, c.ZMin), SOUS, 34),
        Cote("Cale du capteur", "hauteur", (c.XMax, c.YMin, c.ZMin), (c.XMax, c.YMin, c.ZMax), DROITE, 34)),
        retouches={"Cale du capteur": _cale_capteur_brute})


def _d_percer_cale_capteur(modele):
    b = _Bande1(modele)
    c = b.boite(_CALE_CAPTEUR)
    gros = tuple((c.XMin, b.y0 + y, b.pl.axe) for y in (b.r / 2, n.CAPTEUR_Y))
    vis = b.points("cale du capteur", _VIS_60, _CALE_CAPTEUR)
    o1, o2 = "Trous de la tige et du capteur", "Avant-trous des vis"
    return Detail(trous=(
        Trou(o1, _CALE_CAPTEUR, 12, gros, DROITE, (
            depuis(o1, "le premier, " + BORD_FACADE, gros[0], 1, c.YMin, SUR, 130),
            depuis(o1, "leur ligne, depuis le bas de la cale", gros[1], 2, c.ZMin, DERRIERE, 70)),
            (entraxe(o1, "du premier au second", gros[0], gros[1], 1, SUR, 130),)),
        Trou(o2, _CALE_CAPTEUR, 3, vis, DROITE, (
            depuis(o2, "le premier, " + BORD_FACADE, vis[0], 1, c.YMin, SOUS, 135),
            depuis(o2, "leur ligne, depuis le bas de la cale", vis[0], 2, c.ZMin, AVANT, 60)),
            (entraxe(o2, "du premier au second", vis[0], vis[1], 1, SOUS, 135),),
            "en biais, à 45° vers le bas, de part en part")))


def _d_visser_cale_capteur(modele):
    b = _Bande1(modele)
    c = b.boite(_CALE_CAPTEUR)
    z = b.pl.dessus_rive(c.XMax)
    vis = b.points("cale du capteur", _VIS_60, _CALE_CAPTEUR)[0]
    return Detail(cotes=(
        Cote("Cale du capteur", "de sa face côté fond au bout de la rive", (c.XMax, b.y0, z), (b.x1, b.y0, z),
             SOUS, 90),
        depuis("Vis", "leur hauteur au-dessus de la rive", vis, 2, b.pl.dessus_rive(c.XMax), GAUCHE, 60)),
        lots=("cale du capteur",))


def _equerre_tendeur(b):
    """Les repères de l’équerre du tendeur : pli, pied, bord extérieur."""
    x = b.pl.x_fond - n.TENDEUR_RECUL
    return x, x - n.TENDEUR_EQUERRE[0], b.y0, b.pl.dessus_rive(x)


def _d_couper_equerres(modele):
    b = _Bande1(modele)
    pli, pied, y, z = _equerre_tendeur(b)
    reste = Part.makeBox(n.TENDEUR_EQUERRE[3], n.TENDEUR_EQUERRE[1], 60 - n.TENDEUR_EQUERRE[2],
                         V(pli - n.TENDEUR_EQUERRE[3], y, z + n.TENDEUR_EQUERRE[2]))
    return Detail(cotes=(
        Cote("Équerre", "aile recoupée, hauteur depuis le dessous", (pli, y, z),
             (pli, y, z + n.TENDEUR_EQUERRE[2]), DROITE, 40),
        Cote("Équerre", "aile à plat, gardée entière", (pied, y, z), (pli, y, z), SOUS, 34)),
        retouches=_seulement(0), decor=(reste,))


def _d_percer_equerres(modele):
    b = _Bande1(modele)
    pli, pied, y, z = _equerre_tendeur(b)
    tige = ((pli, y + b.r / 2, b.pl.axe),)
    vis = b.points("équerres des tendeurs", _VIS_60, _TENDEUR)
    o1, o2 = "Trou de la tige", "Trous des vis"
    return Detail(trous=(
        Trou(o2, _TENDEUR, 5.5, vis, SOUS, (
            depuis(o2, "le premier, depuis le pli", vis[0], 0, pli, DERRIERE, 130),
            depuis(o2, "leur ligne, depuis le bord extérieur", vis[1], 1, y, GAUCHE, 60)),
            (entraxe(o2, "du premier au second", vis[0], vis[1], 0, DERRIERE, 130),), "de part en part"),
        Trou(o1, _TENDEUR, 11, tige, DROITE, (
            depuis(o1, "son centre, depuis le dessous de l’équerre", tige[0], 2, z, AVANT, 80, True),
            depuis(o1, "son centre, depuis le bord extérieur", tige[0], 1, y, SUR, 50, True)), loupe=True)),
        retouches=_seulement(0),
        loupe=Loupe((pli, y + 20, z + 25), 165, PIGNON, "L’aile debout, vue du pignon"))


def _d_visser_equerres(modele):
    b = _Bande1(modele)
    pli, pied, y, z = _equerre_tendeur(b)
    return Detail(cotes=(
        Cote("Équerre", "de l’axe du rouleau à son aile debout", (pli, y, b.pl.axe), (b.pl.x_fond, y, b.pl.axe),
             SUR, 60),), lots=("équerres des tendeurs",), retouches=_seulement(0))


def _d_couper_tiges(modele):
    b = _Bande1(modele)
    t = pieces(modele, (_TENDEUR,))[0].forme.Solids[1].BoundBox
    y, z = t.Center.y, t.ZMin
    return Detail(cotes=(
        Cote("Tige filetée", "longueur", (t.XMin, y, z), (t.XMax, y, z), SOUS, 34),
        Cote("Tige filetée", "diamètre (M10)", (t.XMax, y, t.ZMin), (t.XMax, y, t.ZMax), DROITE, 30)),
        retouches=_seulement(1))


def _d_monter_tiges(modele):
    b = _Bande1(modele)
    t = pieces(modele, (_TENDEUR,))[0].forme.Solids[1].BoundBox
    y, z = t.Center.y, b.pl.axe
    pli = _equerre_tendeur(b)[0]
    return Detail(cotes=(
        Cote("Tige", "longueur, son bout contre le palier", (t.XMin, y, z), (t.XMax, y, z), SUR, 70),
        Cote("Tige", "de l’aile debout au palier", (pli, y, z), (t.XMax, y, z), SUR, 36)),
        lots=("tiges",))


# --- Le rouleau extérieur ----------------------------------------------------------------------


def _d_rouleau_ext(modele):
    b = _Bande1(modele)
    e = b.boite("Rouleau extérieur 1")
    bouts = b.points("axes du rouleau extérieur", "AXE-INOX-20", "Rouleau extérieur 1")
    arriere = (bouts[1][0], e.YMax, bouts[1][2])
    return Detail(cotes=(
        Cote("Rouleau extérieur", "longueur du tube", bouts[0], bouts[1], GAUCHE, 50),
        Cote("Rouleau extérieur", "long bout d’axe, côté arrière, pour le moteur", bouts[1], arriere, GAUCHE, 50),
        depuis("Rouleau extérieur", "son axe, depuis le bout des rives", (b.pl.x_exterieur, b.y0, b.pl.axe), 0,
                b.x0, AVANT, 30, True)), lots=("axes du rouleau extérieur",),
        loupe=Loupe((b.pl.x_exterieur + 40, b.y0 + 25, b.pl.axe), 260))


def _d_visser_paliers_ext(modele):
    b = _Bande1(modele)
    vis = b.points("paliers extérieurs", _VIS_100, "Palier extérieur 1")
    p = b.boite("Palier extérieur 1")
    z = p.ZMax
    return Detail(cotes=(
        Cote("Palier", "son axe, depuis le bout de la rive", (b.x0, b.y0, z), (b.pl.x_exterieur, b.y0, z), AVANT, 60),
        entraxe("Vis", "d’un trou du palier à l’autre", vis[0], vis[1], 0, DERRIERE, 90),
        Cote("Palier", "de son bord à celui de la rive, des deux côtés", (p.XMax, b.y0, z), (p.XMax, p.YMin, z),
             DROITE, 90)), lots=("paliers extérieurs",))


# --- La tension -------------------------------------------------------------------------------------


def _d_tendre(modele):
    b = _Bande1(modele)
    t = b.boite("Bande du tapis " + _B1 + "1")
    bout = b.points("axes du fond", "AXE-INOX-20", "Rouleau du fond " + _B1 + "1")[0]
    return Detail(cotes=(
        Cote("Bande", "du bord de la bande au bout du tube, des deux côtés", bout,
             (bout[0], t.YMin, bout[2]), DROITE, 130),), lots_poses=("tiges",))


def _d_percer_paliers_fond(modele):
    b = _Bande1(modele)
    vis = b.points("paliers du fond", _VIS_100, _PALIER_FOND)
    o = "Avant-trous du palier"
    return Detail(trous=(Trou(o, _PALIER_FOND, 4, vis, SOUS, (
        depuis(o, "le premier, depuis le bout de la rive", vis[1], 0, b.x1, AVANT, 50),
        depuis(o, "leur ligne, depuis le bord extérieur de la rive", vis[1], 1, b.y0, DROITE, 130)),
        (entraxe(o, "du premier au second, par les trous du palier", vis[1], vis[0], 0, AVANT, 50),),
        "jusqu’au tasseau, 90 mm"),), lots_poses=("tiges",))


def _d_visser_paliers_fond(modele):
    b = _Bande1(modele)
    vis = b.points("paliers du fond", _VIS_100, _PALIER_FOND)
    return Detail(cotes=(
        entraxe("Vis", "d’un trou du palier à l’autre", vis[0], vis[1], 0, SUR, 130),
        Cote("Palier", "son axe, depuis le bout du fond (avant la tension)", (b.x1, b.y0, b.pl.assise_palier),
             (b.pl.x_fond, b.y0, b.pl.assise_palier), SOUS, 140)), lots=("paliers du fond",), lots_poses=("tiges",))


# --- Le motoréducteur ---------------------------------------------------------------------------------

_MOTEUR = "Motoréducteur du tapis 1"


def _equerres_moteur(b):
    return [e for e in b.lots["pattes du moteur"] if e.forme is not None]


def _d_percer_equerres_moteur(modele):
    b = _Bande1(modele)
    e = _equerres_moteur(b)[0]
    f = e.forme.BoundBox
    patte = next(p for p in b.points("pattes du moteur", "INOX-TH-M6x20", _MOTEUR))
    patte = avec(patte, 2, f.ZMax)
    vis = [p for p in b.points("équerres du moteur", _VIS_30, "Cale de palier extérieur 2")
           if f.XMin < p[0] < f.XMax]
    o1, o2 = "Trou de la patte", "Trous des vis"
    return Detail(
        trous=(
            Trou(o1, "Équerre du moteur", 6.5, (patte,), SUR, (
                depuis(o1, "son centre, depuis un bord de l’équerre", patte, 0, f.XMin, DERRIERE, 190),
                depuis(o1, "son centre, depuis le pli", patte, 1, f.YMin, GAUCHE, 60))),
            Trou(o2, "Équerre du moteur", 4.5, tuple(vis), AVANT, (
                depuis(o2, "leur ligne, depuis l’autre bord de l’équerre", vis[1], 0, f.XMax, SOUS, 60, True),
                depuis(o2, "le premier, depuis le pli", vis[0], 2, f.ZMax, GAUCHE, 60, True)),
                (entraxe(o2, "du premier au second", vis[0], vis[1], 2, GAUCHE, 60, True),), loupe=True)),
        formes=(e.forme,), loupe=Loupe((f.Center.x, f.YMin, f.ZMax - 30), 190, ARRIERE,
                                       "L’autre aile, vue de l’arrière"))


SOUS_LE_MOTEUR = (-1.0, 1.4, -1.0)


def _d_equerres_sous_moteur(modele):
    b = _Bande1(modele)
    boulons = b.points("pattes du moteur", "INOX-TH-M6x20", _MOTEUR)
    return Detail(cotes=(
        entraxe("Boulons", "d’une patte du réducteur à l’autre", boulons[0], boulons[1], 0, DERRIERE, 80),),
        lots=("pattes du moteur",))


def _d_enfiler_moteur(modele):
    b = _Bande1(modele)
    r2 = b.boite("Rive de bac bande 2 2")
    z = b.pl.axe + n.MOTEUR_AXE
    x = b.pl.x_exterieur
    c = r2.YMax + n.MOTEUR_JEU
    return Detail(cotes=(
        Cote("Réducteur", "de sa face à la rive", (x + 45, r2.YMax, z), (x + 45, c, z), DROITE, 70),
        Cote("Réducteur", "longueur de l’arbre creux, sur le bout d’axe", (x + 50, c, z),
             (x + 50, c + n.MOTEUR_CARTER[1], z), DROITE, 40)), lots_poses=("pattes du moteur",))


def _d_visser_equerres_moteur(modele):
    b = _Bande1(modele)
    vis = b.points("équerres du moteur", _VIS_30, "Cale de palier extérieur 2")
    z = b.pl.assise_palier
    return Detail(cotes=(
        depuis("Vis", "la première ligne, " + BOUT_PIGNON + " de la cale", vis[0], 0, b.x0, SOUS, 120),
        entraxe("Vis", "d’une équerre à l’autre", vis[0], vis[2], 0, SOUS, 120),
        depuis("Vis", "la première, sous le dessus de la cale", vis[2], 2, z, GAUCHE, 150),
        entraxe("Vis", "de la première à la seconde", vis[2], vis[3], 2, GAUCHE, 150)),
        lots=("équerres du moteur",), lots_poses=("pattes du moteur",))


def _d_essai_moteur(modele):
    b = _Bande1(modele)
    t = b.boite("Bande du tapis bande 2 1")
    r2 = b.boite("Rive de bac bande 2 2")
    x = b.x0 + 260
    return Detail(cotes=(
        Cote("Bande", "de son bord à la face intérieure de la rive", (x, t.YMax, t.ZMax),
             (x, r2.YMin, t.ZMax), DROITE, 60),), lots_poses=("pattes du moteur",))


_CAPOT_MOTEUR = "Capot du motoréducteur 1"


def _d_capot_moteur(modele):
    b = _Bande1(modele)
    c = b.boite(_CAPOT_MOTEUR)
    boulons = b.points("pattes du moteur", "INOX-TH-M6x20", _MOTEUR)
    return Detail(cotes=(
        Cote("Capot", "longueur", (c.XMin, c.YMax, c.ZMin), (c.XMax, c.YMax, c.ZMin), SOUS, 40),
        Cote("Capot", "hauteur", (c.XMax, c.YMax, c.ZMin), (c.XMax, c.YMax, c.ZMax), DROITE, 40),
        entraxe("Boulons", "d’une patte à l’autre", boulons[0], boulons[1], 0, AVANT, 40, True)),
        # Les deux vis retirées puis remises : leur tête, sous le petit fond.
        formes=tuple(Part.makeCylinder(5.8, 4, V(p[0], p[1], c.ZMin - 4)) for p in boulons),
        lots_poses=("pattes du moteur",),
        loupe=Loupe((boulons[0][0] + 25, c.Center.y - 20, c.ZMin), 280, SOUS_LE_MOTEUR,
                    "Dessous : les boulons des pattes le tiennent"))


# --- Les racleurs ------------------------------------------------------------------------------------------

_RACLEUR = "Racleur bande 1 1"


def _d_couper_cornieres(modele):
    lame, corniere = _parties_racleur(modele)
    c = corniere.BoundBox
    return Detail(cotes=(
        Cote("Cornière", "longueur, celle de la lame", (c.XMin, c.YMin, c.ZMin), (c.XMin, c.YMax, c.ZMin), SOUS, 34),
        Cote("Cornière", "aile", (c.XMin, c.YMin, c.ZMin), (c.XMax, c.YMin, c.ZMin), SOUS, 26)),
        retouches={"Racleur": lambda p: corniere})


def _trous_lame(b, fait, loupe=True):
    r = b.boite(_RACLEUR)
    sur = _RACLEUR
    lames = b.points("lames", "INOX-ECROU-FREIN-M4", sur)
    charnieres = b.points("charnières", "INOX-ECROU-FREIN-M4", sur)
    o1, o2 = "Trous de la lame et de la cornière", "Trous des charnières"
    return (
        Trou(o1, sur, 4.5, lames, DROITE, (
            depuis(o1, "le premier, depuis le bout", lames[0], 1, r.YMin, SUR, 50, loupe),
            depuis(o1, "leur ligne, depuis le bas", lames[0], 2, r.ZMin, AVANT, 120, loupe)),
            (entraxe(o1, "d’un trou au suivant", lames[2], lames[3], 1, SUR, 50),), fait),
        Trou(o2, sur, 4.5, charnieres, DROITE, (
            depuis(o2, "le premier, depuis le bout", charnieres[0], 1, r.YMin, SOUS, 60, loupe),
            depuis(o2, "leur ligne, depuis le bas", charnieres[1], 2, r.ZMin, DERRIERE, 60, loupe)),
            (entraxe(o2, "entre les deux trous d’une charnière", charnieres[0], charnieres[1], 1, SOUS, 60, loupe),),
            fait))


def _d_percer_racleur(modele):
    b = _Bande1(modele)
    r = b.boite(_RACLEUR)
    return Detail(trous=_trous_lame(b, "de part en part"),
                  loupe=Loupe((r.XMin, r.YMin + 75, r.ZMin + 22), 270))


def _d_percer_ressorts(modele):
    _, corniere = _parties_racleur(modele)
    b = _Bande1(modele)
    c = corniere.BoundBox
    trous = tuple(e.point for e in b.lots["ressorts"] if e.forme is not None and e.sur == _RACLEUR)
    trous = tuple(avec(p, 2, c.ZMin + n.CORNIERE[1]) for p in trous)
    o = "Trous des ressorts"
    return Detail(trous=(Trou(o, _RACLEUR, 5, trous, SOUS, (
        depuis(o, "leur centre, depuis le bout", trous[0], 1, c.YMin, DROITE, 60, True),
        depuis(o, "leur centre, depuis le bord de l’aile", trous[0], 0, c.XMax, SUR, 40, True)),
        (entraxe(o, "d’un trou à l’autre", trous[0], trous[1], 1, GAUCHE, 40),),
        profondeur="de part en part, dans une seule aile", loupe=True),),
        retouches={"Racleur": lambda p: corniere},
        loupe=Loupe((c.Center.x, c.YMin + 32, c.ZMax), 250, DESSUS, "Un bout de la cornière, vu de dessus"))


def _d_boulonner_lame(modele):
    b = _Bande1(modele)
    r = b.boite(_RACLEUR)
    ecrous = b.points("lames", "INOX-ECROU-FREIN-M4", _RACLEUR)
    return Detail(cotes=(
        Cote("Racleur", "longueur", (r.XMin, r.YMin, r.ZMin), (r.XMin, r.YMax, r.ZMin), SOUS, 40),
        depuis("Boulons", "le premier, depuis le bout", ecrous[0], 1, r.YMin, SUR, 60),
        entraxe("Boulons", "d’un boulon au suivant", ecrous[2], ecrous[3], 1, SUR, 60),
        Cote("Cornière", "du bas de la lame à son dessous", (r.XMin, r.YMin, r.ZMin),
             (r.XMin, r.YMin, r.ZMin + n.CORNIERE_BAS), GAUCHE, 30, True)),
        lots=("lames",), loupe=Loupe((b.pl.x_lame + 15, r.YMin, r.ZMin + 35), 260, FACADE,
                                     "Le racleur vu par son bout, la bande à droite"))


def _d_boulonner_charnieres(modele):
    b = _Bande1(modele)
    r = b.boite(_RACLEUR)
    c = [e for e in b.lots["charnières"] if e.forme is not None and e.sur == _RACLEUR]
    p = c[0].point
    demi = n.CHARNIERE[0] / 2
    return Detail(cotes=(
        depuis("Charnière", "son milieu, depuis le bout du racleur", (p[0], p[1], r.ZMin), 1, r.YMin, SUR, 130),
        Cote("Charnière", "de sa broche au bas de la lame", (p[0], p[1] + demi, r.ZMin),
             (p[0], p[1] + demi, p[2]), DERRIERE, 60, True)),
        lots=("charnières",), lots_poses=(), loupe=Loupe((p[0], p[1] + 10, p[2] + 12), 210))


def _d_visser_racleur(modele):
    b = _Bande1(modele)
    vis = b.points("articulation", _VIS_30, _RIVE_BOUT)
    rive = b.boite(_RIVE_BOUT)
    haut = b.pl.dessus_rive(b.x0)
    return Detail(cotes=(
        depuis("Racleur", "le milieu de la charnière, depuis le bout de la rive de bout",
                (b.x0, (vis[0][1] + vis[1][1]) / 2, rive.ZMin), 1, rive.YMin, SOUS, 60),
        depuis("Vis", "leur ligne, sous le dessus de la rive de bout", (b.x0, b.y0 + b.r, vis[0][2]), 2, haut,
                DROITE, 90, True)),
        lots=("articulation",), lots_poses=("charnières", "lames"),
        loupe=Loupe((b.x0 - 5, b.y0 + b.r, haut), 190, FACADE, "La charnière, vue de côté"))


def _d_accrocher_ressorts(modele):
    b = _Bande1(modele)
    vis = b.points("ressorts", _VIS_30, _RIVE_LONGUE)[0]
    ressort = next(e for e in b.lots["ressorts"] if e.forme is not None and e.sur == _RACLEUR)
    flanc = avec(vis, 1, b.y0 + b.r)
    haut = b.pl.dessus_rive(vis[0])
    return Detail(cotes=(
        depuis("Vis du ressort", "depuis le bout de la rive longue", flanc, 0, b.x0, AVANT, 70),
        Cote("Ressort", "longueur tendue, du trou de la cornière à la vis", ressort.point, vis, DERRIERE, 70),
        depuis("Vis du ressort", "sous le dessus de la rive longue", flanc, 2, haut, DROITE, 60, True)),
        lots=("ressorts",), lots_poses=("charnières",),
        loupe=Loupe((vis[0] - 40, b.y0 + b.r, haut), 260, ARRIERE, "La rive longue, vue de l’intérieur"))


def _d_regler_racleur(modele):
    b = _Bande1(modele)
    r = b.boite(_RACLEUR)
    t = b.boite("Bande du tapis " + _B1 + "1")
    x = b.pl.x_lame
    return Detail(cotes=(
        Cote("Lame", "ce qu’elle dépasse de la bande, des deux côtés", (x, r.YMin, r.ZMax), (x, t.YMin, r.ZMax),
             GAUCHE, 110),), lots_poses=("ressorts", "charnières"))


# --- Le capteur ------------------------------------------------------------------------------------------------


def _d_coller_aimant(modele):
    b = _Bande1(modele)
    a = b.points("aimant", "AIMANT-10x3", "Rouleau du fond " + _B1 + "1")[0]
    bout = b.points("axes du fond", "AXE-INOX-20", "Rouleau du fond " + _B1 + "1")[0]
    return Detail(cotes=(
        depuis("Aimant", "son centre, depuis le bord extérieur de la rive", a, 1, b.y0, GAUCHE, 100),
        depuis("Aimant", "son centre, depuis le bout du tube", (b.pl.x_fond + 30, a[1], a[2]), 1, bout[1],
                DROITE, 70)), lots=("aimant",), lots_poses=("tiges",))


def _d_serrer_capteur(modele):
    b = _Bande1(modele)
    c = b.boite("Capteur de rotation 1")
    a = b.points("aimant", "AIMANT-10x3", "Rouleau du fond " + _B1 + "1")[0]
    y, z = c.Center.y, c.Center.z
    return Detail(cotes=(
        Cote("Capteur", "de son bout à l’aimant", (c.XMax, y, z), (a[0] - n.AIMANT[1], y, z), DERRIERE, 60),
        depuis("Capteur", "son axe, depuis le bord extérieur de la rive", (c.XMin, y, z), 1, b.y0, GAUCHE, 60)),
        lots_poses=("aimant", "tiges"))


def _d_essai_capteur(modele):
    b = _Bande1(modele)
    c = b.boite("Capteur de rotation 1")
    a = b.points("aimant", "AIMANT-10x3", "Rouleau du fond " + _B1 + "1")[0]
    z = c.Center.z
    return Detail(cotes=(
        Cote("Capteur", "de son bout à l’aimant, qui passe devant lui", (c.XMax, c.Center.y, z),
             (a[0] - n.AIMANT[1], c.Center.y, z), SUR, 70),), lots_poses=("aimant", "tiges"))


# --- Les cotes que citent les consignes ---------------------------------------------------------------------------


def _cotes_tapis(modele: Modele) -> dict[str, object]:
    """Les cotes que les consignes du tapis citent, lues sur les pièces du
    modèle."""
    b = _Bande1(modele)
    pl = b.pl
    tasseau = pieces(modele, ("Tasseau de bac " + _B1,))[0]
    fond = pieces(modele, ("Fond de bac " + _B1,))[0]
    membrane = pieces(modele, ("Membrane de bac " + _B1,))[0]
    bande = pieces(modele, ("Bande du tapis " + _B1,))[0]
    rouleau = pieces(modele, ("Rouleau du fond " + _B1,))[0]
    rives = sorted(p.longueur_mm for p in pieces(modele, _RIVES_B1))
    exterieur = pieces(modele, ("Rouleau extérieur ",))[0]
    racleur = pieces(modele, ("Racleur " + _B1,))[0]
    capot = b.boite(_CAPOT_MOTEUR)
    largeur = section_largeur(fond.section)
    chute = round(n.PENTE * tasseau.longueur_mm)
    morceaux = [round(w - u) for u, w in n.panneaux_du_fond(fond.longueur_mm)]
    xa, xb = _bouts_cale_fond(b)
    if pl.cale_au_fond:
        cale_fond = ("Scier dans un 45×95 deux cales par bande, aux cotes de l’image : "
                     f"{mm(b.r)} mm de large, {mm(xb - xa)} de long, "
                     f"{mm(pl.assise_palier - pl.dessus_rive(xa))} mm de haut côté pignon technique et "
                     f"{mm(pl.assise_palier - pl.dessus_rive(xb))} côté fond de l’abri.")
        cale_fond_pose = ("Poser une cale au bout de chaque rive longue, le bout haut côté pignon technique, "
                          "et la visser par son avant-trou, la tête au ras du bois.")
        cale_fond_percage = ("Percer chaque cale en son milieu. Un seul trou : les deux vis du palier la "
                             "traverseront aussi.")
    else:
        cale_fond = ("Au fond, la pente a monté les rives jusqu’aux paliers : pas de cale. Scier le dessus "
                     f"de chaque rive longue sur {mm(xb - xa)} mm, de niveau, à la hauteur de la semelle du "
                     "palier.")
        cale_fond_pose = "Pas de cale au fond : ébavurer l’entaille au papier de verre."
        cale_fond_percage = "Pas de cale au fond : rien à percer, passer à l’étape suivante."
    vis_courtes = sum(1 for _, r in n.vis_du_fond(b.longueur) if r == _VIS_30)
    fond_decoupe = " et ".join(f"{largeur} × {m} mm" for m in morceaux)
    if len(morceaux) > 1:
        fond_decoupe += ", la seconde dans la chute ou dans l’autre panneau"
    return {
        "bandes": len(pieces(modele, ("Bande du tapis ",))),
        "tasseaux": len(pieces(modele, ("Tasseau de bac " + _B1,))),
        "tasseaux_total": len(pieces(modele, ("Tasseau de bac ",))),
        "tasseau_long": tasseau.longueur_mm,
        "tasseau_bas": mm(pl.dessous_fond(b.x0) - pl.z_chassis),
        "tasseau_haut": mm(pl.dessous_fond(b.x1) - pl.z_chassis),
        "chute": chute,
        "entraxe": mm(b.tasseaux[1] - b.tasseaux[0]),
        "porte_a_faux": mm(b.boite("Poutre y1").XMin - b.x0),
        "fond_largeur": largeur,
        "fond_long": fond.longueur_mm,
        "fond_decoupe": fond_decoupe,
        "ctbx_decoupe": f"par bande, {fond_decoupe}, bout à bout sur les tasseaux",
        "evacuation": n.EVACUATION,
        "ev_percage": n.EVACUATION_PERCAGE,
        "ev_collerette": n.EVACUATION_COLLERETTE[0],
        "ev_bout": mm(b.ev.x - b.x0),
        "ev_bord": mm(b.ev.y - b.y0),
        "vis_fond_bout": n.VIS_FOND_RETRAIT,
        "vis_pas": n.VIS_PAS,
        "vis_courtes": vis_courtes,
        "vis_rive_bout": n.VIS_RIVE_RETRAIT,
        "membrane_largeur": section_largeur(membrane.section),
        "membrane_long": membrane.longueur_mm,
        "debord": DEBORD,
        "appui_long": round(b.boite(_APPUI_1).YLength),
        "appui_creux": n.APPUI_LOGEMENT[0],
        "appui_noyee": n.APPUI[0] - n.VIS_CHASSIS[1],
        "debord_pignon": DEBORD_PIGNON,
        "retombee": n.RIVE[1] + n.FOND,
        "agrafe_pas": n.AGRAFE[2],
        "agrafe_bord": n.AGRAFE[0],
        "vis_chassis_bois": n.VIS_CHASSIS[1],
        "logement": n.VIS_CHASSIS[2],
        "corniere_bas": n.CORNIERE_BAS,
        "capot_moteur": " × ".join(str(round(v)) for v in (capot.XLength, capot.YMax - capot.YMin, capot.ZLength)),
        "capot_moteur_fond": mm(capot.XMax - pl.x_exterieur + n.MOTEUR_CARTER[0] / 2),
        "rive": b.r,
        "rive_haut": n.RIVE[1],
        "rive_long": rives[-1],
        "rive_court": rives[0],
        "cale_fond": cale_fond,
        "cale_fond_pose": cale_fond_pose,
        "cale_fond_percage": cale_fond_percage,
        "cale_ext_long": n.CALE_PALIER["extérieur"],
        "cale_ext_haut": mm(pl.assise_palier - pl.dessus_rive(b.x0 - n.CALE_DEPASSE)),
        "cale_depasse": n.CALE_DEPASSE,
        "cale_ext_bas": mm(pl.assise_palier - pl.dessus_rive(b.x0 - n.CALE_DEPASSE + n.CALE_PALIER["extérieur"])),
        "cale_noyee": n.CALE_VIS_NOYEE["extérieur"],
        "bande_long": _nombre(bande.longueur_mm / 1000).replace(".", ","),
        "bande_largeur": section_largeur(bande.section),
        "bande_retrait": mm((rouleau.longueur_mm - section_largeur(bande.section)) / 2),
        "bande_rive": n.BANDE_RETRAIT,
        "rouleau_fond": rouleau.longueur_mm,
        "rouleau_ext": exterieur.longueur_mm,
        "axe_depasse": n.AXE_DEPASSE,
        "axe_moteur": n.RIVE[0] + n.MOTEUR_JEU + n.MOTEUR_CARTER[1],
        "moteur_largeur": n.MOTEUR_CARTER[1],
        "moteur_jeu": n.MOTEUR_JEU,
        "palier_fond": mm(b.x1 - pl.x_fond),
        "palier_ext": mm(pl.x_exterieur - b.x0),
        "tendeur_recul": n.TENDEUR_RECUL,
        "tendeur_debout": n.TENDEUR_EQUERRE[2],
        "tendeur_trou": mm(pl.axe - pl.dessus_rive(pl.x_fond - n.TENDEUR_RECUL)),
        "tige": n.TENDEUR_TIGE[1],
        "racleur_long": racleur.longueur_mm,
        "ressort_bout": n.RESSORT_VIS[0],
        "capteur_bord": n.CAPTEUR_Y,
        "capteur_portee": n.CAPTEUR_PORTEE,
        "capteur_cale_ep": n.CAPTEUR_CALE[0],
        "capteur_cale_l": n.CAPTEUR_CALE[1],
        "capteur_cale_haut": mm(b.boite(_CALE_CAPTEUR).ZLength),
    }


# --- Les sous-étapes ------------------------------------------------------------------------------------------------

_TASSEAUX_B1 = ("Tasseau de bac " + _B1,)
_FOND_B1 = ("Fond de bac " + _B1,)
_MEMBRANE_B1 = ("Membrane de bac " + _B1,)
_EVACUATION_B1 = ("Évacuation de bac " + _B1,)
_BANDE_B1 = ("Bande du tapis " + _B1,)
_ROULEAU_FOND_B1 = ("Rouleau du fond " + _B1,)
_CHASSIS = ("Poutre y1", "Poutre y2", "Traverse x1 travée 1", "Traverse x2 travée 1", "Traverse x3 travée 1")
_APPUIS = ("Appui des tasseaux ",)
_BAC_B1 = _MEMBRANE_B1 + _RIVES_B1
_FOND_DE_BANDE = (_RIVE_LONGUE, _RIVE_FOND, "Cale de palier bande 1 1?")
_BOUT_MOTEUR = ("Rouleau extérieur 1", "Palier extérieur 2", "Cale de palier extérieur 2",
                "Rive de bac bande 2 ", "Bande du tapis bande 2 ")

_TX25 = "Visseuse et embout TX25"
_PZ3 = "Visseuse à petite vitesse et embout Pozidriv n° 3"
_TX20 = "Visseuse et embout TX20"
_METRE = "Mètre ruban et crayon"

TAPIS = Guide(
    bloc=n.GROUPE_TAPIS,
    fichier="guide-tapis-et-bacs-de-retention.json",
    prefixe="guide-tapis",
    titre="Tapis et bacs de rétention",
    introduction=(
        "Ce bloc se monte à l’étape « {etape} », plénum encore ouvert par-dessus : les "
        "lisses d’appui sont posées, les lambourdes pas encore. Dans chaque travée du "
        "plénum, entre deux lisses d’appui, on monte d’abord le bac de rétention (une "
        "sécurité qui recueille les gouttes et se vide par son point bas), puis le tapis "
        "par-dessus : la bande en boucle et ses deux rouleaux, le moteur, le racleur et le "
        "capteur. Une sous-étape ne fait qu’une opération. Les consignes valent pour chacune des "
        "{bandes} bandes ; les images montrent la bande 1, côté façade. Toutes les cotes sont "
        "en millimètres, chacune depuis un bord qu’on voit sur l’image. La vignette « Déjà "
        "monté » situe la sous-étape dans le bloc entier."
    ),
    sous_etapes=(
        # --- Les tasseaux
        SousEtape(
            partie="L’appui des tasseaux", operation="couper", pose=False,
            titre="Couper et creuser les appuis",
            consignes=(
                "Côté fond de l’abri, la lisse basse couvre la dernière traverse du châssis : les tasseaux "
                "s’arrêtent juste avant elle. Deux bois vissés contre cette traverse porteront leur bout.",
                "Par travée du châssis, couper dans le 45×95 deux longueurs de {appui_long} mm.",
                "Dans la première seulement, creuser à chaque bout deux logements Ø {appui_creux} : les têtes des "
                "boulons de la traverse s’y noient.",
            ),
            pieces=("Appui des tasseaux ",),
            outils=("Scie à onglet ou scie circulaire", "Perceuse et mèche plate à bois Ø 30", _METRE),
            reglage="Présentée contre la traverse, la première longueur la touche partout.",
            vue=Vue(montrees=(_APPUI_1,), direction=FOND),
            detail=_d_percer_appuis,
        ),
        SousEtape(
            partie="L’appui des tasseaux", operation="fixer",
            titre="Visser les appuis contre la traverse",
            consignes=(
                "Serrer la première longueur contre la face intérieure de la dernière traverse, son dessus au "
                "ras de celui de l’acier. La percer à Ø 6, agrandir l’entrée au Ø {logement} sur {appui_noyee} mm, "
                "et la visser dans l’acier.",
                "Visser la seconde longueur contre la première, dessus au ras aussi, ses vis décalées de celles "
                "du premier rang.",
            ),
            pieces=("Appui des tasseaux ",),
            quincaillerie=(
                Quincaillerie("Vis autoperceuse bois sur acier 5,5×60, du premier bois dans la traverse",
                              fixations.VIS_ACIER, vis_des_appuis(1)),
                Quincaillerie("Vis inox A2 5×60, du second bois dans le premier", _VIS_60, vis_des_appuis(2)),
            ),
            outils=(_PZ3 + ", puis embout TX25", "Serre-joints",
                    "Perceuse, foret à bois Ø 6 et mèche à bois Ø 12"),
            reglage="Une règle posée à cheval sur l’acier et sur les deux bois les touche tous les trois.",
            vue=Vue(montrees=(_APPUI_1, _APPUI_2), contexte=("Poutre y2", "Traverse x3 travée 1"), cadre=(_APPUI_1, _APPUI_2), marge=160,
                    direction=DESSUS),
            detail=_d_visser_appuis,
        ),
        SousEtape(
            partie="Les tasseaux", operation="tracer", pose=False,
            titre="Tracer la pente des tasseaux",
            consignes=(
                "Les tasseaux donnent au bac sa pente : il en faut {tasseaux_total}, dans le 45×95 posé sur "
                "chant. Sur chaque barre, tracer la longueur, {tasseau_long} mm, à l’équerre.",
                "Sur sa face, marquer {tasseau_bas} mm depuis le bas à un bout et {tasseau_haut} mm depuis le "
                "bas à l’autre, et relier les deux marques à la règle.",
            ),
            pieces=("Tasseau de bac ",),
            outils=(_METRE, "Règle de 2 m", "Équerre"),
            reglage="Les deux marques sont mesurées depuis la même face, celle qui reposera sur le châssis.",
            vue=Vue(montrees=("Tasseau de bac bande 1 1",), direction=FACADE),
            detail=_d_tracer_tasseaux,
        ),
        SousEtape(
            partie="Les tasseaux", operation="couper", pose=False,
            titre="Scier les tasseaux le long du trait",
            consignes=(
                "Serrer la barre sur deux tréteaux, la couper à longueur, puis la scier le long du trait en "
                "pente, lame réglée à 50 mm de profondeur. La pièce du bas est le tasseau.",
                "Écrire « pignon » sur le bout mince de chaque tasseau.",
            ),
            pieces=("Tasseau de bac ",),
            outils=("Scie circulaire, lame à bois", "Serre-joints"),
            reglage=(
                "Tous les tasseaux côte à côte sont pareils : une règle posée en travers les touche tous, "
                "à chaque bout."
            ),
            vue=Vue(montrees=("Tasseau de bac bande 1 1",), direction=FACADE),
            detail=_d_scier_tasseaux,
        ),
        SousEtape(
            partie="Les tasseaux", operation="percer", pose=False,
            titre="Percer les tasseaux",
            consignes=(
                "Chaque tasseau se visse au châssis par deux vis : une sur la première traverse, côté pignon "
                "technique, une sur la dernière qui passe sous lui. Marquer les deux trous, au milieu de sa largeur.",
                "Percer à Ø 6 de part en part, puis agrandir le haut du trou au Ø {logement} à la profondeur "
                "dite sur l’image : il doit rester {vis_chassis_bois} mm de bois au plus sous la tête, pour que "
                "la pointe traverse l’acier.",
            ),
            pieces=("Tasseau de bac ",),
            outils=("Perceuse, foret à bois Ø 6 et mèche à bois Ø 12", "Ruban adhésif sur la mèche", _METRE),
            reglage="La tête de la vis disparaît dans son logement : rien ne dépasse du dessus du tasseau.",
            vue=Vue(montrees=("Tasseau de bac bande 1 1",), direction=DESSUS),
            detail=_d_percer_tasseaux,
        ),
        SousEtape(
            partie="Les tasseaux", operation="poser",
            titre="Poser les tasseaux sur le châssis",
            consignes=(
                "Poser à plat les {tasseaux} tasseaux de la bande, dans le sens de la bande, le bout mince "
                "côté pignon technique.",
                "Les espacer de {entraxe} mm d’axe en axe ; le dernier touche la lisse d’appui. Leur bout haut "
                "repose sur l’appui, côté fond de l’abri.",
                "Ils sortent de l’abri par le passage du pignon et dépassent le châssis de "
                "{porte_a_faux} mm : c’est là que le bac se vide, au-dessus de la console.",
            ),
            pieces=("Tasseau de bac ",),
            outils=(_METRE,),
            reglage="Les bouts minces sont alignés : une règle posée contre eux les touche tous.",
            vue=Vue(montrees=_TASSEAUX_B1, contexte=_LISSES + _CHASSIS + _APPUIS, cadre=_TASSEAUX_B1, marge=60,
                    direction=DESSUS),
            detail=_d_poser_tasseaux,
        ),
        SousEtape(
            partie="Les tasseaux", operation="vérifier", pose=False,
            titre="Vérifier la pente",
            consignes=(
                "Poser une règle de 1 m sur un tasseau, dans sa longueur, et le niveau dessus.",
                "Relever le bout de la règle côté pignon technique jusqu’à ce que la bulle soit au milieu, "
                "et mesurer le jour dessous. Recommencer sur chaque tasseau.",
            ),
            pieces=("Tasseau de bac ",),
            outils=("Niveau à bulle", "Règle de 1 m", "Mètre ruban"),
            reglage=(
                "Pente de 2 % vers le pignon technique : 20 mm de jour sous le bout de la règle de 1 m ; sur "
                "toute la longueur, le bout côté pignon est {chute} mm plus bas que celui du fond."
            ),
            vue=Vue(montrees=_TASSEAUX_B1, contexte=_CHASSIS + _APPUIS, cadre=_TASSEAUX_B1, marge=40),
            detail=_d_pente,
        ),
        SousEtape(
            partie="Les tasseaux", operation="fixer", pose=False,
            titre="Visser les tasseaux au châssis",
            consignes=(
                "La pente vérifiée, visser chaque tasseau par ses deux trous dans les traverses d’acier du "
                "châssis. Ces vis percent elles-mêmes l’acier : appuyer fort, à petite vitesse, jusqu’à ce que "
                "la pointe passe.",
                "Reculer d’un tour si la vis force, et ne pas la serrer au-delà du contact : le filet "
                "s’arracherait dans la tôle.",
            ),
            pieces=("Tasseau de bac ",),
            quincaillerie=(Quincaillerie("Vis autoperceuse bois sur acier 5,5×60, deux par tasseau",
                                         fixations.VIS_ACIER, fois(2, _n("Tasseau de bac"))),),
            outils=(_PZ3,),
            reglage="Aucun tasseau ne bouge quand on le pousse du pied, et la pente n’a pas changé.",
            vue=Vue(montrees=_TASSEAUX_B1, contexte=_CHASSIS + _APPUIS, cadre=_TASSEAUX_B1, marge=60, direction=DESSUS),
            detail=_d_visser_tasseaux,
        ),
        # --- Le fond
        SousEtape(
            partie="Le fond", operation="couper", pose=False,
            titre="Débiter le fond",
            consignes=(
                "Scier le fond de chaque bande dans le contreplaqué CTBX 15 mm : {fond_decoupe}.",
                "Scier la belle face dessous, pour ne pas l’éclater.",
            ),
            pieces=("Fond de bac ",),
            outils=("Scie circulaire, lame fine pour contreplaqué", "Règle de guidage", _METRE),
            reglage="Les deux diagonales de chaque panneau sont égales, à 2 mm près : il est d’équerre.",
            vue=Vue(montrees=_FOND_B1, direction=DESSUS),
            detail=_d_couper_fond,
        ),
        SousEtape(
            partie="Le fond", operation="percer", pose=False,
            titre="Percer le trou de l’évacuation",
            consignes=(
                "Tracer le centre du trou à {ev_bout} mm du bout côté pignon technique et à {ev_bord} mm du "
                "bord côté façade.",
                "Percer à la scie cloche Ø {ev_percage}, une cale de bois serrée dessous pour ne pas éclater "
                "le contreplaqué.",
            ),
            pieces=("Fond de bac ",),
            outils=("Perceuse et scie cloche Ø 54", "Serre-joints", _METRE),
            reglage="Le passe-paroi entre dans le trou à la main, sans forcer.",
            vue=Vue(montrees=_FOND_B1, direction=DESSUS),
            detail=_d_percer_fond,
        ),
        SousEtape(
            partie="Le fond", operation="percer", pose=False,
            titre="Creuser le logement de la collerette",
            consignes=(
                "Mesurer l’épaisseur de la collerette du passe-paroi reçu et régler la défonceuse à cette "
                "profondeur.",
                "Sur la face du dessus, creuser autour du trou un logement Ø {ev_collerette}, de même centre : "
                "la collerette s’y noie, sinon l’eau s’arrêterait contre elle.",
            ),
            pieces=("Fond de bac ",),
            outils=("Défonceuse, fraise droite Ø 12 et guide à compas", "Pied à coulisse"),
            reglage="La collerette posée dans son logement est au ras du contreplaqué : une règle passée "
                    "dessus n’accroche rien.",
            vue=Vue(montrees=_FOND_B1, direction=DESSUS),
            detail=_d_logement,
        ),
        SousEtape(
            partie="Le fond", operation="poser",
            titre="Poser le fond sur les tasseaux",
            consignes=(
                "Poser le grand panneau, le trou côté pignon technique et le logement dessus, au ras du bout "
                "mince des tasseaux.",
                "Poser le petit panneau contre lui, bout à bout, jusqu’au bout haut des tasseaux.",
            ),
            pieces=("Fond de bac ",),
            outils=(_METRE,),
            reglage=(
                "Le trou tombe entre deux tasseaux, au-dessus de la console. Appuyé à la main, le fond ne "
                "fléchit nulle part : aucun jour entre lui et un tasseau."
            ),
            vue=Vue(montrees=_FOND_B1, contexte=_LISSES + _CHASSIS, cadre=_FOND_B1, marge=60, direction=DESSUS),
            detail=_d_poser_fond,
        ),
        SousEtape(
            partie="Le fond", operation="fixer", pose=False,
            titre="Visser le fond",
            consignes=(
                "Tracer une ligne au crayon au-dessus de l’axe de chaque tasseau, puis une marque tous les "
                "{vis_pas} mm : la première à {vis_fond_bout} mm du bout côté pignon technique, et à "
                "{vis_fond_bout} mm de chaque côté de la jointure des panneaux.",
                "Visser les {vis_courtes} premières vis de chaque ligne, côté pignon technique, en 4×30 : les "
                "tasseaux y sont trop minces, une vis de 60 ressortirait dessous. Les suivantes en 5×60.",
                "Noyer chaque tête au ras du bois : la membrane passe dessus.",
            ),
            pieces=("Fond de bac ",),
            quincaillerie=(
                Quincaillerie("Vis inox A2 5×60, là où le tasseau est assez haut", _VIS_60, vis_du_fond(_VIS_60)),
                Quincaillerie("Vis inox A2 4×30, au bout bas des tasseaux", _VIS_30, vis_du_fond(_VIS_30)),
            ),
            outils=("Visseuse, embouts TX25 (5×60) et TX20 (4×30)", "Cordeau ou règle de 2 m", _METRE),
            reglage="Aucune tête ne dépasse : la main passée à plat sur le fond n’accroche rien.",
            vue=Vue(montrees=_FOND_B1, direction=DESSUS),
            detail=_d_visser_fond,
        ),
        SousEtape(
            partie="Le fond", operation="présenter", pose=False,
            titre="Présenter l’évacuation",
            consignes=(
                "Descendre le passe-paroi dans le trou par le dessus, sa collerette dans son logement : son "
                "corps sort sous le fond, au-dessus de la console.",
                "Le retirer : il se serre plus tard, par-dessus la membrane.",
            ),
            pieces=("Évacuation de bac ",),
            outils=("Règle",),
            reglage=(
                "La collerette porte à plat au fond de son logement, tout autour du trou, et son dessus est "
                "au ras du contreplaqué. Sinon, reprendre le logement."
            ),
            vue=Vue(montrees=_EVACUATION_B1, contexte=_FOND_B1 + _TASSEAUX_B1, cadre=_EVACUATION_B1, marge=110),
            detail=_d_presenter_evacuation,
        ),
        # --- Les rives
        SousEtape(
            partie="Les rives", operation="couper", pose=False,
            titre="Couper les rives",
            consignes=(
                "Par bande, couper dans le 27×40 deux rives longues de {rive_long} mm et deux rives de bout de "
                "{rive_court} mm. Une rive longue peut se faire en deux morceaux bout à bout.",
            ),
            pieces=("Rive de bac ",),
            outils=("Scie à onglet ou scie égoïne", _METRE, "Équerre"),
            reglage="Les deux rives longues ont la même longueur, à 1 mm près ; les deux rives de bout aussi.",
            vue=Vue(montrees=_RIVES_B1, direction=DESSUS),
            detail=_d_couper_rives,
        ),
        SousEtape(
            partie="Les rives", operation="percer", pose=False,
            titre="Percer les rives",
            consignes=(
                "Tracer une ligne au milieu de la face de {rive} mm de chaque rive, puis une marque à "
                "{vis_rive_bout} mm d’un bout, une tous les {vis_pas} mm, et la dernière à {vis_rive_bout} mm de "
                "l’autre bout.",
                "Percer chaque marque à Ø 3, d’aplomb : sans avant-trou, une rive aussi étroite se fend.",
            ),
            pieces=("Rive de bac ",),
            outils=("Perceuse et foret à bois Ø 3", _METRE),
            reglage="Les trous ressortent au milieu de l’autre face, à 2 mm près.",
            vue=Vue(montrees=_RIVES_B1, direction=DESSUS),
            detail=_d_percer_rives,
        ),
        SousEtape(
            partie="Les rives", operation="fixer",
            titre="Visser les rives",
            consignes=(
                "Poser les rives sur le fond, au ras de ses bords : les deux longues le long de la bande, les "
                "deux de bout entre elles.",
                "Les visser par leurs avant-trous dans le fond et les tasseaux, les têtes au ras du bois : la "
                "membrane passera par-dessus.",
            ),
            pieces=("Rive de bac ",),
            quincaillerie=(Quincaillerie("Vis inox A2 5×60, par les trous des rives", _VIS_60, VIS_RIVES),),
            outils=(_TX25,),
            reglage="Chaque rive touche le fond sur toute sa longueur : une feuille de papier ne passe pas "
                    "dessous.",
            vue=Vue(montrees=_RIVES_B1, contexte=_FOND_B1, direction=DESSUS),
            detail=_d_visser_rives,
        ),
        # --- La membrane, par-dessus les rives, et l’évacuation
        SousEtape(
            partie="La membrane et l’évacuation", operation="couper", pose=False,
            titre="Couper la membrane",
            consignes=(
                "Dérouler l’EPDM au sol, sur une surface propre, et y couper une pièce de {membrane_largeur} × "
                "{membrane_long} mm par bande : le bac, plus {debord} mm de chaque côté, et "
                "{debord_pignon} mm au bout côté pignon technique.",
            ),
            pieces=("Membrane de bac ",),
            outils=("Ciseaux ou cutter", "Règle de 2 m", _METRE),
            reglage="La pièce est d’un seul morceau, sans trou ni pli marqué.",
            vue=Vue(montrees=_MEMBRANE_B1, direction=DESSUS),
            detail=_d_couper_membrane,
        ),
        SousEtape(
            partie="La membrane et l’évacuation", operation="poser",
            titre="Dérouler la membrane par-dessus les rives",
            consignes=(
                "Balayer le bac, abattre d’un coup de papier de verre l’arête du dessus des rives, puis poser la "
                "membrane à plat par-dessus. Les tirets sont le bord du bac, dessous.",
                "La centrer : elle dépasse de {debord} mm de trois côtés, et de {debord_pignon} mm au bout côté "
                "pignon technique.",
            ),
            pieces=("Membrane de bac ",),
            outils=("Balai", "Papier de verre", "Mètre ruban"),
            reglage="Les débords sont ceux de l’image, à 5 mm près.",
            vue=Vue(montrees=_MEMBRANE_B1, contexte=_FOND_B1 + _RIVES_B1, direction=DESSUS),
            detail=_d_derouler_membrane,
        ),
        SousEtape(
            partie="La membrane et l’évacuation", operation="poser", pose=False,
            titre="Plaquer la membrane dans le bac",
            consignes=(
                "Pousser la membrane au fond du bac, bien à plat, puis la plaquer contre la face intérieure des "
                "rives et la rabattre sur leur dessus : le bois est couvert, il ne verra jamais l’eau.",
                "Dans les angles, plier l’excédent en portefeuille, sans jamais couper : une coupe fuirait.",
                "Au bout côté pignon technique, la laisser retomber de {retombee} mm devant la rive et le bord du "
                "fond. L’image montre le bac coupé en travers.",
            ),
            pieces=("Membrane de bac ",),
            outils=("Roulette ou chiffon sec",),
            reglage="La membrane touche le fond et les rives partout : aucun vide derrière elle, aucun pli au "
                    "point bas.",
            vue=Vue(montrees=_MEMBRANE_B1,
                    contexte=_FOND_B1 + (_RIVE_LONGUE, "Rive de bac bande 1 2") + _TASSEAUX_B1, cadre=_EVACUATION_B1,
                    marge=900),
            detail=_d_relever_membrane,
        ),
        SousEtape(
            partie="La membrane et l’évacuation", operation="fixer", pose=False,
            titre="Agrafer la membrane sur les rives",
            consignes=(
                "Agrafer la membrane sur le dessus des rives, tous les {agrafe_pas} mm, à {agrafe_bord} mm de leur "
                "bord extérieur. Commencer au milieu de chaque côté et finir par les angles.",
                "Jamais d’agrafe dans le bac, sur le fond ou contre la face intérieure d’une rive : chaque trou y "
                "fuirait. Sur le dessus des rives, l’eau ne monte pas.",
                "Araser au cutter ce qui dépasse du bord extérieur, sauf au bout côté pignon technique.",
            ),
            pieces=("Membrane de bac ",),
            quincaillerie=(Quincaillerie("Agrafe inox à fil plat, pattes de 10 mm", fixations.AGRAFE,
                                         AGRAFES),),
            outils=("Agrafeuse pour agrafes n° 140", "Cutter", _METRE),
            reglage="Les agrafes sont à plat, sans couper la membrane, et elle ne se décolle pas quand on la tire "
                    "à la main.",
            vue=Vue(montrees=_MEMBRANE_B1, contexte=_RIVES_B1, direction=DESSUS),
            detail=_d_agrafer_membrane,
        ),
        SousEtape(
            partie="La membrane et l’évacuation", operation="couper", pose=False,
            titre="Inciser la membrane au-dessus du trou",
            consignes=(
                "Pousser la membrane du doigt dans le logement de l’évacuation, pour sentir le bord du trou.",
                "L’inciser en croix au milieu du trou, chaque entaille d’un bord à l’autre du trou et pas plus "
                "loin : la collerette doit pincer une membrane entière.",
            ),
            pieces=("Membrane de bac ",),
            outils=("Cutter, lame neuve",),
            reglage="Aucune entaille ne sort du trou : le fond du logement reste couvert tout autour.",
            vue=Vue(montrees=_MEMBRANE_B1, cadre=_EVACUATION_B1, marge=1000, direction=DESSUS),
            detail=_d_inciser_membrane,
        ),
        SousEtape(
            partie="La membrane et l’évacuation", operation="fixer",
            titre="Serrer l’évacuation sur la membrane",
            consignes=(
                "Passer le passe-paroi par-dessus la membrane, à travers la croix, sa collerette dans son "
                "logement.",
                "Dessous, enfiler le joint et visser l’écrou à la main, puis d’un demi-tour à la pince : la "
                "collerette pince la membrane.",
                "Si le passe-paroi reçu descend moins bas que sur le gros plan, coller dessous un bout de tube "
                "Ø {evacuation}.",
            ),
            pieces=("Évacuation de bac ",),
            quincaillerie=(
                Quincaillerie("Écrou et joint du passe-paroi", None, _n("Évacuation de bac"),
                              fournie_avec="Évacuation de bac"),
            ),
            outils=("Pince multiprise, ouverture 80 mm",),
            reglage=(
                "L’entrée de l’évacuation est au ras de la membrane, sans rebord : un doigt passé dessus "
                "n’accroche rien. L’eau ne pourra rester nulle part."
            ),
            vue=Vue(montrees=_EVACUATION_B1, contexte=_FOND_B1 + _TASSEAUX_B1, direction=DESSUS,
                    cadre=_EVACUATION_B1, marge=1400),
            detail=_d_serrer_evacuation,
        ),
        SousEtape(
            partie="La membrane et l’évacuation", operation="vérifier", pose=False,
            titre="Essayer le bac à l’eau",
            consignes=(
                "Poser un récipient sous l’évacuation, puis verser un seau d’eau au bout haut du bac, côté "
                "fond de l’abri.",
                "Suivre l’eau jusqu’au point bas, et regarder sous le bac.",
            ),
            pieces=("Évacuation de bac ",),
            outils=("Seau d’eau", "Lampe"),
            reglage=(
                "L’eau descend jusqu’au point bas et part toute par l’évacuation : aucune flaque ne reste, "
                "aucune goutte ne tombe sous le bac, et le bois des rives est sec."
            ),
            vue=Vue(montrees=_EVACUATION_B1, contexte=_BAC_B1, cadre=_MEMBRANE_B1, marge=10),
            detail=_d_essai_eau,
        ),
        # --- Les cales des paliers
        SousEtape(
            partie="Les cales des paliers", operation="couper", pose=False,
            titre="Scier les cales extérieures",
            consignes=(
                "Une cale met le palier à la hauteur du rouleau. Dans un 45×95, en scier deux : {rive} mm de "
                "large, {cale_ext_long} de long, {cale_ext_haut} mm de haut à un bout et {cale_ext_bas} à "
                "l’autre. Cette différence rattrape la pente du bac.",
                "Écrire « pignon » sur le bout haut.",
            ),
            pieces=("Cale de palier extérieur ",),
            outils=("Scie à onglet ou scie circulaire", "Pied à coulisse", "Équerre"),
            reglage="Posée sur sa rive, le bout haut côté pignon technique, la cale a son dessus de niveau.",
            vue=Vue(montrees=(_CALE_EXT,), direction=FACADE),
            detail=_d_couper_cales_ext,
        ),
        SousEtape(
            partie="Les cales des paliers", operation="percer", pose=False,
            titre="Percer les cales extérieures",
            consignes=(
                "Tout percer sur l’axe de la cale, depuis le dessus.",
                "Aux deux marques des vis de la cale : un logement Ø 14 de {cale_noyee} mm de profondeur, où la "
                "tête se noie, puis un trou Ø 4 jusqu’en bas.",
                "Aux deux marques du palier : un avant-trou Ø 4.",
            ),
            pieces=("Cale de palier extérieur ",),
            outils=("Perceuse, mèche à bois Ø 14 et foret à bois Ø 4", "Ruban adhésif sur la mèche, à 30 mm"),
            reglage="Le palier posé sur la cale a ses deux trous juste au-dessus des avant-trous Ø 4.",
            vue=Vue(montrees=(_CALE_EXT,), direction=DESSUS),
            detail=_d_percer_cales_ext,
        ),
        SousEtape(
            partie="Les cales des paliers", operation="fixer",
            titre="Visser les cales extérieures",
            consignes=(
                "Les poser au bout des deux rives longues extérieures (côté façade de la bande 1, côté arrière "
                "de la dernière bande), le bout haut côté pignon technique, dépassant de {cale_depasse} mm le bout de "
                "la rive. Elles se posent sur la membrane, qu’elles serrent.",
                "Visser les deux vis de chaque cale au fond de leur logement.",
            ),
            pieces=("Cale de palier extérieur ",),
            quincaillerie=(Quincaillerie("Vis inox A2 6×100, deux par cale", _VIS_100,
                                         fois(2, prefixe("Cale de palier extérieur "))),),
            outils=("Visseuse et embout TX25, longueur 100 mm", "Niveau à bulle"),
            reglage=(
                "Le dessus de chaque cale est de niveau dans les deux sens, et les deux cales sont à la même "
                "hauteur : une règle posée de l’une à l’autre est de niveau."
            ),
            vue=Vue(montrees=(_CALE_EXT,), contexte=(_RIVE_LONGUE,) + _FOND_B1 + ("Tasseau de bac bande 1 1",),
                    cadre=(_CALE_EXT,), marge=45, direction=FACADE),
            detail=_d_visser_cales_ext,
        ),
        SousEtape(
            partie="Les cales des paliers", operation="couper", pose=False,
            titre="Scier les cales du fond",
            consignes=("{cale_fond}",),
            pieces=("Cale de palier bande ?",),
            outils=("Scie à onglet ou scie égoïne", "Pied à coulisse"),
            reglage="Les deux assises d’un même rouleau sont de niveau et à la même hauteur.",
            vue=Vue(montrees=("Cale de palier bande 1 1?",), contexte=(_RIVE_LONGUE,),
                    cadre=("Palier bande 1 1",), marge=45, direction=FACADE),
            detail=_d_couper_cales_fond,
        ),
        SousEtape(
            partie="Les cales des paliers", operation="percer", pose=False,
            titre="Percer les cales du fond",
            consignes=("{cale_fond_percage}",),
            pieces=("Cale de palier bande ?",),
            outils=("Perceuse et foret à bois Ø 4",),
            reglage="Le trou est d’aplomb, au milieu de la cale, et le bois n’est pas fendu.",
            vue=Vue(montrees=("Cale de palier bande 1 1?",), contexte=(_RIVE_LONGUE,),
                    cadre=("Palier bande 1 1",), marge=45, direction=DESSUS),
            detail=_d_percer_cales_fond,
        ),
        SousEtape(
            partie="Les cales des paliers", operation="fixer",
            titre="Visser les cales du fond",
            consignes=("{cale_fond_pose}",),
            pieces=("Cale de palier bande ?",),
            quincaillerie=(Quincaillerie("Vis inox A2 6×100, une par cale", _VIS_100,
                                         prefixe("Cale de palier bande ")),),
            outils=(_TX25, "Niveau à bulle"),
            reglage="Une règle posée d’une cale à l’autre, en travers de la bande, est de niveau.",
            vue=Vue(montrees=("Cale de palier bande 1 1?",),
                    contexte=(_RIVE_LONGUE, _RIVE_FOND, "Tasseau de bac bande 1 1") + _FOND_B1,
                    cadre=("Palier bande 1 1",), marge=70, direction=FACADE),
            detail=_d_visser_cales_fond,
        ),
        # --- La bande et le rouleau du fond
        SousEtape(
            partie="La bande et le rouleau du fond", operation="poser",
            titre="Étaler la bande dans le bac",
            consignes=(
                "La bande est une boucle fermée, soudée en usine : elle ne s’ouvre pas. Les rouleaux se "
                "glissent à l’intérieur.",
                "À deux, étaler la boucle ({bande_long} m de développé, {bande_largeur} mm de large) à plat dans "
                "le bac, du fond de l’abri jusqu’au-dessus de la console.",
            ),
            pieces=("Bande du tapis ",),
            outils=("Une deuxième personne", "Mètre ruban"),
            reglage="La bande est à plat, sans vrille, à {bande_rive} mm de la rive de chaque côté.",
            vue=Vue(montrees=_BANDE_B1, contexte=_RIVES_B1, direction=DESSUS),
            detail=_d_etaler_bande,
        ),
        SousEtape(
            partie="La bande et le rouleau du fond", operation="poser",
            titre="Glisser le rouleau du fond dans la boucle",
            consignes=(
                "Glisser le rouleau dans la boucle par le côté, au bout côté fond de l’abri.",
                "Ses deux axes, soudés par le métallier, dépassent de {axe_depasse} mm de part et d’autre.",
            ),
            pieces=("Rouleau du fond ",),
            quincaillerie=(
                Quincaillerie("Axe inox Ø 20, deux, soudés aux bouts du rouleau par le métallier", "AXE-INOX-20",
                              fois(2, _n("Rouleau du fond"))),
            ),
            outils=("Une deuxième personne", "Mètre ruban"),
            reglage="La bande est centrée sur le rouleau : {bande_retrait} mm entre son bord et le bout du "
                    "tube, des deux côtés.",
            vue=Vue(montrees=_ROULEAU_FOND_B1, contexte=_RIVES_B1 + _BANDE_B1, cadre=_ROULEAU_FOND_B1, marge=60,
                    direction=DESSUS),
            detail=_d_rouleau_fond,
        ),
        # --- Les paliers et les tendeurs du fond
        SousEtape(
            partie="Les paliers et les tendeurs du fond", operation="poser",
            titre="Enfiler les paliers du rouleau du fond",
            consignes=(
                "Enfiler un palier sur chaque axe du rouleau et le poser sur sa cale, au milieu de la largeur "
                "de la rive, son axe à {palier_fond} mm du bout du fond.",
                "Ne pas le visser : il doit pouvoir reculer pour tendre la bande.",
            ),
            pieces=("Palier bande ",),
            outils=("Mètre ruban",),
            reglage="Les deux paliers sont à la même distance du bout du fond, à 1 mm près : le rouleau est "
                    "d’équerre à la bande.",
            vue=Vue(montrees=(_PALIER_FOND,), contexte=_FOND_DE_BANDE + _ROULEAU_FOND_B1, cadre=(_PALIER_FOND,),
                    marge=45, direction=DESSUS),
            detail=_d_presenter_paliers,
        ),
        SousEtape(
            partie="Les paliers et les tendeurs du fond", operation="couper", pose=False,
            titre="Scier la cale du capteur",
            consignes=(
                "Une seule cale pour tout le bloc, sur la bande 1, côté façade. La scier dans un 45×95 : "
                "{capteur_cale_l} mm de large, {capteur_cale_ep} d’épaisseur, {capteur_cale_haut} de haut.",
            ),
            pieces=("Cale du capteur ",),
            outils=("Scie à onglet ou scie égoïne", _METRE),
            reglage="La cale tient debout toute seule sur sa petite face : son bas est d’équerre.",
            vue=Vue(montrees=(_CALE_CAPTEUR,)),
            detail=_d_couper_cale_capteur,
        ),
        SousEtape(
            partie="Les paliers et les tendeurs du fond", operation="percer", pose=False,
            titre="Percer la cale du capteur",
            consignes=(
                "Percer d’abord les deux trous Ø 12 : celui côté façade laisse passer la tige du tendeur, "
                "l’autre porte le capteur.",
                "Puis les deux avant-trous Ø 3, sous les premiers, la perceuse penchée à 45° vers le bas.",
            ),
            pieces=("Cale du capteur ",),
            outils=("Perceuse, mèche à bois Ø 12 et foret à bois Ø 3", "Équerre à 45°"),
            reglage="Les avant-trous ressortent par le dessous de la cale, pas par son autre face.",
            vue=Vue(montrees=(_CALE_CAPTEUR,), direction=PIGNON),
            detail=_d_percer_cale_capteur,
        ),
        SousEtape(
            partie="Les paliers et les tendeurs du fond", operation="fixer",
            titre="Visser la cale du capteur sur la rive",
            consignes=(
                "Poser la cale debout sur la rive longue côté façade de la bande 1, au ras du bord extérieur, "
                "ses avant-trous côté pignon technique.",
                "La visser en biais, par ses deux avant-trous. La visser avant l’équerre du tendeur, qui "
                "gênerait la visseuse.",
            ),
            pieces=("Cale du capteur ",),
            quincaillerie=(Quincaillerie("Vis inox A2 5×60, deux en biais", _VIS_60,
                                         fois(2, _n("Cale du capteur"))),),
            outils=(_TX25, "Mètre ruban"),
            reglage="La cale ne bouge pas quand on la pousse du pouce, et son trou côté façade est en face de "
                    "l’axe du rouleau.",
            vue=Vue(montrees=(_CALE_CAPTEUR,), contexte=_FOND_DE_BANDE + (_PALIER_FOND,),
                    cadre=(_CALE_CAPTEUR, _PALIER_FOND), marge=40, direction=FACADE),
            detail=_d_visser_cale_capteur,
        ),
        SousEtape(
            partie="Les paliers et les tendeurs du fond", operation="couper", pose=False,
            titre="Recouper l’aile des équerres",
            consignes=(
                "Sur chaque équerre de tendeur, scier le haut d’une aile à {tendeur_debout} mm, mesurés depuis "
                "le dessous de l’autre aile : plus haute, elle toucherait les lambourdes.",
                "Ébavurer, et passer une couche de galvanisation à froid sur la coupe.",
            ),
            pieces=("Tendeur à vis ",),
            outils=("Scie à métaux", "Lime", "Étau"),
            reglage="L’aile recoupée fait {tendeur_debout} mm aux deux bords, et la coupe ne griffe pas le doigt.",
            vue=Vue(montrees=(_TENDEUR,), direction=FACADE),
            detail=_d_couper_equerres,
        ),
        SousEtape(
            partie="Les paliers et les tendeurs du fond", operation="percer", pose=False,
            titre="Percer les équerres des tendeurs",
            consignes=(
                "Dans l’aile recoupée, percer le trou de la tige, Ø 11, à {tendeur_trou} mm du dessous : la "
                "hauteur de l’axe du rouleau.",
                "Dans l’aile à plat, percer les deux trous des vis, Ø 5,5.",
                "Percer l’autre équerre de la bande en miroir. Si un trou d’origine est déjà à la bonne place, "
                "s’en servir.",
            ),
            pieces=("Tendeur à vis ",),
            outils=("Perceuse, forets à métaux Ø 5,5 et Ø 11", "Pointeau", "Huile de coupe", "Étau"),
            reglage="La tige M10 passe dans le trou de 11 sans forcer.",
            vue=Vue(montrees=(_TENDEUR,), direction=DESSUS),
            detail=_d_percer_equerres,
        ),
        SousEtape(
            partie="Les paliers et les tendeurs du fond", operation="fixer",
            titre="Visser les équerres des tendeurs",
            consignes=(
                "Poser chaque équerre sur sa rive longue, au ras du bord extérieur, son aile debout à "
                "{tendeur_recul} mm de l’axe du rouleau, son aile à plat vers le pignon technique.",
                "La visser par ses deux trous.",
            ),
            pieces=("Tendeur à vis ",),
            quincaillerie=(Quincaillerie("Vis inox A2 5×60, deux par équerre", _VIS_60, fois(2, _n("Tendeur à vis"))),),
            outils=(_TX25, "Mètre ruban"),
            reglage="Le trou de l’aile debout est en face de l’axe du rouleau, et l’aile est d’équerre à la rive.",
            vue=Vue(montrees=(_TENDEUR,),
                    contexte=_FOND_DE_BANDE + (_PALIER_FOND, _CALE_CAPTEUR) + _ROULEAU_FOND_B1,
                    cadre=(_PALIER_FOND, _TENDEUR), marge=40, direction=FACADE),
            detail=_d_visser_equerres,
        ),
        SousEtape(
            partie="Les paliers et les tendeurs du fond", operation="couper", pose=False,
            titre="Couper les tiges filetées",
            consignes=(
                "Visser un écrou sur la barre M10, puis couper un tronçon de {tige} mm par tendeur.",
                "Limer le bout en biais, et dévisser l’écrou : il remet le filet en forme.",
            ),
            pieces=("Tendeur à vis ",),
            outils=("Scie à métaux", "Lime", "Étau"),
            reglage="Un écrou se visse à la main aux deux bouts de chaque tronçon.",
            vue=Vue(montrees=(_TENDEUR,), direction=FACADE),
            detail=_d_couper_tiges,
        ),
        SousEtape(
            partie="Les paliers et les tendeurs du fond", operation="fixer", pose=False,
            titre="Monter les tiges des tendeurs",
            consignes=(
                "Passer la tige dans l’aile debout depuis le pignon technique, en enfilant au passage, de part "
                "et d’autre de l’aile, une rondelle et un écrou : la rondelle contre l’aile.",
                "Côté façade de la bande 1, la tige traverse aussi la cale du capteur.",
                "Avancer la tige jusqu’à toucher le palier, et serrer les écrous à la main.",
            ),
            pieces=("Tendeur à vis ",),
            quincaillerie=(
                Quincaillerie("Tige filetée M10 de 120 mm, une par équerre", "TIGE-FILETEE-M10", _n("Tendeur à vis")),
                Quincaillerie("Écrou M10, deux par tige", "INOX-ECROU-M10", fois(2, _n("Tendeur à vis"))),
                Quincaillerie("Rondelle M10, deux par tige", "INOX-RONDELLE-M10", fois(2, _n("Tendeur à vis"))),
            ),
            outils=("À la main, sans clé",),
            reglage="Le bout de chaque tige touche le milieu du palier, à la hauteur de l’axe.",
            vue=Vue(montrees=(_TENDEUR,), contexte=_FOND_DE_BANDE + (_PALIER_FOND, _CALE_CAPTEUR),
                    cadre=(_PALIER_FOND, _TENDEUR), marge=25, direction=FACADE),
            detail=_d_monter_tiges,
        ),
        # --- Le rouleau extérieur
        SousEtape(
            partie="Le rouleau extérieur", operation="poser",
            titre="Glisser le rouleau extérieur dans les boucles",
            consignes=(
                "Il est commun à toutes les bandes : toutes les boucles doivent être en place avant lui.",
                "Le glisser dans les boucles, au bout côté pignon technique, au-dessus de la console, son long "
                "bout d’axe (Ø 18, pour le moteur) côté arrière.",
            ),
            pieces=("Rouleau extérieur ",),
            quincaillerie=(
                Quincaillerie("Axe inox Ø 20, deux, soudés aux bouts du rouleau par le métallier", "AXE-INOX-20",
                              fois(2, _n("Rouleau extérieur"))),
            ),
            outils=("Une deuxième personne", "Mètre ruban"),
            reglage="Le bout court de l’axe est côté façade, et chaque boucle est à plat sur le rouleau.",
            vue=Vue(montrees=("Rouleau extérieur 1",),
                    contexte=("Rive de bac ", "Bande du tapis ", "Cale de palier extérieur "),
                    cadre=("Rouleau extérieur 1",), marge=500, direction=DESSUS),
            detail=_d_rouleau_ext,
        ),
        SousEtape(
            partie="Le rouleau extérieur", operation="fixer",
            titre="Visser les paliers extérieurs",
            consignes=(
                "Enfiler un palier sur chaque axe et le poser sur sa cale, au milieu de la largeur, son axe à "
                "{palier_ext} mm du bout de la rive.",
                "Le visser par ses deux trous dans les avant-trous de la cale, sans l’écraser : 4,5 N·m au plus.",
            ),
            pieces=("Palier extérieur ",),
            quincaillerie=(Quincaillerie("Vis inox A2 6×100, deux par palier", _VIS_100,
                                         fois(2, prefixe("Palier extérieur "))),),
            outils=("Visseuse réglée à 4 N·m et embout TX25", "Niveau à bulle"),
            reglage="Le rouleau extérieur est de niveau (la bulle au milieu, le niveau posé dessus) et tourne à "
                    "la main sans point dur.",
            vue=Vue(montrees=("Palier extérieur 1",), contexte=(_CALE_EXT, _RIVE_LONGUE, _RIVE_BOUT,
                                                               "Rouleau extérieur 1"),
                    cadre=("Palier extérieur 1", _CALE_EXT), marge=40, direction=DESSUS),
            detail=_d_visser_paliers_ext,
        ),
        # --- La tension
        SousEtape(
            partie="La tension de la bande", operation="régler", pose=False,
            titre="Tendre et centrer les bandes",
            consignes=(
                "Tourner l’écrou qui appuie sur l’aile, côté palier, d’un tour à la fois, un côté puis l’autre : "
                "la tige pousse le palier vers le fond de l’abri et tend la bande.",
                "Faire tourner le rouleau extérieur à la main sur quelques tours et regarder la bande : si elle "
                "dérive vers un côté, serrer d’un quart de tour le tendeur de ce côté, puis recommencer.",
                "Quand elle reste centrée, bloquer l’autre écrou de chaque tige contre l’aile.",
            ),
            pieces=("Tendeur à vis ", "Palier bande ", "Bande du tapis "),
            outils=("Deux clés plates de 17", "Mètre ruban"),
            reglage=(
                "Tension : au milieu, entre les rouleaux, le brin du dessus s’enfonce de 1 à 2 cm sous une main "
                "posée à plat, et ne touche jamais la membrane. Centrage : après dix tours, la bande garde "
                "{bande_retrait} mm de rouleau libre de chaque côté."
            ),
            vue=Vue(montrees=(_TENDEUR, _PALIER_FOND) + _BANDE_B1,
                    contexte=_ROULEAU_FOND_B1 + _FOND_DE_BANDE + (_CALE_CAPTEUR,),
                    cadre=(_TENDEUR, _PALIER_FOND), marge=110, direction=DESSUS),
            detail=_d_tendre,
        ),
        SousEtape(
            partie="La tension de la bande", operation="percer", pose=False,
            titre="Percer sous les paliers du fond",
            consignes=(
                "La bande tendue, percer un avant-trou Ø 4 à travers chacun des deux trous du palier, sans le "
                "déplacer. Les cotes de l’image valent avant la tension : le palier a reculé de quelques mm.",
            ),
            pieces=("Palier bande ",),
            outils=("Perceuse et foret à bois Ø 4, longueur 100 mm",),
            reglage="Le palier n’a pas bougé, et la bande est toujours tendue.",
            vue=Vue(montrees=(_PALIER_FOND,),
                    contexte=_ROULEAU_FOND_B1 + _FOND_DE_BANDE + (_CALE_CAPTEUR, _TENDEUR),
                    cadre=(_PALIER_FOND, _TENDEUR), marge=45, direction=DESSUS),
            detail=_d_percer_paliers_fond,
        ),
        SousEtape(
            partie="La tension de la bande", operation="fixer", pose=False,
            titre="Visser les paliers du fond",
            consignes=(
                "Visser chaque palier par ses deux trous, à travers la cale et la rive, jusque dans le tasseau, "
                "sans l’écraser : 4,5 N·m au plus.",
            ),
            pieces=("Palier bande ",),
            quincaillerie=(Quincaillerie("Vis inox A2 6×100, deux par palier du fond", _VIS_100,
                                         fois(2, prefixe("Palier bande "))),),
            outils=("Visseuse réglée à 4 N·m et embout TX25",),
            reglage="Le rouleau du fond tourne à la main sans point dur, et la bande reste centrée.",
            vue=Vue(montrees=(_PALIER_FOND,),
                    contexte=_ROULEAU_FOND_B1 + _FOND_DE_BANDE + (_CALE_CAPTEUR, _TENDEUR),
                    cadre=(_PALIER_FOND, _TENDEUR), marge=45, direction=FACADE),
            detail=_d_visser_paliers_fond,
        ),
        # --- Le motoréducteur
        SousEtape(
            partie="Le motoréducteur", operation="percer", pose=False,
            titre="Percer les équerres du moteur",
            consignes=(
                "Deux équerres empêcheront le réducteur de tourner avec l’axe. Dans une aile, percer le trou de "
                "la patte, Ø 6,5.",
                "Dans l’autre aile, percer les deux trous des vis, Ø 4,5. Les deux équerres sont pareilles.",
            ),
            pieces=("Motoréducteur du tapis ",),
            outils=("Perceuse, forets à métaux Ø 4,5 et Ø 6,5", "Pointeau", "Huile de coupe", "Étau"),
            reglage="Posées l’une sur l’autre, les deux équerres ont leurs trous en face.",
            vue=Vue(montrees=(), direction=DESSUS),
            detail=_d_percer_equerres_moteur,
        ),
        SousEtape(
            partie="Le motoréducteur", operation="fixer", pose=False,
            titre="Boulonner les équerres sous le réducteur",
            consignes=(
                "À l’établi, plaquer l’aile percée d’un trou sous la patte du réducteur, l’autre aile vers le "
                "bas, du côté par où entrera l’axe. L’image est vue de dessous.",
                "Passer une vis M6 par-dessous dans chaque patte et serrer l’écrou frein dessus.",
            ),
            pieces=("Motoréducteur du tapis ",),
            quincaillerie=(
                Quincaillerie("Équerre galvanisée, deux", fixations.EQUERRE, fois(2, _n("Motoréducteur du tapis"))),
                Quincaillerie("Vis M6×20, une par équerre", "INOX-TH-M6x20", fois(2, _n("Motoréducteur du tapis"))),
                Quincaillerie("Écrou frein M6, un par équerre", "INOX-ECROU-FREIN-M6",
                              fois(2, _n("Motoréducteur du tapis"))),
            ),
            outils=("Deux clés plates de 10",),
            reglage="Les deux ailes debout sont dans le même plan : une règle posée contre elles les touche "
                    "toutes les deux.",
            vue=Vue(montrees=(_MOTEUR,), direction=SOUS_LE_MOTEUR),
            detail=_d_equerres_sous_moteur,
        ),
        SousEtape(
            partie="Le motoréducteur", operation="poser",
            titre="Enfiler le motoréducteur sur l’axe",
            consignes=(
                "Il entraîne le rouleau extérieur, donc toutes les bandes : il se monte au bout de son axe, côté "
                "arrière, après la dernière bande.",
                "Graisser le bout d’axe Ø 18, y poser sa clavette de 6 mm et enfiler dessus l’arbre creux, le "
                "moteur vers l’extérieur, jusqu’à ce que les équerres touchent la cale.",
            ),
            pieces=("Motoréducteur du tapis ",),
            quincaillerie=(
                Quincaillerie("Clavette de 6 mm du bout d’axe", None, _n("Motoréducteur du tapis"),
                              fournie_avec="Rouleau extérieur"),
            ),
            outils=("Graisse", "Maillet en caoutchouc"),
            reglage="Les deux équerres touchent la cale, et {moteur_jeu} mm restent entre le réducteur et la rive.",
            vue=Vue(montrees=(_MOTEUR,), contexte=_BOUT_MOTEUR, cadre=(_MOTEUR,), marge=90, direction=DESSUS),
            detail=_d_enfiler_moteur,
        ),
        SousEtape(
            partie="Le motoréducteur", operation="fixer", pose=False,
            titre="Visser les équerres du moteur sur la cale",
            consignes=(
                "Le moteur n’est pas dessiné sur l’image, pour laisser voir les vis.",
                "Visser chaque équerre par ses deux trous dans le flanc de la cale, en 4×30 et sans avant-trou : "
                "une vis plus longue toucherait le rouleau.",
            ),
            pieces=("Motoréducteur du tapis ",),
            quincaillerie=(Quincaillerie("Vis inox A2 4×30, deux par équerre", _VIS_30,
                                         fois(4, _n("Motoréducteur du tapis"))),),
            outils=(_TX20 + " court",),
            reglage="Le réducteur ne bouge plus quand on le pousse, et le rouleau tourne toujours sans point dur.",
            vue=Vue(montrees=("Cale de palier extérieur 2",), contexte=("Rive de bac bande 2 2", "Palier extérieur 2"),
                    cadre=("Cale de palier extérieur 2", "Palier extérieur 2"), marge=40, direction=ARRIERE),
            detail=_d_visser_equerres_moteur,
        ),
        SousEtape(
            partie="Le motoréducteur", operation="vérifier", pose=False,
            titre="Vérifier le sens de marche",
            consignes=(
                "Brancher le moteur en 24 V au coffret technique, jamais sur le secteur, par un fusible : il "
                "demande 8,4 A.",
                "Le mettre sous tension quelques secondes, les mains loin de la bande.",
            ),
            pieces=("Motoréducteur du tapis ", "Bande du tapis "),
            outils=("Tournevis isolé", "Multimètre"),
            reglage=(
                "Le dessus de la bande avance vers le pignon technique, vers le futur racleur. S’il part dans "
                "l’autre sens, inverser les deux fils du moteur."
            ),
            vue=Vue(montrees=(_MOTEUR, "Bande du tapis bande 2 "), contexte=_BOUT_MOTEUR, cadre=(_MOTEUR,),
                    marge=260),
            detail=_d_essai_moteur,
        ),
        SousEtape(
            partie="Le motoréducteur", operation="fixer",
            titre="Poser le capot du moteur",
            consignes=(
                "Le moteur est donné IP40 : il ne craint pas la poussière grossière, mais rien ne le protège de "
                "la pluie. Le capot est donc obligatoire, il n’est pas un confort.",
                "Retirer les deux vis M6 des pattes. Glisser le capot depuis l’arrière, toit dessus, son petit "
                "fond sous les équerres, et remettre les deux vis par-dessous, à travers lui.",
                "Faire sortir le câble par le dessous, resté ouvert côté moteur, avec une boucle plus basse que "
                "l’entrée : l’eau qui coule le long du câble goutte avant le moteur.",
            ),
            pieces=("Capot du motoréducteur ",),
            outils=("Deux clés plates de 10",),
            reglage="Le capot ne touche pas le moteur et ne vibre pas quand il tourne. Vu de dessus, on ne voit "
                    "plus ni le moteur ni le bout d’axe.",
            vue=Vue(montrees=(_CAPOT_MOTEUR,), contexte=_BOUT_MOTEUR + (_MOTEUR,), cadre=(_CAPOT_MOTEUR,), marge=90,
                    direction=(-1.0, 1.4, 1.0)),
            detail=_d_capot_moteur,
        ),
        # --- Les racleurs
        SousEtape(
            partie="Les racleurs", operation="couper", pose=False,
            titre="Couper les cornières des racleurs",
            consignes=(
                "Couper une longueur de {racleur_long} mm de cornière inox 40×40×4 par bande. Les lames, elles, "
                "sont livrées à cette longueur.",
            ),
            pieces=("Racleur ",),
            quincaillerie=(
                Quincaillerie("Cornière inox 40×40×4, une longueur de lame par racleur (en mètres)",
                              "CORNIERE-INOX-40x40x4", _metres("Racleur")),
            ),
            outils=("Scie à métaux ou meuleuse, disque inox", "Lime", _METRE),
            reglage="La cornière et la lame posées côte à côte ont la même longueur, à 1 mm près.",
            vue=Vue(montrees=(_RACLEUR,)),
            detail=_d_couper_cornieres,
        ),
        SousEtape(
            partie="Les racleurs", operation="percer", pose=False,
            titre="Percer les trous des ressorts",
            consignes=(
                "À chaque bout d’une aile de la cornière, près de son bord, percer un trou Ø 5 : le crochet du "
                "ressort y passera.",
            ),
            pieces=("Racleur ",),
            outils=("Perceuse et foret à métaux Ø 5, au cobalt", "Pointeau", "Huile de coupe"),
            reglage="Les deux trous sont dans la même aile, à la même distance de chaque bout.",
            vue=Vue(montrees=(_RACLEUR,), direction=DESSUS),
            detail=_d_percer_ressorts,
        ),
        SousEtape(
            partie="Les racleurs", operation="percer", pose=False,
            titre="Percer la lame et la cornière",
            consignes=(
                "Serrer la cornière au dos de la lame, leurs bouts au ras : une aile contre la lame, l’autre en "
                "bas, son dessous à {corniere_bas} mm du bas de la lame. Percer la ligne du haut à travers les "
                "deux, à Ø 4,5.",
                "Percer la ligne du bas dans la lame seule : deux trous à chaque bout, pour les charnières, qui se "
                "logent sous la cornière. Présenter la charnière reçue avant de percer : ses entraxes sont à "
                "mesurer.",
            ),
            pieces=("Racleur ",),
            outils=("Perceuse et foret à métaux Ø 4,5, au cobalt", "Serre-joints", "Pointeau", "Huile de coupe"),
            reglage="Une vis M4 passe à la main dans chaque trou.",
            vue=Vue(montrees=(_RACLEUR,), direction=PIGNON),
            detail=_d_percer_racleur,
        ),
        SousEtape(
            partie="Les racleurs", operation="fixer", pose=False,
            titre="Boulonner la lame sur la cornière",
            consignes=(
                "Passer les vis de la ligne du haut, la tête devant, côté lame, l’écrou frein derrière, côté "
                "cornière. Serrer jusqu’à ce que la lame commence à s’écraser, pas plus.",
                "La cornière est derrière, sous le rouleau : devant, la lame est lisse et rien ne retient les "
                "fientes.",
            ),
            pieces=("Racleur ",),
            quincaillerie=(
                Quincaillerie("Vis M4×25 de la lame", "INOX-TH-M4x25", BOULONS_LAMES),
                Quincaillerie("Écrou frein M4, un par vis", "INOX-ECROU-FREIN-M4", BOULONS_LAMES),
            ),
            outils=("Deux clés plates de 7",),
            reglage="La lame est droite : une règle posée sur son bord du haut la touche partout.",
            vue=Vue(montrees=(_RACLEUR,), direction=PIGNON),
            detail=_d_boulonner_lame,
        ),
        SousEtape(
            partie="Les racleurs", operation="fixer", pose=False,
            titre="Boulonner les charnières au dos des lames",
            consignes=(
                "Au dos de la lame, sous la cornière, présenter une charnière à chaque bout : l’aile du haut sur la "
                "lame, l’aile du bas pendante, la broche à l’horizontale.",
                "La boulonner par ses deux trous du haut.",
            ),
            pieces=("Racleur ",),
            quincaillerie=(
                Quincaillerie("Charnière inox 40×40, deux par racleur", "CHARNIERE-INOX-40", fois(2, _n("Racleur"))),
                Quincaillerie("Vis M4×25 des charnières", "INOX-TH-M4x25", BOULONS_CHARNIERES),
                Quincaillerie("Écrou frein M4, un par vis", "INOX-ECROU-FREIN-M4", BOULONS_CHARNIERES),
            ),
            outils=("Deux clés plates de 7",),
            reglage="Les deux ailes du bas pivotent librement, et les deux broches sont sur la même ligne.",
            vue=Vue(montrees=(_RACLEUR,), direction=FOND),
            detail=_d_boulonner_charnieres,
        ),
        SousEtape(
            partie="Les racleurs", operation="fixer",
            titre="Visser les racleurs sur la rive de bout",
            consignes=(
                "Un racleur par bande, dehors, devant le rouleau extérieur : sa lame fait tomber sur la grille "
                "filtrante ce que porte la bande.",
                "Poser l’aile pendante de chaque charnière contre la face de la rive de bout, et la visser par "
                "ses deux trous, sans avant-trou. La pointe peut affleurer derrière la rive : l’eau du bac ne "
                "monte pas jusque-là.",
            ),
            pieces=("Racleur ",),
            quincaillerie=(Quincaillerie("Vis inox A2 4×30, deux par charnière", _VIS_30, fois(4, _n("Racleur"))),),
            outils=(_TX20, "Mètre ruban"),
            reglage="Le racleur bascule librement vers le rouleau. Si une tête de vis touche la rive, en abattre "
                    "l’arête au ciseau à bois.",
            vue=Vue(montrees=(_RACLEUR,), contexte=(_RIVE_BOUT, _RIVE_LONGUE, "Rive de bac bande 1 2") + _FOND_B1,
                    cadre=(_RACLEUR,), marge=60, direction=PIGNON),
            detail=_d_visser_racleur,
        ),
        SousEtape(
            partie="Les racleurs", operation="fixer", pose=False,
            titre="Accrocher les ressorts",
            consignes=(
                "À chaque bout du racleur, planter une vis dans la face intérieure de la rive longue, vers "
                "l’abri, à {ressort_bout} mm du bout : la laisser dépasser de 10 mm.",
                "Accrocher le ressort à cette vis et au trou de la cornière : il passe sous la bande "
                "et tire la lame contre elle. La bande et le rouleau ne sont pas dessinés.",
            ),
            pieces=("Racleur ",),
            quincaillerie=(
                Quincaillerie("Ressort de traction, deux par racleur", "RESSORT-TRACTION-10", fois(2, _n("Racleur"))),
                Quincaillerie("Vis inox A2 4×30, une par ressort", _VIS_30, fois(2, _n("Racleur"))),
            ),
            outils=(_TX20, "Pince à bec"),
            reglage="Les deux ressorts sont tendus de la même longueur et ne touchent ni la bande ni le rouleau.",
            vue=Vue(montrees=(_RACLEUR,), contexte=(_RIVE_LONGUE, _RIVE_BOUT, _CALE_EXT),
                    cadre=(_CALE_EXT,), marge=70, direction=DESSUS),
            detail=_d_accrocher_ressorts,
        ),
        SousEtape(
            partie="Les racleurs", operation="régler", pose=False,
            titre="Régler le plaquage des racleurs",
            consignes=(
                "Faire avancer la bande et regarder la lame : elle doit la toucher partout.",
                "Si elle décolle d’un côté, avancer la vis du ressort de ce côté de 10 mm vers l’abri.",
            ),
            pieces=("Racleur ",),
            outils=("Tournevis TX20", "Une poignée de sciure humide"),
            reglage=(
                "La lame touche la bande sur toute sa largeur, sans la plisser ni la soulever du rouleau. Essai : "
                "une poignée de sciure humide posée sur la bande qui avance tombe toute devant la lame, rien ne "
                "passe dessous et rien ne reste accroché au racleur."
            ),
            vue=Vue(montrees=(_RACLEUR,),
                    contexte=("Rouleau extérieur 1", "Palier extérieur 1", _CALE_EXT) + _BANDE_B1 + _RIVES_B1,
                    cadre=("Palier extérieur 1",), marge=170),
            detail=_d_regler_racleur,
        ),
        # --- Le capteur
        SousEtape(
            partie="Le capteur de rotation", operation="fixer", pose=False,
            titre="Coller l’aimant sur le rouleau du fond",
            consignes=(
                "Dégraisser le bout de rouleau que la bande laisse nu, bande 1, côté façade.",
                "Y coller l’aimant à plat, à {capteur_bord} mm du bord extérieur de la rive. Laisser prendre une "
                "nuit sans faire tourner le rouleau.",
            ),
            pieces=("Rouleau du fond ",),
            quincaillerie=(Quincaillerie("Aimant néodyme Ø 10×3", "AIMANT-10x3", _n("Capteur de rotation")),),
            outils=("Colle époxy bi-composant", "Chiffon et alcool"),
            reglage="L’aimant ne touche pas la bande et ne se décolle pas à l’ongle.",
            vue=Vue(montrees=_ROULEAU_FOND_B1,
                    contexte=_BANDE_B1 + _FOND_DE_BANDE + (_PALIER_FOND, _CALE_CAPTEUR),
                    cadre=(_PALIER_FOND, _CALE_CAPTEUR), marge=45, direction=DESSUS),
            detail=_d_coller_aimant,
        ),
        SousEtape(
            partie="Le capteur de rotation", operation="fixer",
            titre="Serrer le capteur dans sa cale",
            consignes=(
                "Le capteur dit au boîtier que le rouleau du fond tourne : s’il s’arrête alors que le moteur "
                "marche, la bande est bloquée ou patine.",
                "Tourner le rouleau pour amener l’aimant en face de la cale, passer le capteur dans son trou et "
                "régler son bout à {capteur_portee} mm de l’aimant.",
                "Serrer ses deux écrous, un de chaque côté de la cale, puis mener son câble au coffret technique "
                "avec celui du moteur.",
            ),
            pieces=("Capteur de rotation ",),
            quincaillerie=(
                Quincaillerie("Écrous du capteur", None, _n("Capteur de rotation"),
                              fournie_avec="Capteur de rotation"),
            ),
            outils=("Deux clés plates de 17", "Cale d’épaisseur de 4 mm"),
            reglage="La cale d’épaisseur passe juste entre le capteur et l’aimant.",
            vue=Vue(montrees=("Capteur de rotation 1",),
                    contexte=_ROULEAU_FOND_B1 + _FOND_DE_BANDE + (_CALE_CAPTEUR, _PALIER_FOND, _TENDEUR),
                    cadre=("Capteur de rotation 1", _CALE_CAPTEUR), marge=40, direction=DESSUS),
            detail=_d_serrer_capteur,
        ),
        SousEtape(
            partie="Le capteur de rotation", operation="vérifier", pose=False,
            titre="Vérifier que le capteur voit l’aimant",
            consignes=(
                "Alimenter le capteur, puis tourner le rouleau du fond à la main, d’un tour complet.",
            ),
            pieces=("Capteur de rotation ",),
            outils=("Multimètre",),
            reglage="L’aimant passe à {capteur_portee} mm du capteur sans le toucher, et le capteur le voit une "
                    "fois par tour. Sinon, retourner l’aimant ou rapprocher le capteur.",
            vue=Vue(montrees=("Capteur de rotation 1",),
                    contexte=_ROULEAU_FOND_B1 + _FOND_DE_BANDE + (_CALE_CAPTEUR, _PALIER_FOND, _TENDEUR),
                    cadre=("Capteur de rotation 1", _CALE_CAPTEUR), marge=60, direction=COTE_PIGNON),
            detail=_d_essai_capteur,
        ),
    ),
    cotes=_cotes_tapis,
    lots=fixations.tapis,
)
