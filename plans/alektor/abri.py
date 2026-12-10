"""L’Abri : ossature bois boulonnée sur le châssis, plancher en caillebotis,
murs en couches, toit monopente, ouvertures et aménagement intérieur.

Repère du modèle (mm) : x le long de la façade, y de la façade (y = 0, côté
Préau) vers l’arrière, z vers le haut. Le toit descend vers l’arrière. Le mur
gauche (x = 0) est le Pignon technique : les nids y sont adossés et la gouttière
des œufs le traverse.

Plancher : le caillebotis repose sur des lambourdes 45×195 posées sur le
châssis (fixées par sabots aux lisses basses de façade et arrière). Ce vide est
le plénum où débouchent les entrées d’air basses ; l’air traverse ensuite le
caillebotis. Le Sol de l’Abri est le dessus du caillebotis.

Murs, de l’intérieur vers l’extérieur : lames PVC alvéolaire lisses et
lavables (10 mm), profils d’angle étanches dans les coins ; ossature 45×95 avec
30 mm de XPS contre le PVC entre les montants ; tasseaux 27×40 (lame d’air
ventilée) ; bardage bois 22 mm. La façade et le mur arrière courent sur toute la
largeur, les pignons s’inscrivent entre eux.

Toit : pannes déversées 63×175 de pignon à pignon (entraxe au plus 1,50 m),
closoirs entre pannes sur les pignons, panneaux sandwich bac acier + 40 mm de
PIR (ADR 0001). Le mur arrière s’arrête à 2,00 m au-dessus du Sol : c’est le
point bas sous le toit.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import FreeCAD
import Part

from alektor.piece import Piece
from parametres import ParametreHorsLimites, Parametres

V = FreeCAD.Vector

OSSATURE = "Ossature"
PLANCHER = "Plancher"
DOUBLAGE = "Isolation et doublage"
BARDAGE = "Bardage"
TOIT = "Toit"
OUVERTURES = "Ouvertures"
AMENAGEMENT = "Aménagement"
GROUPES = (OSSATURE, PLANCHER, DOUBLAGE, BARDAGE, TOIT, OUVERTURES, AMENAGEMENT)

BOIS = "Résineux traité autoclave classe 3"
BOIS_BARDAGE = "Douglas ou mélèze, sans traitement"
BOIS_INTERIEUR = "Sapin raboté"
GRILLAGE = "Grillage soudé galvanisé, maille 13 mm"

# Murs : profondeur depuis la face extérieure de l’ossature (e), vers l’intérieur.
OSS = 45  # épaisseur d’un montant, d’une lisse
MUR = 95  # profondeur de l’ossature
PVC = 10
XPS = 30
TASSEAU = (27, 40)  # épaisseur (lame d’air), largeur
BARD = 22
BARD_UTILE = 130  # lame 22×145, largeur utile
INT = MUR + PVC  # retrait de la face intérieure
EXT = TASSEAU[0] + BARD  # saillie du bardage
LINTEAU = 145
ENTRAXE_MONTANTS = 600

LAMBOURDE = (45, 195)
CAILLEBOTIS = 40

PANNE = (63, 175)
ENTRAXE_PANNES = 1500
PANNEAU_TOIT = (1000, 40)  # largeur utile, épaisseur

HAUTEUR_LIBRE = 2000  # sous le point bas du toit

PORTE_SERVICE = (800, 1900)
BATI = 45
PORTE_POULES = (350, 450)
CADRE = 30
FENETRE_HAUTEUR = 900
FENETRE_ALLEGE = 900
FENETRE_LARGEUR_MAX = 1200
VENT_HAUTE = 250
VENT_BASSE = 150
VENT_LARGEUR_MAX = 500
VENT_LARGEUR_MIN = 100

COULOIR = 800
PERCHOIR = 40
PERCHOIRS = ((500, 650), (800, 300))  # hauteur sur le Sol, recul de l’axe au mur arrière
NID = (330, 500, 400)  # largeur le long du mur, profondeur, hauteur
NIDS_RANGEES = (500, 950)  # dessous de chaque rangée au-dessus du Sol

TOL = 1e-6


def _plafond(valeur: float, pas: float = 10) -> float:
    return math.ceil(valeur / pas - 1e-9) * pas


@dataclass(frozen=True)
class Baie:
    """Une ouverture dans un mur, cotes brutes (dans l’ossature) et claires."""

    nom: str
    genre: str  # fenetre, porte_service, porte_poules, ventilation_basse, ventilation_haute
    u0: float
    u1: float
    z0: float
    z1: float
    clair: tuple[float, float, float, float]  # u0, u1, z0, z1


@dataclass(frozen=True)
class Vertical:
    u: float
    z0: float
    z1: float
    complet: bool


@dataclass(frozen=True)
class Traverse:
    designation: str
    u0: float
    u1: float
    z0: float
    z1: float


class Implantation:
    """Les cotes de l’Abri (mm), calculées depuis les paramètres."""

    def __init__(self, p: Parametres):
        self.p = p
        self.L = p.abri_largeur * 1000
        self.P = p.abri_profondeur * 1000
        self.H = p.hauteur_plancher * 1000
        self.alpha = math.radians(p.pente_toit)
        self.tan, self.sin, self.cos = (
            math.tan(self.alpha), math.sin(self.alpha), math.cos(self.alpha)
        )
        self.debord = p.debord_toit * 1000
        self.module = p.module_panneaux * 1000

        self.sol = self.H + LAMBOURDE[1] + CAILLEBOTIS
        self.xi0, self.xi1 = INT, self.L - INT
        self.yi0, self.yi1 = INT, self.P - INT

        # Le mur arrière s’arrête sous l’arête basse de la panne arrière.
        largeur, hauteur = PANNE
        self.z_arriere = self.sol + HAUTEUR_LIBRE
        self.z_toit0 = (
            self.z_arriere + (self.P - hauteur * self.sin) * self.tan
            + hauteur / self.cos
        )
        self.z_facade = self.rampant(largeur * self.cos)
        self.section_ventilation = (
            p.nombre_poules / 10 * p.ventilation_par_10_poules * 1e6
        )

    # Le toit, dans son repère (s le long de la pente, n normal, 0 = dessous des
    # panneaux).
    def dessous_toit(self, y: float) -> float:
        return self.z_toit0 - y * self.tan

    def rampant(self, y: float) -> float:
        """Dessous des pannes : dessus des pignons."""
        return self.dessous_toit(y) - PANNE[1] / self.cos

    def incline(self, x0, x1, s0, s1, n0, n1) -> Part.Shape:
        boite = Part.makeBox(x1 - x0, s1 - s0, n1 - n0, V(x0, s0, n0))
        boite.rotate(V(0, 0, 0), V(1, 0, 0), -self.p.pente_toit)
        boite.translate(V(0, 0, self.z_toit0))
        return boite

    def sous(self, forme: Part.Shape, n: float) -> Part.Shape:
        """La partie de `forme` sous le plan parallèle au toit, à `n` du dessous
        des panneaux."""
        grand = 50_000
        return forme.cut(self.incline(-grand, grand, -grand, grand, n, n + grand))

    def entre_facade_et_arriere(self, forme: Part.Shape) -> Part.Shape:
        grand = 50_000
        return forme.common(
            Part.makeBox(2 * grand, self.P - 2 * MUR, 2 * grand, V(-grand, MUR, -grand))
        )

    # Façade : porte des poules à gauche (sous les fenêtres), fenêtres, porte
    # de service à droite.
    def baies_facade(self) -> list[Baie]:
        sol = self.sol
        largeur, hauteur = PORTE_SERVICE
        c1 = self.xi1 - 150
        c0 = c1 - largeur
        service = Baie("Porte de service", "porte_service", c0 - BATI, c1 + BATI,
                       sol, sol + hauteur + BATI, (c0, c1, sol, sol + hauteur))
        largeur, hauteur = PORTE_POULES
        q0 = self.xi0 + 200
        q1 = q0 + largeur
        poules = Baie("Porte des poules", "porte_poules", q0 - CADRE, q1 + CADRE,
                      sol, sol + hauteur + CADRE, (q0, q1, sol, sol + hauteur))
        fenetres = self._fenetres(self.xi0 + OSS, service.u0 - 2 * OSS)
        return [poules, *fenetres, service]

    def _fenetres(self, debut: float, fin: float) -> list[Baie]:
        requis = self.L * self.P / 10
        for n in range(1, 6):
            clair = _plafond(requis / FENETRE_HAUTEUR / n)
            brut = clair + 2 * CADRE
            total = n * brut + (n - 1) * 2 * OSS
            if clair <= FENETRE_LARGEUR_MAX and total <= fin - debut:
                break
        else:
            raise ParametreHorsLimites(
                "Les fenêtres (au moins 1/10 du plancher) ne tiennent pas dans "
                "la façade à côté de la porte de service."
            )
        u = round((debut + fin - total) / 2)
        z0 = self.sol + FENETRE_ALLEGE
        z1 = z0 + FENETRE_HAUTEUR
        fenetres = []
        for k in range(n):
            fenetres.append(Baie(
                f"Fenêtre {k + 1}", "fenetre", u, u + brut, z0 - CADRE, z1 + CADRE,
                (u + CADRE, u + CADRE + clair, z0, z1),
            ))
            u += brut + 2 * OSS
        return fenetres

    def murs(self) -> list[Mur]:
        facade = Mur(self, "façade", self.baies_facade())
        arriere = Mur(self, "arrière", [])
        gauche = Mur(self, "gauche", [])
        droite = Mur(self, "droite", [])
        # Sorties hautes sous le point haut du toit, avec volet.
        haut = self.z_facade - OSS
        Mur.ventiler_ensemble(
            [facade], "ventilation_haute", haut - VENT_HAUTE, haut,
            ("Appui", haut - VENT_HAUTE - OSS, haut - VENT_HAUTE),
            self.section_ventilation,
        )
        # Entrées basses dans le plénum, entre les lambourdes (murs qui leur
        # sont perpendiculaires).
        bas = self.H + OSS
        Mur.ventiler_ensemble(
            [arriere, facade], "ventilation_basse", bas, bas + VENT_BASSE,
            ("Entretoise", bas + VENT_BASSE, bas + VENT_BASSE + OSS),
            self.section_ventilation,
        )
        return [facade, arriere, gauche, droite]


class Mur:
    """Un mur de l’Abri. u court le long du mur, en coordonnée du modèle (x pour
    façade et arrière, y pour les pignons) ; e est la profondeur depuis la face
    extérieure de l’ossature, positive vers l’intérieur."""

    def __init__(self, imp: Implantation, nom: str, baies: list[Baie]):
        self.imp = imp
        self.nom = nom
        self.pignon = nom in ("gauche", "droite")
        self.baies = list(baies)
        self.traverses: list[Traverse] = []
        if self.pignon:
            self.u_debut, self.u_fin = MUR, imp.P - MUR
            self.interieur = (imp.yi0, imp.yi1)
            self.exterieur = (-TASSEAU[0], imp.P + TASSEAU[0])
            self.haut = None
            self.haut_ossature = imp.rampant(MUR) + 100  # coupé par le rampant
        else:
            self.u_debut, self.u_fin = 0, imp.L
            self.interieur = (imp.xi0, imp.xi1)
            self.exterieur = (-EXT, imp.L + EXT)
            self.haut = imp.z_facade if nom == "façade" else imp.z_arriere
            self.haut_ossature = self.haut - OSS
        self.bas = imp.H + OSS
        self.verticaux = self._verticaux()

    def boite(self, u0, u1, e0, e1, z0, z1) -> Part.Shape:
        imp = self.imp
        if self.nom == "façade":
            x0, x1, y0, y1 = u0, u1, e0, e1
        elif self.nom == "arrière":
            x0, x1, y0, y1 = u0, u1, imp.P - e1, imp.P - e0
        elif self.nom == "gauche":
            x0, x1, y0, y1 = e0, e1, u0, u1
        else:
            x0, x1, y0, y1 = imp.L - e1, imp.L - e0, u0, u1
        return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))

    def sous_rampant(self, forme: Part.Shape, n: float) -> Part.Shape:
        return self.imp.sous(forme, n) if self.pignon else forme

    def _occupe(self, baie: Baie) -> tuple[float, float]:
        """La hauteur qu’une baie prend à l’ossature, appui et linteau compris."""
        appui = OSS if baie.z0 > self.bas + TOL else 0
        return baie.z0 - appui, min(baie.z1 + LINTEAU, self.haut_ossature)

    def _verticaux(self) -> list[Vertical]:
        fixes = [self.u_debut, self.u_fin - OSS]
        for baie in self.baies:
            fixes += [baie.u0 - OSS, baie.u1]
        fixes = sorted(set(fixes))
        positions = []
        for a, b in zip(fixes, fixes[1:]):
            n = max(1, math.ceil((b - a) / ENTRAXE_MONTANTS - 1e-9))
            positions += [round(a + k * (b - a) / n, 1) for k in range(n)]
        positions.append(fixes[-1])
        verticaux = []
        for u in sorted(set(positions)):
            occupes = sorted(
                self._occupe(b) for b in self.baies
                if b.u0 < u + OSS - TOL and u < b.u1 - TOL
            )
            z = self.bas
            for o0, o1 in occupes:
                if o0 > z + 1:
                    verticaux.append(Vertical(u, z, o0, False))
                z = max(z, o1)
            if self.haut_ossature > z + 1:
                verticaux.append(Vertical(u, z, self.haut_ossature, z == self.bas))
        return verticaux

    def travees(self, z0: float, z1: float) -> list[tuple[float, float]]:
        """Les vides entre les pièces verticales sur la bande z0–z1, sans baie
        ni appui ni linteau."""
        obstacles = sorted({v.u for v in self.verticaux if v.z0 < z1 and v.z1 > z0})
        travees = []
        for a, b in zip(obstacles, obstacles[1:]):
            g0, g1 = a + OSS, b
            if g1 - g0 < 1:
                continue
            libre = all(
                not (b.u0 < g1 and b.u1 > g0 and o0 < z1 and o1 > z0)
                for b in self.baies
                for o0, o1 in [self._occupe(b)]
            )
            if libre:
                travees.append((g0, g1))
        return travees

    @staticmethod
    def ventiler_ensemble(murs, genre, z0, z1, traverse, section):
        """Une grille par travée, des plus larges aux plus étroites, jusqu’à la
        section demandée (la dernière ajustée au centimètre)."""
        designation, t0, t1 = traverse
        hauteur = z1 - z0
        bande = (min(z0, t0), max(z1, t1))
        places = sorted(
            ((mur, g0, g1) for mur in murs for g0, g1 in mur.travees(*bande)
             if g1 - g0 >= VENT_LARGEUR_MIN),
            key=lambda m: -min(m[2] - m[1], VENT_LARGEUR_MAX),
        )
        # Les travées les plus larges d’abord, jusqu’à la largeur à ouvrir,
        # puis la largeur répartie au prorata de leur capacité.
        requis = section / hauteur
        retenues, capacite = [], 0.0
        for mur, g0, g1 in places:
            if capacite >= requis:
                break
            retenues.append((mur, g0, g1))
            capacite += math.floor(min(g1 - g0, VENT_LARGEUR_MAX) / 10) * 10
        nom = "haute" if genre == "ventilation_haute" else "basse"
        if capacite < requis:
            raise ParametreHorsLimites(
                f"La ventilation {nom} ({section / 1e6:.2f} m²) ne trouve pas "
                f"assez de travées dans les murs."
            )
        retenues.sort(key=lambda m: (murs.index(m[0]), m[1]))
        for k, (mur, g0, g1) in enumerate(retenues, 1):
            maximum = math.floor(min(g1 - g0, VENT_LARGEUR_MAX) / 10) * 10
            largeur = min(maximum, _plafond(maximum * requis / capacite))
            u0 = round((g0 + g1 - largeur) / 2, 1)
            mur.baies.append(Baie(
                f"Ventilation {nom} {k}", genre, u0, u0 + largeur, z0, z1,
                (u0, u0 + largeur, z0, z1),
            ))
            mur.traverses.append(Traverse(designation, g0, g1, t0, t1))


# --- Pièces ------------------------------------------------------------------


def _piece(nom, groupe, designation, materiau, section, longueur, forme) -> Piece:
    boite = forme.BoundBox
    position = V(round(boite.XMin, 3), round(boite.YMin, 3), round(boite.ZMin, 3))
    locale = forme.copy()
    locale.translate(V(-position.x, -position.y, -position.z))
    return Piece(nom, groupe, designation, materiau, section, round(longueur),
                 locale, position)


def _morceaux(forme: Part.Shape) -> list[Part.Shape]:
    """Les solides d’une forme découpée, dans un ordre stable."""
    solides = [s for s in forme.Solids if s.Volume > 1]
    return sorted(solides, key=lambda s: (
        round(s.BoundBox.XMin), round(s.BoundBox.YMin), round(s.BoundBox.ZMin)
    ))


def _cm(valeur: float) -> str:
    return f"{round(valeur)}"


class _Pieces:
    def __init__(self):
        self.par_groupe: dict[str, list[Piece]] = {g: [] for g in GROUPES}
        self.compte: dict[str, int] = {}

    def ajouter(self, groupe, designation, materiau, section, longueur, forme,
                lieu=""):
        cle = f"{designation} {lieu}".strip()
        self.compte[cle] = self.compte.get(cle, 0) + 1
        nom = f"{cle} {self.compte[cle]}"
        self.par_groupe[groupe].append(
            _piece(nom, groupe, designation, materiau, section, longueur, forme)
        )

    def liste(self) -> list[Piece]:
        return [piece for g in GROUPES for piece in self.par_groupe[g]]


def _ossature(mur: Mur, pieces: _Pieces) -> list[Part.Shape]:
    imp, lieu = mur.imp, mur.nom
    formes = []

    def ajouter(designation, section, longueur, forme):
        formes.append(forme)
        pieces.ajouter(OSSATURE, designation, BOIS, section, longueur, forme, lieu)

    longueur = mur.u_fin - mur.u_debut
    ajouter("Lisse basse", "45×95", longueur,
            mur.boite(mur.u_debut, mur.u_fin, 0, MUR, imp.H, imp.H + OSS))
    if mur.pignon:
        x0, x1 = (0, MUR) if lieu == "gauche" else (imp.L - MUR, imp.L)
        grand = 2 * imp.P / imp.cos
        lisse = imp.entre_facade_et_arriere(imp.incline(
            x0, x1, -grand, grand, -PANNE[1] - OSS, -PANNE[1]
        ))
        ajouter("Lisse rampante", "45×95", longueur / imp.cos, lisse)
    else:
        ajouter("Lisse haute", "45×95", longueur,
                mur.boite(mur.u_debut, mur.u_fin, 0, MUR, mur.haut - OSS, mur.haut))

    for v in mur.verticaux:
        forme = mur.sous_rampant(
            mur.boite(v.u, v.u + OSS, 0, MUR, v.z0, v.z1), -PANNE[1] - OSS
        )
        ajouter("Montant" if v.complet else "Potelet", "45×95",
                forme.BoundBox.ZLength, forme)
    for baie in mur.baies:
        if baie.genre.startswith("ventilation"):
            continue
        o0, o1 = mur._occupe(baie)
        if o0 < baie.z0:
            ajouter("Appui", "45×95", baie.u1 - baie.u0,
                    mur.boite(baie.u0, baie.u1, 0, MUR, o0, baie.z0))
        ajouter("Linteau", "2 × 45×145", baie.u1 - baie.u0,
                mur.boite(baie.u0, baie.u1, 0, MUR, baie.z1, o1))
    for t in mur.traverses:
        ajouter(t.designation, "45×95", t.u1 - t.u0,
                mur.boite(t.u0, t.u1, 0, MUR, t.z0, t.z1))
    return formes


def _decoupes(mur: Mur) -> list[Part.Shape]:
    """Les volumes des baies, à travers toutes les couches du mur."""
    return [mur.boite(b.u0, b.u1, -EXT - 10, INT + 10, b.z0, b.z1) for b in mur.baies]


def _couches(mur: Mur, ossature: list[Part.Shape], pieces: _Pieces) -> None:
    imp, lieu = mur.imp, mur.nom
    decoupes = _decoupes(mur)

    def decouper(forme, n_rampant):
        forme = mur.sous_rampant(forme, n_rampant)
        return forme.cut(decoupes) if decoupes else forme

    # XPS entre les montants, contre le PVC.
    haut = mur.haut_ossature
    plaque = mur.boite(mur.u_debut, mur.u_fin, MUR - XPS, MUR, mur.bas, haut)
    plaque = mur.sous_rampant(plaque, -PANNE[1] - OSS).cut(ossature + decoupes)
    for morceau in _morceaux(plaque):
        b = morceau.BoundBox
        largeur = b.YLength if mur.pignon else b.XLength
        pieces.ajouter(DOUBLAGE, "Isolant XPS 30 mm", "Polystyrène extrudé XPS",
                       f"30×{_cm(largeur)}", b.ZLength, morceau, lieu)

    # Lames PVC verticales, du Sol au haut du mur.
    haut = mur.haut if mur.haut is not None else imp.rampant(mur.interieur[0]) + 10
    u = mur.interieur[0]
    while u < mur.interieur[1] - 1:
        largeur = min(250, mur.interieur[1] - u)
        lame = decouper(mur.boite(u, u + largeur, MUR, INT, imp.sol, haut), -PANNE[1])
        for morceau in _morceaux(lame):
            pieces.ajouter(DOUBLAGE, "Lame PVC alvéolaire", PVC_MATERIAU,
                           f"10×{_cm(largeur)}", morceau.BoundBox.ZLength,
                           morceau, lieu)
        u += largeur

    # Tasseaux au droit des montants : lame d’air ventilée.
    positions = sorted({v.u + (OSS - TASSEAU[1]) / 2 for v in mur.verticaux})
    if mur.pignon:
        positions = [mur.exterieur[0], *positions, mur.exterieur[1] - TASSEAU[1]]
    haut_ext = mur.haut if mur.haut is not None else imp.rampant(mur.exterieur[0]) + 10
    for u in positions:
        tasseau = decouper(
            mur.boite(u, u + TASSEAU[1], -TASSEAU[0], 0, imp.H, haut_ext), -PANNE[1]
        )
        for morceau in _morceaux(tasseau):
            pieces.ajouter(BARDAGE, "Tasseau", BOIS, "27×40",
                           morceau.BoundBox.ZLength, morceau, lieu)

    # Bardage horizontal.
    z = imp.H
    while z < haut_ext - 1:
        z1 = min(z + BARD_UTILE, haut_ext)
        lame = decouper(
            mur.boite(*mur.exterieur, -EXT, -TASSEAU[0], z, z1), -PANNE[1]
        )
        for morceau in _morceaux(lame):
            b = morceau.BoundBox
            pieces.ajouter(BARDAGE, "Lame de bardage", BOIS_BARDAGE,
                           "22×145 (utile 130)", b.YLength if mur.pignon else b.XLength,
                           morceau, lieu)
        z = z1


PVC_MATERIAU = "PVC alvéolaire lisse, lavable"


def _ouvertures(mur: Mur, pieces: _Pieces) -> None:
    lieu = mur.nom
    for baie in mur.baies:
        c0, c1, cz0, cz1 = baie.clair
        clair = f"{_cm(c1 - c0)}×{_cm(cz1 - cz0)}"
        brut = mur.boite(baie.u0, baie.u1, -EXT, INT, baie.z0, baie.z1)
        if baie.genre == "fenetre":
            cadre = brut.cut(mur.boite(c0, c1, -EXT - 10, INT + 10, cz0, cz1))
            pieces.ajouter(OUVERTURES, "Cadre de fenêtre",
                           "Cadre bois, châssis polycarbonate amovible pour l’hiver",
                           f"{clair} clair", baie.u1 - baie.u0, cadre, lieu)
            pieces.ajouter(OUVERTURES, "Grillage de fenêtre", GRILLAGE, clair,
                           c1 - c0, mur.boite(c0, c1, 50, 52, cz0, cz1), lieu)
        elif baie.genre == "porte_service":
            bati = brut.cut(mur.boite(c0, c1, -EXT - 10, INT + 10, cz0 - 10, cz1))
            pieces.ajouter(OUVERTURES, "Bâti de porte de service", BOIS,
                           f"{clair} clair", cz1 - cz0 + BATI, bati, lieu)
            pieces.ajouter(OUVERTURES, "Porte de service",
                           "Porte pleine bois isolée, serrure", f"{clair}×40",
                           cz1 - cz0, mur.boite(c0, c1, 30, 70, cz0, cz1), lieu)
        elif baie.genre == "porte_poules":
            cadre = brut.cut(mur.boite(c0, c1, -EXT - 10, INT + 10, cz0 - 10, cz1))
            pieces.ajouter(OUVERTURES, "Cadre de porte des poules", BOIS,
                           f"{clair} clair", cz1 - cz0 + CADRE, cadre, lieu)
            pieces.ajouter(OUVERTURES, "Porte des poules",
                           "Trappe guillotine aluminium 4 mm (motorisation réservée)",
                           clair, cz1 - cz0, mur.boite(c0, c1, 45, 49, cz0, cz1), lieu)
        else:
            haute = baie.genre == "ventilation_haute"
            designation = "Grille de ventilation " + ("haute" if haute else "basse")
            pieces.ajouter(OUVERTURES, designation, GRILLAGE, clair, c1 - c0,
                           mur.boite(c0, c1, 0, 2, cz0, cz1), lieu)
            if haute:
                pieces.ajouter(OUVERTURES, "Volet de ventilation réglable",
                               "Contreplaqué extérieur 15 mm, charnière et crémaillère",
                               f"{_cm(c1 - c0 + 40)}×{_cm(cz1 - cz0 + 40)}×15",
                               c1 - c0 + 40, _volet(mur, c0 - 20, c1 + 20, cz1 + 20,
                                                    cz1 - cz0 + 40), lieu)


def _volet(mur: Mur, u0, u1, charniere, hauteur) -> Part.Shape:
    """Volet intérieur, charnière en haut, entrouvert à 45° (réglable)."""
    assert mur.nom == "façade"
    volet = Part.makeBox(u1 - u0, 15, hauteur, V(0, 0, -hauteur))
    volet.rotate(V(0, 0, 0), V(1, 0, 0), 45)
    volet.translate(V(u0, INT, charniere))
    return volet


def _plancher(imp: Implantation, pieces: _Pieces) -> None:
    centres = [imp.xi0 + k * imp.module for k in range(int((imp.xi1 - imp.xi0) // imp.module) + 1)]
    centres.append(imp.xi1)
    positions = sorted({
        round(min(max(c - LAMBOURDE[0] / 2, MUR), imp.L - MUR - LAMBOURDE[0]), 1)
        for c in centres
    })
    for x in positions:
        pieces.ajouter(
            PLANCHER, "Lambourde", BOIS, "45×195", imp.P - 2 * MUR,
            Part.makeBox(LAMBOURDE[0], imp.P - 2 * MUR, LAMBOURDE[1],
                         V(x, MUR, imp.H)),
        )
    dessous = imp.H + LAMBOURDE[1]

    def bandes(debut, fin):
        u = debut
        while u < fin - 1:
            yield u, min(u + imp.module, fin)
            u += imp.module

    for y0, y1 in bandes(imp.yi0, imp.yi1):
        for x0, x1 in bandes(imp.xi0, imp.xi1):
            pieces.ajouter(
                PLANCHER, "Panneau de caillebotis",
                "Caillebotis plastique amovible pour volailles",
                f"40×{_cm(x1 - x0)}", y1 - y0,
                Part.makeBox(x1 - x0, y1 - y0, CAILLEBOTIS, V(x0, y0, dessous)),
            )


def _profils_d_angle(imp: Implantation, pieces: _Pieces) -> None:
    c = 20
    for x, sx in ((imp.xi0, 1), (imp.xi1, -1)):
        for y, sy, haut_mur in ((imp.yi0, 1, imp.z_facade), (imp.yi1, -1, imp.z_arriere)):
            haut = min(haut_mur, imp.rampant(y + sy * c))
            a = Part.makeBox(c, 2, haut - imp.sol,
                             V(x if sx > 0 else x - c, y if sy > 0 else y - 2, imp.sol))
            b = Part.makeBox(2, c, haut - imp.sol,
                             V(x if sx > 0 else x - 2, y if sy > 0 else y - c, imp.sol))
            pieces.ajouter(DOUBLAGE, "Profil d’angle PVC",
                           "PVC, joint mastic sanitaire", "Angle rentrant 20×20",
                           haut - imp.sol, a.fuse(b).removeSplitter())


def _toit(imp: Implantation, pieces: _Pieces) -> None:
    largeur, hauteur = PANNE
    x0 = -EXT - imp.debord
    x1 = imp.L + EXT + imp.debord
    # Pannes : la première sur la façade, la dernière sur le mur arrière.
    s_avant = hauteur * imp.tan
    s_arriere = imp.P / imp.cos - largeur
    n = max(1, math.ceil((s_arriere - s_avant) * imp.cos / ENTRAXE_PANNES - 1e-9))
    pannes = [s_avant + k * (s_arriere - s_avant) / n for k in range(n + 1)]
    for s in pannes:
        pieces.ajouter(TOIT, "Panne", BOIS, "63×175", x1 - x0,
                       imp.incline(x0, x1, s, s + largeur, -hauteur, 0))
    for lieu, (a, b) in (("gauche", (0, OSS)), ("droite", (imp.L - OSS, imp.L))):
        for s0, s1 in zip(pannes, pannes[1:]):
            closoir = imp.entre_facade_et_arriere(
                imp.incline(a, b, s0 + largeur, s1, -hauteur, 0)
            )
            pieces.ajouter(TOIT, "Closoir de pignon", BOIS, "45×175",
                           s1 - s0 - largeur, closoir, lieu)
    # Panneaux sandwich, débord compté depuis le bardage.
    s0 = (-EXT - imp.debord) / imp.cos
    s1 = (imp.P + EXT + imp.debord) / imp.cos
    x = x0
    while x < x1 - 1:
        utile = min(PANNEAU_TOIT[0], x1 - x)
        pieces.ajouter(
            TOIT, "Panneau sandwich", "Panneau sandwich bac acier / mousse PIR",
            f"PIR 40 mm, largeur utile {_cm(utile)}", s1 - s0,
            imp.incline(x, x + utile, s0, s1, 0, PANNEAU_TOIT[1]),
        )
        x += utile


def _amenagement(imp: Implantation, pieces: _Pieces) -> None:
    # Nids roulants contre le Pignon technique, derrière le Couloir.
    par_rangee = math.ceil(imp.p.nombre_nids / len(NIDS_RANGEES))
    largeur, profondeur, hauteur = NID
    y_nids = imp.yi0 + COULOIR
    for i in range(imp.p.nombre_nids):
        rangee, k = divmod(i, par_rangee)
        pieces.ajouter(
            AMENAGEMENT, "Nid roulant",
            "Nid pondoir à œufs roulants, tôle galvanisée et tapis de ponte",
            f"{largeur}×{profondeur}×{hauteur}", largeur,
            Part.makeBox(profondeur, largeur, hauteur,
                         V(imp.xi0, y_nids + k * largeur,
                           imp.sol + NIDS_RANGEES[rangee])),
        )
    fin_nids = y_nids + par_rangee * largeur
    # Perchoirs étagés sur la moitié arrière, au-dessus du tapis.
    for hauteur_sol, recul in PERCHOIRS:
        y = imp.yi1 - recul - PERCHOIR / 2
        debut = imp.xi0
        if y < fin_nids:
            debut += profondeur  # le perchoir s’arrête contre les nids
        pieces.ajouter(
            AMENAGEMENT, "Perchoir", BOIS_INTERIEUR, "40×40, arêtes arrondies",
            imp.xi1 - debut,
            Part.makeBox(imp.xi1 - debut, PERCHOIR, PERCHOIR,
                         V(debut, y, imp.sol + hauteur_sol - PERCHOIR)),
        )


def abri(p: Parametres) -> list[Piece]:
    imp = Implantation(p)
    pieces = _Pieces()
    for mur in imp.murs():
        ossature = _ossature(mur, pieces)
        _couches(mur, ossature, pieces)
        _ouvertures(mur, pieces)
    _plancher(imp, pieces)
    _profils_d_angle(imp, pieces)
    _toit(imp, pieces)
    _amenagement(imp, pieces)
    return pieces.liste()
