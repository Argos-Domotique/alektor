"""Le Nettoyage sur la console (ticket #28) : bacs à fientes et leur capot,
grilles filtrantes et chaussettes, collecteur, vanne 3 voies et drains,
vérifiés sur la géométrie du modèle pour plusieurs jeux de paramètres. La
nourrice n’y est plus (ticket #35, test_nourrice.py). Depuis le ticket #36,
la grille reçoit ce que le racleur fait tomber et l’évacuation de secours :
elle est sous les deux, pentue à 30 à 35°, et le collecteur est sous elle."""

import math
from collections import Counter

import FreeCAD
import Part
import pytest

from alektor import export, nettoyage, pignon, reservations
from alektor.chiffrage import chiffrer
from alektor.etapes import ETAPES, etape
from alektor.modele import construire
from alektor.prix import table_versionnee
from parametres import ParametreHorsLimites, Parametres

JEUX = {
    "plancher 0,80 m": Parametres(hauteur_plancher=0.80),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}
TOL = 1e-6

# Par bande, et communs, ce que le ticket demande sur la console.
PAR_BANDE = {
    "Capot des bacs à fientes": 1,
    "Grille filtrante": 1,
    "Chaussette filtrante": 1,
}
COMMUNS = {
    "Collecteur d’eau filtrée": 1,
    "Vanne 3 voies motorisée": 1,
    "Drain d’épandage": 2,
}
# Ce qui craint l’eau : au-dessus de la PHE.
CRAINT_L_EAU = ("Bac à fientes", "Grille filtrante", "Chaussette filtrante",
                "Vanne 3 voies motorisée", "Coffret de la nourrice", "Réducteur de pression",
                "Manomètre", "Nourrice", "Vanne à bille motorisée", "Robinet de purge")
RETIREES = ("Bac à fientes", "Filtre", "Départ d’épandage")


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    return p, construire(p)


def _dessous_a(forme, x):
    """Le dessous de la forme au droit de x."""
    lame = Part.makeBox(2, 2e5, 2e5, FreeCAD.Vector(x - 1, -1e5, -1e5))
    return forme.common(lame).BoundBox.ZMin


def _passe_librement(forme, x, y):
    """Une verticale en (x, y) traverse-t-elle la forme sans la toucher ?"""
    fil = Part.makeBox(1, 1, 2e5, FreeCAD.Vector(x - 0.5, y - 0.5, -1e5))
    return forme.common(fil).Volume < 1e-6


def _de(modele, designation):
    return [x for x in nettoyage.pieces(modele) if x.designation == designation]


def _console(modele):
    return [x for x in nettoyage.pieces(modele)
            if x.designation in nettoyage.SUR_LA_CONSOLE]


def test_le_groupe_nettoyage_montre_le_materiel_de_la_console(jeu):
    p, modele = jeu
    comptes = Counter(x.designation for x in nettoyage.pieces(modele))
    # Autant de bacs que la largeur de la grille en accepte.
    assert comptes["Bac à fientes"] == (2 if p.nombre_poules == 20 else 3) * p.bandes_tapis
    for designation, n in PAR_BANDE.items():
        assert comptes[designation] == n * p.bandes_tapis, designation
    for designation, n in COMMUNS.items():
        assert comptes[designation] == n, designation
    assert set(PAR_BANDE) | set(COMMUNS) <= nettoyage.SUR_LA_CONSOLE
    for piece in _console(modele):
        assert piece.materiau in export.MATERIAUX, piece.nom
        assert not piece.materiau.startswith(export.PREFIXE_RESERVATION), piece.nom
        assert piece.forme.Volume > 0, piece.nom


def test_les_bacs_a_fientes_sont_a_la_norme_europe(jeu):
    _, modele = jeu
    for bac in _de(modele, "Bac à fientes"):
        b = bac.forme.BoundBox
        assert sorted((round(b.XLength), round(b.YLength), round(b.ZLength))) == [
            120, 400, 600], bac.nom
        # Ouvert par-dessus : bien moins de matière que sa boîte.
        assert bac.forme.Volume < 0.2 * b.XLength * b.YLength * b.ZLength, bac.nom


