"""Le guide du Lavage (tickets #48 et #52) : une opération par sous-étape, chaque cote
lue sur le modèle, chaque fixation à sa place.

Comme ceux du Tapis et des Bacs à fientes : les fonctions `_d_…` donnent l’image de
chaque sous-étape (cotes, trous, lots de fixations, gros plan) ; LAVAGE les range dans
l’ordre du montage. Tout ce qui se passe dans le coffret de la nourrice est vu par sa
porte ouverte, depuis l’arrière, sa plaque de montage derrière les organes ; leurs
cotes partent des bords de cette plaque. Les lignes se cotent depuis un mur ou le sol.
"""

from __future__ import annotations

import math

import FreeCAD
import Part

from alektor import abri, fixations, nettoyage as n, pignon
from alektor.chiffrage import _n
from alektor.modele import Modele
from alektor.notice import (ARRIERE, AVANT, COTE_PIGNON, DERRIERE, DESSUS, DROITE, FACADE, FOND, GAUCHE, PIGNON, SOUS, SUR,
                            Cote, Detail, Guide, Loupe, Quincaillerie, SousEtape, Trou, Vue, avec, depuis,
                            entraxe, fois, mm, pieces)

V = FreeCAD.Vector

# Le coffret ouvre vers l’arrière de l’Abri.
PAR_LA_PORTE = (-1.0, 1.4, 1.0)  # depuis l’arrière, à gauche et au-dessus
DU_COTE_DU_PIGNON = (1.0, 1.4, 1.0)  # depuis l’arrière, à droite : le flanc des charnières
DEDANS = (1.0, -1.4, 0.9)  # dans l’Abri, depuis la façade et le fond
# Les deux bouts d’une vue de l’intérieur ; dehors, ce sont ceux de la console.
BOUTS_DEDANS = ("pignon technique", "fond de l’abri")

_COFFRET = ("Coffret de la nourrice ",)
_ARRIVEE = ("Arrivée de la nourrice ",)
_COUDES_ARRIVEE = ("Coude de l’arrivée ",)
_REDUCTEUR = ("Réducteur de pression ",)
_NOURRICE = ("Nourrice ",)
_MANOMETRE = ("Manomètre ",)
_PURGE = ("Robinet de purge ",)
_VANNES = ("Vanne à bille motorisée ",)
_RACCORDS = ("Raccord de la vanne ",)
_SUPPORTS = ("Support des lignes ",)
_SUPPORT = "Support des lignes 1"
_BARDAGE = ("Lame de bardage gauche ",)
_PLATEAU = ("Plateau de console",)
_TECHNIQUE = ("Coffret technique 1",)
_ORGANES = _REDUCTEUR + _NOURRICE + _MANOMETRE + _PURGE + _VANNES

PLAQUE_PIGNON = "depuis le bord de la plaque côté pignon technique"
PLAQUE_BAS = "depuis le bas de la plaque"
DU_SOL = "depuis le sol"
DU_PLANCHER = "depuis le sol de l’abri"
DU_COIN = "depuis l’angle du mur arrière"


def _tube(mur: str, k: int) -> str:
    return f"Ligne de lavage zone {mur} {k}"


def _coude(mur: str, k: int) -> str:
    return f"Coude de la ligne zone {mur} {k}"


class _Bloc:
    """Les repères du bloc (mm du modèle)."""

    def __init__(self, modele: Modele):
        self.modele = modele
        self.imp = abri.Implantation(modele.parametres)
        self.nr = nr = fixations.nourrice(modele)
        self.lots = fixations.lavage(modele)
        self.x0, self.x1, self.y0, self.y1, self.z0, self.z1 = nr.coffret
        self.xc, self.y = nr.x_colonne, nr.y  # l’axe de la colonne
        self.x2 = nr.x + n.VANNES_X["arrière"]  # celui du second départ
        e = n.COFFRET_PAROI
        # Les bords de la plaque de montage, et sa face.
        self.px0, self.px1 = self.x0 + e, self.x1 - e
        self.pz0, self.pz1 = self.z0 + e, self.z1 - e
        self.face = self.y0 + e + n.COFFRET_PLAQUE
        self.corps = self.y1 - n.COFFRET_PORTE - n.COFFRET_JOINT  # la tranche du corps
        self.mur = -abri.EXT  # la face du bardage du pignon technique
        self.coin = self.imp.P + abri.EXT  # celle du bardage du mur arrière
        self.plateau = self.z0 - n.COFFRET_DESSOUS + pignon.MARGE + pignon.BRAS[1] + pignon.REHAUSSE[1] \
            + pignon.PLATEAU

    @property
    def coffret(self):
        return pieces(self.modele, _COFFRET)[0].forme

    def ouvert(self, *plus: tuple[str, object]) -> dict:
        """Le coffret sans sa porte : on travaille dedans."""
        return {"Coffret de la nourrice": lambda p: n.corps_du_coffret(self.nr, p.forme), **dict(plus)}

    @property
    def porte(self) -> tuple:
        return (n.porte_du_coffret(self.nr, self.coffret, ouverte=True),)

    def boite(self, nom: str):
        return pieces(self.modele, (nom,))[0].forme.BoundBox

    def points(self, lot: str, reference: str, sur: str | None = None) -> tuple:
        return tuple(e.point for e in self.lots[lot]
                     if e.reference == reference and (sur is None or e.sur == sur))

    def plaque_x(self, objet, quoi, x, z, recul=26.0, vers=SUR, **options) -> Cote:
        """Une cote de côté, depuis le bord de la plaque côté pignon technique."""
        return Cote(objet, f"{quoi}, {PLAQUE_PIGNON}", (self.px1, self.face, z), (x, self.face, z), vers, recul,
                    **options)

    def plaque_z(self, objet, quoi, z, recul=70.0, vers=GAUCHE, **options) -> Cote:
        """Une hauteur, depuis le bas de la plaque, tirée hors du coffret."""
        x = self.x0 if vers == GAUCHE else self.x1
        return Cote(objet, f"{quoi}, {PLAQUE_BAS}", (x, self.face, self.pz0), (x, self.face, z), vers, recul, **options)

    def ligne(self, mur: str):
        return n.Ligne.depuis(self.imp, mur, self.nr.vannes()[mur])

    def mur_interieur(self, mur: str) -> float:
        return self.imp.yi0 if mur == "façade" else self.imp.yi1


def _boite(x0, x1, y0, y1, z0, z1) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _cm(valeur: float) -> str:
    return str(round(valeur / 10))


def _m(valeur: float) -> str:
    return f"{valeur / 1000:.2f}".replace(".", ",")


def _plaques() -> dict[str, tuple[int, int, int]]:
    """Ce qu’on coupe dans la plaque de PVC : nombre, longueur, largeur."""
    larg, prof, haut = n.COFFRET_NOURRICE
    e = n.COFFRET_PAROI
    corps = prof - n.COFFRET_PORTE - n.COFFRET_JOINT - e
    retour = n.COFFRET_PORTE - e
    return {
        "fond": (1, haut, larg),
        "plaque de montage": (1, haut - 2 * e, larg - 2 * e),
        "côtés": (2, haut, corps),
        "dessus et dessous": (2, larg - 2 * e, corps),
        "porte": (1, haut, larg),
        "longs retours de la porte": (2, haut, retour),
        "courts retours de la porte": (2, larg - 2 * e, retour),
    }


def _cotes_lavage(modele: Modele) -> dict[str, object]:
    """Les cotes que les consignes et les fiches des produits citent, lues sur les pièces
    du modèle et sur le calcul du réglage du réducteur."""
    b = _Bloc(modele)
    p, imp, nr = modele.parametres, b.imp, b.nr
    h = n.hydraulique(p)
    larg, prof, haut = n.COFFRET_NOURRICE
    plaques = _plaques()
    tubes = {mur: pieces(modele, (f"Ligne de lavage zone {mur} ",)) for mur in n.VANNES_X}
    tes = sorted(x.forme.BoundBox.Center.x for x in pieces(modele, ("Té de la buse zone arrière ",)))
    bouchon = b.boite("Bouchon de la ligne zone arrière 1")
    ligne = {mur: b.ligne(mur) for mur in n.VANNES_X}
    support = b.boite(_SUPPORT)
    d_cable, flanc, pas, _ = n.COFFRET_CABLES
    bloc = modele.groupe(n.GROUPE_LAVAGE)
    largeur_s, epaisseur_s, hauteur_s = n.SUPPORT
    return {
        # Le coffret
        "coffret_decoupe": " ; ".join(f"{k} × {a} × {c} mm ({nom})" for nom, (k, a, c) in plaques.items()),
        "coffret_surface": f"{sum(k * a * c for k, a, c in plaques.values()) / 1e6:.2f}".replace(".", ","),
        "ctbx_decoupe": f"{len(pieces(modele, _SUPPORTS))} supports de {largeur_s} × {hauteur_s} mm, dans une "
                        "chute du fond des bacs de rétention",
        "coffret": f"{haut} × {larg} × {prof}",
        "plaque_bord": n.COFFRET_PAROI,
        "joint": n.COFFRET_JOINT,
        "porte": n.COFFRET_PORTE,
        "charniere_bas": n.CHARNIERE_Z[0],
        "charniere_haut": haut - n.CHARNIERE_Z[1],
        "grenouillere": n.GRENOUILLERE_X,
        "cable": d_cable,
        "cable_flanc": flanc - n.COFFRET_PAROI,
        "collier_jonction": n.MAMELON,
        "coffret_mur": n.COFFRET_MUR,
        "coffret_coin": round(b.coin - b.y0),
        "coffret_phe": _cm(b.z0 - p.phe * 1000),
        "coffret_sol": _m(b.z0),
        "equerre_mur": " et ".join(map(str, n.COFFRET_EQUERRE_MUR)),
        "equerre_coffret": " et ".join(map(str, n.COFFRET_EQUERRE_COFFRET)),
        # L’arrivée
        "emboitement": n.EMBOITEMENT,
        "coude_bras": n.COUDE[1],
        "coude_moins": 2 * (n.COUDE[1] - n.EMBOITEMENT),
        "arrivee_long": _m(sum(x.longueur_mm for x in pieces(modele, _ARRIVEE))),
        "arrivee_plateau": round(nr.technique[2] - b.plateau),
        "attaches": len(n.attaches(bloc)),
        # La nourrice
        "nourrice_axe": n.NOURRICE_AXE,
        "nourrice_bord": mm(b.px1 - b.xc),
        "vannes_ecart": n.NOURRICE_ENTRAXE,
        "manometre_sol": _m(b.z0 + n.MANOMETRE_Z),
        "purge_sol": _m(b.z0 + n.PURGE_Z),
        "reglage": f"{h.reglage:.1f}".replace(".", ","),
        "pression_buses": f"{n.PRESSION_BUSES:.1f}".replace(".", ","),
        "montee_bar": f"{h.montee:.2f}".replace(".", ","),
        "tuyau_bar": f"{h.tuyau:.2f}".replace(".", ","),
        "denivele": _m(h.denivele * 1000),
        # Les supports
        "supports": len(pieces(modele, _SUPPORTS)),
        "support_tubes": n.LIGNE_RECUL,
        "support_coin": round(b.coin - support.YMax),
        # Les lignes
        "ligne_arr": _m(sum(x.longueur_mm for x in tubes["arrière"])),
        "ligne_fac": _m(sum(x.longueur_mm for x in tubes["façade"])),
        "ligne_recul": n.LIGNE_RECUL,
        "passage": _cm(abri.LIGNES_LAVAGE_RECUL),
        "passage_arr": _m(ligne["arrière"].chemin[1][2] - imp.sol),
        "passage_fac": _m(ligne["façade"].chemin[1][2] - imp.sol),
        "mur_arr": _m(ligne["arrière"].z_mur - imp.sol),
        "mur_fac": _m(ligne["façade"].z_mur - imp.sol),
        "couloir": _cm(abri.COULOIR),
        "collier": n.COLLIER_PAS // 10,
        "buses": len(pieces(modele, ("Buse 8 VAN ",))),
        "buses_mur": n.BUSES_PAR_MUR,
        "buse_1": round(tes[0] - imp.xi0),
        "buse_pas": round(tes[1] - tes[0]),
        "bouchon_depasse": round(bouchon.XMin - tes[-1]),
        "buse_fac": _m(n.BUSES_DESSOUS["façade"]),
        "buse_arr": _m(n.BUSES_DESSOUS["arrière"]),
        "te_sous": n.TE_BUSE[3],
    }


# --- Le coffret, à l’établi --------------------------------------------------------------


def _a_plat(plaques) -> tuple[tuple, tuple]:
    """Les plaques à couper, posées à plat sur deux rangs : leurs formes et leurs cotes."""
    formes, cotes = [], []
    y = 0.0
    for rang in plaques:
        x, haut = 0.0, max(c for _, (_, _, c) in rang)
        for nom, (combien, a, c) in rang:
            formes.append(_boite(x, x + a, y, y + c, 0, n.COFFRET_PAROI))
            objet = nom[0].upper() + nom[1:] + (f" (× {combien})" if combien > 1 else "")
            cotes += [Cote(objet, "longueur", (x, y, 0), (x + a, y, 0), AVANT, 24),
                      Cote(objet, "largeur", (x + a, y, 0), (x + a, y + c, 0), DROITE, 18)]
            x += a + 190
        y += haut + 150
    return tuple(formes), tuple(cotes)


def _d_couper_corps(modele):
    q = _plaques()
    formes, cotes = _a_plat([[(k, q[k]) for k in ("plaque de montage", "dessus et dessous")],
                             [(k, q[k]) for k in ("fond", "côtés")]])
    return Detail(formes=formes, cotes=cotes, vignette=PAR_LA_PORTE)


def _d_couper_porte(modele):
    q = _plaques()
    formes, cotes = _a_plat([[(k, q[k]) for k in ("longs retours de la porte", "courts retours de la porte")],
                             [("porte", q["porte"])]])
    return Detail(formes=formes, cotes=cotes, vignette=PAR_LA_PORTE)


def _fond_double(b):
    """Le fond et sa plaque de montage, avant le reste du coffret."""
    e = n.COFFRET_PAROI
    return _boite(b.x0, b.x1, b.y0, b.y0 + e, b.z0, b.z1).fuse(
        _boite(b.px0, b.px1, b.y0 + e, b.face, b.pz0, b.pz1))


def _d_coller_plaque(modele):
    b = _Bloc(modele)
    return Detail(retouches={"Coffret de la nourrice": lambda p: _fond_double(b)}, vignette=PAR_LA_PORTE, cotes=(
        Cote("Plaque de montage", "du bord du fond au sien, partout autour", (b.x1, b.face, b.z1),
             (b.px1, b.face, b.z1), SUR, 24, True),
        Cote("Plaque de montage", "du bas du fond au sien", (b.x1, b.face, b.pz1), (b.x1, b.face, b.z1), DROITE, 30, True),
        Cote("Plaque de montage", "largeur", (b.px0, b.face, b.z0), (b.px1, b.face, b.z0), SOUS, 24),
        Cote("Plaque de montage", "hauteur", (b.x0, b.face, b.pz0), (b.x0, b.face, b.pz1), GAUCHE, 40)),
        loupe=Loupe((b.px1, b.face, b.pz1), 90, titre="Gros plan du coin du haut, côté pignon"))


def _d_percer_fond(modele):
    b = _Bloc(modele)
    trous = tuple((b.xc, b.face, b.z0 + h) for h in n.NOURRICE_COLLIERS)
    objet = "Trous des colliers"
    return Detail(formes=(_fond_double(b),), vignette=PAR_LA_PORTE, trous=(
        Trou(objet, "Fond et plaque de montage", n.COLLIER_PERCAGE, trous, AVANT, (
            depuis(objet, "leur ligne, depuis le bord du fond côté pignon technique", trous[0], 0, b.x1, SUR, 60),
            depuis(objet, "le premier, depuis le bas du fond", trous[0], 2, b.z0, GAUCHE, 150)),
            (entraxe(objet, "d’un trou à l’autre", trous[0], trous[1], 2, GAUCHE, 150),),
            "de part en part, la plaque et le fond"),))


