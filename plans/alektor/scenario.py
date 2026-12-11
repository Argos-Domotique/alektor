"""Le scénario du nettoyage : ce que le site joue en animation (spec
`choix-nettoyage`, ticket #31). Il fait partie du sous-ensemble Nettoyage.

C’est une **illustration du principe, pas le programme du boîtier** : l’ordre
des phases, leur phrase, une durée réelle d’ordre de grandeur (le site
compresse le temps), les pièces actives de chaque phase (par leur nom, celui
des nœuds du .glb) et les trajets des fientes et de l’eau. Une phase dont le
déroulé dépend de la semaine (le drain du parc au repos) porte ses variantes
dans `selon_la_semaine`.

Les trajets sont des polylignes calculées depuis la géométrie du modèle (boîtes
englobantes et dessus des pièces), dans le repère du .glb : mètres, y vers le
haut, arrondis au millimètre. Chacun dit sa nature (« fientes » ou « eau »),
la pièce d’où il part et celle où il finit. L’écoulement d’une bande puis son
eau filtrée se suivent : le premier finit où le second commence, sur la grille.

L’export l’écrit dans les extras de la scène, à côté des étapes de montage.
"""

from __future__ import annotations

from dataclasses import dataclass

import FreeCAD
import Part

from alektor import abri, nettoyage
from alektor.modele import Modele
from alektor.piece import Piece

AVERTISSEMENT = "Une illustration du principe, pas le programme du boîtier."
REPERE = "Celui du .glb : mètres, y vers le haut, arrondi au millimètre."
DEDANS = 5  # mm : un point posé au fond d’un bac est à l’intérieur de sa boîte
MARGE_BANDE = 50  # mm : l’eau d’une buse tombe à au moins 50 mm du bord d’une bande

# Semaine paire, le Parc A est ouvert : le Parc B se repose (et inversement).
SEMAINES = {"paire": "Parc B", "impaire": "Parc A"}


@dataclass(frozen=True)
class DefinitionPhase:
    frequence: str  # « chaque jour » ou « chaque semaine »
    duree_s: int  # durée réelle, ordre de grandeur
    phrase: str


EAU_FILTREE = "Eau filtrée vers le drain du parc au repos"  # la phase qui suit la semaine
PHASES = (
    ("Avance du tapis et chute des fientes", DefinitionPhase(
        "chaque jour", 45,
        "Chaque matin, le motoréducteur fait avancer les bandes : les fientes tombées "
        "la nuit à travers le caillebotis vont jusqu’au racleur, qui les fait tomber "
        "par la fente du capot dans les bacs à fientes ; le capteur de rotation "
        "vérifie que le tapis tourne.")),
    ("Lavage de la zone façade", DefinitionPhase(
        "chaque semaine", 300,
        "La vanne de la zone façade s’ouvre : ses 4 buses arrosent en demi-cercle, "
        "un trempage qui ramollit ce qui colle aux lattes puis un rinçage ; l’eau "
        "traverse le caillebotis et tombe dans les bacs de rétention.")),
    ("Lavage de la zone arrière", DefinitionPhase(
        "chaque semaine", 300,
        "La vanne de la zone façade se ferme, celle de la zone arrière s’ouvre : ses "
        "4 buses trempent puis rincent l’arrière de l’abri, l’eau tombe dans les bacs "
        "de rétention.")),
    ("Écoulement des bacs de rétention jusqu’à la grille", DefinitionPhase(
        "chaque semaine", 600,
        "L’eau descend la pente de 2 % de chaque bac de rétention jusqu’à son "
        "trop-plein, au point bas au-dessus de la console, et tombe sur la grille "
        "filtrante.")),
    ("Solides vers le bac à fientes", DefinitionPhase(
        "chaque semaine", 600,
        "Les solides restent sur la grille inclinée et glissent dans le bac à fientes "
        "placé sous son bout bas : ils iront au compost.")),
    (EAU_FILTREE, DefinitionPhase(
        "chaque semaine", 900,
        "L’eau traverse la grille puis la chaussette, coule dans le collecteur et "
        "passe par la vanne 3 voies, qui l’envoie dans le drain du parc au repos : "
        "le Parc B en semaine paire, le Parc A en semaine impaire. Tout descend, "
        "sans pompe.")),
)

V = FreeCAD.Vector


def _point(x: float, y: float, z: float) -> list[float]:
    """FreeCAD (mm, z vers le haut) → .glb (m, y vers le haut), au millimètre."""
    return [round(x / 1000, 3) + 0.0, round(z / 1000, 3) + 0.0, round(-y / 1000, 3) + 0.0]


def _trajet(nature: str, de: Piece, vers: Piece, points) -> dict:
    return {"nature": nature, "de": de.nom, "vers": vers.nom,
            "points": [_point(*p) for p in points]}


