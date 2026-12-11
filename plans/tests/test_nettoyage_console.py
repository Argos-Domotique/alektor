"""Le Nettoyage sur la console (ticket #28) : bacs à fientes et leur capot,
grilles filtrantes et chaussettes, collecteur, nourrice, vanne 3 voies et
drains, vérifiés sur la géométrie du modèle pour plusieurs jeux de
paramètres."""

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
    "Bac à fientes": 2,
    "Capot des bacs à fientes": 1,
    "Grille filtrante": 1,
    "Chaussette filtrante": 1,
}
COMMUNS = {
    "Collecteur d’eau filtrée": 1,
    "Vanne 3 voies motorisée": 1,
    "Drain d’épandage": 2,
    "Platine de la nourrice": 1,
    "Arrivée de la nourrice": 1,
    "Réducteur de pression": 1,
    "Manomètre": 1,
    "Nourrice": 1,
    "Vanne à bille motorisée": 2,
    "Robinet de purge": 1,
}
# Ce qui craint l’eau : au-dessus de la PHE.
CRAINT_L_EAU = ("Bac à fientes", "Grille filtrante", "Chaussette filtrante",
                "Réducteur de pression", "Manomètre", "Nourrice",
                "Vanne à bille motorisée", "Robinet de purge", "Vanne 3 voies motorisée")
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
    return [x for x in modele.groupe(nettoyage.GROUPE) if x.designation == designation]


def _console(modele):
    return [x for x in modele.groupe(nettoyage.GROUPE)
            if x.designation in nettoyage.SUR_LA_CONSOLE]


def test_le_groupe_nettoyage_montre_le_materiel_de_la_console(jeu):
    p, modele = jeu
    comptes = Counter(x.designation for x in modele.groupe(nettoyage.GROUPE))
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
            220, 400, 600], bac.nom
        # Ouvert par-dessus : bien moins de matière que sa boîte.
        assert bac.forme.Volume < 0.2 * b.XLength * b.YLength * b.ZLength, bac.nom


def test_les_reservations_remplacees_n_existent_plus(jeu):
    _, modele = jeu
    designations = {x.designation for x in modele.groupe(reservations.GROUPE)}
    for retiree in RETIREES:
        assert retiree not in designations
        assert retiree not in reservations.COULEURS
    assert "Coffret technique" in designations


def test_chaque_bac_a_fientes_est_sous_un_racleur(jeu):
    p, modele = jeu
    racleurs = _de(modele, "Racleur")
    par_racleur = Counter()
    for bac in _de(modele, "Bac à fientes"):
        b = bac.forme.BoundBox
        dessus = [r for r in racleurs
                  if b.XMin <= r.forme.BoundBox.XMin and r.forme.BoundBox.XMax <= b.XMax + TOL
                  and r.forme.BoundBox.YMin <= b.YMin and b.YMax <= r.forme.BoundBox.YMax
                  and b.ZMax <= r.forme.BoundBox.ZMin]
        assert len(dessus) == 1, bac.nom
        par_racleur[dessus[0].nom] += 1
    assert sorted(par_racleur.values()) == [2] * p.bandes_tapis


def test_le_capot_couvre_les_bacs_et_s_ouvre_sous_la_sortie_du_tapis(jeu):
    _, modele = jeu
    bacs = _de(modele, "Bac à fientes")
    for capot in _de(modele, "Capot des bacs à fientes"):
        c = capot.forme.BoundBox
        sous = [b.forme.BoundBox for b in bacs
                if c.YMin <= b.forme.BoundBox.YMin and b.forme.BoundBox.YMax <= c.YMax]
        assert len(sous) == 2, capot.nom
        for b in sous:
            assert c.XMin <= b.XMin and c.ZMax > b.ZMax, capot.nom
        # La fente : sous chaque racleur, une verticale passe sans toucher le capot.
        (racleur,) = [r for r in _de(modele, "Racleur")
                      if r.forme.BoundBox.YMin <= c.Center.y <= r.forme.BoundBox.YMax]
        r = racleur.forme.BoundBox
        assert _passe_librement(capot.forme, (r.XMin + r.XMax) / 2, c.Center.y)


def test_la_grille_est_sous_la_sortie_des_bacs_de_retention_et_au_dessus_d_un_bac(jeu):
    _, modele = jeu
    grilles = _de(modele, "Grille filtrante")
    bacs = _de(modele, "Bac à fientes")
    for trop_plein in _de(modele, "Trop-plein"):
        t = trop_plein.forme.BoundBox
        (grille,) = [g for g in grilles
                     if g.forme.BoundBox.XMin <= t.XMin and t.XMax <= g.forme.BoundBox.XMax
                     and g.forme.BoundBox.YMin <= t.YMin and t.YMax <= g.forme.BoundBox.YMax]
        g = grille.forme.BoundBox
        assert g.ZMax <= t.ZMin, grille.nom
        # Inclinée vers le bac : son bout bas, côté extérieur, au-dessus d’un bac.
        assert _dessous_a(grille.forme, g.XMin + 1) < _dessous_a(
            grille.forme, g.XMax - 1) - 10, grille.nom
        (bac,) = [b for b in bacs
                  if b.forme.BoundBox.XMin <= g.XMin <= b.forme.BoundBox.XMax
                  and b.forme.BoundBox.YMin <= g.YMin and g.YMax <= b.forme.BoundBox.YMax]
        assert bac.forme.BoundBox.ZMax <= g.ZMin, grille.nom