def test_les_reservations_remplacees_n_existent_plus(jeu):
    _, modele = jeu
    designations = {x.designation for x in modele.groupe(reservations.GROUPE)}
    for retiree in RETIREES:
        assert retiree not in designations
        assert retiree not in reservations.COULEURS
    assert "Coffret technique" in designations


def _grille_de(modele, piece):
    """La grille de la bande de la pièce (même lieu « bande k »)."""
    (lieu,) = [m for m in ("bande 1", "bande 2", "bande 3", "bande 4")
               if f" {m} " in f" {piece.nom} "]
    (grille,) = [g for g in _de(modele, "Grille filtrante") if f" {lieu} " in f" {g.nom} "]
    return grille


def _pente_degres(grille):
    g = grille.forme.BoundBox
    xa, xb = g.XMin + 5, g.XMax - 5
    return math.degrees(math.atan2(_dessous_a(grille.forme, xb) - _dessous_a(grille.forme, xa),
                                   xb - xa))


def test_la_grille_est_sous_le_racleur_et_sous_l_evacuation(jeu):
    """Le racleur fait tomber sur la grille ce que porte la bande (fientes
    chaque jour, eau et résidus au lavage) ; l’évacuation du Bac de
    rétention, une sécurité, se vide sur la même grille (ticket #40)."""
    _, modele = jeu
    for racleur in _de(modele, "Racleur"):
        r = racleur.forme.BoundBox
        g = _grille_de(modele, racleur).forme.BoundBox
        assert g.XMin <= r.XMin and r.XMax <= g.XMax, racleur.nom
        assert r.YMin <= g.YMin and g.YMax <= r.YMax, racleur.nom
        assert g.ZMax < r.ZMin, racleur.nom
    for evacuation in _de(modele, "Évacuation de bac"):
        t = evacuation.forme.BoundBox
        grille = _grille_de(modele, evacuation)
        g = grille.forme.BoundBox
        # L’eau tombe du tuyau ; la collerette, plus large, reste dans le fond.
        rayon = nettoyage.EVACUATION / 2
        assert g.XMin <= t.Center.x - rayon and t.Center.x + rayon <= g.XMax, grille.nom
        assert g.YMin <= t.YMin and t.YMax <= g.YMax, grille.nom
        assert g.ZMax <= t.ZMin, grille.nom


def test_la_grille_est_pentue_de_30_a_35_degres_vers_les_bacs(jeu):
    """Assez pentue pour que des fientes collantes y glissent aussi à sec (à
    confirmer au banc d’essai) ; le bout bas, côté extérieur."""
    _, modele = jeu
    for grille in _de(modele, "Grille filtrante"):
        assert 30 <= _pente_degres(grille) <= 35, grille.nom
        assert math.isclose(_pente_degres(grille),
                            nettoyage.PENTE_GRILLE, abs_tol=0.1), grille.nom


def test_chaque_bac_a_fientes_est_sous_le_bout_bas_de_la_grille_de_sa_bande(jeu):
    p, modele = jeu
    par_grille = Counter()
    for bac in _de(modele, "Bac à fientes"):
        b = bac.forme.BoundBox
        grille = _grille_de(modele, bac)
        g = grille.forme.BoundBox
        assert b.XMin < g.XMin < b.XMax, bac.nom
        # Il déborde au plus de la place que laisse la jupe du capot.
        deborde = nettoyage.CAPOT_JEU[1] + nettoyage.CAPOT
        assert g.YMin - deborde <= b.YMin and b.YMax <= g.YMax + deborde, bac.nom
        assert b.ZMax < g.ZMin, bac.nom
        par_grille[grille.nom] += 1
    assert len(par_grille) == p.bandes_tapis


