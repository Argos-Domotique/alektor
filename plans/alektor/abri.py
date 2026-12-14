"""L’Abri : ossature bois boulonnée sur le châssis, plancher en caillebotis,
murs en couches, toit monopente, ouvertures et aménagement intérieur. La porte
des poules est une porte Thyra (portes.py) : ce module dit où elle se pose.

Repère du modèle (mm) : x le long de la façade, y de la façade (y = 0, côté
Préau) vers l’arrière, z vers le haut. Le toit descend vers l’arrière. Le mur
gauche (x = 0) est le Pignon technique : les nids y sont adossés et la gouttière
des œufs le traverse.

Plancher : le caillebotis repose sur des lambourdes 45×95, portées par des
lisses d’appui 45×195 posées sur le châssis entre les bandes du Tapis, et par
des lisses de rive boulonnées dans l’ossature de façade et arrière (sabots). Le
vide entre le châssis et le caillebotis est le plénum : en bas, le Bac de
rétention et le Tapis (une bande entre deux lisses d’appui, dessinés par
nettoyage.py), qui sortent par le Pignon technique ; au-dessus, les lambourdes. Les entrées d’air basses y
débouchent ; l’air traverse ensuite le caillebotis. Le Sol de l’Abri est le
dessus du caillebotis.

Le Pignon technique a quatre sortes de passages : un par bande du Tapis (au
ras du châssis, sous un linteau), celui des gaines, celui des deux lignes du
Lavage (près de l’angle arrière, au plus court depuis le coffret de la
nourrice : ticket #47) et celui de la gouttière des œufs.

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

from alektor import portes
from alektor import quincaillerie as q
from alektor.piece import Collecte, Piece
from alektor.portes import GAUCHE, Pose, PortePosee, porte_thyra
from parametres import ParametreHorsLimites, Parametres

V = FreeCAD.Vector

OSSATURE = "Ossature"
LISSES_APPUI = "Lisses d’appui"
PLANCHER = "Plancher"
DOUBLAGE = "Isolation et doublage"
BARDAGE = "Bardage"
TOIT = "Toit"
OUVERTURES = "Ouvertures"
AMENAGEMENT = "Aménagement"
GROUPES = (OSSATURE, LISSES_APPUI, PLANCHER, DOUBLAGE, BARDAGE, TOIT, OUVERTURES, AMENAGEMENT)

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

LISSE_APPUI = (45, 195)  # le long des bandes du Tapis
LAMBOURDE = (45, 95)
PLENUM = LISSE_APPUI[1] + LAMBOURDE[1]  # du châssis au dessous du caillebotis
CAILLEBOTIS = 40

# Les gaines (eau, 230 V, signaux) entrent par le Pignon technique, chacune à
# son niveau au-dessus du Sol, au-dessus des nids.
GAINES = ("eau", "230 V", "signaux")
GAINE = 40  # section carrée réservée
GAINES_Z = 1650  # dessous de la plus basse, au-dessus du Sol
GAINES_PAS = (50, 60)  # entre deux gaines : en plan, en hauteur
# La gouttière des œufs sort par le Pignon technique, au bout des nids.
GOUTTIERE = (80, 60)  # largeur, hauteur
GOUTTIERE_Z = 300  # dessous de la sortie, au-dessus du Sol
JEU_PASSAGE = 20  # autour d’une gaine ou de la gouttière dans son passage
# Les deux lignes du Lavage (polyéthylène 25 mm, nettoyage.py) entrent par
# leur propre passage, au plus court depuis le coffret de la nourrice, dans
# l’angle arrière du Pignon technique (ticket #47 ; avant, par le passage des
# gaines) : à LIGNES_LAVAGE_RECUL de la face intérieure du mur arrière, assez
# loin de l’angle pour que le linteau passe sous le rampant ; au-dessus des
# gaines et de la hauteur de circulation : axe de chacune au-dessus du Sol
# (façade, arrière).
LIGNE_LAVAGE = 25
LIGNES_LAVAGE_Z = {"façade": 1830, "arrière": 1888}  # 58 d’écart : les coudes font 56
LIGNES_LAVAGE_RECUL = 400

PANNE = (63, 175)
ENTRAXE_PANNES = 1500
PANNEAU_TOIT = (1000, 40)  # largeur utile, épaisseur

HAUTEUR_LIBRE = 2000  # sous le point bas du toit

PORTE_SERVICE = (800, 1900)
BATI = 45
PORTE_POULES = (350, 450)  # le passage de la porte Thyra de cette taille
# Le passage est au-dessus du Sol : le cadre de la porte descend 3 cm plus bas, et le
# caillebotis reste amovible dessous.
PORTE_POULES_SEUIL = 50
BORD_TIRE_FOND = 18  # du trou au bord du montant : 3 diamètres d’un tire-fond de 6
CADRE = 30
CADRE_POULES = 27  # l’épaisseur d’une planche du commerce, où il se débite
FENETRE_HAUTEUR = 900
FENETRE_ALLEGE = 900
FENETRE_LARGEUR_MAX = 1200
VENT_HAUTE = 250
VENT_BASSE = 150
VENT_LARGEUR_MAX = 500
VENT_LARGEUR_MIN = 100

COULOIR = 800
# On circule dessous dans tout l’Abri ; au-dessus du Couloir, on garde
# HAUTEUR_LIBRE. Les buses du Lavage et leurs lignes restent au-dessus.
HAUTEUR_CIRCULATION = 1800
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

        self.sol = self.H + PLENUM + CAILLEBOTIS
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
        return self.dans_le_toit(Part.makeBox(x1 - x0, s1 - s0, n1 - n0), x0, s0, n0)

    def dans_le_toit(self, forme: Part.Shape, x, s, n) -> Part.Shape:
        """Une forme dessinée dans le repère du toit (x, s, n), posée en (x, s,
        n) puis mise à sa place dans le modèle."""
        forme = forme.copy()
        forme.translate(V(x, s, n))
        forme.rotate(V(0, 0, 0), V(1, 0, 0), -self.p.pente_toit)
        forme.translate(V(0, 0, self.z_toit0))
        return forme

    def y_du_toit(self, s: float, n: float) -> float:
        """L’ordonnée y, dans le modèle, d’un point (s, n) du repère du toit."""
        return s * self.cos + n * self.sin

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
        poules = self._baie_porte_des_poules()
        place = self.porte_des_poules().encombrement()
        if place.XMax > service.u0:
            raise ParametreHorsLimites(
                f"La porte des poules ({place.XLength:.0f} mm de long, vantail rangé "
                "vers la porte de service) ne tient pas dans la façade à côté d’elle."
            )
        fenetres = self._fenetres(self.xi0 + OSS, service.u0 - 2 * OSS)
        return [poules, *fenetres, service]

    def _baie_porte_des_poules(self) -> Baie:
        largeur, hauteur = PORTE_POULES
        q0 = self.xi0 + 200
        q1 = q0 + largeur
        z0 = self.sol + PORTE_POULES_SEUIL
        z1 = z0 + hauteur
        return Baie("Porte des poules", "porte_poules", q0 - CADRE_POULES, q1 + CADRE_POULES,
                    z0 - CADRE_POULES, z1 + CADRE_POULES, (q0, q1, z0, z1))

    def porte_des_poules(self) -> PortePosee:
        """La porte Thyra de la porte des poules : contre le doublage, dans
        l’Abri (les garde-corps de la Rampe bloquent le côté Préau), le vantail
        rangé vers la porte de service. Vue de l’intérieur, son bord gauche est
        du côté des x croissants, et elle est rangée à gauche."""
        _, q1, z0, _ = self._baie_porte_des_poules().clair
        return PortePosee(
            "Porte des poules", porte_thyra(" × ".join(map(str, PORTE_POULES))),
            Pose(V(q1, self.yi0, z0), 180, GAUCHE))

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

    # Le plénum et le Pignon technique.
    def bandes(self) -> list[tuple[float, float]]:
        """(y0, y1) de chaque bande du Tapis : côte à côte entre les montants
        d’angle du Pignon technique, séparées par une lisse d’appui."""
        n = self.p.bandes_tapis
        debut, fin = MUR + OSS, self.P - MUR - OSS
        largeur = (fin - debut - (n - 1) * LISSE_APPUI[0]) / n
        return [
            (round(debut + k * (largeur + LISSE_APPUI[0]), 3),
             round(debut + k * (largeur + LISSE_APPUI[0]) + largeur, 3))
            for k in range(n)
        ]

    def fin_nids(self) -> float:
        par_rangee = math.ceil(self.p.nombre_nids / len(NIDS_RANGEES))
        return self.yi0 + COULOIR + par_rangee * NID[0]

    def gaines(self) -> list[tuple[str, float, float]]:
        """(nom, y, z) de l’axe de chaque gaine où elle traverse le Pignon
        technique."""
        pas_y, pas_z = GAINES_PAS
        y0 = self.P / 2 - pas_y * (len(GAINES) - 1) / 2
        z0 = self.sol + GAINES_Z + GAINE / 2
        return [(nom, y0 + k * pas_y, z0 + k * pas_z) for k, nom in enumerate(GAINES)]

    def lignes_lavage(self) -> list[tuple[str, float, float]]:
        """(mur, y, z) de l’axe de chaque ligne du Lavage où elle traverse le
        Pignon technique : près de son angle arrière, l’une au-dessus de
        l’autre."""
        y = self.yi1 - LIGNES_LAVAGE_RECUL
        return [(mur, y, self.sol + z) for mur, z in LIGNES_LAVAGE_Z.items()]

    def sortie_oeufs(self) -> tuple[float, float, float, float]:
        """(y0, y1, z0, z1) de la gouttière des œufs dans le Pignon technique."""
        y0 = self.fin_nids()
        z0 = self.sol + GOUTTIERE_Z
        return y0, y0 + GOUTTIERE[0], z0, z0 + GOUTTIERE[1]

    def baies_pignon_technique(self) -> list[Baie]:
        baies = [
            Baie(f"Passage du tapis {k}", "passage", y0, y1, self.H,
                 self.H + LISSE_APPUI[1], (y0, y1, self.H, self.H + LISSE_APPUI[1]))
            for k, (y0, y1) in enumerate(self.bandes(), 1)
        ]
        gaines = self.gaines()
        j = JEU_PASSAGE + GAINE / 2
        u0, u1 = gaines[0][1] - j, gaines[-1][1] + j
        z0, z1 = gaines[0][2] - j, gaines[-1][2] + j
        baies.append(Baie("Passage des gaines", "passage", u0, u1, z0, z1,
                          (u0, u1, z0, z1)))
        lignes = self.lignes_lavage()
        j = JEU_PASSAGE + LIGNE_LAVAGE / 2
        u0, u1 = lignes[0][1] - j, lignes[0][1] + j
        z0 = min(z for _, _, z in lignes) - j
        z1 = max(z for _, _, z in lignes) + j
        baies.append(Baie("Passage des lignes de lavage", "passage", u0, u1, z0, z1,
                          (u0, u1, z0, z1)))
        y0, y1, z0, z1 = self.sortie_oeufs()
        j = JEU_PASSAGE
        baies.append(Baie("Sortie de la gouttière", "passage", y0 - j, y1 + j,
                          z0 - j, z1 + j, (y0 - j, y1 + j, z0 - j, z1 + j)))
        return baies

    def murs(self) -> list[Mur]:
        facade = Mur(self, "façade", self.baies_facade())
        arriere = Mur(self, "arrière", [])
        gauche = Mur(self, "gauche", self.baies_pignon_technique())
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

    def _trous_de_porte(self) -> list[float]:
        """Où les tire-fonds d’une porte Thyra entrent dans ce mur (u)."""
        if self.nom != "façade":
            return []
        return sorted({round(t.centre.x, 1) for t in self.imp.porte_des_poules().trous_fixation()})

    def _verticaux(self) -> list[Vertical]:
        fixes = [self.u_debut, self.u_fin - OSS]
        for baie in self.baies:
            fixes += [baie.u0 - OSS, baie.u1]
        # Un montant derrière chaque trou de fixation d’une porte, sauf où un
        # montant d’une baie le reçoit déjà loin de ses bords.
        for u in self._trous_de_porte():
            if not any(f + BORD_TIRE_FOND <= u <= f + OSS - BORD_TIRE_FOND for f in fixes):
                fixes.append(u - OSS / 2)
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


def _morceaux(forme: Part.Shape) -> list[Part.Shape]:
    """Les solides d’une forme découpée, dans un ordre stable."""
    solides = [s for s in forme.Solids if s.Volume > 1]
    return sorted(solides, key=lambda s: (
        round(s.BoundBox.XMin), round(s.BoundBox.YMin), round(s.BoundBox.ZMin)
    ))


def _cm(valeur: float) -> str:
    return f"{round(valeur)}"


def _ossature(mur: Mur, pieces: Collecte) -> list[Part.Shape]:
    imp, lieu = mur.imp, mur.nom
    formes = []

    def ajouter(designation, section, longueur, forme):
        formes.append(forme)
        return pieces.ajouter(OSSATURE, designation, BOIS, section, longueur,
                              forme, lieu)

    longueur = mur.u_fin - mur.u_debut
    # La lisse basse s’interrompt sous un passage qui part du châssis.
    lisse = mur.boite(mur.u_debut, mur.u_fin, 0, MUR, imp.H, imp.H + OSS)
    au_ras = [mur.boite(b.u0, b.u1, -1, MUR + 1, b.z0 - 1, b.z1)
              for b in mur.baies if b.z0 < mur.bas - TOL]
    for morceau in _morceaux(lisse.cut(au_ras) if au_ras else lisse):
        b = morceau.BoundBox
        longueur_lisse = b.YLength if mur.pignon else b.XLength
        piece = ajouter("Lisse basse", "45×95", longueur_lisse, morceau)
        if longueur_lisse >= BOULONS_LISSE_DES:
            _boulonner_sur_le_chassis(piece, OSSATURE, pieces)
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


BOULONS_LISSE_PAS = 600  # un boulon tous les 60 cm, deux au moins par lisse
BOULONS_LISSE_DES = 300  # pas de boulon dans un bout de lisse plus court
JEU_BOULON = 4  # la tige entre dans l’aile du tube d’acier


def _le_long(piece: Piece) -> list[tuple[float, float]]:
    """Les points (x, y), sur l’axe d’une pièce droite, de ses boulons répartis
    tous les BOULONS_LISSE_PAS, deux au moins."""
    b = piece.forme.BoundBox
    le_long_de_x = b.XLength >= b.YLength
    longueur = b.XLength if le_long_de_x else b.YLength
    n = max(2, math.ceil(longueur / BOULONS_LISSE_PAS))
    points = [(k + 0.5) * longueur / n for k in range(n)]
    if le_long_de_x:
        return [(b.XMin + u, b.Center.y) for u in points]
    return [(b.Center.x, b.YMin + u) for u in points]


def _boulonner_sur_le_chassis(piece: Piece, sous_ensemble: str,
                              pieces: Collecte) -> None:
    """Boulons verticaux d’une lisse posée sur le châssis, la tête noyée dans un
    lamage (rien ne dépasse sous ce qui s’y pose), l’écrou dans le tube."""
    b = piece.forme.BoundBox
    for x, y in _le_long(piece):
        forme = q.boulon(q.BOULON_M10x160.diametre, V(x, y, b.ZMax),
                         V(x, y, b.ZMin - JEU_BOULON), tete="noyee", ecrou=False)
        q.ajouter(pieces, q.BOULON_M10x160, forme, sous_ensemble, piece)


def _de_l_ossature(pieces: Collecte, designation: str, lieu: str) -> list[Piece]:
    return [x for x in pieces.par_groupe[OSSATURE]
            if x.designation == designation and f" {lieu} " in f" {x.nom} "]


def _decoupes(mur: Mur) -> list[Part.Shape]:
    """Les volumes des baies, à travers toutes les couches du mur."""
    return [mur.boite(b.u0, b.u1, -EXT - 10, INT + 10, b.z0, b.z1) for b in mur.baies]


def _couches(mur: Mur, ossature: list[Part.Shape], pieces: Collecte) -> None:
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


def _ouvertures(mur: Mur, pieces: Collecte) -> None:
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
            porte = pieces.ajouter(OUVERTURES, "Porte de service",
                                   "Porte pleine bois isolée, serrure", f"{clair}×40",
                                   cz1 - cz0, mur.boite(c0, c1, 30, 70, cz0, cz1), lieu)
            # Gonds et serrure vendus avec la porte, sur sa face extérieure.
            t = q.TOLE_FERRURE
            ferrures = [mur.boite(c0, c0 + 35, 30 - t, 30, z, z + 40)
                        for z in (cz0 + 200, cz1 - 240)]
            ferrures.append(mur.boite(c1 - 35, c1, 30 - t, 30,
                                      cz0 + 1000, cz0 + 1060))
            q.ajouter(pieces, q.GONDS_LOQUET_FOURNIS, q.plaques(*ferrures),
                      OUVERTURES, porte)
        elif baie.genre == "porte_poules":
            # Quatre côtés, seuil compris : la porte Thyra s’appuie dessus.
            cadre = brut.cut(mur.boite(c0, c1, -EXT - 10, INT + 10, cz0, cz1))
            pieces.ajouter(portes.GROUPE, "Cadre de porte des poules", BOIS,
                           f"{clair} clair", cz1 - cz0 + 2 * CADRE_POULES, cadre, lieu)
        elif baie.genre == "passage":
            continue  # libre : une Réservation le traverse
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


def _plancher(imp: Implantation, pieces: Collecte) -> None:
    # Lisses d’appui entre les bandes du Tapis, posées sur le châssis.
    bandes = imp.bandes()
    for (_, fin), _ in zip(bandes, bandes[1:]):
        lisse = pieces.ajouter(
            LISSES_APPUI, "Lisse d’appui", BOIS, "45×195", imp.L - 2 * MUR,
            Part.makeBox(imp.L - 2 * MUR, LISSE_APPUI[0], LISSE_APPUI[1],
                         V(MUR, fin, imp.H)),
        )
        _boulonner_sur_le_chassis(lisse, LISSES_APPUI, pieces)
    z = imp.H + LISSE_APPUI[1]
    # Lisses de rive dans l’ossature de façade et arrière : les lambourdes y
    # sont pendues par des sabots. Elles sont boulonnées au travers du mur, la
    # tête noyée côté intérieur, l’écrou sur la face extérieure de l’ossature
    # (dans la lame d’air du bardage).
    rives = {}
    for lieu, y, dehors in (("façade", MUR, 0), ("arrière", imp.P - MUR - OSS, imp.P)):
        rive = pieces.ajouter(
            PLANCHER, "Lisse de rive", BOIS, "45×95", imp.L - 2 * MUR,
            Part.makeBox(imp.L - 2 * MUR, OSS, LAMBOURDE[1], V(MUR, y, z)), lieu,
        )
        rives[lieu] = rive
        dedans = y + OSS if lieu == "façade" else y
        for x, _ in _le_long(rive):
            forme = q.boulon(q.BOULON_M10x160.diametre,
                             V(x, dedans, z + LAMBOURDE[1] / 2),
                             V(x, dehors, z + LAMBOURDE[1] / 2), tete="noyee")
            q.ajouter(pieces, q.BOULON_M10x160, forme, PLANCHER, rive,
                      *_de_l_ossature(pieces, "Lisse basse", lieu))
    centres = [imp.xi0 + k * imp.module for k in range(int((imp.xi1 - imp.xi0) // imp.module) + 1)]
    centres.append(imp.xi1)
    positions = sorted({
        round(min(max(c - LAMBOURDE[0] / 2, MUR), imp.L - MUR - LAMBOURDE[0]), 1)
        for c in centres
    })
    longueur = imp.P - 2 * MUR - 2 * OSS
    for x in positions:
        lambourde = pieces.ajouter(
            PLANCHER, "Lambourde", BOIS, "45×95", longueur,
            Part.makeBox(LAMBOURDE[0], longueur, LAMBOURDE[1],
                         V(x, MUR + OSS, z)),
        )
        # Un sabot à chaque bout, pendu à la lisse de rive.
        for lieu, y, sens in (("façade", MUR + OSS, 1),
                              ("arrière", MUR + OSS + longueur, -1)):
            joues = (x > MUR + TOL, x + LAMBOURDE[0] < imp.L - MUR - TOL)
            forme = q.sabot(LAMBOURDE[0], q.SABOT_45x95.longueur_mm, sens, joues)
            forme.translate(V(x, y, z))
            q.ajouter(pieces, q.SABOT_45x95, forme, PLANCHER, lambourde, rives[lieu])
    dessous = imp.H + PLENUM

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


def _profils_d_angle(imp: Implantation, pieces: Collecte) -> None:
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


def _toit(imp: Implantation, pieces: Collecte) -> None:
    largeur, hauteur = PANNE
    x0 = -EXT - imp.debord
    x1 = imp.L + EXT + imp.debord
    # Pannes : la première sur la façade, la dernière sur le mur arrière.
    s_avant = hauteur * imp.tan
    s_arriere = imp.P / imp.cos - largeur
    n = max(1, math.ceil((s_arriere - s_avant) * imp.cos / ENTRAXE_PANNES - 1e-9))
    pannes = [s_avant + k * (s_arriere - s_avant) / n for k in range(n + 1)]
    for s in pannes:
        panne = pieces.ajouter(TOIT, "Panne", BOIS, "63×175", x1 - x0,
                               imp.incline(x0, x1, s, s + largeur, -hauteur, 0))
        _equerres(imp, panne, s, pieces)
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


RETRAIT_EQUERRE = 5  # de la face intérieure du pignon, ou des closoirs


def _equerres(imp: Implantation, panne: Piece, s: float, pieces: Collecte) -> None:
    """Deux équerres là où la panne passe sur chaque pignon, une contre chaque
    face, l’aile posée sur l’appui (lisse rampante, ou lisse haute de la façade
    ou du mur arrière sous les pannes de rive), entre les closoirs et la face
    intérieure du pignon. Une face sans appui au-delà (face avant de la panne
    de façade) laisse son équerre à l’autre face, juste dans l’abri."""
    largeur, hauteur = PANNE
    l_equerre, _, aile = q.EQUERRE
    n = -hauteur

    def appuyee(face, sens):
        return 0 <= imp.y_du_toit(face + sens * aile, n) <= imp.P

    faces = [(face, sens) for face, sens in ((s, -1), (s + largeur, 1))
             if appuyee(face, sens)]
    for lieu in ("gauche", "droite"):
        if lieu == "gauche":
            dans_le_mur = MUR - RETRAIT_EQUERRE - l_equerre
            dans_l_abri = MUR + RETRAIT_EQUERRE
        else:
            dans_le_mur = imp.L - MUR + RETRAIT_EQUERRE
            dans_l_abri = imp.L - MUR - RETRAIT_EQUERRE - l_equerre
        poses = [(face, sens, dans_le_mur) for face, sens in faces]
        if len(poses) == 1:
            poses.append((faces[0][0], faces[0][1], dans_l_abri))
        for face, sens, x in poses:
            y = imp.y_du_toit(face + sens * aile / 2, n)
            if MUR <= y <= imp.P - MUR and x == dans_le_mur:
                appui = _de_l_ossature(pieces, "Lisse rampante", lieu)
            else:
                appui = _de_l_ossature(pieces, "Lisse haute",
                                       "façade" if y < imp.P / 2 else "arrière")
            forme = imp.dans_le_toit(q.equerre(sens), x, face, n)
            q.ajouter(pieces, q.EQUERRE_90, forme, TOIT, panne, *appui)


def _amenagement(imp: Implantation, pieces: Collecte) -> None:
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
    pieces = Collecte(GROUPES + (portes.GROUPE, q.GROUPE))
    for mur in imp.murs():
        ossature = _ossature(mur, pieces)
        _couches(mur, ossature, pieces)
        _ouvertures(mur, pieces)
    _plancher(imp, pieces)
    _profils_d_angle(imp, pieces)
    _toit(imp, pieces)
    _amenagement(imp, pieces)
    return pieces.liste()
