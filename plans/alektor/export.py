"""Les livrables du modèle : vue 3D glTF binaire (.glb), un matériau 3D par
matériau réel, et liste des pièces CSV.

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
import zlib
from array import array
from collections import Counter
from dataclasses import dataclass

import Part

from alektor import fixations, nettoyage, portes, reservations
from alektor.chassis import ACIER
from alektor.etapes import etape, par_etape
from alektor.modele import Modele
from alektor.piece import Fixation, Piece, depuis_forme
from alektor.scenario import scenario
from alektor.situations import situations
from alektor.vie_poulailler import vie_poulailler

# Écart de corde de la triangulation (mm) : assez fin pour des tubes ronds.
TOLERANCE_MAILLAGE = 1.0


@dataclass(frozen=True)
class Maille:
    """Une maille de grillage ou de filet, dessinée par une texture qui se
    répète une fois par maille réelle : des fils opaques, des trous transparents."""
    nom: str
    pas_u_mm: float  # pas horizontal (ou le long de x sur une face à plat)
    pas_v_mm: float
    fil_mm: float


MAILLE_50_25 = Maille("Maille 50×25 mm", 50, 25, 2.5)
MAILLE_25 = Maille("Maille 25 mm", 25, 25, 1.2)
MAILLE_13 = Maille("Maille 13 mm", 13, 13, 1.0)
MAILLES = (MAILLE_50_25, MAILLE_25, MAILLE_13)
COTE_TEXTURE = 64  # pixels, une maille par texture


@dataclass(frozen=True)
class Rendu:
    """L’aspect d’un matériau réel dans la vue 3D : couleur (RVB linéaire),
    brillance, et pour ce qu’on voit à travers, opacité ou maille."""
    couleur: tuple[float, float, float]
    metal: float
    rugosite: float
    opacite: float = 1.0
    maille: Maille | None = None


# Un rendu par matériau de la liste des pièces, sans couleur par défaut : un
# nouveau matériau doit être ajouté ici (l’export le refuse sinon).
MATERIAUX = {
    ACIER: Rendu((0.56, 0.58, 0.60), 0.8, 0.45),
    "Acier galvanisé, quincaillerie": Rendu((0.78, 0.80, 0.82), 0.9, 0.30),
    "Aluminium, profil de jonction à capot et joints": Rendu((0.80, 0.81, 0.83), 0.9, 0.30),
    "Nid pondoir à œufs roulants, tôle galvanisée et tapis de ponte": Rendu((0.66, 0.68, 0.70), 0.7, 0.40),
    "Panneau sandwich bac acier / mousse PIR": Rendu((0.10, 0.11, 0.12), 0.5, 0.45),
    "Résineux traité autoclave classe 3": Rendu((0.52, 0.48, 0.28), 0.0, 0.80),
    "Résineux traité autoclave classe 3, crochets d’accrochage au palier (démontable)":
        Rendu((0.49, 0.45, 0.26), 0.0, 0.80),
    "Résineux traité autoclave classe 4": Rendu((0.34, 0.38, 0.22), 0.0, 0.85),
    "Douglas ou mélèze, sans traitement": Rendu((0.55, 0.30, 0.16), 0.0, 0.85),
    "Sapin raboté": Rendu((0.85, 0.72, 0.50), 0.0, 0.70),
    "Cadre bois, châssis polycarbonate amovible pour l’hiver": Rendu((0.45, 0.36, 0.20), 0.0, 0.75),
    "Porte pleine bois isolée, serrure": Rendu((0.35, 0.22, 0.12), 0.0, 0.60),
    "Contreplaqué extérieur CTBX 22 mm": Rendu((0.58, 0.36, 0.20), 0.0, 0.70),
    "Contreplaqué extérieur 15 mm, charnière et crémaillère": Rendu((0.70, 0.52, 0.30), 0.0, 0.70),
    "PVC alvéolaire lisse, lavable": Rendu((0.92, 0.92, 0.90), 0.0, 0.30),
    "PVC, joint mastic sanitaire": Rendu((0.97, 0.97, 0.97), 0.0, 0.30),
    "Polystyrène extrudé XPS": Rendu((0.55, 0.75, 0.90), 0.0, 0.90),
    "Caillebotis plastique amovible pour volailles": Rendu((0.12, 0.13, 0.14), 0.0, 0.60),
    "Polycarbonate alvéolaire opale 16 mm, face anti-UV": Rendu((0.93, 0.93, 0.88), 0.0, 0.20,
                                                               opacite=0.55),
    "Grillage soudé galvanisé, maille 50×25, fil 2,5 mm": Rendu((0.58, 0.60, 0.62), 0.7, 0.50,
                                                              maille=MAILLE_50_25),
    "Cadre bois et grillage soudé, gonds et loquet": Rendu((0.50, 0.47, 0.38), 0.3, 0.60,
                                                         maille=MAILLE_50_25),
    "Filet anti-oiseaux polyéthylène, maille 25 mm": Rendu((0.02, 0.02, 0.02), 0.0, 0.90,
                                                         maille=MAILLE_25),
    "Grillage soudé galvanisé, maille 13 mm": Rendu((0.62, 0.64, 0.66), 0.7, 0.50,
                                                  maille=MAILLE_13),
    "Grillage soudé galvanisé maille 13 mm, agrafé sur cadre 27×40": Rendu((0.60, 0.62, 0.63), 0.7, 0.50,
                                                                         maille=MAILLE_13),
    # Le Nettoyage (nettoyage.py).
    "Contreplaqué extérieur CTBX 15 mm": Rendu((0.62, 0.42, 0.24), 0.0, 0.70),
    "Membrane EPDM 1,14 mm": Rendu((0.05, 0.05, 0.05), 0.0, 0.85),
    "PVC gris d’évacuation": Rendu((0.55, 0.57, 0.58), 0.0, 0.40),
    "Polypropylène blanc 1 mm, boucle soudée en usine": Rendu((0.90, 0.90, 0.87), 0.0, 0.35),
    "Polymère sans graissage (palier igus)": Rendu((0.85, 0.65, 0.10), 0.0, 0.50),
    "Équerre galvanisée, tige filetée inox": Rendu((0.75, 0.76, 0.77), 0.9, 0.25),
    "Lame polyuréthane sur cornière inox": Rendu((0.80, 0.45, 0.10), 0.3, 0.55),
    "Motoréducteur à vis sans fin, carter aluminium": Rendu((0.30, 0.32, 0.35), 0.8, 0.40),
    "Capteur cylindrique fileté M12": Rendu((0.15, 0.30, 0.60), 0.0, 0.40),
    # Le Nettoyage sur la console.
    "Polypropylène gris, bac norme Europe": Rendu((0.42, 0.44, 0.46), 0.0, 0.55),
    "Tôle d’acier galvanisé 1,5 mm": Rendu((0.68, 0.70, 0.71), 0.8, 0.40),
    "Inox perforé 1 mm, trous Ø1 mm": Rendu((0.80, 0.81, 0.82), 0.9, 0.35),
    "Nylon filtrant 200 µm": Rendu((0.95, 0.95, 0.92), 0.0, 0.90),
    "PEHD noir soudé": Rendu((0.08, 0.08, 0.09), 0.0, 0.60),
    "Laiton": Rendu((0.78, 0.60, 0.25), 1.0, 0.35),
    "Polyéthylène noir PE 25": Rendu((0.06, 0.06, 0.06), 0.0, 0.50),
    "Manomètre : boîtier inox, cadran Ø63": Rendu((0.85, 0.86, 0.87), 0.9, 0.20),
    "Vanne motorisée : corps laiton, servomoteur 24 V": Rendu((0.20, 0.22, 0.25), 0.2, 0.50),
    "Drain agricole PVC annelé perforé": Rendu((0.90, 0.72, 0.10), 0.0, 0.60),
    "Aluminium, cornière de glissière": Rendu((0.82, 0.83, 0.85), 0.9, 0.30),
    # Le Lavage : la nourrice dans son coffret, les lignes et les buses.
    "PVC expansé blanc 10 mm, plaques collées": Rendu((0.80, 0.81, 0.79), 0.0, 0.50),
    "Buse Rain Bird : plastique, vis de réglage inox": Rendu((0.20, 0.55, 0.85), 0.0, 0.45),
    "Plastique noir, adaptateur Rain Bird": Rendu((0.10, 0.10, 0.11), 0.0, 0.50),
    "Polypropylène noir, raccord à compression": Rendu((0.14, 0.14, 0.16), 0.0, 0.55),
    # Les portes Thyra (portes.py).
    "Aluminium 6060, profilé": Rendu((0.74, 0.76, 0.79), 0.9, 0.35),
    "Aluminium 5754, tôle": Rendu((0.70, 0.73, 0.77), 0.9, 0.45),
    "PEHD": Rendu((0.94, 0.94, 0.92), 0.0, 0.50),
    "Polyacétal (POM)": Rendu((0.88, 0.88, 0.84), 0.0, 0.35),
    "EPDM": Rendu((0.05, 0.05, 0.06), 0.0, 0.90),
    "Technopolymère gris (boîte Gewiss)": Rendu((0.50, 0.52, 0.53), 0.0, 0.50),
    "Polyamide (presse-étoupe)": Rendu((0.25, 0.26, 0.27), 0.0, 0.60),
    "Acier inoxydable": Rendu((0.66, 0.68, 0.71), 1.0, 0.25),
    "Acier": Rendu((0.40, 0.41, 0.43), 0.9, 0.45),
    "PBT chargé de verre, noir": Rendu((0.07, 0.07, 0.08), 0.0, 0.55),
    # La quincaillerie du Lavage, dessinée dans la vue 3D seulement.
    "Inox 304": Rendu((0.50, 0.52, 0.55), 1.0, 0.25),
    "Mousse EPDM noire": Rendu((0.04, 0.04, 0.04), 0.0, 0.95),
    "Polyamide noir": Rendu((0.03, 0.03, 0.03), 0.0, 0.60),
}
COULEUR_RESERVATION_PAR_DEFAUT = (0.8, 0.8, 0.8)
PREFIXE_RESERVATION = "Réservation : "


def _cle_materiau(piece: Piece) -> str:
    """Un matériau 3D par matériau réel, et un par Réservation : chacune a sa
    couleur vive."""
    if piece.groupe == reservations.GROUPE:
        return PREFIXE_RESERVATION + piece.designation
    if piece.materiau not in MATERIAUX:
        raise KeyError(f"matériau sans rendu dans la vue 3D : {piece.materiau!r} "
                       f"({piece.nom}) ; l’ajouter à export.MATERIAUX")
    return piece.materiau


def _rendu(cle: str) -> Rendu:
    if cle.startswith(PREFIXE_RESERVATION):
        designation = cle[len(PREFIXE_RESERVATION):]
        return Rendu(reservations.COULEURS.get(designation, COULEUR_RESERVATION_PAR_DEFAUT),
                     0.3, 0.7)
    return MATERIAUX[cle]


def _materiau(cle: str, textures: list[Maille]) -> dict:
    rendu = _rendu(cle)
    pbr = {
        "baseColorFactor": [*rendu.couleur, rendu.opacite],
        "metallicFactor": rendu.metal,
        "roughnessFactor": rendu.rugosite,
    }
    materiau = {"name": cle, "pbrMetallicRoughness": pbr}
    if rendu.maille is not None:
        pbr["baseColorTexture"] = {"index": textures.index(rendu.maille)}
    if rendu.opacite < 1 or rendu.maille is not None:
        materiau["alphaMode"] = "BLEND"
        materiau["doubleSided"] = True
    return materiau


def _png_maille(maille: Maille) -> bytes:
    """La texture d’une maille : PNG gris + alpha, blanc (teinté par la couleur
    du matériau), un fil opaque sur deux bords, transparent ailleurs. Écrit à
    la main, en blocs deflate non compressés : les octets ne dépendent pas de
    la version de zlib, le .glb reste identique d’une plateforme à l’autre."""
    n = COTE_TEXTURE
    fil_u = max(1, round(n * maille.fil_mm / maille.pas_u_mm))
    fil_v = max(1, round(n * maille.fil_mm / maille.pas_v_mm))
    brut = bytearray()
    for y in range(n):
        brut.append(0)  # pas de filtre
        for x in range(n):
            brut += b"\xff\xff" if x < fil_u or y < fil_v else b"\xff\x00"
    flux = bytearray(b"\x78\x01")
    for debut in range(0, len(brut), 0xFFFF):
        bloc = bytes(brut[debut:debut + 0xFFFF])
        final = debut + 0xFFFF >= len(brut)
        flux += struct.pack("<BHH", final, len(bloc), 0xFFFF ^ len(bloc)) + bloc
    flux += struct.pack(">I", zlib.adler32(bytes(brut)))

    def chunk(type_: bytes, contenu: bytes) -> bytes:
        return (struct.pack(">I", len(contenu)) + type_ + contenu
                + struct.pack(">I", zlib.crc32(type_ + contenu)))

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 4, 0, 0, 0))
            + chunk(b"IDAT", bytes(flux)) + chunk(b"IEND", b""))


def _coordonnees_maille(positions: array, normales: array, maille: Maille) -> array:
    """Coordonnées de texture (une unité par maille) projetées sur le plan de
    chaque face : à plat, u le long de x et v le long de z ; debout, u à
    l’horizontale et v vers le haut."""
    pas_u, pas_v = maille.pas_u_mm / 1000, maille.pas_v_mm / 1000
    uv = array("f")
    for i in range(0, len(positions), 3):
        x, y, z = positions[i:i + 3]
        nx, ny, nz = (abs(v) for v in normales[i:i + 3])
        if ny >= nx and ny >= nz:
            u, v = x, z
        elif nx >= nz:
            u, v = z, y
        else:
            u, v = x, y
        uv.extend((round(u / pas_u, 4) + 0.0, round(v / pas_v, 4) + 0.0))
    return uv


def _sommet(v, decimales: int = 3) -> tuple[float, float, float]:
    """FreeCAD (mm, z vers le haut) → glTF (m, y vers le haut), arrondi au
    millimètre par défaut."""
    return (round(v.x / 1000, decimales), round(v.z / 1000, decimales),
            round(-v.y / 1000, decimales) + 0.0)


def _triangles(forme, tolerance: float = TOLERANCE_MAILLAGE,
               decimales: int = 3, angle: float | None = None) -> tuple[array, array]:
    """Positions et normales à plat (un sommet par coin de triangle). Avec un
    `angle` (degrés), la déflexion angulaire borne aussi le nombre de facettes
    d’un petit cylindre (catalogue de visserie)."""
    if angle is None:
        points, faces = forme.tessellate(tolerance)
    else:
        import MeshPart

        points, faces = MeshPart.meshFromShape(
            Shape=forme, LinearDeflection=tolerance,
            AngularDeflection=math.radians(angle), Relative=False).Topology
    sommets = [_sommet(p, decimales) for p in points]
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
    il y en a d’identiques (même désignation, section et longueur), et le
    numéro de son étape de montage (aucun pour une Réservation) ; une pièce de
    Thyra y a le nom de sa porte, qu’on achète entière, et le lien vers elle."""
    extras = {
        "nom": piece.nom,
        "designation": piece.designation,
        "section": piece.section,
        "materiau": piece.materiau,
        "longueur_mm": piece.longueur_mm,
        "identiques": identiques[_cle_identique(piece)],
    }
    e = etape(piece)
    if e is not None:
        extras["etape"] = e.numero
    if piece.kit:
        extras["lien"] = portes.PAGE_THYRA
        extras["kit"] = piece.kit
    if piece.fixation is not None:
        extras["reference"] = piece.fixation.reference
        extras["sous_ensemble"] = piece.fixation.sous_ensemble
        extras["fixe"] = list(piece.fixation.fixe)
    return extras


