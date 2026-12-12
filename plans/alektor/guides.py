"""Les guides de montage du nettoyage (ticket #45), à la manière d’une notice de
meuble en kit, pour quelqu’un qui n’y connaît rien.

Un guide monte un bloc du nettoyage (un groupe de la vue 3D, posé à une étape
du chantier) en **sous-étapes** numérotées, dans l’ordre du montage. Chaque
sous-étape dit :

- les **pièces** qu’elle pose (ou, pour un réglage, celles qu’elle règle), avec
  leur **repère**, le numéro de leur désignation dans la liste des pièces du
  bloc ;
- la **quincaillerie** : par référence de plans/prix.csv, comptée par les
  mêmes règles que la liste chiffrée (la somme des sous-étapes est la ligne
  du chiffrage), ou fournie avec une pièce ;
- les **outils**, les **consignes** dans l’ordre, et le **réglage** qui dit
  quand c’est bon ;
- une **vue** : l’axonométrie zoomée sur l’assemblage (pièces découpées dans
  un cadre), lignes cachées retirées par TechDraw comme les planches ; ce que
  la sous-étape pose en orange, ce qui est déjà posé en gris, et un repère
  numéroté relié à chaque pièce posée.

Ce format est celui des trois blocs du nettoyage : le Tapis et les bacs de
rétention (TAPIS), les Bacs à fientes et le filtre de la console (BACS, ticket
#46) et le Lavage (LAVAGE, ticket #48 : la nourrice dans son coffret, les
lignes et les buses). Les guides s’écrivent en JSON (lu par la page
du site) et en SVG, déterministes, régénérés avec les autres livrables et
comparés par la CI : ils se fusionneront dans le guide complet de la
construction (`guide-montage`).
"""

from __future__ import annotations

import json
import math
from collections import Counter
from dataclasses import dataclass
from typing import Callable

import FreeCAD
import Part

from alektor import abri, etapes, nettoyage, pignon
from alektor.chiffrage import BOULONS_RACLEUR, _metres, _n, _par, reference_debit
from alektor.dessin import projeter
from alektor.illustrations import _n as _nombre
from alektor.modele import Modele
from alektor.piece import Piece
from alektor.prix import table_versionnee
from alektor.produits import A_MESURER, Produit, produits_versionnes

V = FreeCAD.Vector

# L’observateur, comme pour les dessins des pièces : devant (côté façade), à
# gauche (côté pignon technique) et au-dessus ; ou à droite, côté fond.
COTE_PIGNON = (-1.0, -1.4, 1.0)
COTE_FOND = (1.0, -1.4, 1.0)

LARGEUR_MAX = 640  # px
HAUTEUR_MAX = 400
MARGE = 44  # autour du dessin : la place des repères
RAYON = 11  # d’un repère
ECART = 6  # entre deux repères
DIAGONALE = 2000.0  # mm : les formes sont agrandies jusque-là (voir illustrations)
TOLERANCE = 2.5  # mm : un trait de l’ensemble sur un trait de la pièce seule
TRAIT_POSE = "#d9480f"  # les couleurs de la notice de Thyra : orange, ce qu’on pose
TRAIT_DEJA = "#aab5bf"
COULEUR_REPERE = "#7048e8"

Compte = Callable[[list[Piece]], float]


@dataclass(frozen=True)
class Vue:
    """La vue d’une sous-étape. Un nom qui finit par une espace est un préfixe
    (toutes les pièces dont le nom commence ainsi), sinon le nom exact d’une
    pièce. `montrees` sont dessinées en orange et repérées, `contexte` en
    gris ; tout est découpé dans la boîte des pièces du `cadre`,
    agrandie de `marge` mm (le zoom)."""

    montrees: tuple[str, ...]
    contexte: tuple[str, ...] = ()
    cadre: tuple[str, ...] = ()
    marge: float = 300.0
    direction: tuple[float, float, float] = COTE_PIGNON


@dataclass(frozen=True)
class Quincaillerie:
    """`reference` : la référence de prix.csv, comptée par la liste chiffrée,
    dont produits.csv dit le produit réel ; None pour ce qui s’achète avec une
    pièce du guide, que nomme `fournie_avec` (sa désignation)."""

    article: str
    reference: str | None
    compte: Compte
    fournie_avec: str = ""


@dataclass(frozen=True)
class SousEtape:
    titre: str
    consignes: tuple[str, ...]  # gabarits : {cote} vient de cotes()
    pieces: tuple[str, ...]  # noms ou préfixes, toutes bandes comprises
    outils: tuple[str, ...]
    reglage: str
    vue: Vue
    quincaillerie: tuple[Quincaillerie, ...] = ()
    pose: bool = True  # False : un réglage, qui ne pose rien de nouveau


@dataclass(frozen=True)
class Guide:
    bloc: str  # le groupe de la vue 3D
    fichier: str  # le JSON, sous docs-site/static/plans/
    prefixe: str  # des vues : <prefixe>-<nn>.svg
    titre: str
    introduction: str  # gabarit, comme les consignes ; {etape} est le nom de l’étape
    sous_etapes: tuple[SousEtape, ...]
    cotes: Callable[[Modele], dict[str, object]]  # les cotes que citent les gabarits


def pieces(modele: Modele, noms: tuple[str, ...]) -> list[Piece]:
    """Les pièces nommées ; KeyError si un nom n’est pas dans le modèle."""
    choisies = []
    for nom in noms:
        if nom.endswith(" "):
            trouvees = [p for p in modele.pieces if p.nom.startswith(nom)]
        else:
            trouvees = [p for p in modele.pieces if p.nom == nom]
        if not trouvees:
            raise KeyError(f"aucune pièce « {nom.strip()} » dans le modèle")
        choisies += trouvees
    return choisies


def _prefixe(debut: str) -> Compte:
    return lambda pieces: sum(1 for p in pieces if p.nom.startswith(debut))


def _fois(k: float, compte: Compte) -> Compte:
    return lambda pieces: k * compte(pieces)


# --- Le Tapis et les bacs de rétention ----------------------------------------

_B1 = "bande 1 "
_VIS = "VIS-INOX-5x60"
_VIS_100 = "VIS-INOX-6x100"
_VIS_30 = "VIS-INOX-4x30"
_EQUERRE = "EQUERRE-40x60x60"
_RIVES_B1 = ("Rive de bac bande 1 ",)


def _section_largeur(section: str) -> int:
    return int(section.rsplit("largeur ", 1)[1])


PANNEAU_CTBX = 3100  # mm : la longueur d’un panneau de contreplaqué


def _cotes_tapis(modele: Modele) -> dict[str, object]:
    """Les cotes que les consignes du tapis citent, lues sur les pièces du
    modèle."""
    tasseau = pieces(modele, ("Tasseau de bac " + _B1,))[0]
    fond = pieces(modele, ("Fond de bac " + _B1,))[0]
    membrane = pieces(modele, ("Membrane de bac " + _B1,))[0]
    evacuation = pieces(modele, ("Évacuation de bac " + _B1,))[0]
    bande = pieces(modele, ("Bande du tapis " + _B1,))[0]
    rouleau = pieces(modele, ("Rouleau du fond " + _B1,))[0]
    rives = sorted(p.longueur_mm for p in pieces(modele, _RIVES_B1))
    exterieur = pieces(modele, ("Rouleau extérieur ",))[0]
    racleur = pieces(modele, ("Racleur " + _B1,))[0]
    pl = nettoyage.Plenum.depuis(modele.parametres)
    cales = {bout: nettoyage.CALE_PALIER[bout] for bout in ("extérieur", "fond")}
    x_fond = pl.x_fond + cales["fond"] / 2
    if pl.cale_au_fond:
        bas, haut = (pl.assise_palier - pl.dessus_rive(x) for x in (x_fond, x_fond - cales["fond"]))
        cale_fond = (f"Au fond, scier deux cales par bande dans un 45×95 : {nettoyage.RIVE[0]} mm "
                     f"de large, {cales['fond']} de long, {haut:.0f} mm de haut à un bout et "
                     f"{bas:.0f} à l’autre, pour que leur dessus soit de niveau ; les visser sur les "
                     "rives longues, deux vis chacune, le bout haut côté pignon technique.")
    else:
        cale_fond = ("Au fond, la pente a monté les rives jusqu’aux paliers : pas de cale. "
                     f"Entailler le dessus de chaque rive longue sur {cales['fond']} mm, de niveau, "
                     "à la hauteur de la semelle du palier.")
    ext_haut = pl.assise_palier - pl.dessus_rive(pl.x_bas)
    ext_bas = pl.assise_palier - pl.dessus_rive(pl.x_bas + cales["extérieur"])
    chute_fond = fond.longueur_mm - PANNEAU_CTBX
    bt, bf, be = tasseau.forme.BoundBox, fond.forme.BoundBox, evacuation.forme.BoundBox
    chute = round(nettoyage.PENTE * tasseau.longueur_mm)
    return {
        "bandes": len(pieces(modele, ("Bande du tapis ",))),
        "tasseaux": len(pieces(modele, ("Tasseau de bac " + _B1,))),
        "tasseau_long": tasseau.longueur_mm,
        "tasseau_bas": nettoyage.TASSEAU_BAS,
        "tasseau_haut": nettoyage.TASSEAU_BAS + chute,
        "chute": chute,
        "pas": nettoyage.TASSEAU_PAS // 10,
        "porte_a_faux": round(-bt.XMin / 10),
        "fond_largeur": _section_largeur(fond.section),
        "fond_long": fond.longueur_mm,
        "evacuation": nettoyage.EVACUATION,
        "ev_percage": nettoyage.EVACUATION_PERCAGE,
        "ev_collerette": nettoyage.EVACUATION_COLLERETTE[0],
        "fond_decoupe": (f"{_section_largeur(fond.section)} × {PANNEAU_CTBX} mm et "
                         f"{_section_largeur(fond.section)} × {chute_fond} mm, la seconde dans la "
                         "chute ou dans l’autre panneau") if chute_fond > 0
        else f"une pièce de {_section_largeur(fond.section)} × {fond.longueur_mm} mm",
        "cale_fond": cale_fond,
        "palier_fond": round(bf.XMax - pl.x_fond),
        "cale_ext_long": cales["extérieur"],
        "cale_ext_haut": f"{ext_haut:.0f}",
        "cale_ext_bas": f"{ext_bas:.0f}",
        "rive": nettoyage.RIVE[0],
        "tendeur_recul": nettoyage.TENDEUR_RECUL,
        "tendeur_debout": nettoyage.TENDEUR_EQUERRE[2],
        "tige": nettoyage.TENDEUR_TIGE[1],
        "tendeur_trou": f"{pl.axe - pl.dessus_rive(pl.x_fond - nettoyage.TENDEUR_RECUL):.0f}",
        "rouleau_fond": rouleau.longueur_mm,
        "rouleau_ext": exterieur.longueur_mm,
        "axe_depasse": nettoyage.AXE_DEPASSE,
        "axe_moteur": nettoyage.RIVE[0] + nettoyage.MOTEUR_JEU + nettoyage.MOTEUR_CARTER[1],
        "moteur_largeur": nettoyage.MOTEUR_CARTER[1],
        "racleur_long": racleur.longueur_mm,
        "capteur_bord": nettoyage.CAPTEUR_Y,
        "capteur_portee": nettoyage.CAPTEUR_PORTEE,
        "capteur_cale_ep": nettoyage.CAPTEUR_CALE[0],
        "capteur_cale_l": nettoyage.CAPTEUR_CALE[1],
        "ev_bout": round(be.Center.x - bf.XMin),
        "ev_bord": round(be.Center.y - bf.YMin),
        "membrane_largeur": _section_largeur(membrane.section),
        "membrane_long": membrane.longueur_mm,
        "rive_long": rives[-1],
        "rive_court": rives[0],
        "bande_long": _nombre(bande.longueur_mm / 1000).replace(".", ","),
        "bande_largeur": _section_largeur(bande.section),
        "bande_retrait": round((rouleau.longueur_mm - _section_largeur(bande.section)) / 2),
    }