def _plaque_horizontale(b, dessus: bool, percee: bool = False):
    z = b.pz1 if dessus else b.z0
    plaque = _boite(b.px0, b.px1, b.y0 + n.COFFRET_PAROI, b.corps, z, z + n.COFFRET_PAROI)
    if percee:
        plaque = plaque.cut([Part.makeCylinder(n.PRESSE_ETOUPE / 2, 100, V(x, b.y, z - 50)) for x in (b.xc, b.x2)])
    return plaque


BORD_FOND = "depuis le bord qui touchera le fond"
BORD_PIGNON = "depuis le bord côté pignon technique"


def _d_percer_dessous(modele):
    b = _Bloc(modele)
    z = b.z0 + n.COFFRET_PAROI
    y0 = b.y0 + n.COFFRET_PAROI
    tube = (b.xc, b.y, z)
    cables = tuple((x, y, z) for x, y in sorted(b.nr.cables()))
    o1, o2 = "Trou de l’arrivée", "Trous des câbles"
    return Detail(formes=(_plaque_horizontale(b, False),), vignette=PAR_LA_PORTE, trous=(
        Trou(o1, "Dessous du coffret", n.PRESSE_ETOUPE, (tube,), SOUS, (
            depuis(o1, BORD_PIGNON, tube, 0, b.px1, DERRIERE, 130),
            depuis(o1, BORD_FOND, tube, 1, y0, DROITE, 90))),
        Trou(o2, "Dessous du coffret", n.COFFRET_CABLES[0], cables, SOUS, (
            depuis(o2, "le premier, depuis le bord opposé au pignon", cables[0], 0, b.px0, AVANT, 110),
            depuis(o2, f"leur ligne, {BORD_FOND}", cables[0], 1, y0, GAUCHE, 70)),
            (entraxe(o2, "d’un trou à l’autre", cables[0], cables[1], 0, AVANT, 110),))))


def _d_percer_dessus(modele):
    b = _Bloc(modele)
    y0 = b.y0 + n.COFFRET_PAROI
    trous = tuple((x, b.y, b.z1) for x in (b.xc, b.x2))
    objet = "Trous des lignes"
    return Detail(formes=(_plaque_horizontale(b, True),), vignette=PAR_LA_PORTE, trous=(
        Trou(objet, "Dessus du coffret", n.PRESSE_ETOUPE, trous, SOUS, (
            depuis(objet, f"le premier, {BORD_PIGNON}", trous[0], 0, b.px1, DERRIERE, 130),
            depuis(objet, f"leur ligne, {BORD_FOND}", trous[0], 1, y0, DROITE, 90)),
            (entraxe(objet, "d’un trou à l’autre", trous[0], trous[1], 0, DERRIERE, 130),)),))


def _d_percer_pour_equerres(modele):
    b = _Bloc(modele)
    y0 = b.y0 + n.COFFRET_PAROI
    trous = tuple(sorted((avec(p, 2, b.z1) for p in b.points("équerres du coffret", fixations.M4) if p[2] > b.z1),
                         reverse=True))
    objet = "Trous de l’équerre"
    return Detail(formes=(_plaque_horizontale(b, True, percee=True),), vignette=PAR_LA_PORTE, trous=(
        Trou(objet, "Dessus et dessous du coffret", n.CHARNIERE_PERCAGE, trous, SOUS, (
            depuis(objet, f"le premier, {BORD_PIGNON}", trous[0], 0, b.px1, AVANT, 62),
            depuis(objet, f"leur ligne, {BORD_FOND}", trous[0], 1, y0, DROITE, 60)),
            (entraxe(objet, "d’un trou à l’autre", trous[0], trous[1], 0, AVANT, 62),)),))


def _d_coller_corps(modele):
    b = _Bloc(modele)
    return Detail(retouches=b.ouvert(), vignette=PAR_LA_PORTE, cotes=(
        Cote("Corps", "hauteur", (b.x0, b.corps, b.z0), (b.x0, b.corps, b.z1), GAUCHE, 40),
        Cote("Corps", "largeur", (b.x0, b.corps, b.z0), (b.x1, b.corps, b.z0), SOUS, 40),
        Cote("Corps", "profondeur", (b.x0, b.y0, b.z1), (b.x0, b.corps, b.z1), SUR, 34)))


def _d_coller_porte(modele):
    b = _Bloc(modele)
    yj = b.corps + n.COFFRET_JOINT
    # Posée devant le corps, retournée : on voit l’intérieur du couvercle.
    return Detail(retouches={"Coffret de la nourrice": lambda p: n.porte_du_coffret(b.nr, p.forme)},
                  vignette=PAR_LA_PORTE, cotes=(
        Cote("Porte", "hauteur", (b.x0, yj, b.z0), (b.x0, yj, b.z1), GAUCHE, 40),
        Cote("Porte", "largeur", (b.x0, yj, b.z0), (b.x1, yj, b.z0), SOUS, 40),
        Cote("Porte", "profondeur, retours compris", (b.x0, yj, b.z1), (b.x0, b.y1, b.z1), SUR, 34)))


def _trous_symetriques(b, lot, garder, sens, face):
    """Les trous de ce lot que garde `garder`, ceux du corps puis ceux de la porte."""
    points = [p for p in b.points(lot, fixations.M4) if garder(p)]
    milieu = b.corps + n.COFFRET_JOINT / 2
    return (tuple(sorted(p for p in points if p[1] < milieu)), tuple(sorted(p for p in points if p[1] > milieu)))


def _d_percer_charnieres(modele):
    b = _Bloc(modele)
    corps, porte = (tuple((b.x1, y, z) for _, y, z in ps)
                    for ps in _trous_symetriques(b, "charnières", lambda p: True, None, None))
    yj = b.corps + n.COFFRET_JOINT
    o1, o2 = "Trous du corps", "Trous de la porte"
    le_long = n.CHARNIERE_TROUS[0]
    return Detail(formes=(n.corps_du_coffret(b.nr, b.coffret), n.porte_du_coffret(b.nr, b.coffret)),
                  vignette=PAR_LA_PORTE, trous=(
        Trou(o1, "Flanc du corps", n.CHARNIERE_PERCAGE, corps, GAUCHE, (
            depuis(o1, "depuis la tranche du corps", corps[0], 1, b.corps, SOUS, 46, True),
            depuis(o1, "le premier, depuis le bas du coffret", corps[0], 2, b.z0, AVANT, 70, True)),
            (entraxe(o1, "les deux d’une charnière", corps[0], corps[1], 2, AVANT, 70, True),
             entraxe(o1, "d’une charnière à l’autre", corps[1], corps[3], 2, AVANT, 180)),
            "à travers la paroi"),
        Trou(o2, "Retour de la porte", n.CHARNIERE_PERCAGE, porte, GAUCHE, (
            depuis(o2, "depuis la tranche du retour", porte[0], 1, yj, SOUS, 46, True),
            depuis(o2, "le premier, depuis le bas du coffret", porte[0], 2, b.z0, DERRIERE, 70, True)),
            (entraxe(o2, "les deux d’une charnière", porte[0], porte[1], 2, DERRIERE, 70, True),),
            "à travers le retour")),
        loupe=Loupe((b.x1, b.corps + 2.5, b.z0 + 38), 220, titre="Gros plan de la charnière du bas"))


def _d_percer_grenouilleres(modele):
    b = _Bloc(modele)
    corps, porte = (tuple((x, y, b.z1) for x, y, _ in ps)
                    for ps in _trous_symetriques(b, "grenouillères", lambda p: p[2] > b.z1, None, None))
    yj = b.corps + n.COFFRET_JOINT
    o1, o2 = "Trous du corps", "Trous de la porte"
    return Detail(formes=(n.corps_du_coffret(b.nr, b.coffret), n.porte_du_coffret(b.nr, b.coffret)),
                  vignette=PAR_LA_PORTE, trous=(
        Trou(o1, "Dessus et dessous du corps", n.CHARNIERE_PERCAGE, corps[::-1], SOUS, (
            depuis(o1, "le premier, depuis la tranche du corps", corps[-1], 1, b.corps, GAUCHE, 66),
            depuis(o1, "leur ligne, depuis le flanc opposé au pignon", corps[-1], 0, b.x0, AVANT, 100)),
            (entraxe(o1, "d’un trou à l’autre", corps[-1], corps[0], 1, GAUCHE, 66),), "à travers la paroi"),
        Trou(o2, "Retours de la porte", n.CHARNIERE_PERCAGE, porte, SOUS, (
            depuis(o2, "le premier, depuis la tranche du retour", porte[0], 1, yj, DROITE, 60),
            depuis(o2, "leur ligne, depuis le flanc opposé au pignon", porte[0], 0, b.x0, DERRIERE, 60)),
            (entraxe(o2, "d’un trou à l’autre", porte[0], porte[1], 1, DROITE, 60),), "à travers le retour")))


def _ferme(b) -> dict:
    """Le coffret et sa porte, séparés par la place du joint."""
    return {"Coffret de la nourrice": lambda p: Part.makeCompound(
        [n.corps_du_coffret(b.nr, p.forme), n.porte_du_coffret(b.nr, p.forme)])}


def _d_charnieres(modele):
    b = _Bloc(modele)
    z1, z2 = (b.z0 + h for h in n.CHARNIERE_Z)
    return Detail(retouches=_ferme(b), vignette=PAR_LA_PORTE, cotes=(
        Cote("Charnière du bas", "son milieu, depuis le bas du coffret", (b.x1, b.y1, b.z0), (b.x1, b.y1, z1), DERRIERE, 50),
        Cote("Charnières", "d’un milieu à l’autre", (b.x1, b.y1, z1), (b.x1, b.y1, z2), DERRIERE, 50),
        Cote("Porte", "du corps à la porte, la place du joint", (b.x1, b.corps, b.z0 + 16),
             (b.x1, b.corps + n.COFFRET_JOINT, b.z0 + 16), SOUS, 20, True)),
        lots=("charnières",),
        loupe=Loupe((b.x1, b.corps + 2.5, b.z0 + 36), 160, titre="Gros plan de la charnière du bas"))


def _d_grenouilleres(modele):
    b = _Bloc(modele)
    yb = b.corps + n.COFFRET_JOINT / 2
    x = b.x0 + n.GRENOUILLERE_X
    return Detail(retouches=_ferme(b), vignette=PAR_LA_PORTE, cotes=(
        Cote("Grenouillère", "son axe, depuis le flanc opposé au pignon", (b.x0, b.y1, b.z1), (x, b.y1, b.z1), DERRIERE, 40),
        Cote("Grenouillère", "son premier trou, depuis la tranche du corps", (x, yb + n.GRENOUILLERE_TROUS[1], b.z1),
             (x, b.corps, b.z1), GAUCHE, 90)),
        lots=("grenouillères",), lots_poses=("charnières",))


def _d_joint(modele):
    b = _Bloc(modele)
    return Detail(retouches=b.ouvert(), vignette=PAR_LA_PORTE, cotes=(
        Cote("Joint", "largeur, recoupé à celle de la tranche", (b.x0, b.corps, b.z1), (b.px0, b.corps, b.z1), SUR, 30, True),
        Cote("Joint", "hauteur du cadre", (b.x0, b.corps, b.z0), (b.x0, b.corps, b.z1), GAUCHE, 40),
        Cote("Joint", "largeur du cadre", (b.x0, b.corps, b.z0), (b.x1, b.corps, b.z0), SOUS, 26)),
        lots=("joint",),
        loupe=Loupe((b.x0 + 10, b.corps, b.z1 - 10), 90, titre="Gros plan du coin opposé au pignon"))


def _d_presse_etoupes(modele):
    b = _Bloc(modele)
    return Detail(retouches=b.ouvert(), decor=b.porte, vignette=PAR_LA_PORTE, cotes=(
        b.plaque_x("Presse-étoupe de l’arrivée", "son axe", b.xc, b.z0, 60, SOUS),
        b.plaque_x("Presse-étoupe de la façade", "son axe", b.xc, b.z1, 54),
        Cote("Presse-étoupes des lignes", "d’axe en axe", (b.xc, b.y, b.z1), (b.x2, b.y, b.z1), SUR, 54)),
        lots=("presse-étoupes",), lots_poses=("joint", "grenouillères"))


def _d_colliers(modele):
    b = _Bloc(modele)
    h1, h2 = (b.z0 + h for h in n.NOURRICE_COLLIERS)
    x = b.xc

    def coupe(p):
        """Le coffret ouvert, une fenêtre dans son flanc opposé au pignon : le gros plan
        regarde par elle."""
        return n.corps_du_coffret(b.nr, p.forme).cut(_boite(b.x0, b.px0, b.face, b.corps, h1 - 60, h2 + 60))

    return Detail(retouches={"Coffret de la nourrice": coupe}, decor=b.porte, vignette=PAR_LA_PORTE, cotes=(
        b.plaque_z("Collier du bas", "son axe", h1, 60),
        Cote("Colliers", "d’un collier à l’autre", (b.x0, b.face, h1), (b.x0, b.face, h2), GAUCHE, 60),
        b.plaque_x("Colliers", "leur axe", x, b.z0, 50, SOUS),
        Cote("Collier", "de la plaque à l’axe du tube serré", (b.x0, b.face, h2), (b.x0, b.y, h2), SUR, 20, True)),
        lots=("colliers de la nourrice",), lots_poses=("presse-étoupes",),
        loupe=Loupe((x, b.y0 + 40, (h1 + h2) / 2), 240, PIGNON, "Gros plan, coupé, vu du côté opposé au pignon"))


def _d_fermeture(modele):
    b = _Bloc(modele)
    return Detail(retouches=_ferme(b), lots_poses=("charnières", "grenouillères", "joint", "presse-étoupes"),
                  vignette=PAR_LA_PORTE)


# --- Le coffret sur le mur ------------------------------------------------------------------


def _sol(b, y0=None) -> tuple:
    """Un bout de terrain, d’où partent les hauteurs."""
    return (_boite(b.mur - 220, b.mur, b.coin - 620 if y0 is None else y0, b.coin, -8, 0),)


def _d_tracer_coffret(modele):
    b = _Bloc(modele)
    x = b.mur
    return Detail(decor=_sol(b), vignette=PAR_LA_PORTE, cotes=(
        Cote("Trait du dessous", DU_SOL, (x, b.y0, 0), (x, b.y0, b.z0), AVANT, 50),
        Cote("Trait du dos", DU_COIN, (x, b.coin, b.z1), (x, b.y0, b.z1), SUR, 34),
        Cote("Trait du dessus", "depuis celui du dessous", (x, b.y0, b.z0), (x, b.y0, b.z1), AVANT, 50)),
        axes=(((x, b.y0 - 60, b.z0), (x, b.coin, b.z0)), ((x, b.y0 - 60, b.z1), (x, b.coin, b.z1)),
              ((x, b.y0, b.z0 - 60), (x, b.y0, b.z1 + 60))))


def _d_percer_equerres(modele):
    b = _Bloc(modele)
    forme = fixations.equerre_du_coffret(b.nr, b.z1, 1)
    e = forme.BoundBox
    mur = tuple(sorted(p for p in b.points("vis du coffret", fixations.VIS_100) if p[2] > b.z1))
    coffret = tuple(sorted((p for p in b.points("équerres du coffret", fixations.M4) if p[2] > b.z1), reverse=True))
    o1, o2 = "Trous de l’aile du mur", "Trous de l’aile du coffret"
    return Detail(formes=(forme,), vignette=PAR_LA_PORTE, trous=(
        Trou(o1, "Équerre", 6.5, mur, DROITE, (
            depuis(o1, "le premier, depuis le dos de l’autre aile", mur[0], 2, e.ZMin, DERRIERE, 120),
            depuis(o1, "leur ligne, depuis le bord de l’équerre", mur[0], 1, e.YMin, SUR, 130)),
            (entraxe(o1, "d’un trou à l’autre", mur[0], mur[1], 2, DERRIERE, 120),)),
        Trou(o2, "Équerre", n.CHARNIERE_PERCAGE, coffret, SOUS, (
            depuis(o2, "le premier, depuis le dos de l’autre aile", coffret[0], 0, e.XMax, AVANT, 150),
            depuis(o2, "leur ligne, depuis le bord de l’équerre", coffret[0], 1, e.YMin, GAUCHE, 130)),
            (entraxe(o2, "d’un trou à l’autre", coffret[0], coffret[1], 0, AVANT, 150),))))


