"""La nourrice du Lavage (ticket #35) : sortie de la console, dans un coffret
étanche sur la face extérieure gauche du Préau, côté Pignon technique,
au-dessus de la PHE ; ses deux lignes longent l’angle extérieur de l’Abri ;
le réglage du réducteur est recalculé depuis cette place."""

from collections import Counter

import pytest

from alektor import abri, nettoyage, pignon, preau
from alektor.chiffrage import chiffrer
from alektor.etapes import ETAPES, etape
from alektor.modele import construire
from alektor.prix import table_versionnee
from parametres import Parametres

JEUX = {
    "plancher 0,80 m": Parametres(hauteur_plancher=0.80),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}
TOL = 1e-6
ZONES = ("zone façade", "zone arrière")
# Ce que le coffret contient, et combien.
ORGANES = {
    "Réducteur de pression": 1,
    "Manomètre": 1,
    "Nourrice": 1,
    "Vanne à bille motorisée": 2,
    "Robinet de purge": 1,
}


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    return p, construire(p)


def _de(modele, designation, zone=None):
    return [x for x in modele.groupe(nettoyage.GROUPE) if x.designation == designation
            and (zone is None or f" {zone} " in f" {x.nom} ")]


def _coffret(modele):
    (coffret,) = _de(modele, "Coffret de la nourrice")
    return coffret.forme.BoundBox


def _dans(b, c, tol=TOL) -> bool:
    return (c.XMin - tol <= b.XMin and b.XMax <= c.XMax + tol
            and c.YMin - tol <= b.YMin and b.YMax <= c.YMax + tol
            and c.ZMin - tol <= b.ZMin and b.ZMax <= c.ZMax + tol)


def test_la_nourrice_n_est_plus_sur_la_console(jeu):
    p, modele = jeu
    c = pignon.Console.depuis(p)
    assert not nettoyage.NOURRICE & nettoyage.SUR_LA_CONSOLE
    assert not _de(modele, "Platine de la nourrice")
    nourrice = [x for x in modele.groupe(nettoyage.GROUPE)
                if x.designation in nettoyage.NOURRICE - {"Arrivée de la nourrice"}]
    assert {x.designation for x in nourrice} == nettoyage.NOURRICE - {"Arrivée de la nourrice"}
    for piece in nourrice:
        b = piece.forme.BoundBox
        # Rien au-dessus de l’emprise de la console (bras et plateau).
        assert b.YMax < c.y0 or b.YMin > c.y1 or b.XMax < c.x0 or b.XMin > 0, piece.nom


def test_le_coffret_est_sur_la_face_gauche_exterieure_du_preau_au_dessus_de_la_phe(jeu):
    p, modele = jeu
    pimp = preau.Implantation(p)
    c = _coffret(modele)
    # Contre le grillage du côté gauche, dehors, près de l’angle arrière.
    assert c.XMax == pytest.approx(pimp.X0)
    assert pimp.Y0 < c.YMin and c.YMax <= pimp.Y1
    porte = pimp.porte_de_parc("Parc A").BoundBox
    assert c.YMin > porte.YMax, "le coffret laisse libre la porte du Parc A"
    assert c.ZMin >= p.phe * 1000 - TOL


def test_les_organes_de_la_nourrice_sont_dans_son_coffret_dans_l_ordre(jeu):
    _, modele = jeu
    c = _coffret(modele)
    comptes = Counter(x.designation for x in modele.groupe(nettoyage.GROUPE))
    for designation, n in ORGANES.items():
        assert comptes[designation] == n, designation
    centres = []
    for designation in ("Réducteur de pression", "Manomètre", "Vanne à bille motorisée",
                        "Robinet de purge"):
        pieces = sorted(_de(modele, designation), key=lambda x: x.forme.BoundBox.Center.y)
        centres += [x.forme.BoundBox.Center.y for x in pieces]
        for piece in pieces:
            assert _dans(piece.forme.BoundBox, c), piece.nom
    assert centres == sorted(centres)
    assert _dans(_de(modele, "Nourrice")[0].forme.BoundBox, c)


def test_l_arrivee_va_du_coffret_technique_au_coffret_de_la_nourrice(jeu):
    _, modele = jeu
    (technique,) = [x for x in modele.pieces if x.designation == "Coffret technique"]
    (arrivee,) = _de(modele, "Arrivée de la nourrice")
    (coffret,) = _de(modele, "Coffret de la nourrice")
    (reducteur,) = _de(modele, "Réducteur de pression")
    assert arrivee.forme.distToShape(technique.forme)[0] < 0.01
    assert arrivee.forme.distToShape(reducteur.forme)[0] < 0.01
    assert arrivee.forme.common(coffret.forme).Volume < 1.0  # il entre par un trou


