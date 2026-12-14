"""Le scénario du nettoyage : ce que le site joue en animation (spec
`choix-nettoyage`, ticket #31). Il fait partie du sous-ensemble Nettoyage.

C’est une **illustration du principe, pas le programme du boîtier** : l’ordre
des phases, leur phrase, une durée réelle d’ordre de grandeur (le site
compresse le temps), les pièces actives de chaque phase (par leur nom, celui
des nœuds du .glb) et les trajets des fientes et de l’eau. Une phase dont le
déroulé dépend de la semaine (le drain du parc au repos) porte ses variantes
dans `selon_la_semaine`.

Le chemin (ticket #36) : la bande avance chaque jour et pendant le lavage ; ce
qu’elle porte (fientes, eau et ce que les buses décollent) reste sur son dessus
jusqu’au racleur, qui le fait tomber sur la grille. Les solides glissent dans
les bacs à fientes, l’eau traverse la grille, la chaussette, le collecteur et
la vanne 3 voies jusqu’au drain du parc au repos. Le Bac de rétention n’est
plus qu’une sécurité : il se vide par son point bas, sans seuil, sur la même
grille (ticket #40).

Les trajets sont des polylignes calculées depuis la géométrie du modèle (boîtes
englobantes et dessus des pièces), dans le repère du .glb : mètres, y vers le
haut, arrondis au millimètre. Chacun dit sa nature (« fientes » ou « eau »),
la pièce d’où il part et celle où il finit. Il passe 1 mm au-dessus des faces
qu’il longe et ne traverse aucune pièce pleine (la bande en premier) : l’eau
ne traverse que la grille, la chaussette et les conduits, les fientes que le
caillebotis. L’eau de secours finit sur la grille là où commence l’eau
filtrée ; celle d’une buse, à la même hauteur, à son y.

L’export l’écrit dans les extras de la scène, à côté des étapes de montage.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import FreeCAD
import Part

from alektor import abri, nettoyage
from alektor.modele import Modele
from alektor.piece import Piece

AVERTISSEMENT = "Une illustration du principe, pas le programme du boîtier."
REPERE = "Celui du .glb : mètres, y vers le haut, arrondi au millimètre."
DEDANS = 5  # mm : un point posé au fond d’un bac est à l’intérieur de sa boîte
DESSUS = 1  # mm : au-dessus d’une face que le trajet longe
MARGE_BANDE = 50  # mm : l’eau d’une buse tombe à au moins 50 mm du bord d’une bande
AUTOUR = 34  # mm : rayon du tour du rouleau extérieur, hors de la bande
AU_BOUT = 2  # mm : au-delà du bout bas de la grille, d’où les solides tombent
ENTRE_LAMBOURDES = 10  # mm : d’une lambourde à la verticale qui passe à côté

# Semaine paire, le Parc A est ouvert : le Parc B se repose (et inversement).
SEMAINES = {"paire": "Parc B", "impaire": "Parc A"}


@dataclass(frozen=True)
class DefinitionPhase:
    frequence: str  # « chaque jour » ou « chaque semaine »
    duree_s: int  # durée réelle, ordre de grandeur
    phrase: str


AVANCE = "Avance du tapis et chute des fientes"
SECOURS = "Évacuation des bacs de rétention, en secours"
SOLIDES = "Solides vers le bac à fientes"
EAU_FILTREE = "Eau filtrée vers le drain du parc au repos"  # la phase qui suit la semaine
PHASES = (
    (AVANCE, DefinitionPhase(
        "chaque jour", 45,
        "Chaque matin, le motoréducteur fait avancer les bandes : les fientes tombées "
        "la nuit à travers le caillebotis vont jusqu’au racleur, qui les fait tomber "
        "sur la grille ; elles y glissent jusqu’à la fente du capot et tombent dans "
        "les bacs à fientes. Le capteur de rotation vérifie que le tapis tourne.")),
    ("Lavage de la zone façade", DefinitionPhase(
        "chaque semaine", 300,
        "La vanne de la zone façade s’ouvre et les bandes avancent : les 4 buses "
        "arrosent en demi-cercle, un trempage qui ramollit ce qui colle aux lattes "
        "puis un rinçage. L’eau traverse le caillebotis, reste sur le dessus des "
        "bandes et part avec elles jusqu’au racleur, qui la fait tomber sur la "
        "grille avec ce que les buses ont décollé.")),
    ("Lavage de la zone arrière", DefinitionPhase(
        "chaque semaine", 300,
        "La vanne de la zone façade se ferme, celle de la zone arrière s’ouvre : ses "
        "4 buses trempent puis rincent l’arrière de l’abri, et les bandes portent "
        "l’eau jusqu’au racleur, qui la fait tomber sur la grille.")),
    (SECOURS, DefinitionPhase(
        "chaque semaine", 300,
        "Le bac de rétention sous chaque bande est une sécurité : il reçoit les "
        "gouttes des bords et du brin du retour, ou une fuite. L’eau descend sa "
        "pente de 2 % jusqu’à son point bas, où l’évacuation, sans seuil et "
        "toujours ouverte, la vide sur la même grille : le bac ne garde pas d’eau.")),
    (SOLIDES, DefinitionPhase(
        "chaque semaine", 600,
        "Les solides restent sur la grille, pentue à 32°, et glissent jusqu’à son "
        "bout bas : ils tombent par la fente du capot dans les bacs à fientes et "
        "iront au compost.")),
    (EAU_FILTREE, DefinitionPhase(
        "chaque semaine", 900,
        "L’eau traverse la grille puis la chaussette, coule dans le collecteur et "
        "passe par la vanne 3 voies, qui l’envoie dans le drain du parc au repos : "
        "le Parc B en semaine paire, le Parc A en semaine impaire. Tout descend, "
        "sans pompe.")),
)

V = FreeCAD.Vector


def point_glb(x: float, y: float, z: float) -> list[float]:
    """FreeCAD (mm, z vers le haut) → .glb (m, y vers le haut), au millimètre."""
    return [round(x / 1000, 3) + 0.0, round(z / 1000, 3) + 0.0, round(-y / 1000, 3) + 0.0]


def _trajet(nature: str, de: Piece, vers: Piece, points) -> dict:
    return {"nature": nature, "de": de.nom, "vers": vers.nom,
            "points": [point_glb(*p) for p in points]}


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
    « zone façade », « Parc A »), et les cotes du plénum."""

    def __init__(self, modele: Modele):
        self.toutes = nettoyage.pieces(modele)
        self.plenum = nettoyage.Plenum.depuis(modele.parametres)
        self.console = nettoyage.Console.depuis(modele.parametres, self.plenum)
        self.caillebotis = max(x.forme.BoundBox.ZMax for x in modele.groupe(abri.PLANCHER)
                               if x.designation == "Panneau de caillebotis")
        self.lambourdes = sorted((x.forme.BoundBox.XMin, x.forme.BoundBox.XMax)
                                 for x in modele.groupe(abri.PLANCHER)
                                 if x.designation == "Lambourde")

    def entre_les_lambourdes(self, x: float) -> float:
        """Le x le plus proche où une verticale passe entre deux lambourdes, à
        ENTRE_LAMBOURDES au moins de chacune : l’eau et les fientes traversent
        le caillebotis entre elles."""
        if all(x <= a - ENTRE_LAMBOURDES or x >= b + ENTRE_LAMBOURDES
               for a, b in self.lambourdes):
            return x
        libres = [(b1 + ENTRE_LAMBOURDES, a2 - ENTRE_LAMBOURDES)
                  for (_, b1), (a2, _) in zip(self.lambourdes, self.lambourdes[1:])
                  if a2 - b1 > 2 * ENTRE_LAMBOURDES]
        return min((min(max(x, a), b) for a, b in libres), key=lambda v: abs(v - x))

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

    def sur_la_grille(self, bande: str, x: float, y: float) -> tuple[float, float, float]:
        return x, y, _dessus(self.une("Grille filtrante", bande), x, y) + DESSUS