def _d_equerres_coffret(modele):
    b = _Bloc(modele)
    vis = max((p for p in b.points("équerres du coffret", fixations.M4) if p[2] > b.z1))
    return Detail(retouches=b.ouvert(), decor=b.porte, vignette=PAR_LA_PORTE, cotes=(
        Cote("Aile du mur", "son dos, au-delà du flanc du coffret", (b.x1, b.y1, b.z1 + 30), (b.mur, b.y1, b.z1 + 30),
             SUR, 46, True),
        Cote("Vis", "la première, depuis le dos de l’aile du mur", (b.mur, b.y0, b.z1), (vis[0], b.y0, b.z1), SUR, 52),
        Cote("Coffret", "d’une équerre à l’autre", (b.x0, b.y0, b.z0), (b.x0, b.y0, b.z1), GAUCHE, 40)),
        lots=("équerres du coffret",), lots_poses=("presse-étoupes",),
        loupe=Loupe((b.x1 - 12, b.y0, b.z1 + 22), 190, titre="Gros plan de l’équerre du dessus"))


def _d_percer_mur(modele):
    b = _Bloc(modele)
    trous = tuple(sorted((b.mur, y, z) for _, y, z in b.points("vis du coffret", fixations.VIS_100)))
    objet = "Avant-trous du mur"
    return Detail(decor=_sol(b), vignette=PAR_LA_PORTE, lots_poses=("équerres du coffret",), trous=(
        Trou(objet, "Bardage et ossature du pignon", 4, trous, DROITE, (
            depuis(objet, f"le premier, {DU_SOL}", trous[0], 2, 0, AVANT, 60),
            depuis(objet, f"leur ligne, {DU_COIN}", trous[-1], 1, b.coin, SUR, 34)),
            (entraxe(objet, "les deux d’une équerre", trous[0], trous[1], 2, DERRIERE, 60, True),
             entraxe(objet, "d’une équerre à l’autre", trous[1], trous[2], 2, AVANT, 60)),
            "90 mm, par les trous des équerres"),),
        loupe=Loupe((b.mur, trous[0][1], (trous[0][2] + trous[1][2]) / 2), 200, titre="Gros plan de l’équerre du bas"))


def _d_visser_coffret(modele):
    b = _Bloc(modele)
    return Detail(decor=_sol(b), vignette=PAR_LA_PORTE, lots=("vis du coffret",), lots_poses=("équerres du coffret",),
                  cotes=(
        Cote("Coffret", f"son dessous, {DU_SOL}", (b.mur, b.y0, 0), (b.mur, b.y0, b.z0), AVANT, 60),
        Cote("Coffret", f"son dos, {DU_COIN}", (b.mur, b.coin, b.z1), (b.mur, b.y0, b.z1), SUR, 46),
        Cote("Coffret", "du bardage à son flanc", (b.mur, b.y1, b.z1 - 8), (b.x1, b.y1, b.z1 - 8), SOUS, 14, True)),
        loupe=Loupe((b.x1 - 14, b.y1, b.z1 + 16), 200, ARRIERE, "Gros plan du haut, vu de l’arrière"))


# --- L’arrivée d’eau ---------------------------------------------------------------------------


def _longueur(b, nom, vers, recul=24.0, objet=None, **options) -> Cote:
    """La longueur à couper d’un tube."""
    e = b.boite(nom)
    c = e.Center
    axe = max(range(3), key=lambda k: (e.XLength, e.YLength, e.ZLength)[k])
    milieu = (c.x, c.y, c.z)
    return Cote(objet or f"Tube {nom.rsplit(' ', 1)[1]}", "longueur à couper",
                avec(milieu, axe, (e.XMin, e.YMin, e.ZMin)[axe]), avec(milieu, axe, (e.XMax, e.YMax, e.ZMax)[axe]),
                vers, recul, **options)


def _d_couper_arrivee(modele):
    b = _Bloc(modele)
    a = "Arrivée de la nourrice "
    return Detail(vignette=PAR_LA_PORTE, cotes=(
        _longueur(b, a + "1", GAUCHE, 40), _longueur(b, a + "2", DERRIERE, 40), _longueur(b, a + "3", DROITE, 40)))


def _d_premier_tube(modele):
    b = _Bloc(modele)
    xt, yt, za = b.nr.technique
    t = b.boite("Arrivée de la nourrice 1")
    plateau = b.boite("Plateau de console")
    fin = yt + n.RACCORD[1]
    return Detail(vignette=PAR_LA_PORTE, lots=("raccord du coffret technique",), cotes=(
        Cote("Raccord", "son axe, au-dessus du plateau", (xt, yt, b.plateau), (xt, yt, za), AVANT, 60, True),
        Cote("Raccord", "son axe, depuis le bout des bras de la console", (plateau.XMin, yt, za), (xt, yt, za), SUR, 60),
        Cote("Tube", "ce qui entre dans le raccord", (xt, t.YMin, za), (xt, fin, za), SUR, 46, True)),
        loupe=Loupe((xt, yt + 40, za - 12), 210, PIGNON, "Gros plan, vu du bout des bras"))


def _d_coudes_arrivee(modele):
    b = _Bloc(modele)
    xt, yt, za = b.nr.technique
    c2 = (b.xc, b.y, za)
    return Detail(vignette=PAR_LA_PORTE, decor=(), lots_poses=("raccord du coffret technique",), cotes=(
        Cote("Premier coude", "son axe, depuis le dos du coffret technique", (xt, yt, za), (xt, b.y, za), GAUCHE, 60),
        Cote("Premier coude", "son axe, depuis le bardage du pignon", (b.mur, b.y, za), (xt, b.y, za), DERRIERE, 52),
        Cote("Second coude", "son axe, depuis le bardage du pignon", (b.mur, b.y, za), c2, DERRIERE, 24)))


def _d_entrer_arrivee(modele):
    b = _Bloc(modele)
    t = b.boite("Arrivée de la nourrice 3")
    return Detail(retouches=b.ouvert(), decor=b.porte, vignette=PAR_LA_PORTE,
                  vignette_montre=_COFFRET, lots_poses=("presse-étoupes", "colliers de la nourrice"), cotes=(
        b.plaque_z("Tube", "son bout", t.ZMax, 60),
        b.plaque_x("Tube", "son axe", b.xc, b.pz1, 60),
        Cote("Second coude", "son axe, sous le dessous du coffret", (b.x0, b.y, b.nr.technique[2]),
             (b.x0, b.y, b.z0), GAUCHE, 60)))


def _d_attaches(modele):
    b = _Bloc(modele)
    xt, yt, _ = b.nr.technique
    lot = b.lots["attaches"]
    le_long = [e.point for e in lot if abs(e.point[1] - b.y) > 1]
    (dernier,) = [e.point for e in lot if abs(e.point[1] - b.y) <= 1]
    cotes = [Cote("Attaches", "la première, depuis le dos du coffret technique", (xt, yt, le_long[0][2]), le_long[0],
                  GAUCHE, 50)]
    cotes += [Cote("Attaches", "de l’une à la suivante", p, q, GAUCHE, 50) for p, q in zip(le_long, le_long[1:])]
    cotes.append(Cote("Dernière attache", "après le coude, depuis l’axe du premier tube", (xt, b.y, dernier[2]), dernier,
                      DERRIERE, 40))
    return Detail(vignette=PAR_LA_PORTE, cotes=tuple(cotes), lots=("attaches",),
                  lots_poses=("raccord du coffret technique",))


# --- La nourrice --------------------------------------------------------------------------------

_POSES = ("presse-étoupes", "colliers de la nourrice")


def _partielle(b, *noms):
    """La nourrice au point où elle en est."""
    parties = n.parties_de_la_nourrice(b.nr)
    formes = [parties[nom] for nom in noms]
    return lambda p: formes[0].fuse(formes[1:]).removeSplitter() if len(formes) > 1 else formes[0]


def _dans_le_coffret(b, cotes=(), retouches=(), poses=_POSES, **options) -> Detail:
    return Detail(retouches=b.ouvert(*retouches), decor=b.porte, vignette=PAR_LA_PORTE,
                  vignette_montre=_COFFRET, lots_poses=poses, cotes=tuple(cotes), **options)


def _d_reducteur(modele):
    b = _Bloc(modele)
    r = b.boite("Réducteur de pression 1")
    return _dans_le_coffret(b, (
        b.plaque_z("Réducteur", "son bas", r.ZMin, 50),
        b.plaque_z("Réducteur", "son haut", r.ZMax, 100),
        b.plaque_x("Réducteur", "son axe", b.xc, b.z0, 60, SOUS)), lots=("raccord du réducteur",))


_TES = ("té du manomètre", "té de la purge")


def _d_tes_reduits(modele):
    b = _Bloc(modele)
    return _dans_le_coffret(b, (
        b.plaque_z("Té du manomètre", "l’axe de sa branche", b.z0 + n.MANOMETRE_Z, 50),
        b.plaque_z("Té de la purge", "l’axe de sa branche", b.z0 + n.PURGE_Z, 100),
        b.plaque_x("Tés", "leur axe", b.xc, b.z0, 60, SOUS)),
        (("Nourrice", _partielle(b, *_TES, "mamelons")),), lots=("tés réduits",),
        poses=_POSES + ("raccord du réducteur",))


def _d_te_egal(modele):
    b = _Bloc(modele)
    return _dans_le_coffret(b, (
        b.plaque_z("Té égal", "l’axe de sa branche", b.nr.z, 60),
        b.plaque_x("Té égal", "son axe", b.xc, b.z0, 60, SOUS)),
        (("Nourrice", _partielle(b, *_TES, "mamelons", "té égal")),), lots=("té égal",),
        poses=_POSES + ("raccord du réducteur",))


def _d_second_depart(modele):
    b = _Bloc(modele)
    return _dans_le_coffret(b, (
        b.plaque_x("Départ de l’arrière", "son axe", b.x2, b.z0, 60, SOUS),
        Cote("Départs", "d’axe en axe", (b.xc, b.y, b.pz1), (b.x2, b.y, b.pz1), SUR, 50),
        b.plaque_z("Coude", "son axe, celui du tube de 60", b.nr.z, 60)),
        lots=("second départ",), poses=_POSES + ("raccord du réducteur",))


def _d_reduction(modele):
    b = _Bloc(modele)
    return _dans_le_coffret(b, (
        b.plaque_z("Réduction", "son axe", b.z0 + n.MANOMETRE_Z, 60),
        b.plaque_x("Réduction", "son axe", b.xc, b.z0, 60, SOUS)),
        lots=("réduction",), poses=_POSES + ("raccord du réducteur",))


def _d_manometre(modele):
    b = _Bloc(modele)
    m = b.boite("Manomètre 1")
    return _dans_le_coffret(b, (
        b.plaque_z("Manomètre", "le milieu de son cadran", m.Center.z, 60),
        b.plaque_x("Manomètre", "le milieu de son cadran", b.xc, b.z0, 60, SOUS),
        Cote("Manomètre", "diamètre du cadran", (m.XMax, m.YMax, m.ZMax), (m.XMin, m.YMax, m.ZMax), SUR, 170)),
        poses=_POSES + ("raccord du réducteur",))


def _d_purge(modele):
    b = _Bloc(modele)
    q = b.boite("Robinet de purge 1")
    return _dans_le_coffret(b, (
        b.plaque_z("Robinet de purge", "son axe", b.z0 + n.PURGE_Z, 60),
        b.plaque_x("Robinet de purge", "son bout", q.XMin, b.z0, 60, SOUS)),
        poses=_POSES + ("raccord du réducteur",))


def _sans_servomoteur(b):
    ym = b.y - n.VANNE_PIED + n.VANNE_CORPS[2]
    return lambda p: p.forme.common(_boite(b.x0, b.x1, b.y0, ym, b.z0, b.z1))


def _d_vannes(modele):
    b = _Bloc(modele)
    bas = b.nr.z + n.VANNE_SORTIE - n.VANNE_CORPS[1]
    return _dans_le_coffret(b, (
        b.plaque_z("Corps des vannes", "leur bas", bas, 50),
        b.plaque_z("Corps des vannes", "leur haut", bas + n.VANNE_CORPS[1], 100),
        b.plaque_x("Vanne de la façade", "son axe", b.xc, b.pz1, 60),
        Cote("Vannes", "d’axe en axe", (b.xc, b.face, b.pz1), (b.x2, b.face, b.pz1), SUR, 60)),
        (("Vanne à bille motorisée", _sans_servomoteur(b)),), lots=("mamelons des vannes",),
        poses=_POSES + ("raccord du réducteur",))


def _d_loger(modele):
    b = _Bloc(modele)
    h1 = b.z0 + n.NOURRICE_COLLIERS[0]
    r = b.boite("Réducteur de pression 1")
    return _dans_le_coffret(b, (
        b.plaque_z("Réducteur", "son bas", r.ZMin, 50),
        b.plaque_z("Collier du bas", "son axe, sur la jonction des deux tés réduits", h1, 100),
        b.plaque_x("Colonne", "son axe", b.xc, b.z0, 60, SOUS),
        b.plaque_x("Départ de l’arrière", "son axe", b.x2, b.pz1, 60)),
        (("Vanne à bille motorisée", _sans_servomoteur(b)),), poses=_POSES + ("raccord du réducteur",))


def _d_raccorder_arrivee(modele):
    b = _Bloc(modele)
    t = b.boite("Arrivée de la nourrice 3")
    bas = b.z0 + n.REDUCTEUR_Z[0] - n.RACCORD[1]
    return _dans_le_coffret(b, (
        Cote("Tube", "ce qui entre dans le raccord", (b.x0, b.face, bas), (b.x0, b.face, t.ZMax), GAUCHE, 60),
        b.plaque_z("Raccord", "son écrou", bas, 60, DROITE),
        b.plaque_x("Tube", "son axe", b.xc, b.z0, 60, SOUS)),
        (("Vanne à bille motorisée", _sans_servomoteur(b)),), poses=_POSES + ("raccord du réducteur",))


def _d_servomoteurs(modele):
    b = _Bloc(modele)
    v = b.boite("Vanne à bille motorisée zone façade 1")
    w = b.boite("Vanne à bille motorisée zone arrière 1")
    return _dans_le_coffret(b, (
        b.plaque_z("Servomoteurs", "leur bas", v.ZMin, 26),
        Cote("Servomoteurs", "ce qui reste entre les deux", (v.XMin, b.y, b.pz1), (w.XMax, b.y, b.pz1), SUR, 60)),
        lots=("servomoteurs",), poses=_POSES + ("raccord du réducteur",))


def _d_cables(modele):
    b = _Bloc(modele)
    xs = sorted(x for x, _ in b.nr.cables())
    return _dans_le_coffret(b, (
        Cote("Trous des câbles", "le premier, depuis le bord de la plaque opposé au pignon", (b.px0, b.face, b.z0),
             (xs[0], b.face, b.z0), SOUS, 50),
        Cote("Trous des câbles", "d’un trou à l’autre", (xs[0], b.face, b.z0), (xs[1], b.face, b.z0), SOUS, 50)),
        lots=("câbles",), poses=_POSES + ("raccord du réducteur",))


_TOUT_POSE = _POSES + ("raccord du réducteur", "câbles")


def _d_regler(modele):
    b = _Bloc(modele)
    m, r = b.boite("Manomètre 1"), b.boite("Réducteur de pression 1")
    return _dans_le_coffret(b, (
        b.plaque_z("Vis du réducteur", "son axe", r.Center.z, 50),
        b.plaque_z("Manomètre", "le milieu de son cadran", m.Center.z, 100)), poses=_TOUT_POSE)


def _d_etancheite(modele):
    return _dans_le_coffret(_Bloc(modele), poses=_TOUT_POSE)


