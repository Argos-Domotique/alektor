"""Le Préau : charpente bois sur pieux vissés, toit séparé en polycarbonate
opale à 8° (paramètre pente_toit_preau), grillage de 1,80 m, filet jusqu’au toit
et jupe anti-renard à plat.

Repère : celui de l’Abri (voir abri.py). Le Préau est devant la façade (y < 0),
centré sur l’Abri, à JOUR du bardage : rien ne le relie à l’Abri, son toit est
porté par ses propres poteaux. Le toit descend vers l’avant (vers les Parcs) :
son point haut est contre l’Abri, sous les sorties d’air hautes de la façade, et
son eau tombe loin des portes.

L’emprise du Préau (preau_largeur × D) est le nu extérieur du grillage. D vaut
preau_profondeur, ou plus si la Rampe des poules et l’escalier de service
(acces.py) n’y tiennent pas avec 50 cm libres devant leur pied : le Préau
s’allonge alors au décimètre (4,90 m pour un plancher à 1,80 m). De l’extérieur vers l’intérieur : le grillage (et le filet au-dessus),
les lisses de clôture 45×95 qui le portent, puis les poteaux 120×120 : le
grillage passe ainsi devant les platines des pieux.

L’enclos : le Préau et, au-delà de la façade, le dessous de l’Abri, fermé par le
même grillage fixé au châssis (hors des platines des pieux). Le grillage n’a
pas de fondation : une jupe anti-renard, grillage posé à plat sur le terrain,
borde tout l’enclos vers l’extérieur (aucun affouillement, PPRi).

Ouvertures : le portillon d’homme au milieu de l’avant, la porte vers le Parc A
dans le côté gauche et celle vers le Parc B dans le côté droit, près de l’avant.
L’emplacement des Parcs reste à ajuster sur place : ces ouvertures se déplacent ici.

Chaque porte de Parc est une trappe Thyra 400 × 500 (portes.py), côté Préau, le
vantail rangé vers l’Abri. Elle se fixe sur un cadre de bois 45×95 posés à plat
dans l’épaisseur des lisses : un montant à chaque bout et un entre le passage et
le rangement, du ras du terrain à la lisse du milieu qui les tient, et entre eux
une traverse sous le passage et une au-dessus. Le grillage reste côté Parc.

Hauteurs : 2,10 m libres sous le point bas (la sablière avant), et 2,00 m sous
le toit au-dessus du palier de la porte de service (1 m devant la façade, au
niveau du Sol de l’Abri) : avec un plancher haut, le toit du Préau monte. Pour
rester sous les sorties d’air hautes de l’Abri, les chevrons sont pendus à la
sablière arrière (étriers) au lieu de reposer dessus.

Quincaillerie (quincaillerie.py) : un pied de poteau en U sur chaque pieu, ses
joues sur les faces des poteaux qui ne portent pas de lisse (les lisses d’angle
sont entaillées à leur passage) ; les sablières boulonnées d’aplomb sur les
poteaux ; les jambes de force et les écharpes boulonnées à leurs abouts ; un
étrier au bout arrière de chaque chevron, deux équerres sur la sablière avant ;
gonds et loquet sur le portillon (fournis avec lui). Les trappes des Parcs n’en
ont pas : la porte Thyra se fixe sur son cadre en bois.
"""

from __future__ import annotations

import math

import FreeCAD
import Part

from alektor import abri, acces, pignon, portes
from alektor import quincaillerie as q
from alektor.chassis import PIEU_HORS_SOL, PIEU_PLATINE, pieu
from alektor.piece import Collecte, Piece
from alektor.portes import DROITE, GAUCHE, Pose, PortePosee, porte_thyra
from parametres import Parametres

V = FreeCAD.Vector

CHARPENTE = "Charpente du préau"
COUVERTURE = "Couverture du préau"
CLOTURE = "Clôture du préau"
GRILLAGE_FILET = "Grillage et filet"
GROUPES = (CHARPENTE, COUVERTURE, CLOTURE, GRILLAGE_FILET)

BOIS = abri.BOIS
BOIS_POTEAU = "Résineux traité autoclave classe 4"
GRILLAGE = "Grillage soudé galvanisé, maille 50×25, fil 2,5 mm"
FILET = "Filet anti-oiseaux polyéthylène, maille 25 mm"
POLYCARBONATE = "Polycarbonate alvéolaire opale 16 mm, face anti-UV"

