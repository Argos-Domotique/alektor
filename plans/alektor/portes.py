"""La porte Thyra, lue dans sa copie figée (plans/thyra/, ticket #54).

La porte est conçue dans son propre dépôt ; plans/copier_thyra.py en tire, à un
commit précis, les pièces visibles et la fiche d’intégration. Ce module les lit
et les pose : il ne connaît ni l’autre dépôt, ni où va chaque porte (abri.py
place la porte des poules, preau.py les trappes des Parcs).

Repère de la fiche (mm), vu du Côté protégé : x le long du passage depuis son
bord gauche, y vers le mur (le cadre s’y appuie en y = APPUI_MUR), z depuis le
seuil. La copie est rangée à droite ; rangée à gauche, la porte est son miroir
par le plan médian du passage.
"""

from __future__ import annotations

import datetime
import json
from dataclasses import dataclass, replace
from functools import cache
from pathlib import Path

import FreeCAD
import Part

from alektor.piece import Piece, depuis_forme
from alektor.prix import Article

COPIE = Path(__file__).resolve().parents[1] / "thyra"
PREREGLAGES = ("350 × 450", "400 × 500")
FORMAT_FICHE = 1  # le format de la fiche d’intégration que ce module sait lire
APPUI_MUR = 80

GROUPE = "Portes"
POULES = "Porte des poules"  # le nom de la porte de l’Abri ; trappe() nomme les autres
MATERIAU = "Porte automatique Thyra, électronique câblée à la main"

# Le site de Thyra : ce que les plans ne redisent pas.
PAGE_THYRA = "https://argos-domotique.github.io/thyra/docs/porte/vue-3d"
LISTE_ACHAT = "https://argos-domotique.github.io/thyra/docs/porte/liste-des-pieces"
OUTILLAGE = "THYRA-OUTILLAGE"
# Sa notice « Monter la porte », au commit de la copie : ce qui se fait sur l’établi, la
# fixation au mur, puis le boîtier et les réglages, sur la porte fixée.
ETAPES_ETABLI, ETAPE_MUR, ETAPES_BOITIER = "2 à 9", 10, "11 à 20"

DROITE, GAUCHE = "droite", "gauche"


@dataclass(frozen=True)
class Pose:
    """Où va une porte : `bord_gauche`, le bord gauche du passage (vu du Côté
    protégé) au seuil, sur la face du mur où le cadre s’appuie ; `angle`, la
    rotation autour de la verticale (degrés ; 0 : le mur est vers les y
    croissants) ; `rangement`, le côté où le vantail ouvert se range."""

    bord_gauche: FreeCAD.Vector
    angle: float
    rangement: str

    def __post_init__(self):
        if self.rangement not in (DROITE, GAUCHE):
            raise ValueError(f"rangement {self.rangement!r} : {DROITE} ou {GAUCHE}")

    @property
    def placement(self) -> FreeCAD.Placement:
        """Du repère de la fiche à celui du modèle."""
        rotation = FreeCAD.Rotation(FreeCAD.Vector(0, 0, 1), self.angle)
        appui = rotation.multVec(FreeCAD.Vector(0, APPUI_MUR, 0))
        return FreeCAD.Placement(self.bord_gauche - appui, rotation)


@dataclass(frozen=True)
class Trou:
    """Un trou de fixation du cadre : son centre sur la face du mur, le sens où
    la vis entre dans le mur."""

    centre: FreeCAD.Vector
    sens: FreeCAD.Vector
    diametre_mm: float


@dataclass(frozen=True)
class PorteThyra:
    prereglage: str
    commit: str  # SHA du commit de Thyra d’où vient la copie
    course_mm: float  # déplacement du vantail, de fermé à rangé
    fiche: dict  # la fiche d’intégration, telle que Thyra la publie
    # Les pièces fermées, rangées à droite, dans le repère de la fiche.
    copie: tuple[Piece, ...]
    mobiles: frozenset[str]  # les noms des pièces qui suivent le vantail

    def _x(self, x: float, pose: Pose) -> float:
        return x if pose.rangement == DROITE else self.fiche["passage"]["largeur_mm"] - x

    def _point(self, x: float, y: float, z: float, pose: Pose) -> FreeCAD.Vector:
        return pose.placement.multVec(FreeCAD.Vector(self._x(x, pose), y, z))

    def pieces(self, pose: Pose, ouverture: float = 0) -> list[Piece]:
        """Les pièces à leur place, le vantail de 0 (fermé) à 1 (ouvert)."""
        if not 0 <= ouverture <= 1:
            raise ValueError(f"ouverture {ouverture} : de 0 (fermée) à 1 (ouverte)")
        milieu = FreeCAD.Vector(self.fiche["passage"]["largeur_mm"] / 2, 0, 0)
        posees = []
        for piece in self.copie:
            forme = piece.forme
            if piece.nom in self.mobiles:
                forme.translate(FreeCAD.Vector(self.course_mm * ouverture, 0, 0))
            if pose.rangement == GAUCHE:
                forme = forme.mirror(milieu, FreeCAD.Vector(1, 0, 0))
            forme.Placement = pose.placement.multiply(forme.Placement)
            posees.append(depuis_forme(piece.nom, GROUPE, piece.designation, piece.materiau,
                                       piece.section, piece.longueur_mm, forme))
        return posees

    def trous_fixation(self, pose: Pose) -> list[Trou]:
        sens = pose.placement.Rotation.multVec(FreeCAD.Vector(0, 1, 0))
        return [Trou(self._point(t["x_mm"], APPUI_MUR, t["z_mm"], pose), sens, t["diametre_mm"])
                for t in self.fiche["trous_fixation"]]

    def encombrement(self, pose: Pose) -> FreeCAD.BoundBox:
        """La place prise, vantail ouvert ou fermé, lue dans la fiche."""
        boite = FreeCAD.BoundBox()
        for e in self.fiche["encombrement"].values():
            for bout in ("min", "max"):
                boite.add(self._point(*(e[f"{axe}_{bout}_mm"] for axe in "xyz"), pose))
        return boite

    def entree_cable(self, pose: Pose) -> FreeCAD.Vector:
        """Où le câble du bus entre dans le boîtier, par-dessous."""
        c = self.fiche["entree_cable"]
        return self._point(c["x_mm"], c["y_mm"], c["z_mm"], pose)


