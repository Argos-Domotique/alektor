"""Les illustrations du nettoyage (ticket #42) : un dessin SVG de chaque pièce
retenue, tiré du modèle, pour la page « Matériel du nettoyage » et son lexique.

Un dessin est la vue axonométrique des pièces nommées, lignes cachées retirées
par TechDraw (alektor.dessin.projeter), comme les planches A3 : pas une photo de
vendeur, la pièce telle que le modèle la dessine. La sortie est déterministe
(coordonnées au dixième de pixel, aucune date) : la CI la compare octet pour
octet avec les fichiers commités.
"""

from __future__ import annotations

from dataclasses import dataclass

from alektor.dessin import projeter

# L’observateur : devant, à gauche et au-dessus (axonométrie).
AXONOMETRIE = (-1.0, -1.4, 1.0)
LARGEUR_MAX = 480  # px
HAUTEUR_MAX = 300
MARGE = 10
TRAIT = "#2f3b45"
# Les pièces sont agrandies jusqu’à cette diagonale (mm) avant d’être projetées :
# la flèche des arcs (dessin.FLECHE) est en mm, un petit cercle deviendrait
# un octogone.
DIAGONALE = 2000.0


@dataclass(frozen=True)
class Illustration:
    """Un dessin : son fichier, ce qu’il montre, les pièces du modèle qu’il
    dessine. Un nom qui finit par une espace est un préfixe (toutes les pièces
    dont le nom commence ainsi), sinon le nom exact d’une pièce."""

    fichier: str
    titre: str
    noms: tuple[str, ...]
    direction: tuple[float, float, float] = AXONOMETRIE


_BAC_BANDE_1 = tuple(f"{d} bande 1 " for d in (
    "Tasseau de bac", "Fond de bac", "Membrane de bac", "Rive de bac", "Évacuation de bac"))

ILLUSTRATIONS = (
    Illustration("nettoyage-bande.svg", "Bande du tapis en boucle sans fin",
                 ("Bande du tapis bande 1 1",)),
    Illustration("nettoyage-rouleau.svg", "Rouleau en tube galvanisé",
                 ("Rouleau du fond bande 1 1",)),
    Illustration("nettoyage-palier.svg", "Palier polymère à rotule", ("Palier bande 1 1",)),
    Illustration("nettoyage-tendeur.svg", "Tendeur à vis et son palier",
                 ("Palier bande 1 1", "Tendeur à vis bande 1 1"), (1.0, -1.4, 1.0)),
    Illustration("nettoyage-motoreducteur.svg", "Motoréducteur 24 V",
                 ("Motoréducteur du tapis 1",)),
    Illustration("nettoyage-capteur.svg", "Capteur de rotation", ("Capteur de rotation 1",)),
    Illustration("nettoyage-racleur.svg", "Racleur", ("Racleur bande 1 1",)),
    Illustration("nettoyage-bac-de-retention.svg", "Bac de rétention d’une bande", _BAC_BANDE_1),
    Illustration("nettoyage-bac-a-fientes.svg", "Bac à fientes sur ses glissières",
                 ("Bac à fientes bande 1 1", "Glissière de bac à fientes bande 1 1",
                  "Glissière de bac à fientes bande 1 2")),
    Illustration("nettoyage-grille.svg", "Grille filtrante et chaussette",
                 ("Grille filtrante bande 1 1", "Chaussette filtrante bande 1 1")),
    Illustration("nettoyage-drain.svg", "Drain d’épandage", ("Drain d’épandage Parc A 1",)),
    Illustration("nettoyage-vanne-3-voies.svg", "Vanne 3 voies motorisée",
                 ("Vanne 3 voies motorisée 1",)),
    Illustration("nettoyage-buse.svg", "Buse 8 VAN sur adaptateur PA-8S et té",
                 ("Té de la buse zone façade 1", "Adaptateur PA-8S zone façade 1",
                  "Buse 8 VAN zone façade 1")),
    Illustration("nettoyage-te.svg", "Té à compression", ("Té de la buse zone façade 1",)),
    Illustration("nettoyage-vanne-a-bille.svg", "Vanne à bille motorisée",
                 ("Vanne à bille motorisée zone façade 1",)),
    Illustration("nettoyage-reducteur.svg", "Réducteur de pression et manomètre",
                 ("Réducteur de pression 1", "Manomètre 1")),
)


def pieces(modele, illustration: Illustration) -> list:
    """Les pièces du modèle qu’un dessin montre ; KeyError si un nom n’y est pas."""
    choisies = []
    for nom in illustration.noms:
        if nom.endswith(" "):
            trouvees = [p for p in modele.pieces if p.nom.startswith(nom)]
        else:
            trouvees = [p for p in modele.pieces if p.nom == nom]
        if not trouvees:
            raise KeyError(f"{illustration.fichier} : aucune pièce « {nom.strip()} » dans le modèle")
        choisies += trouvees
    return choisies


def _n(valeur: float) -> str:
    texte = f"{round(valeur, 1) + 0.0:.1f}"
    return texte[:-2] if texte.endswith(".0") else texte


def svg(modele, illustration: Illustration) -> str:
    formes = [p.forme for p in pieces(modele, illustration)]
    boite = formes[0].BoundBox
    for forme in formes[1:]:
        boite.add(forme.BoundBox)
    facteur = max(1.0, DIAGONALE / boite.DiagonalLength)
    agrandies = []
    for forme in formes:
        copie = forme.copy()
        copie.scale(facteur, boite.Center)
        agrandies.append(copie)
    vue = projeter(agrandies, illustration.direction)
    u0, v0, u1, v1 = vue.boite()
    largeur, hauteur = max(u1 - u0, 1e-6), max(v1 - v0, 1e-6)
    echelle = min((LARGEUR_MAX - 2 * MARGE) / largeur, (HAUTEUR_MAX - 2 * MARGE) / hauteur)
    w = round(largeur * echelle + 2 * MARGE)
    h = round(hauteur * echelle + 2 * MARGE)

    def point(p):
        return f"{_n(MARGE + (p[0] - u0) * echelle)} {_n(MARGE + (v1 - p[1]) * echelle)}"

    chemin = "".join("M" + "L".join(point(p) for p in trait) for trait in vue.traits)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" role="img">\n'
        f"<title>{illustration.titre}, dessin tiré du modèle</title>\n"
        f'<path d="{chemin}" fill="none" stroke="{TRAIT}" stroke-width="1.2" '
        f'stroke-linecap="round" stroke-linejoin="round"/>\n'
        "</svg>\n"
    )


def svgs(modele) -> dict[str, str]:
    return {i.fichier: svg(modele, i) for i in ILLUSTRATIONS}