def _d_raccords(modele):
    b = _Bloc(modele)
    r = b.boite("Raccord de la vanne zone façade 1")
    return _dans_le_coffret(b, (
        b.plaque_z("Raccords", "leur haut", r.ZMax, 60),
        b.plaque_x("Raccord de la façade", "son axe", b.xc, b.z1, 70),
        Cote("Raccords", "d’axe en axe", (b.xc, b.face, b.z1), (b.x2, b.face, b.z1), SUR, 70)), poses=_TOUT_POSE)


# --- Les supports des lignes ------------------------------------------------------------------


def _d_couper_supports(modele):
    s = _Bloc(modele).boite(_SUPPORT)
    return Detail(vignette=PAR_LA_PORTE, cotes=(
        Cote("Support", "longueur", (s.XMin, s.YMax, s.ZMin), (s.XMax, s.YMax, s.ZMin), SOUS, 30),
        Cote("Support", "hauteur", (s.XMin, s.YMax, s.ZMin), (s.XMin, s.YMax, s.ZMax), GAUCHE, 34)))


def _d_percer_supports(modele):
    b = _Bloc(modele)
    s = b.boite(_SUPPORT)
    boulons = tuple(sorted(p for p in b.points("équerres des supports", fixations.M4, _SUPPORT)))
    vis = tuple(sorted((avec(p, 1, s.YMax) for p in b.points("colliers dehors", fixations.VIS_30, _SUPPORT)),
                       reverse=True))
    o1, o2 = "Trous de l’équerre", "Avant-trous des colliers"
    mur = "depuis le bout contre le mur"
    return Detail(vignette=PAR_LA_PORTE, trous=(
        Trou(o1, _SUPPORT, n.CHARNIERE_PERCAGE, boulons, AVANT, (
            depuis(o1, mur, boulons[0], 0, s.XMax, SOUS, 60),
            depuis(o1, "le premier, depuis le bas du support", boulons[0], 2, s.ZMin, DROITE, 90)),
            (entraxe(o1, "d’un trou à l’autre", boulons[0], boulons[1], 2, DROITE, 90),)),
        Trou(o2, _SUPPORT, 2.5, vis, AVANT, (
            depuis(o2, f"le premier, {mur}", vis[0], 0, s.XMax, SUR, 70),
            depuis(o2, "leur ligne, depuis le bas du support", vis[-1], 2, s.ZMin, GAUCHE, 70)),
            (entraxe(o2, "d’un trou à l’autre", vis[0], vis[1], 0, SUR, 70),), "12 mm")))


def _equerre_support(b):
    return next(e.forme for e in b.lots["équerres des supports"] if e.reference == fixations.EQUERRE)


def _d_percer_equerres_supports(modele):
    b = _Bloc(modele)
    forme = _equerre_support(b)
    e = forme.BoundBox
    mur = tuple(sorted(b.points("vis des supports", fixations.VIS_100, _SUPPORT)))
    support = tuple(sorted(avec(p, 1, e.YMax) for p in b.points("équerres des supports", fixations.M4, _SUPPORT)))
    o1, o2 = "Trous de l’aile du mur", "Trous de l’aile du support"
    return Detail(formes=(forme,), vignette=PAR_LA_PORTE, trous=(
        Trou(o1, "Équerre", 6.5, mur, DROITE, (
            depuis(o1, "depuis le dos de l’autre aile", mur[0], 1, e.YMax, SOUS, 110),
            depuis(o1, "le premier, depuis le bord de l’équerre", mur[0], 2, e.ZMin, AVANT, 150)),
            (entraxe(o1, "d’un trou à l’autre", mur[0], mur[1], 2, AVANT, 150),)),
        Trou(o2, "Équerre", n.CHARNIERE_PERCAGE, support, AVANT, (
            depuis(o2, "depuis le dos de l’autre aile", support[0], 0, e.XMax, SUR, 150),
            depuis(o2, "le premier, depuis le bord de l’équerre", support[0], 2, e.ZMin, GAUCHE, 120)),
            (entraxe(o2, "d’un trou à l’autre", support[0], support[1], 2, GAUCHE, 120),))))


def _d_equerres_supports(modele):
    b = _Bloc(modele)
    s = b.boite(_SUPPORT)
    e = _equerre_support(b).BoundBox
    return Detail(vignette=PAR_LA_PORTE, lots=("équerres des supports",), cotes=(
        Cote("Équerre", "son milieu, depuis le bas du support", (s.XMin, s.YMin, s.ZMin), (s.XMin, s.YMin, e.Center.z),
             GAUCHE, 40),
        Cote("Équerre", "son autre aile, depuis le bout opposé du support", (s.XMin, s.YMin, s.ZMin),
             (e.XMax, s.YMin, s.ZMin), SOUS, 40)))


def _supports(b):
    return sorted((p.forme.BoundBox for p in pieces(b.modele, _SUPPORTS)), key=lambda s: s.ZMin)


def _d_tracer_supports(modele):
    b = _Bloc(modele)
    x, y = b.mur, _supports(b)[0].YMax
    zs = [s.Center.z for s in _supports(b)]
    return Detail(vignette=PAR_LA_PORTE, cotes=(
        Cote("Trait des faces", DU_COIN, (x, b.coin, zs[-1]), (x, y, zs[-1]), SUR, 60),
        Cote("Premier support", "son milieu, depuis le dessus du coffret", (x, y, b.z1), (x, y, zs[0]), AVANT, 110),
        *(Cote("Supports", "d’un milieu au suivant", (x, y, p), (x, y, q), AVANT, 110) for p, q in zip(zs, zs[1:]))),
        axes=(((x, y, b.z1), (x, y, zs[-1] + 90)), *(((x, y - 110, z), (x, b.coin, z)) for z in zs)))


def _d_percer_mur_supports(modele):
    b = _Bloc(modele)
    trous = tuple(sorted((b.mur, y, z) for _, y, z in b.points("vis des supports", fixations.VIS_100)))
    objet = "Avant-trous du mur"
    return Detail(vignette=PAR_LA_PORTE, lots_poses=("équerres des supports",), trous=(
        Trou(objet, "Bardage et ossature du pignon", 4, trous, DROITE, (
            depuis(objet, "le premier, depuis le dessus du coffret", trous[0], 2, b.z1, AVANT, 110),
            depuis(objet, f"leur ligne, {DU_COIN}", trous[-1], 1, b.coin, SUR, 60)),
            (entraxe(objet, "les deux d’une équerre", trous[0], trous[1], 2, DERRIERE, 60, True),
             entraxe(objet, "d’une équerre à la suivante", trous[1], trous[3], 2, AVANT, 110)),
            "90 mm, par les trous des équerres"),),
        loupe=Loupe((b.mur, trous[0][1], (trous[0][2] + trous[1][2]) / 2), 200, titre="Gros plan de l’équerre du bas"))


def _d_visser_supports(modele):
    b = _Bloc(modele)
    ss = _supports(b)
    x, y = b.mur, ss[0].YMax
    return Detail(vignette=PAR_LA_PORTE, lots=("vis des supports",), lots_poses=("équerres des supports",), cotes=(
        Cote("Supports", f"leur face, {DU_COIN}", (x, b.coin, ss[-1].ZMax), (x, y, ss[-1].ZMax), SUR, 50),
        Cote("Premier support", "son milieu, depuis le dessus du coffret", (x, y, b.z1), (x, y, ss[0].Center.z), AVANT, 120),
        *(Cote("Supports", "d’un milieu au suivant", (x, y, p.Center.z), (x, y, q.Center.z), AVANT, 120)
          for p, q in zip(ss, ss[1:]))))


def _d_colliers_dehors(modele):
    b = _Bloc(modele)
    s = b.boite(_SUPPORT)
    z = s.Center.z + n.SUPPORT_COLLIER
    return Detail(vignette=PAR_LA_PORTE, lots=("colliers dehors",), lots_poses=("équerres des supports",), cotes=(
        Cote("Collier de la façade", "son axe, depuis le bardage", (b.mur, s.YMax, s.ZMax), (b.xc, s.YMax, s.ZMax), SUR, 24),
        Cote("Colliers", "d’axe en axe", (b.xc, s.YMax, s.ZMax), (b.x2, s.YMax, s.ZMax), SUR, 24),
        Cote("Colliers", "leur axe, depuis le bas du support", (s.XMin, s.YMax, s.ZMin), (s.XMin, s.YMax, z), GAUCHE, 50)))


# --- Les lignes -----------------------------------------------------------------------------------


def _zone(mur: str) -> str:
    return "de l’arrière" if mur == "arrière" else "de la façade"


def _couper_dehors(mur):
    def detail(modele):
        b = _Bloc(modele)
        return Detail(vignette=PAR_LA_PORTE, cotes=(
            _longueur(b, _tube(mur, 1), DERRIERE, 40), _longueur(b, _tube(mur, 2), GAUCHE, 40),
            _longueur(b, _tube(mur, 3), DERRIERE, 70)))
    return detail


def _monter_dehors(mur):
    def detail(modele):
        b = _Bloc(modele)
        _, c1, c2, _ = b.ligne(mur).chemin[:4]
        x = b.mur
        return Detail(decor=_sol(b, c2[1] - 160), vignette=PAR_LA_PORTE,
                      lots_poses=("équerres des supports", "colliers dehors", "presse-étoupes"), cotes=(
            Cote("Coudes", f"leur axe, {DU_SOL}", (x, c2[1], 0), (x, c2[1], c1[2]), AVANT, 60),
            Cote("Premier coude", f"son axe, {DU_COIN}", (x, b.coin, c1[2]), (x, c1[1], c1[2]), SUR, 22),
            Cote("Second coude", f"son axe, {DU_COIN}", (x, b.coin, c1[2]), (x, c2[1], c1[2]), SUR, 52),
            Cote("Coudes", "leur axe, depuis le bardage", (x, c2[1], c2[2]), c2, AVANT, 80, True)),
            loupe=Loupe(((x + c2[0]) / 2, c2[1], c2[2]), 300, DESSUS, "Gros plan du second coude, vu de dessus"))
    return detail


def _plancher(b, y0=None, y1=None, x1=None) -> tuple:
    """Le dessus du caillebotis, d’où partent les hauteurs."""
    i = b.imp
    return (_boite(i.xi0, i.xi1 if x1 is None else x1, i.yi0 if y0 is None else y0, i.yi1 if y1 is None else y1,
                   i.sol - 8, i.sol),)


def _tracer_dedans(mur):
    """La place de la ligne sur la face intérieure du pignon."""
    def detail(modele):
        b = _Bloc(modele)
        i, l = b.imp, b.ligne(mur)
        x = i.xi0
        _, yp, zp = l.chemin[2]
        yc = l.chemin[4][1]  # là où elle monte
        arriere = mur == "arrière"
        cotes = [Cote("Trait du passage", DU_PLANCHER, (x, yp, i.sol), (x, yp, zp), AVANT if arriere else DERRIERE, 44),
                 Cote("Trait du mur", DU_PLANCHER, (x, i.yi1 if arriere else i.yi0, i.sol),
                      (x, i.yi1 if arriere else i.yi0, l.z_mur), DERRIERE if arriere else AVANT, 40),
                 Cote("Passage", "son axe, depuis le mur arrière", (x, i.yi1, l.z_mur), (x, yp, l.z_mur), SUR, 40)]
        if not arriere:
            cotes.append(Cote("Montée", "son axe, depuis le mur de la façade", (x, i.yi0, l.z_mur), (x, yc, l.z_mur), SUR, 40))
        bord = l.y_mur
        axes = [((x, yp, zp - 60), (x, yp, zp + 60)), ((x, yp, zp), (x, yc, zp)), ((x, yc, zp), (x, yc, l.z_mur)),
                ((x, yc, l.z_mur), (x, bord, l.z_mur))]
        mur_plat = _boite(x - 10, x, i.yi1 - 900 if arriere else i.yi0, i.yi1, i.sol, l.z_mur + 60)
        return Detail(decor=(mur_plat,), vignette=DEDANS,
                      cotes=tuple(cotes), axes=tuple(axes))
    return detail


def _couper_pignon(mur, premier, dernier):
    def detail(modele):
        b = _Bloc(modele)
        cotes = []
        for k in range(premier, dernier + 1):
            e = b.boite(_tube(mur, k))
            debout = e.ZLength > e.YLength
            cotes.append(_longueur(b, _tube(mur, k), DERRIERE if debout else SUR, 34))
        return Detail(vignette=DEDANS, cotes=tuple(cotes))
    return detail


def _monter_pignon(mur):
    def detail(modele):
        b = _Bloc(modele)
        i, l = b.imp, b.ligne(mur)
        c = l.chemin[3:-1]  # les coudes de dedans
        z_h = l.z_mur
        coin = l.chemin[-2]
        mur_y = b.mur_interieur(mur)
        if mur == "arrière":
            cotes = (
                Cote("Coude du passage", "son axe, depuis le mur arrière", (c[0][0], i.yi1, z_h), (c[0][0], c[0][1], z_h), SUR, 60),
                Cote("Montée", "d’un coude à l’autre", c[0], c[1], AVANT, 60),
                Cote("Coude de l’angle", "son axe, depuis le mur arrière", (coin[0], mur_y, coin[2]), coin, SOUS, 60, True),
                Cote("Coude de l’angle", "son axe, depuis le pignon", (i.xi0, coin[1], coin[2]), coin, AVANT, 56, True))
        else:
            cotes = (
                Cote("Montée", "son axe, depuis le mur de la façade", (c[1][0], i.yi0, z_h), (c[1][0], c[1][1], z_h), SUR, 50),
                Cote("Montée", "d’un coude à l’autre", c[1], c[2], DERRIERE, 70),
                Cote("Coude du passage", "son axe, depuis le mur arrière", (c[0][0], i.yi1, c[0][2]), c[0], SOUS, 50),
                Cote("Coude de l’angle", "son axe, depuis le mur de la façade", (coin[0], mur_y, coin[2]), coin, SUR, 60, True),
                Cote("Coude de l’angle", "son axe, depuis le pignon", (i.xi0, coin[1], coin[2]), coin, DERRIERE, 56, True))
        return Detail(vignette=DEDANS, cotes=cotes, decor=_angle(b, mur),
                      loupe=Loupe((coin[0], coin[1], coin[2]), 260, DESSUS, "Gros plan de l’angle, vu de dessus"))
    return detail


def _angle(b, mur) -> tuple:
    """Le bout des deux murs, au droit de la ligne."""
    i, l = b.imp, b.ligne(mur)
    z0, z1 = l.z_mur - 40, l.z_mur + 40
    y = b.mur_interieur(mur)
    y_a, y_b = (y, y + 10) if mur == "arrière" else (y - 10, y)
    return (_boite(i.xi0 - 10, i.xi0, i.yi0, i.yi1, z0, z1), _boite(i.xi0 - 10, i.xi0 + 260, y_a, y_b, z0, z1))


def _wall(b, mur) -> tuple:
    """Le mur longé, réduit à un trait, et les deux pignons."""
    i, l = b.imp, b.ligne(mur)
    z0, z1 = l.z_mur - 120, l.z_mur + 60
    y = l.y_mur
    return (_boite(i.xi0 - 10, i.xi0, y - 5, y + 5, z0, z1), _boite(i.xi1, i.xi1 + 10, y - 5, y + 5, z0, z1))


def _murs(mur):
    """Les tubes du mur : du dernier coude au bouchon."""
    return 6 if mur == "arrière" else 7


def _couper_mur(mur):
    def detail(modele):
        b = _Bloc(modele)
        k0 = _murs(mur)
        return Detail(decor=_wall(b, mur), vignette=DEDANS, cotes=tuple(
            _longueur(b, _tube(mur, k), SOUS if (k - k0) % 2 else SUR, 34) for k in range(k0, k0 + n.BUSES_PAR_MUR + 1)))
    return detail


def _tes(b, mur):
    return sorted((p.forme.BoundBox for p in pieces(b.modele, (f"Té de la buse zone {mur} ",))), key=lambda e: e.XMin)


def _depuis_la_piece(mur):
    """On regarde chaque mur depuis l’intérieur."""
    return FACADE if mur == "arrière" else ARRIERE


