"""Les règles du Préau (ticket #4), vérifiées sur la géométrie du modèle pour
plusieurs jeux de paramètres."""

import csv
import io
import math

import FreeCAD
import Part
import pytest

from alektor import abri, preau
from alektor.export import csv_pieces
from alektor.modele import construire
from parametres import Parametres

JEUX = {
    "plancher 0,80 m": Parametres(hauteur_plancher=0.80),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}
TOL = 1e-6
V = FreeCAD.Vector


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    return p, construire(p), preau.Implantation(p)


def _de(modele, designation):
    return [piece for piece in modele.pieces if piece.designation == designation]


def _boite(pieces):
    boite = FreeCAD.BoundBox()
    for piece in pieces:
        boite.add(piece.forme.BoundBox)
    return boite


def _toit(modele):
    """Ce qui couvre le Préau : sablières, chevrons, entretoises et couverture."""
    return [
        piece for piece in modele.pieces
        if piece.groupe == preau.COUVERTURE
        or piece.designation in ("Sablière", "Chevron", "Entretoise de chevrons")
    ]


def _dessous(pieces, zone):
    """Le point le plus bas de ces pièces au-dessus de la zone (plan x–y)."""
    dessous = [
        commun.BoundBox.ZMin
        for piece in pieces
        if (commun := piece.forme.common(zone)).Volume > TOL
    ]
    assert dessous
    return min(dessous)


def test_hauteur_libre_d_au_moins_2_10_m_sous_le_point_bas_du_toit(jeu):
    _, modele, imp = jeu
    emprise = Part.makeBox(
        imp.X1 - imp.X0, imp.Y1 - imp.Y0, 20_000, V(imp.X0, imp.Y0, 0)
    )
    assert _dessous(_toit(modele), emprise) >= 2100 - TOL


def test_2_m_sous_le_toit_au_dessus_du_palier_de_la_porte_de_service(jeu):
    """Le propriétaire sort de l’Abri par la porte de service sur un palier de
    1 × 1 m au niveau du Sol : 2,00 m libres au-dessus, sous le toit du Préau."""
    _, modele, imp = jeu
    abri_imp = abri.Implantation(imp.p)
    palier = Part.makeBox(
        imp.L, 1000, 20_000, V(0, imp.Y1 - 1000, 0)
    )
    assert _dessous(_toit(modele), palier) - abri_imp.sol >= 2000 - TOL


def test_toit_du_preau_independant_de_celui_de_l_abri(jeu):
    _, modele, imp = jeu
    toit = _toit(modele)
    assert toit
    groupes_abri = set(abri.GROUPES) | {"Châssis"}
    for piece in toit:
        assert piece.groupe in preau.GROUPES, piece.nom
    abri_pieces = [x for x in modele.pieces if x.groupe in groupes_abri]
    for piece in modele.pieces:
        if piece.groupe not in preau.GROUPES or piece.designation == "Jupe anti-renard":
            continue
        forme = piece.forme
        boite = forme.BoundBox
        boite.enlarge(50)
        for autre in abri_pieces:
            if not boite.intersect(autre.forme.BoundBox):
                continue
            # Le grillage sous l’Abri est fixé au châssis ; rien d’autre ne le touche.
            if piece.groupe == preau.GRILLAGE_FILET and autre.groupe == "Châssis":
                continue
            assert forme.distToShape(autre.forme)[0] >= 10 - TOL, (
                f"{piece.nom} × {autre.nom}"
            )


def test_le_toit_du_preau_passe_sous_les_sorties_d_air_hautes_de_l_abri(jeu):
    _, modele, _ = jeu
    grilles = _de(modele, "Grille de ventilation haute")
    assert grilles
    bas_des_sorties = _boite(grilles).ZMin
    assert _boite(_toit(modele)).ZMax < bas_des_sorties