TAPIS = Guide(
    bloc=nettoyage.GROUPE_TAPIS,
    fichier="guide-tapis-et-bacs-de-retention.json",
    prefixe="guide-tapis",
    titre="Tapis et bacs de rétention",
    introduction=(
        "Ce bloc se monte à l’étape « {etape} », plénum encore ouvert par-dessus : les "
        "lisses d’appui sont posées, les lambourdes pas encore. Dans chaque travée du "
        "plénum, entre deux lisses d’appui, on monte d’abord le bac de rétention (une "
        "sécurité qui recueille les gouttes et se vide par son point bas), puis le tapis "
        "par-dessus : la bande en boucle et ses deux rouleaux, le moteur, le racleur et le "
        "capteur. Les consignes valent pour chacune des {bandes} bandes ; les vues montrent "
        "la bande 1, côté façade."
    ),
    sous_etapes=(
        SousEtape(
            titre="Tailler et poser les tasseaux",
            consignes=(
                "Tailler chaque tasseau dans un 45×95 de {tasseau_long} mm : tracer sur sa "
                "longueur une ligne qui va de {tasseau_bas} mm de haut à un bout à "
                "{tasseau_haut} mm à l’autre, et le scier le long de cette ligne.",
                "Dans la travée de la bande, poser à plat sur le châssis les {tasseaux} "
                "tasseaux de la bande, dans le sens de la bande, le bout mince côté pignon "
                "technique, espacés régulièrement : {pas} cm d’axe en axe au plus.",
                "Ils sortent de l’abri par le passage du pignon et dépassent de "
                "{porte_a_faux} cm au-dessus de la console : c’est là que le bac se vide.",
            ),
            pieces=("Tasseau de bac ",),
            outils=("Scie circulaire", "Serre-joints", "Mètre ruban et crayon",
                    "Niveau à bulle et règle de 1 m"),
            reglage=(
                "Pente de 2 % vers le pignon technique : le niveau posé sur une règle de "
                "1 m, sur les tasseaux, montre 2 cm de descente vers le pignon ; sur toute "
                "la longueur, le bout côté pignon est {chute} mm plus bas que celui du fond. "
                "Une règle posée en travers touche tous les tasseaux de la bande."
            ),
            vue=Vue(montrees=("Tasseau de bac " + _B1,),
                    cadre=("Évacuation de bac " + _B1,), marge=650),
        ),
        SousEtape(
            titre="Percer et visser le fond",
            consignes=(
                "Débiter le fond de la bande ({fond_largeur} × {fond_long} mm) dans du "
                "contreplaqué CTBX 15 mm : {fond_decoupe}. Les deux pièces se posent bout à "
                "bout, chacune vissée dans tous les tasseaux.",
                "Percer le trou de l’évacuation à la scie cloche, Ø {ev_percage} mm, au "
                "point bas : son centre à {ev_bout} mm du bout côté pignon et à "
                "{ev_bord} mm du bord côté façade, entre deux tasseaux.",
                "Autour du trou, creuser à la défonceuse un logement Ø {ev_collerette} mm, de "
                "l’épaisseur mesurée de la collerette : elle s’y noie, sinon l’eau "
                "s’arrêterait contre elle.",
                "Poser le fond sur les tasseaux, le trou côté pignon technique, et le "
                "visser dans chaque tasseau tous les 30 cm.",
            ),
            pieces=("Fond de bac ",),
            quincaillerie=(
                Quincaillerie("Vis inox A2 5×60, tous les 30 cm sur chaque tasseau", _VIS,
                              _par(300, "Tasseau de bac", plus=1)),
            ),
            outils=("Scie circulaire", "Visseuse", "Scie cloche Ø 54", "Défonceuse",
                    "Mètre ruban"),
            reglage=(
                "Le fond porte partout : appuyé à la main, il ne fléchit nulle part, aucun "
                "jour entre lui et un tasseau. Le trou de l’évacuation tombe entre deux "
                "tasseaux, au-dessus de la console."
            ),
            vue=Vue(montrees=("Fond de bac " + _B1,), contexte=("Tasseau de bac " + _B1,),
                    cadre=("Évacuation de bac " + _B1,), marge=650),
        ),
        SousEtape(
            titre="Présenter l’évacuation",
            consignes=(
                "Mesurer la collerette et l’écrou du passe-paroi reçu, et reprendre le "
                "logement si elle dépasse du fond.",
                "Présenter le passe-paroi dans le trou par le dessus, sa collerette dans le "
                "logement : son corps sort sous le fond, au-dessus de la console. Puis le "
                "retirer : il se serre par-dessus la membrane.",
            ),
            pieces=("Évacuation de bac ",),
            outils=("Mètre ruban",),
            reglage=(
                "La collerette porte à plat au fond de son logement, tout autour du trou, et "
                "son dessus est au ras du contreplaqué : une règle passée dessus n’accroche "
                "rien."
            ),
            vue=Vue(montrees=("Évacuation de bac " + _B1,),
                    contexte=("Fond de bac " + _B1, "Tasseau de bac " + _B1),
                    cadre=("Évacuation de bac " + _B1,), marge=200),
        ),
        SousEtape(
            titre="Dérouler la membrane",
            consignes=(
                "Dérouler la membrane EPDM ({membrane_largeur} × {membrane_long} mm) sur le "
                "fond sans la tendre, en la laissant dépasser de chaque côté de quoi la "
                "relever contre les rives.",
                "Pousser la membrane dans le logement de l’évacuation, l’inciser en croix au "
                "cutter au milieu du trou, remettre le passe-paroi par-dessus et le serrer par "
                "son écrou sous le fond : la collerette pince la membrane.",
                "Coller un bout de tube Ø {evacuation} sous le passe-paroi s’il ne descend pas "
                "jusqu’à 1 cm de la grille filtrante.",
            ),
            pieces=("Membrane de bac ",),
            quincaillerie=(
                Quincaillerie("Écrou et joint du passe-paroi", None,
                              _n("Évacuation de bac"), fournie_avec="Évacuation de bac"),
            ),
            outils=("Cutter", "Ciseaux", "Pince multiprise"),
            reglage=(
                "Aucun pli de la membrane au point bas, et l’entrée de l’évacuation au ras de "
                "la membrane, sans rebord : un doigt passé dessus n’accroche rien. L’eau "
                "ne pourra rester nulle part."
            ),
            vue=Vue(montrees=("Membrane de bac " + _B1,),
                    contexte=("Fond de bac " + _B1, "Tasseau de bac " + _B1),
                    cadre=("Évacuation de bac " + _B1,), marge=650),
        ),
        SousEtape(
            titre="Visser les rives et relever la membrane",
            consignes=(
                "Poser les quatre rives du bac sur la membrane, au ras des bords du fond : "
                "deux le long de la bande ({rive_long} mm), deux en bout ({rive_court} mm), "
                "entre les deux premières.",
                "Les visser à travers la membrane dans le fond, tous les 30 cm.",
                "Relever la membrane contre la face intérieure des rives, sur toute leur "
                "hauteur, en pliant les angles en portefeuille sans la couper.",
            ),
            pieces=("Rive de bac ",),
            quincaillerie=(
                Quincaillerie("Vis inox A2 5×60, tous les 30 cm sur chaque rive", _VIS,
                              _par(300, "Rive de bac", plus=1)),
            ),
            outils=("Scie circulaire", "Visseuse", "Seau d’eau"),
            reglage=(
                "Essai d’eau : verser un seau au bout haut du bac, côté fond de l’abri. "
                "L’eau descend jusqu’au point bas et part toute par l’évacuation : aucune "
                "flaque ne reste, aucune goutte ne passe sous une rive."
            ),
            vue=Vue(montrees=_RIVES_B1,
                    contexte=("Membrane de bac " + _B1, "Fond de bac " + _B1,
                              "Évacuation de bac " + _B1),
                    cadre=("Évacuation de bac " + _B1,), marge=650),
        ),
        SousEtape(
            titre="Scier et visser les cales des paliers",
            consignes=(
                "Un palier a son axe à 20 mm de sa semelle : une cale le met à la hauteur du "
                "rouleau.",
                "Dehors, scier deux cales dans un 45×95 : {rive} mm de large, {cale_ext_long} de "
                "long, {cale_ext_haut} mm de haut à un bout et {cale_ext_bas} à l’autre, pour que "
                "leur dessus soit de niveau. Les visser au bout des deux rives longues "
                "extérieures (côté façade de la bande 1, côté arrière de la dernière bande), le "
                "bout haut vers la console, deux vis chacune, têtes noyées de 30 mm.",
                "{cale_fond}",
            ),
            pieces=("Cale de palier ",),
            quincaillerie=(
                Quincaillerie("Vis inox A2 6×100, deux par cale", _VIS_100,
                              _fois(2, _n("Cale de palier"))),
            ),
            outils=("Scie circulaire", "Visseuse", "Mèche à bois Ø 14", "Niveau à bulle"),
            reglage=(
                "Le dessus de chaque cale est de niveau dans les deux sens, et les deux cales "
                "d’un même rouleau sont à la même hauteur : une règle posée de l’une à l’autre "
                "est de niveau."
            ),
            vue=Vue(montrees=("Cale de palier extérieur 1",),
                    contexte=_RIVES_B1 + ("Membrane de bac " + _B1, "Fond de bac " + _B1),
                    cadre=("Cale de palier extérieur 1",), marge=250),
        ),
        SousEtape(
            titre="Passer la bande et son rouleau du fond",
            consignes=(
                "La bande est une boucle fermée, soudée en usine : elle ne s’ouvre pas. Les "
                "rouleaux se glissent donc à l’intérieur de la boucle.",
                "À deux, étaler la boucle ({bande_long} m de développé, {bande_largeur} mm "
                "de large) à plat dans le bac, du fond de l’abri jusqu’au-dessus de la "
                "console.",
                "Glisser le rouleau du fond dans la boucle, côté fond de l’abri, ses deux "
                "axes dépassant de part et d’autre de la bande.",
            ),
            pieces=("Bande du tapis ", "Rouleau du fond "),
            quincaillerie=(
                Quincaillerie("Axe inox Ø 20, deux, soudés aux bouts du rouleau par le "
                              "métallier", "AXE-INOX-20", _fois(2, _n("Rouleau du fond"))),
            ),
            outils=("Mètre ruban", "Une deuxième personne"),
            reglage=(
                "La bande est centrée sur le rouleau : {bande_retrait} mm entre chaque bord "
                "de la bande et le bout du rouleau, des deux côtés."
            ),
            vue=Vue(montrees=("Bande du tapis " + _B1, "Rouleau du fond " + _B1),
                    contexte=_RIVES_B1 + ("Membrane de bac " + _B1,),
                    cadre=("Rouleau du fond " + _B1,), marge=200, direction=COTE_FOND),
        ),
        SousEtape(
            titre="Monter les paliers et les tendeurs du rouleau du fond",
            consignes=(
                "Enfiler un palier sur chaque axe du rouleau du fond et les poser sur les rives "
                "longues, l’axe à {palier_fond} mm du bout du fond. Ne pas les visser encore : "
                "ils doivent pouvoir reculer pour tendre la bande.",
                "Recouper une aile de chaque équerre à {tendeur_debout} mm de haut et y percer "
                "un trou Ø 11 à {tendeur_trou} mm du bas, à la hauteur de l’axe. La visser sur "
                "la rive, l’aile debout à {tendeur_recul} mm de l’axe, côté pignon technique.",
                "Passer la tige filetée de {tige} mm dans ce trou, un écrou et une rondelle de "
                "chaque côté de l’aile, son bout contre le palier : c’est elle qui le pousse "
                "vers le fond de l’abri.",
            ),
            pieces=("Palier bande ", "Tendeur à vis "),
            quincaillerie=(
                Quincaillerie("Vis inox A2 5×60, deux par équerre", _VIS,
                              _fois(2, _n("Tendeur à vis"))),
                Quincaillerie("Tige filetée M10 de 120 mm, une par équerre", "TIGE-FILETEE-M10",
                              _n("Tendeur à vis")),
                Quincaillerie("Écrou M10, deux par tige", "INOX-ECROU-M10",
                              _fois(2, _n("Tendeur à vis"))),
                Quincaillerie("Rondelle M10, deux par tige", "INOX-RONDELLE-M10",
                              _fois(2, _n("Tendeur à vis"))),
            ),
            outils=("Scie circulaire", "Visseuse", "Foret métal Ø 11", "Scie à métaux",
                    "Mètre ruban"),
            reglage=(
                "Les deux paliers sont à la même distance de la rive de bout, à 1 mm près "
                "(mesurer des deux côtés) : le rouleau est d’équerre à la bande."
            ),
            vue=Vue(montrees=("Palier bande 1 1", "Tendeur à vis bande 1 1"),
                    contexte=("Rouleau du fond " + _B1, "Bande du tapis " + _B1) + _RIVES_B1,
                    cadre=("Palier bande 1 1", "Tendeur à vis bande 1 1"), marge=130,
                    direction=COTE_FOND),
        ),
        SousEtape(
            titre="Monter le rouleau extérieur et ses paliers",
            consignes=(
                "Le rouleau extérieur est commun à toutes les bandes : toutes les boucles "
                "doivent être en place avant lui.",
                "Le glisser dans les boucles, au bout côté pignon technique, au-dessus de la "
                "console.",
                "Enfiler un palier sur chacun de ses axes, les poser sur les deux cales "
                "extérieures, le long bout d’axe (Ø 18, pour le moteur) côté arrière, et les "
                "visser, deux vis par palier, sans les écraser : 4,5 N·m au plus.",
            ),
            pieces=("Rouleau extérieur ", "Palier extérieur "),
            quincaillerie=(
                Quincaillerie("Axe inox Ø 20, deux, soudés aux bouts du rouleau par le "
                              "métallier", "AXE-INOX-20", _fois(2, _n("Rouleau extérieur"))),
                Quincaillerie("Vis inox A2 6×100, deux par palier", _VIS_100,
                              _fois(2, _prefixe("Palier extérieur "))),
            ),
            outils=("Visseuse", "Niveau à bulle"),
            reglage=(
                "Le rouleau extérieur est de niveau (la bulle au milieu, le niveau posé "
                "dessus) et tourne à la main sans point dur."
            ),
            vue=Vue(montrees=("Rouleau extérieur 1", "Palier extérieur 1"),
                    contexte=("Bande du tapis " + _B1, "Cale de palier extérieur 1") + _RIVES_B1,
                    cadre=("Palier extérieur 1",), marge=300),
        ),
        SousEtape(
            titre="Tendre et centrer les bandes",
            consignes=(
                "Tourner l’écrou qui appuie sur l’aile, côté palier, d’un tour à la fois, un côté "
                "puis l’autre : la tige pousse le palier vers le fond de l’abri et tend la "
                "bande.",
                "Faire tourner le rouleau extérieur à la main sur quelques tours et regarder "
                "la bande : si elle dérive vers un côté, serrer d’un quart de tour le "
                "tendeur de ce côté, puis recommencer.",
                "Quand la bande est tendue et reste centrée, bloquer l’autre écrou de chaque "
                "tige contre l’aile et visser chaque palier du fond, deux vis par palier.",
            ),
            pieces=("Tendeur à vis ", "Palier bande ", "Bande du tapis "),
            pose=False,
            quincaillerie=(
                Quincaillerie("Vis inox A2 6×100, deux par palier du fond", _VIS_100,
                              _fois(2, _prefixe("Palier bande "))),
            ),
            outils=("Deux clés plates de 17 (écrous M10)", "Visseuse", "Mètre ruban"),
            reglage=(
                "Tension : au milieu, entre les rouleaux, le brin du dessus s’enfonce de 1 à "
                "2 cm sous une main posée à plat, et ne touche jamais la membrane. "
                "Centrage : après dix tours, la bande garde {bande_retrait} mm de rouleau "
                "libre de chaque côté."
            ),
            vue=Vue(montrees=("Tendeur à vis bande 1 1", "Palier bande 1 1",
                              "Bande du tapis " + _B1),
                    contexte=("Rouleau du fond " + _B1,) + _RIVES_B1,
                    cadre=("Tendeur à vis bande 1 1",), marge=320, direction=COTE_FOND),
        ),
        SousEtape(
            titre="Monter le motoréducteur",
            consignes=(
                "Le motoréducteur entraîne le rouleau extérieur, donc toutes les bandes : il "
                "se monte au bout de son axe, côté arrière, après la dernière bande.",
                "Graisser le bout d’axe Ø 18, y poser sa clavette de 6 mm et enfiler dessus "
                "l’arbre creux du réducteur, son moteur vers l’extérieur, au-dessus de la "
                "console.",
                "Deux équerres l’empêchent de tourner avec l’axe : une aile boulonnée sous une "
                "patte du réducteur, l’autre vissée sur le côté de la cale et de la rive. La "
                "fente de 30 mm de l’équerre rattrape l’écart entre les trous.",
                "Il se branche en 24 V au coffret technique, jamais sur le secteur, par un "
                "fusible : il demande 8,4 A.",
            ),
            pieces=("Motoréducteur du tapis ",),
            quincaillerie=(
                Quincaillerie("Clavette de 6 mm du bout d’axe", None,
                              _n("Motoréducteur du tapis"), fournie_avec="Rouleau extérieur"),
                Quincaillerie("Équerre galvanisée, deux", _EQUERRE,
                              _fois(2, _n("Motoréducteur du tapis"))),
                Quincaillerie("Vis M6×20, une par équerre", "INOX-TH-M6x20",
                              _fois(2, _n("Motoréducteur du tapis"))),
                Quincaillerie("Écrou frein M6, un par équerre", "INOX-ECROU-FREIN-M6",
                              _fois(2, _n("Motoréducteur du tapis"))),
                Quincaillerie("Vis inox A2 5×60, deux par équerre", _VIS,
                              _fois(4, _n("Motoréducteur du tapis"))),
            ),
            outils=("Clés plates de 10", "Visseuse", "Graisse"),
            reglage=(
                "Sens de marche : à la première mise sous tension, le dessus de la bande "
                "avance vers le pignon technique, vers le racleur. S’il part dans l’autre "
                "sens, inverser les deux fils du moteur."
            ),
            vue=Vue(montrees=("Motoréducteur du tapis 1",),
                    contexte=("Rouleau extérieur 1", "Palier extérieur 2",
                              "Cale de palier extérieur 2", "Rive de bac bande 2 ",
                              "Bande du tapis bande 2 "),
                    cadre=("Motoréducteur du tapis 1",), marge=220),
        ),
        SousEtape(
            titre="Poser et plaquer les racleurs",
            consignes=(
                "Un racleur par bande, dehors, devant le rouleau extérieur : sa lame appuie "
                "sur la bande là où elle s’enroule sur le rouleau, et fait tomber ce que "
                "porte la bande sur la grille filtrante de la console.",
                "Percer la lame ({racleur_long} mm) et l’aile debout de la cornière à Ø 4,5 tous "
                "les 20 cm, à 25 mm de leur bord du bas, et les boulonner l’une contre l’autre, "
                "l’aile à plat en bas, vers l’extérieur.",
                "À 10 cm de chaque bout, visser une aile de charnière sur la face de la rive de "
                "bout, son axe en haut, et boulonner l’autre aile à travers le bas de la lame et "
                "la cornière : le racleur bascule vers le rouleau. Abattre l’arête de la rive là "
                "où une tête de vis la touche.",
                "À chaque bout, accrocher un ressort entre un boulon de la cornière et une vis "
                "plantée au flanc de la rive longue, vers l’abri, sous le rouleau : il se tend à "
                "12 cm environ et tire la lame contre la bande.",
            ),
            pieces=("Racleur ",),
            quincaillerie=(
                Quincaillerie("Cornière inox 40×40×4, une longueur de lame par racleur (en mètres)",
                              "CORNIERE-INOX-40x40x4", _metres("Racleur")),
                Quincaillerie("Charnière inox 40×40, deux par racleur", "CHARNIERE-INOX-40",
                              _fois(2, _n("Racleur"))),
                Quincaillerie("Ressort de traction, deux par racleur", "RESSORT-TRACTION-10",
                              _fois(2, _n("Racleur"))),
                Quincaillerie("Vis M4×25, tous les 20 cm et deux par charnière", "INOX-TH-M4x25",
                              BOULONS_RACLEUR),
                Quincaillerie("Écrou frein M4, un par vis", "INOX-ECROU-FREIN-M4",
                              BOULONS_RACLEUR),
                Quincaillerie("Vis inox A2 4×30, deux par charnière et une par ressort", _VIS_30,
                              _fois(6, _n("Racleur"))),
            ),
            outils=("Perceuse et foret métal Ø 4,5", "Clés plates de 7", "Visseuse",
                    "Mètre ruban"),
            reglage=(
                "Plaquage : la lame touche la bande sur toute sa largeur, sans la plisser "
                "ni la soulever du rouleau, et les deux ressorts sont tendus de la même "
                "longueur. Essai : une poignée de sciure humide posée sur la bande qui "
                "avance tombe toute au racleur, rien ne passe sous la lame."
            ),
            vue=Vue(montrees=("Racleur " + _B1,),
                    contexte=("Rouleau extérieur 1", "Palier extérieur 1",
                              "Bande du tapis " + _B1) + _RIVES_B1,
                    cadre=("Palier extérieur 1",), marge=380),
        ),
        SousEtape(
            titre="Poser le capteur de rotation",
            consignes=(
                "Le capteur dit au boîtier que le rouleau du fond tourne : s’il s’arrête "
                "alors que le moteur marche, la bande est bloquée ou patine.",
                "Coller l’aimant sur la bande de rouleau que le tapis laisse nue, bande 1, côté "
                "façade, à {capteur_bord} mm du bord du bac.",
                "Scier la cale dans un 45×95 ({capteur_cale_l} mm de large, {capteur_cale_ep} "
                "d’épaisseur), la percer de deux trous Ø 12 à hauteur d’axe : un où passe la "
                "tige du tendeur, un à {capteur_bord} mm du bord du bac pour le capteur. La "
                "visser debout sur la rive, entre le tendeur et le palier.",
                "Serrer le capteur dans son trou par ses deux écrous, son bout à "
                "{capteur_portee} mm de l’aimant.",
                "Son câble rejoint le coffret technique avec celui du moteur.",
            ),
            pieces=("Cale du capteur ", "Capteur de rotation "),
            quincaillerie=(
                Quincaillerie("Aimant néodyme Ø 10×3", "AIMANT-10x3", _n("Capteur de rotation")),
                Quincaillerie("Écrous du capteur", None, _n("Capteur de rotation"),
                              fournie_avec="Capteur de rotation"),
                Quincaillerie("Vis inox A2 5×60, deux dans la cale", _VIS,
                              _fois(2, _n("Cale du capteur"))),
            ),
            outils=("Scie circulaire", "Mèche à bois Ø 12", "Visseuse",
                    "Colle bi-composant pour l’aimant"),
            reglage=(
                "L’aimant passe devant le capteur à chaque tour, à {capteur_portee} mm, sans le "
                "toucher : en tournant le rouleau à la main, le "
                "capteur le voit passer une fois par tour."
            ),
            vue=Vue(montrees=("Capteur de rotation 1", "Cale du capteur 1"),
                    contexte=("Palier bande 1 1", "Tendeur à vis bande 1 1", "Rouleau du fond " + _B1,
                              "Rive de bac bande 1 1", "Bande du tapis " + _B1),
                    cadre=("Capteur de rotation 1", "Palier bande 1 1"), marge=110),
        ),
    ),
    cotes=_cotes_tapis,
)