@dataclass(frozen=True)
class PortePosee:
    """Une porte à sa place dans le modèle : « Porte des poules »."""

    nom: str
    porte: PorteThyra
    pose: Pose

    def _nommer(self, nom: str) -> str:
        """« Vantail 1 » → « Vantail porte des poules 1 »."""
        base, numero = nom.rsplit(" ", 1)
        return f"{base} {self.nom[0].lower()}{self.nom[1:]} {numero}"

    def pieces(self, ouverture: float = 0) -> list[Piece]:
        """Ses pièces, le vantail de 0 (fermé) à 1 (ouvert), nommées d’après elle."""
        return [replace(piece, nom=self._nommer(piece.nom), kit=self.nom)
                for piece in self.porte.pieces(self.pose, ouverture)]

    def pieces_du_vantail(self) -> list[str]:
        """Les noms des pièces qui suivent le vantail, dans l’ordre de la copie."""
        return [self._nommer(piece.nom) for piece in self.porte.copie
                if piece.nom in self.porte.mobiles]

    def course(self) -> FreeCAD.Vector:
        """Le déplacement du vantail dans le modèle, de fermé à ouvert (mm)."""
        sens = 1 if self.pose.rangement == DROITE else -1
        return self.pose.placement.Rotation.multVec(
            FreeCAD.Vector(sens * self.porte.course_mm, 0, 0))

    def trous_fixation(self) -> list[Trou]:
        return self.porte.trous_fixation(self.pose)

    def encombrement(self) -> FreeCAD.BoundBox:
        return self.porte.encombrement(self.pose)

    @property
    def section(self) -> str:
        """Ce qu’on achète, dans la liste des pièces : « Thyra 350 × 450 »."""
        return f"Thyra {self.porte.prereglage}"


def trappe(parc: str) -> str:
    """Le nom de la porte vers un Parc : « Trappe vers le Parc A »."""
    return f"Trappe vers le {parc}"


def prereglage_du_passage(passage: tuple[int, int]) -> str:
    """(350, 450) → « 350 × 450 », le préréglage de Thyra qui ouvre ce passage."""
    return " × ".join(map(str, passage))


def taille(prereglage: str) -> str:
    """« 350 × 450 » → « 350x450 », comme dans les noms de fichiers de Thyra."""
    return prereglage.replace(" × ", "x")


def reference(prereglage: str) -> str:
    """« 350 × 450 » → « THYRA-350x450 », sa référence dans la liste chiffrée."""
    return "THYRA-" + taille(prereglage)


def notice(prereglage: str) -> str:
    """La notice de montage de cette taille, à imprimer, sur le site de Thyra."""
    return f"https://argos-domotique.github.io/thyra/porte/notice-{taille(prereglage)}.pdf"


@cache
def articles() -> dict[str, Article]:
    """Ce que la liste chiffrée achète à Thyra, au prix et à la date des fiches :
    une porte entière par taille, et l’outillage, le même pour toutes."""
    def article(ref, nom, unite, prix, date):
        return Article(ref, nom, "u", 1, unite, prix, datetime.date.fromisoformat(date),
                       "liste d’achat de Thyra")

    table, outillages = {}, []
    for prereglage in PREREGLAGES:
        prix = porte_thyra(prereglage).fiche["prix"]
        ref = reference(prereglage)
        table[ref] = article(ref, f"Porte Thyra {prereglage}, électronique câblée à la main",
                             "porte", prix["total_eur"], prix["date_releve"])
        outillages.append((prix["outillage_eur"], prix["date_releve"]))
    table[OUTILLAGE] = article(OUTILLAGE, "Outillage de la liste d’achat de Thyra", "jeu",
                               *max(outillages))
    return table


@cache
def porte_thyra(prereglage: str) -> PorteThyra:
    """La copie figée d’un préréglage (« 350 × 450 » ou « 400 × 500 »)."""
    if prereglage not in PREREGLAGES:
        raise ValueError(f"préréglage {prereglage!r} : {' ou '.join(PREREGLAGES)}")
    base = COPIE / f"porte-{taille(prereglage)}"
    copie = json.loads(base.with_suffix(".json").read_text("utf-8"))
    fiche = copie["fiche"]
    if (fiche["format"], fiche["cadre"]["appui_mur_y_mm"]) != (FORMAT_FICHE, APPUI_MUR):
        raise ValueError(f"{base.name}.json : la fiche d’intégration de Thyra a changé de "
                         "format ou de plan d’appui, relire ses champs dans alektor/portes.py")
    compose = Part.Shape()
    compose.importBrep(str(base.with_suffix(".brep")))
    formes = compose.childShapes(True, True)
    if len(formes) != len(copie["pieces"]):
        raise ValueError(f"{base.name} : {len(formes)} formes pour {len(copie['pieces'])} pièces")
    pieces = tuple(
        depuis_forme(p["nom"], p["groupe"], p["designation"], p["materiau"], p["section"],
                     p["longueur_mm"], forme)
        for p, forme in zip(copie["pieces"], formes))
    return PorteThyra(prereglage, copie["commit"], copie["course_mm"], fiche, pieces,
                      frozenset(p["nom"] for p in copie["pieces"] if p["suit_le_vantail"]))