def test_toit_en_polycarbonate_opale_16_mm_pente_vers_les_parcs(jeu):
    p, modele, imp = jeu
    plaques = _de(modele, "Plaque de polycarbonate")
    assert plaques
    surface = 0.0
    for plaque in plaques:
        assert "opale" in plaque.materiau and "16 mm" in plaque.materiau, plaque.nom
        dessus = max(plaque.forme.Faces, key=lambda f: f.normalAt(0, 0).z)
        normale = dessus.normalAt(0, 0)
        # Pente vers l’avant (y décroissant), à l’opposé de l’Abri.
        assert math.degrees(math.acos(normale.z)) == pytest.approx(p.pente_toit_preau)
        assert normale.y < 0
        surface += dessus.Area
    # Toute la surface du Préau, débord compris.
    boite = _boite(plaques)
    debord = p.debord_toit * 1000
    assert boite.XMin == pytest.approx(imp.X0 - debord)
    assert boite.XMax == pytest.approx(imp.X1 + debord)
    assert boite.YMin <= imp.Y0 - debord + TOL
    assert boite.YMax <= imp.Y1 + TOL


def test_poteaux_bois_sur_pieux_vissés(jeu):
    _, modele, _ = jeu
    poteaux = _de(modele, "Poteau du préau")
    assert len(poteaux) >= 4
    pieux = _de(modele, "Pieu vissé")
    for poteau in poteaux:
        assert "classe 4" in poteau.materiau, poteau.nom
        b = poteau.forme.BoundBox
        assert any(
            pieu.forme.BoundBox.isInside(b.Center.x, b.Center.y, 0)
            and pieu.forme.BoundBox.ZMax == pytest.approx(b.ZMin)
            for pieu in pieux
        ), poteau.nom


def test_grillage_de_1_80_m_et_filet_jusqu_au_toit(jeu):
    _, modele, imp = jeu
    grillages = [
        g for g in _de(modele, "Grillage de clôture") if "sous l’abri" not in g.nom
    ]
    assert len(grillages) == 5  # avant, deux côtés, deux retours vers l’Abri
    for grillage in grillages:
        boite = grillage.forme.BoundBox
        assert (boite.ZMin, boite.ZMax) == pytest.approx((0, 1800)), grillage.nom
    filets = _de(modele, "Filet")
    assert len(filets) == len(grillages)
    couverture = Part.makeCompound(
        [x.forme for x in _de(modele, "Plaque de polycarbonate")]
    )
    for filet in filets:
        boite = filet.forme.BoundBox
        assert boite.ZMin == pytest.approx(1800), filet.nom
        assert filet.forme.distToShape(couverture)[0] < 0.5, filet.nom


def test_jupe_anti_renard_posee_a_plat_sans_affouillement(jeu):
    _, modele, imp = jeu
    (jupe,) = _de(modele, "Jupe anti-renard")
    boite = jupe.forme.BoundBox
    assert boite.ZMin == pytest.approx(0)
    assert boite.ZLength <= 5
    # Tout autour de l’enclos, 50 cm vers l’extérieur.
    enclos = imp.enclos()
    assert boite.XMin == pytest.approx(enclos.BoundBox.XMin - 500)
    assert boite.XMax == pytest.approx(enclos.BoundBox.XMax + 500)
    assert boite.YMin == pytest.approx(enclos.BoundBox.YMin - 500)
    assert boite.YMax == pytest.approx(enclos.BoundBox.YMax + 500)
    assert jupe.longueur_mm == round(enclos.Wires[0].Length)
    assert jupe.forme.common(enclos.extrude(V(0, 0, 10))).Volume < TOL


def test_le_grillage_enveloppe_le_dessous_de_l_abri(jeu):
    p, modele, imp = jeu
    dessous = [
        g for g in _de(modele, "Grillage de clôture") if "sous l’abri" in g.nom
    ]
    assert len(dessous) == 3  # gauche, arrière, droite
    chassis = modele.boite("Châssis")
    boite = _boite(dessous)
    assert boite.ZMin == pytest.approx(0)
    assert boite.ZMax == pytest.approx(p.hauteur_plancher * 1000)
    assert boite.XMin < chassis.XMin and boite.XMax > chassis.XMax
    assert boite.YMax > chassis.YMax
    # L’enclos contient le Préau et tout le dessous de l’Abri.
    enclos = imp.enclos()
    for x, y in (
        (chassis.XMin, chassis.YMin), (chassis.XMax, chassis.YMax),
        (imp.X0 + 1, imp.Y0 + 1), (imp.X1 - 1, imp.Y1 - 1),
    ):
        assert enclos.isInside(V(x, y, 0), 0.1, True), (x, y)