def _dessus(piece: Piece, x: float, y: float) -> float:
    """Le dessus de la pièce à la verticale de (x, y)."""
    fil = Part.makeBox(1, 1, 2e5, V(x - 0.5, y - 0.5, -1e5))
    commun = piece.forme.common(fil)
    if commun.Volume < 1e-9:
        raise ValueError(f"aucune matière de {piece.nom} à la verticale de ({x:.0f}, {y:.0f})")
    return commun.BoundBox.ZMax


def _centre(piece: Piece) -> tuple[float, float]:
    b = piece.forme.BoundBox
    return (b.XMin + b.XMax) / 2, (b.YMin + b.YMax) / 2


class _Pieces:
    """Les pièces du Nettoyage, par désignation et par lieu (« bande 1 »,
    « zone façade », « Parc A »)."""

    def __init__(self, modele: Modele):
        self.toutes = modele.groupe(nettoyage.GROUPE)
        self.caillebotis = max(x.forme.BoundBox.ZMax for x in modele.groupe(abri.PLANCHER)
                               if x.designation == "Panneau de caillebotis")

    def de(self, designation: str, lieu: str | None = None) -> list[Piece]:
        return [x for x in self.toutes if x.designation == designation
                and (lieu is None or f" {lieu} " in f" {x.nom} ")]

    def une(self, designation: str, lieu: str | None = None) -> Piece:
        (piece,) = self.de(designation, lieu)
        return piece

    def noms(self, designations, lieu: str | None = None) -> list[str]:
        """Les noms, dans l’ordre du modèle."""
        return [x.nom for x in self.toutes if x.designation in designations
                and (lieu is None or f" {lieu} " in f" {x.nom} ")]

    def bandes(self) -> list[str]:
        return [f"bande {k}" for k in range(1, len(self.de("Bande du tapis")) + 1)]

    def bac_sous(self, x: float, y: float) -> Piece:
        (bac,) = [b for b in self.de("Bac à fientes")
                  if b.forme.BoundBox.XMin < x < b.forme.BoundBox.XMax
                  and b.forme.BoundBox.YMin < y < b.forme.BoundBox.YMax]
        return bac


def _avance_du_tapis(pc: _Pieces) -> tuple[list[str], list[dict]]:
    """Par bac à fientes : du caillebotis à la bande, le long de la bande
    jusqu’au rouleau extérieur, au racleur, puis au fond du bac."""
    xe = _centre(pc.une("Rouleau extérieur"))[0]
    trajets = []
    for bande in pc.bandes():
        tapis = pc.une("Bande du tapis", bande).forme.BoundBox
        xf = _centre(pc.une("Rouleau du fond", bande))[0]
        racleur = pc.une("Racleur", bande).forme.BoundBox
        xr = (racleur.XMin + racleur.XMax) / 2
        x0 = (xe + xf) / 2  # sous les perchoirs, au milieu de l’abri
        for bac in pc.de("Bac à fientes", bande):
            y = _centre(bac)[1]
            trajets.append(_trajet("fientes", pc.une("Bande du tapis", bande), bac, [
                (x0, y, pc.caillebotis), (x0, y, tapis.ZMax), (xe, y, tapis.ZMax),
                (xr, y, racleur.ZMax), (xr, y, bac.forme.BoundBox.ZMin + DEDANS)]))
    pieces = pc.noms({"Bande du tapis", "Rouleau du fond", "Rouleau extérieur",
                      "Motoréducteur du tapis", "Capteur de rotation", "Racleur",
                      "Capot des bacs à fientes", "Bac à fientes"})
    return pieces, trajets


def _lavage(pc: _Pieces, mur: str) -> tuple[list[str], list[dict]]:
    """Par buse de la zone : de la buse, à travers le caillebotis, dans le Bac
    de rétention de la bande la plus proche."""
    zone = f"zone {mur}"
    bandes = [(pc.une("Bande du tapis", b).forme.BoundBox, pc.une("Membrane de bac", b))
              for b in pc.bandes()]
    trajets = []
    for buse in pc.de("Buse 8 VAN", zone):
        x, y = _centre(buse)
        tapis, membrane = min(bandes, key=lambda t: max(t[0].YMin - y, y - t[0].YMax, 0))
        y_sol = min(max(y, tapis.YMin + MARGE_BANDE), tapis.YMax - MARGE_BANDE)
        trajets.append(_trajet("eau", buse, membrane, [
            (x, y, buse.forme.BoundBox.ZMin), (x, y_sol, pc.caillebotis),
            (x, y_sol, _dessus(membrane, x, y_sol))]))
    pieces = (pc.noms({"Coffret de la nourrice", "Arrivée de la nourrice",
                       "Réducteur de pression", "Manomètre", "Nourrice"})
              + pc.noms({"Vanne à bille motorisée"} | nettoyage.LAVAGE, zone))
    return pieces, trajets


def _sur_la_grille(pc: _Pieces, bande: str) -> tuple[float, float, float]:
    """Où l’eau du trop-plein de la bande tombe sur sa grille."""
    x, y = _centre(pc.une("Trop-plein", bande))
    return x, y, _dessus(pc.une("Grille filtrante", bande), x, y)


