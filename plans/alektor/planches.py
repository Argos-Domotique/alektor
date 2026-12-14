"""Les plans A3 : une planche par PDF, vues calculées par TechDraw (voir
alektor.dessin).

Pour construire : vue d’ensemble, élévations (ossature de l’Abri, charpente du
Préau), plan du châssis et des pieux, détails (Rampe, palier et escalier de
service, console du Pignon technique), détail du plénum et de la console (le
Nettoyage, avec sa nomenclature repérée sur les vues), pose des portes (supports,
trous de fixation, entrée du câble, place dans le Couloir). Pour la déclaration
préalable : plan de masse générique (DP2), coupe cotée avec le terrain naturel,
la PHE et la marge de 30 cm (DP3), façades et toitures (DP4).

Le plan de masse est générique : le projet seul, sans parcelle ni orientation.
Le plan de situation (DP1) et le plan de masse sur la parcelle réelle se font
hors du dépôt, qui est public.

Le grillage, le filet et la jupe anti-renard ne sont pas dessinés : ils sont
transparents, et cacheraient tout le reste. Les Réservations non plus : elles
ont leur tableau des cotes.
"""

from __future__ import annotations

from dataclasses import dataclass

import FreeCAD
import Part

from alektor import abri, nettoyage, pignon, portes, quincaillerie, reservations
from alektor.abri import (
    BARDAGE, COULOIR, DOUBLAGE, LISSES_APPUI, OSSATURE, PLANCHER, PLENUM, TOIT,
)
from alektor.acces import GROUPE as GROUPE_ACCES
from alektor.chassis import GROUPE_CHASSIS, GROUPE_PIEUX
from alektor.dessin import (
    TRAIT_COTE, Case, Planche, Repere, Vue, axes, couper, echelle_pour, formes,
    metres, niveau, projeter,
)
from alektor.modele import Modele
from alektor.piece import Piece
from alektor.preau import CHARPENTE, CLOTURE, COUVERTURE, GRILLAGE_FILET
from alektor.preau import Implantation as ImplantationPreau

V = FreeCAD.Vector

# La quincaillerie dessinée reste dans la vue 3D : à l’échelle des planches A3
# elle n’apporterait que du bruit (et des lignes cachées à calculer).
CACHES = {GRILLAGE_FILET, reservations.GROUPE, quincaillerie.GROUPE}

FACE = (0, -1, 0)  # depuis le Préau
ARRIERE = (0, 1, 0)
GAUCHE = (-1, 0, 0)  # depuis le Pignon technique
DROITE = (1, 0, 0)
DESSUS = (0, 0, 1)

FACADES = (
    ("Façade avant (côté Préau)", FACE, "façade"),
    ("Façade arrière", ARRIERE, "arrière"),
    ("Pignon technique (gauche)", GAUCHE, "gauche"),
    ("Pignon droit", DROITE, "droite"),
)

TRANSPARENTS = "Grillage, filet et jupe anti-renard non dessinés (transparents)."
HORS_DEPOT = ("Le plan de situation (DP1) et le plan de masse sur la parcelle réelle "
              "se font hors de ce dépôt public.")


# --- Ce que montrent les planches --------------------------------------------


class Contexte:
    """Le modèle et les cotes que les planches répètent."""

    def __init__(self, modele: Modele):
        self.modele = modele
        p = self.p = modele.parametres
        self.preau = ImplantationPreau(p)
        self.L = p.abri_largeur * 1000
        self.P = p.abri_profondeur * 1000
        self.plancher = p.hauteur_plancher * 1000
        self.phe = p.phe * 1000
        self.sol = modele.boite(PLANCHER).ZMax
        self.faitage = modele.boite(TOIT).ZMax
        self.haut_preau = modele.boite(COUVERTURE).ZMax
        self.visibles = [x for x in modele.pieces if x.groupe not in CACHES]

    def groupes(self, *noms: str) -> list[Piece]:
        return [x for x in self.modele.pieces if x.groupe in noms]

    def pieux(self) -> list[Piece]:
        """Les pieux, de l’arrière vers l’avant puis de gauche à droite."""
        def cle(piece):
            b = piece.forme.BoundBox
            return (-round(b.Center.y), round(b.Center.x))
        return sorted(self.modele.groupe(GROUPE_PIEUX), key=cle)

    def pieux_sous(self, pieces: list[Piece]) -> list[Piece]:
        """Les pieux dont l’axe passe sous l’une des pièces."""
        sortie = []
        for pieu in self.modele.groupe(GROUPE_PIEUX):
            c = pieu.forme.BoundBox.Center
            for piece in pieces:
                b = piece.forme.BoundBox
                if b.XMin - 1 <= c.x <= b.XMax + 1 and b.YMin - 1 <= c.y <= b.YMax + 1:
                    sortie.append(pieu)
                    break
        return sortie

    def cartouche(self) -> list[str]:
        p = self.p
        return [
            f"{p.nombre_poules} poules ; Abri {metres(self.L)} × {metres(self.P)} ; "
            f"Préau {metres(self.preau.W)} × {metres(self.preau.D)}",
            f"Plancher (dessus du châssis) {niveau(self.plancher)} = PHE supposée "
            f"{niveau(self.phe)} + 30 cm (PPRi)",
            "Cotes en mm ; niveaux en m depuis le terrain naturel (±0,00)",
            "Généré par plans/generer.py depuis plans/parametres.py",
            "Règles de l’art, sans note de calcul certifiée",
        ]

    def planche(self, nom: str) -> Planche:
        titre, reference = PLANCHES[nom]
        return Planche(titre, reference, self.cartouche())


def _centre(piece: Piece, axe) -> float:
    return piece.forme.BoundBox.Center.dot(V(*axe))


def _u(direction) -> tuple[float, float, float]:
    """L’axe de l’écran vers la droite, pour une vue depuis `direction`."""
    u, _, _ = axes(direction)
    return (u.x, u.y, u.z)


def _terrain(r: Repere, c: Contexte, phe: bool = True, allonge: float = 0.0) -> None:
    """Le terrain naturel (trait plein) et la PHE supposée (tirets), nommés par
    leurs repères de niveau."""
    r.horizontale(0, tirets=None, epaisseur=0.35)
    r.niveau(0, "±0,00 Terrain naturel", allonge=allonge)
    if phe:
        r.horizontale(c.phe, tirets=(4, 1.5))
        r.niveau(c.phe, f"{niveau(c.phe)} PHE supposée", allonge=allonge)


def _largeur_hors_tout(r: Repere) -> None:
    r.cote((r.u0, r.v0), (r.u1, r.v0), -8)


def _hors_sol(pieces) -> list[Part.Shape]:
    """Ce qui dépasse du terrain naturel : les pieux s’arrêtent à ±0,00."""
    gardees, _ = couper(pieces, (0, 0, -1), 0)
    return gardees


def _echelle_commune(vues_cases, marges) -> int:
    g, b, d, h = marges
    return max(echelle_pour(v, case.largeur - g - d, case.hauteur - b - h)
               for v, case in vues_cases)


# --- 01 Vue d’ensemble -------------------------------------------------------