def _cle_identique(piece: Piece) -> tuple[str, str, int]:
    return piece.designation, piece.section, piece.longueur_mm


def _chunk(type_: bytes, contenu: bytes, bourrage: bytes) -> bytes:
    contenu += bourrage * (-len(contenu) % 4)
    return struct.pack("<I4s", len(contenu), type_) + contenu


# Les groupes que la vue 3D montre aussi élément par élément (ticket #41) :
# chaque élément et ses désignations, dans l’ordre de leurs cases.
_ELEMENTS = {nettoyage.GROUPE_LAVAGE: nettoyage.ELEMENTS_LAVAGE}

# La quincaillerie du Lavage que la vue 3D dessine en plus des pièces : sans elle,
# le coffret fermé n’est qu’un cube. Par lot et référence : élément, désignation,
# section, matériau. Le reste (tés, servomoteurs) est déjà dans la forme des pièces.
_QUINCAILLERIE_LAVAGE = {
    ("charnières", "CHARNIERE-INOX-40"):
        ("Coffret de la nourrice", "Charnière du coffret", "40×40 mm", "Inox 304"),
    ("grenouillères", "GRENOUILLERE-INOX-90"):
        ("Coffret de la nourrice", "Grenouillère du coffret", "90 mm", "Inox 304"),
    ("joint", "JOINT-EPDM-15x5"):
        ("Coffret de la nourrice", "Joint de la porte du coffret", "15×5 mm", "Mousse EPDM noire"),
    ("presse-étoupes", "PRESSE-ETOUPE-M40"):
        ("Coffret de la nourrice", "Presse-étoupe du coffret", "M40", "Polyamide noir"),
    ("équerres du coffret", "EQUERRE-40x60x60"):
        ("Coffret de la nourrice", "Équerre du coffret", "40×60×60 mm", "Acier galvanisé, quincaillerie"),
    ("colliers de la nourrice", "COLLIER-ISO-33"):
        ("Nourrice", "Collier de la nourrice", "32 à 36 mm", "Acier galvanisé, quincaillerie"),
    ("raccord du réducteur", "RACCORD-PE-25-M34"):
        ("Nourrice", "Raccord du réducteur", "PE 25 × ¾″", "Polypropylène noir, raccord à compression"),
    ("bouchon de l’arrivée", "BOUCHON-PE-25"):
        ("Nourrice", "Bouchon de l’arrivée", "PE 25", "Polypropylène noir, raccord à compression"),
}