def _par_le_racleur(pc: _Pieces, bande: str, y: float) -> list[tuple[float, float, float]]:
    """Du dessus de la bande sur le rouleau extérieur, autour de lui, sur la
    lame du racleur, puis la chute jusque sur la grille."""
    pl = pc.plenum
    xe, axe = pl.x_exterieur, pl.axe
    dessus = pc.une("Bande du tapis", bande).forme.BoundBox.ZMax + DESSUS
    racleur = pc.une("Racleur", bande).forme.BoundBox
    lame = pl.x_lame - nettoyage.LAME[0] / 2
    tour = [(xe - AUTOUR * math.cos(math.radians(a)), y, axe + AUTOUR * math.sin(math.radians(a)))
            for a in (60, 30)]
    return [(xe, y, dessus), *tour, (lame, y, racleur.ZMax + DESSUS),
            (pl.x_chute, y, racleur.ZMax + DESSUS), *_sur_la_grille_ou_son_deflecteur(pc, bande, y)]


def _sur_la_grille_ou_son_deflecteur(pc: _Pieces, bande: str, y: float) -> list[tuple[float, float, float]]:
    """Où arrive la chute : sur la grille, ou sur le pan d’un déflecteur, d’où
    elle glisse de côté jusqu’à la grille."""
    x = pc.plenum.x_chute
    grille = pc.une("Grille filtrante", bande).forme.BoundBox
    for deflecteur in pc.de("Déflecteur de grille", bande):
        b = deflecteur.forme.BoundBox
        if b.YMin <= y <= b.YMax:
            cotes = [c for c in (b.YMin - DESSUS, b.YMax + DESSUS) if grille.YMin < c < grille.YMax]
            return [(x, y, _dessus(deflecteur, x, y) + DESSUS),
                    pc.sur_la_grille(bande, x, min(cotes, key=lambda c: abs(c - y)))]
    return [pc.sur_la_grille(bande, x, y)]


