"""La liste des pièces chiffrée : débit, quincaillerie et outils par
sous-ensemble, au prix de la table tenue à la main (prix.py, plans/prix.csv).

- **Débit** : la liste brute du modèle (une ligne par pièce identique, longueur
  de découpe), reliée à une référence de la table par REGLES_DEBIT. Le besoin
  se mesure au mètre (bois, acier, profils), à la surface (panneaux, grillage,
  filet : largeur lue dans la section) ou à la pièce. On achète CHUTES de plus
  au mètre et à la surface pour les chutes de découpe.
- **Quincaillerie** : boulons, vis, sabots, étriers… comptés depuis les pièces
  du modèle, sous-ensemble par sous-ensemble (REGLES_QUINCAILLERIE). Ce sont
  des quantités selon les règles de l’art, écrites ici, pas une note de calcul.
  Une référence dessinée dans la vue 3D (quincaillerie.py) est comptée sur les
  objets placés, `_places` : une seule source ; les vis gardent leurs règles.
- **Outils** : ce qu’il faut pour monter chaque sous-ensemble ; un outil n’est
  compté qu’une fois, au premier sous-ensemble qui le demande.

La liste se lit par **rubrique** : Débit, Quincaillerie, **Nettoyage**, **Portes**, Outils,
chacune avec son sous-total. Le débit et la quincaillerie des sous-ensembles du
nettoyage (nettoyage.GROUPES) forment la rubrique Nettoyage, et ne sont comptés
qu’une fois, là ; une ligne garde sa catégorie (sa nature : débit ou
quincaillerie). La rubrique Portes est faite pareil du groupe « Portes » : une
ligne par porte Thyra, achetée entière au prix et à la date de sa fiche
(portes.articles, pas prix.csv), puis les pièces propres au poulailler (cadre,
vis). Leur outillage est un outil comme un autre : compté une seule fois.
Une pièce dont le prix vient d’un devis (type de fournisseur
« sur devis ») est signalée comme telle, son prix estimé compté.

Une ligne dont la référence manque à la table (ou qu’aucune règle ne relie à
une référence) reste dans la liste **sans prix** : elle n’est jamais comptée à
zéro, et le total se dit partiel. Le total est daté du relevé le plus ancien
parmi les prix qu’il utilise.
"""

from __future__ import annotations

import csv
import datetime
import io
import math
import re
from dataclasses import dataclass, replace
from typing import Callable, Iterable

from alektor import nettoyage, pignon, portes
from alektor.chassis import ACIER
from alektor.modele import Modele
from alektor.piece import Piece
from alektor.prix import Article

DEBIT = "Débit"
QUINCAILLERIE = "Quincaillerie"
OUTILS = "Outils"
NETTOYAGE = "Nettoyage"
PORTES = "Portes"
RUBRIQUES = (DEBIT, QUINCAILLERIE, NETTOYAGE, PORTES, OUTILS)  # les sections de la liste
SUR_DEVIS = "sur devis"  # type de fournisseur d’un prix venu d’un devis

CHUTES = 0.10  # achat en plus, au mètre et à la surface, pour les chutes


@dataclass(frozen=True)
class Ligne:
    categorie: str
    groupe: str
    designation: str
    section: str
    materiau: str
    longueur_mm: int | None
    quantite: int  # pièces identiques (débit), ou besoin compté (quincaillerie, outils)
    mesure: str  # u, m ou m² ; vide si aucune règle ne relie la pièce à une référence
    besoin: float | None  # dans la mesure, avant chutes
    reference: str
    article: Article | None  # None : sans prix
    quantite_achat: float | None  # en unités d’achat
    lien: str = ""  # où est le détail de l’achat (une porte : la liste de Thyra)

    @property
    def montant(self) -> float | None:
        if self.article is None or self.quantite_achat is None:
            return None
        return round(self.quantite_achat * self.article.prix_unitaire, 2)

    @property
    def rubrique(self) -> str:
        """La section de la liste où la ligne est rangée et comptée."""
        if self.categorie != OUTILS and self.groupe in nettoyage.GROUPES:
            return NETTOYAGE
        if self.categorie != OUTILS and self.groupe == portes.GROUPE:
            return PORTES
        return self.categorie

    @property
    def sur_devis(self) -> bool:
        return self.article is not None and self.article.type_fournisseur == SUR_DEVIS


@dataclass(frozen=True)
class Chiffrage:
    lignes: tuple[Ligne, ...]

    @property
    def sans_prix(self) -> list[Ligne]:
        return [l for l in self.lignes if l.montant is None]

    @property
    def sous_totaux(self) -> dict[str, float]:
        return {r: round(sum(l.montant for l in self.lignes
                             if l.rubrique == r and l.montant is not None), 2)
                for r in RUBRIQUES}

    @property
    def total(self) -> float:
        """La somme des lignes qui ont un prix (partiel s’il y a des lignes
        sans prix)."""
        return round(sum(self.sous_totaux.values()), 2)

    @property
    def date_releve(self) -> datetime.date | None:
        """Le relevé le plus ancien parmi les prix comptés."""
        dates = [l.article.date_releve for l in self.lignes if l.article is not None]
        return min(dates) if dates else None


# --- Débit ---------------------------------------------------------------


@dataclass(frozen=True)
class RegleDebit:
    """Relie une ligne du débit à une référence de la table de prix. Chaque
    critère donné doit correspondre : désignation exacte, matériau qui commence
    par, section entière (expression régulière)."""

    reference: str
    mesure: str
    designation: str | None = None
    materiau: str | None = None
    section: str | None = None

    def correspond(self, designation: str, section: str, materiau: str) -> bool:
        return ((self.designation is None or designation == self.designation)
                and (self.materiau is None or materiau.startswith(self.materiau))
                and (self.section is None or re.fullmatch(self.section, section) is not None))


C3 = "Résineux traité autoclave classe 3"
C4 = "Résineux traité autoclave classe 4"