HAUTEUR_LIBRE = 2100  # sous le point bas du toit
GRILLAGE_HAUTEUR = 1800
JUPE = 500  # largeur posée à plat
JOUR = 20  # entre le Préau et le bardage de l’Abri
MAILLE = 2  # épaisseur modélisée d’un grillage ou d’un filet
LISSE = (45, 95)  # épaisseur (entre grillage et poteau), hauteur
LISSES_Z = (PIEU_HORS_SOL, 900, GRILLAGE_HAUTEUR - LISSE[1])  # dessous de chaque lisse
RETRAIT = MAILLE + LISSE[0]  # du nu du grillage à la face des poteaux
POTEAU = 120
SABLIERE = (75, 200)
CHEVRON = (63, 175)
LARGEUR_PLAQUE_MAX = 1050  # plaques de polycarbonate, joint sur un chevron
EPAISSEUR_PLAQUE = 16
PROFIL = (60, 5)  # profil aluminium à capot sur chaque chevron
ENTRETOISE = (45, 145)
JAMBE = (75, 100)  # épaisseur, largeur
JAMBE_PORTEE = 600  # à 45°, du poteau à la sablière
ECHARPE = (45, 145)
PORTILLON = (900, GRILLAGE_HAUTEUR)  # passage clair
PORTILLON_JEU = (5, 20)  # sur les côtés, au-dessus du terrain
PARCS = ("Parc A", "Parc B")
PORTE_PARC = (400, 500)  # le passage de la porte Thyra de cette taille
PORTE_PARC_SEUIL = PIEU_HORS_SOL
PORTE_PARC_AXE = 800  # depuis l’avant du Préau
CADRE = LISSE[1]  # largeur des bois du cadre d’une trappe, posés à plat

# Palier de la porte de service (escalier de meunier, voir acces.py).
PALIER = acces.PALIER_SERVICE
HAUTEUR_SUR_PALIER = 2000

# Grillage sous l’Abri : hors des platines des pieux (100 mm autour de l’axe d’un
# poteau de 80 mm, soit 60 mm au-delà du châssis).
DEGAGEMENT_ABRI = 65

TOL = 1e-6
GRAND = 50_000


def _boite(x0, x1, y0, y1, z0, z1) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