def _vue_d_ensemble(c: Contexte) -> Planche:
    planche = c.planche("01-vue-d-ensemble.pdf")
    gauche, droite = planche.zone().grille(1, 2, poids=[5, 3])[0]
    hors_sol = _hors_sol(c.visibles)
    r = planche.placer(projeter(hors_sol, (-1, -1, 0.9)), gauche, marges=(6, 24, 6, 6))
    r.titre("Perspective avant gauche", "côté Préau et Pignon technique, sans cote")

    (haut,), (bas,) = droite.grille(2, 1)
    r = planche.placer(projeter(hors_sol, (1, 1, 0.9)), bas, marges=(6, 24, 6, 6))
    r.titre("Perspective arrière droite", "sans cote")

    p = c.p
    surface = c.L * c.P / 1e6

    def virgule(texte: str) -> str:
        return texte.replace(".", ",")

    lignes = [
        ("Troupeau", f"{p.nombre_poules} poules"),
        ("Abri", f"{metres(c.L)} × {metres(c.P)} ({virgule(f'{surface:.1f}')} m²)"),
        ("Densité", virgule(f"{p.nombre_poules / surface:.2f} poules/m² "
                            f"({p.densite_interieure:.2f} à l’intérieur)")),
        ("Plancher", f"{niveau(c.plancher)} (dessus du châssis)"),
        ("PHE supposée", f"{niveau(c.phe)} (plancher - 30 cm)"),
        ("Sol de l’Abri", f"{niveau(c.sol)} (caillebotis)"),
        ("Toit de l’Abri", f"{p.pente_toit:.0f}°, faîtage {niveau(c.faitage)}"),
        ("Préau", f"{metres(c.preau.W)} × {metres(c.preau.D)}, toit à "
                  f"{p.pente_toit_preau:.0f}°"),
        ("Enclos", virgule(f"{c.preau.surface_confinement:.1f} m² de confinement")),
        ("Pieux vissés", f"{len(c.modele.groupe('Pieux'))} (à confirmer)"),
    ]
    planche.page.texte(haut.x0 + 4, haut.y1 - 6, "Caractéristiques", taille=3.2, gras=True)
    y = planche.tableau(haut.x0 + 4, haut.y1 - 9, ("", ""), lignes, (38, 82))
    planche.notes(Case(haut.x0 + 4, haut.y0, haut.x1, y - 4),
                  [f"{ref} {titre}" for titre, ref in PLANCHES.values()],
                  titre="Planches")
    planche.notes(planche.bandeau(), [
        TRANSPARENTS,
        "Les Réservations (automatismes futurs) ont leur tableau des cotes dans la "
        "documentation, avec la vue 3D.",
    ])
    return planche


# --- 02 Élévations -----------------------------------------------------------


def _elevations(c: Contexte) -> Planche:
    planche = c.planche("02-elevations.pdf")
    (haut,), (bas,) = planche.zone().grille(2, 1)
    ossature = c.groupes(GROUPE_CHASSIS, OSSATURE, LISSES_APPUI, PLANCHER, TOIT,
                         pignon.GROUPE)
    abri = formes(ossature + c.pieux_sous(c.groupes(GROUPE_CHASSIS)))
    cases = haut.grille(1, 4)[0]
    marges = (6, 24, 30, 4)
    vues = [projeter(abri, d) for _, d, _ in FACADES]
    n = _echelle_commune(zip(vues, cases), marges)
    for (titre, direction, mur), vue, case in zip(FACADES, vues, cases):
        r = planche.placer(vue, case, marges=marges, echelle=n)
        montants = [x for x in c.modele.groupe(OSSATURE)
                    if x.designation == "Montant" and f"Montant {mur} " in x.nom]
        r.chaine([_centre(m, _u(direction)) for m in montants], r.v0, -5)
        for z in (c.plancher, c.sol, c.faitage):
            r.niveau(z, niveau(z))
        r.titre(f"Ossature — {titre}", f"1:{n}, axes des montants")

    preau = formes(c.groupes(CHARPENTE, CLOTURE, COUVERTURE)
                   + c.pieux_sous(c.groupes(CHARPENTE)))
    cases = bas.grille(1, 3, poids=[4, 4, 3])[0]
    marges = (14, 24, 34, 4)
    vues = [projeter(preau, FACE), projeter(preau, GAUCHE)]
    n = _echelle_commune(zip(vues, cases), marges)
    sablieres = [x for x in c.modele.groupe(CHARPENTE) if x.designation == "Sablière"]
    point_bas = min(x.forme.BoundBox.ZMin for x in sablieres)
    poteaux = [x for x in c.modele.groupe(CHARPENTE) if x.designation == "Poteau du préau"]
    for (titre, direction), vue, case in zip(
        (("Charpente du Préau — face avant", FACE),
         ("Charpente du Préau — côté gauche", GAUCHE)), vues, cases):
        r = planche.placer(vue, case, marges=marges, echelle=n)
        r.chaine([_centre(x, _u(direction)) for x in poteaux], r.v0, -5)
        r.niveau(point_bas, f"{niveau(point_bas)} sous sablière")
        r.niveau(c.haut_preau, niveau(c.haut_preau))
        r.titre(titre, f"1:{n}, axes des poteaux")
    planche.notes(Case(cases[2].x0 + 4, cases[2].y0, cases[2].x1, cases[2].y1), [
        "Ossature : bois 45×95 boulonné sur le châssis, montants à 60 cm d’entraxe "
        "au plus ; lisses, potelets, appuis et linteaux autour des baies ; lisses "
        "rampantes aux pignons. Bardage, doublage, isolant et ouvertures non "
        "dessinés (voir les façades, DP4).",
        "",
        "Préau : poteaux 120×120 classe 4 sur pieux vissés, sablières 75×200, "
        "chevrons 63×175, jambes de force et écharpes ; polycarbonate opale 16 mm.",
        "",
        TRANSPARENTS,
    ], titre="Notes")
    return planche


# --- 03 Châssis et pieux -----------------------------------------------------


