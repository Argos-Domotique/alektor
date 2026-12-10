"""Le catalogue de quincaillerie : un modèle 3D détaillé par référence de la
catégorie Quincaillerie de la liste chiffrée, avec sa fiche.

La vue d’ensemble (quincaillerie.py) dessine les boulons en simples cylindres,
les connecteurs en plaques sans trous, et ne dessine ni les vis ni le reste. Le
catalogue montre au contraire chaque référence seule, de près :

- la visserie (VISSERIE) : tête, empreinte, tige, filet figuré (des nervures de
  révolution au pas réel, pas une hélice), et pour un boulon l’écrou et les
  deux rondelles vendus avec lui, montés ;
- le reste (AUTRES) : sabots, étriers, équerres et pieds de poteau en tôle
  pliée percée de leurs trous de fixation, ferrures, agrafes et attaches en
  fil, profilés de couverture en tronçon, et les produits (mastic, mousse,
  galvanisation) dans leur contenant figuré.

Les formes viennent des cotes, pas d’un fichier de modèle.

La fiche d’une référence reprend la liste chiffrée (chiffrage.py) : article,
quantité totale (la somme des besoins de tous les sous-ensembles), achat,
conditionnement, prix et sous-ensembles où elle sert. Elle vit dans les
``extras`` du nœud de ``catalogue.glb`` et dans une ligne de
``catalogue.csv``. Les deux sorties sont déterministes, comme les autres
livrables : coordonnées au centième de millimètre, normales au millième,
ordre fixe.

Une référence de quincaillerie chiffrée sans cotes ici est refusée : on ajoute
sa ligne à VISSERIE ou à AUTRES.
"""

from __future__ import annotations

import csv
import io
import json
import math
import struct
from array import array
from dataclasses import dataclass
from typing import Callable

import FreeCAD
import Part

from alektor.chiffrage import QUINCAILLERIE, Chiffrage, unite_accordee
from alektor.export import Rendu, _chunk, _triangles

V = FreeCAD.Vector

PREFIXES_VISSERIE = ("VIS-", "BOULON-", "TIRE-FOND-", "ECROU-", "RONDELLE-")
TOLERANCE_MAILLAGE = 0.1  # mm
ANGLE_MAILLAGE = 22.5  # degrés : 16 facettes autour d’une tige, un filet reste rond
DECIMALES = 5  # m : au centième de millimètre
ECART_MM = 15  # entre deux modèles côte à côte
TRONCON_MM = 250  # longueur figurée d’un profilé vendu au mètre

# Têtes et empreintes
FRAISEE = "fraisée"
FRAISEE_REDUITE = "fraisée réduite"
CYLINDRIQUE = "cylindrique"
HEXAGONALE_CAVALIER = "hexagonale à collerette, rondelle étanche et cavalier"
HEXAGONALE = "hexagonale"
TORX = "Torx"

ZINGUE = "Acier zingué"
INOX = "Inox A2"
GALVANISE = "Acier galvanisé"
LAQUE = "Acier laqué"
ALUMINIUM = "Aluminium"
MOUSSE = "Mousse polyéthylène"
POLYAMIDE = "Polyamide noir"
PLASTIQUE = "Plastique blanc"
FER_BLANC = "Fer-blanc peint"
FINITIONS = {
    ZINGUE: Rendu((0.80, 0.80, 0.70), 0.9, 0.30),
    INOX: Rendu((0.86, 0.87, 0.88), 1.0, 0.20),
    GALVANISE: Rendu((0.78, 0.80, 0.82), 0.9, 0.30),
    LAQUE: Rendu((0.12, 0.13, 0.14), 0.3, 0.50),
    ALUMINIUM: Rendu((0.91, 0.92, 0.92), 1.0, 0.35),
    MOUSSE: Rendu((0.03, 0.03, 0.03), 0.0, 0.95),
    POLYAMIDE: Rendu((0.02, 0.02, 0.02), 0.0, 0.60),
    PLASTIQUE: Rendu((0.85, 0.85, 0.83), 0.0, 0.50),
    FER_BLANC: Rendu((0.55, 0.57, 0.60), 0.6, 0.40),
}


class QuincaillerieSansModele(ValueError):
    """Une référence de quincaillerie de la liste chiffrée n’a pas de cotes."""


def est_visserie(reference: str) -> bool:
    return reference.startswith(PREFIXES_VISSERIE)


# --- Les cotes ------------------------------------------------------------


@dataclass(frozen=True)
class Vis:
    """Une vis : diamètre nominal (crête du filet), longueur (hors tout pour
    une tête fraisée, sous tête sinon), longueur filetée depuis la pointe
    (None : filetée jusqu’à la tête)."""

    diametre_mm: float
    longueur_mm: float
    tete: str
    finition: str
    filetage_mm: float | None = None
    autoforeuse: bool = False
    empreinte: str = TORX

    @property
    def pas_mm(self) -> float:
        return round(0.45 * self.diametre_mm, 2)

    @property
    def description(self) -> str:
        filet = "filetage total" if self.filetage_mm is None else \
            f"filetage {_mm(self.filetage_mm)} mm"
        pointe = ", pointe foret" if self.autoforeuse else ""
        return (f"Vis {_mm(self.diametre_mm)} × {_mm(self.longueur_mm)} mm, tête {self.tete}, "
                f"empreinte {self.empreinte}, {filet}{pointe}, {self.finition.lower()}")


@dataclass(frozen=True)
class Boulon:
    """Un boulon à tête hexagonale ISO, vendu avec son écrou et deux
    rondelles : diamètre et longueur sous tête."""

    diametre_mm: float
    longueur_mm: float
    finition: str = GALVANISE

    # ISO 4014 / 4032 / 7089, par diamètre : pas, surplat, hauteur de tête,
    # hauteur d’écrou, rondelle (trou, extérieur, épaisseur).
    NORMES = {
        10: (1.5, 16, 6.4, 8.4, (10.5, 20, 2)),
        12: (1.75, 18, 7.5, 10.8, (13, 24, 2.5)),
    }

    @property
    def norme(self):
        return self.NORMES[int(self.diametre_mm)]

    @property
    def pas_mm(self) -> float:
        return self.norme[0]

    @property
    def filetage_mm(self) -> float:
        """Longueur filetée (ISO 4014) : 2d + 6 jusqu’à 125 mm, 2d + 12 au-delà."""
        d = self.diametre_mm
        return min(self.longueur_mm, 2 * d + (6 if self.longueur_mm <= 125 else 12))

    @property
    def description(self) -> str:
        return (f"Boulon M{_mm(self.diametre_mm)} × {_mm(self.longueur_mm)} mm, tête hexagonale, "
                f"filetage {_mm(self.filetage_mm)} mm, écrou et 2 rondelles, "
                f"{self.finition.lower()}")


