"""Le produit réel à acheter pour chaque pièce et chaque quincaillerie des
guides du nettoyage (ticket #49) : plans/produits.csv, tenue à la main comme la
table de prix, et ce que les guides en disent."""

import json
from pathlib import Path
from urllib.parse import urlparse

import pytest

from alektor import guides
from alektor.modele import construire
from alektor.prix import table_versionnee
from alektor.produits import (A_MESURER, ACHETE, DEBITE, DEVIS, NATURES, TableProduitsInvalide,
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


def test_chaque_produit_a_son_prix():
    assert set(produits_versionnes()) <= set(table_versionnee())


# --- Ce que disent les guides --------------------------------------------------------


@pytest.fixture(scope="module", params=guides.GUIDES, ids=lambda g: g.prefixe)
def donnees(request):
    return guides.donnees(construire(Parametres()), request.param)


def _quincaillerie(donnees):
    return [q for s in donnees["sous_etapes"] for q in s["quincaillerie"]]


def _verifier(fiche, quoi):
    assert fiche["nature"] in NATURES, quoi
    assert fiche["produit"], quoi
    assert fiche["prix"]["montant_eur"] > 0 and fiche["prix"]["unite"], quoi
    assert fiche["cotes"] or fiche["a_mesurer"], quoi
    assert all(a.endswith(A_MESURER) for a in fiche["a_mesurer"]), quoi
    if fiche["nature"] == DEVIS:
        assert len(fiche["fabrication"]) > 40, quoi
        assert "{" not in fiche["fabrication"], quoi
    else:
        assert fiche["vendeur"] and urlparse(fiche["url"]).scheme == "https", quoi


def test_chaque_piece_dit_le_produit_reel_a_acheter(donnees):
    for p in donnees["pieces"]:
        _verifier(p["fiche"], p["designation"])
        if p["fiche"]["nature"] == DEBITE:  # ses cotes de débit
            assert all(d["section"] and d["longueur_mm"] for d in p["dimensions"])


def test_chaque_quincaillerie_a_sa_reference_chiffree_ou_dit_avec_quoi_elle_s_achete(donnees):
    """Plus rien de « pas encore chiffré » : une référence de prix.csv et sa
    fiche, ou le nom de la pièce du guide avec laquelle elle est fournie."""
    prix = table_versionnee()
    designations = {p["designation"] for p in donnees["pieces"]}
    for q in _quincaillerie(donnees):
        assert bool(q["reference"]) != bool(q["fournie_avec"]), q["article"]
        if q["reference"]:
            assert q["reference"] in prix
            _verifier(q["fiche"], q["article"])
        else:
            assert q["fournie_avec"] in designations, q["article"]


def test_chaque_quincaillerie_chiffree_a_un_repere(donnees):
    """Son repère est une lettre : les pièces ont les chiffres."""
    reperes = {}
    for q in _quincaillerie(donnees):
        if q["reference"]:
            assert q["repere"].isalpha() and q["repere"].isupper(), q["article"]
            assert reperes.setdefault(q["repere"], q["reference"]) == q["reference"]
    assert len(set(reperes.values())) == len(reperes)
    assert [(l["repere"], l["reference"]) for l in donnees["quincaillerie"]] == sorted(reperes.items())


def test_rien_n_est_pas_encore_chiffre():
    for guide in guides.GUIDES:
        texte = json.dumps(guides.donnees(construire(Parametres()), guide), ensure_ascii=False)
        assert "pas encore dans la liste" not in texte, guide.titre
        assert "pas encore chiffr" not in texte, guide.titre
    features = Path(__file__).resolve().parents[2] / "docs" / "features"
    for page in features.glob("guide-*.mdx"):
        assert "liste chiffrée" not in page.read_text("utf-8"), page.name