REGLES_DEBIT: list[RegleDebit] = [
    # Acier
    RegleDebit("PIEU-VISSE-1600", "u", designation="Pieu vissé"),
    RegleDebit("ACIER-TC-80x80x3", "m", materiau=ACIER, section="Tube carré 80×80×3"),
    RegleDebit("ACIER-TR-120x60x4", "m", materiau=ACIER, section="Tube rectangulaire 120×60×4"),
    RegleDebit("ACIER-CORNIERE-50x50x5", "m", materiau=ACIER, section="Cornière 50×50×5"),
    RegleDebit("ACIER-TC-60x60x4", "m", materiau=ACIER, section="Tube carré 60×60×4"),
    RegleDebit("CAILLEBOTIS-ACIER-30", "m²", designation="Plateau de console"),
    # Menuiseries et cadres vendus à la pièce
    RegleDebit("BATI-PORTE-SERVICE", "u", designation="Bâti de porte de service"),
    RegleDebit("CADRE-PORTE-POULES", "u", designation="Cadre de porte des poules"),
    RegleDebit("FENETRE-GRILLAGEE", "u", designation="Cadre de fenêtre"),
    RegleDebit("PORTE-SERVICE", "u", designation="Porte de service"),
    *(RegleDebit(portes.reference(x), "u", materiau=portes.MATERIAU, section=f"Thyra {x}")
      for x in portes.PREREGLAGES),
    RegleDebit("VOLET-VENTILATION", "u", designation="Volet de ventilation réglable"),
    RegleDebit("NID-ROULANT", "u", designation="Nid roulant"),
    RegleDebit("PORTILLON", "u", designation="Portillon"),
    # Bois des Bacs de rétention (ticket #49) : avant les règles générales, pour
    # que leur produit et son prix ne changent pas ceux de l’Abri.
    RegleDebit("BOIS-C4-45x95", "m", designation="Tasseau de bac"),
    RegleDebit("BOIS-C4-45x95", "m", designation="Appui des tasseaux"),
    RegleDebit("BOIS-C4-45x95", "m", designation="Cale de palier"),
    RegleDebit("BOIS-C4-45x95", "m", designation="Cale du capteur"),
    RegleDebit("BOIS-BAC-27x40", "m", designation="Rive de bac"),
    # Bois traité, au mètre
    RegleDebit("BOIS-C3-45x145", "m", materiau=C3, section="(2 × )?45×145"),
    RegleDebit("BOIS-C3-45x95", "m", materiau=C3, section="45×95(, .*)?"),
    RegleDebit("BOIS-C3-45x175", "m", materiau=C3, section="45×175"),
    RegleDebit("BOIS-C3-45x195", "m", materiau=C3, section="45×195"),
    RegleDebit("BOIS-C3-63x175", "m", materiau=C3, section="63×175"),
    RegleDebit("BOIS-C3-75x100", "m", materiau=C3, section="75×100"),
    RegleDebit("BOIS-C3-75x200", "m", materiau=C3, section="75×200"),
    RegleDebit("BOIS-C3-27x40", "m", materiau=C3, section="27×40"),
    RegleDebit("BOIS-C3-27x145", "m", materiau=C3, section="27×145"),
    RegleDebit("BOIS-C3-30x160", "m", materiau=C3, section="30×160"),
    RegleDebit("BOIS-C3-20x20", "m", materiau=C3, section="20×20"),
    RegleDebit("BOIS-C4-45x95", "m", materiau=C4, section="45×95"),
    RegleDebit("BOIS-C4-70x70", "m", materiau=C4, section="70×70"),
    RegleDebit("BOIS-C4-90x90", "m", materiau=C4, section="90×90"),
    RegleDebit("BOIS-C4-120x120", "m", materiau=C4, section="120×120"),
    RegleDebit("BARDAGE-DOUGLAS-22x145", "m", designation="Lame de bardage"),
    RegleDebit("PERCHOIR-40x40", "m", designation="Perchoir"),
    RegleDebit("PROFIL-ANGLE-PVC", "m", designation="Profil d’angle PVC"),
    RegleDebit("PROFIL-CAPOT-ALU", "m", designation="Profil à capot"),
    # Panneaux, grillages et filets, à la surface
    RegleDebit("XPS-30", "m²", designation="Isolant XPS 30 mm"),
    RegleDebit("PVC-ALVEOLAIRE-10", "m²", designation="Lame PVC alvéolaire"),
    RegleDebit("CAILLEBOTIS-PLASTIQUE", "m²", designation="Panneau de caillebotis"),
    RegleDebit("PANNEAU-SANDWICH-PIR40", "m²", designation="Panneau sandwich"),
    RegleDebit("POLYCARBONATE-16", "m²", designation="Plaque de polycarbonate"),
    RegleDebit("CTBX-22", "m²", designation="Plateau de rampe"),
    RegleDebit("CTBX-22", "m²", designation="Plateau de palier de rampe"),
    RegleDebit("GRILLAGE-13", "m²", materiau="Grillage soudé galvanisé maille 13 mm"),
    RegleDebit("GRILLAGE-13", "m²", materiau="Grillage soudé galvanisé, maille 13 mm"),
    RegleDebit("GRILLAGE-50x25", "m²", materiau="Grillage soudé galvanisé, maille 50×25"),
    RegleDebit("FILET-25", "m²", designation="Filet"),
    # Nettoyage
    RegleDebit("CTBX-15", "m²", designation="Fond de bac"),
    RegleDebit("MEMBRANE-EPDM-114", "m²", designation="Membrane de bac"),
    RegleDebit("PASSE-PAROI-PVC-40", "u", designation="Évacuation de bac"),
    RegleDebit("BANDE-PP-1", "m²", designation="Bande du tapis"),
    RegleDebit("TUBE-GALVA-60", "m", section="Tube Ø60,3×2,9, axes Ø20"),
    RegleDebit("PALIER-POLYMERE-20", "u", designation="Palier"),
    RegleDebit("EQUERRE-40x60x60", "u", designation="Tendeur à vis"),
    RegleDebit("LAME-PU-100x10", "m", designation="Racleur"),
    RegleDebit("MOTOREDUCTEUR-CMRV040-24V", "u", designation="Motoréducteur du tapis"),
    RegleDebit("CAPOT-MOTEUR", "u", designation="Capot du motoréducteur"),
    RegleDebit("CAPTEUR-HALL", "u", designation="Capteur de rotation"),
    RegleDebit("ACIER-TC-30x30x2", "m", materiau=ACIER, section="Tube carré 30×30×2"),
    RegleDebit("ALU-CORNIERE-30x30x3", "m", designation="Glissière de bac à fientes"),
    RegleDebit("BAC-EUROPE-600x400x120", "u", designation="Bac à fientes"),
    RegleDebit("CAPOT-BACS-FIENTES", "u", designation="Capot des bacs à fientes"),
    RegleDebit("GRILLE-INOX-PERFOREE", "u", designation="Grille filtrante"),
    RegleDebit("DEFLECTEUR-TOLE", "u", designation="Déflecteur de grille"),
    RegleDebit("CHAUSSETTE-NYLON-200", "u", designation="Chaussette filtrante"),
    RegleDebit("COLLECTEUR-PEHD", "u", designation="Collecteur d’eau filtrée"),
    RegleDebit("VANNE-3V-MOTORISEE-DN32", "u", designation="Vanne 3 voies motorisée"),
    RegleDebit("DRAIN-ANNELE-80", "m", designation="Drain d’épandage"),
    RegleDebit("PVC-EXPANSE-10", "u", designation="Coffret de la nourrice"),
    RegleDebit("TUBE-PE-25", "m", designation="Arrivée de la nourrice"),
    RegleDebit("CTBX-15", "m²", designation="Support des lignes"),
    RegleDebit("REDUCTEUR-PRESSION-20", "u", designation="Réducteur de pression"),
    RegleDebit("MANOMETRE-63", "u", designation="Manomètre"),
    RegleDebit("TE-LAITON-34", "u", designation="Nourrice"),
    RegleDebit("VANNE-BILLE-34", "u", designation="Vanne à bille motorisée"),
    RegleDebit("ROBINET-PURGE-15", "u", designation="Robinet de purge"),
    RegleDebit("BUSE-RAINBIRD-8VAN", "u", designation="Buse 8 VAN"),
    RegleDebit("ADAPTATEUR-RAINBIRD-PA8S", "u", designation="Adaptateur PA-8S"),
    RegleDebit("TE-PE-25-M12", "u", designation="Té de la buse"),
    RegleDebit("TUBE-PE-25", "m", designation="Ligne de lavage"),
    RegleDebit("COUDE-PE-25", "u", designation="Coude de la ligne"),
    RegleDebit("RACCORD-PE-25-M34", "u", designation="Raccord de la vanne"),
    RegleDebit("BOUCHON-PE-25", "u", designation="Bouchon de la ligne"),
]

