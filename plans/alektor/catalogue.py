"""Le catalogue de quincaillerie, partie visserie : un modèle 3D détaillé par
référence de vis et de boulon de la liste chiffrée, avec sa fiche.

La vue d’ensemble (quincaillerie.py) dessine les boulons en simples cylindres
et ne dessine pas les vis. Le catalogue montre au contraire chaque référence
seule, de près : tête, empreinte, tige, filet figuré (des nervures de
révolution au pas réel, pas une hélice), et pour un boulon l’écrou et les deux
rondelles vendus avec lui, montés. Les formes viennent des cotes de
VISSERIE, pas d’un fichier de modèle.

La fiche d’une référence reprend la liste chiffrée (chiffrage.py) : article,
quantité totale (la somme des besoins de tous les sous-ensembles), achat,
conditionnement, prix et sous-ensembles où elle sert. Elle vit dans les
``extras`` du nœud de ``catalogue.glb`` et dans une ligne de
``catalogue.csv``. Les deux sorties sont déterministes, comme les autres
livrables : coordonnées au centième de millimètre, normales au millième,
ordre fixe.

Une référence de visserie chiffrée sans cotes ici est refusée : on ajoute sa
ligne à VISSERIE.
"""

from __future__ import annotations

import csv
import io
import json
import math
import struct
from array import array
from dataclasses import dataclass

import FreeCAD
import Part

from alektor.chiffrage import QUINCAILLERIE, Chiffrage, unite_accordee
from alektor.export import Rendu, _chunk, _triangles

V = FreeCAD.Vector

PREFIXES_VISSERIE = ("VIS-", "BOULON-", "TIRE-FOND-", "ECROU-", "RONDELLE-")
TOLERANCE_MAILLAGE = 0.1  # mm
ANGLE_MAILLAGE = 22.5  # degrés : 16 facettes autour d’une tige, un filet reste rond
DECIMALES = 5  # m : au centième de millimètre
ECART_MM = 15  # entre deux modèles côte à côte

# Têtes et empreintes
FRAISEE = "fraisée"
FRAISEE_REDUITE = "fraisée réduite"
CYLINDRIQUE = "cylindrique"
HEXAGONALE_CAVALIER = "hexagonale à collerette, rondelle étanche et cavalier"
HEXAGONALE = "hexagonale"
TORX = "Torx"

ZINGUE = "Acier zingué"
INOX = "Inox A2"
GALVANISE = "Acier galvanisé"
FINITIONS = {
    ZINGUE: Rendu((0.80, 0.80, 0.70), 0.9, 0.30),
    INOX: Rendu((0.86, 0.87, 0.88), 1.0, 0.20),
    GALVANISE: Rendu((0.78, 0.80, 0.82), 0.9, 0.30),
}


class VisserieSansModele(ValueError):
    """Une référence de visserie de la liste chiffrée n’a pas de cotes."""


def est_visserie(reference: str) -> bool:
    return reference.startswith(PREFIXES_VISSERIE)


# --- Les cotes ------------------------------------------------------------


@dataclass(frozen=True)
class Vis:
    """Une vis : diamètre nominal (crête du filet), longueur (hors tout pour
    une tête fraisée, sous tête sinon), longueur filetée depuis la pointe
    (None : filetée jusqu’à la tête)."""

    diametre_mm: float
    longueur_mm: float
    tete: str
    finition: str
    filetage_mm: float | None = None
    autoforeuse: bool = False
    empreinte: str = TORX

    @property
    def pas_mm(self) -> float:
        return round(0.45 * self.diametre_mm, 2)

    @property
    def description(self) -> str:
        filet = "filetage total" if self.filetage_mm is None else \
            f"filetage {_mm(self.filetage_mm)} mm"
        pointe = ", pointe foret" if self.autoforeuse else ""
        return (f"Vis {_mm(self.diametre_mm)} × {_mm(self.longueur_mm)} mm, tête {self.tete}, "
                f"empreinte {self.empreinte}, {filet}{pointe}, {self.finition.lower()}")