def _poser_tes(mur):
    def detail(modele):
        b = _Bloc(modele)
        i, l = b.imp, b.ligne(mur)
        y, z = l.y_mur, l.z_mur
        xs = l.buses
        tes = _tes(b, mur)
        return Detail(decor=_plancher(b, y - 20, y + 20) + _wall(b, mur), vignette=DEDANS, cotes=(
            Cote("Premier té", "son axe, depuis le pignon technique", (i.xi0, y, z), (xs[0], y, z), SUR, 34),
            *(Cote("Tés", "d’axe en axe", (p, y, z), (q, y, z), SUR, 34) for p, q in zip(xs, xs[1:])),
            Cote("Ligne", f"son axe, {DU_PLANCHER}", (i.xi1, y, i.sol), (i.xi1, y, z), DROITE, 40),
            Cote("Té", "le bas de sa dérivation, sous l’axe", (tes[0].Center.x, y, tes[0].ZMin), (tes[0].Center.x, y, z),
                 DROITE if mur == "façade" else GAUCHE, 70, True),
            Cote("Tube", "ce qui entre dans le té", (tes[0].XMin, y, z), (tes[0].XMin + n.EMBOITEMENT, y, z), SUR, 36, True)),
            loupe=Loupe((xs[0], y, z - 36), 380, titre="Gros plan du premier té"))
    return detail


def _poser_bouchon(mur):
    def detail(modele):
        b = _Bloc(modele)
        l = b.ligne(mur)
        q = b.boite(f"Bouchon de la ligne zone {mur} 1")
        x, y, z = l.buses[-1], l.y_mur, l.z_mur
        return Detail(vignette=DEDANS, decor=_wall(b, mur), cotes=(
            Cote("Bouchon", "depuis l’axe du dernier té", (x, y, z), (q.XMin, y, z), SUR, 60),
            Cote("Bouchon", "de son bout au pignon du fond", (q.XMax, y, z), (b.imp.xi1, y, z), SUR, 60)))
    return detail


def _visser_colliers(mur):
    """Vu de dessus : chaque collier et le mur qui le porte."""
    def detail(modele):
        b = _Bloc(modele)
        i, l = b.imp, b.ligne(mur)
        lot = [e for e in b.lots[f"colliers {mur}"] if e.reference == "COLLIER-PE-25"]
        au_mur = sorted(e.point for e in lot if e.sens[1])
        au_pignon = [e.point for e in lot if e.sens[0]]
        y, z = l.y_mur, l.z_mur
        vers = DERRIERE if mur == "façade" else AVANT
        mur_y = b.mur_interieur(mur)
        cotes = [Cote("Colliers du mur", "le premier, depuis le pignon technique", (i.xi0, y, z), au_mur[0], vers, 50)]
        cotes += [Cote("Colliers du mur", "de l’un au suivant", p, q, vers, 50) for p, q in zip(au_mur, au_mur[1:])]
        # Le long du pignon : ceux d’une montée sont au même endroit, vus de dessus.
        montee = l.chemin[4][1] if mur == "façade" else None
        couches = sorted({round(p[1], 3) for p in au_pignon if montee is None or abs(p[1] - montee) > 1},
                         reverse=mur == "arrière")
        precedent = mur_y
        for k, yc in enumerate(couches):
            quoi = f"le premier, depuis le mur {_zone(mur)}" if k == 0 else "de l’un au suivant"
            cotes.append(Cote("Colliers du pignon", quoi, (i.xi0, precedent, z), (i.xi0, yc, z), GAUCHE, 40))
            precedent = yc
        cotes.append(Cote("Collier", "du mur à l’axe du tube", (au_mur[0][0], mur_y, z), (au_mur[0][0], y, z), GAUCHE, 70, True))
        return Detail(vignette=DEDANS, cotes=tuple(cotes), lots=(f"colliers {mur}",), decor=_angle_long(b, mur),
                      loupe=Loupe((au_mur[0][0], (mur_y + y) / 2, z), 190, titre="Gros plan du premier collier du mur"))
    return detail


def _angle_long(b, mur) -> tuple:
    i, l = b.imp, b.ligne(mur)
    z0, z1 = l.z_mur - 40, l.z_mur + 40
    y = b.mur_interieur(mur)
    y_a, y_b = (y, y + 10) if mur == "arrière" else (y - 10, y)
    y_bas = i.yi1 - 600 if mur == "arrière" else i.yi0
    return (_boite(i.xi0 - 10, i.xi0, y_bas, i.yi1, z0, z1), _boite(i.xi0 - 10, i.xi1, y_a, y_b, z0, z1))


def _d_collier_montee(modele):
    """La montée, que la vue de dessus du mur ne peut pas coter."""
    b = _Bloc(modele)
    i, l = b.imp, b.ligne("façade")
    bas, haut = l.chemin[4], l.chemin[5]
    point = next(e.point for e in b.lots["colliers des montées"]
                 if e.reference == "COLLIER-PE-25" and abs(e.point[1] - bas[1]) < 1)
    return Detail(vignette=DEDANS, lots=("colliers des montées",), decor=_angle(b, "façade"), cotes=(
        Cote("Collier", "son axe, depuis celui du tube du bas", bas, avec(bas, 2, point[2]), DERRIERE, 60),
        Cote("Montée", "son axe, depuis le mur de la façade", (bas[0], i.yi0, haut[2]), haut, SUR, 60)))


# --- Les buses ---------------------------------------------------------------------------------------


def _d_adaptateurs(modele):
    b = _Bloc(modele)
    l = b.ligne("arrière")
    a = b.boite("Adaptateur PA-8S zone arrière 1")
    x, y, z = l.buses[0], l.y_mur, l.z_mur
    return Detail(vignette=DEDANS, cotes=(
        Cote("Adaptateur", "son haut, sous l’axe de la ligne", (x, y, z), (x, y, a.ZMax), GAUCHE, 120),
        Cote("Adaptateur", "hauteur", (x, y, a.ZMax), (x, y, a.ZMin), GAUCHE, 120)))


def _poser_buses(modele):
    b = _Bloc(modele)
    i = b.imp
    cotes = []
    for mur, vers in (("arrière", DERRIERE), ("façade", AVANT)):
        q = b.boite(f"Buse 8 VAN zone {mur} 4")
        cotes.append(Cote(f"Buses {_zone(mur)}", f"leur dessous, {DU_PLANCHER}", (q.Center.x, q.Center.y, i.sol),
                          (q.Center.x, q.Center.y, q.ZMin), vers, 50))
    q = b.boite("Buse 8 VAN zone arrière 4")
    c = (q.Center.x, q.Center.y, q.ZMin)
    cotes.append(Cote("Buses", "leur axe, depuis leur mur, le même des deux côtés", avec(c, 1, i.yi1), c, SOUS, 20, True))
    mur = _boite(i.xi0, i.xi1, i.yi1, i.yi1 + 10, i.sol, q.ZMax + 300)
    return Detail(vignette=DEDANS, decor=_plancher(b) + (mur,), cotes=tuple(cotes),
                  loupe=Loupe((c[0], c[1] - 20, c[2] + 24), 260, titre="Gros plan d’une buse de l’arrière"))


def _d_regler_buses(modele):
    b = _Bloc(modele)
    i, l = b.imp, b.ligne("arrière")
    xs, y, z = l.buses, l.y_mur, b.boite("Buse 8 VAN zone arrière 1").ZMin
    # Le demi-cercle que chaque buse arrose, jusqu’à sa voisine.
    rayon = xs[1] - xs[0]
    demis = tuple(Part.makeCylinder(rayon, 2, V(x, y, z - 40), V(0, 0, 1), 180).rotated(V(x, y, 0), V(0, 0, 1), 180)
                  .common(_boite(i.xi0, i.xi1, i.yi0, i.yi1, z - 60, z)) for x in xs[:2])
    return Detail(vignette=DEDANS, formes=demis, decor=_angle_long(b, "arrière"), cotes=(
        Cote("Buses", "la première, depuis le pignon technique", (i.xi0, y, z), (xs[0], y, z), DERRIERE, 40),
        Cote("Buses", "de l’une à la suivante, la portée à régler", (xs[0], y, z), (xs[1], y, z), DERRIERE, 40)))


def _d_essai(modele):
    return Detail(vignette=DEDANS)


def _d_gel(modele):
    b = _Bloc(modele)
    return _dans_le_coffret(b, (b.plaque_z("Robinet de purge", "son axe", b.z0 + n.PURGE_Z, 60),), poses=_TOUT_POSE)


# --- Le guide --------------------------------------------------------------------------------------------

_COFFRET_N = _n("Coffret de la nourrice")
_NOURRICE_N = _n("Nourrice")
_VANNE_N = _n("Vanne à bille motorisée")
_SUPPORT_N = _n("Support des lignes")

_METRE = "Mètre ruban et crayon"
_NIVEAU = "Niveau à bulle"
_CLES = "Deux clés à molette"
_PTFE = "Ruban PTFE"
_PERCEUSE_45 = "Perceuse et foret Ø 4,5"
_EMBOUT_25 = "Visseuse et embout TX25"
_CLES_M4 = "Deux clés plates de 7"
_COUPE = ("Coupe-tube PE", "Ébavureur ou couteau", "Feutre", _METRE)

_MARQUER = ("Couper d’équerre, ébavurer l’intérieur, puis tracer au feutre, à chaque bout, ce qui entrera dans le "
            "raccord : {emboitement} mm. Aucune fiche ne donne cette profondeur : la mesurer sur un raccord avant de "
            "couper, et si elle diffère, changer la longueur d’autant à chaque bout.")
_SERRER = ("Enfoncer chaque tube à travers l’écrou du raccord jusqu’au trait de feutre, serrer l’écrou à la main, puis "
           "d’un quart de tour à la clé.")
_FILETAGE = "Cinq tours de ruban PTFE sur le filetage mâle, dans le sens du vissage, puis visser à la clé."

_P_COFFRET = "Le coffret, à l’établi"
_P_MUR = "Le coffret sur le mur"
_P_ARRIVEE = "L’arrivée d’eau"
_P_NOURRICE = "La nourrice"
_P_REGLAGE = "Le réglage et l’essai de la nourrice"
_P_SUPPORTS = "Les supports des lignes"
_P_LIGNE = {"arrière": "La ligne de l’arrière", "façade": "La ligne de la façade"}
_P_BUSES = "Les buses"


def _dans(montrees, contexte=(), marge=70, **options) -> Vue:
    """Le coffret entier, sa porte ouverte."""
    return Vue(montrees=montrees, contexte=_COFFRET + contexte, cadre=_COFFRET, marge=marge, direction=ARRIERE, **options)


def _compte_colliers(lot: str):
    return lambda bloc: len(fixations.colliers_des_lignes(bloc).get(lot, ()))


def _quincaillerie_colliers(lot: str) -> tuple[Quincaillerie, ...]:
    return (Quincaillerie("Collier clip pour tube Ø 25", "COLLIER-PE-25", _compte_colliers(lot)),
            Quincaillerie("Vis inox A2 4×30, une par collier", fixations.VIS_30, _compte_colliers(lot)))


def _m4(combien, ou: str) -> tuple[Quincaillerie, ...]:
    return (Quincaillerie(f"Vis M4×25, {ou}", fixations.M4, combien),
            Quincaillerie("Écrou frein M4, un par vis", fixations.ECROU_M4, combien))


