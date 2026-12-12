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
- une **image** : pour un guide détaillé (TAPIS depuis le ticket #50, BACS
  depuis le ticket #51), une vue cotée avec sa visserie, son gros plan et sa
  vignette « Déjà monté » (alektor/image_guide.py), dont un tableau reprend les
  cotes ; pour celui du Lavage, l’axonométrie zoomée sur l’assemblage (pièces découpées dans
  un cadre), lignes cachées retirées par TechDraw comme les planches ; ce que
  la sous-étape pose en orange, ce qui est déjà posé en gris, et un repère
  numéroté relié à chaque pièce posée.

Ce format (alektor/notice.py) est celui des trois blocs du nettoyage : le Tapis
et les bacs de rétention (TAPIS, écrit dans alektor/guide_tapis.py), les Bacs à
fientes et le filtre de la console (BACS, écrit dans alektor/guide_bacs.py) et
le Lavage (LAVAGE, ticket #48 : la nourrice dans son coffret, les lignes et les
buses). Les guides s’écrivent en JSON (lu par la page
du site) et en SVG, déterministes, régénérés avec les autres livrables et
comparés par la CI : ils se fusionneront dans le guide complet de la
construction (`guide-montage`).
"""

from __future__ import annotations

import json
import math
from collections import Counter

import FreeCAD
import Part

from alektor import abri, etapes, nettoyage
from alektor.chiffrage import _n, reference_debit
from alektor.dessin import projeter
from alektor.guide_bacs import BACS
from alektor.guide_tapis import TAPIS
from alektor.illustrations import _n as _nombre
from alektor.image_guide import COULEUR_REPERE, DIAGONALE, TRAIT_POSE, Grille, image, milieu
from alektor.modele import Modele
from alektor.notice import (Compte, Detail, Guide, Quincaillerie, SousEtape, Vue,
                            fois, mm, pieces, prefixe)
from alektor.piece import Piece
from alektor.prix import table_versionnee
from alektor.produits import A_MESURER, Produit, produits_versionnes

V = FreeCAD.Vector

LARGEUR_MAX = 640  # px
HAUTEUR_MAX = 400
MARGE = 44  # autour du dessin : la place des repères
RAYON = 11  # d’un repère
ECART = 6  # entre deux repères
TRAIT_DEJA = "#aab5bf"

_VIS_100 = "VIS-INOX-6x100"
_VIS_30 = "VIS-INOX-4x30"
_EQUERRE = "EQUERRE-40x60x60"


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
                              fois(2, _COFFRET_N)),
                Quincaillerie("Grenouillère inox, deux", "GRENOUILLERE-INOX-90",
                              fois(2, _COFFRET_N)),
                Quincaillerie("Vis M4×25, quatre par charnière et par grenouillère",
                              "INOX-TH-M4x25", fois(16, _COFFRET_N)),
                Quincaillerie("Écrou frein M4, un par vis", "INOX-ECROU-FREIN-M4",
                              fois(16, _COFFRET_N)),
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
                              fois(2, _COFFRET_N)),
                Quincaillerie("Vis inox A2 6×100, deux par équerre, dans l’ossature", _VIS_100,
                              fois(4, _COFFRET_N)),
                Quincaillerie("Vis M4×25, deux par équerre, dans le flanc du coffret",
                              "INOX-TH-M4x25", fois(4, _COFFRET_N)),
                Quincaillerie("Écrou frein M4, un par vis", "INOX-ECROU-FREIN-M4",
                              fois(4, _COFFRET_N)),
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
                              "RACCORD-PE-25-M34", fois(2, _n("Arrivée de la nourrice"))),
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
                              fois(2, _n("Réducteur de pression"))),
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
                              fois(2, _n("Nourrice"))),
                Quincaillerie("Mamelon laiton ¾″, trois dans la colonne", "MAMELON-LAITON-34",
                              fois(3, _n("Nourrice"))),
                Quincaillerie("Tube fileté laiton ¾″ de 60 mm", "MAMELON-LAITON-34x60",
                              _n("Nourrice")),
                Quincaillerie("Coude laiton ¾″", "COUDE-LAITON-34", _n("Nourrice")),
                Quincaillerie("Collier isophonique 32–36 mm, deux", "COLLIER-ISO-33",
                              fois(2, _n("Nourrice"))),
                Quincaillerie("Vis M8×50, une par collier", "INOX-TH-M8x50",
                              fois(2, _n("Nourrice"))),
                Quincaillerie("Rondelle M8, une par collier", "INOX-RONDELLE-M8",
                              fois(2, _n("Nourrice"))),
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


def tableau(detail: Detail) -> list[dict]:
    """Les cotes de l’image, une ligne chacune : ce qu’on mesure, d’où, combien."""
    lignes = [{"objet": c.objet, "quoi": c.quoi, "valeur": f"{mm(c.valeur)}\u00a0mm"} for c in detail.cotes]
    for t in detail.trous:
        combien = f"{len(t.centres)} trous, " if len(t.centres) > 1 else ""
        lignes.append({"objet": t.objet, "quoi": "diamètre et profondeur",
                       "valeur": f"{combien}Ø\u00a0{mm(t.diametre)}\u00a0mm, {t.profondeur}"})
        lignes += [{"objet": t.objet, "quoi": c.quoi, "valeur": f"{mm(c.valeur)}\u00a0mm"} for c in t.cotes]
    return lignes


def trous(detail: Detail) -> list[dict]:
    return [{"objet": t.objet, "piece": t.piece, "diametre_mm": t.diametre, "nombre": len(t.centres),
             "profondeur": t.profondeur,
             "positions": [{"depuis": c.quoi, "valeur": f"{mm(c.valeur)}\u00a0mm"} for c in t.positions],
             "entraxes": [f"{mm(c.valeur)}\u00a0mm" for c in t.pas]} for t in detail.trous]


def detaille(s: SousEtape, modele: Modele) -> dict:
    """Ce qu’une sous-étape détaillée dit de plus (ticket #50)."""
    if s.detail is None:
        return {}
    detail = s.detail(modele)
    return {"partie": s.partie, "operation": s.operation, "cotes": tableau(detail), "trous": trous(detail)}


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
                              for q in s.quincaillerie if q.compte(bloc) > 0],
            "outils": list(s.outils),
            "consignes": [c.format(**valeurs) for c in s.consignes],
            "reglage": s.reglage.format(**valeurs),
            "vue": f"/plans/{vue_svg(guide, i)}",
            "reperes": sorted(numeros[d] for d in montrees),
            **detaille(s, modele),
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
    if sous_etape.detail is not None:
        return image(modele, guide, numero, numeros).svg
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
    grilles = {d: Grille(v.traits) for d, v in seules.items()}

    poses, deja = [], []
    par_piece: dict[str, list] = {d: [] for d in seules}
    for trait in ensemble.traits:
        m = milieu(trait)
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
        au_milieu = ((a0 + a1) / 2, (b0 + b1) / 2)
        candidats = [p for t in (par_piece[d] or seules[d].traits) for p in t]
        ancre = min(candidats, key=lambda p: (math.hypot(p[0] - au_milieu[0], p[1] - au_milieu[1]), p))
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