@dataclass(frozen=True)
class Boulon:
    """Un boulon à tête hexagonale ISO, vendu avec son écrou et deux
    rondelles : diamètre et longueur sous tête."""

    diametre_mm: float
    longueur_mm: float
    finition: str = GALVANISE

    # ISO 4014 / 4032 / 7089, par diamètre : pas, surplat, hauteur de tête,
    # hauteur d’écrou, rondelle (trou, extérieur, épaisseur).
    NORMES = {
        10: (1.5, 16, 6.4, 8.4, (10.5, 20, 2)),
        12: (1.75, 18, 7.5, 10.8, (13, 24, 2.5)),
    }

    @property
    def norme(self):
        return self.NORMES[int(self.diametre_mm)]

    @property
    def pas_mm(self) -> float:
        return self.norme[0]

    @property
    def filetage_mm(self) -> float:
        """Longueur filetée (ISO 4014) : 2d + 6 jusqu’à 125 mm, 2d + 12 au-delà."""
        d = self.diametre_mm
        return min(self.longueur_mm, 2 * d + (6 if self.longueur_mm <= 125 else 12))

    @property
    def description(self) -> str:
        return (f"Boulon M{_mm(self.diametre_mm)} × {_mm(self.longueur_mm)} mm, tête hexagonale, "
                f"filetage {_mm(self.filetage_mm)} mm, écrou et 2 rondelles, "
                f"{self.finition.lower()}")


def _mm(x: float) -> str:
    return f"{x:g}".replace(".", ",")


VISSERIE: dict[str, Vis | Boulon] = {
    "BOULON-M10x120": Boulon(10, 120),
    "BOULON-M10x160": Boulon(10, 160),
    "BOULON-M12x40": Boulon(12, 40),
    "BOULON-M12x100": Boulon(12, 100),
    "BOULON-M12x140": Boulon(12, 140),
    "BOULON-M12x160": Boulon(12, 160),
    "BOULON-M12x200": Boulon(12, 200),
    "VIS-6x120": Vis(6, 120, FRAISEE, ZINGUE, filetage_mm=72),
    "VIS-6x80": Vis(6, 80, FRAISEE, ZINGUE, filetage_mm=50),
    "VIS-CONNECTEUR-5x40": Vis(5, 40, CYLINDRIQUE, ZINGUE),
    "VIS-INOX-4x30": Vis(4, 30, FRAISEE, INOX),
    "VIS-INOX-5x60": Vis(5, 60, FRAISEE_REDUITE, INOX, filetage_mm=36),
    "VIS-INOX-6x100": Vis(6, 100, FRAISEE, INOX, filetage_mm=60),
    "VIS-BARDAGE-4x50": Vis(4, 50, FRAISEE_REDUITE, INOX, filetage_mm=30),
    "VIS-SANDWICH-6x120": Vis(6.3, 120, HEXAGONALE_CAVALIER, ZINGUE, filetage_mm=60,
                              autoforeuse=True, empreinte="aucune (clé de 8)"),
}


def cotes(reference: str) -> Vis | Boulon:
    try:
        return VISSERIE[reference]
    except KeyError:
        raise VisserieSansModele(
            f"visserie sans modèle au catalogue : {reference} ; "
            f"ajouter ses cotes à catalogue.VISSERIE") from None


# --- Les formes (mm, axe z, pointe en z = 0) --------------------------------


def _revolution(profil: list[tuple[float, float]]) -> Part.Shape:
    """Le solide de révolution autour de z d’un profil (rayon, z) qui part de
    l’axe et y revient."""
    points = [V(r, 0, z) for r, z in profil]
    face = Part.Face(Part.makePolygon(points + [points[0]]))
    return face.revolve(V(0, 0, 0), V(0, 0, 1), 360)


def _filet(debut: float, fin: float, pas: float, crete: float, fond: float,
           pointe: float = 0) -> list[tuple[float, float]]:
    """Le profil en dents de scie d’un filet de `debut` à `fin` : fond, crête,
    fond… au pas donné ; sur la `pointe` (depuis z = 0), les rayons
    grandissent depuis l’axe."""
    def echelle(z: float) -> float:
        return 1 if pointe <= 0 else min(1, max(z, 0.05 * pointe) / pointe)

    profil, z = [], debut
    while z + pas <= fin + 1e-9:
        zc = z + 0.4 * pas
        profil += [(fond * echelle(z), z), (crete * echelle(zc), zc)]
        z += pas
    profil.append((fond * echelle(z), z))
    return [(round(r, 3), round(h, 3)) for r, h in profil]