def _sous_etapes_coffret() -> tuple[SousEtape, ...]:
    seul = Vue(montrees=_COFFRET, cadre=_COFFRET, marge=60, direction=PAR_LA_PORTE)
    de_face = Vue(montrees=_COFFRET, cadre=_COFFRET, marge=60, direction=ARRIERE)
    a_plat = Vue(montrees=(), direction=DESSUS, bouts=())
    commun = dict(partie=_P_COFFRET, pieces=_COFFRET)
    return (
        SousEtape(
            **commun, operation="couper", pose=False,
            titre="Couper le corps du coffret",
            consignes=(
                "Aucun coffret du commerce n’est à la fois assez étroit et assez haut : il se fait en plaques de PVC "
                "expansé de 10 mm, {coffret} mm hors tout (hauteur × largeur × profondeur).",
                "Couper ces plaques dans celle de 1 m². Écrire leur nom dessus au crayon.",
            ),
            outils=("Scie circulaire à lame fine", "Règle de guidage", "Équerre", _METRE),
            reglage="Posés l’un sur l’autre, les deux côtés sont pareils ; le dessus et le dessous aussi.",
            vue=a_plat, detail=_d_couper_corps,
        ),
        SousEtape(
            **commun, operation="couper", pose=False,
            titre="Couper la porte du coffret",
            consignes=(
                "La porte est un couvercle : une plaque et quatre retours collés dessus, qui prolongent les flancs du "
                "corps. Les charnières et les grenouillères s’y vissent à plat.",
                "Couper ces plaques dans la même plaque de 1 m².",
            ),
            outils=("Scie circulaire à lame fine", "Règle de guidage", "Équerre", _METRE),
            reglage="La porte a la taille du fond, au millimètre.",
            vue=a_plat, detail=_d_couper_porte,
        ),
        SousEtape(
            **commun, operation="poser", pose=False,
            titre="Coller la plaque de montage sur le fond",
            consignes=(
                "Poser le fond à plat. Tracer un cadre à {plaque_bord} mm de ses bords : les flancs viendront là.",
                "Encoller le dos de la plaque de montage, la poser dans le cadre, la charger et laisser prendre le "
                "temps écrit sur le pot.",
            ),
            quincaillerie=(Quincaillerie("Colle pour PVC rigide, un pot pour tout le coffret", "COLLE-PVC-RIGIDE",
                                         _COFFRET_N),),
            outils=("Serre-joints", "Équerre", _METRE),
            reglage="Il reste {plaque_bord} mm de fond nu tout autour : une chute de plaque posée sur chant y tient au ras.",
            vue=de_face, detail=_d_coller_plaque,
        ),
        SousEtape(
            **commun, operation="percer", pose=False,
            titre="Percer le fond pour les colliers de la nourrice",
            consignes=(
                "Tracer les deux trous sur la plaque de montage, côté intérieur, et les percer de part en part sur "
                "une cale de bois.",
            ),
            outils=("Perceuse et foret Ø 9", "Cale de bois", "Équerre", _METRE),
            reglage="Les deux trous sont sur la même verticale : une règle posée sur leurs bords est parallèle au grand bord.",
            vue=Vue(montrees=(), direction=ARRIERE), detail=_d_percer_fond,
        ),
        SousEtape(
            **commun, operation="percer", pose=False,
            titre="Percer le dessous pour l’arrivée et les câbles",
            consignes=(
                "Repérer sur la plaque le bord qui touchera le fond et celui du côté du pignon technique : les cotes "
                "partent de là.",
                "Percer le grand trou à la scie cloche, puis les deux petits. Les câbles des vannes sortiront par eux, "
                "où la pluie n’entre pas.",
            ),
            outils=("Perceuse et scie cloche Ø 40", "Foret étagé Ø 16", "Cale de bois", _METRE),
            reglage="Le filetage d’un presse-étoupe passe dans le grand trou sans jeu.",
            vue=Vue(montrees=(), direction=DESSUS), detail=_d_percer_dessous,
        ),
        SousEtape(
            **commun, operation="percer", pose=False,
            titre="Percer le dessus pour les deux lignes",
            consignes=(
                "Repérer de même le bord du fond et celui du pignon technique, puis percer les deux trous à la scie "
                "cloche.",
            ),
            outils=("Perceuse et scie cloche Ø 40", "Cale de bois", _METRE),
            reglage="Posé sur le dessous, bords alignés, le premier trou du dessus tombe sur celui de l’arrivée.",
            vue=Vue(montrees=(), direction=DESSUS), detail=_d_percer_dessus,
        ),
        SousEtape(
            **commun, operation="percer", pose=False,
            titre="Percer le dessus et le dessous pour les équerres",
            consignes=(
                "Serrer le dessus et le dessous l’un sur l’autre, bords du fond et bords du pignon alignés : les deux "
                "trous se percent ensemble, au même endroit.",
            ),
            outils=(_PERCEUSE_45, "Serre-joints", _METRE),
            reglage="Une vis M4 traverse les deux plaques sans forcer.",
            vue=Vue(montrees=(), direction=DESSUS), detail=_d_percer_pour_equerres,
        ),
        SousEtape(
            **commun, operation="poser",
            titre="Coller le corps du coffret",
            consignes=(
                "Coller les deux côtés debout sur le fond, au ras de ses grands bords, puis le dessus et le dessous "
                "entre eux. Les trous des équerres vont du côté du pignon, contre le fond.",
                "Serrer, contrôler à l’équerre et laisser prendre le temps écrit sur le pot.",
            ),
            outils=("Serre-joints", "Équerre", "Chiffon"),
            reglage="Les deux diagonales de l’ouverture sont égales, et sa tranche est plane.",
            vue=seul, detail=_d_coller_corps,
        ),
        SousEtape(
            **commun, operation="poser", pose=False,
            titre="Coller les retours de la porte",
            consignes=(
                "Coller les deux longs retours debout sur la plaque de la porte, au ras de ses grands bords, puis les "
                "deux courts entre eux.",
            ),
            outils=("Serre-joints", "Équerre", "Chiffon"),
            reglage="Posée sur le corps, la porte le recouvre bord à bord.",
            vue=Vue(montrees=_COFFRET, cadre=_COFFRET, marge=60, direction=COTE_PIGNON), detail=_d_coller_porte,
        ),
        SousEtape(
            **commun, operation="percer", pose=False,
            titre="Percer pour les charnières",
            consignes=(
                "Caler la porte à {joint} mm du corps, la place du joint, avec des chutes.",
                "Poser chaque charnière sur le flanc côté pignon, sa broche au milieu de ce jour, et marquer ses quatre "
                "trous à travers elle : leur entraxe se lit sur la charnière reçue, celui de l’image est le plus "
                "courant.",
            ),
            outils=(_PERCEUSE_45, "Cales de 5 mm", "Pointe à tracer", _METRE),
            reglage="Les trous sont au milieu de ceux de la charnière : une vis y passe droit.",
            vue=Vue(montrees=(), direction=FOND), detail=_d_percer_charnieres,
        ),
        SousEtape(
            **commun, operation="percer", pose=False,
            titre="Percer pour les grenouillères",
            consignes=(
                "Porte calée de même, poser une grenouillère fermée à cheval sur le jour, sur le dessus du coffret, et "
                "marquer ses trous à travers elle.",
                "Faire pareil sur le dessous, au même endroit. Les trous se lisent sur la grenouillère reçue : sa fiche "
                "ne les donne pas.",
            ),
            outils=(_PERCEUSE_45, "Cales de 5 mm", "Pointe à tracer", _METRE),
            reglage="Le levier fermé ne dépasse pas du flanc opposé au pignon.",
            vue=Vue(montrees=(), direction=DESSUS), detail=_d_percer_grenouilleres,
        ),
        SousEtape(
            **commun, operation="fixer", pose=False,
            titre="Boulonner les charnières",
            consignes=(
                "Passer les vis depuis l’extérieur, les écrous dedans, et serrer sans écraser le PVC.",
            ),
            quincaillerie=(
                Quincaillerie("Charnière inox 40×40", "CHARNIERE-INOX-40", fois(2, _COFFRET_N)),
                *_m4(fois(8, _COFFRET_N), "quatre par charnière"),
            ),
            outils=(_CLES_M4, _METRE),
            reglage="La porte s’ouvre d’un quart de tour sans frotter, et revient en face du corps.",
            vue=Vue(montrees=_COFFRET, cadre=_COFFRET, marge=60, direction=DU_COTE_DU_PIGNON), detail=_d_charnieres,
        ),
        SousEtape(
            **commun, operation="fixer", pose=False,
            titre="Boulonner les grenouillères",
            consignes=(
                "Le levier se visse sur le corps, le crochet sur la porte : une grenouillère dessus, une dessous.",
            ),
            quincaillerie=(
                Quincaillerie("Grenouillère inox", "GRENOUILLERE-INOX-90", fois(2, _COFFRET_N)),
                *_m4(fois(8, _COFFRET_N), "quatre par grenouillère"),
            ),
            outils=(_CLES_M4, _METRE),
            reglage="Les deux leviers se ferment à la main, sans jeu.",
            vue=seul, detail=_d_grenouilleres,
        ),
        SousEtape(
            **commun, operation="poser", pose=False,
            titre="Coller le joint",
            consignes=(
                "Recouper la bande de mousse à 10 mm de large, la largeur de la tranche.",
                "La coller sur la tranche du corps, en quatre bandes qui se touchent aux coins.",
            ),
            quincaillerie=(Quincaillerie("Joint en mousse EPDM 15×5, un rouleau", "JOINT-EPDM-15x5", _COFFRET_N),),
            outils=("Cutter et règle", _METRE),
            reglage="La mousse fait le tour sans jour dans les coins.",
            vue=de_face, detail=_d_joint,
        ),
        SousEtape(
            **commun, operation="fixer", pose=False,
            titre="Serrer les presse-étoupes",
            consignes=(
                "Un presse-étoupe dans chaque trou de 40 : le corps et sa bague dehors, le contre-écrou dedans.",
            ),
            quincaillerie=(Quincaillerie("Presse-étoupe M40, un pour l’arrivée et un par ligne", "PRESSE-ETOUPE-M40",
                                         _n("Coffret de la nourrice", "Raccord de la vanne")),),
            outils=("Clé à molette", _METRE),
            reglage="Aucun des trois ne tourne à la main.",
            vue=de_face, detail=_d_presse_etoupes,
        ),
        SousEtape(
            **commun, operation="fixer", pose=False,
            titre="Boulonner les colliers de la nourrice",
            consignes=(
                "Passer chaque boulon M8 par derrière, une rondelle sous sa tête ; devant la plaque, une rondelle et un "
                "écrou, serrés.",
                "Visser le collier ouvert au bout du boulon, jusqu’à ce que l’axe du tube serré soit à {nourrice_axe} mm "
                "de la plaque.",
            ),
            quincaillerie=(
                Quincaillerie("Collier isophonique 32–36 mm", "COLLIER-ISO-33", fois(2, _NOURRICE_N)),
                Quincaillerie("Boulon M8×50, un par collier", "INOX-TH-M8x50", fois(2, _NOURRICE_N)),
                Quincaillerie("Rondelle M8, deux par boulon", "INOX-RONDELLE-M8", fois(4, _NOURRICE_N)),
                Quincaillerie("Écrou frein M8, un par boulon", "INOX-ECROU-FREIN-M8", fois(2, _NOURRICE_N)),
            ),
            outils=("Deux clés plates de 13", _METRE),
            reglage="Les deux colliers sont l’un au-dessus de l’autre, ouverts vers la porte.",
            vue=de_face, detail=_d_colliers,
        ),
        SousEtape(
            **commun, operation="vérifier", pose=False,
            titre="Vérifier la fermeture du coffret",
            consignes=(
                "Fermer la porte sur une feuille de papier, à chaque coin, et tirer la feuille.",
                "Boucher les trous des presse-étoupes et des câbles, puis arroser le dessus et la porte au jet.",
            ),
            outils=("Feuille de papier", "Tuyau d’arrosage", "Chiffon sec"),
            reglage="La feuille ne glisse pas, et aucune goutte n’est entrée.",
            vue=seul, detail=_d_fermeture,
        ),
    )


def _sous_etapes_mur() -> tuple[SousEtape, ...]:
    commun = dict(partie=_P_MUR, pieces=_COFFRET, pose=False)
    mur = Vue(montrees=(), contexte=_BARDAGE, cadre=_COFFRET, marge=130, direction=PIGNON)
    return (
        SousEtape(
            **commun, operation="tracer",
            titre="Tracer la place du coffret sur le mur",
            consignes=(
                "Le coffret va debout sur le mur du pignon technique, à l’angle arrière, dehors : on l’ouvre depuis le "
                "sol, derrière l’abri.",
                "Tracer sur le bardage le trait de son dessous, {coffret_phe} cm au-dessus de la PHE, puis celui de son "
                "dos et celui de son dessus.",
            ),
            outils=(_NIVEAU + " de 1 m", "Équerre", _METRE),
            reglage="Les deux traits couchés sont de niveau, et celui du dos d’aplomb.",
            vue=mur, detail=_d_tracer_coffret,
        ),
        SousEtape(
            **commun, operation="percer",
            titre="Percer les équerres du coffret",
            consignes=(
                "L’équerre est déjà percée, mais sa fiche ne dit pas où : garder ses trous s’ils tombent à ces places, "
                "sinon la percer.",
                "Percer l’autre équerre pareille, en miroir : elle va sous le coffret.",
            ),
            outils=("Perceuse et forets à métaux Ø 4,5 et Ø 6,5", "Étau", "Pointeau et marteau", _METRE),
            reglage="Une vis de 6 passe dans l’aile du mur, une vis M4 dans celle du coffret.",
            vue=Vue(montrees=(), direction=PAR_LA_PORTE), detail=_d_percer_equerres,
        ),
        SousEtape(
            **commun, operation="fixer",
            titre="Boulonner les équerres sur le coffret",
            consignes=(
                "Une équerre sur le dessus, son aile libre vers le haut ; une sous le dessous, son aile libre vers le "
                "bas. Les têtes des vis sont dehors, les écrous dedans.",
            ),
            quincaillerie=(
                Quincaillerie("Équerre galvanisée 40×60×60, deux", fixations.EQUERRE, fois(2, _COFFRET_N)),
                *_m4(fois(4, _COFFRET_N), "deux par équerre"),
            ),
            outils=(_CLES_M4, _METRE),
            reglage=("Le dos des deux ailes libres dépasse le flanc du coffret de {coffret_mur} mm : c’est la place des "
                     "charnières contre le bardage."),
            vue=Vue(montrees=_COFFRET, cadre=_COFFRET, marge=80, direction=ARRIERE), detail=_d_equerres_coffret,
        ),
        SousEtape(
            **commun, operation="percer",
            titre="Percer les avant-trous du mur",
            consignes=(
                "Présenter le coffret sur ses traits, le caler, et marquer les quatre trous à travers les ailes des "
                "équerres. L’ossature est derrière eux.",
                "Retirer le coffret et percer.",
            ),
            outils=("Perceuse et foret à bois Ø 4, long de 100 mm", _METRE),
            reglage="Le foret sort du bois clair sur toute la profondeur : il est dans l’ossature, pas à côté.",
            vue=mur, detail=_d_percer_mur,
        ),
        SousEtape(
            **commun, operation="fixer",
            titre="Visser le coffret au mur",
            consignes=(
                "Remettre le coffret en place, sa porte vers l’arrière, et visser les deux vis du haut, puis celles du "
                "bas.",
            ),
            quincaillerie=(Quincaillerie("Vis inox A2 6×100, deux par équerre", fixations.VIS_100,
                                         fois(4, _COFFRET_N)),),
            outils=(_EMBOUT_25, _NIVEAU, _METRE),
            reglage=("Le coffret est d’aplomb et ne bouge pas quand on tire sa porte, qui s’ouvre sans toucher le "
                     "bardage. Son dessous est à {coffret_sol} m du sol."),
            vue=Vue(montrees=_COFFRET, contexte=_BARDAGE, cadre=_COFFRET, marge=130, direction=PIGNON),
            detail=_d_visser_coffret,
        ),
    )


def _sous_etapes_arrivee() -> tuple[SousEtape, ...]:
    tubes = tuple(f"Arrivée de la nourrice {k}" for k in (1, 2, 3))
    console = _PLATEAU + _TECHNIQUE
    tout = _ARRIVEE + _COUDES_ARRIVEE
    return (
        SousEtape(
            partie=_P_ARRIVEE, operation="couper", pose=False,
            titre="Couper les tubes de l’arrivée",
            consignes=("L’arrivée va du coffret technique au coffret de la nourrice, en trois tubes PE 25 et deux "
                       "coudes : {arrivee_long} m en tout.", _MARQUER),
            pieces=_ARRIVEE, outils=_COUPE,
            reglage="Chaque bout est coupé droit, sans bavure, son trait de feutre à {emboitement} mm.",
            vue=Vue(montrees=_ARRIVEE, direction=PAR_LA_PORTE), detail=_d_couper_arrivee,
        ),
        SousEtape(
            partie=_P_ARRIVEE, operation="fixer",
            titre="Raccorder le premier tube au coffret technique",
            consignes=(
                "Fermer la vanne générale : elle le reste jusqu’au réglage du réducteur.",
                "Visser le raccord au dos du coffret technique, sur la sortie du compteur. " + _FILETAGE,
                _SERRER,
            ),
            pieces=(tubes[0],),
            quincaillerie=(Quincaillerie("Raccord à compression PE 25 × ¾″ mâle", "RACCORD-PE-25-M34",
                                         _COFFRET_N),),
            outils=(_CLES, _PTFE, _METRE),
            reglage="Le tube court au-dessus du plateau, à {arrivee_plateau} mm de son dessus, et ne glisse pas quand on le tire.",
            vue=Vue(montrees=(tubes[0],), contexte=console, cadre=(tubes[0],), marge=130, direction=DESSUS),
            detail=_d_premier_tube,
        ),
        SousEtape(
            partie=_P_ARRIVEE, operation="poser",
            titre="Monter les coudes de l’arrivée",
            consignes=(
                "Serrer le premier coude au bout du premier tube, couché, puis le deuxième tube, puis le second coude, "
                "sa sortie vers le haut.",
                _SERRER,
            ),
            pieces=(tubes[1],) + _COUDES_ARRIVEE,
            outils=("Clé à molette", _NIVEAU, _METRE),
            reglage="Le second coude est à l’aplomb du presse-étoupe du dessous du coffret.",
            vue=Vue(montrees=(tubes[1],) + _COUDES_ARRIVEE, contexte=console + (tubes[0],) + _COFFRET, cadre=tout, marge=60,
                    direction=DESSUS),
            detail=_d_coudes_arrivee,
        ),
        SousEtape(
            partie=_P_ARRIVEE, operation="poser",
            titre="Entrer l’arrivée dans le coffret",
            consignes=(
                "Porte ouverte, descendre le troisième tube par le presse-étoupe et le serrer dans le coude.",
                "Laisser le presse-étoupe desserré : en appuyant sur le coude, le tube doit pouvoir descendre de 6 cm, "
                "pour laisser entrer la nourrice au-dessus de lui.",
            ),
            pieces=(tubes[2],),
            outils=("Clé à molette", _METRE),
            reglage="Le coude relâché, le bout du tube revient à sa hauteur, d’aplomb sous les colliers.",
            vue=_dans((tubes[2],), ("Coude de l’arrivée 2", tubes[1]), marge=150), detail=_d_entrer_arrivee,
        ),
        SousEtape(
            partie=_P_ARRIVEE, operation="fixer", pose=False,
            titre="Attacher l’arrivée au plateau",
            consignes=(
                "Passer chaque attache autour du tube et d’un barreau du caillebotis, et la serrer sans pincer le tube.",
                "Entre le plateau et le coffret, le tube reste libre : il doit pouvoir descendre avec son coude.",
            ),
            pieces=_ARRIVEE,
            quincaillerie=(Quincaillerie("Attache résistante aux UV", "ATTACHE-UV-9x185",
                                         lambda bloc: len(n.attaches(bloc))),),
            outils=("Pince coupante", _METRE),
            reglage="Le tube ne bouge plus sur le plateau, sans pli ni point haut.",
            vue=Vue(montrees=(tubes[0], tubes[1]), contexte=console + _COUDES_ARRIVEE, cadre=(tubes[0],), marge=130,
                    direction=DESSUS),
            detail=_d_attaches,
        ),
    )