class Implantation:
    """Les cotes du Préau (mm), calculées depuis les paramètres."""

    def __init__(self, p: Parametres):
        self.p = p
        a = abri.Implantation(p)
        self.L, self.P, self.H, self.sol = a.L, a.P, a.H, a.sol
        self.W = p.preau_largeur * 1000
        # preau_profondeur est un minimum : le Préau s’allonge (au décimètre)
        # pour que la Rampe et l’escalier y tiennent, pied abordable compris.
        requis = acces.emprise(self.sol) - JOUR + RETRAIT
        self.D = max(p.preau_profondeur * 1000, math.ceil(requis / 100 - 1e-9) * 100)
        self.debord = p.debord_toit * 1000
        self.alpha = math.radians(p.pente_toit_preau)
        self.tan, self.sin, self.cos = (
            math.tan(self.alpha), math.sin(self.alpha), math.cos(self.alpha)
        )
        # Emprise : nu extérieur du grillage.
        self.Y1 = -abri.EXT - JOUR
        self.Y0 = self.Y1 - self.D
        self.X0 = round((self.L - self.W) / 2, 3)
        self.X1 = self.X0 + self.W
        # Bord du bardage de l’Abri, où s’arrêtent les retours du grillage.
        self.xa0, self.xa1 = -abri.EXT, self.L + abri.EXT

        # Files de poteaux (face avant) et sablières centrées dessus.
        self.y_poteaux_avant = self.Y0 + RETRAIT
        self.y_poteaux_arriere = self.Y1 - RETRAIT - POTEAU
        decalage = (POTEAU - SABLIERE[0]) / 2
        self.y_sabliere_avant = self.y_poteaux_avant + decalage
        self.y_sabliere_arriere = self.y_poteaux_arriere + decalage

        # Le dessous des chevrons est un plan qui monte vers l’Abri ; il passe
        # par l’arête avant du dessus de la sablière avant.
        # Les chevrons reposent sur la sablière avant et sont pendus à la
        # sablière arrière par des étriers, dessus au ras du sien.
        sur_palier = self.sol + HAUTEUR_SUR_PALIER
        self.z0 = max(
            HAUTEUR_LIBRE + SABLIERE[1],
            sur_palier - self.monte(self.Y1 - PALIER),
            sur_palier + SABLIERE[1] - CHEVRON[1]
            - self.monte(self.y_sabliere_arriere),
        )

    def monte(self, y: float) -> float:
        """De combien le dessous des chevrons monte entre la sablière avant et y."""
        return (y - self.y_sabliere_avant) * self.tan

    def dessous_chevrons(self, y: float) -> float:
        return self.z0 + self.monte(y)

    @property
    def z_sabliere_avant(self) -> float:
        """Dessous de la sablière avant : le point bas du toit."""
        return self.z0 - SABLIERE[1]

    @property
    def z_sabliere_arriere(self) -> float:
        """Dessous de la sablière arrière, dont le dessus affleure celui des
        chevrons."""
        return (self.dessous_chevrons(self.y_sabliere_arriere) + CHEVRON[1]
                - SABLIERE[1])

    def incline(self, x0, x1, n0, n1, y1=None) -> Part.Shape:
        """Une couche du toit, de n0 à n1 au-dessus du dessous des chevrons,
        coupée d’aplomb au débord avant et en y1 (contre l’Abri par défaut)."""
        y1 = self.Y1 if y1 is None else y1
        couche = Part.makeBox(x1 - x0, 2 * GRAND, n1 - n0, V(x0, -GRAND, n0))
        couche.rotate(V(0, 0, 0), V(1, 0, 0), self.p.pente_toit_preau)
        couche.translate(V(0, self.y_sabliere_avant, self.z0))
        return couche.common(
            _boite(-GRAND, GRAND, self.Y0 - self.debord, y1, -GRAND, GRAND)
        )

    def longueur_rampant(self, y1=None) -> float:
        y1 = self.Y1 if y1 is None else y1
        return (y1 - self.Y0 + self.debord) / self.cos

    def au_dessus(self, n: float) -> Part.Shape:
        """Le demi-espace au-dessus du plan parallèle au toit, à n du dessous
        des chevrons."""
        espace = Part.makeBox(2 * GRAND, 2 * GRAND, GRAND, V(-GRAND, -GRAND, n))
        espace.rotate(V(0, 0, 0), V(1, 0, 0), self.p.pente_toit_preau)
        espace.translate(V(0, self.y_sabliere_avant, self.z0))
        return espace

    def poteaux(self) -> list[tuple[str, float, float]]:
        """(lieu, x, y) du coin bas de chaque poteau : aux quatre coins, et de
        part et d’autre du portillon."""
        xg, xd = self.X0 + RETRAIT, self.X1 - RETRAIT - POTEAU
        p0, p1 = self.portillon()
        return [
            ("avant gauche", xg, self.y_poteaux_avant),
            ("portillon gauche", p0 - POTEAU, self.y_poteaux_avant),
            ("portillon droite", p1, self.y_poteaux_avant),
            ("avant droite", xd, self.y_poteaux_avant),
            ("arrière gauche", xg, self.y_poteaux_arriere),
            ("arrière droite", xd, self.y_poteaux_arriere),
        ]

    def portillon(self) -> tuple[float, float]:
        centre = (self.X0 + self.X1) / 2
        return centre - PORTILLON[0] / 2, centre + PORTILLON[0] / 2

    def porte_de_parc(self, parc: str) -> Part.Shape:
        """Le volume de l’ouverture vers un Parc, à travers grillage et lisses."""
        largeur, hauteur = PORTE_PARC
        y0 = self.Y0 + PORTE_PARC_AXE - largeur / 2
        x0 = self.X0 if parc == "Parc A" else self.X1 - RETRAIT
        return _boite(x0, x0 + RETRAIT, y0, y0 + largeur,
                      PORTE_PARC_SEUIL, PORTE_PARC_SEUIL + hauteur)

    def trappe(self, parc: str) -> PortePosee:
        """La porte Thyra vers un Parc : contre les lisses, côté Préau, le
        vantail rangé vers l’Abri (à droite vu du Préau pour le Parc A, à gauche
        pour le Parc B)."""
        b = self.porte_de_parc(parc).BoundBox
        if parc == "Parc A":
            pose = Pose(V(self.X0 + RETRAIT, b.YMin, b.ZMin), 90, DROITE)
        else:
            pose = Pose(V(self.X1 - RETRAIT, b.YMax, b.ZMin), -90, GAUCHE)
        return PortePosee(portes.trappe(parc),
                          porte_thyra(portes.prereglage_du_passage(PORTE_PARC)), pose)

    def cadre_de_trappe(self, parc: str) -> list[tuple[str, Part.Shape]]:
        """Les bois du cadre d’une trappe : (désignation, forme). Leur pied est à
        5 mm du terrain, au ras du dessous de la traverse basse."""
        b = self.porte_de_parc(parc).BoundBox
        x0 = self.X0 + MAILLE if parc == "Parc A" else self.X1 - RETRAIT
        x1 = x0 + LISSE[0]
        bout = max(t.centre.y for t in self.trappe(parc).trous_fixation())
        montants = [b.YMin - CADRE, b.YMax, bout - CADRE / 2]
        bois = [("Montant du cadre de trappe",
                 _boite(x0, x1, y, y + CADRE, b.ZMin - CADRE, LISSES_Z[1])) for y in montants]
        for y0, y1 in zip(montants, montants[1:]):
            for z in (b.ZMin - CADRE, b.ZMax):
                bois.append(("Traverse du cadre de trappe",
                             _boite(x0, x1, y0 + CADRE, y1, z, z + CADRE)))
        return bois

    def enclos(self) -> Part.Face:
        """Le contour de l’enclos au terrain : le Préau, puis le dessous de
        l’Abri derrière la façade."""
        d = DEGAGEMENT_ABRI + MAILLE
        points = [
            (self.X0, self.Y0), (self.X1, self.Y0), (self.X1, self.Y1),
            (self.L + d, self.Y1), (self.L + d, self.P + d), (-d, self.P + d),
            (-d, self.Y1), (self.X0, self.Y1), (self.X0, self.Y0),
        ]
        return Part.Face(Part.makePolygon([V(x, y, 0) for x, y in points]))

    @property
    def surface_confinement(self) -> float:
        """La surface de l’enclos (m²) : là où les poules restent en
        confinement (influenza aviaire, crue)."""
        return round(self.enclos().Area / 1e6, 2)


