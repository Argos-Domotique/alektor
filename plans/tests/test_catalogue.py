import csv
import io
import struct
from collections import defaultdict

import pytest

from alektor import catalogue
from alektor.chiffrage import QUINCAILLERIE, chiffrer, csv_chiffrage, unite_accordee
from alektor.modele import construire
from alektor.prix import table_versionnee
from lecture_glb import lire
from parametres import Parametres


@pytest.fixture(scope="module")
def prix():
    return table_versionnee()


@pytest.fixture(scope="module")
def chiffrage(prix):
    return chiffrer(construire(Parametres()), prix)


@pytest.fixture(scope="module")
def octets(chiffrage):
    return catalogue.glb(chiffrage)


@pytest.fixture(scope="module")
def document(octets):
    return lire(octets)[0]


@pytest.fixture(scope="module")
def binaire(octets):
    return lire(octets)[1]


@pytest.fixture(scope="module")
def chiffree(chiffrage):
    """Les lignes de visserie de pieces-chiffrees.csv, par référence."""
    lignes = defaultdict(list)
    for ligne in csv.DictReader(io.StringIO(csv_chiffrage(chiffrage)), delimiter=";"):
        if ligne["categorie"] == QUINCAILLERIE and catalogue.est_visserie(ligne["reference"]):
            lignes[ligne["reference"]].append(ligne)
    return lignes


def _nombre(texte):
    return float(texte.replace(",", "."))


def _noeuds(document):
    scene = document["scenes"][document["scene"]]
    return [document["nodes"][i] for i in scene["nodes"]]


def _positions(document, binaire, noeud):
    primitive = document["meshes"][noeud["mesh"]]["primitives"][0]
    accesseur = document["accessors"][primitive["attributes"]["POSITION"]]
    vue = document["bufferViews"][accesseur["bufferView"]]
    n = accesseur["count"] * 3
    valeurs = struct.unpack_from(f"<{n}f", binaire, vue["byteOffset"])
    return [valeurs[i:i + 3] for i in range(0, n, 3)]


def test_la_visserie_est_reconnue_a_sa_reference():
    assert catalogue.est_visserie("VIS-6x120")
    assert catalogue.est_visserie("BOULON-M12x40")
    assert catalogue.est_visserie("TIRE-FOND-8x100")
    assert not catalogue.est_visserie("VISSEUSE-18V")
    assert not catalogue.est_visserie("SABOT-45x95")


def test_chaque_reference_de_visserie_chiffree_a_un_noeud(document, chiffree):
    assert chiffree, "la liste chiffrée par défaut compte de la visserie"
    noms = [n["name"] for n in _noeuds(document)]
    assert sorted(noms) == sorted(chiffree)
    assert len(noms) == len(set(noms))


def test_chaque_noeud_porte_les_donnees_de_la_liste_chiffree(document, chiffree, prix):
    for noeud in _noeuds(document):
        e = noeud["extras"]
        lignes = chiffree[noeud["name"]]
        assert e["reference"] == noeud["name"]
        assert e["article"] == lignes[0]["article"]
        assert e["quantite_totale"] == sum(int(l["quantite"]) for l in lignes)
        assert e["quantite_achat"] == sum(_nombre(l["quantite_achat"]) for l in lignes)
        assert e["conditionnement"] == prix[e["reference"]].conditionnement
        for l in lignes:
            assert unite_accordee(e["unite_achat"], _nombre(l["quantite_achat"])) == l["unite_achat"]
            assert e["prix_unitaire_eur"] == _nombre(l["prix_unitaire_eur"])
        assert e["montant_eur"] == pytest.approx(sum(_nombre(l["montant_eur"]) for l in lignes))
        assert e["sous_ensembles"] == list(dict.fromkeys(l["groupe"] for l in lignes))


def test_le_resume_du_catalogue_reprend_les_noeuds(chiffrage, document):
    lignes = list(csv.DictReader(io.StringIO(catalogue.csv_catalogue(chiffrage)), delimiter=";"))
    noeuds = _noeuds(document)
    assert [l["reference"] for l in lignes] == [n["name"] for n in noeuds]
    for ligne, noeud in zip(lignes, noeuds):
        e = noeud["extras"]
        assert ligne["article"] == e["article"]
        assert int(ligne["quantite_totale"]) == e["quantite_totale"]
        assert _nombre(ligne["conditionnement"]) == e["conditionnement"]
        assert _nombre(ligne["prix_unitaire_eur"]) == e["prix_unitaire_eur"]
        assert ligne["sous_ensembles"].split(", ") == e["sous_ensembles"]


def test_chaque_modele_est_detaille_et_a_ses_cotes(document, binaire):
    """Tête, empreinte, tige et filet figuré : bien plus qu’un cylindre, et la
    longueur et le diamètre de la référence (glTF : y le long de la tige)."""
    for noeud in _noeuds(document):
        cotes = catalogue.VISSERIE[noeud["name"]]
        points = _positions(document, binaire, noeud)
        assert len(points) / 3 > 500, noeud["name"]
        hauteur = (max(p[1] for p in points) - min(p[1] for p in points)) * 1000
        assert hauteur >= cotes.longueur_mm - 0.5, noeud["name"]
        rayons = sorted({round((p[0] ** 2 + p[2] ** 2) ** 0.5 * 1000, 1) for p in points})
        assert rayons[-1] > 0.75 * cotes.diametre_mm, noeud["name"]  # tête, écrou ou rondelle


def test_le_filet_est_figure(document, binaire):
    """Le long du filet, le rayon alterne entre le fond et la crête."""
    for noeud in _noeuds(document):
        cotes = catalogue.VISSERIE[noeud["name"]]
        points = _positions(document, binaire, noeud)
        rayons = {round((p[0] ** 2 + p[2] ** 2) ** 0.5 * 1000, 2) for p in points}
        crete = cotes.diametre_mm / 2
        assert any(abs(r - crete) < 0.1 for r in rayons), noeud["name"]
        assert any(crete * 0.6 < r < crete * 0.9 for r in rayons), noeud["name"]


def test_une_reference_de_visserie_sans_modele_est_refusee(chiffrage):
    from dataclasses import replace

    ligne = next(l for l in chiffrage.lignes if l.reference == "VIS-6x120")
    inconnue = replace(chiffrage, lignes=(*chiffrage.lignes, replace(ligne, reference="VIS-9x999")))
    with pytest.raises(catalogue.VisserieSansModele, match="VIS-9x999"):
        catalogue.glb(inconnue)


def test_catalogue_deterministe(chiffrage, octets, prix):
    autre = chiffrer(construire(Parametres()), prix)
    assert catalogue.glb(autre) == octets
    assert catalogue.csv_catalogue(autre) == catalogue.csv_catalogue(chiffrage)