def _sous_etapes_nourrice() -> tuple[SousEtape, ...]:
    commun = dict(partie=_P_NOURRICE)
    etabli = "À l’établi : une fois dans le coffret, les vannes n’ont plus la place de tourner. "
    avant_vannes = _REDUCTEUR + _NOURRICE
    return (
        SousEtape(
            **commun, operation="fixer",
            titre="Visser le réducteur sur son raccord",
            consignes=(
                etabli + "Les images montrent chaque organe à la place qu’il aura, coffret ouvert.",
                "Visser le raccord à compression sous le réducteur, du côté où entre l’eau : la flèche du corps s’en "
                "éloigne. " + _FILETAGE,
            ),
            pieces=_REDUCTEUR,
            quincaillerie=(
                Quincaillerie("Raccord à compression PE 25 × ¾″ mâle", "RACCORD-PE-25-M34", _COFFRET_N),
                Quincaillerie("Ruban PTFE, deux rouleaux pour tout le lavage", "RUBAN-PTFE",
                              fois(2, _n("Réducteur de pression"))),
            ),
            outils=(_CLES,),
            reglage="Debout, le raccord en bas, la flèche du réducteur monte.",
            vue=_dans(_REDUCTEUR, ("Arrivée de la nourrice 3",)), detail=_d_reducteur,
        ),
        SousEtape(
            **commun, operation="fixer",
            titre="Visser les deux tés réduits",
            consignes=(
                "Sur la sortie du réducteur : un mamelon, un té réduit, un mamelon, le second té réduit. " + _FILETAGE,
                "La branche du premier té regarde la porte, pour le manomètre ; celle du second est à l’opposé du "
                "pignon, pour la purge.",
            ),
            pieces=_NOURRICE,
            quincaillerie=(
                Quincaillerie("Té réduit laiton ¾″ × ½″ × ¾″", "TE-LAITON-34-12", fois(2, _NOURRICE_N)),
                Quincaillerie("Mamelon laiton ¾″, un sous chaque té", "MAMELON-LAITON-34", fois(2, _NOURRICE_N)),
            ),
            outils=(_CLES, _PTFE, "Équerre", _METRE),
            reglage=("Les deux branches sont d’équerre l’une avec l’autre. Les cotes supposent {collier_jonction} mm de "
                     "mamelon visible entre deux raccords."),
            vue=_dans(_NOURRICE, _REDUCTEUR), detail=_d_tes_reduits,
        ),
        SousEtape(
            **commun, operation="fixer", pose=False,
            titre="Visser le té égal",
            consignes=(
                "Un mamelon sur le second té réduit, puis le té égal. " + _FILETAGE,
                "Sa branche regarde du même côté que celle de la purge. Sa sortie du haut est le départ de la façade.",
            ),
            pieces=_NOURRICE,
            quincaillerie=(Quincaillerie("Mamelon laiton ¾″", "MAMELON-LAITON-34", _NOURRICE_N),),
            outils=(_CLES, _PTFE, _METRE),
            reglage="Les deux branches du même côté sont l’une au-dessus de l’autre.",
            vue=_dans(_NOURRICE, _REDUCTEUR), detail=_d_te_egal,
        ),
        SousEtape(
            **commun, operation="fixer", pose=False,
            titre="Visser le second départ",
            consignes=(
                "Le tube fileté de 60 mm dans la branche du té égal, puis le coude au bout, sa sortie vers le haut : "
                "c’est le départ de l’arrière. " + _FILETAGE,
            ),
            pieces=_NOURRICE,
            quincaillerie=(
                Quincaillerie("Tube fileté laiton ¾″ de 60 mm", "MAMELON-LAITON-34x60", _NOURRICE_N),
                Quincaillerie("Coude laiton ¾″", "COUDE-LAITON-34", _NOURRICE_N),
            ),
            outils=(_CLES, _PTFE, _METRE),
            reglage="Les deux départs sont parallèles, à {vannes_ecart} mm d’axe en axe, et leurs hauts au même niveau.",
            vue=_dans(_NOURRICE, _REDUCTEUR), detail=_d_second_depart,
        ),
        SousEtape(
            **commun, operation="fixer", pose=False,
            titre="Visser la réduction du manomètre",
            consignes=("La réduction dans la branche du premier té, celle qui regarde la porte. " + _FILETAGE,),
            pieces=_NOURRICE,
            quincaillerie=(Quincaillerie("Réduction laiton ½″ mâle × ¼″ femelle", "REDUCTION-LAITON-12-14",
                                         _n("Manomètre")),),
            outils=(_CLES, _PTFE),
            reglage="La réduction est serrée, son trou de ¼″ vers la porte.",
            vue=_dans(_NOURRICE, _REDUCTEUR), detail=_d_reduction,
        ),
        SousEtape(
            **commun, operation="poser",
            titre="Visser le manomètre",
            consignes=(
                "Visser le manomètre (0 à 6 bar) dans la réduction, au ruban PTFE, en serrant par son six-pans, jamais "
                "par le boîtier.",
            ),
            pieces=_MANOMETRE,
            outils=("Clé à molette", _PTFE),
            reglage="Le cadran est droit et regarde la porte, l’aiguille sur 0. Il sera à {manometre_sol} m du sol.",
            vue=_dans(_MANOMETRE, avant_vannes), detail=_d_manometre,
        ),
        SousEtape(
            **commun, operation="poser",
            titre="Visser le robinet de purge",
            consignes=(
                "Le visser par son bout mâle dans la branche du second té, son levier vers la porte, et le fermer. "
                + _FILETAGE,
            ),
            pieces=_PURGE,
            outils=(_CLES, _PTFE),
            reglage=("Fermé, le levier est en travers du robinet ; ouvert, dans son axe. Il sera à {purge_sol} m du sol : "
                     "un récipient tient dessous."),
            vue=_dans(_PURGE, avant_vannes + _MANOMETRE), detail=_d_purge,
        ),
        SousEtape(
            **commun, operation="poser",
            titre="Visser les corps des vannes",
            consignes=(
                "Un mamelon sur chaque départ, puis le corps de la vanne, debout, sa platine vers la porte. " + _FILETAGE,
                "La vanne de la façade est sur le té égal, celle de l’arrière sur le coude.",
            ),
            pieces=_VANNES,
            quincaillerie=(Quincaillerie("Mamelon laiton ¾″, un sous chaque vanne", "MAMELON-LAITON-34", _VANNE_N),),
            outils=(_CLES, _PTFE, _METRE),
            reglage="Les deux platines sont dans le même plan, face à la porte.",
            vue=_dans(_VANNES, avant_vannes + _MANOMETRE + _PURGE), detail=_d_vannes,
        ),
        SousEtape(
            **commun, operation="poser", pose=False,
            titre="Loger la nourrice dans ses colliers",
            consignes=(
                "Appuyer sur le coude de l’arrivée pour descendre son tube, entrer la nourrice par la porte et la poser "
                "dans les deux colliers ouverts.",
                "Les fermer sur les jonctions des tés, sans serrer à fond, et mettre la nourrice d’aplomb.",
                "Serrer les colliers. Ils prennent de 32 à 36 mm : mesurer la pièce serrée avant.",
            ),
            pieces=avant_vannes + _VANNES,
            outils=("Tournevis plat", _NIVEAU, _METRE),
            reglage="La nourrice est d’aplomb, son tube de 60 de niveau, et elle ne bouge plus.",
            vue=_dans(avant_vannes + _VANNES, _MANOMETRE + _PURGE), detail=_d_loger,
        ),
        SousEtape(
            **commun, operation="poser", pose=False,
            titre="Raccorder l’arrivée au réducteur",
            consignes=(
                "Remonter le tube à travers l’écrou du raccord jusqu’à son trait de feutre, serrer l’écrou à la main, "
                "puis d’un quart de tour à la clé.",
                "Serrer la bague du presse-étoupe sur le tube.",
            ),
            pieces=("Arrivée de la nourrice 3",),
            outils=("Clé à molette",),
            reglage="Le trait de feutre a disparu dans l’écrou, et le tube ne glisse pas quand on le tire.",
            vue=_dans(("Arrivée de la nourrice 3",), avant_vannes + _MANOMETRE + _PURGE + _VANNES), detail=_d_raccorder_arrivee,
        ),
        SousEtape(
            **commun, operation="fixer", pose=False,
            titre="Emboîter les servomoteurs",
            consignes=(
                "Tourner chaque vanne en position fermée, poser son servomoteur sur la platine et serrer l’écrou livré "
                "avec lui.",
            ),
            pieces=_VANNES,
            quincaillerie=(Quincaillerie("Servomoteur 24 V, un par vanne", "SERVOMOTEUR-24V-S90", _VANNE_N),),
            outils=("Clé plate à la taille de l’écrou livré", _METRE),
            reglage="Les deux servomoteurs ne se touchent pas, et la porte se ferme devant eux.",
            vue=_dans(_VANNES, avant_vannes + _MANOMETRE + _PURGE), detail=_d_servomoteurs,
        ),
        SousEtape(
            **commun, operation="fixer", pose=False,
            titre="Brancher les câbles des servomoteurs",
            consignes=(
                "Visser le connecteur d’un câble sur chaque servomoteur, faire sortir le câble par un des deux trous du "
                "dessous, puis boucher le trou autour de lui avec une chute du joint en mousse.",
                "Mener les câbles au coffret technique avec l’arrivée. Ils se branchent en 24 V, jamais sur le secteur : "
                "demander au vendeur le rôle de chaque fil avant.",
            ),
            pieces=_VANNES,
            quincaillerie=(Quincaillerie("Câble M12 5 pôles de 5 m, un par servomoteur", "CABLE-M12-5", _VANNE_N),),
            outils=("Cutter", "Tournevis d’électricien"),
            reglage="Commandée depuis le coffret technique, chaque vanne s’ouvre puis se referme.",
            vue=_dans(_VANNES, avant_vannes + _MANOMETRE + _PURGE), detail=_d_cables,
        ),
        SousEtape(
            partie=_P_REGLAGE, operation="régler", pose=False,
            titre="Régler le réducteur",
            consignes=(
                "Vannes de zone et purge fermées, ouvrir la vanne générale au coffret technique : la nourrice se remplit.",
                "Desserrer le contre-écrou du réducteur, s’il en a un, et tourner sa vis (vers la droite pour monter, "
                "vers la gauche pour baisser) jusqu’à lire {reglage} bar au manomètre, puis resserrer.",
                "Ce réglage donne {pression_buses} bar aux buses : il compense la montée de {denivele} m jusqu’aux buses "
                "de la façade ({montee_bar} bar) et les pertes du tube et de ses coudes ({tuyau_bar} bar).",
            ),
            pieces=_REDUCTEUR + _MANOMETRE,
            outils=("Clé à molette",),
            reglage="Le manomètre affiche {reglage} bar, et n’en bouge plus.",
            vue=_dans(_REDUCTEUR + _MANOMETRE, _NOURRICE + _PURGE + _VANNES + ("Arrivée de la nourrice 3",)),
            detail=_d_regler,
        ),
        SousEtape(
            partie=_P_REGLAGE, operation="vérifier", pose=False,
            titre="Éprouver l’étanchéité de la nourrice",
            consignes=(
                "Refermer la vanne générale, lire le manomètre et attendre quinze minutes.",
                "Passer un chiffon sec sur chaque raccord.",
            ),
            pieces=_ORGANES,
            outils=("Montre", "Chiffon sec"),
            reglage="L’aiguille du manomètre n’a pas bougé et le chiffon reste sec : la nourrice est étanche.",
            vue=_dans(_ORGANES, ("Arrivée de la nourrice 3",)), detail=_d_etancheite,
        ),
    )


def _sous_etapes_supports() -> tuple[SousEtape, ...]:
    commun = dict(partie=_P_SUPPORTS)
    mur = dict(contexte=_BARDAGE + _COFFRET, cadre=_SUPPORTS + _COFFRET, marge=60, direction=PIGNON)
    seul = Vue(montrees=(_SUPPORT,), cadre=(_SUPPORT,), marge=70, direction=ARRIERE)
    return (
        SousEtape(
            **commun, operation="poser",
            titre="Visser les raccords des lignes sur les vannes",
            consignes=("Un raccord à compression sur la sortie de chaque vanne, l’écrou vers le haut. " + _FILETAGE,),
            pieces=_RACCORDS,
            outils=(_CLES, _PTFE),
            reglage="Un bout de tube passé par le presse-étoupe du dessus entre dans le raccord sans forcer.",
            vue=_dans(_RACCORDS, _ORGANES), detail=_d_raccords,
        ),
        SousEtape(
            **commun, operation="couper", pose=False,
            titre="Couper les supports",
            consignes=(
                "Dehors, les deux lignes montent devant le bardage sans le toucher : {supports} planchettes debout "
                "contre lui portent leurs colliers.",
                "Les couper dans une chute du contreplaqué de 15 mm du fond des bacs de rétention.",
            ),
            pieces=_SUPPORTS,
            outils=("Scie circulaire à lame fine", "Équerre", _METRE),
            reglage="Les {supports} supports sont pareils, leurs coins d’équerre.",
            vue=seul, detail=_d_couper_supports,
        ),
        SousEtape(
            **commun, operation="percer", pose=False,
            titre="Percer les supports",
            consignes=(
                "Serrer les {supports} supports l’un sur l’autre et percer les trous de l’équerre à travers tous.",
                "Percer ensuite les avant-trous des colliers sur la face avant de chacun.",
            ),
            pieces=_SUPPORTS,
            outils=("Perceuse et forets Ø 4,5 et Ø 2,5", "Serre-joints", _METRE),
            reglage="Les avant-trous des colliers ne traversent pas.",
            vue=seul, detail=_d_percer_supports,
        ),
        SousEtape(
            **commun, operation="percer", pose=False,
            titre="Percer les équerres des supports",
            consignes=("Comme celles du coffret : garder les trous de l’équerre s’ils tombent à ces places, sinon la "
                       "percer. Les trois sont pareilles.",),
            pieces=_SUPPORTS,
            outils=("Perceuse et forets à métaux Ø 4,5 et Ø 6,5", "Étau", "Pointeau et marteau", _METRE),
            reglage="Une vis de 6 passe dans l’aile du mur, une vis M4 dans l’autre.",
            vue=Vue(montrees=(), direction=PAR_LA_PORTE), detail=_d_percer_equerres_supports,
        ),
        SousEtape(
            **commun, operation="fixer",
            titre="Boulonner les équerres sur les supports",
            consignes=("L’équerre derrière le support, son autre aile au ras du bout qui ira contre le mur.",),
            pieces=_SUPPORTS,
            quincaillerie=(
                Quincaillerie("Équerre galvanisée 40×60×60, une par support", fixations.EQUERRE, _SUPPORT_N),
                *_m4(fois(2, _SUPPORT_N), "deux par support"),
            ),
            outils=(_CLES_M4, _METRE),
            reglage="Posé debout sur l’aile du mur, le support est d’équerre.",
            vue=Vue(montrees=(_SUPPORT,), cadre=(_SUPPORT,), marge=70, direction=COTE_PIGNON),
            detail=_d_equerres_supports,
        ),
        SousEtape(
            **commun, operation="tracer", pose=False,
            titre="Tracer la place des supports",
            consignes=(
                "Tracer d’aplomb, au-dessus du coffret, le trait où viendra la face avant des supports, puis le "
                "milieu de chacun.",
            ),
            pieces=_SUPPORTS,
            outils=(_NIVEAU + " de 1 m", "Escabeau", _METRE),
            reglage=("Un fil à plomb pendu au presse-étoupe de la façade reste à {support_tubes} mm en arrière du trait "
                     "sur toute la hauteur."),
            vue=Vue(montrees=(), **mur), detail=_d_tracer_supports,
        ),
        SousEtape(
            **commun, operation="percer", pose=False,
            titre="Percer les avant-trous des supports",
            consignes=("Présenter chaque support sur ses traits, marquer les deux trous à travers l’aile du mur, puis "
                       "percer dans l’ossature.",),
            pieces=_SUPPORTS,
            outils=("Perceuse et foret à bois Ø 4, long de 100 mm", "Escabeau", _METRE),
            reglage="Le foret sort du bois clair sur toute la profondeur : il est dans l’ossature.",
            vue=Vue(montrees=(), **mur), detail=_d_percer_mur_supports,
        ),
        SousEtape(
            **commun, operation="fixer", pose=False,
            titre="Visser les supports au mur",
            consignes=("Visser chaque support par l’aile libre de son équerre, sa face vers l’arrière.",),
            pieces=_SUPPORTS,
            quincaillerie=(Quincaillerie("Vis inox A2 6×100, deux par support", fixations.VIS_100,
                                         fois(2, _SUPPORT_N)),),
            outils=(_EMBOUT_25, "Escabeau", _NIVEAU, _METRE),
            reglage="Les trois faces sont dans le même plan : une règle posée dessus les touche toutes.",
            vue=Vue(montrees=_SUPPORTS, **mur), detail=_d_visser_supports,
        ),
        SousEtape(
            **commun, operation="fixer", pose=False,
            titre="Visser les colliers des montées",
            consignes=(
                "Deux colliers ouverts par support, un par ligne. Le tube passe à {support_tubes} mm du support : si "
                "l’axe du collier reçu est plus près, le caler avec une chute de PVC.",
            ),
            pieces=_SUPPORTS,
            quincaillerie=_quincaillerie_colliers("colliers dehors"),
            outils=("Visseuse et embout TX20", _METRE),
            reglage="Les colliers sont à l’aplomb des deux presse-étoupes.",
            vue=Vue(montrees=(_SUPPORT,), cadre=(_SUPPORT,), marge=80, direction=ARRIERE),
            detail=_d_colliers_dehors,
        ),
    )