def _chassis_et_pieux(c: Contexte) -> Planche:
    planche = c.planche("03-chassis-et-pieux.pdf")
    gauche, droite = planche.zone().grille(1, 2)[0]
    pieux = c.pieux()
    chassis = c.groupes(GROUPE_CHASSIS, pignon.GROUPE)

    # Plan : châssis, console et tous les pieux.
    r = planche.placer(projeter(formes(chassis + pieux), DESSUS), gauche,
                       marges=(24, 26, 10, 14))
    centres = [x.forme.BoundBox.Center for x in pieux if x.nom.startswith("Pieu x")]
    r.chaine([q.x for q in centres], r.v1, 8)
    r.chaine([q.y for q in centres], r.u0, -8, verticale=True)
    for i, pieu in enumerate(pieux, start=1):
        q = pieu.forme.BoundBox.Center
        x, y = r.p(q.x, q.y)
        # Les pieux devant la façade ont leur numéro dessous : ceux de l’Abri
        # sont juste derrière.
        dy = 2.6 if q.y >= 0 else -5.6
        planche.page.texte(x + 2.6, y + dy, f"P{i}", taille=2.4, gras=True)
    plateau = c.modele.boite(pignon.GROUPE)
    x, y = r.p(plateau.Center.x, plateau.Center.y)
    planche.page.texte(x, y, "Console", taille=2.2, ancre="centre", rotation=90)
    r.titre("Plan des pieux et du châssis", f"1:{r.echelle}, vu de dessus ; "
            "origine à l’angle du châssis côté Pignon technique et façade")

    # Élévation : châssis et pieux de l’Abri, terrain et PHE.
    (haut,), (bas,) = droite.grille(2, 1)
    vue = projeter(formes(chassis + c.pieux_sous(c.groupes(GROUPE_CHASSIS))), FACE)
    r = planche.placer(vue, haut, marges=(24, 24, 44, 4))
    _terrain(r, c, allonge=6)
    r.niveau(c.plancher, f"{niveau(c.plancher)} Plancher")
    r.niveau(-1500, "-1,50 m pointe des pieux")
    r.cote((r.u0, c.phe), (r.u0, c.plancher), -10, "300")
    r.cote((r.u0, 0), (r.u0, c.phe), -10)
    _largeur_hors_tout(r)
    r.titre("Châssis — élévation avant", f"1:{r.echelle}")

    lignes = []
    for i, pieu in enumerate(pieux, start=1):
        q = pieu.forme.BoundBox.Center
        lignes.append((f"P{i}", f"{q.x:.0f}", f"{q.y:.0f}", pieu.nom.removeprefix("Pieu ")))
    planche.tableau(bas.x0 + 4, bas.y1 - 2, ("Pieu", "x", "y", "Emplacement"),
                    lignes, (14, 18, 18, 70), taille=1.9)
    planche.notes(planche.bandeau(), [
        "Pieux vissés : tube Ø76,1×3,6, hélice Ø250, platine 200×200×10, 1,50 m sous "
        "le terrain. Nombre et longueur à confirmer par le fournisseur selon le sol. "
        "Aucune fosse, aucune dalle, aucun remblai (PPRi).",
        "Châssis acier S235 galvanisé : poteaux 80×80×3, poutres et traverses "
        "120×60×4, diagonales 50×50×5. Entraxe des pieux 1,50 m au plus. "
        "Hypothèses : neige 45, vent 60, plancher 150 daN/m².",
    ], titre="Châssis et pieux")
    return planche


# --- 04 Détails --------------------------------------------------------------


def _details(c: Contexte) -> Planche:
    planche = c.planche("04-details.pdf")
    (a, b), (cc, d) = planche.zone().grille(2, 2)
    acces = c.modele.groupe(GROUPE_ACCES)
    rampe = [x for x in acces if "rampe" in x.nom.lower()]
    service = [x for x in acces if x not in rampe]
    marges = (12, 24, 44, 4)

    # La Rampe, coupée dans son axe : le garde-corps cacherait le reste.
    xa = _axe_coupe(c)
    gardees, sections = couper(rampe + c.pieux_sous(rampe), (1, 0, 0), xa)
    r = planche.placer(projeter(_hors_sol(gardees), DROITE, sections), a, marges=marges)
    _terrain(r, c, phe=False)
    _largeur_hors_tout(r)
    r.niveau(c.sol, f"{niveau(c.sol)} Sol de l’Abri")
    r.titre("Rampe des poules — coupe dans l’axe",
            f"1:{r.echelle} ; 40 cm de large, pente 30°, tasseaux tous les 15 cm")

    r = planche.placer(projeter(_hors_sol(service + c.pieux_sous(service)), DROITE),
                       b, marges=marges)
    _terrain(r, c, phe=False)
    _largeur_hors_tout(r)
    r.niveau(c.sol, f"{niveau(c.sol)} Sol de l’Abri")
    r.titre("Palier et escalier de service — vue de côté",
            f"1:{r.echelle} ; palier 1 × 1 m, escalier de meunier démontable")

    console = c.modele.groupe(pignon.GROUPE)
    bord = [x for x in c.modele.groupe(GROUPE_CHASSIS) if x.forme.BoundBox.XMax < 300]
    pieces = console + bord + c.pieux_sous(bord)
    plateau = max(x.forme.BoundBox.ZMax for x in console)
    r = planche.placer(projeter(_hors_sol(pieces), FACE), cc, marges=(26, 24, 44, 4))
    _terrain(r, c, allonge=6)
    r.niveau(c.plancher, f"{niveau(c.plancher)} Plancher")
    r.niveau(plateau, f"{niveau(plateau)} Plateau", allonge=22)
    r.cote((r.u0, c.phe), (r.u0, c.plancher), -12, "300")
    _largeur_hors_tout(r)
    r.titre("Console du pignon technique — vue de face",
            f"1:{r.echelle} ; au-dessus de la PHE, hors de l’Enclos")

    r = planche.placer(projeter(_hors_sol(pieces), GAUCHE), d, marges=marges)
    _terrain(r, c, allonge=6)
    _largeur_hors_tout(r)
    r.niveau(plateau, f"{niveau(plateau)} Plateau", allonge=22)
    r.titre("Console du pignon technique — vue du pignon",
            f"1:{r.echelle} ; porte le coffret, le bac à fientes, le filtre")
    return planche


# --- 05 Détail du plénum et de la console ------------------------------------

# Les pièces que la planche montre : le Nettoyage du plénum et de la console. Le
# Lavage dans l’Abri (lignes, tés, buses) monte jusque sous le toit : il reste à
# la vue 3D.
STRUCTURE_DU_PLENUM = (GROUPE_CHASSIS, LISSES_APPUI, PLANCHER, pignon.GROUPE)
MURS = (OSSATURE, DOUBLAGE, BARDAGE)
SOUS_LA_PHE = 350  # ce que les vues gardent sous la PHE (les drains)
AU_DESSUS_DU_SOL = 150  # ce que les vues gardent au-dessus du Sol de l’Abri


def _nettoyage_du_detail(c: Contexte) -> list[Piece]:
    return c.modele.groupe(nettoyage.GROUPE_TAPIS) + c.modele.groupe(nettoyage.GROUPE_BACS)


def _garder(pieces, plans) -> list[tuple[Piece, Part.Shape]]:
    """Chaque pièce rognée par les demi-espaces {p · normale ≤ distance} ; une
    pièce entièrement dehors disparaît."""
    sortie = []
    for piece in pieces:
        forme = piece.forme
        for normale, distance in plans:
            gardees, _ = couper([forme], normale, distance)
            if not gardees:
                break
            forme = gardees[0]
        else:
            sortie.append((piece, forme))
    return sortie


def _boite(xmin=None, xmax=None, ymin=None, ymax=None, zmin=None, zmax=None):
    """Les demi-espaces d’une boîte (bornes absentes : pas de limite)."""
    plans = []
    for valeur, normale, signe in ((xmin, (-1, 0, 0), -1), (xmax, (1, 0, 0), 1),
                                   (ymin, (0, -1, 0), -1), (ymax, (0, 1, 0), 1),
                                   (zmin, (0, 0, -1), -1), (zmax, (0, 0, 1), 1)):
        if valeur is not None:
            plans.append((normale, signe * valeur))
    return plans


