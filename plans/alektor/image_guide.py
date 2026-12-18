"""L’image cotée d’une sous-étape détaillée (ticket #50), à la manière de la
notice de Thyra :

- en haut, la **vue** : ce que la sous-étape travaille en orange, ce qui est
  déjà là en gris, ses cotes en violet, ses trous et sa visserie à leur place,
  chaque article avec son nombre et sa référence ;
- en bas à gauche, le **gros plan** d’un détail illisible sur la vue ;
- en bas à droite, la vignette **« Déjà monté »** : tout le bloc à ce moment du
  montage, la sous-étape en orange ;
- dessous, les **« Cotes de pose, en mm »** : chaque cote et chaque trou porte sur
  le dessin un numéro cerclé, et cette légende dit ce qu’il mesure, comme sur les
  images de Thyra.

Aucun texte n’en chevauche un autre : chaque étiquette (numéro de cote ou
de trou, article) essaie des places autour de ce qu’elle désigne et prend la première
libre, à l’écart des traits ; si aucune ne l’est, l’image est refusée plutôt
que dessinée illisible. Les corps des textes sont choisis pour rester lisibles
quand l’image tient dans la largeur d’un téléphone.

La sortie est un SVG déterministe, que la CI compare par ce qu’il montre.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

import FreeCAD
import Part

from alektor.dessin import axes, nombre_svg, projeter
from alektor.modele import Modele
from alektor.notice import (ARRIERE, DESSOUS, DESSUS, FACADE, FOND, PIGNON, Cote, Detail,
                            Guide, Loupe, cotes_de_pose, pieces)
from alektor.pdf import largeur_texte

V = FreeCAD.Vector

LARGEUR, HAUTEUR = 720, 620  # px
BORD = 8
BAS = 408  # le haut de la bande du gros plan et de la vignette
VIGNETTE = (478.0, BAS + 14.0, 712.0, 612.0)
GROS_PLAN = (8.0, BAS + 14.0, 466.0, 612.0)
# Où tient le dessin lui-même ; autour, la place des cotes et des étiquettes.
DESSIN = (96.0, 66.0, 624.0, 330.0)
# Sans gros plan, une pièce haute prend aussi la place à gauche de la vignette.
DESSIN_HAUT = (96.0, 66.0, 396.0, 540.0)

CORPS_ARTICLE = 16
CORPS_LEGENDE = 14
RAYON = 12  # du numéro cerclé d’une cote ou d’un trou
LIGNE_LEGENDE = 27  # px, par ligne des « Cotes de pose »
FLECHE_MIN = 16  # px : une ligne de cote plus courte a des traits obliques
DIAGONALE = 2000.0  # mm : les formes sont agrandies jusque-là avant d’être projetées
TOLERANCE = 2.5  # mm : un trait de l’ensemble sur un trait de la pièce seule

TRAIT_POSE = "#d9480f"  # les couleurs de la notice de Thyra : orange, ce qu’on pose
TRAIT_DEJA = "#9aa5af"
COULEUR_COTE = "#7048e8"
COULEUR_VISSERIE = "#1864ab"
COULEUR_LEGENDE = "#495057"


# --- Traits --------------------------------------------------------------------


def distance(p, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    longueur = dx * dx + dy * dy
    t = 0.0 if longueur == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / longueur))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


class Grille:
    """Les segments d’une vue, rangés par case, pour trouver vite ceux qui
    passent près d’un point."""

    CASE = 20.0

    def __init__(self, traits):
        self.cases: dict[tuple[int, int], list] = {}
        for trait in traits:
            for a, b in zip(trait, trait[1:]):
                for i in range(math.floor(min(a[0], b[0]) / self.CASE) - 1,
                               math.floor(max(a[0], b[0]) / self.CASE) + 2):
                    for j in range(math.floor(min(a[1], b[1]) / self.CASE) - 1,
                                   math.floor(max(a[1], b[1]) / self.CASE) + 2):
                        self.cases.setdefault((i, j), []).append((a, b))

    def touche(self, p) -> bool:
        case = (math.floor(p[0] / self.CASE), math.floor(p[1] / self.CASE))
        return any(distance(p, a, b) <= TOLERANCE for a, b in self.cases.get(case, ()))


def milieu(trait):
    a, b = trait[0], trait[1]
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def _traverse(a, b, boite) -> bool:
    """Le segment ab passe-t-il dans la boîte (Liang-Barsky) ?"""
    x0, y0, x1, y1 = boite
    t0, t1 = 0.0, 1.0
    dx, dy = b[0] - a[0], b[1] - a[1]
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if abs(p) < 1e-9:
            if q < 0:
                return False
        elif p < 0:
            t0 = max(t0, q / p)
        else:
            t1 = min(t1, q / p)
        if t0 > t1:
            return False
    return True


# --- Projection ------------------------------------------------------------------


@dataclass
class Plan:
    """Une vue projetée : traits orange et gris, en mm du modèle à l’écran."""

    direction: tuple
    poses: list  # traits orange
    deja: list

    def boite(self, traits=None):
        points = [p for t in (traits or self.poses + self.deja) for p in t]
        return (min(p[0] for p in points), min(p[1] for p in points),
                max(p[0] for p in points), max(p[1] for p in points))


def uv(point, direction) -> tuple[float, float]:
    u, v, _ = axes(direction)
    p = V(*point)
    return p.dot(u), p.dot(v)


def planifier(montrees, contexte, direction, diagonale=DIAGONALE) -> Plan:
    """`montrees` : (désignation, forme) en orange ; `contexte` : formes grises."""
    toutes = [f for _, f in montrees] + list(contexte)
    boite = FreeCAD.BoundBox()
    for f in toutes:
        boite.add(f.BoundBox)
    k = max(1.0, diagonale / boite.DiagonalLength)

    def agrandie(forme):
        copie = forme.copy()
        copie.scale(k, V(0, 0, 0))
        return copie

    par_designation: dict[str, list] = {}
    for d, f in montrees:
        par_designation.setdefault(d, []).append(agrandie(f))
    ensemble = projeter([f for fs in par_designation.values() for f in fs]
                        + [agrandie(f) for f in contexte], direction)
    grilles = [Grille(projeter(fs, direction).traits) for fs in par_designation.values()]

    def reduit(trait):
        return tuple((p[0] / k, p[1] / k) for p in trait)

    poses, deja = [], []
    for trait in ensemble.traits:
        # À trois endroits : la longue arête d’une pièce grise contre laquelle la
        # pièce orange s’appuie en son milieu reste grise.
        a, b = trait[0], trait[1]
        points = [(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])) for t in (0.5, 0.2, 0.8)]
        posee = any(all(g.touche(p) for p in points) for g in grilles)
        (poses if posee else deja).append(reduit(trait))
    return Plan(direction, poses, deja)


@dataclass(frozen=True)
class Cadrage:
    """Du plan (mm) à l’image (px)."""

    direction: tuple
    echelle: float
    u: float  # le coin haut gauche du plan…
    v: float
    x: float  # …et sa place dans l’image
    y: float

    @staticmethod
    def dans(boite, direction, zone) -> Cadrage:
        u0, v0, u1, v1 = boite
        x0, y0, x1, y1 = zone
        largeur, hauteur = max(u1 - u0, 1e-6), max(v1 - v0, 1e-6)
        e = min((x1 - x0) / largeur, (y1 - y0) / hauteur)
        return Cadrage(direction, e, u0, v1, (x0 + x1 - largeur * e) / 2,
                       (y0 + y1 - hauteur * e) / 2)

    def plan(self, p) -> tuple[float, float]:
        return self.x + (p[0] - self.u) * self.echelle, self.y + (self.v - p[1]) * self.echelle

    def ecran(self, point) -> tuple[float, float]:
        return self.plan(uv(point, self.direction))

    def chemin(self, traits) -> str:
        return "".join("M" + "L".join(f"{nombre_svg(x)} {nombre_svg(y)}" for x, y in map(self.plan, t))
                       for t in traits)


# --- Étiquettes --------------------------------------------------------------------


@dataclass(frozen=True)
class Etiquette:
    genre: str  # « cote », « trou », « article », « legende »
    texte: str
    boite: tuple[float, float, float, float]


class ImageIllisible(ValueError):
    """Une étiquette n’a trouvé aucune place libre."""


@dataclass
class Feuille:
    """Une zone de l’image où l’on place des étiquettes sans chevauchement."""

    zone: tuple[float, float, float, float]
    etiquettes: list[Etiquette] = field(default_factory=list)
    interdites: list[tuple] = field(default_factory=list)  # boîtes où rien ne va
    lignes: list[tuple] = field(default_factory=list)  # cotes et renvois : à éviter beaucoup
    dessin: list[tuple] = field(default_factory=list)  # traits du dessin : à éviter un peu
    svg: list[str] = field(default_factory=list)
    cotes: list[tuple[Cote, float]] = field(default_factory=list)

    def libre(self, boite, jeu=3.0) -> bool:
        x0, y0, x1, y1 = boite
        a0, b0, a1, b1 = self.zone
        if x0 < a0 or y0 < b0 or x1 > a1 or y1 > b1:
            return False
        return all(x1 + jeu <= o[0] or o[2] + jeu <= x0 or y1 + jeu <= o[1] or o[3] + jeu <= y0
                   for o in self.interdites + [e.boite for e in self.etiquettes])

    def placer(self, genre, texte, largeur, hauteur, centres, renvoi=None):
        """Le centre retenu parmi `centres`. `renvoi` : le point que désigne
        l’étiquette ; la ligne qui l’y relie ne passe sur aucun texte."""
        meilleur = None
        for rang, (x, y) in enumerate(centres):
            boite = (x - largeur / 2, y - hauteur / 2, x + largeur / 2, y + hauteur / 2)
            if not self.libre(boite):
                continue
            cout = rang * 0.15 if renvoi is None else 0.0  # sinon, la distance départage
            cout += 6 * sum(1 for a, b in self.lignes if _traverse(a, b, boite))
            cout += sum(1 for a, b in self.dessin if _traverse(a, b, boite))
            if renvoi is not None:
                if any(_traverse((x, y), renvoi, e.boite) for e in self.etiquettes):
                    continue
                cout += 2 * sum(1 for a, b in self.lignes if _croisent((x, y), renvoi, a, b))
                cout += math.dist((x, y), renvoi) / 25
            if meilleur is None or cout < meilleur[0] - 1e-9:
                meilleur = (cout, (x, y), boite)
        if meilleur is None:
            raise ImageIllisible(f"aucune place pour « {texte} »")
        _, centre, boite = meilleur
        self.etiquettes.append(Etiquette(genre, texte, boite))
        if renvoi is not None:
            self.lignes.append((centre, renvoi))
        return centre


def _croisent(a, b, c, d) -> bool:
    def cote(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return cote(a, b, c) * cote(a, b, d) < 0 and cote(c, d, a) * cote(c, d, b) < 0


def _texte(x, y, texte, classe, corps, couleur, gras=True, ancre="middle") -> str:
    poids = ' font-weight="bold"' if gras else ""
    largeur = largeur_texte(texte, corps, gras) + 4
    x0 = {"start": x - 2, "middle": x - largeur / 2, "end": x - largeur + 2}[ancre]
    # Un fond blanc sous le texte : les traits du dessin ne le barrent pas.
    return (f'<rect x="{nombre_svg(x0)}" y="{nombre_svg(y - corps * 0.48)}" width="{nombre_svg(largeur)}" '
            f'height="{nombre_svg(corps * 0.96)}" fill="#ffffff" fill-opacity="0.9"/>'
            f'<text x="{nombre_svg(x)}" y="{nombre_svg(y + corps * 0.35)}" class="{classe}" '
            f'text-anchor="{ancre}" font-family="Helvetica, Arial, sans-serif" font-size="{corps}"{poids} '
            f'fill="{couleur}">{texte}</text>')


def _ligne(a, b, couleur, epaisseur=1.2, tirets="") -> str:
    style = f' stroke-dasharray="{tirets}"' if tirets else ""
    return (f'<line x1="{nombre_svg(a[0])}" y1="{nombre_svg(a[1])}" x2="{nombre_svg(b[0])}" y2="{nombre_svg(b[1])}" '
            f'stroke="{couleur}" stroke-width="{epaisseur}"{style}/>')


def _autour(p, distances=(26, 38, 52, 70, 92, 118, 150, 190)):
    """Des places autour d’un point, de plus en plus loin."""
    return [(p[0] + d * math.cos(math.radians(a)), p[1] + d * math.sin(math.radians(a)))
            for d in distances for a in (-60, -120, 60, 120, -30, -150, 30, 150, 0, 180, -90, 90)]


# --- Cotes, trous, visserie ------------------------------------------------------------


def _geometrie(cote: Cote, cadrage: Cadrage):
    """Les deux bouts mesurés, et ceux de la ligne de cote, tirée du dessin."""
    a, b = cadrage.ecran(cote.a), cadrage.ecran(cote.b)
    o = cadrage.ecran((0.0, 0.0, 0.0))
    d = cadrage.ecran(tuple(100 * c for c in cote.vers))
    dx, dy = d[0] - o[0], d[1] - o[1]
    norme = math.hypot(dx, dy)
    if norme < 1e-6:
        return a, b, a, b
    dx, dy = dx / norme * cote.recul, dy / norme * cote.recul
    return a, b, (a[0] + dx, a[1] + dy), (b[0] + dx, b[1] + dy)


def _numero(x, y, n, classe) -> list[str]:
    return [f'<circle cx="{nombre_svg(x)}" cy="{nombre_svg(y)}" r="{RAYON}" fill="#ffffff" '
            f'stroke="{COULEUR_COTE}" stroke-width="1.6"/>',
            f'<text x="{nombre_svg(x)}" y="{nombre_svg(y + 5)}" class="{classe}" text-anchor="middle" '
            f'font-family="Helvetica, Arial, sans-serif" font-size="14" font-weight="bold" '
            f'fill="{COULEUR_COTE}">{n}</text>']


def _tracer_cotes(feuille: Feuille, cadrage: Cadrage, cotes, numeros) -> None:
    """Les lignes d’abord, toutes ; puis leurs numéros, à l’écart des lignes."""
    traces = [(c, *_geometrie(c, cadrage)) for c in cotes]
    x0, y0, x1, y1 = feuille.zone
    for cote, a, b, p, q in traces:
        if not all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in (p, q)):
            raise ImageIllisible(f"la ligne de cote « {cote.objet}, {cote.quoi} » sort de son cadre")
        feuille.cotes.append((cote, math.dist(p, q)))
        feuille.lignes.append((p, q))
        for bout, pied in ((a, p), (b, q)):
            if math.dist(bout, pied) > 1:
                feuille.lignes.append((bout, pied))
                feuille.svg.append(_ligne(bout, pied, COULEUR_COTE, 0.7))
        if math.dist(p, q) >= FLECHE_MIN:
            feuille.svg.append(f'<path d="M{nombre_svg(p[0])} {nombre_svg(p[1])}L{nombre_svg(q[0])} {nombre_svg(q[1])}" '
                               f'stroke="{COULEUR_COTE}" stroke-width="1.4" fill="none" '
                               'marker-start="url(#fleche-cote)" marker-end="url(#fleche-cote)"/>')
            continue
        # Des traits obliques, lisibles même sur une cote de quelques pixels.
        feuille.svg.append(_ligne(p, q, COULEUR_COTE, 1.4))
        for x, y in (p, q):
            feuille.svg.append(_ligne((x - 4, y + 4), (x + 4, y - 4), COULEUR_COTE, 1.8))
    for cote, a, b, p, q in sorted(traces, key=lambda t: (round(math.dist(t[3], t[4]), 1), numeros[id(t[0])])):
        n = numeros[id(cote)]
        largeur = hauteur = 2 * RAYON + 2
        longueur = math.dist(p, q) or 1.0
        ux, uy = (q[0] - p[0]) / longueur, (q[1] - p[1]) / longueur
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        # De l’axe de la ligne au bord du texte, selon chaque direction.
        le_long = abs(ux) * largeur / 2 + abs(uy) * hauteur / 2
        travers = abs(uy) * largeur / 2 + abs(ux) * hauteur / 2 + 5
        centres = []
        if longueur > 2 * le_long + 14:
            centres += [(mx, my)]
            centres += [(mx + s * ux * longueur * f, my + s * uy * longueur * f)
                        for f in (0.15, 0.3) if longueur * (0.5 - f) > le_long + 6 for s in (1, -1)]
        else:
            for loin in (0, 8, 20, 36):
                centres += [(mx + s * -uy * (travers + loin), my + s * ux * (travers + loin)) for s in (1, -1)]
                centres += [(q[0] + ux * (le_long + 9 + loin), q[1] + uy * (le_long + 9 + loin)),
                            (p[0] - ux * (le_long + 9 + loin), p[1] - uy * (le_long + 9 + loin))]
            centres += _autour((mx, my), (40, 56, 76, 100, 130, 165))
        centres += sorted(_grille_de_places(feuille.zone), key=lambda c: (round(math.dist(c, (mx, my))), c))[:900]
        # Sa propre ligne passe sous le texte, en son milieu : elle ne compte pas.
        siennes = {(p, q), (a, p), (b, q)}
        autres = feuille.lignes
        feuille.lignes = [l for l in autres if l not in siennes]
        x, y = feuille.placer("cote", str(n), largeur, hauteur, centres)
        feuille.lignes = autres
        if math.dist((x, y), (mx, my)) > le_long + travers + 24:
            feuille.svg.append(_ligne((x, y), (mx, my), COULEUR_COTE, 0.7, "3 2"))
        feuille.svg += _numero(x, y, n, "cote")


def _renvoi(feuille, genre, lignes, corps, couleur, centres, cibles) -> None:
    """Une étiquette d’une ou deux lignes, reliée à sa cible la plus proche, ou à la
    suivante si un numéro la couvre déjà."""
    largeur = max(largeur_texte(t, corps, True) for t in lignes) + 8
    hauteur = len(lignes) * (corps + 2)
    cibles = sorted(cibles, key=lambda c: (round(min(math.dist(c, p) for p in centres), 1), c))
    for meilleur in cibles:
        try:
            x, y = feuille.placer(genre, " ".join(lignes), largeur, hauteur, centres, meilleur)
            break
        except ImageIllisible:
            if meilleur is cibles[-1]:
                raise
    # La ligne part du bord du texte.
    dx, dy = meilleur[0] - x, meilleur[1] - y
    t = min((largeur / 2 / abs(dx)) if dx else 9.0, (hauteur / 2 / abs(dy)) if dy else 9.0, 1.0)
    feuille.svg.append(_ligne((x + t * dx, y + t * dy), meilleur, couleur, 0.9))
    for i, texte in enumerate(lignes):
        yi = y - hauteur / 2 + (corps + 2) * (i + 0.5)
        feuille.svg.append(_texte(x, yi, texte, genre, corps, couleur))


def _tracer_axes(feuille: Feuille, cadrage: Cadrage, lignes) -> None:
    for a, b in lignes:
        a, b = cadrage.ecran(a), cadrage.ecran(b)
        feuille.svg.append(_ligne(a, b, COULEUR_COTE, 0.9, "7 4"))
        feuille.dessin.append((a, b))


def _tracer_trous(feuille: Feuille, cadrage: Cadrage, trous, numeros, nommes=None) -> None:
    """Chaque trou à sa place ; un numéro pour ceux de `nommes` (tous, par
    défaut)."""
    w = axes(cadrage.direction)[2]
    for trou in trous:
        de_face = abs(V(*trou.sens).dot(w)) > 0.3
        centres = [cadrage.ecran(c) for c in trou.centres]
        rayon = max(trou.diametre / 2 * cadrage.echelle, 3.5)
        for x, y in centres:
            if de_face:
                feuille.svg.append(
                    f'<circle class="trou" cx="{nombre_svg(x)}" cy="{nombre_svg(y)}" r="{nombre_svg(rayon)}" fill="none" '
                    f'stroke="{TRAIT_POSE}" stroke-width="1.6"/>')
            bras = rayon + 3
            feuille.svg.append(_ligne((x - bras, y), (x + bras, y), COULEUR_COTE, 0.8))
            feuille.svg.append(_ligne((x, y - bras), (x, y + bras), COULEUR_COTE, 0.8))
            feuille.lignes += [((x - bras, y), (x + bras, y)), ((x, y - bras), (x, y + bras))]
    for trou in trous if nommes is None else nommes:
        centres = [cadrage.ecran(c) for c in trou.centres]
        n = numeros[id(trou)]
        for cible in centres:
            try:
                x, y = feuille.placer("trou", str(n), 2 * RAYON + 2, 2 * RAYON + 2, _autour(cible), cible)
                break
            except ImageIllisible:
                if cible is centres[-1]:
                    raise
        longueur = math.dist((x, y), cible) or 1.0
        bord = (x + (cible[0] - x) / longueur * RAYON, y + (cible[1] - y) / longueur * RAYON)
        feuille.svg += [_ligne(bord, cible, COULEUR_COTE, 1), *_numero(x, y, n, "trou")]


def _symbole(cadrage: Cadrage, e, pleine=False) -> str:
    """Une vis (tête et tige, ou croix vue de face), un écrou (hexagone).
    `pleine` : la seconde sorte de vis d’une image, pour la distinguer."""
    x, y = cadrage.ecran(e.point)
    u, v, w = axes(cadrage.direction)
    sens = V(*e.sens)
    if e.reference.startswith(("AXE", "TIGE", "MAMELON")):  # dessinés avec leur pièce : un point le désigne
        return f'<circle class="visserie" cx="{nombre_svg(x)}" cy="{nombre_svg(y)}" r="3" fill="{COULEUR_VISSERIE}"/>'
    if "ECROU" in e.reference:
        coins = " ".join(f"{nombre_svg(x + 5 * math.cos(math.radians(60 * k)))},"
                         f"{nombre_svg(y + 5 * math.sin(math.radians(60 * k)))}" for k in range(6))
        return (f'<polygon class="visserie" points="{coins}" fill="#ffffff" stroke="{COULEUR_VISSERIE}" '
                f'stroke-width="1.8"/>')
    dx, dy = sens.dot(u), -sens.dot(v)
    norme = math.hypot(dx, dy)
    if norme < 0.35:  # de face
        return (f'<g class="visserie" stroke="{COULEUR_VISSERIE}" stroke-width="1.5">'
                f'<circle cx="{nombre_svg(x)}" cy="{nombre_svg(y)}" r="4" fill="{COULEUR_VISSERIE if pleine else "#ffffff"}"/>'
                f'<path d="M{nombre_svg(x - 2.4)} {nombre_svg(y)}h4.8M{nombre_svg(x)} {nombre_svg(y - 2.4)}v4.8"/></g>')
    dx, dy = dx / norme, dy / norme
    # Dessinée prête à entrer : sa pointe au trou.
    tx, ty = x - 15 * dx, y - 15 * dy
    return (f'<g class="visserie" stroke="{COULEUR_VISSERIE}" stroke-linecap="round">'
            f'<path stroke-width="2" d="M{nombre_svg(tx)} {nombre_svg(ty)}L{nombre_svg(x)} {nombre_svg(y)}"/>'
            f'<path stroke-width="3.2" d="M{nombre_svg(tx - 4 * dy)} {nombre_svg(ty + 4 * dx)}'
            f'L{nombre_svg(tx + 4 * dy)} {nombre_svg(ty - 4 * dx)}"/></g>')


def _grille_de_places(zone, pas=9):
    x0, y0, x1, y1 = zone
    return [(x0 + i * pas, y0 + j * pas) for j in range(int((y1 - y0) / pas) + 1)
            for i in range(int((x1 - x0) / pas) + 1)]


def _tracer_visserie(feuille, cadrage, emplacements, totaux) -> None:
    """Chaque fixation à sa place, puis par article une étiquette : son nombre
    sur l’image, sa référence et, si la vue n’en montre qu’une partie, son
    nombre dans toute la sous-étape."""
    par_reference: dict[str, list] = {}
    for e in emplacements:
        par_reference.setdefault(e.reference, []).append(e)
    vis = [r for r in par_reference if "VIS-" in r]
    for reference, places in par_reference.items():
        for e in places:
            if e.forme is None:
                feuille.svg.append(_symbole(cadrage, e, reference in vis[1:]))
            x, y = cadrage.ecran(e.point)
            # Un texte ne cache pas une vis.
            feuille.lignes += [((x - 4, y), (x + 4, y)), ((x, y - 4), (x, y + 4))]
            u, v, _ = axes(cadrage.direction)
            dx, dy = V(*e.sens).dot(u), -V(*e.sens).dot(v)
            if e.forme is None and math.hypot(dx, dy) >= 0.35:  # la vis vue de côté, hors du trou
                norme = math.hypot(dx, dy) / 19
                feuille.lignes += [((x - dx / norme, y - dy / norme), (x, y))] * 2
    for reference, places in par_reference.items():
        points = [cadrage.ecran(_centre(e)) for e in places]
        lignes = [f"{len(places)} × {reference}"]
        if totaux.get(reference, 0) > len(places):
            lignes.append(f"({totaux[reference]} en tout)")
        if len(places) > 20:  # entre deux rangées de vis, une seule ligne tient
            lignes = [" ".join(lignes)]
        g = (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))
        grille = sorted(_grille_de_places(feuille.zone), key=lambda p: (round(math.dist(p, g)), p))
        _renvoi(feuille, "article", lignes, CORPS_ARTICLE, COULEUR_VISSERIE, grille, points)


def _centre(e):
    if e.forme is None:
        return e.point
    c = e.forme.BoundBox.Center
    return (c.x, c.y, c.z)


# --- L’image ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Image:
    svg: str
    etiquettes: tuple[Etiquette, ...]
    cotes: tuple[tuple[Cote, float], ...]  # chaque cote et la longueur de sa ligne, en pixels


FLECHE = (f'<defs><marker id="fleche-cote" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5.5" '
          f'markerHeight="5.5" orient="auto-start-reverse"><path d="M0 1L10 5L0 9z" fill="{COULEUR_COTE}"/>'
          '</marker></defs>')


def _couper(objet: str, reste: str, limite: float) -> list[str]:
    """La phrase d’une cote en lignes d’au plus `limite` px ; son objet, en gras,
    ouvre la première."""
    lignes, courante = [], largeur_texte(f"{objet} : ", CORPS_LEGENDE, True)
    mots: list[str] = []
    for mot in reste.split(" "):
        longueur = largeur_texte(f"{mot} ", CORPS_LEGENDE)
        if mots and courante + longueur > limite:
            lignes.append(" ".join(mots))
            mots, courante = [], 0.0
        mots.append(mot)
        courante += longueur
    return lignes + [" ".join(mots)]


def _cotes_de_pose(lignes) -> tuple[list[str], list[Etiquette], int]:
    """La légende sous le dessin : numéro, objet et position ; et la hauteur de
    l’image entière."""
    if not lignes:
        return [], [], HAUTEUR
    marge, retrait = 16, 16 + 2 * RAYON + 10
    svg = [f'<g class="tableau-cotes" font-family="Helvetica, Arial, sans-serif" font-size="{CORPS_LEGENDE}" '
           f'fill="#212529"><path d="M{marge} {HAUTEUR}L{LARGEUR - marge} {HAUTEUR}" stroke="{TRAIT_DEJA}" '
           'stroke-width="0.8" fill="none"/>',
           f'<text x="{marge}" y="{HAUTEUR + 24}" font-weight="bold">Cotes de pose, en mm '
           f'<tspan font-weight="normal" fill="{COULEUR_LEGENDE}">(chaque cote part d’un bord ou d’un repère '
           'visible)</tspan></text>']
    etiquettes = []
    y = HAUTEUR + 38.0
    for n, ligne in enumerate(lignes, 1):
        objet, _, reste = ligne.texte.partition(" : ")
        svg += _numero(marge + RAYON, y + LIGNE_LEGENDE / 2, n, "numero")
        for k, morceau in enumerate(_couper(objet, reste, LARGEUR - marge - retrait)):
            debut = f'<tspan font-weight="bold">{objet} :</tspan> ' if k == 0 else ""
            entier = (f"{objet} : " if k == 0 else "") + morceau
            etiquettes.append(Etiquette("ligne", entier, (
                retrait, y + 3, retrait + largeur_texte(entier, CORPS_LEGENDE), y + LIGNE_LEGENDE - 3)))
            svg.append(f'<text x="{retrait}" y="{nombre_svg(y + LIGNE_LEGENDE / 2 + 5)}">{debut}{morceau}</text>')
            y += LIGNE_LEGENDE
    return svg + ["</g>"], etiquettes, math.ceil(y + 10)


def _formes(modele, noms, cadre, retouches):
    """(désignation, forme) des pièces nommées, découpées dans le cadre."""
    sortie = []
    for p in pieces(modele, noms):
        forme = retouches[p.designation](p) if p.designation in retouches else p.forme
        if cadre is not None:
            if not forme.BoundBox.intersect(cadre):
                continue
            if not cadre.isInside(forme.BoundBox):
                forme = forme.common(Part.makeBox(cadre.XLength, cadre.YLength, cadre.ZLength,
                                                  V(cadre.XMin, cadre.YMin, cadre.ZMin)))
                if forme.isNull() or forme.Volume < 1e-3:
                    continue
        sortie.append((p.designation, forme))
    return sortie


def _cadre(modele, vue):
    if not vue.cadre:
        return None
    cadre = FreeCAD.BoundBox()
    for p in pieces(modele, vue.cadre):
        cadre.add(p.forme.BoundBox)
    cadre.enlarge(vue.marge)
    return cadre


def _segments(cadrage, traits):
    return [(cadrage.plan(a), cadrage.plan(b)) for t in traits for a, b in zip(t, t[1:])]


def _legende(feuille, texte, x, y, ancre="middle") -> None:
    largeur = largeur_texte(texte, CORPS_LEGENDE) + 4
    x0 = {"start": x, "middle": x - largeur / 2, "end": x - largeur}[ancre]
    feuille.etiquettes.append(Etiquette("legende", texte, (x0, y - 9, x0 + largeur, y + 9)))
    feuille.svg.append(_texte(x, y, texte, "legende", CORPS_LEGENDE, COULEUR_LEGENDE, False, ancre))


# Où l’on est, sur une vue à plat : les bords que nomment les cotes. {0} et {1}
# sont les deux bouts du bloc le long de x (Guide.bouts).
COTES_DU_PLAN = {
    DESSUS: ("← {0}", "{1} →", "vu de dessus, la façade en bas"),
    DESSOUS: ("← {0}", "{1} →", "vu de dessous, la façade en haut"),
    FACADE: ("← {0}", "{1} →", "vu depuis la façade"),
    ARRIERE: ("← {1}", "{0} →", "vu depuis l’arrière"),
    PIGNON: ("← arrière", "façade →", "vu depuis le {0}"),
    FOND: ("← façade", "arrière →", "vu depuis le {1}"),
}


def _dessin(plan, cadrage) -> list[str]:
    return [
        f'<path class="deja" d="{cadrage.chemin(plan.deja)}" fill="none" stroke="{TRAIT_DEJA}" '
        f'stroke-width="1" stroke-linecap="round" stroke-linejoin="round"/>',
        f'<path class="pose" d="{cadrage.chemin(plan.poses)}" fill="none" stroke="{TRAIT_POSE}" '
        f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>']


def image(modele: Modele, guide: Guide, numero: int) -> Image:
    sous_etape = guide.sous_etapes[numero - 1]
    detail: Detail = sous_etape.detail(modele)
    vue = sous_etape.vue
    lots = guide.lots(modele)
    cadre = _cadre(modele, vue)
    visibles = {p.nom for p in pieces(modele, vue.montrees + vue.contexte + vue.cadre)}

    def dans_la_vue(e) -> bool:
        if cadre is None:
            return e.sur in visibles
        return cadre.isInside(V(*e.point)) if e.forme is None else cadre.intersect(e.forme.BoundBox)

    posees = [e for lot in detail.lots for e in lots.get(lot, ()) if dans_la_vue(e)]
    avant = [e for lot in detail.lots_poses for e in lots.get(lot, ()) if e.forme and dans_la_vue(e)]
    totaux = Counter(e.reference for lot in detail.lots for e in lots.get(lot, ()))

    montrees = _formes(modele, vue.montrees, cadre, detail.retouches)
    contexte = [f for _, f in _formes(modele, vue.contexte, cadre, detail.retouches)]
    contexte += [e.forme for e in avant] + list(detail.decor)
    # Les fixations qui ont une forme se dessinent en orange.
    quincaillerie = [(f"« {e.reference}", e.forme) for e in posees if e.forme is not None]
    quincaillerie += [("« forme", f) for f in detail.formes]
    if not montrees + quincaillerie + contexte:
        raise ValueError(f"{guide.prefixe}, sous-étape {numero} : rien à montrer dans le cadre")

    plan = planifier(montrees + quincaillerie, contexte, vue.direction)
    lignes = cotes_de_pose(detail)
    numeros = {id(x): n for n, l in enumerate(lignes, 1) for x in (*l.cotes, l.trou) if x is not None}
    cadrage = Cadrage.dans(plan.boite(), vue.direction, DESSIN)
    feuille = Feuille((BORD, BORD, LARGEUR - BORD, BAS + 6))
    if detail.loupe is None:
        haut = Cadrage.dans(plan.boite(), vue.direction, DESSIN_HAUT)
        cadrage = max(cadrage, haut, key=lambda c: c.echelle)
        feuille = Feuille((BORD, BORD, LARGEUR - BORD, HAUTEUR - BORD), interdites=[VIGNETTE])
    feuille.dessin += _segments(cadrage, plan.poses + plan.deja)
    svg = _dessin(plan, cadrage)
    bouts = guide.bouts if vue.bouts is None else vue.bouts
    if vue.direction in COTES_DU_PLAN and bouts:
        gauche, droite, bas = (
            bouts if len(bouts) == 3 else (t.format(*bouts) for t in COTES_DU_PLAN[vue.direction]))
        _legende(feuille, gauche, BORD, 18, "start")
        _legende(feuille, droite, LARGEUR - BORD, 18, "end")
        if detail.loupe:
            _legende(feuille, bas, LARGEUR - BORD, BAS - 6, "end")
        else:
            _legende(feuille, bas, BORD, HAUTEUR - 18, "start")

    dans = [c for c in detail.cotes if not c.loupe]
    trous = [t for t in detail.trous if not t.loupe]
    dans += [c for t in detail.trous for c in t.cotes if not c.loupe]

    _tracer_axes(feuille, cadrage, detail.axes)
    gros_plan = None
    if detail.loupe is not None:
        gros_plan = _tracer_loupe(modele, guide, numero, detail, vue, posees, avant, cadrage, feuille,
                                  totaux, numeros)
    _tracer_cotes(feuille, cadrage, dans, numeros)
    _tracer_trous(feuille, cadrage, trous, numeros)
    dans_la_loupe = gros_plan[1] if gros_plan else set()
    _tracer_visserie(feuille, cadrage, [e for e in posees if e.reference not in dans_la_loupe], totaux)
    if gros_plan:
        # Leurs symboles restent sur la vue ; leur étiquette est sur le gros plan.
        feuille.svg += [_symbole(cadrage, e) for e in posees
                        if e.reference in dans_la_loupe and e.forme is None]

    vignette, etiquette_vignette = _vignette(modele, guide, numero, detail)
    etiquettes = feuille.etiquettes + [etiquette_vignette] + (gros_plan[0].etiquettes if gros_plan else [])
    cotes = feuille.cotes + (gros_plan[0].cotes if gros_plan else [])
    tableau, dites, hauteur = _cotes_de_pose(lignes)
    etiquettes += dites
    corps = svg + feuille.svg + (gros_plan[2] if gros_plan else []) + vignette + tableau
    return Image(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {LARGEUR} {hauteur}" '
        f'width="{LARGEUR}" height="{hauteur}" role="img">\n'
        f"<title>{guide.titre} : {sous_etape.titre}, vue cotée tirée du modèle, en mm"
        f'</title>\n{FLECHE}\n<rect width="{LARGEUR}" height="{hauteur}" fill="#ffffff"/>\n'
        + "\n".join(corps) + "\n</svg>\n",
        tuple(etiquettes), tuple(cotes))


def _tracer_loupe(modele, guide, numero, detail, vue, posees, avant, cadrage, feuille, totaux, numeros):
    """Le gros plan : sa feuille, les articles qu’il nomme, son SVG."""
    loupe: Loupe = detail.loupe
    x0, y0, x1, y1 = GROS_PLAN
    direction = loupe.direction or vue.direction
    echelle = (x1 - x0) / loupe.largeur
    demi = math.hypot(loupe.largeur, loupe.largeur) / 2 + 60
    c = V(*loupe.centre)
    boite = FreeCAD.BoundBox(c.x - demi, c.y - demi, c.z - demi, c.x + demi, c.y + demi, c.z + demi)
    montrees = _formes(modele, vue.montrees, boite, detail.retouches)
    contexte = [f for _, f in _formes(modele, vue.contexte, boite, detail.retouches)]
    contexte += [f for f in [e.forme for e in avant] + list(detail.decor) if f.BoundBox.intersect(boite)]
    montrees += [("« forme", f) for f in detail.formes if f.BoundBox.intersect(boite)]
    proches = [e for e in posees if boite.isInside(V(*e.point))]
    montrees += [(f"« {e.reference}", e.forme) for e in proches if e.forme is not None]
    plan = planifier(montrees, contexte, direction, 3 * DIAGONALE)
    u, v = uv(loupe.centre, direction)
    petit = Cadrage(direction, echelle, u, v, (x0 + x1) / 2, (y0 + y1) / 2 + 8)
    sienne = Feuille((x0 + 5, y0 + 5, x1 - 5, y1 - 5))
    sienne.dessin += [s for s in _segments(petit, plan.poses + plan.deja)
                      if _traverse(*s, GROS_PLAN)]
    _legende(sienne, loupe.titre, x0 + 8, y0 + 15, "start")
    _tracer_axes(sienne, petit, detail.axes)

    trous = [t for t in detail.trous if t.loupe]
    cotes = [k for k in detail.cotes if k.loupe] + [k for t in detail.trous for k in t.cotes if k.loupe]
    _tracer_cotes(sienne, petit, cotes, numeros)
    _tracer_trous(sienne, petit, detail.trous, numeros, trous)
    # Les fixations nettement dans le gros plan y sont nommées.
    marge = 14
    vues = [e for e in proches
            if x0 + marge < petit.ecran(_centre(e))[0] < x1 - marge
            and y0 + marge < petit.ecran(_centre(e))[1] < y1 - marge]
    # Un article dont la vue d’ensemble montre davantage y garde son étiquette.
    nommees = {r for r in {e.reference for e in vues}
               if sum(e.reference == r for e in vues) == sum(e.reference == r for e in posees)}
    _tracer_visserie(sienne, petit, [e for e in vues if e.reference in nommees], totaux)
    sienne.svg += [_symbole(petit, e) for e in vues if e.reference not in nommees and e.forme is None]

    # D’où il vient, sur la vue d’ensemble.
    cx, cy = cadrage.ecran(loupe.centre)
    # Rien à relier si la vue ne montre pas l’endroit, ou si le gros plan est la
    # même pièce entière, vue d’un autre côté.
    hors = not (0 < cx < LARGEUR and 0 < cy < BAS) or (
        direction != vue.direction and loupe.largeur / 2 * cadrage.echelle > 90)
    rayon = max(12.0, min(70.0, loupe.largeur / 2 * cadrage.echelle))
    pied = (min(max(cx, x0 + 30), x1 - 30), y0)
    dx, dy = pied[0] - cx, pied[1] - cy
    norme = math.hypot(dx, dy) or 1.0
    depart = (cx + dx / norme * rayon, cy + dy / norme * rayon)
    if not hors:
        feuille.lignes.append((depart, pied))
        tour = [(cx + rayon * math.cos(math.radians(a)), cy + rayon * math.sin(math.radians(a)))
                for a in range(0, 361, 30)]
        feuille.lignes += zip(tour, tour[1:])
        feuille.svg += [
            f'<circle cx="{nombre_svg(cx)}" cy="{nombre_svg(cy)}" r="{nombre_svg(rayon)}" fill="none" '
            f'stroke="{COULEUR_VISSERIE}" stroke-width="1.4"/>',
            _ligne(depart, pied, COULEUR_VISSERIE, 1.2)]
    cle = f"gros-plan-{guide.prefixe}-{numero}"
    svg = [
        f'<clipPath id="{cle}"><rect x="{nombre_svg(x0)}" y="{nombre_svg(y0)}" width="{nombre_svg(x1 - x0)}" '
        f'height="{nombre_svg(y1 - y0)}" rx="8"/></clipPath>',
        f'<g class="gros-plan"><rect x="{nombre_svg(x0)}" y="{nombre_svg(y0)}" width="{nombre_svg(x1 - x0)}" '
        f'height="{nombre_svg(y1 - y0)}" rx="8" fill="#ffffff" stroke="{COULEUR_VISSERIE}" stroke-width="1.6"/>',
        f'<g clip-path="url(#{cle})">', *_dessin(plan, petit), *sienne.svg, "</g></g>"]
    return sienne, nommees, svg


_VIGNETTES: dict[tuple, tuple[list, list]] = {}


def _vignette(modele, guide, numero, detail):
    """« Déjà monté » : le bloc entier à ce moment du montage, en gris, ce que
    travaille la sous-étape, à sa place définitive, en orange."""
    etapes, direction = guide.sous_etapes, detail.vignette
    orange = pieces(modele, etapes[numero - 1].pieces + detail.vignette_montre)
    en_cours = {p.nom for p in orange}
    avant = [p for s in etapes[:numero - 1] if s.pose for p in pieces(modele, s.pieces)]
    gris = pieces(modele, guide.situe) + [p for p in avant if p.nom not in en_cours]
    cle = (id(modele), tuple(p.nom for p in gris), tuple(p.nom for p in orange), direction)
    if cle not in _VIGNETTES:
        _VIGNETTES.clear()  # les sous-étapes qui se suivent partagent souvent la leur
        plan = planifier([("pose", p.forme) for p in orange], [p.forme for p in gris], direction)
        _VIGNETTES[cle] = plan
    plan = _VIGNETTES[cle]
    x0, y0, x1, y1 = VIGNETTE
    cadrage = Cadrage.dans(plan.boite(), direction, (x0 + 8, y0 + 26, x1 - 8, y1 - 8))
    texte = "Déjà monté"
    etiquette = Etiquette("legende", texte, (x0 + 8, y0 + 6, x0 + 12 + largeur_texte(texte, 14), y0 + 24))
    return [
        f'<g class="vignette"><rect x="{nombre_svg(x0)}" y="{nombre_svg(y0)}" width="{nombre_svg(x1 - x0)}" '
        f'height="{nombre_svg(y1 - y0)}" rx="8" fill="#f8f9fa" stroke="{TRAIT_DEJA}" stroke-width="1.2"/>',
        f'<path d="{cadrage.chemin(plan.deja)}" fill="none" stroke="{TRAIT_DEJA}" stroke-width="0.7" '
        f'stroke-linejoin="round"/>',
        f'<path d="{cadrage.chemin(plan.poses)}" fill="none" stroke="{TRAIT_POSE}" stroke-width="1.3" '
        f'stroke-linejoin="round"/>',
        _texte(x0 + 8, y0 + 15, texte, "legende", CORPS_LEGENDE, COULEUR_LEGENDE, False, "start"),
        "</g>"], etiquette