def _hexagone(surplat: float, z0: float, hauteur: float) -> Part.Shape:
    """Prisme hexagonal chanfreiné à 30° aux deux faces."""
    e = surplat / math.sqrt(3)  # rayon aux sommets
    points = [V(e * math.cos(math.pi / 3 * i), e * math.sin(math.pi / 3 * i), z0)
              for i in range(6)]
    prisme = Part.Face(Part.makePolygon(points + [points[0]])).extrude(V(0, 0, hauteur))
    rc, rg = 0.95 * surplat / 2, e + 1
    dz = (rg - rc) * math.tan(math.radians(30))
    chanfrein = _revolution([(0, z0), (rc, z0), (rg, z0 + dz), (rg, z0 + hauteur - dz),
                             (rc, z0 + hauteur), (0, z0 + hauteur)])
    return prisme.common(chanfrein)


def _rondelle(trou: float, exterieur: float, z0: float, epaisseur: float) -> Part.Shape:
    return _revolution([(trou / 2, z0), (exterieur / 2, z0), (exterieur / 2, z0 + epaisseur),
                        (trou / 2, z0 + epaisseur)])


def _torx(diametre: float, z_haut: float, profondeur: float) -> Part.Shape:
    """L’empreinte : une étoile à six lobes, à creuser dans la tête."""
    ro, ri = 0.45 * diametre, 0.30 * diametre
    points = [V((ro if i % 2 == 0 else ri) * math.cos(math.pi / 6 * i),
                (ro if i % 2 == 0 else ri) * math.sin(math.pi / 6 * i), z_haut - profondeur)
              for i in range(12)]
    return Part.Face(Part.makePolygon(points + [points[0]])).extrude(V(0, 0, profondeur + 1))


def _forme_vis(v: Vis) -> Part.Shape:
    d, L = v.diametre_mm, v.longueur_mm
    crete, fond, tige = d / 2, 0.65 * d / 2, 0.72 * d / 2
    if v.tete in (FRAISEE, FRAISEE_REDUITE):
        rayon_tete = (1.0 if v.tete == FRAISEE else 0.85) * d
        rebord = 0.08 * d
        bas_tete = L - rebord - (rayon_tete - tige)  # fraisure à 90°
        tete = [(tige, bas_tete), (rayon_tete, L - rebord), (rayon_tete, L), (0, L)]
        haut = L
    elif v.tete == CYLINDRIQUE:
        rayon_tete, k = d, 0.6 * d
        bas_tete = L - 0.3 * d
        tete = [(tige, bas_tete), (1.3 * tige, L), (rayon_tete, L), (rayon_tete, L + 0.7 * k),
                (0.85 * rayon_tete, L + k), (0, L + k)]
        haut = L + k
    else:  # tête hexagonale : dessinée à part, la tige monte jusqu’à elle
        bas_tete = L
        tete = [(tige, L), (0, L)]
        haut = None
    fin_filet = bas_tete - 0.5 * d if v.filetage_mm is None else v.filetage_mm
    pas = v.pas_mm
    if v.autoforeuse:
        foret = 1.2 * d
        profil = [(0, 0), (fond, foret)] + _filet(foret, fin_filet, pas, crete, fond)
    else:
        profil = [(0, 0)] + _filet(0, fin_filet, pas, crete, fond, pointe=1.5 * d)[1:]
    profil += [(tige, profil[-1][1] + 0.3 * pas)] + tete
    corps = _revolution(profil)
    if haut is not None:
        return corps.cut(_torx(d, haut, 0.45 * d))
    # Autoforeuse de couverture : tête hexagonale à collerette, rondelle acier et
    # rondelle étanche, cavalier cintré sur l’onde du panneau.
    collerette = _revolution([(0, L), (0.95 * d, L), (0.95 * d, L + 1), (0, L + 1)])
    tete_hex = _hexagone(8, L + 1, 4.5)
    rondelles = _rondelle(d, 16, L - 1, 1).fuse(_rondelle(d, 16, L - 4, 3))
    rayon_cavalier, longueur = 14, 40
    arc = Part.makeCylinder(rayon_cavalier, longueur, V(-longueur / 2, 0, L - 4 - rayon_cavalier),
                            V(1, 0, 0))
    creux = Part.makeCylinder(rayon_cavalier - 1, longueur, V(-longueur / 2, 0, L - 4 - rayon_cavalier),
                              V(1, 0, 0))
    moitie = Part.makeBox(longueur, 2 * rayon_cavalier, rayon_cavalier,
                          V(-longueur / 2, -rayon_cavalier, L - 4 - rayon_cavalier + 8))
    cavalier = arc.cut(creux).common(moitie).cut(Part.makeCylinder(crete + 0.5, 60, V(0, 0, L - 40)))
    return Part.makeCompound([corps, collerette, tete_hex, rondelles, cavalier])


