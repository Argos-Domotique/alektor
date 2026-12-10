"""La quincaillerie structurelle dessinée simplifiée : à sa place, comptée par le
chiffrage (une seule source)."""

from collections import Counter

import FreeCAD
import pytest

from alektor import quincaillerie
from alektor.chiffrage import DEBIT, QUINCAILLERIE, _fois, _n, _par, _somme, chiffrer
from alektor.etapes import etape
from alektor.export import csv_pieces
from alektor.modele import construire
from alektor.prix import table_versionnee
from parametres import Parametres

JEUX = {
    "défaut": Parametres(),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.8),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}

# Les règles de calcul d’avant le dessin : l’oracle des quantités.
AVANT = {
    ("Châssis", "BOULON-M12x140"): _fois(4, _n("Poutre", "Traverse")),
    ("Châssis", "BOULON-M12x40"): _fois(2, _n("Diagonale de contreventement")),
    ("Pieux", "BOULON-M12x40"): _fois(4, _n("Pieu vissé")),
    ("Ossature", "BOULON-M10x160"): _par(600, "Lisse basse", minimum=2, des_mm=300),
    ("Plancher", "SABOT-45x95"): _fois(2, _n("Lambourde")),
    ("Plancher", "BOULON-M10x160"): _par(600, "Lisse de rive", "Lisse d’appui", minimum=2),
    ("Toit", "EQUERRE-90"): _fois(4, _n("Panne")),
}
# Les vis comptées par connecteur dessiné.
AVANT_VIS = {
    ("Plancher", "VIS-CONNECTEUR-5x40"): _fois(24, _n("Lambourde")),
    ("Toit", "VIS-CONNECTEUR-5x40"): _somme(_fois(40, _n("Panne")),
                                            _fois(4, _n("Closoir de pignon"))),
}


@pytest.fixture(scope="module", params=list(JEUX), ids=list(JEUX))
def modele(request):
    return construire(JEUX[request.param])


@pytest.fixture(scope="module")
def prix():
    return table_versionnee()


def _placees(modele):
    return modele.groupe(quincaillerie.GROUPE)


def _besoin(chiffrage, groupe, reference):
    return sum(l.besoin for l in chiffrage.lignes
               if l.categorie == QUINCAILLERIE and l.groupe == groupe
               and l.reference == reference)


def test_chaque_reference_structurelle_est_dessinee(modele):
    placees = _placees(modele)
    assert placees
    assert {(q.fixation.sous_ensemble, q.fixation.reference) for q in placees} == set(AVANT)
    assert all(q.fixation.reference.startswith(("BOULON", "SABOT", "EQUERRE"))
               for q in placees)  # aucune vis dessinée


def test_quantite_chiffree_egale_les_objets_places(modele, prix):
    chiffrage = chiffrer(modele, prix)
    places = Counter((q.fixation.sous_ensemble, q.fixation.reference)
                     for q in _placees(modele))
    for (groupe, reference), avant in {**AVANT, **AVANT_VIS}.items():
        attendu = avant(modele.groupe(groupe))
        assert _besoin(chiffrage, groupe, reference) == attendu, (groupe, reference)
        if (groupe, reference) in AVANT:
            assert places[(groupe, reference)] == attendu, (groupe, reference)


def test_la_quincaillerie_n_est_pas_dans_le_debit(modele, prix):
    chiffrage = chiffrer(modele, prix)
    assert not [l for l in chiffrage.lignes
                if l.categorie == DEBIT and l.groupe == quincaillerie.GROUPE]
    assert quincaillerie.GROUPE not in csv_pieces(modele)


def test_aucune_quincaillerie_sous_le_terrain(modele):
    for q in _placees(modele):
        assert q.forme.BoundBox.ZMin >= 0, q.nom


def test_chaque_objet_reste_dans_la_piece_qu_il_fixe(modele):
    par_nom = {p.nom: p for p in modele.pieces}
    for q in _placees(modele):
        assert q.fixation.fixe, q.nom
        boite = FreeCAD.BoundBox()
        for nom in q.fixation.fixe:
            boite.add(par_nom[nom].forme.BoundBox)
        boite.enlarge(quincaillerie.SAILLIE_MAX)
        assert boite.isInside(q.forme.BoundBox), f"{q.nom} hors de {q.fixation.fixe}"


def test_posee_a_l_etape_de_ce_qu_elle_fixe(modele):
    for q in _placees(modele):
        assert q.fixation.sous_ensemble in etape(q).groupes, q.nom


def test_le_groupe_quincaillerie_est_masquable_seul(modele):
    assert quincaillerie.GROUPE in modele.groupes()
    assert all(q.groupe == quincaillerie.GROUPE for q in modele.pieces
               if q.fixation is not None)