def _mm(x: float) -> str:
    return f"{x:g}".replace(".", ",")


VISSERIE: dict[str, Vis | Boulon] = {
    "BOULON-M10x120": Boulon(10, 120),
    "BOULON-M10x160": Boulon(10, 160),
    "BOULON-M12x40": Boulon(12, 40),
    "BOULON-M12x100": Boulon(12, 100),
    "BOULON-M12x140": Boulon(12, 140),
    "BOULON-M12x160": Boulon(12, 160),
    "BOULON-M12x200": Boulon(12, 200),
    "VIS-6x120": Vis(6, 120, FRAISEE, ZINGUE, filetage_mm=72),
    "VIS-6x80": Vis(6, 80, FRAISEE, ZINGUE, filetage_mm=50),
    "VIS-CONNECTEUR-5x40": Vis(5, 40, CYLINDRIQUE, ZINGUE),
    "VIS-INOX-4x30": Vis(4, 30, FRAISEE, INOX),
    "VIS-INOX-5x60": Vis(5, 60, FRAISEE_REDUITE, INOX, filetage_mm=36),
    "VIS-INOX-6x100": Vis(6, 100, FRAISEE, INOX, filetage_mm=60),
    "VIS-BARDAGE-4x50": Vis(4, 50, FRAISEE_REDUITE, INOX, filetage_mm=30),
    "VIS-SANDWICH-6x120": Vis(6.3, 120, HEXAGONALE_CAVALIER, ZINGUE, filetage_mm=60,
                              autoforeuse=True, empreinte="aucune (clé de 8)"),
}


# --- Les cotes du reste ------------------------------------------------------

INTERIEURES = "intérieures"
EXTERIEURES = "extérieures"
DIAMETRE_VIS_CONNECTEUR = 5  # VIS-CONNECTEUR-5x40


@dataclass(frozen=True)
class Sabot:
    """Un sabot ou un étrier : fond et deux joues autour de la solive, deux
    ailes vissées sur l’appui, intérieures (repliées derrière le bout de la
    solive) ou extérieures. Huit trous dans les ailes, deux dans chaque joue :
    les 12 vis de la liste chiffrée. Repère : appui contre y = 0, solive vers
    +y, centrée en x, dessous en z = 0."""

    nom: str
    largeur_mm: float  # de la solive, entre les joues
    hauteur_mm: float
    profondeur_mm: float  # des joues, le long de la solive
    ailes: str
    aile_mm: float = 35  # largeur d’une aile extérieure
    tole_mm: float = 2
    finition: str = GALVANISE

    @property
    def trous(self) -> tuple[tuple[float, int], ...]:
        return ((DIAMETRE_VIS_CONNECTEUR, 12),)

    @property
    def encombrement_mm(self) -> tuple[float, float, float]:
        b, t = self.largeur_mm, self.tole_mm
        x = b + 2 * t + (2 * self.aile_mm if self.ailes == EXTERIEURES else 0)
        return (x, self.profondeur_mm + t, self.hauteur_mm)

    @property
    def description(self) -> str:
        return (f"{self.nom} pour solive de {_mm(self.largeur_mm)} mm, "
                f"hauteur {_mm(self.hauteur_mm)} mm, ailes {self.ailes}, "
                f"tôle {_mm(self.tole_mm)} mm, 12 trous Ø{DIAMETRE_VIS_CONNECTEUR}, "
                f"{self.finition.lower()}")

    def forme(self) -> Part.Shape:
        b, h, p, t, a = (self.largeur_mm, self.hauteur_mm, self.profondeur_mm,
                         self.tole_mm, self.aile_mm)
        x = b / 2
        morceaux = [_boite(-x - t, x + t, 0, p, 0, t),
                    _boite(-x - t, -x, 0, p, 0, h), _boite(x, x + t, 0, p, 0, h)]
        if self.ailes == EXTERIEURES:
            morceaux += [_boite(-x - t - a, -x, -t, 0, 0, h), _boite(x, x + t + a, -t, 0, 0, h)]
            colonnes = [x + t + a / 2 + (a / 5 if i % 2 else -a / 5) for i in range(4)]
        else:
            morceaux += [_boite(-x - t, -1.5, -t, 0, 0, h), _boite(1.5, x + t, -t, 0, 0, h)]
            colonnes = [(x + t + 1.5) / 2] * 4
        forme = _fusion(morceaux)
        d = DIAMETRE_VIS_CONNECTEUR
        for i, xc in enumerate(colonnes):  # ailes : 2 × 4 trous
            z = h * (i + 1) / 5
            for signe in (-1, 1):
                forme = _percer(forme, d, V(signe * xc, -t - 1, z), V(0, 1, 0), t + 2)
        for y, z in ((0.35 * p, 0.3 * h), (0.7 * p, 0.65 * h)):  # joues : 2 × 2 trous
            forme = _percer(forme, d, V(-x - t - 1, y, z), V(1, 0, 0), b + 2 * t + 2)
        return forme