def _forme_boulon(b: Boulon) -> Part.Shape:
    d, L = b.diametre_mm, b.longueur_mm
    pas, surplat, k, m, (trou, exterieur, e) = b.norme
    crete, fond = d / 2, d / 2 - 0.613 * pas
    profil = [(0, 0), (fond, 0)] + _filet(0, b.filetage_mm, pas, crete, fond)[1:]
    profil += [(crete, profil[-1][1]), (crete, L), (0, L)]
    tige = _revolution(profil)
    tete = _hexagone(surplat, L, k)
    z_ecrou = 2 * pas
    ecrou = _hexagone(surplat, z_ecrou, m).cut(Part.makeCylinder(d / 2, m + 2, V(0, 0, z_ecrou - 1)))
    return Part.makeCompound([
        tige, tete, ecrou,
        _rondelle(trou, exterieur, z_ecrou + m, e),
        _rondelle(trou, exterieur, L - e, e),
    ])


def forme(c: Vis | Boulon) -> Part.Shape:
    return _forme_boulon(c) if isinstance(c, Boulon) else _forme_vis(c)


# --- Les fiches -------------------------------------------------------------


@dataclass(frozen=True)
class Fiche:
    """Une référence de visserie telle que la liste chiffrée la compte."""

    reference: str
    article: str
    description: str
    quantite_totale: int  # besoin, tous sous-ensembles
    quantite_achat: float | None  # unités d’achat ; None : sans prix
    conditionnement: float | None
    unite_achat: str
    prix_unitaire: float | None
    montant: float | None
    sous_ensembles: tuple[str, ...]


def _ordre(reference: str) -> tuple:
    c = VISSERIE[reference]
    return (isinstance(c, Vis), c.diametre_mm, c.longueur_mm, reference)


def fiches(chiffrage: Chiffrage) -> list[Fiche]:
    """Une fiche par référence de visserie de la catégorie Quincaillerie,
    boulons puis vis, par diamètre puis longueur."""
    par_reference: dict[str, list] = {}
    for ligne in chiffrage.lignes:
        if ligne.categorie == QUINCAILLERIE and est_visserie(ligne.reference):
            cotes(ligne.reference)
            par_reference.setdefault(ligne.reference, []).append(ligne)
    resultat = []
    for reference in sorted(par_reference, key=_ordre):
        lignes = par_reference[reference]
        a = lignes[0].article
        montants = [l.montant for l in lignes]
        resultat.append(Fiche(
            reference=reference,
            article=a.article if a else "",
            description=VISSERIE[reference].description,
            quantite_totale=sum(l.quantite for l in lignes),
            quantite_achat=None if a is None else sum(l.quantite_achat for l in lignes),
            conditionnement=a.conditionnement if a else None,
            unite_achat=a.unite_achat if a else "",
            prix_unitaire=a.prix_unitaire if a else None,
            montant=None if None in montants else round(sum(montants), 2),
            sous_ensembles=tuple(dict.fromkeys(l.groupe for l in lignes)),
        ))
    return resultat


def _extras(f: Fiche) -> dict:
    return {
        "reference": f.reference,
        "article": f.article,
        "description": f.description,
        "quantite_totale": f.quantite_totale,
        "quantite_achat": f.quantite_achat,
        "conditionnement": f.conditionnement,
        "unite_achat": f.unite_achat,
        "prix_unitaire_eur": f.prix_unitaire,
        "montant_eur": f.montant,
        "sous_ensembles": list(f.sous_ensembles),
    }


