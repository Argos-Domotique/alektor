"""Les règles de l’Abri (ticket #3), vérifiées sur la géométrie du modèle pour
plusieurs jeux de paramètres."""

import csv
import io
import math

import FreeCAD
import Part
import pytest

from alektor import abri
from alektor.export import csv_pieces
from alektor.modele import construire
from parametres import Parametres

JEUX = {
    "plancher 0,80 m": Parametres(hauteur_plancher=0.80),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
    "ventilation 0,15 m² / 10 poules": Parametres(ventilation_par_10_poules=0.15),
}
TOL = 1e-6


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    return p, construire(p), abri.Implantation(p)


def _de(modele, designation):
    return [piece for piece in modele.pieces if piece.designation == designation]


def _boite(pieces):
    boite = FreeCAD.BoundBox()
    for piece in pieces:
        boite.add(piece.forme.BoundBox)
    return boite


def _volume_commun(forme, zone):
    if not forme.BoundBox.intersect(zone.BoundBox):
        return 0.0
    return forme.common(zone).Volume


def _surface_en_facade(grille):
    """Surface d’une grille ou d’un grillage posé dans un mur de façade ou
    arrière (plan x–z)."""
    boite = grille.forme.BoundBox
    return boite.XLength * boite.ZLength


def test_le_sol_est_le_dessus_du_caillebotis(jeu):
    p, modele, imp = jeu
    caillebotis = _de(modele, "Panneau de caillebotis")
    assert caillebotis
    assert _boite(caillebotis).ZMax == pytest.approx(imp.sol)
    assert imp.sol > p.hauteur_plancher * 1000


def test_ossature_boulonnee_sur_le_chassis(jeu):
    p, modele, _ = jeu
    lisses = _de(modele, "Lisse basse")
    # Une par mur ; celle du Pignon technique s’interrompt sous les passages
    # du Tapis.
    assert {x.nom.split()[2] for x in lisses} == {"façade", "arrière", "gauche", "droite"}
    assert len([x for x in lisses if " gauche " in x.nom]) == p.bandes_tapis + 1
    chassis = modele.boite("Châssis")
    for lisse in lisses:
        boite = lisse.forme.BoundBox
        assert boite.ZMin == pytest.approx(p.hauteur_plancher * 1000), lisse.nom
        assert chassis.isInside(boite.XMin, boite.YMin, chassis.ZMax), lisse.nom
        assert chassis.isInside(boite.XMax, boite.YMax, chassis.ZMax), lisse.nom


def test_au_moins_2_m_sous_le_point_bas_du_toit(jeu):
    _, modele, imp = jeu
    interieur = Part.makeBox(
        imp.xi1 - imp.xi0, imp.yi1 - imp.yi0, 10_000,
        FreeCAD.Vector(imp.xi0, imp.yi0, imp.sol),
    )
    dessous = [
        commun.BoundBox.ZMin
        for piece in modele.groupe("Toit")
        if (commun := piece.forme.common(interieur)).Volume > TOL
    ]
    assert dessous
    assert min(dessous) - imp.sol >= 2000 - TOL
    # Le mur arrière (point bas) monte jusque-là, pas plus : pas de volume perdu.
    assert min(dessous) - imp.sol < 2100


def test_toit_monopente_vers_l_arriere_en_panneaux_sandwich(jeu):
    p, modele, _ = jeu
    panneaux = _de(modele, "Panneau sandwich")
    assert panneaux
    for panneau in panneaux:
        assert "PIR 40 mm" in panneau.section, panneau.nom
        assert "bac acier" in panneau.materiau.lower(), panneau.nom
        dessus = max(panneau.forme.Faces, key=lambda f: f.normalAt(0, 0).z)
        normale = dessus.normalAt(0, 0)
        # Une pente vers l’arrière (y croissant) a une normale qui penche vers +y.
        assert math.degrees(math.acos(normale.z)) == pytest.approx(p.pente_toit)
        assert normale.y > 0
        assert normale.x == pytest.approx(0, abs=TOL)


def test_debord_du_toit_de_30_cm_au_dela_du_bardage(jeu):
    p, modele, _ = jeu
    toit = _boite(_de(modele, "Panneau sandwich"))
    bardage = modele.boite("Bardage")
    debord = p.debord_toit * 1000
    epaisseur = 40 * math.sin(math.radians(p.pente_toit))
    assert toit.XMin == pytest.approx(bardage.XMin - debord)
    assert toit.XMax == pytest.approx(bardage.XMax + debord)
    assert toit.YMin == pytest.approx(bardage.YMin - debord)
    assert toit.YMax - epaisseur == pytest.approx(bardage.YMax + debord)