@dataclass(frozen=True)
class Equerre:
    """Une équerre renforcée : deux ailes à angle droit, une nervure emboutie
    dans le pli ; dans chaque aile, cinq trous pour les vis de connecteur et un
    trou pour un boulon ou une cheville. Repère : pli le long de x en y = z = 0,
    une aile à plat vers +y, l’autre debout vers +z."""

    aile_mm: float = 90
    largeur_mm: float = 40
    tole_mm: float = 3
    nervure_mm: float = 22
    finition: str = GALVANISE

    @property
    def trous(self) -> tuple[tuple[float, int], ...]:
        return ((DIAMETRE_VIS_CONNECTEUR, 10), (11, 2))

    @property
    def encombrement_mm(self) -> tuple[float, float, float]:
        return (self.largeur_mm, self.aile_mm, self.aile_mm)

    @property
    def description(self) -> str:
        return (f"Équerre renforcée {_mm(self.aile_mm)} × {_mm(self.aile_mm)} × "
                f"{_mm(self.largeur_mm)} mm, tôle {_mm(self.tole_mm)} mm, nervure, "
                f"10 trous Ø{DIAMETRE_VIS_CONNECTEUR} et 2 trous Ø11, {self.finition.lower()}")

    def forme(self) -> Part.Shape:
        a, w, t, n = self.aile_mm, self.largeur_mm, self.tole_mm, self.nervure_mm
        nervure = Part.Face(Part.makePolygon([
            V(-2, t, t), V(-2, t + n, t), V(-2, t, t + n), V(-2, t, t)])).extrude(V(4, 0, 0))
        forme = _fusion([_boite(-w / 2, w / 2, 0, a, 0, t),
                         _boite(-w / 2, w / 2, 0, t, 0, a), nervure])
        petits = [(-11, 22), (11, 22), (-11, 42), (11, 42), (0, 80)]
        for xc, d in petits:
            forme = _percer(forme, DIAMETRE_VIS_CONNECTEUR, V(xc, d, -1), V(0, 0, 1), t + 2)
            forme = _percer(forme, DIAMETRE_VIS_CONNECTEUR, V(xc, -1, d), V(0, 1, 0), t + 2)
        forme = _percer(forme, 11, V(0, 60, -1), V(0, 0, 1), t + 2)
        return _percer(forme, 11, V(0, -1, 60), V(0, 1, 0), t + 2)


@dataclass(frozen=True)
class PiedDePoteau:
    """Un pied de poteau en U à platine : deux joues contre les faces du
    poteau, percées pour ses deux boulons traversants, sur une platine carrée
    percée aux quatre coins. Repère : platine centrée, dessous en z = 0,
    joues perpendiculaires à x."""

    largeur_mm: float  # du poteau, entre les joues
    hauteur_mm: float  # hors tout
    platine_mm: float
    joue_mm: float  # largeur d’une joue
    trou_boulon_mm: float
    tole_mm: float = 4
    trou_platine_mm: float = 11
    finition: str = GALVANISE

    @property
    def trous(self) -> tuple[tuple[float, int], ...]:
        if self.trou_boulon_mm == self.trou_platine_mm:
            return ((self.trou_platine_mm, 8),)
        return ((self.trou_boulon_mm, 4), (self.trou_platine_mm, 4))

    @property
    def encombrement_mm(self) -> tuple[float, float, float]:
        return (self.platine_mm, self.platine_mm, self.hauteur_mm)

    @property
    def description(self) -> str:
        b, l = _mm(self.largeur_mm), _mm(self.platine_mm)
        return (f"Pied de poteau en U pour {b} × {b} mm, platine {l} × {l} mm, "
                f"joues de {_mm(self.hauteur_mm)} mm, tôle {_mm(self.tole_mm)} mm, "
                f"4 trous Ø{_mm(self.trou_boulon_mm)} dans les joues et "
                f"4 trous Ø{_mm(self.trou_platine_mm)} dans la platine, "
                f"{self.finition.lower()}")

    def forme(self) -> Part.Shape:
        b, h, l, w, t = (self.largeur_mm, self.hauteur_mm, self.platine_mm,
                         self.joue_mm, self.tole_mm)
        x = b / 2
        forme = _fusion([_boite(-l / 2, l / 2, -l / 2, l / 2, 0, t),
                         _boite(-x - t, -x, -w / 2, w / 2, t, h),
                         _boite(x, x + t, -w / 2, w / 2, t, h)])
        c = l / 2 - 15
        for xc in (-c, c):
            for yc in (-c, c):
                forme = _percer(forme, self.trou_platine_mm, V(xc, yc, -1), V(0, 0, 1), t + 2)
        for z in (t + 0.35 * (h - t), t + 0.75 * (h - t)):  # un boulon traverse les deux joues
            forme = _percer(forme, self.trou_boulon_mm, V(-l / 2, 0, z), V(1, 0, 0), l)
        return forme


@dataclass(frozen=True)
class Modele:
    """Une autre référence : sa description, sa finition, la fonction qui
    construit sa forme et l’encombrement de cette forme (x, y, z, mm)."""

    description: str
    finition: str
    construire: Callable[[], Part.Shape]
    encombrement_mm: tuple[float, float, float]
    trous: tuple[tuple[float, int], ...] = ()

    def forme(self) -> Part.Shape:
        return self.construire()


# --- Les formes du reste -------------------------------------------------------


def _boite(x0, x1, y0, y1, z0, z1) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _fusion(morceaux: list[Part.Shape]) -> Part.Shape:
    return morceaux[0].fuse(morceaux[1:]).removeSplitter()


def _percer(forme: Part.Shape, diametre: float, debut, axe, longueur: float) -> Part.Shape:
    return forme.cut(Part.makeCylinder(diametre / 2, longueur, debut, axe))


def _fil(points: list[tuple[float, float, float]], rayon: float,
         pointes: bool = False) -> Part.Shape:
    """Un fil de `rayon` le long d’une ligne brisée, les coudes arrondis ;
    avec `pointes`, ses deux bouts sont appointés."""
    pts = [V(*p) for p in points]
    morceaux = []
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        u = b - a
        longueur = u.Length
        u.normalize()
        pointe = 3 * rayon if pointes and i in (0, len(pts) - 2) else 0
        if pointe and i == 0:
            morceaux.append(Part.makeCone(0, rayon, pointe, a, u))
            a = a + u * pointe
            longueur -= pointe
        if pointe and i == len(pts) - 2:
            morceaux.append(Part.makeCone(0, rayon, pointe, b, -u))
            longueur -= pointe
        morceaux.append(Part.makeCylinder(rayon, longueur, a, u))
    morceaux += [Part.makeSphere(rayon, p) for p in pts[1:-1]]
    return _fusion(morceaux)


