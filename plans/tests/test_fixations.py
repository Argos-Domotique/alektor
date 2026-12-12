"""Où va chaque vis, boulon et écrou du Tapis et des bacs de rétention (ticket
#50) : un emplacement chacun, calculé depuis le modèle, autant que la liste
chiffrée en compte, et aucun qui touche ce qu’il ne doit pas toucher."""

from collections import Counter

import FreeCAD
import Part
import pytest

from alektor import fixations, nettoyage
from alektor.chiffrage import chiffrer
from alektor.modele import construire
from alektor.prix import table_versionnee
from parametres import Parametres

V = FreeCAD.Vector
JEUX = {
    "par défaut": Parametres(),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules, plancher 1,80 m": Parametres(nombre_poules=40, hauteur_plancher=1.80),
}
LONGUEURS = {"VIS-INOX-5x60": (5, 60), "VIS-INOX-6x100": (6, 100), "VIS-INOX-4x30": (4, 30)}


@pytest.fixture(scope="module", params=JEUX.values(), ids=JEUX.keys())
def modele(request):
    return construire(request.param)


@pytest.fixture(scope="module")
def lots(modele):
    return fixations.tapis(modele)


def test_chaque_fixation_chiffree_a_son_emplacement(modele, lots):
    places = Counter(e.reference for lot in lots.values() for e in lot)
    chiffrees = Counter()
    for ligne in chiffrer(modele, table_versionnee()).lignes:
        if (ligne.groupe == nettoyage.GROUPE_TAPIS and ligne.categorie == "Quincaillerie"
                and ligne.mesure == "u"):
            chiffrees[ligne.reference] += round(ligne.quantite)
    assert places == chiffrees


def test_une_rangee_de_vis_se_trace_au_metre_ruban():
    assert nettoyage.rangee(3100, 50, 300) == tuple(50 + 300 * k for k in range(11))
    assert nettoyage.rangee(189, 50, 300) == (50, 139)
    for longueur in (1284, 2789, 3289, 3789):
        r = nettoyage.rangee(longueur, 100, 300)
        assert r[0] == 100 and r[-1] == longueur - 100
        assert all(30 <= b - a <= 330 for a, b in zip(r, r[1:]))


def _corps(e):
    """Le corps de la vis, de sous sa tête à sa pointe."""
    diametre, longueur = LONGUEURS[e.reference]
    return Part.makeCylinder(diametre / 2, longueur, V(*e.point), V(*e.sens))


def test_chaque_fixation_est_sur_la_piece_qu_elle_nomme(modele, lots):
    par_nom = {p.nom: p for p in modele.pieces}
    for lot in lots.values():
        for e in lot:
            boite = par_nom[e.sur].forme.BoundBox
            boite.enlarge(20)
            assert boite.isInside(V(*e.point)), (e.reference, e.sur, e.point)


def test_aucune_vis_ne_touche_l_acier_ni_une_autre_vis(modele, lots):
    """Une vis trop longue au point bas, où les tasseaux n’ont que 10 mm,
    buterait sur une traverse du châssis ; deux vis au même endroit fendraient
    le bois."""
    acier = [p.forme for p in modele.groupe("Châssis")]
    acier += [p.forme for p in modele.groupe(nettoyage.GROUPE_TAPIS)
              if p.designation.startswith("Rouleau")]
    vis = [(e, _corps(e)) for lot in lots.values() for e in lot
           if e.reference in LONGUEURS and "bande 2" not in e.sur]
    assert len(vis) > 80
    for e, corps in vis:
        for forme in acier:
            if corps.BoundBox.intersect(forme.BoundBox):
                assert corps.common(forme).Volume < 1e-3, (e.reference, e.sur, e.point)
    for i, (e, a) in enumerate(vis):
        for f, b in vis[i + 1:]:
            if a.BoundBox.intersect(b.BoundBox):
                assert a.distToShape(b)[0] > 1.5, (e, f)


def test_les_vis_ne_percent_ni_l_evacuation_ni_le_passage_des_tiges(modele, lots):
    obstacles = [p.forme for p in modele.groupe(nettoyage.GROUPE_TAPIS)
                 if p.designation == "Évacuation de bac"]
    obstacles += [p.forme.Solids[1] for p in modele.groupe(nettoyage.GROUPE_TAPIS)
                  if p.designation == "Tendeur à vis"]
    for lot in lots.values():
        for e in lot:
            if e.reference in LONGUEURS:
                for forme in obstacles:
                    if _corps(e).BoundBox.intersect(forme.BoundBox):
                        assert _corps(e).common(forme).Volume < 1e-3, (e.reference, e.sur)


def test_les_vis_du_fond_ne_ressortent_pas_sous_les_tasseaux(modele, lots):
    """Au plus 5 mm de pointe, au bout mince, là où c’est le vide de la console."""
    chassis = modele.parametres.hauteur_plancher * 1000
    for e in lots["fond"]:
        assert _corps(e).BoundBox.ZMin > chassis - 5, (e.reference, e.point)