# --- Pièces ------------------------------------------------------------------


def _charpente(imp: Implantation, pieces: Collecte,
               pieux: dict[str, Piece]) -> tuple[list[Part.Shape], list[Part.Shape]]:
    """Les pièces de la charpente et leur quincaillerie ; rend les formes de la
    charpente (le filet s’y découpe) et celles des pieds de poteau (les lisses
    s’y entaillent)."""
    formes = []
    par_lieu: dict[str, dict[str, Piece]] = {}

    def ajouter(designation, materiau, section, longueur, forme, lieu=""):
        formes.append(forme)
        piece = pieces.ajouter(CHARPENTE, designation, materiau, section,
                               longueur, forme, lieu)
        par_lieu.setdefault(designation, {})[lieu] = piece
        return piece

    for lieu, x, y in imp.poteaux():
        avant = y == imp.y_poteaux_avant
        haut = imp.z_sabliere_avant if avant else imp.z_sabliere_arriere
        ajouter("Poteau du préau", BOIS_POTEAU, "120×120", haut - PIEU_HORS_SOL,
                _boite(x, x + POTEAU, y, y + POTEAU, PIEU_HORS_SOL, haut), lieu)

    largeur, hauteur = SABLIERE
    x0, x1 = imp.X0 - imp.debord, imp.X1 + imp.debord
    for lieu, y, dessous in (
        ("avant", imp.y_sabliere_avant, imp.z_sabliere_avant),
        ("arrière", imp.y_sabliere_arriere, imp.z_sabliere_arriere),
    ):
        ajouter("Sablière", BOIS, "75×200", x1 - x0,
                _boite(x0, x1, y, y + largeur, dessous, dessous + hauteur), lieu)

    # Chevrons sous chaque joint et chaque rive des plaques de polycarbonate.
    chevrons = _chevrons(imp)
    pieces_chevrons = []
    for c0, c1 in chevrons:
        pieces_chevrons.append(ajouter(
            "Chevron", BOIS, "63×175",
            imp.longueur_rampant(imp.y_sabliere_arriere),
            imp.incline(c0, c1, 0, CHEVRON[1], imp.y_sabliere_arriere)))
    # Une file d’entretoises à mi-portée, dessus au ras des chevrons.
    milieu = (imp.y_sabliere_avant + imp.y_sabliere_arriere + SABLIERE[0]) / 2
    for (_, a), (b, _) in zip(chevrons, chevrons[1:]):
        entretoise = _tranche(
            imp, imp.incline(a, b, CHEVRON[1] - ENTRETOISE[1], CHEVRON[1]),
            milieu, ENTRETOISE[0],
        )
        ajouter("Entretoise de chevrons", BOIS, "45×145", b - a, entretoise)

    _jambes(imp, ajouter)
    _echarpes(imp, ajouter)

    poteaux, sablieres = par_lieu["Poteau du préau"], par_lieu["Sablière"]
    pieds = _pieds_de_poteau(imp, pieces, poteaux, pieux)
    _boulons_sablieres(imp, pieces, poteaux, sablieres)
    _boulons_jambes(imp, pieces, poteaux, sablieres, par_lieu["Jambe de force"])
    _boulons_echarpes(imp, pieces, poteaux, par_lieu["Écharpe de contreventement"])
    _connecteurs_chevrons(imp, pieces, chevrons, pieces_chevrons, sablieres)
    return formes, pieds


# --- Quincaillerie de la charpente --------------------------------------------

BOULONS_PIED_Z = (130, 180)  # au-dessus du dessous du poteau
ENTRAXE_BOULONS_SABLIERE = 50
BOULON_DANS_LA_PIECE = 40  # où la tête d’un boulon est noyée, depuis l’about
BOULONS_ECHARPE_HAUT = (-40, 40)  # autour de l’axe, contre le poteau avant


def _pieds_de_poteau(imp, pieces: Collecte, poteaux, pieux) -> list[Part.Shape]:
    """Un pied en U sous chaque poteau, joues sur ses faces gauche et droite,
    et deux boulons au travers."""
    formes = []
    for lieu, _, _ in imp.poteaux():
        poteau = poteaux[lieu]
        b = poteau.forme.BoundBox
        forme = q.pied_de_poteau(b.XMin, b.XMax, b.YMin, b.YMax, PIEU_HORS_SOL,
                                 q.PIED_POTEAU_U120.longueur_mm)
        formes.append(forme)
        pied = q.ajouter(pieces, q.PIED_POTEAU_U120, forme, CHARPENTE, poteau,
                         pieux[lieu])
        t = q.TOLE_PIED
        for dz in BOULONS_PIED_Z:
            z = PIEU_HORS_SOL + dz
            q.ajouter(pieces, q.BOULON_M12x160,
                      q.boulon(12, V(b.XMin - t, b.Center.y, z),
                               V(b.XMax + t, b.Center.y, z)),
                      CHARPENTE, poteau, pied)
    return formes


