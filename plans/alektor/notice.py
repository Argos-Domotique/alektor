"""Le format des guides de montage : ce que dit une sous-étape, et ce que son
image cote (tickets #45 et #50).

Une sous-étape **détaillée** (son champ `detail`) ne fait qu’une opération
(tracer, couper, percer, présenter, poser, fixer, régler, vérifier) et porte,
tirés du modèle :

- des **cotes** : deux points du modèle et la distance entre eux, jamais un
  nombre écrit à la main ;
- des **trous** : diamètre, position du premier centre dans les deux directions
  depuis un bord nommé, nombre et entraxe ;
- des **fixations** : les lots d’alektor/fixations.py qu’elle pose, chacune à sa
  place ;
- un **gros plan** quand un détail est illisible sur la vue d’ensemble.

alektor/image_guide.py les dessine ; alektor/guides.py les écrit dans le JSON.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Callable

from alektor.modele import Modele
from alektor.piece import Piece

# L’observateur, comme pour les dessins des pièces : devant (côté façade), à
# gauche (côté pignon technique) et au-dessus.
COTE_PIGNON = (-1.0, -1.4, 1.0)
# À plat : de dessus, depuis la façade, depuis le pignon technique, depuis le
# fond de l’abri et depuis l’arrière.
DESSUS = (0.0, 0.0, 1.0)
DESSOUS = (0.0, 0.0, -1.0)
FACADE = (0.0, -1.0, 0.0)
PIGNON = (-1.0, 0.0, 0.0)
FOND = (1.0, 0.0, 0.0)
ARRIERE = (0.0, 1.0, 0.0)

Compte = Callable[[list[Piece]], float]
Point = tuple[float, float, float]

# Vers où tirer une ligne de cote : le pignon technique, le fond de l’abri, la
# façade, l’arrière, le bas, le haut.
GAUCHE, DROITE = (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0)
AVANT, DERRIERE = (0.0, -1.0, 0.0), (0.0, 1.0, 0.0)
SOUS, SUR = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Vue:
    """La vue d’une sous-étape. Un nom qui finit par une espace est un préfixe
    (toutes les pièces dont le nom commence ainsi), sinon le nom exact d’une
    pièce. `montrees` sont dessinées en orange, `contexte` en
    gris ; tout est découpé dans la boîte des pièces du `cadre`,
    agrandie de `marge` mm (le zoom)."""

    montrees: tuple[str, ...]
    contexte: tuple[str, ...] = ()
    cadre: tuple[str, ...] = ()
    marge: float = 300.0
    direction: tuple[float, float, float] = COTE_PIGNON
    # Les deux bouts le long de x de cette vue, si ce ne sont pas ceux du guide ; ()
    # pour ce qui se fait à l’établi, hors de sa place : aucun côté à nommer.
    bouts: tuple[str, ...] | None = None  # trois textes : les légendes elles-mêmes


@dataclass(frozen=True)
class Quincaillerie:
    """`reference` : la référence de prix.csv, comptée par la liste chiffrée,
    dont produits.csv dit le produit réel ; None pour ce qui s’achète avec une
    pièce du guide, que nomme `fournie_avec` (sa désignation)."""

    article: str
    reference: str | None
    compte: Compte
    fournie_avec: str = ""


def mm(valeur: float) -> str:
    """Une cote telle qu’on la trace au mètre ruban : au millimètre, au
    demi-millimètre sous 100 mm (et pour un entraxe, qui se répète)."""
    demi = round(valeur * 2) / 2 if valeur < 1000 else round(valeur)
    return f"{demi:.1f}".replace(".0", "").replace(".", ",")


@dataclass(frozen=True)
class Cote:
    """Une cote : la distance entre deux points du modèle. `vers` et `recul`
    (pixels) disent où tirer la ligne de cote, hors du dessin."""

    objet: str  # ce qu’elle mesure ou place : « Fond »
    quoi: str  # « longueur », « centre, depuis le bord côté façade »
    a: Point
    b: Point
    vers: Point = (0.0, 0.0, 0.0)
    recul: float = 26.0
    loupe: bool = False  # sur le gros plan plutôt que sur la vue d’ensemble

    @property
    def valeur(self) -> float:
        return math.dist(self.a, self.b)


def avec(point, axe: int, valeur: float) -> Point:
    """Le point, une de ses coordonnées (0 x, 1 y, 2 z) remplacée."""
    p = list(point)
    p[axe] = valeur
    return tuple(p)


def depuis(objet, quoi, point, axe, bord, vers=(0.0, 0.0, 0.0), recul=26.0, loupe=False) -> Cote:
    """La cote d’un point depuis un bord, le long d’un axe."""
    return Cote(objet, quoi, avec(point, axe, bord), tuple(point), vers, recul, loupe)


def entraxe(objet, quoi, a, b, axe, vers=(0.0, 0.0, 0.0), recul=26.0, loupe=False) -> Cote:
    return Cote(objet, quoi, tuple(a), avec(a, axe, b[axe]), vers, recul, loupe)


@dataclass(frozen=True)
class Trou:
    """Un trou à percer, ou une série de trous pareils dans une même pièce."""

    objet: str  # « Trou de l’évacuation »
    piece: str  # le nom de la pièce où l’on perce
    diametre: float
    centres: tuple[Point, ...]
    sens: Point  # où va le foret
    positions: tuple[Cote, Cote]  # le premier centre, depuis deux bords nommés
    pas: tuple[Cote, ...] = ()  # d’un trou au suivant ; vide s’il est seul
    profondeur: str = "de part en part"
    loupe: bool = False

    @property
    def cotes(self) -> tuple[Cote, ...]:
        return self.positions + self.pas


@dataclass(frozen=True)
class Loupe:
    """Le gros plan : ce qui est autour de `centre`, sur `largeur` mm."""

    centre: Point
    largeur: float
    direction: tuple[float, float, float] | None = None  # None : celle de la vue
    titre: str = "Gros plan"


@dataclass(frozen=True)
class Detail:
    cotes: tuple[Cote, ...] = ()
    trous: tuple[Trou, ...] = ()
    lots: tuple[str, ...] = ()  # les fixations que la sous-étape pose
    lots_poses: tuple[str, ...] = ()  # celles d’avant, dessinées en gris
    loupe: Loupe | None = None
    # Désignation → sa forme à ce moment du montage (le fond pas encore percé).
    retouches: dict = field(default_factory=dict)
    formes: tuple = ()  # ce qu’on travaille sans que ce soit une pièce du modèle, en orange
    decor: tuple = ()  # de même, en gris
    axes: tuple[tuple[Point, Point], ...] = ()  # lignes tracées au crayon, en tirets
    vignette: tuple[float, float, float] = COTE_PIGNON  # d’où l’on voit « Déjà monté »
    # Ce que la vignette montre en orange de plus que les pièces de la sous-étape : le
    # coffret fermé qui les cache.
    vignette_montre: tuple[str, ...] = ()


# « depuis le bord » → « du bord »
_CONTRACTIONS = (("le ", "du "), ("les ", "des "), ("la ", "de la "), ("l’", "de l’"), ("un ", "d’un "),
                 ("leur ", "de leur "), ("celui ", "de celui "))


def position(quoi: str, valeur: str) -> str:
    """Une cote en une phrase : « centre, depuis le bord », « 68,5 mm » →
    « centre à 68,5 mm du bord » ; « de l’un au suivant » → « 51 mm de l’un au
    suivant » ; « longueur » → « longueur 3289 mm »."""
    trouve = re.match(r"^(?:(.*?),? )?depuis (.+)$", quoi)
    if trouve:
        avant, bord = trouve[1], trouve[2]
        origine = next((de + bord[len(le):] for le, de in _CONTRACTIONS if bord.startswith(le)), f"de {bord}")
        return f"{avant} à {valeur} {origine}" if avant else f"à {valeur} {origine}"
    trouve = re.match(r"^(?:(.*?), )?((?:sous|au-dessus|au-delà) .+)$", quoi)
    if trouve:
        return f"{trouve[1]} à {valeur} {trouve[2]}" if trouve[1] else f"à {valeur} {trouve[2]}"
    if re.match(r"^(d’|de |du |entre )", quoi):
        return f"{valeur} {quoi}"
    return f"{quoi} {valeur}" if "," not in quoi and not quoi.startswith(("ce ", "les deux ")) else f"{quoi} : {valeur}"


@dataclass(frozen=True)
class LigneCote:
    """Une ligne de « Cotes de pose » sous l’image ; son rang est le numéro que
    portent, sur le dessin, les cotes et le trou qu’elle dit."""

    texte: str  # « Fond : longueur 3289 mm »
    cotes: tuple[Cote, ...] = ()
    trou: Trou | None = None


def cotes_de_pose(detail: Detail) -> list[LigneCote]:
    """Les cotes de l’image, dans l’ordre : les cotes, puis chaque trou et ses
    positions. Deux cotes qui disent la même chose partagent leur ligne."""
    lignes: list[LigneCote] = []

    def ajouter(cotes):
        for c in cotes:
            longueur = f"{mm(c.valeur)}\u00a0mm"
            texte = f"{c.objet} : {position(c.quoi, longueur)}"
            meme = next((i for i, l in enumerate(lignes) if l.texte == texte), None)
            if meme is None:
                lignes.append(LigneCote(texte, (c,)))
            else:
                lignes[meme] = LigneCote(texte, lignes[meme].cotes + (c,), lignes[meme].trou)

    ajouter(detail.cotes)
    for t in detail.trous:
        combien = f"{len(t.centres)} × " if len(t.centres) > 1 else ""
        lignes.append(LigneCote(f"{t.objet} : {combien}Ø\u00a0{mm(t.diametre)}\u00a0mm, {t.profondeur}", (), t))
        ajouter(t.cotes)
    return lignes


@dataclass(frozen=True)
class SousEtape:
    titre: str
    consignes: tuple[str, ...]  # gabarits : {cote} vient de cotes()
    pieces: tuple[str, ...]  # noms ou préfixes, toutes bandes comprises
    outils: tuple[str, ...]
    reglage: str
    vue: Vue
    detail: Callable[[Modele], Detail]  # ses cotes, trous et fixations, lus sur le modèle
    quincaillerie: tuple[Quincaillerie, ...] = ()
    pose: bool = True  # False : un réglage, qui ne pose rien de nouveau
    partie: str = ""  # le chapitre du guide : « Le fond »
    operation: str = ""  # l’unique opération, une de OPERATIONS
    # (texte, adresse) : la notice d’un autre que cette sous-étape fait suivre.
    liens: tuple[tuple[str, str], ...] = ()


OPERATIONS = ("tracer", "couper", "percer", "présenter", "poser", "fixer", "régler", "vérifier")


@dataclass(frozen=True)
class Guide:
    bloc: str  # le groupe de la vue 3D
    fichier: str  # le JSON, sous docs-site/static/plans/
    prefixe: str  # des vues : <prefixe>-<étape>-<sous-étape>.svg
    titre: str
    introduction: str  # gabarit, comme les consignes ; {etape} est le nom de l’étape
    sous_etapes: tuple[SousEtape, ...]
    cotes: Callable[[Modele], dict[str, object]]  # les cotes que citent les gabarits
    # Les fixations du bloc, par lot (alektor/fixations.py), pour un guide détaillé.
    lots: Callable[[Modele], dict[str, tuple]] = lambda modele: {}
    # Ce qui situe le bloc dans la vignette quand rien n’en est encore monté.
    situe: tuple[str, ...] = ("Poutre ", "Traverse x?", "Lisse d’appui ")
    # Les deux bouts d’une vue à plat le long de x, que nomment les cotes.
    bouts: tuple[str, str] = ("pignon technique", "fond de l’abri")


def pieces(modele: Modele, noms: tuple[str, ...]) -> list[Piece]:
    """Les pièces nommées ; KeyError si un nom n’est pas dans le modèle, sauf
    s’il finit par « ? » : une pièce que certains paramètres rendent inutile. Le nom
    d’une porte Thyra (« Porte des poules ») est celui de toutes ses pièces."""
    choisies = []
    for nom in noms:
        if nom.endswith("?"):
            choisies += [p for p in modele.pieces if p.nom.startswith(nom[:-1])]
            continue
        if nom.endswith(" "):
            trouvees = [p for p in modele.pieces if p.nom.startswith(nom)]
        else:
            trouvees = [p for p in modele.pieces if nom in (p.nom, p.kit)]
        if not trouvees:
            raise KeyError(f"aucune pièce « {nom.strip()} » dans le modèle")
        choisies += trouvees
    return choisies


class Reperes:
    """Les repères d’un bloc, lus sur le modèle (mm), que chaque guide complète."""

    def __init__(self, modele: Modele, lots: dict[str, tuple]):
        self.modele = modele
        self.lots = lots  # ses fixations (alektor/fixations.py)

    def boite(self, nom: str):
        return pieces(self.modele, (nom,))[0].forme.BoundBox

    def points(self, lot: str, reference: str, sur: str | None = None) -> tuple:
        return tuple(e.point for e in self.lots[lot]
                     if e.reference == reference and (sur is None or e.sur == sur))


def prefixe(debut: str) -> Compte:
    return lambda pieces: sum(1 for p in pieces if p.nom.startswith(debut))


def fois(k: float, compte: Compte) -> Compte:
    return lambda pieces: k * compte(pieces)


def section_largeur(section: str) -> int:
    return int(section.rsplit("largeur ", 1)[1])
