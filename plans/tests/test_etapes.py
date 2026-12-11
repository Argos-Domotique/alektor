import dataclasses
from collections import Counter

import pytest

from alektor import nettoyage, reservations
from alektor.etapes import ETAPES, etape, par_etape
from alektor.modele import construire
from parametres import Parametres


@pytest.fixture(scope="module")
def modele():
    return construire(Parametres())


# Le Nettoyage se pose en trois étapes : on les désigne à part.
_PARTIES = {
    "Nettoyage du plénum": lambda p: (p.groupe == nettoyage.GROUPE
                                      and p.designation not in nettoyage.SUR_LA_CONSOLE
                                      and p.designation not in nettoyage.LAVAGE
                                      and p.designation not in nettoyage.NOURRICE),
    "Lavage": lambda p: (p.groupe == nettoyage.GROUPE
                         and p.designation in nettoyage.LAVAGE | nettoyage.NOURRICE),
    "Nettoyage sur la console": lambda p: (p.groupe == nettoyage.GROUPE
                                           and p.designation in nettoyage.SUR_LA_CONSOLE),
}


def _numero(modele, groupe: str) -> int:
    pieces = (list(filter(_PARTIES[groupe], modele.pieces)) if groupe in _PARTIES
              else modele.groupe(groupe))
    assert pieces, groupe
    numeros = {etape(p).numero for p in pieces}
    assert len(numeros) == 1, groupe
    return numeros.pop()


def test_etapes_ordonnees_nommees_avec_une_phrase():
    assert [e.numero for e in ETAPES] == list(range(1, len(ETAPES) + 1))
    assert len({e.nom for e in ETAPES}) == len(ETAPES)
    for e in ETAPES:
        assert e.nom.strip()
        assert e.phrase.strip().endswith(".")


def test_chaque_piece_hors_reservations_appartient_a_exactement_une_etape(modele):
    for piece in modele.pieces:
        # La quincaillerie dessinée se pose avec le sous-ensemble qu’elle fixe.
        if piece.fixation:
            dans = [e for e in ETAPES if piece.fixation.sous_ensemble in e.groupes]
        else:
            dans = [e for e in ETAPES if e.pose(piece.groupe, piece.designation)]
        if piece.groupe == reservations.GROUPE:
            assert dans == [] and etape(piece) is None
        else:
            assert len(dans) == 1, piece.nom
            assert etape(piece) is dans[0]


def test_un_groupe_sans_etape_est_refuse(modele):
    orpheline = dataclasses.replace(modele.pieces[0], groupe="Groupe inconnu")
    with pytest.raises(KeyError):
        etape(orpheline)


def test_les_pieux_sont_la_premiere_etape(modele):
    assert _numero(modele, "Pieux") == 1
    premiere = [p for p in modele.pieces if etape(p) and etape(p).numero == 1]
    assert {p.groupe for p in premiere} == {"Pieux", "Quincaillerie"}
    assert {p.fixation.sous_ensemble for p in premiere if p.fixation} == {"Pieux"}


@pytest.mark.parametrize("porteur, porte", [
    ("Pieux", "Châssis"),
    ("Châssis", "Console du pignon technique"),
    ("Châssis", "Lisses d’appui"),
    ("Console du pignon technique", "Nettoyage sur la console"),
    ("Lisses d’appui", "Nettoyage du plénum"),
    ("Nettoyage du plénum", "Plancher"),
    ("Châssis", "Ossature"),
    ("Ossature", "Isolation et doublage"),
    ("Isolation et doublage", "Lavage"),
    ("Nettoyage sur la console", "Lavage"),
    ("Grillage et filet", "Lavage"),
    ("Ossature", "Bardage"),
    ("Ossature", "Toit"),
    ("Ossature", "Ouvertures"),
    ("Plancher", "Aménagement"),
    ("Pieux", "Charpente du préau"),
    ("Charpente du préau", "Couverture du préau"),
    ("Charpente du préau", "Clôture du préau"),
    ("Clôture du préau", "Grillage et filet"),
    ("Pieux", "Accès"),
])
def test_aucune_piece_posee_avant_ce_qui_la_porte(modele, porteur, porte):
    assert _numero(modele, porteur) < _numero(modele, porte)


def test_par_etape_liste_les_pieces_identiques_avec_leur_quantite(modele):
    etapes = par_etape(modele)
    assert [e["numero"] for e in etapes] == [e.numero for e in ETAPES]
    for donnees, e in zip(etapes, ETAPES):
        assert donnees["nom"] == e.nom and donnees["phrase"] == e.phrase
        attendu = Counter((p.designation, p.section, p.longueur_mm)
                          for p in modele.pieces if etape(p) is e)
        lu = {(l["designation"], l["section"], l["longueur_mm"]): l["quantite"]
              for l in donnees["pieces"]}
        assert lu == dict(attendu)
        assert len(donnees["pieces"]) == len(attendu)
    total = sum(l["quantite"] for e in etapes for l in e["pieces"])
    assert total == len([p for p in modele.pieces if p.groupe != reservations.GROUPE])