def test_tout_ce_qui_glisse_sur_la_grille_finit_dans_un_bac(jeu):
    """Relecture du 13 décembre 2026 : deux bacs laissaient le tiers de la grille
    verser au sol. Sur toute sa largeur, il y a un bac dessous, ou un déflecteur
    devant, dont les deux pans finissent au-dessus d’un bac."""
    _, modele = jeu
    bacs = [x.forme.BoundBox for x in _de(modele, "Bac à fientes")]

    def dans_un_bac(y, paroi=0):
        return any(b.YMin + paroi <= y <= b.YMax - paroi for b in bacs)

    for grille in _de(modele, "Grille filtrante"):
        g = grille.forme.BoundBox
        deflecteurs = [x.forme.BoundBox for x in _de(modele, "Déflecteur de grille")
                       if x.forme.BoundBox.YMin < g.YMax and x.forme.BoundBox.YMax > g.YMin]
        for k in range(int(g.YLength)):
            y = g.YMin + 0.5 + k
            assert dans_un_bac(y) or any(d.YMin <= y <= d.YMax for d in deflecteurs), (grille.nom, y)
        for d in deflecteurs:
            assert abs(d.XMin - g.XMin) < 1, grille.nom  # jusqu’au bout bas
            for y in (d.YMin, d.YMax):
                assert dans_un_bac(y, 15) or min(abs(y - g.YMin), abs(y - g.YMax)) < 1, (grille.nom, y)


def test_le_capot_couvre_les_bacs_et_s_ouvre_sous_le_bout_bas_de_la_grille(jeu):
    p, modele = jeu
    bacs = _de(modele, "Bac à fientes")
    for capot in _de(modele, "Capot des bacs à fientes"):
        c = capot.forme.BoundBox
        sous = [b.forme.BoundBox for b in bacs
                if c.YMin <= b.forme.BoundBox.YMin and b.forme.BoundBox.YMax <= c.YMax]
        assert len(sous) == (2 if p.nombre_poules == 20 else 3), capot.nom
        for b in sous:
            assert c.XMin <= b.XMin and c.ZMax > b.ZMax, capot.nom
        # La fente : là où les solides quittent la grille, une verticale passe
        # sans toucher le capot, au droit de chaque bac.
        g = _grille_de(modele, capot).forme.BoundBox
        assert c.ZMax < g.ZMin, capot.nom
        for b in sous:
            assert _passe_librement(capot.forme, g.XMin - 2, (b.YMin + b.YMax) / 2), capot.nom


def test_le_collecteur_recoit_l_eau_qui_traverse_la_grille(jeu):
    """Sous la grille, de son bout haut jusqu’au-delà du racleur : l’eau qui la
    traverse ne tombe pas dans un bac à fientes."""
    _, modele = jeu
    (collecteur,) = _de(modele, "Collecteur d’eau filtrée")
    k = collecteur.forme.BoundBox
    for racleur in _de(modele, "Racleur"):
        grille = _grille_de(modele, racleur)
        g, r = grille.forme.BoundBox, racleur.forme.BoundBox
        assert k.XMin <= r.XMin and g.XMax <= k.XMax, grille.nom
        assert k.YMin <= g.YMin and g.YMax <= k.YMax, grille.nom
        assert k.ZMax <= _dessous_a(grille.forme, k.XMin + 1), grille.nom
    for bac in _de(modele, "Bac à fientes"):
        assert k.XMin > bac.forme.BoundBox.XMax, bac.nom


def test_la_chaussette_est_sous_la_grille_dans_le_collecteur(jeu):
    _, modele = jeu
    (collecteur,) = _de(modele, "Collecteur d’eau filtrée")
    k = collecteur.forme.BoundBox
    for chaussette in _de(modele, "Chaussette filtrante"):
        c = chaussette.forme.BoundBox
        grille = _grille_de(modele, chaussette)
        g = grille.forme.BoundBox
        assert g.XMin <= c.XMin and c.XMax <= g.XMax, chaussette.nom
        assert c.ZMax <= _dessous_a(grille.forme, c.XMin + 1) + TOL, chaussette.nom
        assert k.XMin <= c.XMin and c.XMax <= k.XMax and k.ZMin < c.ZMin, chaussette.nom
        # Sous la chute du racleur : l’eau du lavage la traverse.
        (racleur,) = [r for r in _de(modele, "Racleur") if _grille_de(modele, r) is grille]
        r = racleur.forme.BoundBox
        assert c.XMin < (r.XMin + r.XMax) / 2 < c.XMax, chaussette.nom