_LARGEURS = (r"largeur(?: utile)? (\d+)", r"hauteur (\d+)", r"^\d+×(\d+)")


def largeur_mm(section: str) -> int:
    """La largeur d’une pièce vendue à la surface, lue dans sa section :
    « largeur 920 », « hauteur 1800 » ou le second nombre de « 30×546 »."""
    for motif in _LARGEURS:
        trouve = re.search(motif, section)
        if trouve:
            return int(trouve.group(1))
    raise ValueError(f"aucune largeur dans la section « {section} »")


def _besoin_debit(mesure: str, section: str, longueur: int, quantite: int) -> float:
    if mesure == "u":
        return quantite
    if mesure == "m":
        plis = 2 if section.startswith("2 × ") else 1
        return plis * longueur * quantite / 1000
    return largeur_mm(section) * longueur * quantite / 1e6


def _au_centime_superieur(x: float) -> float:
    return math.ceil(round(x * 100, 6)) / 100


def _achat(article: Article | None, besoin: float | None, chutes: float) -> float | None:
    if article is None or besoin is None:
        return None
    if article.mesure == "u":
        return math.ceil(round(besoin / article.conditionnement, 6))
    avec_chutes = besoin * (1 + chutes)
    if article.conditionnement > 1:
        return math.ceil(round(avec_chutes / article.conditionnement, 6))
    return _au_centime_superieur(avec_chutes)


def reference_debit(piece: Piece, regles: list[RegleDebit] | None = None) -> str:
    """La référence de la table de prix d’une pièce du débit ; vide si aucune
    règle ne l’y relie."""
    regle = next((r for r in (REGLES_DEBIT if regles is None else regles)
                  if r.correspond(piece.designation, piece.section, piece.materiau)), None)
    return regle.reference if regle else ""


def _lien(reference: str) -> str:
    return portes.LISTE_ACHAT if reference in portes.articles() else ""


def _debit(modele: Modele, prix: dict[str, Article],
           regles: list[RegleDebit]) -> list[Ligne]:
    lignes = []
    for groupe, designation, section, materiau, longueur, quantite in modele.debit():
        regle = next((r for r in regles if r.correspond(designation, section, materiau)), None)
        if regle is None:
            mesure, besoin, reference, article = "", None, "", None
        else:
            mesure, reference = regle.mesure, regle.reference
            besoin = _besoin_debit(mesure, section, longueur, quantite)
            article = prix.get(reference)
            if article is not None and article.mesure != mesure:
                raise ValueError(
                    f"{reference} : la table mesure en {article.mesure}, "
                    f"le débit en {mesure}"
                )
        lignes.append(Ligne(DEBIT, groupe, designation, section, materiau,
                            longueur, quantite, mesure, besoin, reference,
                            article, _achat(article, besoin, CHUTES), _lien(reference)))
    return _lots_entiers(lignes)


def _lots_entiers(lignes: list[Ligne]) -> list[Ligne]:
    """Un article vendu par lot s’achète une fois pour toutes ses lignes dans le
    sous-ensemble : leur besoin s’additionne avant d’arrondir au lot entier. La
    première ligne porte l’achat, les autres 0 (elles sont dans le même lot)."""
    besoins: dict[tuple[str, str], float] = {}
    for l in lignes:
        if l.article is not None and l.article.conditionnement > 1:
            cle = (l.groupe, l.reference)
            besoins[cle] = besoins.get(cle, 0) + l.besoin
    sortie = []
    for l in lignes:
        cle = (l.groupe, l.reference)
        if l.article is not None and l.article.conditionnement > 1:
            l = replace(l, quantite_achat=_achat(l.article, besoins.pop(cle), CHUTES) if cle in besoins else 0)
        sortie.append(l)
    return sortie


# --- Quincaillerie ---------------------------------------------------------

Compte = Callable[[list[Piece]], float]


def _n(*designations: str) -> Callable[[list[Piece]], int]:
    """Le nombre de pièces de ces désignations dans le sous-ensemble."""
    return lambda pieces: sum(1 for p in pieces if p.designation in designations)


def _par(pas_mm: float, *designations: str, minimum: int = 0, plus: int = 0,
         des_mm: float = 0) -> Compte:
    """Une fixation tous les pas_mm le long de chaque pièce (au moins minimum,
    plus « plus » par pièce), pour les pièces d’au moins des_mm."""
    def compte(pieces: list[Piece]) -> int:
        return sum(max(minimum, math.ceil(p.longueur_mm / pas_mm) + plus)
                   for p in pieces
                   if p.designation in designations and p.longueur_mm >= des_mm)
    return compte


def _rangees(designation: str, retrait: float, pas: float) -> Compte:
    """Une rangée de fixations (nettoyage.rangee) le long de chaque pièce."""
    return lambda pieces: sum(len(nettoyage.rangee(p.longueur_mm, retrait, pas))
                              for p in pieces if p.designation == designation)


def vis_du_fond(reference: str) -> Compte:
    """Les vis du fond des Bacs de rétention de cette référence."""
    return lambda pieces: sum(1 for p in pieces if p.designation == "Tasseau de bac"
                              for _, r in nettoyage.vis_du_fond(p.longueur_mm) if r == reference)