def _boulons_sablieres(imp, pieces: Collecte, poteaux, sablieres) -> None:
    """Deux boulons d’aplomb par poteau, tête noyée dans le dessus de la
    sablière, écrou dans une mortaise en tête du poteau."""
    for lieu, x, y in imp.poteaux():
        sabliere = sablieres["avant" if y == imp.y_poteaux_avant else "arrière"]
        b = sabliere.forme.BoundBox
        for dx in (-ENTRAXE_BOULONS_SABLIERE / 2, ENTRAXE_BOULONS_SABLIERE / 2):
            xc = x + POTEAU / 2 + dx
            q.ajouter(pieces, q.BOULON_M12x200,
                      q.boulon(12, V(xc, b.Center.y, b.ZMax),
                               V(xc, b.Center.y, b.ZMin), tete="noyee"),
                      CHARPENTE, sabliere, poteaux[lieu])


def _boulons_jambes(imp, pieces: Collecte, poteaux, sablieres, jambes) -> None:
    """Un boulon à chaque about d’une jambe de force : au travers du poteau,
    tête noyée dans la jambe ; d’aplomb dans la sablière, écrou dans une
    mortaise. Le boulon du poteau évite les lisses de clôture."""
    for lieu, x, y in imp.poteaux():
        if lieu not in jambes:
            continue
        jambe, poteau = jambes[lieu], poteaux[lieu]
        avant = lieu.startswith("avant")
        sabliere = sablieres["avant" if avant else "arrière"]
        haut = sabliere.forme.BoundBox.ZMin
        gauche = lieu.endswith("gauche")
        face = x + POTEAU if gauche else x
        sens = 1 if gauche else -1
        yc = y + POTEAU / 2
        bas = haut - JAMBE_PORTEE  # l’axe de la jambe sur la face du poteau
        rayon = 0.85 * 12
        dz = next(d for d in (0, -45, 45) if not any(
            z - rayon < bas + d < z + LISSE[1] + rayon for z in LISSES_Z))
        q.ajouter(pieces, q.BOULON_M12x160,
                  q.boulon(12, V(face + sens * (dz + 30), yc, bas + dz),
                           V(face - sens * POTEAU, yc, bas + dz), tete="noyee"),
                  CHARPENTE, jambe, poteau)
        xh = face + sens * JAMBE_PORTEE
        q.ajouter(pieces, q.BOULON_M12x160,
                  q.boulon(12, V(xh, yc, haut - BOULON_DANS_LA_PIECE),
                           V(xh, yc, haut + 150), tete="noyee"),
                  CHARPENTE, jambe, sabliere)


def _boulons_echarpes(imp, pieces: Collecte, poteaux, echarpes) -> None:
    """Trois boulons par écharpe, au travers des poteaux, tête noyée dans
    l’écharpe : deux en haut contre le poteau avant, un en bas."""
    ya = imp.y_poteaux_avant + POTEAU
    yb = imp.y_poteaux_arriere
    za, zb = imp.z_sabliere_avant - 150, 300  # comme _echarpes
    d = BOULON_DANS_LA_PIECE
    for cote, x in (("gauche", imp.X0 + RETRAIT), ("droite", imp.X1 - RETRAIT - POTEAU)):
        echarpe = echarpes[cote]
        xc = x + POTEAU / 2
        for dz in BOULONS_ECHARPE_HAUT:
            q.ajouter(pieces, q.BOULON_M12x160,
                      q.boulon(12, V(xc, ya + d, za + dz),
                               V(xc, imp.y_poteaux_avant, za + dz), tete="noyee"),
                      CHARPENTE, echarpe, poteaux[f"avant {cote}"])
        q.ajouter(pieces, q.BOULON_M12x160,
                  q.boulon(12, V(xc, yb - d, zb), V(xc, yb + POTEAU, zb),
                           tete="noyee"),
                  CHARPENTE, echarpe, poteaux[f"arrière {cote}"])


def _connecteurs_chevrons(imp, pieces: Collecte, chevrons, pieces_chevrons,
                          sablieres) -> None:
    """Un étrier au bout arrière de chaque chevron, pendu à la sablière
    arrière ; deux équerres sur la sablière avant, une de chaque côté du
    chevron, ou les deux côte à côte à l’intérieur pour un chevron de rive."""
    avant, arriere = sablieres["avant"], sablieres["arrière"]
    y_bout = imp.y_sabliere_arriere
    z_bout = imp.dessous_chevrons(y_bout)
    yc = imp.y_sabliere_avant + SABLIERE[0] / 2
    largeur_equerre = q.EQUERRE[0]
    x_rive = (chevrons[0][0], chevrons[-1][1])
    for (c0, c1), chevron in zip(chevrons, pieces_chevrons):
        etrier = q.sabot(c1 - c0, q.ETRIER_63x175.longueur_mm, -1)
        etrier.rotate(V(0, 0, 0), V(1, 0, 0), imp.p.pente_toit_preau)
        etrier.translate(V(c0, y_bout, z_bout))
        q.ajouter(pieces, q.ETRIER_63x175, etrier, CHARPENTE, chevron, arriere)

        if c0 == x_rive[0]:
            poses = [(c1, 1, -largeur_equerre), (c1, 1, 0)]
        elif c1 == x_rive[1]:
            poses = [(c0, -1, -largeur_equerre), (c0, -1, 0)]
        else:
            poses = [(c0, -1, -largeur_equerre / 2), (c1, 1, -largeur_equerre / 2)]
        for face, cote, dy in poses:
            # equerre(sens) tournée d’un quart de tour : ses ailes vers x·cote.
            equerre = q.equerre(-cote)
            equerre.rotate(V(0, 0, 0), V(0, 0, 1), 90)
            equerre.translate(V(face, yc + dy, imp.z0))
            q.ajouter(pieces, q.EQUERRE_90, equerre, CHARPENTE, chevron, avant)