def test_murs_en_couches_de_l_interieur_vers_l_exterieur(jeu):
    """En façade : PVC lavable, XPS 30 mm contre lui entre les montants, lame
    d’air ventilée (tasseaux), bardage bois."""
    _, modele, _ = jeu

    def en_facade(designation):
        pieces = [x for x in _de(modele, designation) if " façade " in x.nom]
        assert pieces, designation
        return _boite(pieces)

    pvc = en_facade("Lame PVC alvéolaire")
    xps = en_facade("Isolant XPS 30 mm")
    montants = en_facade("Montant")
    tasseaux = en_facade("Tasseau")
    bardage = en_facade("Lame de bardage")
    assert (pvc.YMin, pvc.YMax) == pytest.approx((95, 105))
    assert (xps.YMin, xps.YMax) == pytest.approx((65, 95))
    assert (montants.YMin, montants.YMax) == pytest.approx((0, 95))
    assert (tasseaux.YMin, tasseaux.YMax) == pytest.approx((-27, 0))
    assert (bardage.YMin, bardage.YMax) == pytest.approx((-49, -27))
    assert len(_de(modele, "Profil d’angle PVC")) == 4


def test_fenetres_grillagees_en_facade_au_moins_un_dixieme_du_plancher(jeu):
    p, modele, _ = jeu
    grillages = _de(modele, "Grillage de fenêtre")
    assert grillages
    assert len(_de(modele, "Cadre de fenêtre")) == len(grillages)
    plancher = p.abri_largeur * p.abri_profondeur * 1e6
    assert sum(_surface_en_facade(g) for g in grillages) >= plancher / 10
    for grillage in grillages:
        assert grillage.forme.BoundBox.YMax <= 105 + TOL, grillage.nom
        assert "13 mm" in grillage.materiau, grillage.nom


def test_ventilation_basse_sous_le_plancher(jeu):
    p, modele, imp = jeu
    grilles = _de(modele, "Grille de ventilation basse")
    requis = p.nombre_poules / 10 * p.ventilation_par_10_poules * 1e6
    assert sum(_surface_en_facade(g) for g in grilles) == pytest.approx(requis, rel=0.05)
    dessous_caillebotis = _boite(_de(modele, "Panneau de caillebotis")).ZMin
    for grille in grilles:
        boite = grille.forme.BoundBox
        assert boite.ZMin >= p.hauteur_plancher * 1000 - TOL, grille.nom
        assert boite.ZMax <= dessous_caillebotis + TOL, grille.nom
        assert "13 mm" in grille.materiau, grille.nom


def test_ventilation_haute_avec_volet_reglable(jeu):
    p, modele, imp = jeu
    grilles = _de(modele, "Grille de ventilation haute")
    requis = p.nombre_poules / 10 * p.ventilation_par_10_poules * 1e6
    assert sum(_surface_en_facade(g) for g in grilles) == pytest.approx(requis, rel=0.05)
    assert len(_de(modele, "Volet de ventilation réglable")) == len(grilles)
    haut_des_fenetres = _boite(_de(modele, "Cadre de fenêtre")).ZMax
    for grille in grilles:
        boite = grille.forme.BoundBox
        # En façade, sous le point haut du toit, au-dessus des fenêtres.
        assert boite.YMax <= 105 + TOL, grille.nom
        assert boite.ZMin > haut_des_fenetres, grille.nom
        assert boite.ZMax == pytest.approx(imp.z_facade - 45), grille.nom
        assert "13 mm" in grille.materiau, grille.nom


def test_portes_des_poules_et_de_service_en_facade_cote_preau(jeu):
    _, modele, imp = jeu
    (service,) = _de(modele, "Porte de service")
    (poules,) = _de(modele, "Cadre de porte des poules")
    boite = service.forme.BoundBox
    assert (boite.XLength, boite.ZLength) == pytest.approx((800, 1900))
    assert boite.ZMin == pytest.approx(imp.sol)
    for porte in (service, poules):
        boite = porte.forme.BoundBox
        assert boite.YMax <= 105 + TOL, porte.nom  # dans le mur de façade
        assert boite.ZMin >= imp.sol - TOL, porte.nom
        # Elles ouvrent sur le Couloir.
        assert imp.xi0 <= boite.XMin and boite.XMax <= imp.xi1, porte.nom