# --- Les Bacs à fientes et le filtre ------------------------------------------

_TRAVERSES = ("Traverse de berceau 1", "Traverse de berceau 2")
_GLISSIERES_BAC1 = ("Glissière de bac à fientes bande 1 1", "Glissière de bac à fientes bande 1 2")
_BACS_B1 = ("Bac à fientes " + _B1,)
_CAPOT_B1 = ("Capot des bacs à fientes " + _B1,)
_GRILLE_B1 = ("Grille filtrante " + _B1,)
_CHAUSSETTE_B1 = ("Chaussette filtrante " + _B1,)
_COLLECTEUR = ("Collecteur d’eau filtrée ",)
_VANNE = ("Vanne 3 voies motorisée ",)
_M8 = _fois(2, _n("Traverse de berceau"))  # une équerre par bout


def _cotes_bacs(modele: Modele) -> dict[str, object]:
    """Les cotes que les consignes des bacs à fientes et du filtre citent, lues
    sur les pièces du modèle."""
    traverses = pieces(modele, ("Traverse de berceau ",))
    glissiere = pieces(modele, (_GLISSIERES_BAC1[0],))[0]
    bacs = pieces(modele, ("Bac à fientes ",))
    collecteur = pieces(modele, _COLLECTEUR)[0]
    grille = pieces(modele, _GRILLE_B1)[0]
    chaussette = pieces(modele, _CHAUSSETTE_B1)[0]
    drain = pieces(modele, ("Drain d’épandage ",))[0]
    bout = pieces(modele, ("Bras de console 1",))[0].forme.BoundBox.XMin
    bt = sorted(p.forme.BoundBox.XMin for p in pieces(modele, _TRAVERSES))
    bb, bc = bacs[0].forme.BoundBox, collecteur.forme.BoundBox
    bg, bch = grille.forme.BoundBox, chaussette.forme.BoundBox
    longueur, largeur, hauteur = nettoyage.BAC_FIENTES
    fond_collecteur = bc.ZMin + nettoyage.COLLECTEUR_PAROI
    capot = pieces(modele, _CAPOT_B1)[0].forme.BoundBox
    vanne = pieces(modele, _VANNE)[0].forme.BoundBox
    pente = math.cos(math.radians(nettoyage.PENTE_GRILLE))
    bord_fente = nettoyage.CAPOT_JEU[1] + nettoyage.CAPOT
    return {
        "bandes": len(pieces(modele, ("Grille filtrante ",))),
        "traverses": len(traverses),
        "traverse_long": traverses[0].longueur_mm,
        "traverse_phe": nettoyage.BAC_DESSOUS,
        "traverse_bras": nettoyage.BAC_DESSOUS - pignon.MARGE,
        "traverse_1": round(bt[0] - bout),
        "traverse_2": round(bt[1] - bout),
        "glissiere_long": glissiere.longueur_mm,
        "retrait": nettoyage.TRAVERSE_RETRAIT,
        "bacs": len(bacs),
        "bac_long": longueur,
        "bac_largeur": largeur,
        "bac_haut": hauteur,
        "bac_phe": round((bb.ZMax - bb.ZMin + nettoyage.BAC_DESSOUS + nettoyage.GLISSIERE[2]) / 10),
        "capot_jeu": nettoyage.CAPOT_JEU[0],
        "fente": nettoyage.FENTE[1] - nettoyage.FENTE[0],
        "fente_long": round(capot.YLength - 2 * bord_fente),
        "fente_recul": round(capot.XMax - bg.XMin - nettoyage.FENTE[1]),
        "capot_long": round(capot.YLength),
        "capot_largeur": round(capot.XLength),
        "capot_jupe": nettoyage.CAPOT_JUPE,
        "glissieres": len(pieces(modele, ("Glissière de bac à fientes ",))),
        "drains": len(pieces(modele, ("Drain d’épandage ",))),
        "collecteur_largeur": round(bc.XLength),
        "collecteur_haut": round(bc.ZLength),
        "sortie_bout": round(vanne.Center.y - bc.YMin),
        "sortie_bord": round(vanne.XMin + nettoyage.VANNE_3V[0] / 2 - bc.XMin),
        "grille_long": grille.longueur_mm,
        "virole": nettoyage.CHAUSSETTE[0] - 2,
        "virole_bout": round((bg.XMax - bch.Center.x) / pente),
        "collecteur_long": round(collecteur.longueur_mm),
        "collecteur_recul": round(bc.XMin - bb.XMax),
        "collecteur_jeu": nettoyage.COLLECTEUR_JEU,
        "drain": nettoyage.DRAIN_DIAMETRE,
        "drain_long": _nombre(drain.longueur_mm / 1000).replace(".", ","),
        "chaussette": nettoyage.CHAUSSETTE[0],
        "chaussette_long": nettoyage.CHAUSSETTE[1],
        "chaussette_bout": round(bg.XMax - bch.Center.x),
        "chaussette_bord": round(bch.Center.y - bg.YMin),
        "chaussette_jeu": round(bch.ZMin - fond_collecteur),
        "grille_largeur": _section_largeur(grille.section),
        "grille_pente": _nombre(nettoyage.PENTE_GRILLE).replace(".", ","),
        "grille_descente": round(100 * math.tan(math.radians(nettoyage.PENTE_GRILLE))),
        "grille_chassis": nettoyage.EVACUATION_DESSOUS + nettoyage.GRILLE_JEU,
        "grille_jeu": nettoyage.GRILLE_JEU,
    }