def _de_la_grille_au_bac(pc: _Pieces, bande: str, y: float, bac: Piece):
    """Le long de la grille, de sa chute à son bout bas, puis dans le bac."""
    grille = pc.une("Grille filtrante", bande).forme.BoundBox
    x_bout = grille.XMin + DEDANS
    z_bout = _dessus(pc.une("Grille filtrante", bande), grille.XMin + 0.5, y) + DESSUS
    return [(x_bout, y, _dessus(pc.une("Grille filtrante", bande), x_bout, y) + DESSUS),
            (grille.XMin - AU_BOUT, y, z_bout),
            (grille.XMin - AU_BOUT, y, bac.forme.BoundBox.ZMin + DEDANS)]


def _avance_du_tapis(pc: _Pieces) -> tuple[list[str], list[dict]]:
    """Par bac à fientes : du caillebotis à la bande, le long de la bande
    jusqu’au rouleau extérieur, par le racleur sur la grille, puis au fond du
    bac."""
    trajets = []
    for bande in pc.bandes():
        tapis = pc.une("Bande du tapis", bande)
        dessus = tapis.forme.BoundBox.ZMax + DESSUS
        # Sous les perchoirs, au milieu de l’abri, entre deux lambourdes.
        x0 = pc.entre_les_lambourdes((pc.plenum.x_exterieur + pc.plenum.x_fond) / 2)
        for bac in pc.de("Bac à fientes", bande):
            y = _centre(bac)[1]
            trajets.append(_trajet("fientes", tapis, bac, [
                (x0, y, pc.caillebotis), (x0, y, dessus), *_par_le_racleur(pc, bande, y),
                *_de_la_grille_au_bac(pc, bande, y, bac)]))
    pieces = pc.noms(_TAPIS | {"Grille filtrante", "Déflecteur de grille", "Capot des bacs à fientes",
                               "Bac à fientes"})
    return pieces, trajets


_TAPIS = frozenset({"Bande du tapis", "Rouleau du fond", "Rouleau extérieur",
                    "Motoréducteur du tapis", "Capteur de rotation", "Racleur"})


def _lavage(pc: _Pieces, mur: str) -> tuple[list[str], list[dict]]:
    """Par buse de la zone : de la buse, à travers le caillebotis, sur le dessus
    de la bande la plus proche, avec elle jusqu’au racleur, puis sur la grille."""
    zone = f"zone {mur}"
    bandes = [(b, pc.une("Bande du tapis", b).forme.BoundBox) for b in pc.bandes()]
    trajets = []
    for buse in pc.de("Buse 8 VAN", zone):
        x, y = _centre(buse)
        bande, tapis = min(bandes, key=lambda t: max(t[1].YMin - y, y - t[1].YMax, 0))
        y_sol = min(max(y, tapis.YMin + MARGE_BANDE), tapis.YMax - MARGE_BANDE)
        x_sol = pc.entre_les_lambourdes(x)
        trajets.append(_trajet("eau", buse, pc.une("Grille filtrante", bande), [
            (x, y, buse.forme.BoundBox.ZMin), (x_sol, y_sol, pc.caillebotis),
            (x_sol, y_sol, tapis.ZMax + DESSUS), *_par_le_racleur(pc, bande, y_sol)]))
    pieces = (pc.noms({"Coffret de la nourrice", "Arrivée de la nourrice",
                       "Réducteur de pression", "Manomètre", "Nourrice"})
              + pc.noms({"Vanne à bille motorisée"} | nettoyage.LAVAGE, zone)
              + pc.noms(_TAPIS | {"Grille filtrante"}))
    return pieces, trajets