def test_l_eau_filtree_descend_du_collecteur_a_la_vanne_puis_aux_drains(jeu):
    """Un drain de chaque côté de la vanne, dans l’axe de ses sorties (ticket
    #51), à la place que lui laissent l’embout, le tube, la réduction et le
    manchon ; il part plus bas que la sortie et descend."""
    _, modele = jeu
    (collecteur,) = _de(modele, "Collecteur d’eau filtrée")
    (vanne,) = _de(modele, "Vanne 3 voies motorisée")
    k, v = collecteur.forme.BoundBox, vanne.forme.BoundBox
    assert v.ZMax <= k.ZMin + TOL
    assert k.XMin <= v.Center.x <= k.XMax and k.YMin <= v.Center.y <= k.YMax
    drains = _de(modele, "Drain d’épandage")
    assert sorted(d.nom for d in drains) == ["Drain d’épandage Parc A 1",
                                             "Drain d’épandage Parc B 1"]
    # La boîte exacte : celle d’OCC déborde autour d’un tube courbé.
    a, b = (d.forme.optimalBoundingBox(False) for d in sorted(drains, key=lambda d: d.nom))
    assert a.YMax < v.YMin and v.YMax < b.YMin
    assert v.YMin - a.YMax == pytest.approx(b.YMin - v.YMax, abs=0.01)
    axe = v.ZMin + nettoyage.VANNE_3V[0] / 2
    for d in (a, b):
        assert v.XMin <= d.Center.x <= v.XMax
        assert d.ZMax - nettoyage.DRAIN_DIAMETRE / 2 <= axe and d.ZMin < v.ZMin


def test_la_vanne_et_ses_raccords_tiennent_entre_deux_bras(jeu):
    """De la vanne au drain, tout est droit : embout, tube, réduction et manchon
    tiennent entre deux bras ; seul le drain, souple, passe dessous."""
    _, modele = jeu
    (vanne,) = _de(modele, "Vanne 3 voies motorisée")
    y = vanne.forme.BoundBox.Center.y
    bras = _bras(modele)
    portee = nettoyage.RACCORDS_DRAIN[-1]
    assert all(b1 <= y - portee or y + portee <= b0 for b0, b1 in bras)
    assert any(b1 < y < b0 for (_, b1), (b0, _) in zip(bras, bras[1:]))


def _bras(modele):
    return sorted((x.forme.BoundBox.YMin, x.forme.BoundBox.YMax) for x in modele.groupe(pignon.GROUPE)
                  if x.designation == "Bras de console")


def test_le_pied_du_capot_laisse_la_place_des_boulons_du_berceau(jeu):
    """Entre un bras et le pied du capot : l’équerre de la traverse et la
    rondelle de son boulon."""
    _, modele = jeu
    place = nettoyage.BERCEAU_EQUERRE[2] + nettoyage.BERCEAU_BOULON_TRAVERSE + nettoyage.RONDELLE_M8[0] / 2
    pied = nettoyage.CAPOT_PATTE[1]
    for capot in _de(modele, "Capot des bacs à fientes"):
        c = capot.forme.BoundBox
        for b0, b1 in _bras(modele):
            for ya, yb in ((c.YMin - pied, c.YMin), (c.YMax, c.YMax + pied)):
                assert yb <= b0 - place or ya >= b1 + place, capot.nom


def test_une_traverse_laisse_l_epaisseur_de_ses_deux_equerres(jeu):
    _, modele = jeu
    bras = _bras(modele)
    ep = nettoyage.BERCEAU_EQUERRE[2]
    for t in _de(modele, "Traverse de berceau"):
        b = t.forme.BoundBox
        assert any(abs(b.YMin - b1 - ep) < 0.01 and abs(b0 - ep - b.YMax) < 0.01
                   for (_, b1), (b0, _) in zip(bras, bras[1:])), t.nom
        assert t.longueur_mm == round(b.YLength)


def test_le_collecteur_se_visse_sur_un_bras_a_chaque_bout(jeu):
    """Ses deux pattes posent sur le bras voisin et en dépassent l’axe, où
    entre la vis."""
    _, modele = jeu
    (collecteur,) = _de(modele, "Collecteur d’eau filtrée")
    k = collecteur.forme.BoundBox
    axes = [(b0 + b1) / 2 for b0, b1 in _bras(modele)]
    assert any(k.YMin < y < k.YMin + 60 for y in axes)
    assert any(k.YMax - 60 < y < k.YMax for y in axes)