BACS = Guide(
    bloc=nettoyage.GROUPE_BACS,
    fichier="guide-bacs-a-fientes-et-filtre.json",
    prefixe="guide-bacs",
    titre="Bacs à fientes et filtre",
    introduction=(
        "Ce bloc se monte à l’étape « {etape} », juste après la console : les bras sont "
        "posés et le plateau rehaussé ; le plénum, lui, n’est pas encore monté. Sur la "
        "console, sous la sortie future du tapis, on monte d’abord le berceau des bacs à "
        "fientes (traverses, glissières, bacs, capot), puis le chemin de l’eau filtrée "
        "(collecteur, vanne 3 voies, drains), enfin les chaussettes et les grilles. Les "
        "consignes valent pour chacune des {bandes} bandes ; les vues montrent la bande 1, "
        "côté façade."
    ),
    sous_etapes=(
        SousEtape(
            titre="Fixer les traverses du berceau",
            consignes=(
                "Les bacs à fientes pendent entre les bras de la console, sur un berceau : "
                "deux traverses en tube carré 30×30 dans chaque intervalle entre deux bras "
                "qui porte un bac, {traverses} en tout, chacune de {traverse_long} mm, d’un "
                "bras à l’autre.",
                "Tracer leur place sur les bras, en mesurant depuis le bout des bras : le "
                "bord de la première à {traverse_1} mm, celui de la seconde à {traverse_2} mm.",
                "Boulonner une équerre sur le flanc de chaque bras, à chaque bout de "
                "traverse (le boulon M8×80 traverse le bras), et y boulonner la traverse (le "
                "M8×50 la traverse) : son dessus à {traverse_phe} mm "
                "au-dessus de la PHE, soit {traverse_bras} mm au-dessus du dessous des bras.",
            ),
            pieces=("Traverse de berceau ",),
            quincaillerie=(
                Quincaillerie("Équerre galvanisée, une à chaque bout de traverse", _EQUERRE, _M8),
                Quincaillerie("Vis M8×80, une par équerre, à travers le bras", "INOX-TH-M8x80",
                              _M8),
                Quincaillerie("Vis M8×50, une par équerre, à travers la traverse",
                              "INOX-TH-M8x50", _M8),
                Quincaillerie("Écrou frein M8, un par vis", "INOX-ECROU-FREIN-M8", _fois(2, _M8)),
                Quincaillerie("Rondelle M8, deux par vis", "INOX-RONDELLE-M8", _fois(4, _M8)),
            ),
            outils=("Perceuse et foret métal Ø 9", "Clés plates de 13", "Niveau à bulle",
                    "Mètre ruban et crayon"),
            reglage=(
                "Les traverses sont de niveau (la bulle au milieu, le niveau posé dessus), "
                "parallèles (même écart aux deux bouts, à 2 mm près) et toutes à la même "
                "hauteur : une règle posée en travers de deux traverses touche les deux."
            ),
            vue=Vue(montrees=_TRAVERSES,
                    contexte=("Bras de console 1", "Bras de console 2"),
                    cadre=_TRAVERSES, marge=120),
        ),
        SousEtape(
            titre="Visser les glissières",
            consignes=(
                "Chaque bac glisse sur deux glissières en cornière d’aluminium 30×30×3 de "
                "{glissiere_long} mm, posées en travers des deux traverses : l’aile à plat "
                "dessous, sur les traverses, l’aile montante à l’extérieur du bac.",
                "Poser les deux glissières d’un bac à {bac_largeur} mm l’une de l’autre, "
                "entre les faces intérieures des ailes montantes, chaque bout dépassant de "
                "{retrait} mm au-delà de sa traverse.",
                "Fraiser l’aile à plat à chaque croisement avec une traverse et y visser une "
                "vis autoforeuse à tête fraisée : le bac glissera sur l’aile.",
            ),
            pieces=("Glissière de bac à fientes ",),
            quincaillerie=(
                Quincaillerie("Vis autoforeuse tête fraisée 4,8×19, une à chaque croisement "
                              "d’une glissière et d’une traverse", "VIS-AUTOFOREUSE-4.8x19",
                              _fois(2, _n("Glissière de bac à fientes"))),
            ),
            outils=("Visseuse", "Fraise à métaux", "Mètre ruban", "Équerre"),
            reglage=(
                "Les deux glissières d’un bac sont parallèles : {bac_largeur} mm entre leurs "
                "ailes montantes aux deux bouts, à 1 mm près. Aucune tête de vis ne dépasse "
                "de l’aile à plat : un doigt passé dessus n’accroche rien."
            ),
            vue=Vue(montrees=_GLISSIERES_BAC1, contexte=_TRAVERSES,
                    cadre=_GLISSIERES_BAC1, marge=150),
        ),
        SousEtape(
            titre="Glisser les bacs à fientes",
            consignes=(
                "Deux bacs norme Europe {bac_long} × {bac_largeur} × {bac_haut} mm par bande, "
                "{bacs} en tout, le grand côté le long des bras.",
                "Engager chaque bac sur ses glissières depuis le bout des bras et le pousser "
                "jusqu’au bout des glissières, côté Abri.",
                "Les poignées de ces bacs sont ouvertes sur les petits côtés : les vider avant "
                "que les fientes n’arrivent au bas des poignées.",
            ),
            pieces=("Bac à fientes ",),
            outils=("Mètre ruban",),
            reglage=(
                "Glissement : le bac se tire jusqu’au-delà du bout des bras sans toucher le "
                "plateau ni ses rehausses, et revient en butée sans forcer ni se mettre de "
                "travers. Son bord est à {bac_phe} cm au-dessus de la PHE."
            ),
            vue=Vue(montrees=_BACS_B1, contexte=("Glissière de bac à fientes " + _B1,) + _TRAVERSES,
                    cadre=_BACS_B1, marge=120),
        ),
        SousEtape(
            titre="Poser le capot",
            consignes=(
                "Le capot couvre les deux bacs d’une bande : un dessus en tôle galvanisée "
                "fendu sur {fente} mm, sous le bout bas de la future grille, et une jupe de "
                "chaque côté. Il est ouvert côté Abri, contre le collecteur, et vers le bout "
                "des bras, d’où les bacs se sortent.",
                "Le poser au-dessus des deux bacs de la bande, la fente côté Abri, et visser "
                "ses pattes sur les ailes montantes des deux glissières extérieures.",
            ),
            pieces=("Capot des bacs à fientes ",),
            quincaillerie=(
                Quincaillerie("Pattes et vis du capot", None, _n("Capot des bacs à fientes"),
                              fournie_avec="Capot des bacs à fientes"),
            ),
            outils=("Visseuse", "Mètre ruban"),
            reglage=(
                "{capot_jeu} mm entre le bord des bacs et le dessous du capot : chaque bac se "
                "tire jusqu’au bout et revient sans toucher le capot. Le capot ne bouge pas "
                "quand on tire un bac."
            ),
            vue=Vue(montrees=_CAPOT_B1,
                    contexte=_BACS_B1 + ("Glissière de bac à fientes " + _B1,),
                    cadre=_CAPOT_B1, marge=100),
        ),
        SousEtape(
            titre="Poser le collecteur d’eau filtrée",
            consignes=(
                "Le collecteur est une auge en PEHD de {collecteur_long} mm, commune aux "
                "bandes : il recueille l’eau qui traverse les grilles et la chaussette.",
                "Le poser à plat sur les bras qu’il croise, entre les bacs et le pignon "
                "technique, sa sortie filetée 33×42 vers le bas, entre deux bras.",
                "À chaque bout, visser sa patte sur le bras voisin : il ne doit ni glisser ni "
                "basculer, et se dévisse pour être lavé.",
            ),
            pieces=_COLLECTEUR,
            quincaillerie=(
                Quincaillerie("Pattes et vis du collecteur, une à chaque bout", None,
                              _fois(2, _n("Collecteur d’eau filtrée")),
                              fournie_avec="Collecteur d’eau filtrée"),
            ),
            outils=("Visseuse", "Niveau à bulle", "Mètre ruban"),
            reglage=(
                "Le collecteur est de niveau et son bord côté bacs est à {collecteur_recul} mm "
                "du bout des bacs, sans les toucher : un bac se tire sans accrocher."
            ),
            vue=Vue(montrees=_COLLECTEUR,
                    contexte=("Bras de console ", "Capot des bacs à fientes "),
                    cadre=_COLLECTEUR, marge=150),
        ),
        SousEtape(
            titre="Monter la vanne 3 voies sous le collecteur",
            consignes=(
                "La vanne 3 voies motorisée aiguille l’eau filtrée vers le drain du parc au "
                "repos. Elle se monte sous le collecteur, son entrée vers le haut, entre deux "
                "bras.",
                "À réception, relever le filetage de ses voies et laquelle est l’entrée (celle "
                "du milieu, en principe) : sa page ne le dit pas, et le collecteur se commande "
                "après elle.",
                "Garnir de ruban PTFE la sortie filetée 33×42 du collecteur et y visser l’entrée "
                "de la vanne, à la main puis d’un quart de tour.",
                "Elle se branche en 24 V au coffret technique, jamais sur le secteur.",
            ),
            pieces=_VANNE,
            quincaillerie=(
                Quincaillerie("Ruban PTFE, pour l’entrée et les deux sorties", "RUBAN-PTFE",
                              _n("Vanne 3 voies motorisée")),
            ),
            outils=("Pince multiprise",),
            reglage=(
                "Aucune fuite au raccord : un seau versé dans le collecteur sort tout par la "
                "vanne. Sens : en semaine paire, le Parc A est ouvert et la vanne envoie "
                "l’eau au drain du Parc B ; en semaine impaire, au drain du Parc A."
            ),
            vue=Vue(montrees=_VANNE, contexte=_COLLECTEUR + ("Bras de console 2",),
                    cadre=_VANNE, marge=200),
        ),
        SousEtape(
            titre="Raccorder les drains d’épandage",
            consignes=(
                "Un drain annelé perforé Ø {drain} par parc, de {drain_long} m : il épand "
                "l’eau filtrée dans le parc au repos.",
                "Sur chaque sortie de la vanne, Parc A d’un côté, Parc B de l’autre : visser un "
                "embout (ruban PTFE), puis coller un tronçon de tube Ø 40 de 20 cm, une "
                "réduction 80×40 et un manchon Ø 80.",
                "Emmancher le drain dans son manchon, sans colle, puis le dérouler jusque dans "
                "son parc. S’il glisse hors du manchon, le bloquer par une vis.",
            ),
            pieces=("Drain d’épandage ",),
            quincaillerie=(
                Quincaillerie("Embout PVC Ø 40 × 33×42, un par drain", "EMBOUT-PVC-40-M33x42",
                              _n("Drain d’épandage")),
                Quincaillerie("Tronçon de tube PVC Ø 40 de 20 cm, un par drain", "TUBE-PVC-40",
                              _n("Drain d’épandage")),
                Quincaillerie("Réduction PVC 80×40, une par drain", "REDUCTION-PVC-80-40",
                              _n("Drain d’épandage")),
                Quincaillerie("Manchon PVC Ø 80, un par drain", "MANCHON-PVC-80",
                              _n("Drain d’épandage")),
                Quincaillerie("Colle pour PVC rigide", "COLLE-PVC-RIGIDE",
                              lambda _: 1),
            ),
            outils=("Scie à métaux", "Cutter", "Mètre ruban", "Niveau à bulle et règle de 1 m"),
            reglage=(
                "Chaque drain descend depuis la vanne sur toute sa longueur, sans point haut "
                "ni contre-pente : de l’eau versée dans le collecteur, la vanne tournée vers "
                "ce parc, sort par ses perforations, et rien ne revient vers la vanne."
            ),
            vue=Vue(montrees=("Drain d’épandage ",), contexte=_VANNE + _COLLECTEUR,
                    cadre=("Drain d’épandage ",), marge=150),
        ),
        SousEtape(
            titre="Fixer les chaussettes sous les grilles",
            consignes=(
                "La chaussette filtrante, en nylon 200 µm (Ø {chaussette}, {chaussette_long} "
                "mm de long), retient ce que la grille laisse passer. Elle pend sous la "
                "grille, dans le collecteur, sous la chute du racleur.",
                "La raccourcir si besoin à {chaussette_long} mm, l’ourlet replié.",
                "Avant de poser la grille, la retourner sur l’établi, enfiler la chaussette sur "
                "la virole soudée dessous et la serrer avec son collier : son centre à {chaussette_bout} mm du bout haut de la "
                "grille et à {chaussette_bord} mm de son bord côté façade.",
            ),
            pieces=("Chaussette filtrante ",),
            quincaillerie=(
                Quincaillerie("Collier inox 90–110 mm, un par chaussette", "COLLIER-INOX-90-110",
                              _n("Chaussette filtrante")),
            ),
            outils=("Tournevis", "Mètre ruban", "Feutre"),
            reglage=(
                "Le collier serre la chaussette tout autour, sans pli où l’eau passerait à "
                "côté. Une fois la grille posée, son fond reste à {chaussette_jeu} mm "
                "au-dessus du fond du collecteur."
            ),
            vue=Vue(montrees=_CHAUSSETTE_B1, contexte=_COLLECTEUR,
                    cadre=_CHAUSSETTE_B1, marge=200),
        ),
        SousEtape(
            titre="Poser les grilles filtrantes",
            consignes=(
                "Une grille en inox perforé par bande, de la largeur du racleur "
                "({grille_largeur} mm) : l’eau la traverse, les solides glissent jusqu’à son "
                "bout bas et tombent par la fente du capot dans les bacs.",
                "La poser, chaussette dessous, le bout haut côté pignon technique au-dessus du "
                "collecteur, le bout bas au-dessus de la fente du capot ; visser ses pattes "
                "sur le bord du collecteur et sur le capot.",
            ),
            pieces=("Grille filtrante ",),
            quincaillerie=(
                Quincaillerie("Pattes de la grille et leurs vis", None, _n("Grille filtrante"),
                              fournie_avec="Grille filtrante"),
            ),
            outils=("Visseuse", "Rapporteur d’angle ou niveau numérique", "Mètre ruban"),
            reglage=(
                "Pente de {grille_pente}° (de 30 à 35°, à confirmer au banc d’essai) : sur "
                "10 cm mesurés à l’horizontale, la grille descend de {grille_descente} mm. "
                "Son bout haut est à {grille_chassis} mm sous le dessus du châssis (le "
                "niveau posé sur une règle qui part du châssis) : "
                "l’évacuation du bac de rétention, posée avec le plénum, passera "
                "{grille_jeu} mm au-dessus. Elle reste à {collecteur_jeu} mm au-dessus du "
                "collecteur, sans le toucher."
            ),
            vue=Vue(montrees=_GRILLE_B1,
                    contexte=_CHAUSSETTE_B1 + _COLLECTEUR + _CAPOT_B1,
                    cadre=_GRILLE_B1, marge=150),
        ),
        SousEtape(
            titre="Essayer le filtre",
            consignes=(
                "Verser un seau d’eau mêlée d’une poignée de sciure humide sur le haut de "
                "chaque grille.",
                "Regarder où tout va : la sciure dans les bacs, l’eau dans le drain.",
            ),
            pieces=("Grille filtrante ", "Chaussette filtrante ") + _COLLECTEUR + _VANNE,
            pose=False,
            outils=("Seau d’eau", "Sciure"),
            reglage=(
                "La sciure glisse jusqu’au bout bas de la grille et tombe par la fente dans "
                "un bac à fientes. L’eau traverse la grille, la chaussette et le collecteur, "
                "et sort toute par le drain du parc au repos : rien ne déborde du collecteur, "
                "rien ne coule à côté des bacs."
            ),
            # La chaussette, cachée sous la grille, n’y est pas repérée.
            vue=Vue(montrees=_GRILLE_B1 + _COLLECTEUR + _VANNE,
                    contexte=_CAPOT_B1 + _BACS_B1,
                    cadre=_GRILLE_B1 + _VANNE, marge=150),
        ),
    ),
    cotes=_cotes_bacs,
)