def test_perchoirs_etages_sur_la_moitie_arriere(jeu):
    p, modele, imp = jeu
    perchoirs = sorted(_de(modele, "Perchoir"), key=lambda x: x.forme.BoundBox.ZMax)
    assert len(perchoirs) == 2
    bas, haut = (x.forme.BoundBox for x in perchoirs)
    assert bas.ZMax - imp.sol == pytest.approx(500)
    assert haut.ZMax - imp.sol == pytest.approx(800)
    assert haut.YMin > bas.YMax  # le plus haut contre le mur arrière
    for boite in (bas, haut):
        assert boite.YMin >= p.abri_profondeur * 1000 / 2
        assert boite.YMax <= imp.yi1
        assert boite.XMax == pytest.approx(imp.xi1)


def test_perchoirs_de_la_largeur_interieure_par_defaut():
    imp = abri.Implantation(Parametres())
    modele = construire(Parametres())
    for perchoir in _de(modele, "Perchoir"):
        assert perchoir.longueur_mm == round(imp.xi1 - imp.xi0)
        assert perchoir.longueur_mm >= 2750


def test_nids_roulants_sur_le_mur_lateral(jeu):
    p, modele, imp = jeu
    nids = _de(modele, "Nid roulant")
    assert len(nids) == p.nombre_nids
    perchoirs = [x.forme for x in _de(modele, "Perchoir")]
    for nid in nids:
        boite = nid.forme.BoundBox
        assert boite.XMin == pytest.approx(imp.xi0), nid.nom  # Pignon technique
        assert boite.ZMin >= imp.sol, nid.nom
        assert boite.YMin >= imp.yi0 + 800 - TOL, nid.nom
        for perchoir in perchoirs:
            assert _volume_commun(nid.forme, perchoir) < TOL, nid.nom


def test_couloir_de_80_cm_libre_le_long_de_la_facade(jeu):
    _, modele, imp = jeu
    couloir = Part.makeBox(
        imp.xi1 - imp.xi0, 800, 2000, FreeCAD.Vector(imp.xi0, imp.yi0, imp.sol)
    )
    for piece in modele.pieces:
        if piece.groupe == "Isolation et doublage":
            continue  # les profils d’angle tapissent les coins
        if piece.groupe == "Portes" or "porte des poules, côté Abri" in piece.nom:
            continue  # la porte des poules y dépasse : test_pose_portes
        assert _volume_commun(piece.forme, couloir) < TOL, piece.nom


def test_pieces_de_l_abri_dans_la_liste_des_pieces(jeu):
    _, modele, _ = jeu
    lignes = list(csv.DictReader(io.StringIO(csv_pieces(modele)), delimiter=";"))
    groupes = {ligne["groupe"] for ligne in lignes}
    assert set(abri.GROUPES) <= groupes
    for ligne in lignes:
        assert int(ligne["longueur_mm"]) > 0
        assert ligne["section"] and ligne["materiau"]
    designations = {ligne["designation"] for ligne in lignes}
    for attendu in (
        "Lisse basse", "Montant", "Lambourde", "Panneau de caillebotis",
        "Lame PVC alvéolaire", "Isolant XPS 30 mm", "Tasseau", "Lame de bardage",
        "Panne", "Panneau sandwich", "Cadre de fenêtre", "Porte de service",
        "Perchoir", "Nid roulant",
    ):
        assert attendu in designations


def test_aucune_piece_de_l_abri_ne_chevauche_une_autre():
    modele = construire(Parametres())
    pieces = [(x, x.forme) for x in modele.pieces]
    for i, (a, fa) in enumerate(pieces):
        ba = fa.BoundBox
        for b, fb in pieces[i + 1:]:
            if a.groupe not in abri.GROUPES and b.groupe not in abri.GROUPES:
                continue  # châssis et pieux : ticket #2
            if a.fixation or b.fixation:
                continue  # un boulon traverse ce qu’il fixe : test_quincaillerie
            bb = fb.BoundBox
            if (
                ba.XMax - 0.5 < bb.XMin or bb.XMax - 0.5 < ba.XMin
                or ba.YMax - 0.5 < bb.YMin or bb.YMax - 0.5 < ba.YMin
                or ba.ZMax - 0.5 < bb.ZMin or bb.ZMax - 0.5 < ba.ZMin
            ):
                continue
            assert fa.common(fb).Volume < 1.0, f"{a.nom} × {b.nom}"


def test_le_plancher_interieur_des_parametres_est_celui_du_modele():
    # La densité est plafonnée sur le plancher intérieur (ADR 0003) : le retrait
    # supposé par parametres.py doit rester celui des murs dessinés.
    from parametres import RETRAIT_INTERIEUR

    assert abri.INT == pytest.approx(RETRAIT_INTERIEUR * 1000)