def vis_des_appuis(rang: int) -> Compte:
    """Les vis du premier appui (dans l’acier) ou du second (dans le premier)."""
    retrait, pas, decale = nettoyage.APPUI_VIS
    return lambda pieces: sum(len(nettoyage.rangee(p.longueur_mm - 2 * decale, retrait - decale, pas))
                              for p in pieces if p.designation == "Appui des tasseaux"
                              and p.nom.endswith(f" {rang}"))


def vis_des_cales(pieces: list[Piece]) -> int:
    vis = {nettoyage.CALE_PALIER[bout]: len(places) for bout, places in nettoyage.CALE_VIS.items()}
    return sum(vis[p.longueur_mm] for p in pieces if p.designation == "Cale de palier")


def boulons_des_bras(pieces: list[Piece]) -> int:
    """Un boulon par bras et par file de traverses : sur un bras du milieu, le
    même serre les équerres des deux traverses qui s’y font face."""
    au_bras = nettoyage.BERCEAU_EQUERRE[2] + pignon.BRAS[0] / 2
    places = set()
    for p in pieces:
        if p.designation == "Traverse de berceau":
            b = p.forme.BoundBox
            places |= {(round(b.XMin), round(y)) for y in (b.YMin - au_bras, b.YMax + au_bras)}
    return len(places)


def boulons_des_deflecteurs(pieces: list[Piece]) -> int:
    """Deux par pied couché : un pied par pan."""
    return sum(len(nettoyage.DEFLECTEUR_BOULONS) * (2 if "deux pans" in p.section else 1)
               for p in pieces if p.designation == "Déflecteur de grille")


def _places(reference: str) -> Compte:
    """Le nombre d’objets de cette référence dessinés pour le sous-ensemble."""
    return lambda pieces: sum(1 for p in pieces if p.fixation is not None
                              and p.fixation.reference == reference)


def _fois(k: float, compte: Compte) -> Compte:
    return lambda pieces: k * compte(pieces)


def _somme(*comptes: Compte) -> Compte:
    return lambda pieces: sum(c(pieces) for c in comptes)


def _metres(*designations: str, k: float = 1) -> Compte:
    return lambda pieces: k * sum(p.longueur_mm for p in pieces
                                  if p.designation in designations) / 1000


def _croisements(pieces: list[Piece]) -> int:
    """Panneaux sandwich × pannes : chaque panneau est vissé sur chaque panne."""
    return _n("Panneau sandwich")(pieces) * _n("Panne")(pieces)


def _premier(designation: str, k: float) -> Compte:
    """k fois la longueur (m) d’une pièce de cette désignation."""
    def compte(pieces: list[Piece]) -> float:
        longueurs = [p.longueur_mm for p in pieces if p.designation == designation]
        return k * max(longueurs) / 1000 if longueurs else 0
    return compte


@dataclass(frozen=True)
class RegleQuincaillerie:
    groupe: str
    designation: str  # à quoi elle sert
    reference: str
    compte: Compte


Q = RegleQuincaillerie
# Les vis du Tapis et des bacs de rétention, que le guide de montage répartit
# entre ses sous-étapes et qu’alektor/fixations.py place une à une.
VIS_RIVES = _rangees("Rive de bac", nettoyage.VIS_RIVE_RETRAIT, nettoyage.VIS_PAS)
AGRAFES = _rangees("Rive de bac", *nettoyage.AGRAFE[1:])
BOULONS_LAMES = _rangees("Racleur", *nettoyage.LAME_VIS[:2])
BOULONS_CHARNIERES = _fois(4, _n("Racleur"))
BOULONS_RACLEUR = _somme(BOULONS_LAMES, BOULONS_CHARNIERES)
OSSATURE_MONTANTS = ("Montant", "Potelet", "Appui", "Entretoise")