@dataclass
class _VueDetail:
    """Une vue de la planche : pièces gardées (rognées, coupées), direction,
    et les désignations dont elle porte le repère."""

    gardees: list[tuple[Piece, Part.Shape]]
    sections: list
    direction: tuple
    reperes: tuple[tuple[str, float], ...]  # désignation, place le long de la pièce

    def vue(self) -> Vue:
        return projeter([f for _, f in self.gardees], self.direction, self.sections)

    def cibles(self) -> list[tuple[str, tuple[float, float]]]:
        """Pour chaque désignation à repérer, un point (u, v) sur la pièce la
        plus proche de l’observateur (voir _point_sur)."""
        _, _, w = axes(self.direction)
        sortie = []
        for designation, fraction in self.reperes:
            candidates = [(f, x.nom) for x, f in self.gardees if x.designation == designation]
            forme, _ = max(candidates,
                           key=lambda c: (round(c[0].BoundBox.Center.dot(w), 1), c[1]))
            sortie.append((designation, _point_sur(forme, self.direction, fraction)))
        return sortie


def _point_sur(forme: Part.Shape, direction, fraction: float) -> tuple[float, float]:
    """Un point (u, v) de l’écran sur la forme : à `fraction` de sa largeur
    vue, sur sa face la plus proche de l’observateur (la section, si elle est
    coupée), au milieu du plus long morceau de la verticale qui la traverse."""
    u, v, w = axes(direction)
    b = forme.BoundBox
    coins = [V(x, y, z) for x in (b.XMin, b.XMax) for y in (b.YMin, b.YMax)
             for z in (b.ZMin, b.ZMax)]
    us, vs, ws = ([c.dot(a) for c in coins] for a in (u, v, w))
    uc = min(us) + fraction * (max(us) - min(us))
    depart = u * uc + w * (max(ws) - 1)
    verticale = Part.LineSegment(depart + v * (min(vs) - 1),
                                 depart + v * (max(vs) + 1)).toShape()
    morceaux = sorted(forme.common(verticale).Edges, key=lambda e: (-round(e.Length, 1),
                                                                    round(e.CenterOfMass.z, 1)))
    centre = morceaux[0].CenterOfMass if morceaux else b.Center
    return centre.dot(u), centre.dot(v)


def _couper_gardees(gardees, normale, distance):
    """Coupe les pièces gardées par un plan (voir dessin.couper) : les pièces
    rognées et le contour des sections."""
    sortie, sections = [], []
    for piece, forme in gardees:
        gardee, traces = couper([forme], normale, distance)
        if gardee:
            sortie.append((piece, gardee[0]))
            sections += traces
    return sortie, sections


def _coupe_y(gardees, y: float):
    """La coupe par le plan y = `y`, vue depuis la façade : garde ce qui est
    derrière lui."""
    return _couper_gardees(gardees, (0, -1, 0), -y)


def _poser_reperes(planche: Planche, r: Repere, vue: _VueDetail, premier: int,
                   decalage: float = 8.0) -> list[tuple[int, str]]:
    """Les repères d’une vue : une ligne de rappel d’un point de la pièce à son
    numéro ; les numéros, au-dessus de la vue dans l’ordre des pièces, de
    gauche à droite, au plus près de leur pièce sans se toucher."""
    # Deux pièces au même aplomb se départagent au dixième de mm : plus fin,
    # l’ordre dépendrait du système où l’on calcule.
    points = sorted(((r.p(*q), d) for d, q in vue.cibles()),
                    key=lambda c: (round(c[0][0], 1), round(c[0][1], 1), c[1]))
    pas = 6.0
    xs: list[float] = []
    for (x, _), _ in points:
        xs.append(max(x, xs[-1] + pas) if xs else x)
    # Le groupe recentré sur ses pièces, sans sortir de la vue.
    decale = sum(q[0] for q, _ in points) / len(points) - sum(xs) / len(xs)
    decale = min(max(decale, r.gauche - xs[0]), r.droite - xs[-1])
    xs = [x + decale for x in xs]
    y = r.haut + decalage
    sortie = []
    for numero, (((x0, y0), designation), x) in enumerate(zip(points, xs), premier):
        planche.page.trait([(x0, y0), (x, y - 1.2)], epaisseur=TRAIT_COTE)
        planche.page.plein([(x0 - 0.45, y0 - 0.45), (x0 + 0.45, y0 - 0.45),
                            (x0 + 0.45, y0 + 0.45), (x0 - 0.45, y0 + 0.45)])
        planche.page.texte(x, y, str(numero), taille=2.4, ancre="centre", gras=True)
        sortie.append((numero, designation))
    return sortie


def _pente(r: Repere, x0: float, x1: float, z: float) -> None:
    """La pente du fond : une flèche vers le point bas (x0), et son texte."""
    (xa, ya), (xb, yb) = r.p(x0, z), r.p(x1, z)
    r.page.trait([(xa, ya), (xb, yb)], epaisseur=TRAIT_COTE)
    r.page.plein([(xa, ya), (xa + 2.2, ya + 0.7), (xa + 2.2, ya - 0.7)])
    r.page.texte((xa + xb) / 2, ya + 0.8, f"pente {nettoyage.PENTE * 100:.0f} %",
                 taille=2.2, ancre="centre")