# --- Le Lavage -----------------------------------------------------------------

# Le coffret ouvre vers l’arrière de l’Abri : les vues de la nourrice regardent
# par sa porte, depuis l’arrière, à gauche et au-dessus.
DERRIERE = (-1.0, 1.4, 1.0)
_COFFRET = ("Coffret de la nourrice ",)
_ARRIVEE = ("Arrivée de la nourrice ",)
_REDUCTEUR = ("Réducteur de pression ",)
_NOURRICE = ("Nourrice ",)
_MANOMETRE = ("Manomètre ",)
_PURGE = ("Robinet de purge ",)
_VANNES = ("Vanne à bille motorisée ",)
_RACCORDS = ("Raccord de la vanne ",)
_ARR = "zone arrière "
_FAC = "zone façade "
_LIGNE_ARR = ("Ligne de lavage " + _ARR, "Coude de la ligne " + _ARR)
_LIGNE_FAC = ("Ligne de lavage " + _FAC, "Coude de la ligne " + _FAC)
_TE_1 = ("Té de la buse " + _ARR + "1",)
_ADAPTATEUR_1 = ("Adaptateur PA-8S " + _ARR + "1",)
_BUSE_1 = ("Buse 8 VAN " + _ARR + "1",)
_MUR_ARR = ("Ligne de lavage " + _ARR + "6",)
JOINT_PORTE = 5  # mm : la mousse collée sur la porte du coffret
COLLIER_PAS = 500  # mm : un collier de fixation du tube PE


def _colliers(debut: str) -> Compte:
    """Un collier tous les COLLIER_PAS le long de chaque tronçon nommé ainsi."""
    return lambda pieces: sum(math.ceil(p.longueur_mm / COLLIER_PAS)
                              for p in pieces if p.nom.startswith(debut))


def _cm(mm: float) -> str:
    return _nombre(round(mm / 10)).replace(".", ",")


def _m(mm: float) -> str:
    return f"{mm / 1000:.2f}".replace(".", ",")


def _cotes_lavage(modele: Modele) -> dict[str, object]:
    """Les cotes que les consignes du Lavage citent, lues sur les pièces du
    modèle et sur le calcul du réglage du réducteur."""
    p = modele.parametres
    imp = abri.Implantation(p)
    phe = p.phe * 1000
    coffret = pieces(modele, _COFFRET)[0].forme.BoundBox
    z0 = coffret.ZMin
    rive = max(x.forme.BoundBox.YMax for x in pieces(modele, ("Rive de bac ",)))
    vannes = sorted(pieces(modele, _VANNES), key=lambda x: x.forme.BoundBox.XMin)
    montee = pieces(modele, ("Ligne de lavage " + _ARR + "1",))[0]
    passage = pieces(modele, ("Ligne de lavage " + _ARR + "3",))[0].forme.BoundBox.Center.y
    longueurs = {mur: sum(x.longueur_mm for x in pieces(modele, ("Ligne de lavage " + mur,)))
                 + nettoyage.RACCORD[1] for mur in (_ARR, _FAC)}
    tes = sorted(x.forme.BoundBox.Center.x for x in pieces(modele, ("Té de la buse " + _ARR,)))
    bouchon = pieces(modele, ("Bouchon de la ligne " + _ARR,))[0].forme.BoundBox
    h = nettoyage.hydraulique(p)
    larg, prof, haut = nettoyage.COFFRET_NOURRICE
    e = nettoyage.COFFRET_PAROI
    cote = prof - 2 * e - JOINT_PORTE
    # Les plaques : fond, porte, côtés, dessus et dessous, plaque de montage.
    plaques = [(2, haut, larg, "le fond et la porte"), (2, haut, cote, "les côtés"),
               (2, larg - 2 * e, cote, "le dessus et le dessous"),
               (1, haut - 2 * e, larg - 2 * e, "la plaque de montage")]
    xs = {mur: round(larg / 2 - dx) for mur, dx in nettoyage.VANNES_X.items()}
    return {
        "coffret_decoupe": " ; ".join(f"{n} × {a} × {b} mm ({quoi})" for n, a, b, quoi in plaques),
        "coffret_surface": f"{sum(n * a * b for n, a, b, _ in plaques) / 1e6:.2f}".replace(".", ","),
        "trou_arrivee": xs["façade"],
        "trou_facade": xs["façade"],
        "trou_arriere": xs["arrière"],
        "trou_fond": e + nettoyage.COFFRET_PLAQUE + nettoyage.NOURRICE_AXE,
        "coffret": f"{haut} × {larg} × {prof}",
        "coffret_mur": nettoyage.COFFRET_MUR,
        "coffret_jeu": round(coffret.YMin - rive),
        "coffret_phe": _cm(z0 - phe),
        "coffret_sol": _m(z0),
        "reducteur_z": nettoyage.REDUCTEUR_Z[0],
        "manometre_z": nettoyage.MANOMETRE_Z,
        "manometre_sol": _m(z0 + nettoyage.MANOMETRE_Z),
        "purge_z": nettoyage.PURGE_Z,
        "purge_sol": _m(z0 + nettoyage.PURGE_Z),
        "barre_z": f"{nettoyage.NOURRICE_Z:g}".replace(".", ","),
        "barre_sol": _m(z0 + nettoyage.NOURRICE_Z),
        "nourrice_axe": nettoyage.NOURRICE_AXE,
        "vannes_ecart": round(vannes[1].forme.BoundBox.Center.x - vannes[0].forme.BoundBox.Center.x),
        "arrivee_sous": nettoyage.ARRIVEE_SOUS,
        "arrivee_long": _m(pieces(modele, _ARRIVEE)[0].longueur_mm),
        "reglage": f"{h.reglage:.1f}".replace(".", ","),
        "pression_buses": f"{nettoyage.PRESSION_BUSES:.1f}".replace(".", ","),
        "montee_bar": f"{h.montee:.2f}".replace(".", ","),
        "tuyau_bar": f"{h.tuyau:.2f}".replace(".", ","),
        "denivele": _m(h.denivele * 1000),
        "montee_long": _m(montee.longueur_mm),
        "passage": _cm(imp.yi1 - passage),
        "ligne_arr": _m(longueurs[_ARR]),
        "ligne_fac": _m(longueurs[_FAC]),
        "ligne_recul": nettoyage.LIGNE_RECUL,
        "couloir": _cm(abri.COULOIR),
        "collier": COLLIER_PAS // 10,
        "buses": len(pieces(modele, ("Buse 8 VAN ",))),
        "buses_mur": nettoyage.BUSES_PAR_MUR,
        "buse_1": round(tes[0] - imp.xi0),
        "buse_pas": round(tes[1] - tes[0]),
        "bouchon_depasse": round(bouchon.XMin - tes[-1]),
        "buse_fac": _m(nettoyage.BUSES_DESSOUS["façade"]),
        "buse_arr": _m(nettoyage.BUSES_DESSOUS["arrière"]),
        "te_sous": nettoyage.TE_BUSE[3],
    }


_COFFRET_N = _n("Coffret de la nourrice")
_COMPRESSION = (
    "Couper le tube d’équerre au coupe-tube, ébavurer l’intérieur, marquer au feutre "
    "la profondeur d’emboîtement du raccord, puis enfoncer le tube à travers l’écrou "
    "jusqu’au trait et serrer l’écrou à la main, puis d’un quart de tour à la clé."
)