def test_ce_qui_craint_l_eau_est_au_dessus_de_la_phe(jeu):
    p, modele = jeu
    phe = p.phe * 1000
    for designation in CRAINT_L_EAU:
        for piece in _de(modele, designation):
            assert piece.forme.BoundBox.ZMin >= phe - TOL, piece.nom


def _chevauche(a, b) -> bool:
    ba, bb = a.forme.BoundBox, b.forme.BoundBox
    if (ba.XMax - 0.5 < bb.XMin or bb.XMax - 0.5 < ba.XMin
            or ba.YMax - 0.5 < bb.YMin or bb.YMax - 0.5 < ba.YMin
            or ba.ZMax - 0.5 < bb.ZMin or bb.ZMax - 0.5 < ba.ZMin):
        return False
    return a.forme.common(b.forme).Volume >= 1.0


def test_aucune_piece_de_la_console_ne_chevauche_la_structure_le_coffret_ni_une_autre(jeu):
    _, modele = jeu
    console = _console(modele)
    autres = [x for x in modele.pieces if x.groupe not in nettoyage.GROUPES]
    assert any(x.designation == "Coffret technique" for x in autres)
    for piece in console:
        for autre in autres:
            assert not _chevauche(piece, autre), f"{piece.nom} × {autre.nom}"
    for i, piece in enumerate(console):
        for autre in nettoyage.pieces(modele):
            if autre is not piece and (autre not in console or console.index(autre) > i):
                assert not _chevauche(piece, autre), f"{piece.nom} × {autre.nom}"


def test_le_plateau_s_arrete_avant_les_bacs(jeu):
    _, modele = jeu
    (plateau,) = [x for x in modele.groupe(pignon.GROUPE)
                  if x.designation == "Plateau de console"]
    pl = plateau.forme.BoundBox
    for bac in _de(modele, "Bac à fientes"):
        assert pl.XMax < bac.forme.BoundBox.XMin, bac.nom


# --- La longueur des drains ---------------------------------------------------


def test_la_longueur_des_drains_est_un_parametre_de_25_m_par_defaut():
    assert Parametres().longueur_drain == pytest.approx(25.0)
    modele = construire(Parametres(longueur_drain=30.0))
    for drain in _de(modele, "Drain d’épandage"):
        assert drain.longueur_mm == 30000, drain.nom


@pytest.mark.parametrize("longueur", [0.0, -5.0])
def test_une_longueur_de_drain_nulle_ou_negative_est_refusee(longueur):
    with pytest.raises(ParametreHorsLimites, match="longueur_drain"):
        Parametres(longueur_drain=longueur)


@pytest.fixture(scope="module")
def prix():
    return table_versionnee()


@pytest.mark.parametrize("nom", list(JEUX))
def test_chaque_piece_de_la_console_a_un_prix_et_les_drains_sont_chiffres(prix, nom):
    p = JEUX[nom]
    c = chiffrer(construire(p), prix)
    lignes = [l for l in c.lignes if l.groupe in nettoyage.GROUPES]
    assert {l.designation for l in lignes} >= {"Bac à fientes", "Déflecteur de grille"} | set(PAR_BANDE) | set(COMMUNS)
    assert [(l.designation, l.section) for l in lignes if l.montant is None] == []
    drains = [l for l in lignes if l.designation == "Drain d’épandage"]
    assert sum(l.besoin for l in drains) == pytest.approx(2 * p.longueur_drain)


# --- L’étape de montage ---------------------------------------------------------


def test_l_etape_nettoyage_sur_la_console_suit_la_console():
    noms = [e.nom for e in ETAPES]
    assert noms.index("Nettoyage sur la console") == noms.index("Console") + 1
    modele = construire(Parametres())
    for piece in nettoyage.pieces(modele):
        if piece.designation in nettoyage.LAVAGE | nettoyage.NOURRICE:
            continue  # test_lavage.py, test_nourrice.py
        attendue = ("Nettoyage sur la console" if piece.designation in nettoyage.SUR_LA_CONSOLE
                    else "Nettoyage du plénum")
        assert etape(piece).nom == attendue, piece.nom