def _arc_de_fil(rayon_arc: float, rayon: float, centre, debut_deg: float,
                angle_deg: float) -> Part.Shape:
    """Un fil courbé en arc dans le plan xz, de `debut_deg` (depuis +x, vers
    +z) sur `angle_deg`."""
    a = math.radians(debut_deg)
    radial = V(math.cos(a), 0, math.sin(a))
    tangente = V(-math.sin(a), 0, math.cos(a))
    section = Part.Face(Part.Wire(Part.makeCircle(rayon, centre + radial * rayon_arc, tangente)))
    return section.revolve(centre, V(0, -1, 0), angle_deg)


def _tole_pliee(ligne: list[tuple[float, float]], epaisseur: float,
                longueur: float) -> Part.Shape:
    """Une tôle pliée : la ligne moyenne (x, z) de son profil, ses plis
    arrondis au rayon de pliage, épaissie de part et d’autre, extrudée sur
    `longueur` le long de y."""
    pts = _plis_arrondis([V(x, 0, z) for x, z in ligne], 2 * epaisseur)
    normales = []
    for a, b in zip(pts, pts[1:]):
        u = b - a
        u.normalize()
        normales.append(V(-u.z, 0, u.x))
    decalages = [normales[0]]
    for n1, n2 in zip(normales, normales[1:]):
        m = n1 + n2
        m.normalize()
        decalages.append(m * (1 / m.dot(n1)))
    decalages.append(normales[-1])
    e = epaisseur / 2
    gauche = [p + d * e for p, d in zip(pts, decalages)]
    droite = [p - d * e for p, d in zip(pts, decalages)]
    contour = gauche + droite[::-1]
    face = Part.Face(Part.makePolygon(contour + [contour[0]]))
    return face.extrude(V(0, longueur, 0))


def _plis_arrondis(pts: list, rayon: float, segments: int = 4) -> list:
    """La ligne brisée `pts` (plan xz), chaque coude remplacé par un arc de
    `rayon` en `segments` facettes, arrondi au centième."""
    resultat = [pts[0]]
    for a, p, b in zip(pts, pts[1:], pts[2:]):
        u1, u2 = p - a, b - p
        u1.normalize()
        u2.normalize()
        theta = math.acos(max(-1.0, min(1.0, u1.dot(u2))))
        sens = 1 if u1.z * u2.x - u1.x * u2.z < 0 else -1  # pli à gauche de u1
        n = V(-u1.z, 0, u1.x) * sens
        debut = p - u1 * (rayon * math.tan(theta / 2))
        centre = debut + n * rayon
        r0 = debut - centre
        for i in range(segments + 1):
            phi = -sens * theta * i / segments
            c, s = math.cos(phi), math.sin(phi)
            q = centre + V(r0.x * c + r0.z * s, 0, -r0.x * s + r0.z * c)
            resultat.append(V(round(q.x, 2), 0, round(q.z, 2)))
    resultat.append(pts[-1])
    return resultat


def _encombrement_tole(ligne, epaisseur, longueur) -> tuple[float, float, float]:
    b = _tole_pliee(ligne, epaisseur, longueur).BoundBox
    return (round(b.XLength, 2), round(b.YLength, 2), round(b.ZLength, 2))


def _contenant(description: str, finition: str, profil: list[tuple[float, float]]) -> Modele:
    """Un produit dans son contenant (bombe, cartouche), de révolution."""
    rayon = max(r for r, _ in profil)
    hauteur = max(z for _, z in profil) - min(z for _, z in profil)
    return Modele(description, finition, lambda: _revolution(profil),
                  (2 * rayon, 2 * rayon, hauteur))


def _profile(description: str, finition: str, ligne: list[tuple[float, float]],
             epaisseur: float, *autres: tuple[list[tuple[float, float]], float]) -> Modele:
    """Un profilé vendu au mètre, figuré par un tronçon : une ou plusieurs
    tôles pliées (ligne moyenne, épaisseur) côte à côte."""
    def construire():
        formes = [_tole_pliee(ligne, epaisseur, TRONCON_MM)]
        formes += [_tole_pliee(l, e, TRONCON_MM) for l, e in autres]
        return formes[0] if len(formes) == 1 else Part.makeCompound(formes)
    return Modele(description, finition, construire,
                  _encombrement_tole(ligne, epaisseur, TRONCON_MM))


def _gonds_et_loquet() -> Part.Shape:
    """Deux gonds à platine (deux trous Ø6, un pivot Ø12) et un loquet à
    verrou : platine, deux guides, pêne Ø10 et son bouton, gâche."""
    morceaux = []
    for x0 in (0, 55):
        gond = _fusion([_boite(x0, x0 + 40, 0, 4, 0, 60), _boite(x0 + 14, x0 + 26, 4, 14, 20, 40),
                        Part.makeCylinder(6, 40, V(x0 + 20, 16, 10))])
        for z in (6, 54):
            gond = _percer(gond, 6, V(x0 + 8, -1, z), V(0, 1, 0), 6)
            gond = _percer(gond, 6, V(x0 + 32, -1, z), V(0, 1, 0), 6)
        morceaux.append(gond)
    x0 = 120
    loquet = _fusion([_boite(x0, x0 + 90, 0, 3, 0, 30),
                      _boite(x0 + 12, x0 + 27, 3, 15, 7, 23), _boite(x0 + 60, x0 + 75, 3, 15, 7, 23),
                      Part.makeCylinder(5, 110, V(x0 - 10, 8, 15), V(1, 0, 0)),
                      Part.makeCylinder(4, 17, V(x0 + 45, 8, 15), V(0, 1, 0))])
    for x in (x0 + 5, x0 + 85):
        loquet = _percer(loquet, 5, V(x, -1, 15), V(0, 1, 0), 5)
    gache = _fusion([_boite(x0 + 108, x0 + 138, 0, 3, 0, 40), _boite(x0 + 113, x0 + 133, 3, 16, 6, 24)])
    gache = _percer(gache, 11, V(x0 + 107, 8, 15), V(1, 0, 0), 32)
    for z in (5, 35):
        gache = _percer(gache, 5, V(x0 + 123, -1, z), V(0, 1, 0), 5)
    return Part.makeCompound([*morceaux, loquet, gache])