def _detail_nettoyage(c: Contexte) -> Planche:
    planche = c.planche("05-plenum-et-console.pdf")
    pl = nettoyage.Plenum.depuis(c.p)
    co = nettoyage.Console.depuis(c.p, pl)
    console = pignon.Console.depuis(c.p)
    ne = _nettoyage_du_detail(c)
    structure = c.groupes(*STRUCTURE_DU_PLENUM)
    zmin, zmax = c.phe - SOUS_LA_PHE, c.sol + AU_DESSUS_DU_SOL
    y0, y1 = pl.bandes[0]
    # Le plan des coupes : l’axe de l’évacuation de la bande 1, qui coupe aussi
    # sa grille, sa chaussette, le collecteur et un bac à fientes.
    yc = co.evacuations[0]
    plateau = console.dessus
    rouleau = nettoyage.ROULEAU
    diametre = f"Ø{rouleau:.1f}".replace(".", ",")

    zone = planche.zone()
    haut = Case(zone.x0, zone.y1 - 100, zone.x1, zone.y1)
    bas = Case(zone.x0, zone.y0, zone.x1, haut.y0)
    case_a, case_d = haut.grille(1, 2, poids=[3, 1])[0]
    case_b, case_c = bas.grille(1, 2)[0]
    reperes: list[tuple[int, str]] = []

    # A : la coupe le long de la bande 1, du bout de la console au mur du fond.
    gardees = _garder(ne + structure + c.groupes(*MURS),
                      _boite(ymax=y1 + 50, zmin=c.phe - 100, zmax=c.sol + 60))
    a = _VueDetail(*_coupe_y(gardees, yc), FACE, (
        ("Tasseau de bac", 0.15), ("Appui des tasseaux", 0.5), ("Fond de bac", 0.3), ("Membrane de bac", 0.45),
        ("Bande du tapis", 0.6), ("Rouleau du fond", 0.5), ("Rive de bac", 0.5)))
    r = planche.placer(a.vue(), case_a, marges=(8, 24, 44, 14))
    reperes += _poser_reperes(planche, r, a, len(reperes) + 1)
    r.horizontale(c.phe)
    r.niveau(c.phe, f"{niveau(c.phe)} PHE supposée")
    r.niveau(c.plancher, f"{niveau(c.plancher)} Plancher (dessus du châssis)")
    r.niveau(c.sol, f"{niveau(c.sol)} Sol de l’Abri")
    r.cote((r.u1, c.plancher), (r.u1, c.plancher + PLENUM), 4, f"{PLENUM:.0f} : plénum")
    _pente(r, 0, pl.x_haut * 0.6, c.plancher - 150)
    r.titre("Coupe du plénum le long de la bande 1",
            f"1:{r.echelle} ; plan vertical dans l’axe de l’évacuation au point bas, vu depuis la façade")

    # B : la sortie du tapis sur la console, même coupe que A.
    gardees = _garder(ne + structure, _boite(xmin=co.x_plateau - 20, xmax=-150,
                                            zmin=c.phe - 50, zmax=c.sol))
    b = _VueDetail(*_coupe_y(gardees, yc), FACE, tuple((d, 0.5) for d in (
        "Rouleau extérieur", "Palier", "Racleur", "Évacuation de bac", "Grille filtrante",
        "Chaussette filtrante", "Collecteur d’eau filtrée", "Bac à fientes",
        "Capot des bacs à fientes", "Traverse de berceau", "Déflecteur de grille")))
    r = planche.placer(b.vue(), case_b, marges=(24, 24, 44, 14))
    reperes += _poser_reperes(planche, r, b, len(reperes) + 1)
    r.horizontale(c.phe)
    r.niveau(c.phe, f"{niveau(c.phe)} PHE supposée")
    r.niveau(plateau, f"{niveau(plateau)} Plateau (PHE + {plateau - c.phe:.0f})",
             allonge=10)
    r.niveau(c.plancher, f"{niveau(c.plancher)} Plancher")
    r.cote((r.u0, c.phe), (r.u0, plateau), -8)
    xe = pl.x_exterieur
    r.cote((xe - rouleau / 2, pl.axe + rouleau / 2), (xe + rouleau / 2, pl.axe + rouleau / 2),
           5, diametre)
    # La pente de la grille, qui reçoit ce que le racleur fait tomber : à
    # confirmer au banc d’essai (ticket #36).
    xg0, xg1 = co.x_grille
    u, v = r.p(xg0, co.dessous_grille(xg0))
    r.page.texte(u - 3, v + 6, f"grille {nettoyage.PENTE_GRILLE:.0f}°, à confirmer au banc d’essai",
                 taille=2.2, ancre="droite")
    r.titre("Sortie du tapis sur la console", f"1:{r.echelle} ; même coupe que le plénum ; "
            f"dessous des bras à PHE + {console.z_bras - c.phe:.0f}")

    # C : la console vue depuis le pignon (la nourrice n’y est plus : son
    # coffret est sur le pignon, dans son angle arrière, hors de cette
    # planche). Les bacs à fientes se sortent de ce
    # côté, sur leurs glissières (ticket #37).
    gardees = _garder(ne + c.groupes(pignon.GROUPE), _boite(xmax=0, zmin=zmin, zmax=zmax))
    cc = _VueDetail(gardees, [], GAUCHE, tuple(
        (d, 0.5) for d in (
            "Motoréducteur du tapis", "Capot du motoréducteur", "Glissière de bac à fientes", "Vanne 3 voies motorisée",
            "Drain d’épandage")))
    r = planche.placer(cc.vue(), case_c, marges=(16, 24, 44, 14))
    reperes += _poser_reperes(planche, r, cc, len(reperes) + 1)
    r.horizontale(c.phe)
    r.niveau(c.phe, f"{niveau(c.phe)} PHE supposée")
    r.niveau(plateau, f"{niveau(plateau)} Plateau")
    r.cote((r.u0, c.phe), (r.u0, plateau), -8)
    _largeur_hors_tout(r)
    r.titre("Console vue depuis le pignon",
            f"1:{r.echelle} ; les bacs à fientes se sortent vers l’observateur sur leurs "
            "glissières, sous le plateau rehaussé")

    # D : le rouleau du fond, coupé au bord de la bande (palier, tendeur,
    # capteur de rotation, et leurs cales).
    gardees = _garder(ne + structure, _boite(xmin=pl.x_fond - 100, xmax=pl.x_haut + 20,
                                            ymax=y0 + 400, zmin=c.plancher + 40,
                                            zmax=c.plancher + PLENUM + 10))
    d = _VueDetail(*_coupe_y(gardees, y0 + nettoyage.RIVE[0] / 2), FACE, (
        ("Capteur de rotation", 0.5), ("Cale du capteur", 0.5), ("Palier", 0.5),
        ("Cale de palier", 0.5), ("Tendeur à vis", 0.5)))
    r = planche.placer(d.vue(), case_d, marges=(8, 24, 8, 14))
    reperes += _poser_reperes(planche, r, d, len(reperes) + 1)
    xr = pl.x_fond
    r.cote((xr - rouleau / 2, pl.axe - rouleau / 2), (xr + rouleau / 2, pl.axe - rouleau / 2),
           -6, diametre)
    r.titre("Rouleau du fond", f"1:{r.echelle} ; coupe au bord de la bande 1")

    _nomenclature(planche, reperes)
    return planche


