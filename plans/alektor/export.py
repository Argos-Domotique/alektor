"""Les livrables du modèle : vue 3D glTF binaire (.glb) et liste des pièces CSV.

Les deux sorties sont déterministes (coordonnées arrondies au millimètre,
normales au millième, ordre fixe), y compris d’une plateforme à l’autre : la CI régénère et compare octet par octet avec les
livrables commités.
"""

from __future__ import annotations

import csv
import io
import json
import math
import struct
from array import array
from collections import Counter

from alektor import pignon, reservations
from alektor.modele import Modele
from alektor.piece import Piece

# Écart de corde de la triangulation (mm) : assez fin pour des tubes ronds.
TOLERANCE_MAILLAGE = 1.0

# Couleur (RVB linéaire) de chaque groupe dans la vue 3D.
COULEURS = {
    "Châssis": (0.55, 0.58, 0.62),
    "Pieux": (0.30, 0.32, 0.36),
    "Ossature": (0.62, 0.45, 0.25),
    "Plancher": (0.20, 0.22, 0.24),
    "Isolation et doublage": (0.85, 0.87, 0.88),
    "Bardage": (0.40, 0.25, 0.13),
    "Toit": (0.18, 0.20, 0.22),
    "Ouvertures": (0.25, 0.45, 0.35),
    "Aménagement": (0.80, 0.62, 0.35),
    "Charpente du préau": (0.66, 0.50, 0.30),
    "Couverture du préau": (0.92, 0.93, 0.90),
    "Clôture du préau": (0.55, 0.40, 0.22),
    "Grillage et filet": (0.45, 0.48, 0.50),
    "Accès": (0.72, 0.56, 0.36),
    pignon.GROUPE: (0.55, 0.58, 0.62),
}
COULEUR_PAR_DEFAUT = (0.8, 0.8, 0.8)

# Opacité des groupes à travers lesquels on voit (les autres sont opaques).
OPACITES = {
    "Couverture du préau": 0.55,
    "Grillage et filet": 0.35,
}


def _cle_materiau(piece: Piece) -> str:
    """Un matériau par groupe, et un par Réservation : chacune a sa couleur."""
    if piece.groupe == reservations.GROUPE:
        return f"Réservation : {piece.designation}"
    return piece.groupe


def _couleur(cle: str) -> tuple[float, float, float]:
    prefixe = "Réservation : "
    if cle.startswith(prefixe):
        return reservations.COULEURS.get(cle[len(prefixe):], COULEUR_PAR_DEFAUT)
    return COULEURS.get(cle, COULEUR_PAR_DEFAUT)


def _materiau(groupe: str) -> dict:
    opacite = OPACITES.get(groupe, 1.0)
    materiau = {
        "name": groupe,
        "pbrMetallicRoughness": {
            "baseColorFactor": [*_couleur(groupe), opacite],
            "metallicFactor": 0.3,
            "roughnessFactor": 0.7,
        },
    }
    if opacite < 1:
        materiau["alphaMode"] = "BLEND"
        materiau["doubleSided"] = True
    return materiau


def _sommet(v) -> tuple[float, float, float]:
    """FreeCAD (mm, z vers le haut) → glTF (m, y vers le haut)."""
    return (round(v.x / 1000, 3), round(v.z / 1000, 3), round(-v.y / 1000, 3) + 0.0)


def _triangles(forme) -> tuple[array, array]:
    """Positions et normales à plat (un sommet par coin de triangle)."""
    points, faces = forme.tessellate(TOLERANCE_MAILLAGE)
    sommets = [_sommet(p) for p in points]
    positions, normales = array("f"), array("f")
    for a, b, c in faces:
        pa, pb, pc = sommets[a], sommets[b], sommets[c]
        u = [pb[i] - pa[i] for i in range(3)]
        w = [pc[i] - pa[i] for i in range(3)]
        n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
        norme = math.sqrt(sum(x * x for x in n))
        if norme < 1e-12:
            continue  # triangle dégénéré après arrondi
        n = tuple(round(x / norme, 3) + 0.0 for x in n)
        for p in (pa, pb, pc):
            positions.extend(p)
            normales.extend(n)
    return positions, normales


def _extras(piece: Piece, identiques: Counter) -> dict:
    """Ce qu’un logiciel 3D montre de la pièce : de quoi la débiter, et combien
    il y en a d’identiques (même désignation, section et longueur)."""
    return {
        "nom": piece.nom,
        "designation": piece.designation,
        "section": piece.section,
        "materiau": piece.materiau,
        "longueur_mm": piece.longueur_mm,
        "identiques": identiques[_cle_identique(piece)],
    }


def _cle_identique(piece: Piece) -> tuple[str, str, int]:
    return piece.designation, piece.section, piece.longueur_mm