def _support_de_perchoir() -> Part.Shape:
    """Une platine murale percée de quatre trous et un berceau en U pour un
    perchoir de 40 × 40."""
    t = 2
    forme = _fusion([_boite(-25, 25, 0, t, 0, 90), _boite(-25, 25, t, t + 41, 0, t),
                     _boite(-25, 25, t + 41, t + 41 + t, 0, 30)])
    for x in (-12, 12):
        for z in (60, 80):
            forme = _percer(forme, DIAMETRE_VIS_CONNECTEUR, V(x, -1, z), V(0, 1, 0), t + 2)
    return forme


def _agrafe_de_caillebotis() -> Part.Shape:
    """Une agrafe de caillebotis : une selle sur les lattes, un crochet sous
    le bras de console, serrés par une vis M8 à tête hexagonale."""
    selle = _percer(_boite(-30, 30, -12.5, 12.5, 37, 40), 9, V(0, 0, 36), V(0, 0, 1), 5)
    crochet = _fusion([_boite(-30, 10, -12.5, 12.5, 5, 9), _boite(-30, -26, -12.5, 12.5, 5, 30)])
    vis = Part.makeCompound([_revolution([(0, 0)] + _filet(0, 37, 1.25, 4, 3.2)[1:] + [(0, 37)]),
                             _hexagone(13, 40, 5.3)])
    return Part.makeCompound([selle, crochet, vis])


def _cavalier() -> Part.Shape:
    """Un cavalier de clôture : fil Ø3,1 en U, pattes de 25 mm appointées."""
    r = 1.55
    pattes = [Part.makeCone(0, r, 3 * r, V(x, 0, 0)).fuse(
        Part.makeCylinder(r, 25 - 3 * r, V(x, 0, 3 * r))) for x in (-5, 5)]
    return _fusion([*pattes, _arc_de_fil(5, r, V(0, 0, 25), 0, 180)])


def _barrette_d_agrafes() -> Part.Shape:
    """Une barrette de 20 agrafes inox de 10 mm : fil plat de 0,5 × 0,7,
    dos de 11,4 mm."""
    agrafes = []
    for i in range(20):
        y = i * 0.8
        agrafes.append(_fusion([_boite(-5.7, 5.7, y, y + 0.7, 9.5, 10),
                                _boite(-5.7, -5.2, y, y + 0.7, 0, 9.5),
                                _boite(5.2, 5.7, y, y + 0.7, 0, 9.5)]))
    return Part.makeCompound(agrafes)


def _agrafe_de_sol() -> Part.Shape:
    """Une agrafe de sol : fil Ø3,5 en U de 150 × 25 mm, pattes appointées."""
    return _fil([(-12.5, 0, 0), (-12.5, 0, 150), (12.5, 0, 150), (12.5, 0, 0)], 1.75, pointes=True)


def _anneau() -> Part.Shape:
    """Un anneau d’agrafage ouvert : fil Ø2 courbé sur 300°, Ø intérieur 12."""
    return _arc_de_fil(7, 1, V(0, 0, 0), 30, 300)


def _collier() -> Part.Shape:
    """Un collier UV fermé : la bande de 3,6 × 1,2 en boucle, la tête qui la
    serre et le bout qui dépasse."""
    boucle = _revolution([(12, -1.8), (13.2, -1.8), (13.2, 1.8), (12, 1.8)])
    boucle.rotate(V(0, 0, 0), V(1, 0, 0), 90)  # autour de y : dans le plan xz
    return _fusion([boucle, _boite(-4, 4, -2.5, 2.5, 11, 18), _boite(4, 60, -1.8, 1.8, 14, 15.2)])


BANDE_DE_RIVE = [(100, 80), (100, 100), (0, 100), (0, 0), (12, -12)]
U_OBTURATION = [(-8.6, 20), (-8.6, 0.6), (8.6, 0.6), (8.6, 20)]
BANDE_OBTURATION = [(-7.85, 12.2), (-7.85, 1.35), (7.85, 1.35), (7.85, 12.2)]
def _nervurettes(x0: float, x1: float, z: float, centres: tuple[float, ...]) -> list:
    """Le dessus d’un plat de bac acier de x0 à x1, à la hauteur z, avec ses
    nervurettes (2 mm de haut, 12 mm à la base) aux abscisses `centres`."""
    sens = 1 if x1 > x0 else -1
    pts = [(x0, z)]
    for c in sorted(centres, reverse=sens < 0):
        pts += [(c - 6 * sens, z), (c - 3 * sens, z + 2), (c + 3 * sens, z + 2), (c + 6 * sens, z)]
    return pts + [(x1, z)]


CLOSOIR = ([(0, 0), (333, 0), (333, 8)] + _nervurettes(333, 205, 8, (245, 290))[1:]
           + [(185, 48), (148, 48)] + _nervurettes(128, 0, 8, (40, 85)))


def _closoir() -> Part.Shape:
    """Une onde d’un closoir mousse : dessous plat, dessus au profil du bac
    acier (onde et nervurettes des plats), 30 mm d’épaisseur."""
    pts = [V(x, 0, z) for x, z in CLOSOIR]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 30, 0))


# --- Les formes (mm, axe z, pointe en z = 0) --------------------------------


def _revolution(profil: list[tuple[float, float]]) -> Part.Shape:
    """Le solide de révolution autour de z d’un profil (rayon, z) qui part de
    l’axe et y revient."""
    points = [V(r, 0, z) for r, z in profil]
    face = Part.Face(Part.makePolygon(points + [points[0]]))
    return face.revolve(V(0, 0, 0), V(0, 0, 1), 360)


def _filet(debut: float, fin: float, pas: float, crete: float, fond: float,
           pointe: float = 0) -> list[tuple[float, float]]:
    """Le profil en dents de scie d’un filet de `debut` à `fin` : fond, crête,
    fond… au pas donné ; sur la `pointe` (depuis z = 0), les rayons
    grandissent depuis l’axe."""
    def echelle(z: float) -> float:
        return 1 if pointe <= 0 else min(1, max(z, 0.05 * pointe) / pointe)

    profil, z = [], debut
    while z + pas <= fin + 1e-9:
        zc = z + 0.4 * pas
        profil += [(fond * echelle(z), z), (crete * echelle(zc), zc)]
        z += pas
    profil.append((fond * echelle(z), z))
    return [(round(r, 3), round(h, 3)) for r, h in profil]