def _sous_etapes_lavage() -> tuple[SousEtape, ...]:
    return (
        SousEtape(
            titre="Fabriquer le coffret de la nourrice",
            consignes=(
                "Aucun coffret du commerce n’est à la fois assez étroit et assez haut : il se "
                "fait en plaques de PVC expansé de 10 mm, {coffret} mm hors tout (hauteur × "
                "largeur × profondeur).",
                "Découper dans la plaque de 1 m² : {coffret_decoupe}.",
                "Coller les deux côtés, le dessus et le dessous sur le fond, puis la plaque de "
                "montage à plat contre le fond, à l’intérieur. Serrer et laisser prendre le temps "
                "écrit sur le pot.",
                "Percer à la scie cloche Ø 40 un trou dans le dessous, à {trou_arrivee} mm du "
                "flanc côté pignon, et deux dans le dessus, à {trou_facade} et {trou_arriere} mm "
                "de ce flanc, tous à {trou_fond} mm du dos du coffret. Y serrer un presse-étoupe "
                "par son contre-écrou.",
                "Boulonner la porte sur ses deux charnières et ses deux grenouillères, puis "
                "coller le joint en mousse sur elle, en regard du bord du coffret.",
            ),
            pieces=_COFFRET,
            quincaillerie=(
                Quincaillerie("Colle pour PVC rigide", "COLLE-PVC-RIGIDE", _COFFRET_N),
                Quincaillerie("Joint en mousse EPDM 15×5", "JOINT-EPDM-15x5", _COFFRET_N),
                Quincaillerie("Charnière inox 40×40, deux", "CHARNIERE-INOX-40",
                              _fois(2, _COFFRET_N)),
                Quincaillerie("Grenouillère inox, deux", "GRENOUILLERE-INOX-90",
                              _fois(2, _COFFRET_N)),
                Quincaillerie("Vis M4×25, quatre par charnière et par grenouillère",
                              "INOX-TH-M4x25", _fois(16, _COFFRET_N)),
                Quincaillerie("Écrou frein M4, un par vis", "INOX-ECROU-FREIN-M4",
                              _fois(16, _COFFRET_N)),
                Quincaillerie("Presse-étoupe M40, un pour l’arrivée et un par ligne",
                              "PRESSE-ETOUPE-M40",
                              _n("Arrivée de la nourrice", "Raccord de la vanne")),
            ),
            outils=("Scie circulaire à lame fine", "Scie cloche Ø 40", "Perceuse et foret Ø 4,5",
                    "Serre-joints", "Clés plates de 7", "Équerre"),
            reglage=(
                "Porte fermée, le joint est écrasé tout autour : une feuille de papier prise "
                "dedans ne glisse pas. Un arrosage du dessus et de la porte au jet ne laisse "
                "aucune goutte à l’intérieur."
            ),
            vue=Vue(montrees=_COFFRET, cadre=_COFFRET, marge=80, direction=DERRIERE),
        ),
        SousEtape(
            titre="Fixer le coffret de la nourrice",
            consignes=(
                "Le coffret se fixe debout sur le mur du pignon technique, dans son angle "
                "arrière, derrière l’abri et hors de l’enclos : on l’ouvre debout depuis le sol, "
                "sans console devant soi.",
                "Visser deux équerres sur le bardage, dans l’ossature du pignon, l’une en "
                "haut, l’autre en bas (6×100), et y boulonner le flanc du coffret (M4×25), à "
                "{coffret_mur} mm du bardage, sa porte tournée vers l’arrière de l’abri.",
                "Son dessous est à {coffret_phe} cm au-dessus de la PHE ({coffret_sol} m du "
                "sol), son fond à {coffret_jeu} mm au-delà de la rive arrière du dernier bac "
                "de rétention : il ne touche ni la console ni le tapis.",
            ),
            pieces=_COFFRET,
            pose=False,
            quincaillerie=(
                Quincaillerie("Équerre galvanisée, deux pour le coffret", _EQUERRE,
                              _fois(2, _COFFRET_N)),
                Quincaillerie("Vis inox A2 6×100, deux par équerre, dans l’ossature", _VIS_100,
                              _fois(4, _COFFRET_N)),
                Quincaillerie("Vis M4×25, deux par équerre, dans le flanc du coffret",
                              "INOX-TH-M4x25", _fois(4, _COFFRET_N)),
                Quincaillerie("Écrou frein M4, un par vis", "INOX-ECROU-FREIN-M4",
                              _fois(4, _COFFRET_N)),
            ),
            outils=("Visseuse", "Niveau à bulle", "Mètre ruban et crayon"),
            reglage=(
                "Le coffret est d’aplomb (la bulle au milieu sur son flanc) et ne bouge pas "
                "quand on tire sa porte ; la porte s’ouvre en grand sans toucher le "
                "bardage, et le coffret ne dépasse pas de la face du préau."
            ),
            vue=Vue(montrees=_COFFRET, cadre=_COFFRET, marge=150, direction=DERRIERE),
        ),
        SousEtape(
            titre="Amener l’arrivée d’eau",
            consignes=(
                "L’arrivée est un tube PE 25 de {arrivee_long} m qui part du dos du coffret "
                "technique, où sont la vanne générale et le compteur. La vanne générale "
                "reste fermée jusqu’au réglage du réducteur.",
                "Le faire passer au-dessus du plateau et des bras, {arrivee_sous} mm sous le "
                "coffret de la nourrice, puis le faire entrer par le presse-étoupe du fond "
                "du coffret, droit jusqu’au réducteur.",
                _COMPRESSION,
                "L’attacher au caillebotis du plateau et aux bras tous les {collier} cm.",
            ),
            pieces=_ARRIVEE,
            quincaillerie=(
                Quincaillerie("Raccord à compression PE 25 × ¾″ mâle, un à chaque bout",
                              "RACCORD-PE-25-M34", _fois(2, _n("Arrivée de la nourrice"))),
                Quincaillerie("Attache résistante aux UV, tous les 50 cm", "ATTACHE-UV-9x185",
                              _colliers("Arrivée de la nourrice ")),
            ),
            outils=("Coupe-tube PE", "Clé à molette", "Feutre", "Pince coupante"),
            reglage=(
                "Le tube ne fait aucun pli ni point haut entre les deux coffrets, et le "
                "presse-étoupe serré tient le tube : il ne glisse pas quand on le tire."
            ),
            vue=Vue(montrees=_ARRIVEE, contexte=_COFFRET, cadre=_ARRIVEE, marge=100,
                    direction=DERRIERE),
        ),
        SousEtape(
            titre="Monter le réducteur de pression",
            consignes=(
                "Le réducteur abaisse la pression du réseau à celle que demandent les buses. "
                "Il se monte debout au bout de l’arrivée, son corps à partir de "
                "{reducteur_z} mm au-dessus du dessous du coffret.",
                "Garnir ses filetages de ruban PTFE (cinq tours dans le sens du vissage), "
                "le visser sur le raccord de l’arrivée, la flèche de son corps vers le "
                "haut, dans le sens de l’eau, et sa vis de réglage tournée vers la porte.",
            ),
            pieces=_REDUCTEUR,
            quincaillerie=(
                Quincaillerie("Ruban PTFE, deux rouleaux pour tout le lavage", "RUBAN-PTFE",
                              _fois(2, _n("Réducteur de pression"))),
            ),
            outils=("Deux clés à molette",),
            reglage=(
                "La flèche monte, dans le sens de l’eau, et la vis de réglage se tourne à "
                "la main depuis la porte ouverte."
            ),
            vue=Vue(montrees=_REDUCTEUR, contexte=_ARRIVEE, cadre=_REDUCTEUR, marge=120,
                    direction=DERRIERE),
        ),
        SousEtape(
            titre="Monter la nourrice",
            consignes=(
                "La nourrice se monte en raccords laiton ¾″, au ruban PTFE. Sur la sortie du "
                "réducteur, de bas en haut : un mamelon, un té réduit (branche ½″ vers la porte, "
                "pour le manomètre), un mamelon, un second té réduit (branche ½″ à l’opposé "
                "du pignon, pour la purge), un mamelon et le té égal.",
                "Le haut du té égal est le départ de la façade. Sur sa branche, tournée à "
                "l’opposé du pignon, visser le tube fileté de 60 mm puis le coude, vers le haut : "
                "c’est le départ de l’arrière, à {vannes_ecart} mm de l’autre.",
                "L’axe de la colonne est à {nourrice_axe} mm de la plaque de montage ; la tenir "
                "par deux colliers, chacun sur une vis M8 qui traverse la plaque et le fond. "
                "Mesurer d’abord la pièce serrée : le collier prend de 32 à 36 mm.",
                "Le té égal et le coude ont leur axe à {barre_z} mm au-dessus du dessous du "
                "coffret ({barre_sol} m du sol).",
            ),
            pieces=_NOURRICE,
            quincaillerie=(
                Quincaillerie("Té réduit laiton ¾″ × ½″ × ¾″, deux", "TE-LAITON-34-12",
                              _fois(2, _n("Nourrice"))),
                Quincaillerie("Mamelon laiton ¾″, trois dans la colonne", "MAMELON-LAITON-34",
                              _fois(3, _n("Nourrice"))),
                Quincaillerie("Tube fileté laiton ¾″ de 60 mm", "MAMELON-LAITON-34x60",
                              _n("Nourrice")),
                Quincaillerie("Coude laiton ¾″", "COUDE-LAITON-34", _n("Nourrice")),
                Quincaillerie("Collier isophonique 32–36 mm, deux", "COLLIER-ISO-33",
                              _fois(2, _n("Nourrice"))),
                Quincaillerie("Vis M8×50, une par collier", "INOX-TH-M8x50",
                              _fois(2, _n("Nourrice"))),
                Quincaillerie("Rondelle M8, une par collier", "INOX-RONDELLE-M8",
                              _fois(2, _n("Nourrice"))),
            ),
            outils=("Ruban PTFE", "Deux clés à molette", "Clé plate de 13", "Niveau à bulle"),
            reglage=(
                "La nourrice est d’aplomb et son tube de 60 de niveau (la bulle au milieu), les "
                "deux départs verticaux ; elle ne bouge pas dans ses colliers."
            ),
            vue=Vue(montrees=_NOURRICE, contexte=_REDUCTEUR + _ARRIVEE, cadre=_NOURRICE,
                    marge=100, direction=DERRIERE),
        ),
        SousEtape(
            titre="Visser le manomètre",
            consignes=(
                "Le manomètre (0 à 6 bar, cadran Ø 63) montre la pression réglée par le "
                "réducteur : on le lit porte ouverte.",
                "Visser la réduction dans la branche du premier té, puis le manomètre dans la "
                "réduction, à {manometre_z} mm au-dessus du dessous du "
                "coffret ({manometre_sol} m du sol), cadran tourné vers la "
                "porte, en serrant par son six-pans, jamais par le boîtier.",
            ),
            pieces=_MANOMETRE,
            quincaillerie=(
                Quincaillerie("Réduction laiton ½″ mâle × ¼″ femelle",
                              "REDUCTION-LAITON-12-14", _n("Manomètre")),
            ),
            outils=("Ruban PTFE", "Clé à molette"),
            reglage=(
                "Sans eau, l’aiguille est sur 0 ; le cadran se lit droit, debout devant la "
                "porte ouverte."
            ),
            vue=Vue(montrees=_MANOMETRE, contexte=_NOURRICE + _REDUCTEUR, cadre=_MANOMETRE,
                    marge=100, direction=DERRIERE),
        ),
        SousEtape(
            titre="Visser le robinet de purge",
            consignes=(
                "Le robinet de purge, au point bas de la nourrice, la vide avant le gel.",
                "Le visser par son bout mâle dans la branche du second té, à {purge_z} mm "
                "au-dessus du dessous du coffret ({purge_sol} m du sol), levier tourné vers la porte, et le fermer.",
            ),
            pieces=_PURGE,
            outils=("Ruban PTFE", "Clé à molette"),
            reglage=(
                "Fermé, le levier est en travers du robinet ; ouvert, dans son axe. Il se "
                "manœuvre d’une main, porte ouverte, et un récipient tient dessous."
            ),
            vue=Vue(montrees=_PURGE, contexte=_NOURRICE + _MANOMETRE + _REDUCTEUR,
                    cadre=_PURGE, marge=100, direction=DERRIERE),
        ),
        SousEtape(
            titre="Monter les deux vannes motorisées",
            consignes=(
                "Une vanne à bille motorisée 24 V par zone : elle ouvre ou ferme la ligne de "
                "sa zone, et ses contacts de position disent au boîtier si elle est ouverte.",
                "Visser chaque corps de vanne debout sur son départ par un mamelon, sa "
                "platine vers la porte, puis y emboîter son servomoteur : "
                "celle de la façade sur le départ le plus proche du pignon, celle de "
                "l’arrière sur l’autre, {vannes_ecart} mm plus loin.",
                "Elles se branchent en 24 V au coffret technique, jamais sur le secteur. Sans "
                "courant, une vanne reste où elle est : ouverte, elle ne se referme pas seule.",
            ),
            pieces=_VANNES,
            quincaillerie=(
                Quincaillerie("Mamelon laiton ¾″, un sous chaque vanne", "MAMELON-LAITON-34",
                              _n("Vanne à bille motorisée")),
                Quincaillerie("Servomoteur 24 V, un par vanne", "SERVOMOTEUR-24V-S90",
                              _n("Vanne à bille motorisée")),
                Quincaillerie("Câble M12 5 pôles de 5 m, un par servomoteur", "CABLE-M12-5",
                              _n("Vanne à bille motorisée")),
            ),
            outils=("Ruban PTFE", "Deux clés à molette", "Tournevis d’électricien"),
            reglage=(
                "Au repos, les deux vannes sont fermées. Commandée depuis le coffret "
                "technique, chacune s’ouvre puis se referme, et le boîtier lit sa position."
            ),
            vue=Vue(montrees=_VANNES, contexte=_NOURRICE + _MANOMETRE + _PURGE,
                    cadre=_VANNES, marge=100, direction=DERRIERE),
        ),
        SousEtape(
            titre="Régler le réducteur et éprouver la nourrice",
            consignes=(
                "Vannes de zone et purge fermées, ouvrir la vanne générale au coffret "
                "technique : la nourrice se remplit.",
                "Desserrer le contre-écrou du réducteur, s’il en a un, et tourner sa vis (vers la droite "
                "pour monter, vers la gauche pour baisser) jusqu’à lire {reglage} bar au "
                "manomètre, puis resserrer le contre-écrou.",
                "Ce réglage donne {pression_buses} bar aux buses : il compense la montée de "
                "{denivele} m jusqu’aux buses de la façade ({montee_bar} bar) et les pertes "
                "du tube et de ses coudes ({tuyau_bar} bar).",
                "Essai d’étanchéité : refermer la vanne générale et attendre quinze minutes.",
            ),
            pieces=_REDUCTEUR + _MANOMETRE + _VANNES,
            pose=False,
            outils=("Clé à molette", "Chiffon sec", "Montre"),
            reglage=(
                "Le manomètre affiche {reglage} bar, et quinze minutes plus tard l’aiguille "
                "n’a pas bougé : aucun raccord ne fuit (un chiffon sec passé sur chacun "
                "reste sec)."
            ),
            vue=Vue(montrees=_REDUCTEUR + _MANOMETRE + _VANNES,
                    contexte=_NOURRICE + _PURGE + _ARRIVEE,
                    cadre=_NOURRICE, marge=150, direction=DERRIERE),
        ),
        SousEtape(
            titre="Visser les raccords des lignes sur les vannes",
            consignes=(
                "Chaque ligne commence par un raccord à compression PE 25 × ¾″ mâle, vissé "
                "sur la sortie de sa vanne (ruban PTFE), dans le coffret. Le tube de la ligne "
                "y descendra par le presse-étoupe du dessus.",
            ),
            pieces=_RACCORDS,
            outils=("Ruban PTFE", "Clé à molette"),
            reglage=(
                "Chaque raccord est droit, dans l’axe du presse-étoupe au-dessus de lui : un bout "
                "de tube passé dedans y entre sans forcer."
            ),
            vue=Vue(montrees=_RACCORDS, contexte=_VANNES + _NOURRICE, cadre=_RACCORDS, marge=150,
                    direction=DERRIERE),
        ),
        SousEtape(
            titre="Monter la ligne de l’arrière",
            consignes=(
                "Les lignes sont en tube polyéthylène PE 25 ; chaque changement de direction "
                "est un coude à compression. " + _COMPRESSION,
                "Enfoncer le tube dans son raccord par le presse-étoupe du dessus du coffret et "
                "serrer celui-ci, puis monter droit contre le pignon sur {montee_long} m, "
                "filer vers la façade jusqu’au passage de la ligne, à {passage} cm de la face "
                "intérieure du mur arrière, et entrer dans l’abri par lui.",
                "Dedans, monter jusqu’à la hauteur des buses de l’arrière, revenir contre le "
                "mur arrière, à {ligne_recul} mm de sa face intérieure, et le longer jusqu’au "
                "pignon opposé : {ligne_arr} m de tube en tout.",
                "Fixer le tube tous les {collier} cm avec un collier ; le long du mur, "
                "marquer la place de chaque té (ils se posent "
                "après les deux lignes).",
            ),
            pieces=_LIGNE_ARR,
            quincaillerie=(
                Quincaillerie("Collier clip pour tube Ø 25, tous les 50 cm", "COLLIER-PE-25",
                              _colliers("Ligne de lavage " + _ARR)),
                Quincaillerie("Vis inox A2 4×30, une par collier", _VIS_30,
                              _colliers("Ligne de lavage " + _ARR)),
            ),
            outils=("Coupe-tube PE", "Clé à molette", "Visseuse", "Feutre",
                    "Niveau à bulle", "Mètre ruban", "Escabeau"),
            reglage=(
                "Chaque tronçon couché est de niveau ou descend à peine vers la vanne, "
                "jamais vers le bouchon : à la purge, toute l’eau redescend vers la nourrice. "
                "Aucun tube ne passe sous la hauteur de circulation."
            ),
            vue=Vue(montrees=_LIGNE_ARR, contexte=_COFFRET + ("Raccord de la vanne " + _ARR,),
                    direction=DERRIERE),
        ),
        SousEtape(
            titre="Monter la ligne de la façade",
            consignes=(
                "Même tube, mêmes raccords. Par son presse-étoupe, depuis son raccord, monter droit contre le "
                "pignon, filer vers la façade, entrer par le même passage que la ligne de "
                "l’arrière, puis filer contre le pignon, au-dessus des gaines, jusqu’au "
                "Couloir.",
                "Juste avant le Couloir ({couloir} cm depuis la façade), monter jusqu’à la "
                "hauteur des buses de la façade, rejoindre le mur de façade à {ligne_recul} "
                "mm de sa face intérieure et le longer jusqu’au pignon opposé : {ligne_fac} "
                "m de tube en tout.",
                "Fixer le tube tous les {collier} cm avec un collier ; le long du mur, "
                "marquer la place de chaque té.",
            ),
            pieces=_LIGNE_FAC,
            quincaillerie=(
                Quincaillerie("Collier clip pour tube Ø 25, tous les 50 cm", "COLLIER-PE-25",
                              _colliers("Ligne de lavage " + _FAC)),
                Quincaillerie("Vis inox A2 4×30, une par collier", _VIS_30,
                              _colliers("Ligne de lavage " + _FAC)),
            ),
            outils=("Coupe-tube PE", "Clé à molette", "Visseuse", "Feutre",
                    "Niveau à bulle", "Mètre ruban", "Escabeau"),
            reglage=(
                "Comme la ligne de l’arrière : chaque tronçon couché descend à peine vers "
                "la vanne, et le Couloir garde sa hauteur libre, la ligne au-dessus."
            ),
            vue=Vue(montrees=_LIGNE_FAC, contexte=_COFFRET + ("Raccord de la vanne " + _FAC,)),
        ),
        SousEtape(
            titre="Poser les tés des buses",
            consignes=(
                "{buses_mur} tés par mur, {buses} en tout : la première buse à {buse_1} mm "
                "de la face intérieure du pignon technique, puis une tous les {buse_pas} mm.",
                "À chaque marque, couper le tube au coupe-tube et serrer les deux bouts dans "
                "le té, comme un raccord à compression, sa dérivation ½″ mâle tournée vers "
                "le bas.",
            ),
            pieces=("Té de la buse ",),
            outils=("Coupe-tube PE", "Clé à molette", "Mètre ruban", "Escabeau"),
            reglage=(
                "Chaque dérivation est verticale, vers le sol (un niveau posé contre elle) : "
                "la buse arrosera droit vers le bas, devant le mur."
            ),
            vue=Vue(montrees=_TE_1, contexte=_MUR_ARR, cadre=_TE_1, marge=150,
                    direction=DERRIERE),
        ),
        SousEtape(
            titre="Fermer les lignes par leur bouchon",
            consignes=(
                "Serrer un bouchon à compression au bout de chaque ligne, {bouchon_depasse} "
                "mm au-delà de sa dernière buse.",
            ),
            pieces=("Bouchon de la ligne ",),
            outils=("Coupe-tube PE", "Clé à molette"),
            reglage=(
                "Le bouchon est serré jusqu’en butée, le tube enfoncé jusqu’au trait de "
                "feutre."
            ),
            vue=Vue(montrees=("Bouchon de la ligne " + _ARR + "1",), contexte=_MUR_ARR,
                    cadre=("Bouchon de la ligne " + _ARR + "1",), marge=200,
                    direction=DERRIERE),
        ),
        SousEtape(
            titre="Visser les adaptateurs PA-8S",
            consignes=(
                "L’adaptateur PA-8S fait la liaison entre la dérivation ½″ du té et la "
                "buse, et la descend {te_sous} mm sous l’axe de la ligne.",
                "En essayer un sur un té avant d’acheter les autres : sa page laisse un doute "
                "entre deux filetages ½″ (BSP ou NPT).",
                "Le visser à la main sur la dérivation (ruban PTFE sur le filetage du té), "
                "sans outil.",
            ),
            pieces=("Adaptateur PA-8S ",),
            outils=("Ruban PTFE", "Escabeau"),
            reglage="L’adaptateur est vertical et serré à la main : il ne tourne plus sur le té.",
            vue=Vue(montrees=_ADAPTATEUR_1, contexte=_TE_1 + _MUR_ARR, cadre=_ADAPTATEUR_1,
                    marge=120, direction=DERRIERE),
        ),
        SousEtape(
            titre="Visser et orienter les buses",
            consignes=(
                "Une buse Rain Bird 8 VAN par adaptateur, vissée à la main, sans ruban : le "
                "dessous des buses à {buse_fac} m du sol de l’abri côté façade, {buse_arr} m côté "
                "arrière.",
                "Régler chaque buse en demi-cercle : tourner sa couronne jusqu’à ce que le "
                "secteur ouvert fasse un demi-tour, puis tourner la buse pour que ce "
                "demi-cercle soit devant le mur, ses deux bords le long du mur.",
            ),
            pieces=("Buse 8 VAN ",),
            outils=("Escabeau", "Petit tournevis plat"),
            reglage=(
                "Zone ouverte, chaque buse arrose en demi-cercle devant son mur, ses deux "
                "bords le long du mur : le mur au-dessus reste sec, et les jets de deux "
                "buses voisines se rejoignent. La vis du dessus raccourcit la portée si un "
                "jet mouille au-delà de ce qu’il doit laver."
            ),
            vue=Vue(montrees=_BUSE_1, contexte=_ADAPTATEUR_1 + _TE_1, cadre=_BUSE_1,
                    marge=100, direction=DERRIERE),
        ),
        SousEtape(
            titre="Essayer le lavage et le purger avant le gel",
            consignes=(
                "Rouvrir la vanne générale, puis ouvrir la vanne de la zone façade depuis le "
                "coffret technique : ses {buses_mur} buses arrosent. La refermer, puis "
                "faire de même avec la zone arrière.",
                "Avant le gel : fermer la vanne générale, ouvrir les deux vannes de zone, "
                "puis le robinet de purge, un seau dessous, et le laisser ouvert jusqu’à "
                "la dernière goutte ; les lignes se vident vers la nourrice. Le réducteur, "
                "sous la purge, garde son eau : desserrer le raccord de l’arrivée sous lui "
                "pour le vider.",
            ),
            pieces=_MANOMETRE + _PURGE + _VANNES + ("Buse 8 VAN ",),
            pose=False,
            outils=("Seau", "Chiffon sec", "Clé à molette"),
            reglage=(
                "Zone ouverte, l’aiguille du manomètre reste près de {reglage} bar, chaque "
                "buse arrose son demi-cercle et aucun raccord ne goutte, de la nourrice au "
                "bouchon. Après la purge, plus rien ne coule ni de la purge ni des buses."
            ),
            vue=Vue(montrees=_MANOMETRE + _PURGE + _VANNES,
                    contexte=_NOURRICE + _REDUCTEUR + _RACCORDS,
                    cadre=_NOURRICE + _RACCORDS, marge=120, direction=DERRIERE),
        ),
    )


