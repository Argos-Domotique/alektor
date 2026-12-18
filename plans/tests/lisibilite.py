"""Une planche se lit-elle ? Relit son aperçu SVG (mêmes traits et mêmes textes
que le PDF) et rend ce qui s’y chevauche ou sort du cadre."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from alektor.dessin import CADRE, CARTOUCHE, TRAIT_COTE
from alektor.pdf import A3_MM, largeur_texte

SVG = "{http://www.w3.org/2000/svg}"
TICK = 0.3  # l’épaisseur des bouts d’une ligne de cote
JEU = 0.05


def textes_places(svg: str):
    """Chaque texte et sa boîte (x0, y0, x1, y1) sur le papier, y vers le bas."""
    sortie = []
    for e in ET.fromstring(svg).iter(f"{SVG}text"):
        x, y, corps = (float(e.get(k)) for k in ("x", "y", "font-size"))
        long = largeur_texte(e.text, corps, e.get("font-weight") == "bold")
        haut, bas = 0.74 * corps, 0.2 * corps  # au-dessus et au-dessous de la ligne
        if e.get("transform"):
            assert e.get("transform").startswith("rotate(-90 ")
            boite = (x - haut, y - long, x + bas, y)
        else:
            boite = (x, y - haut, x + long, y + bas)
        sortie.append((e.text, boite))
    return sortie


def segments(svg: str):
    """Chaque segment dessiné : (épaisseur, (x0, y0), (x1, y1))."""
    sortie = []
    for e in ET.fromstring(svg).iter(f"{SVG}path"):
        n = [float(v) for v in re.findall(r"-?\d*\.?\d+", e.get("d"))]
        points = list(zip(n[::2], n[1::2]))
        if e.get("d").endswith("Z"):
            points.append(points[0])
        epaisseur = float(e.get("stroke-width", 0))
        sortie += [(epaisseur, a, b) for a, b in zip(points, points[1:])]
    return sortie


def _coupe(a, b, boite) -> bool:
    """Le segment traverse-t-il la boîte ? (découpe de Liang et Barsky)"""
    x0, y0, x1, y1 = boite[0] + JEU, boite[1] + JEU, boite[2] - JEU, boite[3] - JEU
    dx, dy = b[0] - a[0], b[1] - a[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if p == 0:
            if q < 0:
                return False
        elif p < 0:
            t0 = max(t0, q / p)
        else:
            t1 = min(t1, q / p)
    return t0 <= t1


def lignes_de_cote(svg: str):
    """Les segments de cote dont les deux bouts portent un tick, comme
    (horizontale ?, position, début, fin)."""
    tous = segments(svg)
    ticks = {(round((a[0] + b[0]) / 2, 1), round((a[1] + b[1]) / 2, 1))
             for e, a, b in tous if e == TICK and abs(abs(b[0] - a[0]) - 1.8) < 0.05
             and abs(abs(b[1] - a[1]) - 1.8) < 0.05}

    def marque(p):
        return any(abs(p[0] - x) < 0.11 and abs(p[1] - y) < 0.11 for x, y in ticks)

    lignes = set()
    for e, a, b in tous:
        if e == TRAIT_COTE and marque(a) and marque(b):
            h = abs(a[1] - b[1]) < 0.02
            i = 0 if h else 1
            lignes.add((h, a[1 - i], *sorted((a[i], b[i]))))
    return sorted(lignes)


def defauts(svg: str) -> list[str]:
    """Textes qui se touchent, traits qui traversent un texte, lignes de cote
    superposées ou croisées, textes hors du cadre ou sur le cartouche."""
    sortie = []
    places = textes_places(svg)
    hauteur = A3_MM[1]
    cartouche = (CARTOUCHE[0], hauteur - CARTOUCHE[3], CARTOUCHE[2], hauteur - CARTOUCHE[1])
    for i, (t, a) in enumerate(places):
        if not (a[0] >= CADRE[0] and a[2] <= CADRE[2]
                and a[1] >= hauteur - CADRE[3] and a[3] <= hauteur - CADRE[1]):
            sortie.append(f"« {t} » sort du cadre")
        dedans = a[0] >= cartouche[0] and a[1] >= cartouche[1]
        if not dedans and a[2] > cartouche[0] and a[3] > cartouche[1]:
            sortie.append(f"« {t} » mord sur le cartouche")
        for t2, b in places[i + 1:]:
            if (min(a[2], b[2]) - max(a[0], b[0]) > JEU
                    and min(a[3], b[3]) - max(a[1], b[1]) > JEU):
                sortie.append(f"« {t} » touche « {t2} »")
    for epaisseur, a, b in segments(svg):
        for t, boite in places:
            if _coupe(a, b, boite):
                sortie.append(f"un trait de {epaisseur} traverse « {t} » en {boite}")
    cotes = lignes_de_cote(svg)
    for i, (h, p, d, f) in enumerate(cotes):
        for h2, p2, d2, f2 in cotes[i + 1:]:
            if h == h2 and abs(p - p2) < 1 and min(f, f2) - max(d, d2) > 0.1:
                sortie.append(f"deux lignes de cote superposées en {p}")
            if h != h2 and d + 0.1 < p2 < f - 0.1 and d2 + 0.1 < p < f2 - 0.1:
                sortie.append(f"deux lignes de cote se croisent en {p}, {p2}")
    return sortie