def _hexagone(surplat: float, z0: float, hauteur: float) -> Part.Shape:
    """Prisme hexagonal chanfreiné à 30° aux deux faces."""
    e = surplat / math.sqrt(3)  # rayon aux sommets
    points = [V(e * math.cos(math.pi / 3 * i), e * math.sin(math.pi / 3 * i), z0)
              for i in range(6)]
    prisme = Part.Face(Part.makePolygon(points + [points[0]])).extrude(V(0, 0, hauteur))
    rc, rg = 0.95 * surplat / 2, e + 1
    dz = (rg - rc) * math.tan(math.radians(30))
    chanfrein = _revolution([(0, z0), (rc, z0), (rg, z0 + dz), (rg, z0 + hauteur - dz),
                             (rc, z0 + hauteur), (0, z0 + hauteur)])
    return prisme.common(chanfrein)


def _rondelle(trou: float, exterieur: float, z0: float, epaisseur: float) -> Part.Shape:
    return _revolution([(trou / 2, z0), (exterieur / 2, z0), (exterieur / 2, z0 + epaisseur),
                        (trou / 2, z0 + epaisseur)])


def _torx(diametre: float, z_haut: float, profondeur: float) -> Part.Shape:
    """L’empreinte : une étoile à six lobes, à creuser dans la tête."""
    ro, ri = 0.45 * diametre, 0.30 * diametre
    points = [V((ro if i % 2 == 0 else ri) * math.cos(math.pi / 6 * i),
                (ro if i % 2 == 0 else ri) * math.sin(math.pi / 6 * i), z_haut - profondeur)
              for i in range(12)]
    return Part.Face(Part.makePolygon(points + [points[0]])).extrude(V(0, 0, profondeur + 1))


def _forme_vis(v: Vis) -> Part.Shape:
    d, L = v.diametre_mm, v.longueur_mm
    crete, fond, tige = d / 2, 0.65 * d / 2, 0.72 * d / 2
    if v.tete in (FRAISEE, FRAISEE_REDUITE):
        rayon_tete = (1.0 if v.tete == FRAISEE else 0.85) * d
        rebord = 0.08 * d
        bas_tete = L - rebord - (rayon_tete - tige)  # fraisure à 90°
        tete = [(tige, bas_tete), (rayon_tete, L - rebord), (rayon_tete, L), (0, L)]
        haut = L
    elif v.tete == CYLINDRIQUE:
        rayon_tete, k = d, 0.6 * d
        bas_tete = L - 0.3 * d
        tete = [(tige, bas_tete), (1.3 * tige, L), (rayon_tete, L), (rayon_tete, L + 0.7 * k),
                (0.85 * rayon_tete, L + k), (0, L + k)]
        haut = L + k
    else:  # tête hexagonale : dessinée à part, la tige monte jusqu’à elle
        bas_tete = L
        tete = [(tige, L), (0, L)]
        haut = None
    fin_filet = bas_tete - 0.5 * d if v.filetage_mm is None else v.filetage_mm
    pas = v.pas_mm
    if v.autoforeuse:
        foret = 1.2 * d
        profil = [(0, 0), (fond, foret)] + _filet(foret, fin_filet, pas, crete, fond)
    else:
        profil = [(0, 0)] + _filet(0, fin_filet, pas, crete, fond, pointe=1.5 * d)[1:]
    profil += [(tige, profil[-1][1] + 0.3 * pas)] + tete
    corps = _revolution(profil)
    if haut is not None:
        return corps.cut(_torx(d, haut, 0.45 * d))
    # Autoforeuse de couverture : tête hexagonale à collerette, rondelle acier et
    # rondelle étanche, cavalier cintré sur l’onde du panneau.
    collerette = _revolution([(0, L), (0.95 * d, L), (0.95 * d, L + 1), (0, L + 1)])
    tete_hex = _hexagone(8, L + 1, 4.5)
    rondelles = _rondelle(d, 16, L - 1, 1).fuse(_rondelle(d, 16, L - 4, 3))
    rayon_cavalier, longueur = 14, 40
    arc = Part.makeCylinder(rayon_cavalier, longueur, V(-longueur / 2, 0, L - 4 - rayon_cavalier),
                            V(1, 0, 0))
    creux = Part.makeCylinder(rayon_cavalier - 1, longueur, V(-longueur / 2, 0, L - 4 - rayon_cavalier),
                              V(1, 0, 0))
    moitie = Part.makeBox(longueur, 2 * rayon_cavalier, rayon_cavalier,
                          V(-longueur / 2, -rayon_cavalier, L - 4 - rayon_cavalier + 8))
    cavalier = arc.cut(creux).common(moitie).cut(Part.makeCylinder(crete + 0.5, 60, V(0, 0, L - 40)))
    return Part.makeCompound([corps, collerette, tete_hex, rondelles, cavalier])


def _forme_boulon(b: Boulon) -> Part.Shape:
    d, L = b.diametre_mm, b.longueur_mm
    pas, surplat, k, m, (trou, exterieur, e) = b.norme
    crete, fond = d / 2, d / 2 - 0.613 * pas
    profil = [(0, 0), (fond, 0)] + _filet(0, b.filetage_mm, pas, crete, fond)[1:]
    profil += [(crete, profil[-1][1]), (crete, L), (0, L)]
    tige = _revolution(profil)
    tete = _hexagone(surplat, L, k)
    z_ecrou = 2 * pas
    ecrou = _hexagone(surplat, z_ecrou, m).cut(Part.makeCylinder(d / 2, m + 2, V(0, 0, z_ecrou - 1)))
    return Part.makeCompound([
        tige, tete, ecrou,
        _rondelle(trou, exterieur, z_ecrou + m, e),
        _rondelle(trou, exterieur, L - e, e),
    ])


def forme(c) -> Part.Shape:
    if isinstance(c, Boulon):
        return _forme_boulon(c)
    if isinstance(c, Vis):
        return _forme_vis(c)
    return c.forme()