def test_les_lignes_longent_l_angle_exterieur_de_l_abri(jeu):
    p, modele = jeu
    coin = -abri.EXT  # l’angle de la façade et du Pignon technique, en x et en y
    imp = abri.Implantation(p)
    for zone in ZONES:
        montees = [x.forme.BoundBox for x in _de(modele, "Ligne de lavage", zone)
                   if x.forme.BoundBox.ZLength > 1000]
        le_long = [b for b in montees if b.XMax < coin and coin - 150 < b.Center.x
                   and abs(b.Center.y - coin) < 100]
        assert len(le_long) == 1, zone
        # Elle monte d’au-dessus du coffret jusqu’au passage des gaines.
        (montee,) = le_long
        assert montee.ZMin > _coffret(modele).ZMax, zone
        assert montee.ZMax > imp.sol + abri.HAUTEUR_CIRCULATION, zone
    # Aucune ligne ne passe par la console : dehors, elles restent contre le
    # Préau, puis le long de l’angle et du Pignon technique.
    c = pignon.Console.depuis(p)
    for piece in _de(modele, "Ligne de lavage"):
        b = piece.forme.BoundBox
        if b.XMax < coin and b.ZMin < c.dessus + 1000:
            assert b.YMax < c.y0, piece.nom


def test_les_lignes_partent_du_coffret_de_la_nourrice(jeu):
    _, modele = jeu
    c = _coffret(modele)
    for zone in ZONES:
        (raccord,) = _de(modele, "Raccord de la vanne", zone)
        (vanne,) = _de(modele, "Vanne à bille motorisée", zone)
        assert raccord.forme.distToShape(vanne.forme)[0] < 0.01, zone
        r = raccord.forme.BoundBox
        assert c.XMin < r.Center.x < c.XMax and c.YMin < r.Center.y < c.YMax, zone
        assert r.ZMax > c.ZMax, zone  # il sort par le dessus


def _chevauche(a, b) -> bool:
    ba, bb = a.forme.BoundBox, b.forme.BoundBox
    if (ba.XMax - 0.5 < bb.XMin or bb.XMax - 0.5 < ba.XMin
            or ba.YMax - 0.5 < bb.YMin or bb.YMax - 0.5 < ba.YMin
            or ba.ZMax - 0.5 < bb.ZMin or bb.ZMax - 0.5 < ba.ZMin):
        return False
    return a.forme.common(b.forme).Volume >= 1.0


def test_la_nourrice_ne_chevauche_rien(jeu):
    _, modele = jeu
    nourrice = [x for x in modele.groupe(nettoyage.GROUPE)
                if x.designation in nettoyage.NOURRICE]
    for piece in nourrice:
        for autre in modele.pieces:
            if autre is not piece:
                assert not _chevauche(piece, autre), f"{piece.nom} × {autre.nom}"


# --- La pression ----------------------------------------------------------------


def test_le_reglage_du_reducteur_est_recalcule_depuis_la_nouvelle_place(jeu):
    p, modele = jeu
    h = nettoyage.hydraulique(p)
    (nourrice,) = _de(modele, "Nourrice")
    buses = _de(modele, "Buse 8 VAN", f"zone {h.mur}")
    denivele = buses[0].forme.BoundBox.ZMin - nourrice.forme.BoundBox.Center.z
    assert h.denivele == pytest.approx(denivele / 1000, abs=0.005)
    assert h.montee == pytest.approx(h.denivele * 0.0981, abs=0.001)
    assert 0 < h.tuyau < 0.15
    assert h.reglage == pytest.approx(nettoyage.PRESSION_BUSES + h.montee + h.tuyau, abs=0.05)
    assert h.reglage == pytest.approx(2.4, abs=0.05)


# --- Le prix et l’étape ---------------------------------------------------------


@pytest.mark.parametrize("nom", list(JEUX))
def test_le_coffret_et_la_nourrice_sont_chiffres(nom):
    c = chiffrer(construire(JEUX[nom]), table_versionnee())
    lignes = [l for l in c.lignes if l.groupe == nettoyage.GROUPE
              and l.designation in nettoyage.NOURRICE]
    assert {l.designation for l in lignes} == nettoyage.NOURRICE
    assert [(l.designation, l.section) for l in lignes if l.montant is None] == []


def test_le_coffret_et_la_nourrice_se_posent_a_l_etape_lavage_apres_le_preau():
    noms = [e.nom for e in ETAPES]
    assert noms.index("Lavage") > noms.index("Grillage et filet")
    assert noms.index("Lavage") > noms.index("Isolation et doublage")
    modele = construire(Parametres())
    for piece in modele.groupe(nettoyage.GROUPE):
        if piece.designation in nettoyage.NOURRICE:
            assert etape(piece).nom == "Lavage", piece.nom
