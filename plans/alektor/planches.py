"""Les plans A3 : une planche par PDF, vues calculées par TechDraw (voir
alektor.dessin).

Pour construire : vue d’ensemble, élévations (ossature de l’Abri, charpente du
Préau), plan du châssis et des pieux, détails (Rampe, palier et escalier de
service, console du Pignon technique). Pour la déclaration préalable : plan de
masse générique (DP2), coupe cotée avec le terrain naturel, la PHE et la marge
de 30 cm (DP3), façades et toitures (DP4).

Le plan de masse est générique : le projet seul, sans parcelle ni orientation.
Le plan de situation (DP1) et le plan de masse sur la parcelle réelle se font
hors du dépôt, qui est public.

Le grillage, le filet et la jupe anti-renard ne sont pas dessinés : ils sont
transparents, et cacheraient tout le reste. Les Réservations non plus : elles
ont leur tableau des cotes.
"""

from __future__ import annotations

import FreeCAD
import Part

from alektor import pignon, quincaillerie, reservations
from alektor.abri import LISSES_APPUI, OSSATURE, PLANCHER, TOIT
from alektor.acces import GROUPE as GROUPE_ACCES
from alektor.chassis import GROUPE_CHASSIS, GROUPE_PIEUX
from alektor.dessin import (
    Case, Planche, Repere, axes, couper, echelle_pour, formes, metres,
    niveau, projeter,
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
    "dp2-plan-de-masse.pdf": ("Plan de masse générique", "DP2"),
    "dp3-coupe.pdf": ("Coupe A–A", "DP3"),
    "dp4-facades.pdf": ("Façades et toitures", "DP4"),
}

_CONSTRUCTEURS = {
    "01-vue-d-ensemble.pdf": _vue_d_ensemble,
    "02-elevations.pdf": _elevations,
    "03-chassis-et-pieux.pdf": _chassis_et_pieux,
    "04-details.pdf": _details,
    "dp2-plan-de-masse.pdf": _plan_de_masse,
    "dp3-coupe.pdf": _coupe,
    "dp4-facades.pdf": _facades,
}


def planches(modele: Modele, noms=None) -> dict[str, bytes]:
    """Les PDF des planches (toutes, ou celles nommées), dans l’ordre de
    PLANCHES."""
    contexte = Contexte(modele)
    return {nom: _CONSTRUCTEURS[nom](contexte).octets()
            for nom in PLANCHES if noms is None or nom in noms}