AUTRES: dict[str, Sabot | Equerre | PiedDePoteau | Modele] = {
    "SABOT-45x95": Sabot("Sabot", 45, 85, 60, INTERIEURES),
    "SABOT-45x145": Sabot("Sabot", 45, 100, 60, EXTERIEURES),
    "ETRIER-63x175": Sabot("Étrier", 63, 140, 70, EXTERIEURES, aile_mm=40),
    "EQUERRE-90": Equerre(),
    "PIED-POTEAU-U120": PiedDePoteau(120, 200, 180, 80, 13),
    "PIED-POTEAU-U90": PiedDePoteau(90, 150, 150, 60, 11),
    "GONDS-LOQUET": Modele(
        "Paire de gonds à platine (pivot Ø12, 2 × 4 trous Ø6) et loquet à verrou "
        "(pêne Ø10, gâche), acier galvanisé", GALVANISE, _gonds_et_loquet, (258, 25, 60)),
    "SUPPORT-PERCHOIR": Modele(
        "Support de perchoir : platine murale, 4 trous Ø5, berceau en U pour 40 × 40 mm, "
        "tôle 2 mm, acier galvanisé", GALVANISE, _support_de_perchoir, (50, 45, 90),
        ((DIAMETRE_VIS_CONNECTEUR, 4),)),
    "AGRAFE-CAILLEBOTIS": Modele(
        "Agrafe de caillebotis : selle, crochet et vis M8 à tête hexagonale, acier galvanisé",
        GALVANISE, _agrafe_de_caillebotis, (60, 25, 45.3)),
    "AGRAFES-GRILLAGE": Modele(
        "Cavalier de clôture 3,1 × 30 mm, fil en U appointé, acier galvanisé ; "
        "vendu en boîte", GALVANISE, _cavalier, (13.1, 3.1, 31.55)),
    "AGRAFES-INOX": Modele(
        "Barrette de 20 agrafes de 10 mm, dos de 11,4 mm, fil plat inox ; vendues en boîte",
        INOX, _barrette_d_agrafes, (11.4, 15.9, 10)),
    "AGRAFES-SOL": Modele(
        "Agrafe de sol en U 150 × 25 mm, fil Ø3,5 appointé, acier galvanisé ; vendue en lot",
        GALVANISE, _agrafe_de_sol, (28.5, 3.5, 151.75)),
    "ANNEAUX-AGRAFAGE": Modele(
        "Anneau d’agrafage ouvert, fil Ø2, Ø intérieur 12 mm, acier galvanisé ; "
        "vendu en boîte", GALVANISE, _anneau,
        (round(8 + 8 * math.cos(math.radians(30)), 2), 2, 16)),
    "ATTACHES-FILET": Modele(
        "Collier de serrage résistant aux UV, bande de 3,6 mm, montré fermé ; vendu en sachet",
        POLYAMIDE, _collier, (73.2, 5, 31.2)),
    "BANDE-RIVE": _profile(
        "Bande de rive pour panneau sandwich, acier laqué 0,75 mm, retour sur le panneau et "
        f"larmier ; tronçon de {TRONCON_MM} mm, vendue au mètre",
        LAQUE, BANDE_DE_RIVE, 0.75),
    "CLOSOIR-MOUSSE": Modele(
        "Closoir mousse au profil du panneau sandwich, 30 mm d’épaisseur ; une onde de "
        "333 mm, vendu par pièce de 1 m", MOUSSE, _closoir, (333, 30, 48)),
    "OBTURATION-POLYCARBONATE": _profile(
        "Profil en U aluminium pour polycarbonate de 16 mm et bande d’obturation des "
        f"alvéoles ; tronçon de {TRONCON_MM} mm, vendus au mètre",
        ALUMINIUM, U_OBTURATION, 1.2, (BANDE_OBTURATION, 0.3)),
    "GALVA-FROID": _contenant(
        "Bombe aérosol de galvanisation à froid, 400 ml, Ø65 mm, avec son capot",
        FER_BLANC, [(0, 3), (28, 0), (32.5, 3), (32.5, 150), (31, 152), (31.5, 152),
                    (31.5, 193), (30, 195), (0, 195)]),
    "MASTIC-SANITAIRE": _contenant(
        "Cartouche de mastic silicone sanitaire, 300 ml, Ø48 mm, avec sa canule",
        PLASTIQUE, [(0, 5), (22.5, 5), (22.5, 0), (24, 0), (24, 205), (21, 210), (8, 212)]
        + [(r, z + 212) for r, z in _filet(0, 12, 2, 7.5, 6.5)] + [(6, 225), (2.5, 315), (0, 315)]),
    "MOUSSE-PU": _contenant(
        "Cartouche de mousse polyuréthane colle pour pistolet, 750 ml, Ø65 mm, "
        "adaptateur fileté", FER_BLANC,
        [(0, 3), (28, 0), (32.5, 3), (32.5, 260), (28, 272), (16, 280), (16, 283)]
        + [(r, z + 283) for r, z in _filet(0, 14, 2.5, 12.7, 11.8)] + [(0, 297)]),
}


def cotes(reference: str) -> Vis | Boulon | Sabot | Equerre | PiedDePoteau | Modele:
    if reference in VISSERIE:
        return VISSERIE[reference]
    if reference in AUTRES:
        return AUTRES[reference]
    raise QuincaillerieSansModele(
        f"quincaillerie sans modèle au catalogue : {reference} ; "
        f"ajouter ses cotes à catalogue.VISSERIE ou catalogue.AUTRES")



# --- Les fiches -------------------------------------------------------------


@dataclass(frozen=True)
class Fiche:
    """Une référence de quincaillerie telle que la liste chiffrée la compte."""

    reference: str
    article: str
    description: str
    quantite_totale: int  # besoin, tous sous-ensembles
    quantite_achat: float | None  # unités d’achat ; None : sans prix
    conditionnement: float | None
    unite_achat: str
    prix_unitaire: float | None
    montant: float | None
    sous_ensembles: tuple[str, ...]


def _ordre(reference: str) -> tuple:
    if reference in VISSERIE:
        c = VISSERIE[reference]
        return (0, isinstance(c, Vis), c.diametre_mm, c.longueur_mm, reference)
    return (1, False, list(AUTRES).index(reference), 0, reference)