REGLES_QUINCAILLERIE: list[RegleQuincaillerie] = [
    Q("Châssis", "Boulons poutres et traverses sur poteaux (2 par about)",
      "BOULON-M12x140", _places("BOULON-M12x140")),
    Q("Châssis", "Boulons des diagonales (1 par about)",
      "BOULON-M12x40", _places("BOULON-M12x40")),
    Q("Châssis", "Retouche des coupes et perçages",
      "GALVA-FROID", lambda pieces: 2),
    Q("Pieux", "Boulons des platines de pieux (4 par pieu)",
      "BOULON-M12x40", _places("BOULON-M12x40")),
    Q("Ossature", "Boulons des lisses basses sur le châssis (tous les 60 cm)",
      "BOULON-M10x160", _places("BOULON-M10x160")),
    Q("Ossature", "Vis des montants, potelets, appuis et entretoises (4 par pièce)",
      "VIS-6x120", _fois(4, _n(*OSSATURE_MONTANTS))),
    Q("Ossature", "Vis des linteaux (8 par linteau)",
      "VIS-6x120", _fois(8, _n("Linteau"))),
    Q("Ossature", "Vis des lisses hautes et rampantes (tous les 30 cm)",
      "VIS-6x120", _par(300, "Lisse haute", "Lisse rampante")),
    Q("Plancher", "Sabots des lambourdes (2 par lambourde)",
      "SABOT-45x95", _places("SABOT-45x95")),
    Q("Plancher", "Vis des sabots (12 par sabot)",
      "VIS-CONNECTEUR-5x40", _fois(12, _places("SABOT-45x95"))),
    Q("Plancher", "Boulons des lisses de rive (tous les 60 cm)",
      "BOULON-M10x160", _places("BOULON-M10x160")),
    Q("Lisses d’appui", "Boulons des lisses d’appui sur le châssis (tous les 60 cm)",
      "BOULON-M10x160", _places("BOULON-M10x160")),
    # Le nettoyage : les mêmes comptes que les guides de montage (guides.py),
    # qu’un test compare référence par référence.
    Q(nettoyage.GROUPE_TAPIS, "Vis du fond (bout haut des tasseaux) et des rives, tous les 30 cm, "
      "des équerres des tendeurs et de la cale du capteur (2 chacune)",
      "VIS-INOX-5x60", _somme(vis_du_fond("VIS-INOX-5x60"), VIS_RIVES,
                              _fois(2, _n("Tendeur à vis", "Cale du capteur")))),
    Q(nettoyage.GROUPE_TAPIS, "Vis des appuis des tasseaux dans le châssis",
      "VIS-BOIS-ACIER-5.5x60", vis_des_appuis(1)),
    Q(nettoyage.GROUPE_TAPIS, "Vis du second appui dans le premier",
      "VIS-INOX-5x60", vis_des_appuis(2)),
    Q(nettoyage.GROUPE_TAPIS, "Vis des tasseaux dans le châssis (2 chacun)",
      "VIS-BOIS-ACIER-5.5x60", _fois(2, _n("Tasseau de bac"))),
    Q(nettoyage.GROUPE_TAPIS, "Agrafes de la membrane sur les rives (tous les 10 cm)",
      "AGRAFES-INOX-140", AGRAFES),
    Q(nettoyage.GROUPE_TAPIS, "Vis des paliers (2 chacun) et de leurs cales (2 dehors, 1 au fond)",
      "VIS-INOX-6x100", _somme(_fois(2, _n("Palier")), vis_des_cales)),
    Q(nettoyage.GROUPE_TAPIS, "Axes des rouleaux (2 par rouleau)",
      "AXE-INOX-20", _fois(2, _n("Rouleau du fond", "Rouleau extérieur"))),
    Q(nettoyage.GROUPE_TAPIS, "Tiges des tendeurs", "TIGE-FILETEE-M10", _n("Tendeur à vis")),
    Q(nettoyage.GROUPE_TAPIS, "Écrous des tendeurs (2 par tige)",
      "INOX-ECROU-M10", _fois(2, _n("Tendeur à vis"))),
    Q(nettoyage.GROUPE_TAPIS, "Rondelles des tendeurs (2 par tige)",
      "INOX-RONDELLE-M10", _fois(2, _n("Tendeur à vis"))),
    Q(nettoyage.GROUPE_TAPIS, "Équerres qui retiennent le moteur",
      "EQUERRE-40x60x60", _fois(2, _n("Motoréducteur du tapis"))),
    Q(nettoyage.GROUPE_TAPIS, "Vis des pattes du moteur",
      "INOX-TH-M6x20", _fois(2, _n("Motoréducteur du tapis"))),
    Q(nettoyage.GROUPE_TAPIS, "Écrous des pattes du moteur",
      "INOX-ECROU-FREIN-M6", _fois(2, _n("Motoréducteur du tapis"))),
    Q(nettoyage.GROUPE_TAPIS, "Cornières des racleurs", "CORNIERE-INOX-40x40x4", _metres("Racleur")),
    Q(nettoyage.GROUPE_TAPIS, "Charnières des racleurs (2 chacun)",
      "CHARNIERE-INOX-40", _fois(2, _n("Racleur"))),
    Q(nettoyage.GROUPE_TAPIS, "Ressorts des racleurs (2 chacun)",
      "RESSORT-TRACTION-10", _fois(2, _n("Racleur"))),
    Q(nettoyage.GROUPE_TAPIS, "Vis des cornières (tous les 20 cm) et des charnières",
      "INOX-TH-M4x25", BOULONS_RACLEUR),
    Q(nettoyage.GROUPE_TAPIS, "Écrous des cornières et des charnières",
      "INOX-ECROU-FREIN-M4", BOULONS_RACLEUR),
    Q(nettoyage.GROUPE_TAPIS, "Vis du fond (bout bas des tasseaux), des charnières et des ressorts "
      "(6 par racleur), des équerres du moteur (4)",
      "VIS-INOX-4x30", _somme(vis_du_fond("VIS-INOX-4x30"), _fois(6, _n("Racleur")),
                              _fois(4, _n("Motoréducteur du tapis")))),
    Q(nettoyage.GROUPE_TAPIS, "Aimant du capteur", "AIMANT-10x3", _n("Capteur de rotation")),
    Q(nettoyage.GROUPE_BACS, "Équerres des traverses (une par bout)",
      "EQUERRE-40x60x60", _fois(2, _n("Traverse de berceau"))),
    Q(nettoyage.GROUPE_BACS, "Boulons des équerres à travers les bras (un par bras et par file de traverses)",
      "INOX-TH-M8x80", boulons_des_bras),
    Q(nettoyage.GROUPE_BACS, "Boulons des équerres à travers les traverses",
      "INOX-TH-M8x50", _fois(2, _n("Traverse de berceau"))),
    Q(nettoyage.GROUPE_BACS, "Écrous des équerres",
      "INOX-ECROU-FREIN-M8", _somme(_fois(2, _n("Traverse de berceau")), boulons_des_bras)),
    Q(nettoyage.GROUPE_BACS, "Rondelles des équerres (2 par boulon)",
      "INOX-RONDELLE-M8", _fois(2, _somme(_fois(2, _n("Traverse de berceau")), boulons_des_bras))),
    Q(nettoyage.GROUPE_BACS, "Vis des glissières sur les traverses",
      "VIS-AUTOFOREUSE-4.8x19", _fois(2, _n("Glissière de bac à fientes"))),
    Q(nettoyage.GROUPE_BACS, "Rubans des filetages de la vanne 3 voies",
      "RUBAN-PTFE", _n("Vanne 3 voies motorisée")),
    Q(nettoyage.GROUPE_BACS, "Embouts des sorties de la vanne 3 voies",
      "EMBOUT-PVC-40-M33x42", _n("Drain d’épandage")),
    Q(nettoyage.GROUPE_BACS, "Tronçons de tube entre embout et réduction",
      "TUBE-PVC-40", _n("Drain d’épandage")),
    Q(nettoyage.GROUPE_BACS, "Réductions vers les drains",
      "REDUCTION-PVC-80-40", _n("Drain d’épandage")),
    Q(nettoyage.GROUPE_BACS, "Manchons des drains", "MANCHON-PVC-80", _n("Drain d’épandage")),
    Q(nettoyage.GROUPE_BACS, "Colle des raccords PVC",
      "COLLE-PVC-RIGIDE", _n("Vanne 3 voies motorisée")),
    Q(nettoyage.GROUPE_BACS, "Vis des déflecteurs sur les grilles (2 par pied)",
      "INOX-TH-M4x25", boulons_des_deflecteurs),
    Q(nettoyage.GROUPE_BACS, "Écrous des déflecteurs",
      "INOX-ECROU-FREIN-M4", boulons_des_deflecteurs),
    Q(nettoyage.GROUPE_BACS, "Colliers des chaussettes",
      "COLLIER-INOX-90-110", _n("Chaussette filtrante")),
    Q(nettoyage.GROUPE_LAVAGE, "Colle du coffret", "COLLE-PVC-RIGIDE", _n("Coffret de la nourrice")),
    Q(nettoyage.GROUPE_LAVAGE, "Joint de la porte du coffret",
      "JOINT-EPDM-15x5", _n("Coffret de la nourrice")),
    Q(nettoyage.GROUPE_LAVAGE, "Charnières de la porte du coffret",
      "CHARNIERE-INOX-40", _fois(2, _n("Coffret de la nourrice"))),
    Q(nettoyage.GROUPE_LAVAGE, "Fermetures de la porte du coffret",
      "GRENOUILLERE-INOX-90", _fois(2, _n("Coffret de la nourrice"))),
    Q(nettoyage.GROUPE_LAVAGE, "Vis des charnières (8), des grenouillères (8) et des équerres (2 chacune)",
      "INOX-TH-M4x25", _somme(_fois(20, _n("Coffret de la nourrice")), _fois(2, _n("Support des lignes")))),
    Q(nettoyage.GROUPE_LAVAGE, "Écrous des charnières, des grenouillères et des équerres",
      "INOX-ECROU-FREIN-M4", _somme(_fois(20, _n("Coffret de la nourrice")), _fois(2, _n("Support des lignes")))),
    Q(nettoyage.GROUPE_LAVAGE, "Presse-étoupes du coffret (l’arrivée et chaque ligne)",
      "PRESSE-ETOUPE-M40", _n("Coffret de la nourrice", "Raccord de la vanne")),
    Q(nettoyage.GROUPE_LAVAGE, "Équerres du coffret (2) et des supports des lignes sur le pignon",
      "EQUERRE-40x60x60", _somme(_fois(2, _n("Coffret de la nourrice")), _n("Support des lignes"))),
    Q(nettoyage.GROUPE_LAVAGE, "Vis des équerres dans l’ossature (2 chacune)",
      "VIS-INOX-6x100", _fois(2, _somme(_fois(2, _n("Coffret de la nourrice")), _n("Support des lignes")))),
    Q(nettoyage.GROUPE_LAVAGE, "Raccord de l’arrivée sur le réducteur",
      "RACCORD-PE-25-M34", _n("Arrivée de la nourrice")),
    Q(nettoyage.GROUPE_LAVAGE, "Bouchon de l’arrivée, en attente du coffret technique",
      "BOUCHON-PE-25", _n("Arrivée de la nourrice")),
    Q(nettoyage.GROUPE_LAVAGE, "Ruban des filetages", "RUBAN-PTFE", _fois(2, _n("Nourrice"))),
    Q(nettoyage.GROUPE_LAVAGE, "Tés du manomètre et de la purge",
      "TE-LAITON-34-12", _fois(2, _n("Nourrice"))),
    Q(nettoyage.GROUPE_LAVAGE, "Coude du second départ", "COUDE-LAITON-34", _n("Nourrice")),
    Q(nettoyage.GROUPE_LAVAGE, "Mamelon entre les deux départs",
      "MAMELON-LAITON-34x60", _n("Nourrice")),
    Q(nettoyage.GROUPE_LAVAGE, "Mamelons de la colonne (3) et sous chaque vanne",
      "MAMELON-LAITON-34", _somme(_fois(3, _n("Nourrice")), _n("Vanne à bille motorisée"))),
    Q(nettoyage.GROUPE_LAVAGE, "Colliers de la nourrice sur sa plaque",
      "COLLIER-ISO-33", _fois(2, _n("Nourrice"))),
    Q(nettoyage.GROUPE_LAVAGE, "Boulons des colliers de la nourrice",
      "INOX-TH-M8x50", _fois(2, _n("Nourrice"))),
    Q(nettoyage.GROUPE_LAVAGE, "Rondelles des colliers de la nourrice (2 par boulon)",
      "INOX-RONDELLE-M8", _fois(4, _n("Nourrice"))),
    Q(nettoyage.GROUPE_LAVAGE, "Écrous des boulons des colliers, contre la plaque",
      "INOX-ECROU-FREIN-M8", _fois(2, _n("Nourrice"))),
    Q(nettoyage.GROUPE_LAVAGE, "Réduction du manomètre", "REDUCTION-LAITON-12-14", _n("Manomètre")),
    Q(nettoyage.GROUPE_LAVAGE, "Servomoteurs des vannes de zone",
      "SERVOMOTEUR-24V-S90", _n("Vanne à bille motorisée")),
    Q(nettoyage.GROUPE_LAVAGE, "Câbles des servomoteurs",
      "CABLE-M12-5", _n("Vanne à bille motorisée")),
    Q(nettoyage.GROUPE_LAVAGE, "Colliers des lignes (tous les 60 cm au plus, et sur les supports)",
      "COLLIER-PE-25", lambda pieces: len(nettoyage.colliers(pieces))),
    Q(nettoyage.GROUPE_LAVAGE, "Vis des colliers des lignes",
      "VIS-INOX-4x30", lambda pieces: len(nettoyage.colliers(pieces))),
    Q("Isolation et doublage", "Vis inox des lames PVC (2 tous les 60 cm)",
      "VIS-INOX-4x30", _fois(2, _par(600, "Lame PVC alvéolaire", plus=1))),
    Q("Isolation et doublage", "Mastic sanitaire des profils d’angle (1 cartouche par 5 m)",
      "MASTIC-SANITAIRE", lambda pieces: math.ceil(_metres("Profil d’angle PVC")(pieces) / 5)),
    Q("Isolation et doublage", "Mousse colle des joints d’isolant",
      "MOUSSE-PU", lambda pieces: max(1, math.ceil(_n("Isolant XPS 30 mm")(pieces) / 15))),
    Q("Bardage", "Vis inox des lames (2 à chaque tasseau, tous les 60 cm)",
      "VIS-BARDAGE-4x50", _fois(2, _par(600, "Lame de bardage", plus=1))),
    Q("Bardage", "Vis des tasseaux (tous les 60 cm)",
      "VIS-6x80", _par(600, "Tasseau", plus=1)),
    Q("Toit", "Vis autoforeuses à cavalier (3 par panneau et par panne)",
      "VIS-SANDWICH-6x120", _fois(3, _croisements)),
    Q("Toit", "Équerres des pannes (2 par about)",
      "EQUERRE-90", _places("EQUERRE-90")),
    Q("Toit", "Vis des équerres (10 par équerre) et closoirs",
      "VIS-CONNECTEUR-5x40", _somme(_fois(10, _places("EQUERRE-90")),
                                    _fois(4, _n("Closoir de pignon")))),
    Q("Toit", "Bandes de rive des pignons", "BANDE-RIVE", _premier("Panneau sandwich", 2)),
    Q("Toit", "Closoirs mousse en haut et en bas des panneaux",
      "CLOSOIR-MOUSSE", _fois(2, _n("Panneau sandwich"))),
    Q("Ouvertures", "Vis des bâtis et cadres (8 par cadre)",
      "VIS-6x120", _fois(8, _n("Bâti de porte de service", "Cadre de fenêtre"))),
    # La visserie de la porte, tire-fonds de sa fixation compris, est dans son prix.
    Q(portes.GROUPE, "Vis du cadre de la porte des poules (2 par angle, 2 par côté)",
      "VIS-INOX-5x60", _fois(16, _n("Cadre de porte des poules"))),
    Q(portes.GROUPE, "Vis en biais des cadres des trappes (2 par bout de traverse, 2 en tête de montant)",
      "VIS-INOX-6x100", _somme(_fois(4, _n("Traverse du cadre de trappe")),
                               _fois(2, _n("Montant du cadre de trappe")))),
    Q("Ouvertures", "Agrafes inox des grillages de fenêtre et de ventilation",
      "AGRAFES-INOX", lambda pieces: 1),
    Q("Aménagement", "Supports de perchoirs (2 par perchoir)",
      "SUPPORT-PERCHOIR", _fois(2, _n("Perchoir"))),
    Q("Aménagement", "Vis des nids et des supports (4 par pièce)",
      "VIS-6x80", _fois(4, _n("Nid roulant", "Perchoir"))),
    Q("Charpente du préau", "Pieds de poteau en U (1 par poteau)",
      "PIED-POTEAU-U120", _places("PIED-POTEAU-U120")),
    Q("Charpente du préau",
      "Boulons des pieds de poteau (2 par poteau), des jambes de force (2) et des écharpes (3)",
      "BOULON-M12x160", _places("BOULON-M12x160")),
    Q("Charpente du préau", "Boulons des sablières sur les poteaux (2 par poteau)",
      "BOULON-M12x200", _places("BOULON-M12x200")),
    Q("Charpente du préau", "Étriers des chevrons sur la sablière arrière",
      "ETRIER-63x175", _places("ETRIER-63x175")),
    Q("Charpente du préau", "Équerres des chevrons sur la sablière avant",
      "EQUERRE-90", _places("EQUERRE-90")),
    Q("Charpente du préau", "Vis des étriers et équerres (12 par connecteur)",
      "VIS-CONNECTEUR-5x40", _fois(12, _somme(_places("ETRIER-63x175"),
                                              _places("EQUERRE-90")))),
    Q("Charpente du préau", "Vis des entretoises (4 par entretoise)",
      "VIS-6x120", _fois(4, _n("Entretoise de chevrons"))),
    Q("Couverture du préau", "Vis inox des profils à capot (tous les 40 cm)",
      "VIS-INOX-6x100", _par(400, "Profil à capot", plus=1)),
    Q("Couverture du préau", "Obturation des alvéoles (bande et profil en U, haut et bas)",
      "OBTURATION-POLYCARBONATE",
      lambda pieces: 2 * sum(largeur_mm(p.section) for p in pieces
                             if p.designation == "Plaque de polycarbonate") / 1000),
    Q("Clôture du préau", "Vis des lisses (2 par about)",
      "VIS-6x120", _fois(4, _n("Lisse de clôture"))),
    Q("Grillage et filet", "Agrafes du grillage sur les lisses (30 par mètre)",
      "AGRAFES-GRILLAGE", _metres("Grillage de clôture", k=30)),
    Q("Grillage et filet", "Attaches du filet (4 par mètre)",
      "ATTACHES-FILET", _metres("Filet", k=4)),
    Q("Grillage et filet", "Agrafes de sol de la jupe (tous les 50 cm)",
      "AGRAFES-SOL", _par(500, "Jupe anti-renard")),
    Q("Grillage et filet", "Anneaux entre jupe et grillage (5 par mètre)",
      "ANNEAUX-AGRAFAGE", _metres("Jupe anti-renard", k=5)),
    Q("Accès", "Pieds de poteau en U (1 par poteau de palier)",
      "PIED-POTEAU-U90", _places("PIED-POTEAU-U90")),
    Q("Accès", "Boulons des pieds de poteau, sommiers et montants",
      "BOULON-M10x120", _places("BOULON-M10x120")),
    Q("Accès", "Sabots des solives (2 par solive)",
      "SABOT-45x145", _places("SABOT-45x145")),
    Q("Accès", "Vis des sabots (12 par sabot)",
      "VIS-CONNECTEUR-5x40", _fois(12, _places("SABOT-45x145"))),
    Q("Accès", "Vis inox du platelage, du plateau et des tasseaux de la Rampe",
      "VIS-INOX-5x60", _somme(_fois(8, _n("Lame de platelage")),
                              _fois(2, _par(300, "Longeron de rampe")),
                              _fois(2, _n("Tasseau de rampe")))),
    Q("Accès", "Vis des marches, lisses et mains courantes (4 par pièce)",
      "VIS-6x80", _fois(4, _n("Marche d’escalier de meunier", "Lisse de garde-corps",
                              "Main courante de palier"))),
    Q("Console du pignon technique", "Boulons des bras sur les poteaux (2 par bras)",
      "BOULON-M12x100", _fois(2, _n("Bras de console"))),
    Q("Console du pignon technique", "Boulons des rehausses du plateau sur les bras (2 par rehausse)",
      "BOULON-M12x200", _fois(2, _n("Rehausse du plateau"))),
    Q("Console du pignon technique", "Agrafes du caillebotis sur les rehausses (4 par rehausse)",
      "AGRAFE-CAILLEBOTIS", _fois(4, _n("Rehausse du plateau"))),
]