def _chunk(type_: bytes, contenu: bytes, bourrage: bytes) -> bytes:
    contenu += bourrage * (-len(contenu) % 4)
    return struct.pack("<I4s", len(contenu), type_) + contenu


def glb(modele: Modele) -> bytes:
    """Le modèle en glTF 2.0 binaire (.glb) : un nœud par groupe, un nœud
    enfant par pièce, nommés pour être affichés ou masqués, chaque pièce avec
    ses données dans ses extras. Les pièces identiques partagent un même
    maillage, placé par la translation du nœud. Chaque Réservation a son
    matériau, donc sa couleur."""
    identiques = Counter(_cle_identique(p) for p in modele.pieces)
    donnees = bytearray()
    par_contenu: dict[tuple[bytes, int], int] = {}
    vues, accesseurs, maillages, noeuds, racines = [], [], [], [], []
    groupes = modele.groupes()
    cles = list(dict.fromkeys(_cle_materiau(piece) for g in groupes
                              for piece in modele.groupe(g)))
    materiaux = [_materiau(cle) for cle in cles]

    def ajouter(valeurs: array, avec_bornes: bool) -> int:
        vues.append({
            "buffer": 0,
            "byteOffset": len(donnees),
            "byteLength": len(valeurs) * 4,
            "target": 34962,
        })
        donnees.extend(valeurs.tobytes())
        accesseur = {
            "bufferView": len(vues) - 1,
            "componentType": 5126,
            "count": len(valeurs) // 3,
            "type": "VEC3",
        }
        if avec_bornes:
            accesseur["min"] = [min(valeurs[i::3]) for i in range(3)]
            accesseur["max"] = [max(valeurs[i::3]) for i in range(3)]
        accesseurs.append(accesseur)
        return len(accesseurs) - 1

    for groupe in groupes:
        enfants = []
        for piece in modele.groupe(groupe):
            positions, normales = _triangles(piece.locale)
            g = cles.index(_cle_materiau(piece))
            cle = (positions.tobytes(), g)
            if cle not in par_contenu:
                maillages.append({
                    "name": piece.designation,
                    "primitives": [{
                        "attributes": {
                            "POSITION": ajouter(positions, True),
                            "NORMAL": ajouter(normales, False),
                        },
                        "material": g,
                    }],
                })
                par_contenu[cle] = len(maillages) - 1
            noeuds.append({
                "name": piece.nom,
                "mesh": par_contenu[cle],
                "translation": list(_sommet(piece.position)),
                "extras": _extras(piece, identiques),
            })
            enfants.append(len(noeuds) - 1)
        noeuds.append({"name": groupe, "children": enfants})
        racines.append(len(noeuds) - 1)

    document = {
        "asset": {"version": "2.0", "generator": "alektor/plans"},
        "scene": 0,
        "scenes": [{"name": "Alektor", "nodes": racines}],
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


COLONNES = ["groupe", "designation", "section", "materiau", "longueur_mm", "quantite"]


def csv_pieces(modele: Modele) -> str:
    """La liste des pièces brute (débit, sans prix) : une ligne par pièce
    identique, séparateur « ; ». Les Réservations n’y sont pas : on n’achète
    rien pour elles (voir csv_reservations)."""
    comptes = Counter(
        (p.groupe, p.designation, p.section, p.materiau, p.longueur_mm)
        for p in modele.pieces if p.groupe != reservations.GROUPE
    )
    ordre = {groupe: i for i, groupe in enumerate(modele.groupes())}
    sortie = io.StringIO()
    ecrivain = csv.writer(sortie, delimiter=";", lineterminator="\n")
    ecrivain.writerow(COLONNES)
    for cle in sorted(comptes, key=lambda c: (ordre[c[0]], c[1], c[2], -c[4])):
        ecrivain.writerow([*cle, comptes[cle]])
    return sortie.getvalue()


COLONNES_RESERVATIONS = [
    "reservation", "nom", "x_mm", "y_mm", "z_mm",
    "longueur_x_mm", "largeur_y_mm", "hauteur_mm",
]


def csv_reservations(modele: Modele) -> str:
    """Le tableau des cotes des Réservations : pour chacune, le coin bas de sa
    boîte englobante dans le repère de l’Abri (x le long de la façade depuis le
    Pignon technique, y de la façade vers l’arrière, z depuis le terrain) et ses
    dimensions, au millimètre."""
    sortie = io.StringIO()
    ecrivain = csv.writer(sortie, delimiter=";", lineterminator="\n")
    ecrivain.writerow(COLONNES_RESERVATIONS)
    for piece in modele.groupe(reservations.GROUPE):
        b = piece.forme.BoundBox
        ecrivain.writerow([
            piece.designation, piece.nom,
            *(round(v) + 0 for v in (b.XMin, b.YMin, b.ZMin, b.XLength, b.YLength, b.ZLength)),
        ])
    return sortie.getvalue()