def _tranche(imp: Implantation, forme: Part.Shape, y: float, epaisseur: float):
    """La tranche de `forme` d’épaisseur `epaisseur` (perpendiculaire au
    rampant) centrée sur y."""
    tranche = Part.makeBox(2 * GRAND, epaisseur, 2 * GRAND,
                           V(-GRAND, -epaisseur / 2, -GRAND))
    tranche.rotate(V(0, 0, 0), V(1, 0, 0), imp.p.pente_toit_preau)
    tranche.translate(V(0, y, imp.dessous_chevrons(y)))
    return forme.common(tranche)


def _chevrons(imp: Implantation) -> list[tuple[float, float]]:
    x0, x1 = imp.X0 - imp.debord, imp.X1 + imp.debord
    n = max(1, math.ceil((x1 - x0) / LARGEUR_PLAQUE_MAX - 1e-9))
    joints = [x0 + k * (x1 - x0) / n for k in range(n + 1)]
    largeur = CHEVRON[0]
    positions = [(x0, x0 + largeur)]
    positions += [(round(j - largeur / 2, 3), round(j + largeur / 2, 3))
                  for j in joints[1:-1]]
    positions.append((x1 - largeur, x1))
    return positions


def _jambes(imp: Implantation, ajouter) -> None:
    """Jambes de force à 45° des poteaux d’angle vers les sablières."""
    epaisseur, largeur = JAMBE
    longueur = JAMBE_PORTEE * math.sqrt(2)
    for lieu, x, y in imp.poteaux():
        if "portillon" in lieu:
            continue
        avant = lieu.startswith("avant")
        haut = imp.z_sabliere_avant if avant else imp.z_sabliere_arriere
        gauche = lieu.endswith("gauche")
        face = x + POTEAU if gauche else x
        sens = 1 if gauche else -1
        yc = y + POTEAU / 2
        # Une bande à 45° dont l’axe passe par (face, haut − portée) et
        # (face + sens × portée, haut), débordant de chaque côté puis rognée.
        bande = Part.makeBox(4 * longueur, epaisseur, largeur,
                             V(-2 * longueur, -epaisseur / 2, -largeur / 2))
        bande.rotate(V(0, 0, 0), V(0, 1, 0), -45 * sens)
        bande.translate(V(face + sens * JAMBE_PORTEE / 2, yc, haut - JAMBE_PORTEE / 2))
        cote = (face, face + GRAND) if gauche else (face - GRAND, face)
        jambe = bande.common(_boite(*cote, yc - GRAND, yc + GRAND, -GRAND, haut))
        ajouter("Jambe de force", BOIS, "75×100", _arete_longue(jambe), jambe, lieu)


def _arete_longue(forme: Part.Shape) -> float:
    """Longueur de débit d’une pièce coupée en biais : sa plus longue arête."""
    return max(arete.Length for arete in forme.Edges)


def _echarpes(imp: Implantation, ajouter) -> None:
    """Une écharpe par côté, dans le plan des poteaux : haute contre le poteau
    avant (loin des portes des Parcs), basse contre le poteau arrière."""
    epaisseur, largeur = ECHARPE
    ya = imp.y_poteaux_avant + POTEAU
    yb = imp.y_poteaux_arriere
    za, zb = imp.z_sabliere_avant - 150, 300
    angle = math.degrees(math.atan2(zb - za, yb - ya))
    longueur = math.hypot(yb - ya, zb - za)  # de l’axe ; la bande déborde
    for lieu, x in (("gauche", imp.X0 + RETRAIT), ("droite", imp.X1 - RETRAIT - POTEAU)):
        xc = x + POTEAU / 2
        bande = Part.makeBox(epaisseur, 2 * longueur, largeur,
                             V(-epaisseur / 2, -longueur, -largeur / 2))
        bande.rotate(V(0, 0, 0), V(1, 0, 0), angle)
        bande.translate(V(xc, (ya + yb) / 2, (za + zb) / 2))
        echarpe = bande.common(_boite(-GRAND, GRAND, ya, yb, -GRAND, GRAND))
        ajouter("Écharpe de contreventement", BOIS, "45×145", _arete_longue(echarpe),
                echarpe, lieu)


