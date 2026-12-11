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
  la sous-étape pose en trait fort, ce qui est déjà posé en trait léger, et un
  repère numéroté relié à chaque pièce posée.

Ce format est celui des trois blocs du nettoyage ; le premier est le Tapis et
les bacs de rétention (TAPIS), le deuxième les Bacs à fientes et le filtre de
la console (BACS, ticket #46). Les guides s’écrivent en JSON (lu par la page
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

from alektor import etapes, nettoyage, pignon
from alektor.chiffrage import _n, _par
from alektor.dessin import projeter
from alektor.illustrations import _n as _nombre
from alektor.modele import Modele
from alektor.piece import Piece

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
TRAIT_POSE = "#2f3b45"
TRAIT_DEJA = "#aab5bf"
COULEUR_REPERE = "#b5532a"

Compte = Callable[[list[Piece]], float]


@dataclass(frozen=True)
class Vue:
    """La vue d’une sous-étape. Un nom qui finit par une espace est un préfixe
    (toutes les pièces dont le nom commence ainsi), sinon le nom exact d’une
    pièce. `montrees` sont dessinées en trait fort et repérées, `contexte` en
    trait léger ; tout est découpé dans la boîte des pièces du `cadre`,
    agrandie de `marge` mm (le zoom)."""

    montrees: tuple[str, ...]
    contexte: tuple[str, ...] = ()
    cadre: tuple[str, ...] = ()
    marge: float = 300.0
    direction: tuple[float, float, float] = COTE_PIGNON


@dataclass(frozen=True)
class Quincaillerie:
    """`reference` : la référence de prix.csv, comptée par la liste chiffrée ;
    None pour ce qui est fourni avec une pièce, ou que la liste chiffrée ne
    compte pas encore (l’article le dit)."""

    article: str
    reference: str | None
    compte: Compte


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
_RIVES_B1 = ("Rive de bac bande 1 ",)


def _section_largeur(section: str) -> int:
    return int(section.rsplit("largeur ", 1)[1])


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
                "Débiter le fond de la bande dans du contreplaqué CTBX 15 mm : "
                "{fond_largeur} × {fond_long} mm.",
                "Percer le trou de l’évacuation à la scie cloche, Ø {evacuation} mm, au "
                "point bas : son centre à {ev_bout} mm du bout côté pignon et à "
                "{ev_bord} mm du bord côté façade, entre deux tasseaux.",
                "Poser le fond sur les tasseaux, le trou côté pignon technique, et le "
                "visser dans chaque tasseau tous les 30 cm.",
            ),
            pieces=("Fond de bac ",),
            quincaillerie=(
                Quincaillerie("Vis inox A2 5×60, tous les 30 cm sur chaque tasseau", _VIS,
                              _par(300, "Tasseau de bac", plus=1)),
            ),
            outils=("Scie circulaire", "Visseuse", "Scie cloche Ø 40", "Mètre ruban"),
            reglage=(
                "Le fond porte partout : appuyé à la main, il ne fléchit nulle part, aucun "
                "jour entre lui et un tasseau. Le trou de l’évacuation tombe entre deux "
                "tasseaux, au-dessus de la console."
            ),
            vue=Vue(montrees=("Fond de bac " + _B1,), contexte=("Tasseau de bac " + _B1,),
                    cadre=("Évacuation de bac " + _B1,), marge=650),
        ),
        SousEtape(
            titre="Poser la bonde de l’évacuation",
            consignes=(
                "Glisser la bonde dans le trou du fond par le dessus, sa collerette à plat "
                "sur le fond : son tube sort sous le fond, au-dessus de la console.",
                "Garder sa bague de serrage pour la sous-étape suivante.",
            ),
            pieces=("Évacuation de bac ",),
            outils=("Mètre ruban",),
            reglage=(
                "La collerette porte à plat sur le fond, tout autour du trou : aucun jour "
                "dessous, aucun rebord qui dépasse du fond."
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
                "Au droit de la bonde, inciser la membrane en croix au cutter à "
                "l’intérieur du tube, puis la serrer sur la collerette avec la bague de "
                "serrage de la bonde.",
            ),
            pieces=("Membrane de bac ",),
            quincaillerie=(
                Quincaillerie("Bague de serrage de la bonde (fournie avec elle)", None,
                              _n("Évacuation de bac")),
            ),
            outils=("Cutter", "Ciseaux"),
            reglage=(
                "Aucun pli de la membrane au point bas, et l’entrée de la bonde au ras de "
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
                "L’eau descend jusqu’à la bonde et part toute par l’évacuation : aucune "
                "flaque ne reste, aucune goutte ne passe sous une rive."
            ),
            vue=Vue(montrees=_RIVES_B1,
                    contexte=("Membrane de bac " + _B1, "Fond de bac " + _B1,
                              "Évacuation de bac " + _B1),
                    cadre=("Évacuation de bac " + _B1,), marge=650),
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
                "Enfiler un palier sur chaque axe du rouleau du fond et poser les deux "
                "paliers sur les rives longues, près de la rive de bout. Ne pas les visser "
                "encore : ils doivent pouvoir reculer pour tendre la bande.",
                "Visser la patte de chaque tendeur au bout de sa rive longue, au-dessus de "
                "la rive de bout.",
                "Engager la tige filetée du tendeur dans le palier et dans la patte, puis "
                "visser son écrou à la main.",
            ),
            pieces=("Palier bande ", "Tendeur à vis "),
            quincaillerie=(
                Quincaillerie("Écrou et rondelle M12 de chaque tendeur (fournis avec lui)",
                              None, _n("Tendeur à vis")),
            ),
            outils=("Visseuse", "Mètre ruban"),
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
                "Enfiler un palier sur chacun de ses axes, les poser sur les deux rives "
                "longues extérieures (côté façade de la bande 1, côté arrière de la "
                "dernière bande) et les visser, deux vis par palier.",
            ),
            pieces=("Rouleau extérieur ", "Palier extérieur "),
            quincaillerie=(
                Quincaillerie("Vis inox A2 5×60, deux par palier", _VIS,
                              _fois(2, _prefixe("Palier extérieur "))),
            ),
            outils=("Visseuse", "Niveau à bulle"),
            reglage=(
                "Le rouleau extérieur est de niveau (la bulle au milieu, le niveau posé "
                "dessus) et tourne à la main sans point dur."
            ),
            vue=Vue(montrees=("Rouleau extérieur 1", "Palier extérieur 1"),
                    contexte=("Bande du tapis " + _B1,) + _RIVES_B1,
                    cadre=("Palier extérieur 1",), marge=300),
        ),
        SousEtape(
            titre="Tendre et centrer les bandes",
            consignes=(
                "Serrer l’écrou de chaque tendeur d’un tour à la fois, un côté puis l’autre : "
                "le palier recule vers le fond de l’abri et tend la bande.",
                "Faire tourner le rouleau extérieur à la main sur quelques tours et regarder "
                "la bande : si elle dérive vers un côté, serrer d’un quart de tour le "
                "tendeur de ce côté, puis recommencer.",
                "Quand la bande est tendue et reste centrée, visser chaque palier du fond "
                "sur sa rive, deux vis par palier.",
            ),
            pieces=("Tendeur à vis ", "Palier bande ", "Bande du tapis "),
            pose=False,
            quincaillerie=(
                Quincaillerie("Vis inox A2 5×60, deux par palier du fond", _VIS,
                              _fois(2, _prefixe("Palier bande "))),
            ),
            outils=("Clé plate de 19 (écrou M12)", "Visseuse", "Mètre ruban"),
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
                "Emmancher son arbre sur l’axe Ø 20 du rouleau et le fixer selon sa notice "
                "(la fixation dépend du modèle livré : la vérifier à réception).",
                "Il se branche en 24 V au coffret technique, jamais sur le secteur.",
            ),
            pieces=("Motoréducteur du tapis ",),
            quincaillerie=(
                Quincaillerie("Fixation du moteur sur l’axe (fournie avec le motoréducteur)",
                              None, _n("Motoréducteur du tapis")),
            ),
            outils=("Clés plates ou six-pans, selon la notice du moteur",),
            reglage=(
                "Sens de marche : à la première mise sous tension, le dessus de la bande "
                "avance vers le pignon technique, vers le racleur. S’il part dans l’autre "
                "sens, inverser les deux fils du moteur."
            ),
            vue=Vue(montrees=("Motoréducteur du tapis 1",),
                    contexte=("Rouleau extérieur 1", "Palier extérieur 2",
                              "Rive de bac bande 2 ", "Bande du tapis bande 2 "),
                    cadre=("Motoréducteur du tapis 1",), marge=220),
        ),
        SousEtape(
            titre="Poser et plaquer les racleurs",
            consignes=(
                "Un racleur par bande, dehors, devant le rouleau extérieur : sa lame appuie "
                "sur la bande là où elle s’enroule sur le rouleau, et fait tomber ce que "
                "porte la bande sur la grille filtrante de la console.",
                "Fixer la cornière articulée du racleur entre les rives de la bande, la lame "
                "vers le rouleau, puis accrocher les deux ressorts qui la plaquent.",
            ),
            pieces=("Racleur ",),
            quincaillerie=(
                Quincaillerie("Articulations et ressorts (fournis avec le racleur)", None,
                              _n("Racleur")),
            ),
            outils=("Clés plates", "Mètre ruban"),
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
                "Coller l’aimant sur le bout du rouleau du fond de la bande 1, côté façade, "
                "et visser le capteur sur la rive, juste devant le palier, face à l’aimant.",
                "Son câble rejoint le coffret technique avec celui du moteur.",
            ),
            pieces=("Capteur de rotation ",),
            quincaillerie=(
                Quincaillerie("Aimant et vis du capteur (fournis avec lui)", None,
                              _n("Capteur de rotation")),
            ),
            outils=("Visseuse", "Colle bi-composant pour l’aimant"),
            reglage=(
                "L’aimant passe devant le capteur à chaque tour, à la distance de détection "
                "de sa notice (quelques millimètres) : en tournant le rouleau à la main, le "
                "capteur le voit passer une fois par tour."
            ),
            vue=Vue(montrees=("Capteur de rotation 1",),
                    contexte=("Palier bande 1 1", "Rouleau du fond " + _B1,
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
_PAS_CHIFFRE = "pas encore dans la liste chiffrée"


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
                "traverse, et y boulonner la traverse : son dessus à {traverse_phe} mm "
                "au-dessus de la PHE, soit {traverse_bras} mm au-dessus du dessous des bras.",
            ),
            pieces=("Traverse de berceau ",),
            quincaillerie=(
                Quincaillerie("Équerre galvanisée et deux boulons M8 à chaque bout de "
                              f"traverse ({_PAS_CHIFFRE})", None,
                              _fois(2, _n("Traverse de berceau"))),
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
                              f"d’une glissière et d’une traverse ({_PAS_CHIFFRE})", None,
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
                Quincaillerie("Pattes et vis du capot (fournies avec lui, fabriqué sur devis)",
                              None, _n("Capot des bacs à fientes")),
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
                "technique, sa sortie Ø 40 vers le bas, entre deux bras.",
                "À chaque bout, visser sa patte sur le bras voisin : il ne doit ni glisser ni "
                "basculer, et se dévisse pour être lavé.",
            ),
            pieces=_COLLECTEUR,
            quincaillerie=(
                Quincaillerie("Pattes et vis du collecteur, une à chaque bout (fournies avec "
                              "lui, fabriqué sur devis)", None,
                              _fois(2, _n("Collecteur d’eau filtrée"))),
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
                "Engager son entrée dans la sortie Ø 40 du collecteur, avec le raccord et le "
                "joint fournis avec lui, et serrer le raccord à la main puis d’un quart de "
                "tour.",
                "Elle se branche en 24 V au coffret technique, jamais sur le secteur.",
            ),
            pieces=_VANNE,
            quincaillerie=(
                Quincaillerie("Raccord de la sortie Ø 40 et son joint (fournis avec le "
                              "collecteur)", None, _n("Vanne 3 voies motorisée")),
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
                "Emmancher chaque drain sur sa sortie de la vanne, Parc A d’un côté, Parc B "
                "de l’autre, avec un manchon, puis le dérouler jusque dans son parc.",
            ),
            pieces=("Drain d’épandage ",),
            quincaillerie=(
                Quincaillerie(f"Manchon Ø 80, un par drain ({_PAS_CHIFFRE})", None,
                              _n("Drain d’épandage")),
            ),
            outils=("Cutter", "Mètre ruban", "Niveau à bulle et règle de 1 m"),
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
                "Avant de poser la grille, la retourner sur l’établi et y fixer la chaussette "
                "avec son collier : son centre à {chaussette_bout} mm du bout haut de la "
                "grille et à {chaussette_bord} mm de son bord côté façade.",
            ),
            pieces=("Chaussette filtrante ",),
            quincaillerie=(
                Quincaillerie("Collier de la chaussette (fourni avec elle)", None,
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
                Quincaillerie("Pattes de la grille et leurs vis (fournies avec elle, "
                              "fabriquée sur devis)", None, _n("Grille filtrante")),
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

GUIDES = (TAPIS, BACS)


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


def vue_svg(guide: Guide, numero: int) -> str:
    return f"{guide.prefixe}-{numero:02d}.svg"


def donnees(modele: Modele, guide: Guide) -> dict:
    """Le guide tel que la page du site le lit."""
    numeros = reperes(modele, guide)
    valeurs = {"etape": etape(guide).nom, **guide.cotes(modele)}
    bloc = modele.groupe(guide.bloc)
    liste = []
    for designation, numero in numeros.items():
        variantes = Counter((p.section, p.longueur_mm) for p in bloc if p.designation == designation)
        liste.append({
            "repere": numero,
            "designation": designation,
            "quantite": sum(variantes.values()),
            "dimensions": [{"section": s, "longueur_mm": l, "quantite": q}
                           for (s, l), q in sorted(variantes.items(), key=lambda v: (v[0][0], -v[0][1]))],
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
                               "quantite": math.ceil(round(q.compte(bloc), 6))}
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