LAVAGE = Guide(
    bloc=nettoyage.GROUPE_LAVAGE,
    fichier="guide-lavage.json",
    prefixe="guide-lavage",
    titre="Lavage",
    introduction=(
        "Ce bloc se monte à l’étape « {etape} », une fois le préau clos et l’intérieur "
        "doublé. On fabrique d’abord le coffret de la nourrice, puis on la monte, dans le sens de l’eau : son coffret sur le "
        "pignon technique, l’arrivée depuis le coffret technique, le réducteur, la "
        "nourrice, le manomètre, la purge et les deux vannes ; on règle le réducteur et "
        "on éprouve la nourrice avant de lui raccorder quoi que ce soit. Puis les deux "
        "lignes, une par zone (façade, arrière), leurs tés, leurs bouchons, et enfin les "
        "{buses} buses. Les vues de la nourrice la montrent coffret ouvert, depuis sa "
        "porte ; celles des tés, des adaptateurs et des buses, la première buse de "
        "l’arrière."
    ),
    sous_etapes=_sous_etapes_lavage(),
    cotes=_cotes_lavage,
)

GUIDES = (TAPIS, BACS, LAVAGE)


# --- Données -----------------------------------------------------------------


def etape(guide: Guide) -> etapes.Etape:
    return next(e for e in etapes.ETAPES if guide.bloc in e.groupes)


def reperes(modele: Modele, guide: Guide) -> dict[str, int]:
    """Le repère de chaque désignation : son rang de première apparition dans les
    sous-étapes."""
    ordre: dict[str, int] = {}
    for s in guide.sous_etapes:
        for p in pieces(modele, s.pieces):
            ordre.setdefault(p.designation, len(ordre) + 1)
    return ordre


def reperes_quincaillerie(guide: Guide) -> dict[str, str]:
    """Le repère de chaque référence de quincaillerie : une lettre, dans
    l’ordre de première apparition (les pièces ont les chiffres)."""
    ordre: dict[str, str] = {}
    for s in guide.sous_etapes:
        for q in s.quincaillerie:
            if q.reference:
                ordre.setdefault(q.reference, chr(ord("A") + len(ordre)))
    return ordre