def quincaillerie_lavage(modele: Modele) -> list[tuple[str, Piece]]:
    """La quincaillerie dessinée en plus, avec l’élément qui la porte. Elle n’est
    pas une pièce du modèle : la liste chiffrée la compte déjà, par ses emplacements."""
    dessinee, rangs = [], Counter()
    lots = fixations.lavage(modele)
    for (lot, reference), (element, designation, section, materiau) in _QUINCAILLERIE_LAVAGE.items():
        for e in lots[lot]:
            if e.reference != reference or e.forme is None:
                continue
            rangs[designation] += 1
            dessinee.append((element, depuis_forme(
                f"{designation} {rangs[designation]}", nettoyage.GROUPE_LAVAGE, designation, materiau, section,
                0, e.forme, Fixation(reference, nettoyage.GROUPE_LAVAGE, (e.sur,)))))
    return dessinee


def _sans_son_joint(piece: Piece, dessinee) -> Part.Shape:
    """Le coffret de la nourrice, dessiné d’un bloc, sans la bande de son joint :
    deux faces confondues se disputeraient les pixels de la vue 3D."""
    joints = [q.forme for _, q in dessinee
              if q.designation == "Joint de la porte du coffret" and piece.nom in q.fixation.fixe]
    if not joints:
        return piece.locale
    forme = piece.forme.cut(joints)
    forme.translate(-piece.position)
    return forme


