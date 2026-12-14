"""Le produit réel à acheter pour chaque pièce et chaque quincaillerie des
guides du nettoyage (ticket #49) et de la pose des portes (ticket #60) : plans/produits.csv, tenue à la main comme la
table de prix, et ce que les guides en disent."""

import csv
import io
import json
from urllib.parse import urlparse

import pytest

from alektor import guides, portes
from alektor.chiffrage import chiffrer
from alektor.modele import construire
from alektor.prix import table_versionnee
from alektor.produits import (ACHETE, DEBITE, DEVIS, NATURES, TableProduitsInvalide,
                              lire_produits, produits_versionnes)
from parametres import Parametres

ENTETE = "reference;nature;produit;vendeur;url;cotes;a_mesurer;fabrication\n"
LIGNE = "A;acheté;Vis X 5×60;Vendeur;https://exemple.fr/vis-x;Ø 5 mm | tête Ø 10 mm;;\n"


# --- La table ---------------------------------------------------------------------


def test_lit_un_produit():
    produit = lire_produits(ENTETE + LIGNE)["A"]
    assert produit.nature == ACHETE
    assert produit.produit == "Vis X 5×60"
    assert produit.vendeur == "Vendeur"
    assert produit.url == "https://exemple.fr/vis-x"
    assert produit.cotes == ("Ø 5 mm", "tête Ø 10 mm")
    assert produit.a_mesurer == ()


@pytest.mark.parametrize("ligne, message", [
    ("A;offert;P;V;https://e.fr/p;c;;", "nature"),
    ("A;acheté;;V;https://e.fr/p;c;;", "produit"),
    ("A;acheté;P;V;;c;;", "lien"),
    ("A;acheté;P;V;http://e.fr/p;c;;", "lien"),
    ("A;acheté;P;V;https://e.fr/notice.pdf;c;;", "PDF"),
    ("A;acheté;P;V;https://e.fr/recherche?q=vis;c;;", "recherche"),
    ("A;acheté;P;V;https://e.fr/search/vis;c;;", "recherche"),
    ("A;acheté;P;V;https://e.fr/;c;;", "accueil"),
    ("A;acheté;P;V;https://e.fr/p;;;", "cotes"),
    ("A;sur devis;P;;;c;;", "fabrication"),
])
def test_refuse_une_ligne_invalide_en_disant_pourquoi(ligne, message):
    with pytest.raises(TableProduitsInvalide, match=message):
        lire_produits(ENTETE + ligne + "\n")


def test_refuse_une_reference_en_double():
    with pytest.raises(TableProduitsInvalide, match="double"):
        lire_produits(ENTETE + LIGNE + LIGNE)


def test_chaque_produit_a_son_lien():
    """Même une pièce sur devis : la page d’un façonnier qui la fabrique."""
    sans = [r for r, p in produits_versionnes().items() if not p.url]
    assert not sans


def test_chaque_produit_a_son_prix():
    assert set(produits_versionnes()) <= set(table_versionnee())


# --- Ce que disent les guides --------------------------------------------------------


@pytest.fixture(scope="module")
def modele():
    return construire(Parametres())


@pytest.fixture(scope="module", params=guides.GUIDES, ids=lambda g: g.prefixe)
def guide(request):
    return request.param


@pytest.fixture(scope="module")
def donnees(modele, guide):
    return guides.donnees(modele, guide)


@pytest.fixture(scope="module")
def liste(modele, guide):
    """La liste d’achat du bloc : ses pièces et sa quincaillerie."""
    texte = guides.liste_achat(modele, guide, chiffrer(modele, table_versionnee()))
    return [l for l in csv.DictReader(io.StringIO(texte), delimiter=";")
            if l["categorie"] in (guides.PIECES, guides.QUINCAILLERIE)]


def _sous_etapes(donnees):
    return [s for e in donnees["etapes"] for s in e["sous_etapes"]]


def test_chaque_ligne_de_la_liste_dit_le_produit_reel_a_acheter(liste):
    produits = produits_versionnes()
    for l in liste:
        quoi = l["designation"]
        if l["reference"] in portes.articles():  # entière, par sa propre liste d’achat
            assert (l["lien"], l["signalement"]) == (portes.LISTE_ACHAT, ""), quoi
            assert "passage de" in l["cotes"] and float(l["prix_unitaire_eur"].replace(",", ".")) > 0, quoi
            continue
        produit = produits[l["reference"]]
        assert produit.nature in NATURES, quoi
        assert l["article"] and float(l["prix_unitaire_eur"].replace(",", ".")) > 0, quoi
        assert l["cotes"] or l["a_mesurer"], quoi
        if produit.nature == DEVIS:
            assert len(l["fabrication"]) > 40, quoi
        else:
            assert l["type_fournisseur"] and urlparse(l["lien"]).scheme == "https", quoi
        if produit.nature == DEBITE:  # ses cotes de débit
            assert l["longueur_mm"] or l["categorie"] == guides.QUINCAILLERIE, quoi


def test_chaque_piece_et_chaque_quincaillerie_est_dans_la_liste_ou_dit_avec_quoi_elle_s_achete(modele, guide, donnees, liste):
    references = {l["reference"] for l in liste}
    designations = {p.kit or p.designation for p in modele.groupe(guide.bloc)}
    for s in _sous_etapes(donnees):
        for p in s["pieces"]:
            assert p["references"][0] in references, p["designation"]
        for q in s["quincaillerie"]:
            assert bool(q["reference"]) != bool(q["fournie_avec"]), q["article"]
            assert q["reference"] in references or q["fournie_avec"] in designations, q["article"]


def test_rien_n_est_pas_encore_chiffre():
    for guide in guides.GUIDES:
        texte = json.dumps(guides.donnees(construire(Parametres()), guide), ensure_ascii=False)
        assert "pas encore dans la liste" not in texte, guide.titre
        assert "pas encore chiffr" not in texte, guide.titre