def fiche(produit: Produit, article, cotes_piece: dict[str, object]) -> dict:
    """Ce que la page dit du produit réel : son nom, sa fiche, ses cotes de
    montage, son prix, ou ce qu’il faut demander au devis."""
    return {
        "nature": produit.nature,
        "produit": produit.produit,
        "vendeur": produit.vendeur,
        "url": produit.url,
        "cotes": [c.format(**cotes_piece) for c in produit.cotes],
        "a_mesurer": [f"{c.format(**cotes_piece)} : {A_MESURER}" for c in produit.a_mesurer],
        "fabrication": produit.fabrication.format(**cotes_piece),
        "prix": {"montant_eur": article.prix_unitaire, "unite": article.unite_achat,
                 "date": article.date_releve.isoformat(), "sur_devis": article.type_fournisseur == "sur devis"},
    }


def vue_svg(guide: Guide, numero: int) -> str:
    return f"{guide.prefixe}-{numero:02d}.svg"


def donnees(modele: Modele, guide: Guide) -> dict:
    """Le guide tel que la page du site le lit."""
    numeros = reperes(modele, guide)
    valeurs = {"etape": etape(guide).nom, **guide.cotes(modele)}
    bloc = modele.groupe(guide.bloc)
    prix, produits = table_versionnee(), produits_versionnes()
    lettres = reperes_quincaillerie(guide)
    liste = []
    for designation, numero in numeros.items():
        siennes = [p for p in bloc if p.designation == designation]
        variantes = Counter((p.section, p.longueur_mm) for p in siennes)
        reference = reference_debit(siennes[0])
        liste.append({
            "repere": numero,
            "designation": designation,
            "quantite": sum(variantes.values()),
            "dimensions": [{"section": s, "longueur_mm": l, "quantite": q}
                           for (s, l), q in sorted(variantes.items(), key=lambda v: (v[0][0], -v[0][1]))],
            "reference": reference,
            "fiche": fiche(produits[reference], prix[reference], valeurs),
        })
    sous_etapes = []
    for i, s in enumerate(guide.sous_etapes, start=1):
        comptes = Counter(p.designation for p in pieces(modele, s.pieces))
        montrees = {p.designation for p in pieces(modele, s.vue.montrees)}
        sous_etapes.append({
            "numero": i,
            "titre": s.titre,
            "pose": s.pose,
            "pieces": [{"repere": numeros[d], "designation": d, "quantite": q}
                       for d, q in sorted(comptes.items(), key=lambda c: numeros[c[0]])],
            "quincaillerie": [{"article": q.article, "reference": q.reference or "",
                               "repere": lettres.get(q.reference, ""),
                               "fournie_avec": q.fournie_avec,
                               "quantite": math.ceil(round(q.compte(bloc), 6)),
                               "fiche": fiche(produits[q.reference], prix[q.reference], valeurs)
                               if q.reference else None}
                              for q in s.quincaillerie],
            "outils": list(s.outils),
            "consignes": [c.format(**valeurs) for c in s.consignes],
            "reglage": s.reglage.format(**valeurs),
            "vue": f"/plans/{vue_svg(guide, i)}",
            "reperes": sorted(numeros[d] for d in montrees),
        })
    e = etape(guide)
    return {
        "bloc": guide.bloc,
        "titre": guide.titre,
        "etape": {"numero": e.numero, "nom": e.nom},
        "introduction": guide.introduction.format(**valeurs),
        "pieces": liste,
        "quincaillerie": [
            {"repere": lettre, "reference": reference, "article": prix[reference].article,
             "quantite": sum(q["quantite"] for s in sous_etapes for q in s["quincaillerie"]
                             if q["reference"] == reference),
             "fiche": fiche(produits[reference], prix[reference], valeurs)}
            for reference, lettre in lettres.items()],
        "sous_etapes": sous_etapes,
    }


# --- Vues --------------------------------------------------------------------


def _decoupees(modele: Modele, noms: tuple[str, ...], cadre) -> list[tuple[Piece, Part.Shape]]:
    sortie = []
    for p in pieces(modele, noms):
        forme = p.forme
        if cadre is not None:
            if not forme.BoundBox.intersect(cadre):
                continue
            forme = forme.common(Part.makeBox(cadre.XLength, cadre.YLength, cadre.ZLength,
                                              V(cadre.XMin, cadre.YMin, cadre.ZMin)))
            if forme.isNull() or forme.Volume < 1e-3:
                continue
        sortie.append((p, forme))
    return sortie


def _distance(p, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    longueur = dx * dx + dy * dy
    t = 0.0 if longueur == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / longueur))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


class _Grille:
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
        return any(_distance(p, a, b) <= TOLERANCE for a, b in self.cases.get(case, ()))


def _milieu(trait):
    a, b = trait[0], trait[1]
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def _perimetre(x0, y0, x1, y1):
    """Aller et retour entre un point du bord d’un rectangle et sa position le
    long du bord, dans le sens des aiguilles d’une montre depuis le coin haut
    gauche (y vers le bas)."""
    w, h = x1 - x0, y1 - y0
    total = 2 * (w + h)

    def vers_t(p):
        x, y = p
        if abs(y - y0) < 1e-6:
            return x - x0
        if abs(x - x1) < 1e-6:
            return w + y - y0
        if abs(y - y1) < 1e-6:
            return w + h + x1 - x
        return 2 * w + h + y1 - y

    def vers_point(t):
        t %= total
        if t <= w:
            return (x0 + t, y0)
        if t <= w + h:
            return (x1, y0 + t - w)
        if t <= 2 * w + h:
            return (x1 - (t - w - h), y1)
        return (x0, y1 - (t - 2 * w - h))

    return vers_t, vers_point, total


def _sur_le_bord(centre, cible, x0, y0, x1, y1):
    """Le point du bord du rectangle sur la demi-droite du centre vers la cible."""
    dx, dy = cible[0] - centre[0], cible[1] - centre[1]
    if abs(dx) < 1e-6 and abs(dy) < 1e-6:
        dx, dy = 1.0, -1.0
    ts = []
    if dx:
        ts += [(x1 - centre[0]) / dx, (x0 - centre[0]) / dx]
    if dy:
        ts += [(y1 - centre[1]) / dy, (y0 - centre[1]) / dy]
    t = min(t for t in ts if t > 0)
    x = min(max(centre[0] + t * dx, x0), x1)
    y = min(max(centre[1] + t * dy, y0), y1)
    # Recaler exactement sur le côté le plus proche.
    ecarts = {(x0, None): abs(x - x0), (x1, None): abs(x - x1),
              (None, y0): abs(y - y0), (None, y1): abs(y - y1)}
    (cx, cy), _ = min(ecarts.items(), key=lambda e: e[1])
    return (x if cx is None else cx, y if cy is None else cy)


def svg(modele: Modele, guide: Guide, numero: int) -> str:
    sous_etape = guide.sous_etapes[numero - 1]
    vue = sous_etape.vue
    numeros = reperes(modele, guide)
    cadre = None
    if vue.cadre:
        cadre = pieces(modele, vue.cadre)[0].forme.BoundBox
        for p in pieces(modele, vue.cadre)[1:]:
            cadre.add(p.forme.BoundBox)
        cadre.enlarge(vue.marge)
    montrees = _decoupees(modele, vue.montrees, cadre)
    contexte = _decoupees(modele, vue.contexte, cadre)
    if not montrees:
        raise ValueError(f"{vue_svg(guide, numero)} : aucune pièce montrée dans le cadre")

    toutes = [f for _, f in montrees + contexte]
    boite = toutes[0].BoundBox
    for f in toutes[1:]:
        boite.add(f.BoundBox)
    facteur = max(1.0, DIAGONALE / boite.DiagonalLength)
    centre = boite.Center

    def agrandie(forme):
        copie = forme.copy()
        copie.scale(facteur, centre)
        return copie

    par_designation: dict[str, list[Part.Shape]] = {}
    for p, f in montrees:
        par_designation.setdefault(p.designation, []).append(agrandie(f))
    ensemble = projeter([agrandie(f) for f in toutes], vue.direction)
    seules = {d: projeter(formes, vue.direction) for d, formes in par_designation.items()}
    grilles = {d: _Grille(v.traits) for d, v in seules.items()}

    poses, deja = [], []
    par_piece: dict[str, list] = {d: [] for d in seules}
    for trait in ensemble.traits:
        m = _milieu(trait)
        trouvee = next((d for d in sorted(grilles, key=lambda d: numeros[d])
                        if grilles[d].touche(m)), None)
        if trouvee is None:
            deja.append(trait)
        else:
            poses.append(trait)
            par_piece[trouvee].append(trait)

    u0, v0, u1, v1 = ensemble.boite()
    largeur, hauteur = max(u1 - u0, 1e-6), max(v1 - v0, 1e-6)
    echelle = min((LARGEUR_MAX - 2 * MARGE) / largeur, (HAUTEUR_MAX - 2 * MARGE) / hauteur)
    w = round(largeur * echelle + 2 * MARGE)
    h = round(hauteur * echelle + 2 * MARGE)

    def ecran(p):
        return (MARGE + (p[0] - u0) * echelle, MARGE + (v1 - p[1]) * echelle)

    def point(p):
        x, y = ecran(p)
        return f"{_nombre(x)} {_nombre(y)}"

    def chemin(traits):
        return "".join("M" + "L".join(point(p) for p in trait) for trait in traits)

    # Les repères : chacun relié au point visible de sa pièce le plus proche
    # du centre de sa vue seule, posé sur un rectangle autour du dessin.
    ancres = []
    for d in sorted(seules, key=lambda d: numeros[d]):
        a0, b0, a1, b1 = seules[d].boite()
        milieu = ((a0 + a1) / 2, (b0 + b1) / 2)
        candidats = [p for t in (par_piece[d] or seules[d].traits) for p in t]
        ancre = min(candidats, key=lambda p: (math.hypot(p[0] - milieu[0], p[1] - milieu[1]), p))
        ancres.append((numeros[d], ecran(ancre)))
    bord = (RAYON + 4, RAYON + 4, w - RAYON - 4, h - RAYON - 4)
    vers_t, vers_point, _ = _perimetre(*bord)
    centre_ecran = (w / 2, h / 2)
    places = sorted((vers_t(_sur_le_bord(centre_ecran, a, *bord)), n, a) for n, a in ancres)
    espaces = []
    precedent = None
    for t, n, a in places:
        if precedent is not None:
            t = max(t, precedent + 2 * RAYON + ECART)
        espaces.append((t, n, a))
        precedent = t

    reperes_svg = []
    for t, n, (ax, ay) in sorted(espaces, key=lambda e: e[1]):
        bx, by = vers_point(t)
        longueur = math.hypot(ax - bx, ay - by) or 1.0
        dx, dy = (ax - bx) / longueur, (ay - by) / longueur
        reperes_svg.append(
            f'<line x1="{_nombre(bx + dx * RAYON)}" y1="{_nombre(by + dy * RAYON)}" '
            f'x2="{_nombre(ax)}" y2="{_nombre(ay)}" stroke="{COULEUR_REPERE}" stroke-width="1"/>\n'
            f'<circle cx="{_nombre(ax)}" cy="{_nombre(ay)}" r="2" fill="{COULEUR_REPERE}"/>\n'
            f'<circle cx="{_nombre(bx)}" cy="{_nombre(by)}" r="{RAYON}" fill="#ffffff" '
            f'stroke="{COULEUR_REPERE}" stroke-width="1.5"/>\n'
            f'<text x="{_nombre(bx)}" y="{_nombre(by)}" class="repere" text-anchor="middle" '
            f'dominant-baseline="central" font-family="sans-serif" font-size="12" '
            f'font-weight="bold" fill="{COULEUR_REPERE}">{n}</text>\n'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" role="img">\n'
        f"<title>{guide.titre}, sous-étape {numero} : {sous_etape.titre}, vue tirée du modèle"
        f"</title>\n"
        f'<path class="deja" d="{chemin(deja)}" fill="none" stroke="{TRAIT_DEJA}" '
        f'stroke-width="0.9" stroke-linecap="round" stroke-linejoin="round"/>\n'
        f'<path class="pose" d="{chemin(poses)}" fill="none" stroke="{TRAIT_POSE}" '
        f'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>\n'
        + "".join(reperes_svg)
        + "</svg>\n"
    )


def svgs(modele: Modele, guide: Guide) -> dict[str, str]:
    return {vue_svg(guide, i): svg(modele, guide, i)
            for i in range(1, len(guide.sous_etapes) + 1)}


def livrables(modele: Modele) -> dict[str, str]:
    """Le JSON et les vues de chaque guide, à écrire avec les livrables."""
    sorties: dict[str, str] = {}
    for guide in GUIDES:
        sorties[guide.fichier] = json.dumps(donnees(modele, guide), ensure_ascii=False,
                                            indent=2) + "\n"
        sorties.update(svgs(modele, guide))
    return sorties