# --- Outils ---------------------------------------------------------------

# (sous-ensemble, usage, référence). Un outil n’est compté qu’au premier
# sous-ensemble du modèle qui le demande.
REGLES_OUTILS: list[tuple[str, str, str]] = [
    ("Châssis", "Couper les tubes et cornières", "MEULEUSE-125"),
    ("Châssis", "Disques à tronçonner l’acier", "DISQUES-METAL"),
    ("Châssis", "Percer l’acier", "PERCEUSE-PERCUSSION"),
    ("Châssis", "Forets acier", "FORETS-HSS"),
    ("Châssis", "Serrer les boulons M10 et M12", "CLES-CLIQUET"),
    ("Pieux", "Visser les pieux", "LOCATION-VISSEUSE-PIEUX"),
    ("Pieux", "Implanter et mettre de niveau", "NIVEAU-LASER"),
    ("Ossature", "Débiter le bois", "SCIE-CIRCULAIRE"),
    ("Ossature", "Visser", "VISSEUSE-18V"),
    ("Ossature", "Tracer d’équerre", "EQUERRE-CHARPENTIER"),
    ("Ossature", "Mesurer", "METRE-RUBAN"),
    ("Ossature", "Tenir les pièces", "SERRE-JOINTS"),
    ("Isolation et doublage", "Couper l’isolant et le PVC", "CUTTER"),
    ("Isolation et doublage", "Poser le mastic et la mousse", "PISTOLET-MASTIC"),
    ("Bardage", "Couper les lames à longueur", "SCIE-ONGLET"),
    ("Toit", "Couper les panneaux sandwich", "LAME-SANDWICH"),
    ("Toit", "Travailler en hauteur", "LOCATION-ECHAFAUDAGE"),
    ("Charpente du préau", "Travailler en hauteur", "LOCATION-ECHAFAUDAGE"),
    ("Grillage et filet", "Couper le grillage", "PINCE-COUPANTE"),
    ("Grillage et filet", "Tendre le grillage", "TENDEUR-GRILLAGE"),
    ("Grillage et filet", "Poser les anneaux d’agrafage", "PINCE-ANNEAUX"),
    (portes.GROUPE, "Monter les portes Thyra (une fois pour toutes les portes)", portes.OUTILLAGE),
]