def test_surface_de_confinement_calculee(jeu):
    p, _, imp = jeu
    sous_abri = (p.abri_largeur + 0.134) * (p.abri_profondeur + 0.136)
    assert imp.surface_confinement == pytest.approx(
        p.preau_largeur * imp.D / 1000 + sous_abri, abs=0.01
    )


def test_environ_25_m2_de_confinement_par_defaut():
    assert preau.Implantation(Parametres()).surface_confinement == pytest.approx(
        25, abs=1
    )


def test_portillon_d_homme_en_facade_du_preau(jeu):
    _, modele, imp = jeu
    (portillon,) = _de(modele, "Portillon")
    boite = portillon.forme.BoundBox
    assert boite.YMin >= imp.Y0 - TOL and boite.YMax <= imp.Y0 + 50
    assert boite.XLength >= 850
    assert boite.ZMax == pytest.approx(1800)
    # Le grillage s’arrête devant lui : on passe.
    passage = Part.makeBox(800, 10, 1700, V(boite.Center.x - 400, imp.Y0 - 5, 50))
    for grillage in _de(modele, "Grillage de clôture"):
        assert grillage.forme.common(passage).Volume < TOL, grillage.nom


@pytest.mark.parametrize(("parc", "cote"), [("Parc A", "gauche"), ("Parc B", "droite")])
def test_ouverture_de_la_porte_vers_chaque_parc(jeu, parc, cote):
    _, modele, imp = jeu
    cadre = [x for x in _de(modele, "Montant du cadre de trappe") if parc in x.nom]
    assert cadre
    ouverture = imp.porte_de_parc(parc)
    x = imp.X0 if cote == "gauche" else imp.X1
    assert abs(_boite(cadre).Center.x - x) < 100
    # L’ouverture traverse le grillage, au ras du bas, à hauteur de poule.
    assert ouverture.BoundBox.ZMin <= 150
    assert ouverture.BoundBox.ZLength >= 450
    for piece in modele.pieces:
        if piece.groupe in preau.GROUPES or piece in cadre:
            assert piece.forme.common(ouverture).Volume < TOL, piece.nom


def test_pieces_du_preau_dans_la_liste_des_pieces(jeu):
    _, modele, _ = jeu
    lignes = list(csv.DictReader(io.StringIO(csv_pieces(modele)), delimiter=";"))
    groupes = {ligne["groupe"] for ligne in lignes}
    assert set(preau.GROUPES) <= groupes
    designations = {ligne["designation"] for ligne in lignes}
    for attendu in (
        "Poteau du préau", "Sablière", "Chevron", "Plaque de polycarbonate",
        "Grillage de clôture", "Filet", "Jupe anti-renard", "Portillon",
        "Montant du cadre de trappe", "Lisse de clôture", "Jambe de force",
    ):
        assert attendu in designations
    pieux = [l for l in lignes if l["designation"] == "Pieu vissé"]
    assert sum(int(l["quantite"]) for l in pieux) == len(modele.groupe("Pieux"))


def test_aucune_piece_du_preau_ne_chevauche_une_autre():
    modele = construire(Parametres())
    pieces = [(x, x.forme) for x in modele.pieces]
    for i, (a, fa) in enumerate(pieces):
        ba = fa.BoundBox
        for b, fb in pieces[i + 1:]:
            if a.groupe not in preau.GROUPES and b.groupe not in preau.GROUPES:
                continue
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


def test_les_pieces_coupees_en_biais_sont_debitees_a_leur_plus_longue_arete():
    modele = construire(Parametres())
    for designation in ("Jambe de force", "Écharpe de contreventement"):
        for piece in _de(modele, designation):
            plus_longue = max(arete.Length for arete in piece.forme.Edges)
            assert piece.longueur_mm == round(plus_longue), piece.nom