def _nomenclature(planche: Planche, reperes: list[tuple[int, str]]) -> None:
    """Les repères et leur désignation, en colonnes dans le bandeau ; une
    désignation repérée sur deux vues y est une fois par repère."""
    bandeau = planche.bandeau()
    planche.page.texte(bandeau.x0, bandeau.y1 - 3, "Nomenclature du nettoyage",
                       taille=2.6, gras=True)
    par_colonne = -(-len(reperes) // 4)
    largeurs = (7, 44)
    for k in range(4):
        lignes = [(str(n), d) for n, d in reperes[k * par_colonne:(k + 1) * par_colonne]]
        if lignes:
            planche.tableau(bandeau.x0 + k * (sum(largeurs) + 1), bandeau.y1 - 5,
                            ("Rep.", "Désignation"), lignes, largeurs, taille=1.8)


# --- 06 Pose des portes ------------------------------------------------------

ECHELLE_SUPPORT, ECHELLE_POSEE = 10, 20
AUTOUR = 40  # ce que la vue du support garde autour de la porte
CADRE_TRAPPE = ("Montant du cadre de trappe", "Traverse du cadre de trappe")


class _PorteVue:
    """Une porte Thyra vue de face, du Côté protégé : ses cotes à l’écran (u
    vers la droite, v l’altitude), lues sur le modèle."""

    def __init__(self, porte: portes.PortePosee):
        self.porte = porte
        self.trous = porte.trous_fixation()
        self.direction = tuple(-self.trous[0].sens)
        self._axe = V(*_u(self.direction))
        fiche = porte.porte.fiche["passage"]
        # Le passage : son bord gauche au seuil est l’origine de la pose.
        self.u0 = self.u(porte.pose.bord_gauche)
        self.u1 = self.u0 + fiche["largeur_mm"]
        self.v0 = porte.pose.bord_gauche.z
        self.v1 = self.v0 + fiche["hauteur_mm"]
        self.place = porte.encombrement()
        self.cable = porte.porte.entree_cable(porte.pose)

    def u(self, point) -> float:
        return point.dot(self._axe)

    def bornes(self, boite) -> tuple[float, float]:
        """Les bords gauche et droit d’une boîte, à l’écran."""
        return tuple(sorted(self.u(V(x, y, 0)) for x, y in
                            ((boite.XMin, boite.YMin), (boite.XMax, boite.YMax))))

    @property
    def us_trous(self) -> list[float]:
        return sorted({round(self.u(t.centre), 1) for t in self.trous})

    @property
    def vs_trous(self) -> list[float]:
        return sorted({round(t.centre.z, 1) for t in self.trous})

    def bord_rangement(self) -> float:
        """Le bord du passage du côté où le vantail se range."""
        return self.u1 if self.porte.pose.rangement == portes.DROITE else self.u0

    def marquer_trous(self, r: Repere) -> None:
        for trou in self.trous:
            x, y = r.p(self.u(trou.centre), trou.centre.z)
            for dx, dy in ((2, 0), (0, 2)):
                r.page.trait([(x - dx, y - dy), (x + dx, y + dy)], epaisseur=0.25)

    def marquer_passage(self, r: Repere) -> None:
        r.ligne([(self.u0, self.v0), (self.u1, self.v0), (self.u1, self.v1),
                 (self.u0, self.v1), (self.u0, self.v0)], tirets=(2, 1), epaisseur=0.25)

    def marquer_cable(self, r: Repere) -> None:
        x, y = r.p(self.u(self.cable), self.cable.z)
        r.page.plein([(x, y), (x - 1, y - 1.8), (x + 1, y - 1.8)])


def _support(planche: Planche, case: Case, vue: _PorteVue,
             gardees: list[Part.Shape], origine: float, marges) -> Repere:
    """Le bois qui porte une porte, vu de face : en haut les trous depuis le
    passage ; à droite leur hauteur depuis `origine` (le Sol ou le terrain)."""
    r = planche.placer(projeter(gardees, vue.direction), case, marges=marges,
                       echelle=ECHELLE_SUPPORT)
    vue.marquer_trous(r)
    r.horizontale(origine, tirets=None, epaisseur=0.35, deborde=2)
    r.chaine([*vue.us_trous, vue.u0, vue.u1], r.v1, 4.5)
    r.chaine([origine, *vue.vs_trous], r.u1, 6, verticale=True)
    return r


def _posee(planche: Planche, case: Case, vue: _PorteVue, origine: float, marges,
           echelle: int) -> Repere:
    """Une porte posée, vue de face, fermée : sa place et l’entrée du câble."""
    r = planche.placer(projeter(formes(vue.porte.pieces()), vue.direction), case,
                       marges=marges, echelle=echelle)
    vue.marquer_passage(r)
    vue.marquer_cable(r)
    r.horizontale(origine, tirets=None, epaisseur=0.35, deborde=2)
    place, (a, b) = vue.place, vue.bornes(vue.place)
    cable = vue.u(vue.cable)
    r.cote((vue.bord_rangement(), place.ZMax), (cable, place.ZMax), 4)
    r.cote((a, origine), (b, origine), -5)
    r.cote((a, origine), (a, place.ZMin), -5, f"{place.ZMin - origine:.0f} : dessous")
    r.cote((a, place.ZMin), (a, place.ZMax), -5)
    r.cote((b, origine), (b, vue.cable.z), 6, f"{vue.cable.z - origine:.0f} : câble")
    r.cote((b, origine), (b, place.ZMax), 13)
    return r


def _place_dans_le_couloir(planche: Planche, case: Case, c: Contexte,
                           vue: _PorteVue, yi: float) -> None:
    """Le plan : la façade coupée à mi-hauteur du passage, la porte vue de
    dessus, et ce qu’elle laisse du Couloir."""
    place = vue.place
    mur = _garder(c.groupes(*MURS) + [x for x in c.modele.groupe(portes.GROUPE)
                                      if x.designation == "Cadre de porte des poules"],
                  _boite(xmax=place.XMax + 150, ymax=yi, zmin=c.sol))
    gardees, sections = _couper_gardees(mur, (0, 0, 1), (vue.v0 + vue.v1) / 2)
    fond = yi + COULOIR
    r = planche.placer(
        projeter([f for _, f in gardees] + formes(vue.porte.pieces()), DESSUS, sections),
        case, marges=(6, 19, 24, (fond - place.YMax) / ECHELLE_POSEE + 4),
        echelle=ECHELLE_POSEE)
    r.ligne([(r.u0, fond), (r.u1, fond)], tirets=(4, 1.5), epaisseur=0.25)
    x0, x1 = sorted((-vue.u0, -vue.u1))  # vu de l’intérieur, u va vers les x décroissants
    r.chaine([0, x0, x1], r.v0, -5)
    r.cote((r.u1, yi), (r.u1, place.YMax), 6, f"{place.YMax - yi:.0f} : porte")
    r.cote((r.u1, place.YMax), (r.u1, fond), 6, f"{fond - place.YMax:.0f} : passage libre")
    r.cote((r.u1, yi), (r.u1, fond), 13, f"{COULOIR:.0f} : Couloir")
    r.titre("Porte des poules — place dans le Couloir",
            f"1:{r.echelle}, vue de dessus ; depuis l’angle de l’ossature, côté Pignon technique",
            ecart=11)


def _pose_des_portes(c: Contexte) -> Planche:
    planche = c.planche("06-pose-des-portes.pdf")
    zone = planche.zone()
    milieu, droite = zone.x0 + 268, zone.x1
    y = zone.y1 - 108
    haut = Case(zone.x0, y, milieu, zone.y1).grille(1, 2)[0]
    bas = Case(zone.x0, zone.y0, milieu, y).grille(1, 2)[0]
    poules, *trappes = [_PorteVue(x) for x in c.modele.portes]
    place = poules.place
    imp = abri.Implantation(c.p)
    sol = imp.sol

    # La porte des poules : les bois de la façade qui la portent, sans le
    # doublage, puis la porte posée contre lui.
    (baie,) = [x for x in imp.baies_facade() if x.genre == "porte_poules"]
    x0, x1 = place.XMin - AUTOUR, place.XMax + AUTOUR
    debout = ("Montant", "Potelet")
    # Un bois debout à cheval sur le bord de la vue n’y serait qu’un trait.
    ossature = [x for x in c.groupes(OSSATURE) if x.designation not in debout
                or x0 < x.forme.BoundBox.Center.x < x1]
    gardees = _garder(
        ossature + [x for x in c.modele.groupe(portes.GROUPE)
                    if x.designation == "Cadre de porte des poules"],
        _boite(xmin=x0, xmax=x1, ymax=imp.yi0, zmin=sol - 60, zmax=place.ZMax + 10))
    gardees = [(x, f) for x, f in gardees if f.BoundBox.YMax <= imp.yi0 + 1]
    # Ceux qui montent d’un bout à l’autre des trous.
    montants = [x for x, _ in gardees if x.designation in debout
                and x.forme.BoundBox.ZMin < poules.vs_trous[0]
                and x.forme.BoundBox.ZMax > poules.vs_trous[-1]]
    r = _support(planche, haut[0], poules, [f for _, f in gardees], sol, (26, 19, 8, 9))
    r.chaine([poules.u(x.forme.BoundBox.Center) for x in montants], r.v0, -5)
    r.cote((r.u0, baie.z0), (r.u0, baie.z1), -5, f"{baie.z1 - baie.z0:.0f} : baie")
    r.cote((r.u0, sol), (r.u0, poules.v0), -13, f"{poules.v0 - sol:.0f} : seuil")
    r.cote((r.u0, poules.v0), (r.u0, poules.v1), -13)
    r.titre("Porte des poules — support",
            f"1:{r.echelle}, vu de l’intérieur, sans le doublage ; axes des montants ; hauteurs "
            f"depuis le Sol ({niveau(sol)})", ecart=12)
    r = _posee(planche, haut[1], poules, sol, (18, 17, 16, 8), ECHELLE_SUPPORT)
    r.titre("Porte des poules — posée",
            f"1:{r.echelle}, vue de l’intérieur ; hauteurs depuis le Sol", ecart=12)

    # Les trappes : leur cadre en bois, puis la porte posée.
    colonne = Case(milieu, zone.y0, droite, zone.y1)
    cases = colonne.grille(3, 1)
    _place_dans_le_couloir(planche, cases[0][0], c, poules, imp.yi0)
    for vue, case, (petite,) in zip(trappes, bas, cases[1:]):
        nom = vue.porte.nom
        parc = nom.removeprefix("Trappe ")
        bois = [x for x in c.modele.groupe(portes.GROUPE)
                if x.designation in CADRE_TRAPPE and parc in x.nom]
        montants = [x for x in bois if x.designation == CADRE_TRAPPE[0]]
        r = _support(planche, case, vue, formes(bois), 0, (16, 12, 8, 14))
        r.chaine([u for x in montants for u in vue.bornes(x.forme.BoundBox)], r.v1, 10)
        r.cote((r.u0, 0), (r.u0, vue.v0), -5, f"{vue.v0:.0f} : seuil")
        r.cote((r.u0, vue.v0), (r.u0, vue.v1), -5)
        r.cote((r.u0, r.v0), (r.u0, r.v1), -12, f"{r.v1 - r.v0:.0f} : montants")
        r.titre(f"{nom} — cadre", f"1:{r.echelle}, vu du Préau ; hauteurs depuis le terrain",
                ecart=7)
        r = _posee(planche, petite, vue, 0, (18, 20, 16, 8), ECHELLE_POSEE)
        r.titre(f"{nom} — posée", f"1:{r.echelle}, vue du Préau, où elle dépasse de "
                f"{vue.place.XLength:.0f} mm", ecart=15)

    pied = min(x.forme.BoundBox.ZMin for x in montants)
    planche.notes(planche.bandeau(), [
        "Croix : trous de fixation, six tire-fonds fournis avec chaque porte. "
        "Triangle : entrée du câble du bus, par-dessous (presse-étoupe M16). "
        "Tirets : passage, derrière le vantail fermé. Trait fort : Sol de l’Abri ou terrain.",
        "Porte des poules : un montant ou un potelet 45×95 derrière chaque trou ; baie de "
        f"{baie.u1 - baie.u0:.0f} × {baie.z1 - baie.z0:.0f} mm dans l’ossature, son bas à "
        f"{baie.z0 - sol:.0f} mm du Sol. La porte s’appuie sur le doublage et sur le cadre "
        "de la baie ; le caillebotis reste amovible sous elle.",
        f"Trappes : cadre en 45×95 classe 4 posé à plat, dans l’épaisseur des lisses ; son "
        f"pied est à {pied:.0f} mm du terrain, son haut sous la lisse du milieu. Le "
        "grillage s’agrafe dessus, côté Parc.",
        "Cotes de la porte : fiches d’intégration de Thyra, copiées dans plans/thyra/.",
    ], titre="Pose des portes")
    return planche


# --- DP2 Plan de masse -------------------------------------------------------


def _emprise(c: Contexte) -> float:
    """L’emprise au sol (m²) : la projection verticale de tout ce qui est
    construit, débords de toit compris (boîte de chaque pièce)."""
    faces = []
    for x in c.visibles:
        b = x.forme.BoundBox
        if x.groupe == GROUPE_PIEUX or b.XLength < 1 or b.YLength < 1:
            continue
        faces.append(Part.makePlane(b.XLength, b.YLength, V(b.XMin, b.YMin, 0)))
    return faces[0].fuse(faces[1:]).Area / 1e6


def _axe_coupe(c: Contexte) -> float:
    """Le plan de la coupe A–A : l’axe de la Rampe et de la porte des poules."""
    plateau = [x for x in c.modele.groupe(GROUPE_ACCES) if x.designation == "Plateau de rampe"]
    return round(plateau[0].forme.BoundBox.Center.x)


def _plan_de_masse(c: Contexte) -> Planche:
    planche = c.planche("dp2-plan-de-masse.pdf")
    gauche, droite = planche.zone().grille(1, 2, poids=[3, 2])[0]
    r = planche.placer(projeter(formes(c.visibles), DESSUS), gauche,
                       marges=(26, 34, 26, 16))
    _largeur_hors_tout(r)
    r.cote((r.u0, r.v0), (r.u0, r.v1), -10)
    toit = c.modele.boite(TOIT)
    r.cote((toit.XMin, toit.YMax), (toit.XMax, toit.YMax), 6)
    r.cote((toit.XMax, toit.YMin), (toit.XMax, toit.YMax), 8)
    # La trace de la coupe A–A, et le sens où l’on regarde (vers le Pignon
    # technique).
    xa = _axe_coupe(c)
    r.ligne([(xa, r.v0 - 600), (xa, r.v1 + 600)], tirets=(6, 1.5, 1, 1.5),
            epaisseur=0.3)
    x = r.p(xa, 0)[0]
    for y in (r.bas - 600 / r.echelle, r.haut + 600 / r.echelle):
        planche.page.plein([(x - 4.5, y), (x - 1.5, y + 1.3), (x - 1.5, y - 1.3)])
        planche.page.texte(x - 6, y - 1.2, "A", taille=3.2, ancre="droite", gras=True)
    for nom, boite in (("Abri", c.modele.boite(TOIT)),
                       ("Préau", c.modele.boite(COUVERTURE)),
                       ("Console", c.modele.boite(pignon.GROUPE))):
        x, y = r.p(boite.Center.x, boite.Center.y)
        planche.page.texte(x, y, nom, taille=3.0, ancre="centre", gras=True,
                           rotation=90 if nom == "Console" else 0)
    xf = (r.gauche + r.droite) / 2
    planche.page.texte(xf, r.bas - 16, "Façade avant (côté Préau)", taille=2.4,
                       ancre="centre")
    r.titre("Plan de masse générique", f"1:{r.echelle} ; toitures vues de dessus",
            ecart=23)

    planche.notes(Case(droite.x0 + 6, droite.y0, droite.x1, droite.y1), [
        "Plan de masse générique : le projet seul, sans la parcelle, sans "
        "orientation, sans limites ni distances aux limites.",
        HORS_DEPOT + " On y reporte l’implantation, les distances, les accès et "
        "les réseaux.",
        "",
        f"Emprise au sol (débords de toit compris) : {_emprise(c):.1f} m²"
        .replace(".", ","),
        f"Abri : {metres(c.L)} × {metres(c.P)} sur pieux vissés, plancher "
        f"{niveau(c.plancher)}.",
        f"Préau : {metres(c.preau.W)} × {metres(c.preau.D)}, toit en polycarbonate "
        "opale.",
        f"Enclos : {c.preau.surface_confinement:.1f} m².".replace(".", ",", 1),
        "Aucun remblai, aucune fosse, aucune dalle ; clôtures en grillage "
        "uniquement (transparentes aux crues).",
        "",
        "A : trace de la coupe A–A (DP3), flèches dans le sens du regard.",
        "Parcs et Maternité : non représentés.",
        TRANSPARENTS,
    ], titre="Plan de masse (DP2)")
    return planche


# --- DP3 Coupe ---------------------------------------------------------------


def _coupe(c: Contexte) -> Planche:
    planche = c.planche("dp3-coupe.pdf")
    gauche, droite = planche.zone().grille(1, 2, poids=[3, 1])[0]
    gardees, sections = couper(c.visibles, (1, 0, 0), _axe_coupe(c))
    r = planche.placer(projeter(gardees, DROITE, sections), gauche,
                       marges=(46, 26, 60, 8))
    _terrain(r, c, allonge=10)
    r.horizontale(c.plancher, tirets=(8, 1.5, 1, 1.5))
    r.niveau(c.plancher, f"{niveau(c.plancher)} Plancher (dessus du châssis)", allonge=10)
    r.niveau(c.sol, f"{niveau(c.sol)} Sol de l’Abri (caillebotis)")
    r.niveau(c.faitage, f"{niveau(c.faitage)} Faîtage de l’Abri")
    r.niveau(c.haut_preau, f"{niveau(c.haut_preau)} Point haut du Préau")
    u = r.u0
    r.cote((u, 0), (u, c.phe), -14, f"{c.phe:.0f} : PHE")
    r.cote((u, c.phe), (u, c.plancher), -14, "300 : marge PPRi")
    r.cote((u, 0), (u, c.plancher), -30)
    r.cote((u, 0), (u, c.faitage), -38)
    _largeur_hors_tout(r)
    r.titre("Coupe A–A", f"1:{r.echelle} ; plan vertical dans l’axe de la Rampe et "
            "de la porte des poules, vu depuis le pignon droit")

    planche.notes(Case(droite.x0 + 4, droite.y0, droite.x1, droite.y1), [
        "Le plancher de l’Abri (dessus du châssis acier) est à la PHE + 30 cm, "
        "règle du PPRi.",
        "",
        f"La PHE n’est pas encore connue : elle est supposée à {niveau(c.phe)}, et "
        "le plancher se règle de 0,80 à 1,80 m.",
        "",
        "Sous le plancher : pieux vissés et châssis ouvert, transparents à "
        "l’écoulement. Aucun remblai.",
        "",
        "Tout ce qui craint l’eau (coffret, bac à fientes, filtre) est au-dessus "
        "de la PHE.",
        "",
        "Traits épais : pièces coupées.",
        TRANSPARENTS,
    ], titre="Coupe A–A (DP3)")
    return planche


# --- DP4 Façades et toitures -------------------------------------------------


def _facades(c: Contexte) -> Planche:
    planche = c.planche("dp4-facades.pdf")
    (haut,), (bas,) = planche.zone().grille(2, 1)
    avant, arriere, toiture = haut.grille(1, 3)[0]
    gauche, droite = bas.grille(1, 2)[0]
    cases = [avant, arriere, gauche, droite]
    marges = (22, 24, 40, 4)
    hors_sol = _hors_sol(c.visibles)
    vues = [projeter(hors_sol, d) for _, d, _ in FACADES]
    n = _echelle_commune(zip(vues, cases), marges)
    for (titre, _, _), vue, case in zip(FACADES, vues, cases):
        r = planche.placer(vue, case, marges=marges, echelle=n)
        _terrain(r, c, allonge=4)
        r.niveau(c.plancher, f"{niveau(c.plancher)} Plancher", allonge=4)
        r.niveau(c.faitage, f"{niveau(c.faitage)} Faîtage", allonge=4)
        r.cote((r.u0, 0), (r.u0, r.v1), -10)
        _largeur_hors_tout(r)
        r.titre(titre, f"1:{n}")

    r = planche.placer(projeter(formes(c.visibles), DESSUS), toiture,
                       marges=(10, 24, 10, 4))
    _largeur_hors_tout(r)
    r.titre("Toitures", f"1:{r.echelle}, vues de dessus ; Abri {c.p.pente_toit:.0f}°, "
            f"Préau {c.p.pente_toit_preau:.0f}°")
    planche.notes(planche.bandeau(), [
        "Bardage : lames de bois 22×145, ton naturel. Toit de l’Abri : panneaux "
        "sandwich bac acier gris (opaque, isolé). Toit du Préau : polycarbonate "
        "alvéolaire opale. Châssis, pieux et console : acier galvanisé. Clôtures : "
        "grillage soudé galvanisé de 1,80 m et filet anti-oiseaux, aucun muret "
        "(transparence aux crues, PPRi).",
        TRANSPARENTS,
    ], titre="Matériaux et couleurs")
    return planche


# --- Les planches ------------------------------------------------------------

# Nom du PDF → (titre, référence de la planche).
PLANCHES = {
    "01-vue-d-ensemble.pdf": ("Vue d’ensemble", "01"),
    "02-elevations.pdf": ("Élévations", "02"),
    "03-chassis-et-pieux.pdf": ("Châssis et pieux", "03"),
    "04-details.pdf": ("Détails", "04"),
    "05-plenum-et-console.pdf": ("Détail du plénum et de la console", "05"),
    "06-pose-des-portes.pdf": ("Pose des portes", "06"),
    "dp2-plan-de-masse.pdf": ("Plan de masse générique", "DP2"),
    "dp3-coupe.pdf": ("Coupe A–A", "DP3"),
    "dp4-facades.pdf": ("Façades et toitures", "DP4"),
}

_CONSTRUCTEURS = {
    "01-vue-d-ensemble.pdf": _vue_d_ensemble,
    "02-elevations.pdf": _elevations,
    "03-chassis-et-pieux.pdf": _chassis_et_pieux,
    "04-details.pdf": _details,
    "05-plenum-et-console.pdf": _detail_nettoyage,
    "06-pose-des-portes.pdf": _pose_des_portes,
    "dp2-plan-de-masse.pdf": _plan_de_masse,
    "dp3-coupe.pdf": _coupe,
    "dp4-facades.pdf": _facades,
}


# Nom du PDF → nom de son aperçu SVG sur la page des plans (ticket #43).
APERCUS = {nom: f"apercu-{nom.removesuffix('.pdf')}.svg" for nom in PLANCHES}


def documents(modele: Modele, noms=None) -> dict[str, Planche]:
    """Les planches mises en page (toutes, ou celles nommées), dans l’ordre de
    PLANCHES : une page A3 chacune."""
    contexte = Contexte(modele)
    return {nom: _CONSTRUCTEURS[nom](contexte)
            for nom in PLANCHES if noms is None or nom in noms}


def planches(modele: Modele, noms=None) -> dict[str, bytes]:
    """Les PDF des planches (toutes, ou celles nommées), dans l’ordre de
    PLANCHES."""
    return {nom: document.octets() for nom, document in documents(modele, noms).items()}


def planches_et_apercus(modele: Modele) -> tuple[dict[str, bytes], dict[str, str]]:
    """Les PDF de toutes les planches et leurs aperçus SVG, mis en page une
    seule fois."""
    mis_en_page = documents(modele)
    return ({nom: d.octets() for nom, d in mis_en_page.items()},
            {APERCUS[nom]: d.page.svg() for nom, d in mis_en_page.items()})