def _ligne_comptee(categorie: str, groupe: str, designation: str, besoin: float,
                   reference: str, prix: dict[str, Article]) -> Ligne:
    article = prix.get(reference)
    besoin = round(besoin, 3)
    quantite = math.ceil(besoin)
    if article is not None:
        mesure = article.mesure
        achat = math.ceil(round(besoin / article.conditionnement, 6))
    else:
        mesure, achat = "", None
    return Ligne(categorie, groupe, designation, "", "", None, quantite, mesure,
                 besoin, reference, article, achat, _lien(reference))


def _quincaillerie(modele: Modele, prix: dict[str, Article],
                   regles: Iterable[RegleQuincaillerie]) -> list[Ligne]:
    """Une ligne par sous-ensemble et par référence : les besoins d’une même
    référence s’additionnent avant d’arrondir à l’unité d’achat."""
    besoins: dict[tuple[str, str], tuple[list[str], float]] = {}
    for groupe in modele.groupes():
        pieces = modele.groupe(groupe) + modele.quincaillerie(groupe)
        for r in regles:
            if r.groupe != groupe:
                continue
            besoin = r.compte(pieces)
            if besoin > 0:
                usages, total = besoins.get((groupe, r.reference), ([], 0))
                besoins[(groupe, r.reference)] = (usages + [r.designation], total + besoin)
    return [_ligne_comptee(QUINCAILLERIE, groupe, ", ".join(usages), besoin, reference, prix)
            for (groupe, reference), (usages, besoin) in besoins.items()]


