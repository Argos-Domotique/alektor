import pytest

from alektor.modele import construire
from parametres import Parametres

JEUX = {
    "plancher 0,80 m": Parametres(hauteur_plancher=0.80),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}
TOL = 1e-6


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    return p, construire(p)


def test_le_modele_se_construit(jeu):
    _, modele = jeu
    assert modele.pieces
    for piece in modele.pieces:
        assert piece.forme.isValid(), piece.nom
        assert piece.forme.Volume > 0, piece.nom


def test_noms_de_pieces_uniques(jeu):
    _, modele = jeu
    noms = [piece.nom for piece in modele.pieces]
    assert len(noms) == len(set(noms))


def test_chassis_et_pieux_modelises(jeu):
    _, modele = jeu
    assert modele.groupe("Châssis")
    assert modele.groupe("Pieux")


def test_aucune_piece_sous_le_sol_sauf_les_pieux(jeu):
    _, modele = jeu
    for piece in modele.pieces:
        if piece.groupe != "Pieux":
            assert piece.forme.BoundBox.ZMin >= -TOL, piece.nom


def test_les_pieux_sont_vissés_dans_le_sol(jeu):
    _, modele = jeu
    for pieu in modele.groupe("Pieux"):
        assert pieu.forme.BoundBox.ZMin < -1000


def test_le_chassis_porte_le_plancher_sur_toute_l_emprise(jeu):
    p, modele = jeu
    boite = modele.boite("Châssis")
    assert boite.ZMax == pytest.approx(p.hauteur_plancher * 1000)
    assert boite.XMin == pytest.approx(0)
    assert boite.YMin == pytest.approx(0)
    assert boite.XMax == pytest.approx(p.abri_largeur * 1000)
    assert boite.YMax == pytest.approx(p.abri_profondeur * 1000)


def test_un_pieu_sous_chaque_poteau(jeu):
    """Poteaux du châssis, du Préau et des paliers des accès."""
    _, modele = jeu
    poteaux = [
        x for x in modele.pieces if x.designation in ("Poteau", "Poteau du préau", "Poteau de palier")
    ]
    pieux = modele.groupe("Pieux")
    assert len(poteaux) == len(pieux)
    for poteau in poteaux:
        centre = poteau.forme.BoundBox.Center
        assert any(
            pieu.forme.BoundBox.isInside(centre.x, centre.y, 0) for pieu in pieux
        ), poteau.nom


def test_entraxe_des_pieux_du_chassis_au_plus_1_50_m(jeu):
    _, modele = jeu
    chassis = modele.boite("Châssis")
    pieux = [
        p.forme.BoundBox.Center for p in modele.groupe("Pieux")
        if chassis.isInside(p.forme.BoundBox.Center.x, p.forme.BoundBox.Center.y,
                            chassis.ZMin)
    ]
    xs = sorted({round(c.x) for c in pieux})
    ys = sorted({round(c.y) for c in pieux})
    for coords in (xs, ys):
        assert len(coords) >= 2
        assert max(b - a for a, b in zip(coords, coords[1:])) <= 1500


def test_chaque_piece_a_son_debit(jeu):
    _, modele = jeu
    for piece in modele.pieces:
        assert piece.designation and piece.materiau and piece.section, piece.nom
        assert piece.longueur_mm > 0, piece.nom