def _couverture(imp: Implantation, pieces: Collecte) -> None:
    chevrons = _chevrons(imp)
    bords = [chevrons[0][0], *((a + b) / 2 for a, b in chevrons[1:-1]), chevrons[-1][1]]
    n0, n1 = CHEVRON[1], CHEVRON[1] + EPAISSEUR_PLAQUE
    for a, b in zip(bords, bords[1:]):
        pieces.ajouter(COUVERTURE, "Plaque de polycarbonate", POLYCARBONATE,
                       f"16 mm, largeur {round(b - a)}", imp.longueur_rampant(),
                       imp.incline(a, b, n0, n1))
    largeur, epaisseur = PROFIL
    for centre in bords:
        u0 = min(max(centre - largeur / 2, bords[0]), bords[-1] - largeur)
        pieces.ajouter(COUVERTURE, "Profil à capot",
                       "Aluminium, profil de jonction à capot et joints",
                       f"{largeur} mm", imp.longueur_rampant(),
                       imp.incline(u0, u0 + largeur, n1, n1 + epaisseur))


def _cotes(imp: Implantation) -> list[tuple[str, tuple]]:
    """Les côtés grillagés du Préau : (lieu, plan du grillage) en x0, x1, y0, y1."""
    m = MAILLE
    return [
        ("avant", (imp.X0, imp.X1, imp.Y0, imp.Y0 + m)),
        ("gauche", (imp.X0, imp.X0 + m, imp.Y0 + m, imp.Y1)),
        ("droite", (imp.X1 - m, imp.X1, imp.Y0 + m, imp.Y1)),
        ("retour gauche", (imp.X0 + m, imp.xa0, imp.Y1 - m, imp.Y1)),
        ("retour droite", (imp.xa1, imp.X1 - m, imp.Y1 - m, imp.Y1)),
    ]


def _lisses(imp: Implantation) -> list[tuple[str, tuple]]:
    """Le plan des lisses de chaque côté, entre le grillage et les poteaux."""
    m, r = MAILLE, RETRAIT
    return [
        ("avant", (imp.X0 + m, imp.X1 - m, imp.Y0 + m, imp.Y0 + r)),
        ("gauche", (imp.X0 + m, imp.X0 + r, imp.Y0 + r, imp.Y1 - r)),
        ("droite", (imp.X1 - r, imp.X1 - m, imp.Y0 + r, imp.Y1 - r)),
        ("retour gauche", (imp.X0 + m, imp.xa0, imp.Y1 - r, imp.Y1 - m)),
        ("retour droite", (imp.xa1, imp.X1 - m, imp.Y1 - r, imp.Y1 - m)),
    ]


def _ouvertures(imp: Implantation) -> list[Part.Shape]:
    """Le portillon et les portes des Parcs, à travers grillage et lisses."""
    p0, p1 = imp.portillon()
    portillon = _boite(p0, p1, imp.Y0 - 1, imp.Y0 + RETRAIT, -1, GRILLAGE_HAUTEUR)
    return [portillon, *(imp.porte_de_parc(parc) for parc in PARCS)]