def _chute(pc: _Pieces, bande: str) -> tuple[float, float, float]:
    """Où tombe, sur la grille de la bande, ce que le racleur fait tomber au
    droit de l’évacuation : là commence l’eau filtrée."""
    return pc.sur_la_grille(bande, pc.plenum.x_chute,
                            _centre(pc.une("Évacuation de bac", bande))[1])


def _secours(pc: _Pieces) -> tuple[list[str], list[dict]]:
    """Par bande : du point bas du Bac de rétention, au pied de la rive de
    bout, dans l’évacuation, sur la grille, puis le long d’elle jusqu’à la
    chute ; toujours en descendant (ticket #40)."""
    trajets = []
    for bande in pc.bandes():
        membrane = pc.une("Membrane de bac", bande)
        evacuation = pc.une("Évacuation de bac", bande)
        x, y = _centre(evacuation)
        x0 = pc.plenum.x_point_bas
        e = evacuation.forme.BoundBox
        trajets.append(_trajet("eau", membrane, pc.une("Grille filtrante", bande), [
            (x0, y, e.ZMax + DESSUS), (x, y, e.ZMax + DESSUS),
            (x, y, e.ZMin), pc.sur_la_grille(bande, x, y), _chute(pc, bande)]))
    return pc.noms({"Membrane de bac", "Évacuation de bac", "Grille filtrante"}), trajets


def _solides(pc: _Pieces) -> tuple[list[str], list[dict]]:
    """Par bac : de la chute du racleur sur la grille, le long de sa pente,
    au fond du bac sous son bout bas."""
    trajets = []
    for bande in pc.bandes():
        grille = pc.une("Grille filtrante", bande)
        for bac in pc.de("Bac à fientes", bande):
            y = _centre(bac)[1]
            trajets.append(_trajet("fientes", grille, bac, [
                pc.sur_la_grille(bande, pc.plenum.x_chute, y),
                *_de_la_grille_au_bac(pc, bande, y, bac)]))
    return pc.noms({"Grille filtrante", "Déflecteur de grille", "Capot des bacs à fientes", "Bac à fientes"}), trajets


def _eau_filtree(pc: _Pieces) -> tuple[list[str], dict]:
    """Par semaine et par bande : de la chute sur la grille, par la chaussette,
    le collecteur et la vanne 3 voies, au départ du drain du parc au repos."""
    collecteur = pc.une("Collecteur d’eau filtrée").forme.BoundBox
    vanne = pc.une("Vanne 3 voies motorisée")
    drains = {parc: pc.une("Drain d’épandage", parc) for parc in SEMAINES.values()}
    centres = [_centre(d) for d in drains.values()]
    xv = sum(x for x, _ in centres) / len(centres)
    yv = sum(y for _, y in centres) / len(centres)
    zv = vanne.forme.BoundBox.ZMin + nettoyage.VANNE_3V[0] / 2
    z_collecteur = collecteur.ZMin + nettoyage.COLLECTEUR_PAROI + DESSUS
    selon = {}
    for semaine, parc in SEMAINES.items():
        drain = drains[parc]
        d = drain.forme.BoundBox
        # Son départ, dans le manchon, de son côté de la vanne.
        yd = min(d.YMin, d.YMax, key=lambda y: abs(y - yv))
        zd = pc.console.z_drain
        trajets = []
        for bande in pc.bandes():
            chaussette = pc.une("Chaussette filtrante", bande)
            xc, yc = _centre(chaussette)
            c = chaussette.forme.BoundBox
            trajets.append(_trajet("eau", pc.une("Grille filtrante", bande), drain, [
                _chute(pc, bande), (xc, yc, c.ZMax), (xc, yc, c.ZMin),
                (xc, yc, z_collecteur), (xv, yv, z_collecteur), (xv, yv, zv), (xv, yd, zd)]))
        selon[semaine] = {"parc_au_repos": parc, "pieces": [drain.nom], "trajets": trajets}
    pieces = pc.noms({"Chaussette filtrante", "Collecteur d’eau filtrée",
                      "Vanne 3 voies motorisée"})
    return pieces, selon


def scenario(modele: Modele) -> dict:
    """Le scénario du nettoyage, tel que l’export l’écrit dans les extras de la
    scène : déterministe (ordre du modèle, points au millimètre)."""
    pc = _Pieces(modele)
    contenus = {
        AVANCE: _avance_du_tapis(pc),
        "Lavage de la zone façade": _lavage(pc, "façade"),
        "Lavage de la zone arrière": _lavage(pc, "arrière"),
        SECOURS: _secours(pc),
        SOLIDES: _solides(pc),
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