def test_la_chaussette_est_sous_la_grille_dans_le_collecteur(jeu):
    _, modele = jeu
    (collecteur,) = _de(modele, "Collecteur d’eau filtrée")
    k = collecteur.forme.BoundBox
    for chaussette in _de(modele, "Chaussette filtrante"):
        c = chaussette.forme.BoundBox
        (grille,) = [g for g in _de(modele, "Grille filtrante")
                     if g.forme.BoundBox.YMin <= c.Center.y <= g.forme.BoundBox.YMax]
        g = grille.forme.BoundBox
        assert g.XMin <= c.XMin and c.XMax <= g.XMax, chaussette.nom
        assert c.ZMax <= _dessous_a(grille.forme, c.Center.x) + TOL, chaussette.nom
        assert k.XMin <= c.XMin and c.XMax <= k.XMax and k.ZMin < c.ZMin, chaussette.nom


def test_l_eau_filtree_descend_du_collecteur_a_la_vanne_puis_aux_drains(jeu):
    _, modele = jeu
    (collecteur,) = _de(modele, "Collecteur d’eau filtrée")
    (vanne,) = _de(modele, "Vanne 3 voies motorisée")
    k, v = collecteur.forme.BoundBox, vanne.forme.BoundBox
    assert v.ZMax <= k.ZMin + TOL
    assert k.XMin <= v.Center.x <= k.XMax and k.YMin <= v.Center.y <= k.YMax
    drains = _de(modele, "Drain d’épandage")
    assert sorted(d.nom for d in drains) == ["Drain d’épandage Parc A 1",
                                             "Drain d’épandage Parc B 1"]
    for drain in drains:
        d = drain.forme.BoundBox
        assert d.ZMax <= v.ZMin + TOL and d.ZMin < v.ZMin, drain.nom
        assert v.XMin <= d.Center.x <= v.XMax and v.YMin <= d.Center.y <= v.YMax, drain.nom


def test_la_nourrice_est_a_cote_du_coffret_dans_l_ordre(jeu):
    _, modele = jeu
    (coffret,) = [x for x in modele.groupe(reservations.GROUPE)
                  if x.designation == "Coffret technique"]
    c = coffret.forme.BoundBox
    ordre = ["Arrivée de la nourrice", "Réducteur de pression", "Manomètre",
             "Vanne à bille motorisée", "Robinet de purge"]
    centres = []
    for designation in ordre:
        pieces = sorted(_de(modele, designation), key=lambda x: x.forme.BoundBox.Center.y)
        centres += [x.forme.BoundBox.Center.y for x in pieces]
        for piece in pieces:
            b = piece.forme.BoundBox
            assert b.YMin >= c.YMax - TOL, piece.nom  # à côté, hors du coffret
            assert c.XMin <= b.Center.x <= c.XMax, piece.nom
    assert centres == sorted(centres)
    assert sorted(x.nom for x in _de(modele, "Vanne à bille motorisée")) == [
        "Vanne à bille motorisée zone arrière 1", "Vanne à bille motorisée zone façade 1"]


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
    autres = [x for x in modele.pieces if x.groupe != nettoyage.GROUPE]
    assert any(x.designation == "Coffret technique" for x in autres)
    for piece in console:
        for autre in autres:
            assert not _chevauche(piece, autre), f"{piece.nom} × {autre.nom}"
    for i, piece in enumerate(console):
        for autre in modele.groupe(nettoyage.GROUPE):
            if autre is not piece and (autre not in console or console.index(autre) > i):
                assert not _chevauche(piece, autre), f"{piece.nom} × {autre.nom}"


def test_le_plateau_s_arrete_avant_les_bacs_et_porte_coffret_et_nourrice(jeu):
    _, modele = jeu
    (plateau,) = [x for x in modele.groupe(pignon.GROUPE)
                  if x.designation == "Plateau de console"]
    pl = plateau.forme.BoundBox
    for bac in _de(modele, "Bac à fientes"):
        assert pl.XMax < bac.forme.BoundBox.XMin, bac.nom
    (platine,) = _de(modele, "Platine de la nourrice")
    assert platine.forme.BoundBox.ZMin == pytest.approx(pl.ZMax)
    assert pl.XMin <= platine.forme.BoundBox.XMin and platine.forme.BoundBox.XMax <= pl.XMax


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
    lignes = [l for l in c.lignes if l.groupe == nettoyage.GROUPE]
    assert {l.designation for l in lignes} >= set(PAR_BANDE) | set(COMMUNS)
    assert [(l.designation, l.section) for l in lignes if l.montant is None] == []
    drains = [l for l in lignes if l.designation == "Drain d’épandage"]
    assert sum(l.besoin for l in drains) == pytest.approx(2 * p.longueur_drain)


# --- L’étape de montage ---------------------------------------------------------


def test_l_etape_nettoyage_sur_la_console_suit_la_console():
    noms = [e.nom for e in ETAPES]
    assert noms.index("Nettoyage sur la console") == noms.index("Console") + 1
    modele = construire(Parametres())
    for piece in modele.groupe(nettoyage.GROUPE):
        if piece.designation in nettoyage.LAVAGE:
            continue  # test_lavage.py
        attendue = ("Nettoyage sur la console" if piece.designation in nettoyage.SUR_LA_CONSOLE
                    else "Nettoyage du plénum")
        assert etape(piece).nom == attendue, piece.nom