def _cloture(imp: Implantation, pieces: Collecte, charpente: list[Part.Shape],
             pieds: list[Part.Shape]) -> None:
    ouvertures = _ouvertures(imp)
    p0, p1 = imp.portillon()

    cadres = []
    for parc in PARCS:
        bois = imp.cadre_de_trappe(parc)
        for designation, forme in bois:
            b = forme.BoundBox
            pieces.ajouter(portes.GROUPE, designation, BOIS_POTEAU, "45×95",
                           max(b.YLength, b.ZLength), forme, f"vers le {parc}")
        cadres.append(Part.makeCompound([forme for _, forme in bois]))
    jeu, garde = PORTILLON_JEU
    portillon = pieces.ajouter(
        CLOTURE, "Portillon", "Cadre bois et grillage soudé, gonds et loquet",
        f"{round(p1 - p0 - 2 * jeu)}×{GRILLAGE_HAUTEUR - garde}",
        p1 - p0 - 2 * jeu,
        _boite(p0 + jeu, p1 - jeu, imp.Y0 + MAILLE, imp.Y0 + RETRAIT,
               garde, GRILLAGE_HAUTEUR))
    q.ajouter(pieces, q.GONDS_LOQUET_FOURNIS,
              _gonds_portillon(imp, p0 + jeu, p1 - jeu), CLOTURE, portillon)

    # Lisses à trois hauteurs, interrompues aux ouvertures et aux cadres.
    obstacles = [_englobe(o) for o in ouvertures + cadres]
    for lieu, (x0, x1, y0, y1) in _lisses(imp):
        if x1 - x0 < 1 or y1 - y0 < 1:
            continue
        for z in LISSES_Z:
            lisse = _boite(x0, x1, y0, y1, z, z + LISSE[1])
            lisse = lisse.cut(obstacles)
            lisse = lisse.cut(pieds)  # entaille au passage d’un pied de poteau
            for morceau in _morceaux(lisse):
                b = morceau.BoundBox
                pieces.ajouter(CLOTURE, "Lisse de clôture", BOIS, "45×95",
                               max(b.XLength, b.YLength), morceau, lieu)

    # Grillage de 1,80 m et filet jusqu’au dessous de la couverture.
    sous_couverture = imp.au_dessus(CHEVRON[1])
    for lieu, (x0, x1, y0, y1) in _cotes(imp):
        if x1 - x0 < 1 or y1 - y0 < 1:
            continue
        longueur = max(x1 - x0, y1 - y0)
        grillage = _boite(x0, x1, y0, y1, 0, GRILLAGE_HAUTEUR).cut(ouvertures)
        pieces.ajouter(GRILLAGE_FILET, "Grillage de clôture", GRILLAGE,
                       f"hauteur {GRILLAGE_HAUTEUR}", longueur, grillage, lieu)
        filet = _boite(x0, x1, y0, y1, GRILLAGE_HAUTEUR, GRAND)
        filet = filet.cut(sous_couverture).cut(charpente)
        pieces.ajouter(GRILLAGE_FILET, "Filet", FILET,
                       f"hauteur {round(filet.BoundBox.ZLength)}", longueur, filet,
                       lieu)

    # Le dessous de l’Abri, fermé sur ses trois côtés libres, fixé au châssis,
    # découpé au passage des bras de la console du Pignon technique.
    d, m, H = DEGAGEMENT_ABRI, MAILLE, imp.H
    bras = pignon.Console.depuis(imp.p).bras()
    for lieu, (x0, x1, y0, y1) in (
        ("sous l’abri gauche", (-d - m, -d, imp.Y1, imp.P + d)),
        ("sous l’abri arrière", (-d - m, imp.L + d + m, imp.P + d, imp.P + d + m)),
        ("sous l’abri droite", (imp.L + d, imp.L + d + m, imp.Y1, imp.P + d)),
    ):
        longueur = max(x1 - x0, y1 - y0)
        grillage = _boite(x0, x1, y0, y1, 0, H)
        if lieu == "sous l’abri gauche":
            grillage = grillage.cut(bras)
        pieces.ajouter(GRILLAGE_FILET, "Grillage de clôture", GRILLAGE,
                       f"hauteur {round(H)}", longueur, grillage, lieu)

    # Jupe anti-renard : à plat sur le terrain, tout autour, vers l’extérieur.
    enclos = imp.enclos()
    autour = enclos.makeOffset2D(JUPE, 2)
    jupe = autour.cut(enclos).extrude(V(0, 0, MAILLE))
    pieces.ajouter(GRILLAGE_FILET, "Jupe anti-renard", GRILLAGE,
                   f"largeur {JUPE}, posée à plat", enclos.Wires[0].Length, jupe)


GOND = (35, 40)  # largeur (le long du montant), hauteur
LOQUET = (35, 60)


def _gonds_portillon(imp: Implantation, x0: float, x1: float) -> Part.Shape:
    """Deux gonds du côté gauche, un loquet du côté droit, sur la face
    extérieure du portillon."""
    t = q.TOLE_FERRURE
    y0, y1 = imp.Y0 + MAILLE - t, imp.Y0 + MAILLE
    largeur, hauteur = GOND
    gonds = [q.boite(x0, x0 + largeur, y0, y1, z, z + hauteur) for z in (300, 1450)]
    zl = 1000
    loquet = q.boite(x1 - LOQUET[0], x1, y0, y1, zl, zl + LOQUET[1])
    return q.plaques(*gonds, loquet)


def _englobe(forme: Part.Shape) -> Part.Shape:
    b = forme.BoundBox
    return _boite(b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)


def _morceaux(forme: Part.Shape) -> list[Part.Shape]:
    solides = [s for s in forme.Solids if s.Volume > 1]
    return sorted(solides, key=lambda s: (
        round(s.BoundBox.XMin), round(s.BoundBox.YMin), round(s.BoundBox.ZMin)
    ))


def _pieux(imp: Implantation) -> dict[str, Piece]:
    """Un pieu sous chaque poteau. Sous les poteaux du portillon, le pieu est
    décalé vers l’extérieur : sa platine affleure le passage sans y dépasser."""
    pieux = {}
    for lieu, x, y in imp.poteaux():
        decalage = {"portillon gauche": -1, "portillon droite": 1}.get(lieu, 0)
        decalage *= (PIEU_PLATINE[0] - POTEAU) / 2
        pieux[lieu] = pieu(f"Pieu du préau {lieu}",
                           x + POTEAU / 2 + decalage, y + POTEAU / 2)
    return pieux


def trappes(p: Parametres) -> list[PortePosee]:
    """Les portes Thyra vers les Parcs, à leur place."""
    imp = Implantation(p)
    return [imp.trappe(parc) for parc in PARCS]


def preau(p: Parametres) -> list[Piece]:
    imp = Implantation(p)
    pieces = Collecte(GROUPES + (portes.GROUPE, q.GROUPE))
    pieux = _pieux(imp)
    charpente, pieds = _charpente(imp, pieces, pieux)
    _couverture(imp, pieces)
    _cloture(imp, pieces, charpente, pieds)
    return list(pieux.values()) + pieces.liste()