def _ecoulement(pc: _Pieces) -> tuple[list[str], list[dict]]:
    """Par bande : du fond du Bac de rétention, le long de sa pente, au
    trop-plein, puis sur la grille."""
    trajets = []
    for bande in pc.bandes():
        membrane = pc.une("Membrane de bac", bande)
        trop_plein = pc.une("Trop-plein", bande)
        grille = pc.une("Grille filtrante", bande)
        x0 = _centre(pc.une("Rouleau du fond", bande))[0]
        x, y, z = _sur_la_grille(pc, bande)
        t = trop_plein.forme.BoundBox
        trajets.append(_trajet("eau", membrane, grille, [
            (x0, y, _dessus(membrane, x0, y)), (x, y, t.ZMax), (x, y, t.ZMin), (x, y, z)]))
    return pc.noms({"Membrane de bac", "Trop-plein"}), trajets


def _solides(pc: _Pieces) -> tuple[list[str], list[dict]]:
    """Par bande : de là où l’eau tombe sur la grille, le long de sa pente, au
    fond du bac à fientes sous son bout bas."""
    trajets, bacs = [], []
    for bande in pc.bandes():
        grille = pc.une("Grille filtrante", bande)
        x, y, z = _sur_la_grille(pc, bande)
        x_bas = grille.forme.BoundBox.XMin + DEDANS
        bac = pc.bac_sous(x_bas, y)
        bacs.append(bac.nom)
        trajets.append(_trajet("fientes", grille, bac, [
            (x, y, z), (x_bas, y, _dessus(grille, x_bas, y)),
            (x_bas, y, bac.forme.BoundBox.ZMin + DEDANS)]))
    return pc.noms({"Grille filtrante"}) + bacs, trajets


def _eau_filtree(pc: _Pieces) -> tuple[list[str], dict]:
    """Par semaine et par bande : de la grille, par la chaussette, le collecteur
    et la vanne 3 voies, au départ du drain du parc au repos."""
    collecteur = pc.une("Collecteur d’eau filtrée").forme.BoundBox
    vanne = pc.une("Vanne 3 voies motorisée").forme.BoundBox
    drains = {parc: pc.une("Drain d’épandage", parc) for parc in SEMAINES.values()}
    centres = [_centre(d) for d in drains.values()]
    xv = sum(x for x, _ in centres) / len(centres)
    yv = sum(y for _, y in centres) / len(centres)
    zv = (vanne.ZMin + vanne.ZMax) / 2
    z_collecteur = collecteur.ZMin + nettoyage.COLLECTEUR[2]
    selon = {}
    for semaine, parc in SEMAINES.items():
        drain = drains[parc]
        xd, yd = _centre(drain)
        d = drain.forme.BoundBox
        trajets = []
        for bande in pc.bandes():
            chaussette = pc.une("Chaussette filtrante", bande)
            xc, yc = _centre(chaussette)
            c = chaussette.forme.BoundBox
            trajets.append(_trajet("eau", pc.une("Grille filtrante", bande), drain, [
                _sur_la_grille(pc, bande), (xc, yc, c.ZMax), (xc, yc, c.ZMin),
                (xc, yc, z_collecteur), (xv, yv, z_collecteur), (xv, yv, zv), (xd, yd, zv),
                (xd, yd, d.ZMax), (xd, yd, d.ZMin)]))
        selon[semaine] = {"parc_au_repos": parc, "pieces": [drain.nom], "trajets": trajets}
    pieces = pc.noms({"Chaussette filtrante", "Collecteur d’eau filtrée",
                      "Vanne 3 voies motorisée"})
    return pieces, selon


def scenario(modele: Modele) -> dict:
    """Le scénario du nettoyage, tel que l’export l’écrit dans les extras de la
    scène : déterministe (ordre du modèle, points au millimètre)."""
    pc = _Pieces(modele)
    contenus = {
        "Avance du tapis et chute des fientes": _avance_du_tapis(pc),
        "Lavage de la zone façade": _lavage(pc, "façade"),
        "Lavage de la zone arrière": _lavage(pc, "arrière"),
        "Écoulement des bacs de rétention jusqu’à la grille": _ecoulement(pc),
        "Solides vers le bac à fientes": _solides(pc),
    }
    phases = []
    for numero, (nom, definition) in enumerate(PHASES, start=1):
        phase = {"numero": numero, "nom": nom, "frequence": definition.frequence,
                 "duree_s": definition.duree_s, "phrase": definition.phrase}
        if nom == EAU_FILTREE:
            phase["pieces"], phase["selon_la_semaine"] = _eau_filtree(pc)
            phase["trajets"] = []
        else:
            phase["pieces"], phase["trajets"] = contenus[nom]
        phases.append(phase)
    return {"avertissement": AVERTISSEMENT, "repere": REPERE, "phases": phases}
