"""Compare deux dessins (SVG ou PDF d’alektor.pdf) par ce qu’ils montrent.

OCC ne découpe pas les lignes vues de la même façon sous macOS (où l’on génère)
et sous Linux (la CI) : un même trait y arrive en un ou deux morceaux, dans un
autre ordre, ou un arrondi plus loin. On compare donc :

- les traits par leur tracé : pour un même style (couleur, épaisseur,
  tirets…), chaque point dessiné d’un côté l’est aussi de l’autre, à
  `tolerance` près ;
- tout le reste (textes, cotes, numéros, cercles, rectangles) élément par
  élément : même contenu, même style, et une position à `tolerance` près.

L’ordre des éléments est ignoré. Pur Python, sans FreeCAD.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from collections import defaultdict

NOMBRE = re.compile(r"-?\d*\.?\d+")
# Le pas (dans l’unité du dessin) des points contrôlés le long d’un trait.
PAS = 0.25


class Dessin:
    """Les segments par style, et les autres éléments par contenu et style."""

    def __init__(self) -> None:
        self.traits: dict = defaultdict(set)
        self.autres: dict = defaultdict(list)

    def tracer(self, style, points, ferme: bool = False) -> None:
        if ferme:
            points = points + points[:1]
        self.traits[style].update(zip(points, points[1:]))


# --- Lire un SVG ---------------------------------------------------------------


def _chemins_svg(d: str):
    """Les lignes brisées d’un tracé en M, L et Z ; None s’il contient autre chose."""
    if set(re.findall(r"[A-Za-z]", d)) - set("MLZ"):
        return None
    chemins = []
    for morceau in re.findall(r"M[^M]*", d):
        n = [float(x) for x in NOMBRE.findall(morceau)]
        chemins.append((list(zip(n[::2], n[1::2])), "Z" in morceau))
    return chemins


# Les attributs qui placent un élément ; les autres sont son style.
_POSITION = {"x", "y", "cx", "cy", "x1", "y1", "x2", "y2", "width", "height", "r", "points",
             "transform", "d"}


def _contenu(e, positions: list[float]):
    """Le contenu et le style d’un élément et de ses enfants, sans ses positions,
    ajoutées à `positions`."""
    style = []
    for cle, valeur in sorted(e.attrib.items()):
        if cle in _POSITION:
            positions += [float(x) for x in NOMBRE.findall(valeur)]
            valeur = NOMBRE.sub("#", valeur)
        style.append((cle, valeur))
    return (e.tag, tuple(style), e.text, e.tail and e.tail.strip(),
            tuple(_contenu(enfant, positions) for enfant in e))


def lire_svg(texte: str) -> Dessin:
    dessin = Dessin()

    def visiter(e, parents) -> None:
        nom = e.tag.rsplit("}", 1)[-1]
        if nom in ("svg", "g", "defs", "marker", "clipPath"):
            ici = parents + ((nom, tuple(sorted(e.attrib.items()))),)
            dessin.autres[ici].append(())
            for enfant in e:
                visiter(enfant, ici)
            return
        chemins = _chemins_svg(e.get("d", "")) if nom == "path" else None
        if chemins is not None:
            style = parents + tuple(sorted((k, v) for k, v in e.attrib.items() if k != "d"))
            for points, ferme in chemins:
                dessin.tracer(style, points, ferme)
            return
        positions: list[float] = []
        contenu = _contenu(e, positions)
        dessin.autres[parents, contenu].append(tuple(positions))

    visiter(ET.fromstring(texte), ())
    return dessin


# --- Lire une page PDF -----------------------------------------------------------

_JETONS = re.compile(rb"\((?:\\.|[^\\)])*\)|\[[^\]]*\]|[^\s\[\]()]+")
_ETAT = {"w", "G", "RG", "g", "rg", "d", "J", "j", "Tr", "Tf"}
_PEINDRE = {"S", "s", "f", "B", "n"}


def lire_page(contenu: bytes) -> Dessin:
    """Une page écrite par alektor.pdf : les opérateurs qu’il emploie, et
    ceux-là seulement."""
    dessin = Dessin()
    etat: dict[str, tuple] = {}
    pile: list[dict] = []
    operandes: list[str] = []
    chemins: list[tuple[list, bool]] = []
    courbes: list = []  # ce qui n’est pas une ligne brisée : (opérateur, nombres)
    place: tuple[float, ...] = ()
    rogne = False
    for jeton in _JETONS.findall(contenu):
        mot = jeton.decode("cp1252")
        if not re.fullmatch(r"[A-Za-z]+", mot):
            operandes.append(mot)
            continue
        if mot in _ETAT:
            etat[mot] = tuple(operandes)
            # Une seule couleur à la fois, qu’elle soit dite en gris ou en RVB.
            etat.pop({"G": "RG", "RG": "G", "g": "rg", "rg": "g"}.get(mot), None)
        elif mot == "q":
            pile.append(dict(etat))
        elif mot == "Q":
            etat = pile.pop()
        elif mot == "cm":
            etat["cm"] = etat.get("cm", ()) + tuple(operandes)
        elif mot in ("m", "l", "c", "re"):
            nombres = tuple(float(x) for x in operandes)
            if mot == "m":
                chemins.append(([nombres], False))
            elif mot == "l":
                chemins[-1][0].append(nombres)
            else:
                courbes.append((mot, nombres))
        elif mot == "h":
            if chemins:
                chemins[-1] = (chemins[-1][0], True)
        elif mot == "W":
            rogne = True
        elif mot in _PEINDRE:
            style = (mot, rogne, tuple(sorted(etat.items())))
            if courbes:
                # Un cercle, un rectangle : d’un bloc, avec ses droites.
                dessin.autres[style, tuple(m for m, _ in courbes),
                              tuple((len(p), f) for p, f in chemins)].append(
                    tuple(x for _, n in courbes for x in n)
                    + tuple(x for p, _ in chemins for q in p for x in q))
            else:
                for points, ferme in chemins:
                    dessin.tracer(style, points, ferme or mot == "s")
            chemins, courbes, rogne = [], [], False
        elif mot == "Tm":
            place = tuple(float(x) for x in operandes)
        elif mot == "Tj":
            dessin.autres["texte", operandes[-1], tuple(sorted(etat.items()))].append(place)
        elif mot not in ("BT", "ET"):
            raise ValueError(f"opérateur PDF inconnu : {mot}")
        operandes = []
    return dessin


_FLUX = re.compile(rb"<< /Length \d+ >>\nstream\n(.*?)endstream", re.S)


def lire_pdf(octets: bytes) -> tuple[bytes, list[bytes]]:
    """Le document sans ses pages ni leurs longueurs, et le contenu des pages."""
    corps = octets.split(b"\nxref\n")[0]
    return _FLUX.sub(b"", corps), _FLUX.findall(corps)


# --- Comparer ----------------------------------------------------------------------


def _distance(p, segment) -> float:
    (a, b), (c, d) = segment
    u, v = c - a, d - b
    carre = u * u + v * v
    t = max(0.0, min(1.0, ((p[0] - a) * u + (p[1] - b) * v) / carre)) if carre else 0.0
    return math.hypot(p[0] - a - t * u, p[1] - b - t * v)


def _hors(segments, modele, tolerance: float):
    """Le premier point des segments à plus de `tolerance` du modèle, ou None."""
    maille = 8 * tolerance
    cases = defaultdict(list)
    for s in modele:
        (a, b), (c, d) = s
        for i in range(int((min(a, c) - tolerance) // maille), int((max(a, c) + tolerance) // maille) + 1):
            for j in range(int((min(b, d) - tolerance) // maille),
                           int((max(b, d) + tolerance) // maille) + 1):
                cases[i, j].append(s)
    for (a, b), (c, d) in sorted(segments):
        n = max(1, math.ceil(math.dist((a, b), (c, d)) / PAS))
        for k in range(n + 1):
            p = a + (c - a) * k / n, b + (d - b) * k / n
            if all(_distance(p, s) > tolerance for s in cases[int(p[0] // maille), int(p[1] // maille)]):
                return p
    return None


def _apparies(a: list, b: list, tolerance: float) -> bool:
    """Chaque position de `a` a la sienne dans `b`, à `tolerance` près."""
    if len(a) != len(b):
        return False
    restes = list(b)
    for p in a:
        proches = [q for q in restes if len(p) == len(q)
                   and all(abs(x - y) <= tolerance for x, y in zip(p, q))]
        if not proches:
            return False
        restes.remove(min(proches, key=lambda q: sum(abs(x - y) for x, y in zip(p, q))))
    return True


def comparer(a: Dessin, b: Dessin, tolerance: float) -> list[str]:
    """Les écarts visibles entre deux dessins ; vide s’ils montrent la même chose."""
    ecarts = []
    if any(not _apparies(a.autres.get(c, []), b.autres.get(c, []), tolerance)
           for c in set(a.autres) | set(b.autres)):
        ecarts.append("textes, cotes ou formes différents")
    for cote, x, y in (("commité", a, b), ("régénéré", b, a)):
        for style, segments in x.traits.items():
            p = _hors(segments - y.traits.get(style, set()), y.traits.get(style, ()), tolerance)
            if p is not None:
                ecarts.append(f"trait du seul dessin {cote}, vers ({p[0]:.0f}, {p[1]:.0f})")
                break
    return ecarts


def comparer_svg(a: str, b: str, tolerance: float) -> list[str]:
    return comparer(lire_svg(a), lire_svg(b), tolerance)


def comparer_pdf(a: bytes, b: bytes, tolerance: float) -> list[str]:
    (reste_a, pages_a), (reste_b, pages_b) = lire_pdf(a), lire_pdf(b)
    if reste_a != reste_b or len(pages_a) != len(pages_b):
        return ["nombre ou format des pages différent"]
    return [f"page {i} : {e}" for i, (x, y) in enumerate(zip(pages_a, pages_b), 1) if x != y
            for e in comparer(lire_page(x), lire_page(y), tolerance)]