def _outils(modele: Modele, prix: dict[str, Article]) -> list[Ligne]:
    lignes, vus = [], set()
    for groupe in modele.groupes():
        for g, usage, reference in REGLES_OUTILS:
            if g == groupe and reference not in vus:
                vus.add(reference)
                lignes.append(_ligne_comptee(OUTILS, groupe, usage, 1, reference, prix))
    return lignes


def chiffrer(modele: Modele, prix: dict[str, Article],
             regles_debit: list[RegleDebit] | None = None) -> Chiffrage:
    """La liste des pièces chiffrée du modèle, au prix de la table ; les portes
    Thyra et leur outillage, au prix de leur fiche (portes.articles)."""
    prix = {**prix, **portes.articles()}
    lignes = (_debit(modele, prix, REGLES_DEBIT if regles_debit is None else regles_debit)
              + _quincaillerie(modele, prix, REGLES_QUINCAILLERIE)
              + _outils(modele, prix))
    return Chiffrage(tuple(sorted(lignes, key=lambda l: RUBRIQUES.index(l.rubrique))))


# --- CSV -------------------------------------------------------------------

COLONNES = [
    "categorie", "groupe", "designation", "section", "materiau",
    "longueur_mm", "quantite", "mesure", "besoin", "reference", "article",
    "quantite_achat", "unite_achat", "prix_unitaire_eur", "montant_eur",
    "date_releve", "type_fournisseur", "lien",
]
SANS_PRIX = "sans prix"


def nombre(x: float | None, decimales: int = 2) -> str:
    if x is None:
        return ""
    if decimales == 0 or float(x).is_integer():
        return str(int(round(x)))
    return f"{x:.{decimales}f}".replace(".", ",")


def euros(x: float) -> str:
    return f"{x:.2f}".replace(".", ",")


_SYMBOLES = ("m", "m²")  # unités de mesure : invariables


def unite_accordee(unite: str, quantite: float) -> str:
    """L’unité d’achat accordée à sa quantité : « 19 pièces », « 2 boîtes de
    100 », « 3 jeux » ; un symbole (m, m²) ne s’accorde pas."""
    if quantite <= 1 or unite in _SYMBOLES or not unite:
        return unite
    nom, _, suite = unite.partition(" ")
    if not nom.endswith(("s", "x", "z")):
        nom += "x" if nom.endswith(("au", "eu")) else "s"
    return f"{nom} {suite}" if suite else nom


def csv_chiffrage(chiffrage: Chiffrage) -> str:
    """La liste chiffrée, séparateur « ; », décimales à la virgule : une ligne
    par débit, quincaillerie et outil, rangée par rubrique (la colonne
    « categorie » porte la rubrique : Débit, Quincaillerie, Nettoyage, Portes, Outils),
    puis un sous-total par rubrique et le
    total, daté du relevé le plus ancien. Une ligne sans prix porte
    « sans prix » au lieu d’un montant ; le total se dit alors partiel."""
    sortie = io.StringIO()
    ecrivain = csv.writer(sortie, delimiter=";", lineterminator="\n")
    ecrivain.writerow(COLONNES)
    for l in chiffrage.lignes:
        a = l.article
        ecrivain.writerow([
            l.rubrique, l.groupe, l.designation, l.section, l.materiau,
            "" if l.longueur_mm is None else l.longueur_mm, l.quantite, l.mesure,
            nombre(l.besoin, 0 if l.mesure == "u" else 2), l.reference,
            a.article if a else "", nombre(l.quantite_achat),
            unite_accordee(a.unite_achat, l.quantite_achat) if a else "", euros(a.prix_unitaire) if a else "",
            SANS_PRIX if l.montant is None else euros(l.montant),
            a.date_releve.isoformat() if a else "", a.type_fournisseur if a else "", l.lien,
        ])
    vide = [""] * (len(COLONNES) - 3)
    for rubrique, montant in chiffrage.sous_totaux.items():
        ligne = ["Sous-total", "", rubrique, *vide]
        ligne[COLONNES.index("montant_eur")] = euros(montant)
        ecrivain.writerow(ligne)
    manquants = len(chiffrage.sans_prix)
    titre = "Total" if not manquants else (
        f"Total partiel : {manquants} ligne{'s' if manquants > 1 else ''} {SANS_PRIX}"
    )
    ligne = ["Total", "", titre, *vide]
    ligne[COLONNES.index("montant_eur")] = euros(chiffrage.total)
    date = chiffrage.date_releve
    ligne[COLONNES.index("date_releve")] = date.isoformat() if date else ""
    ecrivain.writerow(ligne)
    return sortie.getvalue()