def _sous_etapes_ligne(mur: str) -> tuple[SousEtape, ...]:
    arriere = mur == "arrière"
    partie = _P_LIGNE[mur]
    dernier_pignon = _murs(mur) - 1
    ligne = _zone(mur)
    dehors = tuple(_tube(mur, k) for k in (1, 2, 3))
    pignon_ = tuple(_tube(mur, k) for k in range(4, dernier_pignon + 1))
    au_mur = tuple(_tube(mur, k) for k in range(_murs(mur), _murs(mur) + n.BUSES_PAR_MUR + 1))
    coudes_dehors = (_coude(mur, 1), _coude(mur, 2))
    coudes_dedans = tuple(_coude(mur, k) for k in range(3, dernier_pignon + 1))
    tes = (f"Té de la buse zone {mur} ",)
    bouchon = (f"Bouchon de la ligne zone {mur} 1",)
    cle = "arr" if arriere else "fac"
    de_la_piece = _depuis_la_piece(mur)
    tout_dehors = dehors + coudes_dehors
    tout_pignon = pignon_ + coudes_dedans
    etapes = [
        SousEtape(
            partie=partie, operation="couper", pose=False,
            titre=f"Couper les tubes de dehors, ligne {ligne}",
            consignes=(f"Dehors, la ligne {ligne} a trois tubes : la montée, le retour vers la façade et l’entrée dans "
                       "l’abri.", _MARQUER),
            pieces=dehors, outils=_COUPE,
            reglage="Chaque bout est coupé droit, sans bavure, son trait de feutre à {emboitement} mm.",
            vue=Vue(montrees=dehors, direction=PAR_LA_PORTE), detail=_couper_dehors(mur),
        ),
        SousEtape(
            partie=partie, operation="poser",
            titre=f"Monter la ligne {ligne} dehors",
            consignes=(
                "Enfoncer le premier tube dans le raccord de sa vanne par le presse-étoupe du dessus, serrer l’écrou et "
                "le presse-étoupe, puis fermer les colliers des supports.",
                "Monter ensuite le coude, le tube qui va vers la façade, le second coude et le tube qui entre dans "
                "l’abri par le passage des lignes, à {passage} cm de la face intérieure du mur arrière. " + _SERRER,
            ),
            pieces=tout_dehors,
            outils=("Clé à molette", "Escabeau", _NIVEAU, _METRE),
            reglage="Le tube couché est de niveau ou descend à peine vers la montée, jamais vers l’abri.",
            vue=Vue(montrees=tout_dehors, contexte=_BARDAGE + _COFFRET + _SUPPORTS + ((_tube("arrière", 1),) if not arriere else ()),
                    cadre=tout_dehors + _COFFRET, marge=60, direction=PIGNON),
            detail=_monter_dehors(mur),
        ),
        SousEtape(
            partie=partie, operation="tracer", pose=False,
            titre=f"Tracer la ligne {ligne} sur le pignon",
            consignes=(
                f"Dedans, tracer l’axe du tube sur la face intérieure du pignon : il entre à {{passage_{cle}}} m du sol de "
                f"l’abri et court le long du mur à {{mur_{cle}}} m.",
                "Prolonger le trait du haut sur le mur, au niveau, jusqu’au pignon du fond.",
            ),
            pieces=pignon_,
            outils=(_NIVEAU + " de 1 m", "Escabeau", _METRE),
            reglage="Le trait du mur est de niveau d’un pignon à l’autre."
                    if arriere else "Le trait du pignon passe au-dessus des gaines, et celui du mur est de niveau.",
            vue=Vue(montrees=(), contexte=(), direction=FOND, bouts=BOUTS_DEDANS), detail=_tracer_dedans(mur),
        ),
        SousEtape(
            partie=partie, operation="couper", pose=False,
            titre=f"Couper les tubes du pignon, ligne {ligne}",
            consignes=(_MARQUER,),
            pieces=pignon_, outils=_COUPE,
            reglage="Chaque bout est coupé droit, sans bavure, son trait de feutre à {emboitement} mm.",
            vue=Vue(montrees=pignon_, direction=FOND, bouts=BOUTS_DEDANS), detail=_couper_pignon(mur, 4, dernier_pignon),
        ),
        SousEtape(
            partie=partie, operation="poser",
            titre=f"Monter la ligne {ligne} le long du pignon",
            consignes=(
                "Du passage à l’angle du mur, serrer chaque coude puis chaque tube, l’axe sur le trait, à "
                "{ligne_recul} mm du pignon. " + _SERRER,
            ) + (() if arriere else ("La ligne monte juste avant le couloir, à {couloir} cm de la façade : il garde sa "
                                     "hauteur libre.",)),
            pieces=tout_pignon,
            outils=("Clé à molette", "Escabeau", _NIVEAU, _METRE),
            reglage="Les tubes couchés descendent à peine vers le passage : à la purge, l’eau repart vers la nourrice.",
            vue=Vue(montrees=tout_pignon, contexte=(dehors[2],), cadre=tout_pignon, marge=90, direction=FOND, bouts=BOUTS_DEDANS),
            detail=_monter_pignon(mur),
        ),
        SousEtape(
            partie=partie, operation="couper", pose=False,
            titre=f"Couper les tubes du mur {ligne}",
            consignes=("Un tube du coude au premier té, un entre deux tés, un du dernier té au bouchon.", _MARQUER),
            pieces=au_mur, outils=_COUPE,
            reglage="Les trois tubes d’entre deux tés ont la même longueur.",
            vue=Vue(montrees=au_mur, direction=de_la_piece, bouts=BOUTS_DEDANS), detail=_couper_mur(mur),
        ),
        SousEtape(
            partie=partie, operation="poser",
            titre=f"Monter la ligne et les tés du mur {ligne}",
            consignes=(
                "Depuis le coude de l’angle : un tube, un té, et ainsi de suite, {buses_mur} tés en tout, la dérivation "
                "½″ de chacun vers le bas. " + _SERRER,
            ),
            pieces=au_mur + tes,
            outils=("Clé à molette", "Escabeau", _NIVEAU, _METRE),
            reglage="Chaque dérivation est d’aplomb : un niveau posé contre elle le dit.",
            vue=Vue(montrees=au_mur + tes, contexte=(coudes_dedans[-1],), direction=de_la_piece, bouts=BOUTS_DEDANS),
            detail=_poser_tes(mur),
        ),
        SousEtape(
            partie=partie, operation="poser",
            titre=f"Boucher la ligne {ligne}",
            consignes=("Serrer le bouchon à compression au bout du dernier tube, à {bouchon_depasse} mm de l’axe de la "
                       "dernière buse.",),
            pieces=bouchon,
            outils=("Clé à molette", "Escabeau", _METRE),
            reglage="Le tube est enfoncé jusqu’à son trait de feutre, et le bouchon ne touche pas le pignon du fond.",
            vue=Vue(montrees=bouchon, contexte=au_mur[-1:] + (f"Té de la buse zone {mur} {n.BUSES_PAR_MUR}",), cadre=bouchon,
                    marge=240, direction=de_la_piece, bouts=BOUTS_DEDANS),
            detail=_poser_bouchon(mur),
        ),
        SousEtape(
            partie=partie, operation="fixer", pose=False,
            titre=f"Visser les colliers de la ligne {ligne}",
            consignes=(
                "Un collier tous les {collier} cm au plus, vissé dans la lame de PVC du mur : il ne porte que le tube "
                "plein d’eau.",
                "Le tube passe à {ligne_recul} mm du mur : si l’axe du collier reçu est plus près, le caler avec une "
                "chute de PVC.",
            ),
            pieces=au_mur + pignon_,
            quincaillerie=_quincaillerie_colliers(f"colliers {mur}"),
            outils=("Visseuse et embout TX20", "Escabeau", _METRE),
            reglage="Aucun tube couché ne pend entre deux colliers, et il descend à peine vers la nourrice.",
            vue=Vue(montrees=au_mur + pignon_, contexte=coudes_dedans + tes + bouchon, direction=DESSUS, bouts=BOUTS_DEDANS),
            detail=_visser_colliers(mur),
        ),
    ]
    if not arriere:
        etapes.append(SousEtape(
            partie=partie, operation="fixer", pose=False,
            titre="Visser le collier de la montée",
            consignes=("Un collier au milieu de la montée, contre le pignon, calé comme les autres.",),
            pieces=(_tube(mur, 5),),
            quincaillerie=_quincaillerie_colliers("colliers des montées"),
            outils=("Visseuse et embout TX20", "Escabeau", _METRE),
            reglage="La montée est d’aplomb et ne bouge plus.",
            vue=Vue(montrees=(_tube(mur, 5),), contexte=coudes_dedans + pignon_, cadre=(_tube(mur, 5),), marge=120,
                    direction=FOND, bouts=BOUTS_DEDANS),
            detail=_d_collier_montee,
        ))
    return tuple(etapes)


def _sous_etapes_buses() -> tuple[SousEtape, ...]:
    te = ("Té de la buse zone arrière 1",)
    adaptateur, buse = ("Adaptateur PA-8S zone arrière 1",), ("Buse 8 VAN ",)
    lignes = tuple(f"{d} zone {mur} " for mur in n.VANNES_X for d in ("Ligne de lavage", "Coude de la ligne"))
    return (
        SousEtape(
            partie=_P_BUSES, operation="poser",
            titre="Visser les adaptateurs PA-8S",
            consignes=(
                "En essayer un sur un té avant d’acheter les autres : sa page laisse un doute entre deux filetages ½″ "
                "(BSP ou NPT).",
                "Cinq tours de ruban PTFE sur la dérivation du té, puis visser l’adaptateur à la main, sans outil.",
            ),
            pieces=("Adaptateur PA-8S ",),
            outils=(_PTFE, "Escabeau"),
            reglage="L’adaptateur est d’aplomb et ne tourne plus sur le té. Son haut est à {te_sous} mm sous l’axe de la ligne.",
            vue=Vue(montrees=adaptateur, contexte=te + (_tube("arrière", 6), _tube("arrière", 7)), cadre=adaptateur, marge=110,
                    direction=FACADE, bouts=BOUTS_DEDANS),
            detail=_d_adaptateurs,
        ),
        SousEtape(
            partie=_P_BUSES, operation="poser",
            titre="Visser les buses",
            consignes=("Une buse Rain Bird 8 VAN par adaptateur, {buses} en tout, vissée à la main, sans ruban.",),
            pieces=buse,
            outils=("Escabeau", _METRE),
            reglage=("Le dessous des buses est à {buse_fac} m du sol de l’abri côté façade, à {buse_arr} m côté arrière."),
            vue=Vue(montrees=buse, contexte=("Adaptateur PA-8S ", "Té de la buse ") + lignes, cadre=buse, marge=150,
                    direction=FOND, bouts=BOUTS_DEDANS),
            detail=_poser_buses,
        ),
        SousEtape(
            partie=_P_BUSES, operation="régler", pose=False,
            titre="Régler le demi-cercle des buses",
            consignes=(
                "Tourner la couronne de la buse jusqu’à ce que le secteur ouvert fasse un demi-tour, puis la buse "
                "entière pour que ses deux bords longent le mur.",
                "La vis du dessus raccourcit la portée si un jet mouille au-delà de ce qu’il doit laver.",
            ),
            pieces=buse,
            outils=("Petit tournevis plat", "Escabeau"),
            reglage="Les jets de deux buses voisines se rejoignent, et le mur au-dessus reste sec.",
            vue=Vue(montrees=("Buse 8 VAN zone arrière ",), contexte=("Té de la buse zone arrière ",), direction=DESSUS, bouts=BOUTS_DEDANS),
            detail=_d_regler_buses,
        ),
        SousEtape(
            partie=_P_BUSES, operation="vérifier", pose=False,
            titre="Essayer chaque zone",
            consignes=(
                "Rouvrir la vanne générale, puis la vanne de la zone façade depuis le coffret technique : ses "
                "{buses_mur} buses arrosent. La refermer, puis faire de même avec l’arrière.",
                "Pendant l’essai, suivre chaque ligne du coffret au bouchon, un chiffon sec à la main.",
            ),
            pieces=buse + _MANOMETRE,
            outils=("Chiffon sec", "Escabeau"),
            reglage=("Zone ouverte, l’aiguille du manomètre reste près de {reglage} bar, chaque buse arrose son "
                     "demi-cercle et aucun raccord ne goutte."),
            vue=Vue(montrees=buse + lignes, contexte=_COFFRET, direction=PAR_LA_PORTE), detail=_d_essai,
        ),
        SousEtape(
            partie=_P_BUSES, operation="vérifier", pose=False,
            titre="Purger avant le gel",
            consignes=(
                "Avant le gel, fermer la vanne générale, ouvrir les deux vannes de zone, puis le robinet de purge, un seau dessous. Le "
                "laisser ouvert jusqu’à la dernière goutte : les lignes se vident vers la nourrice.",
                "Le réducteur, sous la purge, garde son eau : desserrer le raccord de l’arrivée sous lui pour le vider.",
            ),
            pieces=_PURGE + _VANNES,
            outils=("Seau", "Clé à molette"),
            reglage="Plus rien ne coule, ni de la purge ni des buses.",
            vue=_dans(_PURGE + _VANNES, _REDUCTEUR + _NOURRICE + _MANOMETRE + _RACCORDS + ("Arrivée de la nourrice 3",)),
            detail=_d_gel,
        ),
    )


LAVAGE = Guide(
    bloc=n.GROUPE_LAVAGE,
    fichier="guide-lavage.json",
    prefixe="guide-lavage",
    titre="Lavage",
    introduction=(
        "Ce bloc se monte à l’étape « {etape} », une fois le préau clos et l’intérieur doublé. On fabrique d’abord le "
        "coffret de la nourrice et on le fixe au pignon technique ; on y amène l’eau, on monte la nourrice, on règle son "
        "réducteur et on l’éprouve avant de lui raccorder quoi que ce soit. Puis les deux lignes, une par zone (arrière, "
        "façade), et enfin les {buses} buses. Les images de la nourrice la montrent dans son coffret ouvert, sa plaque de "
        "montage derrière elle : leurs cotes partent des bords de cette plaque. La vignette « Déjà monté » situe le "
        "coffret sur le mur."
    ),
    sous_etapes=(_sous_etapes_coffret() + _sous_etapes_mur() + _sous_etapes_arrivee() + _sous_etapes_nourrice()
                 + _sous_etapes_supports() + _sous_etapes_ligne("arrière") + _sous_etapes_ligne("façade")
                 + _sous_etapes_buses()),
    cotes=_cotes_lavage,
    lots=fixations.lavage,
    situe=_BARDAGE + ("Bras de console ", "Plateau de console", "Coffret technique 1"),
    bouts=("bout des bras", "pignon technique"),
)
