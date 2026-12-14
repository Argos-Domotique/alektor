"""Les étapes de montage : l’ordre du chantier, des pieux aux accès.

Chaque étape pose un ou plusieurs groupes de pièces, après ce qui les porte ;
un groupe se pose en une seule étape. Ainsi le Nettoyage, en trois blocs
(ticket #37) : les bacs à fientes et le filtre sur la console, le tapis et les
bacs de rétention dans le plénum, puis le Lavage une fois le préau clos. Les
Réservations n’ont pas d’étape : on ne les pose pas, on les prévoit (la vue 3D
les montre ou les masque avec leur seule case).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from alektor import nettoyage, portes, reservations
from alektor.modele import Modele
from alektor.piece import Piece


@dataclass(frozen=True)
class Etape:
    numero: int  # à partir de 1, dans l’ordre du chantier
    nom: str
    phrase: str  # ce qu’on fait à cette étape, et pourquoi à ce moment
    groupes: tuple[str, ...]  # les groupes de pièces posés à cette étape


def _etapes(*definitions: tuple) -> tuple[Etape, ...]:
    return tuple(Etape(i, *definition) for i, definition in enumerate(definitions, start=1))


ETAPES = _etapes(
    ("Pieux",
     "Visser tous les pieux, ceux de l’abri, du préau et des paliers, et les régler "
     "de niveau : sans fosse ni dalle, rien d’autre ne touche le terrain.",
     ("Pieux",)),
    ("Châssis",
     "Boulonner le châssis acier galvanisé sur les pieux de l’abri : son dessus est "
     "la cote du plancher, au-dessus de la PHE.",
     ("Châssis",)),
    ("Console",
     "Fixer la console du pignon technique en prolongement du châssis : elle portera "
     "le coffret technique sur son plateau rehaussé, les bacs à fientes et le filtre.",
     ("Console du pignon technique",)),
    ("Nettoyage sur la console",
     "Boulonner les traverses du berceau entre les bras, y fixer les glissières, y "
     "poser les bacs à fientes et leur capot fendu ; poser le collecteur sur les bras, la vanne 3 voies dessous "
     "et le départ des deux drains, les chaussettes et les grilles avec leurs déflecteurs.",
     (nettoyage.GROUPE_BACS,)),
    ("Lisses d’appui",
     "Boulonner les lisses d’appui sur le châssis : elles bordent les travées du "
     "plénum où courent les bandes du tapis.",
     ("Lisses d’appui",)),
    ("Nettoyage du plénum",
     "Visser l’appui des tasseaux contre la dernière traverse ; poser dans chaque "
     "travée les tasseaux, le fond, les rives et la membrane du bac de rétention, puis les rouleaux, les bandes, les racleurs, le moteur et le "
     "capteur : le plénum est encore ouvert par-dessus.",
     (nettoyage.GROUPE_TAPIS,)),
    ("Lambourdes et caillebotis",
     "Poser les lisses de rive et les lambourdes au-dessus du tapis, puis le "
     "caillebotis.",
     ("Plancher",)),
    ("Ossature",
     "Monter et boulonner les murs à ossature bois sur le châssis, avec les linteaux "
     "des ouvertures et les lisses rampantes des pignons.",
     ("Ossature",)),
    ("Isolation et doublage",
     "Glisser l’isolant XPS entre les montants et doubler l’intérieur de lames de PVC "
     "alvéolaire, lisses et lavables.",
     ("Isolation et doublage",)),
    ("Bardage",
     "Clouer les tasseaux sur l’ossature puis les lames de bardage : la lame d’air "
     "derrière le bardage ventile les murs.",
     ("Bardage",)),
    ("Toit",
     "Poser les pannes sur les pignons, puis les panneaux sandwich et leurs closoirs : "
     "l’abri est hors d’eau.",
     ("Toit",)),
    ("Ouvertures",
     "Poser la porte de service, la fenêtre grillagée et les grilles et volets de "
     "ventilation dans les baies laissées par l’ossature.",
     ("Ouvertures",)),
    ("Aménagement",
     "Installer les nids roulants et les perchoirs au-dessus du tapis, une fois "
     "l’abri fermé.",
     ("Aménagement",)),
    ("Charpente du préau",
     "Dresser les poteaux du préau sur leurs pieux, les sablières, les chevrons, les "
     "jambes de force et les écharpes : le préau ne touche pas l’abri.",
     ("Charpente du préau",)),
    ("Couverture du préau",
     "Visser les plaques de polycarbonate opale sur les chevrons avec leurs profils à "
     "capot, pente de 8° vers les parcs.",
     ("Couverture du préau",)),
    ("Clôture du préau",
     "Fixer les lisses de clôture entre les poteaux, interrompues à la place des trappes "
     "de parc, et le portillon.",
     ("Clôture du préau",)),
    ("Portes",
     "Porte des poules : poser son cadre dans sa baie, seuil à 5 cm du sol, puis y fixer "
     "la porte Thyra assemblée sur l’établi, côté intérieur de l’abri, vantail rangé vers la "
     "porte de service, ses tire-fonds dans l’ossature à travers le doublage. Trappes de "
     "parc : visser le cadre de chacune entre les lisses basses et sous celle du milieu, "
     "puis y fixer la porte côté préau, vantail rangé vers l’abri. Le grillage s’agrafe "
     "ensuite sur ces cadres, côté parc.",
     (portes.GROUPE,)),
    ("Grillage et filet",
     "Agrafer le grillage sur les lisses, tendre le filet jusqu’au toit et poser la "
     "jupe anti-renard à plat : le préau est fermé aux prédateurs.",
     ("Grillage et filet",)),
    ("Lavage",
     "Fixer le coffret de la nourrice debout sur le pignon technique, dans son "
     "angle arrière, porte vers l’arrière, y monter la nourrice et laisser "
     "son arrivée d’eau en attente dessous, bouchée ; monter les deux lignes de lavage "
     "depuis leur vanne, droit contre le pignon, par leur passage près de "
     "l’angle arrière, puis contre le doublage au-dessus de la hauteur de "
     "circulation ; y visser les tés, les "
     "adaptateurs et les buses tournées vers le bas, régler chaque buse en "
     "demi-cercle, puis le réducteur au manomètre.",
     (nettoyage.GROUPE_LAVAGE,)),
    ("Accès",
     "Poser la rampe des poules face à leur porte, puis le palier de la porte de "
     "service sur ses poteaux et l’escalier de meunier.",
     ("Accès",)),
)

_PAR_GROUPE = {groupe: e for e in ETAPES for groupe in e.groupes}


def etape(piece: Piece) -> Etape | None:
    """L’étape où la pièce est posée ; aucune pour une Réservation ; celle de
    son sous-ensemble pour la quincaillerie dessinée. Un groupe
    sans étape est refusé : un nouveau groupe doit être rangé dans ETAPES."""
    if piece.groupe == reservations.GROUPE:
        return None
    if piece.fixation is not None:
        # La quincaillerie se pose avec ce qu’elle fixe.
        return _PAR_GROUPE[piece.fixation.sous_ensemble]
    if piece.groupe in _PAR_GROUPE:
        return _PAR_GROUPE[piece.groupe]
    raise KeyError(f"groupe sans étape de montage : {piece.groupe!r} "
                   f"({piece.nom}) ; le ranger dans etapes.ETAPES")


def par_etape(modele: Modele) -> list[dict]:
    """Les étapes telles que la vue 3D les affiche : numéro, nom, phrase et la
    liste de leurs pièces (une ligne par pièce identique, avec sa quantité)."""
    comptes = {e.numero: Counter() for e in ETAPES}
    for piece in modele.pieces:
        e = etape(piece)
        if e is not None:
            comptes[e.numero][(piece.designation, piece.section, piece.longueur_mm)] += 1
    return [{
        "numero": e.numero,
        "nom": e.nom,
        "phrase": e.phrase,
        "pieces": [
            {"designation": d, "section": s, "longueur_mm": l, "quantite": q}
            for (d, s, l), q in sorted(comptes[e.numero].items(),
                                       key=lambda c: (c[0][0], c[0][1], -c[0][2]))
        ],
    } for e in ETAPES]