def fiches(chiffrage: Chiffrage) -> list[Fiche]:
    """Une fiche par référence de la catégorie Quincaillerie : boulons puis
    vis, par diamètre puis longueur, puis le reste dans l’ordre d’AUTRES."""
    par_reference: dict[str, list] = {}
    for ligne in chiffrage.lignes:
        if ligne.categorie == QUINCAILLERIE:
            cotes(ligne.reference)
            par_reference.setdefault(ligne.reference, []).append(ligne)
    resultat = []
    for reference in sorted(par_reference, key=_ordre):
        lignes = par_reference[reference]
        a = lignes[0].article
        montants = [l.montant for l in lignes]
        resultat.append(Fiche(
            reference=reference,
            article=a.article if a else "",
            description=cotes(reference).description,
            quantite_totale=sum(l.quantite for l in lignes),
            quantite_achat=None if a is None else sum(l.quantite_achat for l in lignes),
            conditionnement=a.conditionnement if a else None,
            unite_achat=a.unite_achat if a else "",
            prix_unitaire=a.prix_unitaire if a else None,
            montant=None if None in montants else round(sum(montants), 2),
            sous_ensembles=tuple(dict.fromkeys(l.groupe for l in lignes)),
        ))
    return resultat


def _extras(f: Fiche) -> dict:
    return {
        "reference": f.reference,
        "article": f.article,
        "description": f.description,
        "quantite_totale": f.quantite_totale,
        "quantite_achat": f.quantite_achat,
        "conditionnement": f.conditionnement,
        "unite_achat": f.unite_achat,
        "prix_unitaire_eur": f.prix_unitaire,
        "montant_eur": f.montant,
        "sous_ensembles": list(f.sous_ensembles),
    }


# --- Le .glb ----------------------------------------------------------------


def glb(chiffrage: Chiffrage) -> bytes:
    """Le catalogue en glTF 2.0 binaire : un nœud par référence, nommé par
    elle, debout (y le long de la tige d’une vis), côte à côte le long de x et
    centré en profondeur ; sa fiche dans ses extras ; un matériau par
    finition."""
    donnees = bytearray()
    vues, accesseurs, maillages, noeuds = [], [], [], []
    finitions = list(FINITIONS)
    x = 0.0

    def ajouter(valeurs: array, composantes: int, avec_bornes: bool) -> int:
        donnees.extend(b"\x00" * (-len(donnees) % 4))
        vues.append({"buffer": 0, "byteOffset": len(donnees),
                     "byteLength": len(valeurs) * 4, "target": 34962})
        donnees.extend(valeurs.tobytes())
        accesseur = {"bufferView": len(vues) - 1, "componentType": 5126,
                     "count": len(valeurs) // composantes, "type": f"VEC{composantes}"}
        if avec_bornes:
            accesseur["min"] = [min(valeurs[i::composantes]) for i in range(composantes)]
            accesseur["max"] = [max(valeurs[i::composantes]) for i in range(composantes)]
        accesseurs.append(accesseur)
        return len(accesseurs) - 1

    for fiche in fiches(chiffrage):
        c = cotes(fiche.reference)
        f = forme(c)
        positions, normales = _triangles(f, TOLERANCE_MAILLAGE, DECIMALES, ANGLE_MAILLAGE)
        maillages.append({
            "name": fiche.reference,
            "primitives": [{"attributes": {"POSITION": ajouter(positions, 3, True),
                                           "NORMAL": ajouter(normales, 3, False)},
                            "material": finitions.index(c.finition)}],
        })
        b = f.BoundBox
        noeuds.append({
            "name": fiche.reference,
            "mesh": len(maillages) - 1,
            "translation": [round((x - b.XMin) / 1000, DECIMALES) + 0.0,
                            round(-b.ZMin / 1000, DECIMALES) + 0.0,
                            round((b.YMin + b.YMax) / 2000, DECIMALES) + 0.0],
            "extras": _extras(fiche),
        })
        x += b.XLength + ECART_MM

    materiaux = [{"name": nom, "pbrMetallicRoughness": {
        "baseColorFactor": [*r.couleur, r.opacite], "metallicFactor": r.metal,
        "roughnessFactor": r.rugosite}} for nom, r in FINITIONS.items()]
    document = {
        "asset": {"version": "2.0", "generator": "alektor/plans"},
        "scene": 0,
        "scenes": [{"name": "Catalogue de quincaillerie",
                    "nodes": list(range(len(noeuds)))}],
        "nodes": noeuds,
        "meshes": maillages,
        "materials": materiaux,
        "accessors": accesseurs,
        "bufferViews": vues,
        "buffers": [{"byteLength": len(donnees)}],
    }
    texte = json.dumps(document, ensure_ascii=False, separators=(",", ":"))
    chunks = (_chunk(b"JSON", texte.encode("utf-8"), b" ")
              + _chunk(b"BIN\x00", bytes(donnees), b"\x00"))
    return struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks


# --- Le résumé CSV ----------------------------------------------------------

COLONNES = [
    "reference", "article", "description", "quantite_totale", "quantite_achat",
    "unite_achat", "conditionnement", "prix_unitaire_eur", "montant_eur", "sous_ensembles",
]


def _nombre(x: float | None) -> str:
    if x is None:
        return ""
    return str(int(x)) if float(x).is_integer() else f"{x:.2f}".replace(".", ",")


def _euros(x: float | None) -> str:
    return "" if x is None else f"{x:.2f}".replace(".", ",")


def csv_catalogue(chiffrage: Chiffrage) -> str:
    """Le résumé du catalogue : une ligne par nœud de catalogue.glb, dans le
    même ordre, séparateur « ; », décimales à la virgule."""
    sortie = io.StringIO()
    ecrivain = csv.writer(sortie, delimiter=";", lineterminator="\n")
    ecrivain.writerow(COLONNES)
    for f in fiches(chiffrage):
        ecrivain.writerow([
            f.reference, f.article, f.description, f.quantite_totale,
            _nombre(f.quantite_achat),
            unite_accordee(f.unite_achat, f.quantite_achat or 0),
            _nombre(f.conditionnement), _euros(f.prix_unitaire), _euros(f.montant),
            ", ".join(f.sous_ensembles),
        ])
    return sortie.getvalue()