def glb(modele: Modele) -> bytes:
    """Le modèle en glTF 2.0 binaire (.glb) : un nœud par groupe, un nœud
    enfant par pièce (ou, pour un groupe en éléments, par élément, ses pièces
    dessous), nommés pour être affichés ou masqués, chaque pièce avec
    ses données dans ses extras, la scène les étapes de montage, le
    scénario du nettoyage, les Situations des portes et le scénario du
    poulailler dans les siennes. Les pièces identiques partagent un même
    maillage, placé par la translation du nœud. Un matériau 3D par matériau
    réel (et par Réservation) ; grillage, filet et grilles portent une texture
    de maille embarquée. Le Lavage y a sa quincaillerie en plus de ses pièces."""
    groupes = modele.groupes()
    en_plus = {g: quincaillerie_lavage(modele) for g in groupes if g == nettoyage.GROUPE_LAVAGE}
    identiques = Counter(_cle_identique(p) for p in modele.pieces)
    identiques.update(_cle_identique(p) for ps in en_plus.values() for _, p in ps)
    donnees = bytearray()
    par_contenu: dict[tuple[bytes, int], int] = {}
    vues, accesseurs, maillages, noeuds, racines = [], [], [], [], []
    cles = list(dict.fromkeys(_cle_materiau(piece) for g in groupes
                              for piece in [*modele.groupe(g), *(p for _, p in en_plus.get(g, ()))]))
    mailles = [m for m in MAILLES if any(_rendu(c).maille == m for c in cles)]
    materiaux = [_materiau(cle, mailles) for cle in cles]

    def vue(octets: bytes, cible: int | None) -> int:
        donnees.extend(b"\x00" * (-len(donnees) % 4))
        vues.append({"buffer": 0, "byteOffset": len(donnees), "byteLength": len(octets)})
        if cible is not None:
            vues[-1]["target"] = cible
        donnees.extend(octets)
        return len(vues) - 1

    def ajouter(valeurs: array, composantes: int, avec_bornes: bool) -> int:
        accesseur = {
            "bufferView": vue(valeurs.tobytes(), 34962),
            "componentType": 5126,
            "count": len(valeurs) // composantes,
            "type": f"VEC{composantes}",
        }
        if avec_bornes:
            accesseur["min"] = [min(valeurs[i::composantes]) for i in range(composantes)]
            accesseur["max"] = [max(valeurs[i::composantes]) for i in range(composantes)]
        accesseurs.append(accesseur)
        return len(accesseurs) - 1

    for groupe in groupes:
        enfants = []
        par_element: dict[str, list[int]] = {}
        portees = {p.nom: element for element, p in en_plus.get(groupe, ())}
        for piece in [*modele.groupe(groupe), *(p for _, p in en_plus.get(groupe, ()))]:
            positions, normales = _triangles(_sans_son_joint(piece, en_plus.get(groupe, ())))
            g = cles.index(_cle_materiau(piece))
            cle = (positions.tobytes(), g)
            if cle not in par_contenu:
                attributs = {
                    "POSITION": ajouter(positions, 3, True),
                    "NORMAL": ajouter(normales, 3, False),
                }
                maille = _rendu(cles[g]).maille
                if maille is not None:
                    attributs["TEXCOORD_0"] = ajouter(
                        _coordonnees_maille(positions, normales, maille), 2, False)
                maillages.append({
                    "name": piece.designation,
                    "primitives": [{"attributes": attributs, "material": g}],
                })
                par_contenu[cle] = len(maillages) - 1
            noeuds.append({
                "name": piece.nom,
                "mesh": par_contenu[cle],
                "translation": list(_sommet(piece.position)),
                "extras": _extras(piece, identiques),
            })
            if groupe in _ELEMENTS:
                element = portees.get(piece.nom)
                if element is None:
                    (element,) = [e for e, ds in _ELEMENTS[groupe].items()
                                  if piece.designation in ds]
                par_element.setdefault(element, []).append(len(noeuds) - 1)
            else:
                enfants.append(len(noeuds) - 1)
        # Un groupe en éléments : un nœud par élément, ses pièces dessous.
        for element in _ELEMENTS.get(groupe, {}):
            noeuds.append({"name": element, "children": par_element[element]})
            enfants.append(len(noeuds) - 1)
        noeuds.append({"name": groupe, "children": enfants})
        racines.append(len(noeuds) - 1)

    images = [{"name": m.nom, "mimeType": "image/png",
               "bufferView": vue(_png_maille(m), None)} for m in mailles]

    document = {
        "asset": {"version": "2.0", "generator": "alektor/plans"},
        "scene": 0,
        "scenes": [{"name": "Alektor", "nodes": racines,
                    "extras": {"etapes": par_etape(modele),
                               "nettoyage": scenario(modele),
                               "portes": situations(modele),
                               "poulailler": vie_poulailler()}}],
        "nodes": noeuds,
        "meshes": maillages,
        "materials": materiaux,
        "accessors": accesseurs,
        "bufferViews": vues,
        "buffers": [{"byteLength": len(donnees)}],
    }
    if mailles:
        # Répété dans les deux sens, lissé, avec mipmaps : de loin, la maille
        # devient un voile léger.
        document["samplers"] = [{"magFilter": 9729, "minFilter": 9987,
                                 "wrapS": 10497, "wrapT": 10497}]
        document["textures"] = [{"sampler": 0, "source": i} for i in range(len(mailles))]
        document["images"] = images
    texte = json.dumps(document, ensure_ascii=False, separators=(",", ":"))
    chunks = (_chunk(b"JSON", texte.encode("utf-8"), b" ")
              + _chunk(b"BIN\x00", bytes(donnees), b"\x00"))
    return struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks


COLONNES = ["groupe", "designation", "section", "materiau", "longueur_mm", "quantite"]


def csv_pieces(modele: Modele) -> str:
    """La liste des pièces brute (débit, sans prix : Modele.debit) : une ligne
    par pièce identique, séparateur « ; »."""
    sortie = io.StringIO()
    ecrivain = csv.writer(sortie, delimiter=";", lineterminator="\n")
    ecrivain.writerow(COLONNES)
    ecrivain.writerows(modele.debit())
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