# --- Le .glb ----------------------------------------------------------------


def glb(chiffrage: Chiffrage) -> bytes:
    """Le catalogue en glTF 2.0 binaire : un nœud par référence, nommé par
    elle, debout (y le long de la tige), côte à côte le long de x ; sa fiche
    dans ses extras ; un matériau par finition."""
    donnees = bytearray()
    vues, accesseurs, maillages, noeuds = [], [], [], []
    finitions = list(FINITIONS)
    x = 0.0

    def ajouter(valeurs: array, composantes: int, avec_bornes: bool) -> int:
        donnees.extend(b"\x00" * (-len(donnees) % 4))
        vues.append({"buffer": 0, "byteOffset": len(donnees),
                     "byteLength": len(valeurs) * 4, "target": 34962})
        donnees.extend(valeurs.tobytes())
        accesseur = {"bufferView": len(vues) - 1, "componentType": 5126,
                     "count": len(valeurs) // composantes, "type": f"VEC{composantes}"}
        if avec_bornes:
            accesseur["min"] = [min(valeurs[i::composantes]) for i in range(composantes)]
            accesseur["max"] = [max(valeurs[i::composantes]) for i in range(composantes)]
        accesseurs.append(accesseur)
        return len(accesseurs) - 1

    for fiche in fiches(chiffrage):
        c = VISSERIE[fiche.reference]
        f = forme(c)
        positions, normales = _triangles(f, TOLERANCE_MAILLAGE, DECIMALES, ANGLE_MAILLAGE)
        maillages.append({
            "name": fiche.reference,
            "primitives": [{"attributes": {"POSITION": ajouter(positions, 3, True),
                                           "NORMAL": ajouter(normales, 3, False)},
                            "material": finitions.index(c.finition)}],
        })
        b = f.BoundBox
        rayon = max(abs(b.XMin), abs(b.XMax), abs(b.YMin), abs(b.YMax))
        x += rayon
        noeuds.append({
            "name": fiche.reference,
            "mesh": len(maillages) - 1,
            "translation": [round(x / 1000, DECIMALES), round(-b.ZMin / 1000, DECIMALES) + 0.0, 0.0],
            "extras": _extras(fiche),
        })
        x += rayon + ECART_MM

    materiaux = [{"name": nom, "pbrMetallicRoughness": {
        "baseColorFactor": [*r.couleur, r.opacite], "metallicFactor": r.metal,
        "roughnessFactor": r.rugosite}} for nom, r in FINITIONS.items()]
    document = {
        "asset": {"version": "2.0", "generator": "alektor/plans"},
        "scene": 0,
        "scenes": [{"name": "Catalogue de quincaillerie",
                    "nodes": list(range(len(noeuds)))}],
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


# --- Le résumé CSV ----------------------------------------------------------

COLONNES = [
    "reference", "article", "description", "quantite_totale", "quantite_achat",
    "unite_achat", "conditionnement", "prix_unitaire_eur", "montant_eur", "sous_ensembles",
]


def _nombre(x: float | None) -> str:
    if x is None:
        return ""
    return str(int(x)) if float(x).is_integer() else f"{x:.2f}".replace(".", ",")


def _euros(x: float | None) -> str:
    return "" if x is None else f"{x:.2f}".replace(".", ",")


def csv_catalogue(chiffrage: Chiffrage) -> str:
    """Le résumé du catalogue : une ligne par nœud de catalogue.glb, dans le
    même ordre, séparateur « ; », décimales à la virgule."""
    sortie = io.StringIO()
    ecrivain = csv.writer(sortie, delimiter=";", lineterminator="\n")
    ecrivain.writerow(COLONNES)
    for f in fiches(chiffrage):
        ecrivain.writerow([
            f.reference, f.article, f.description, f.quantite_totale,
            _nombre(f.quantite_achat),
            unite_accordee(f.unite_achat, f.quantite_achat or 0),
            _nombre(f.conditionnement), _euros(f.prix_unitaire), _euros(f.montant),
            ", ".join(f.sous_ensembles),
        ])
    return sortie.getvalue()
