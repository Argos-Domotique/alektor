import csv
import io
import struct
from collections import defaultdict

import pytest

from alektor import catalogue
from alektor import quincaillerie
from alektor.chiffrage import (NETTOYAGE, PORTES, QUINCAILLERIE, REGLES_QUINCAILLERIE, chiffrer, csv_chiffrage,
                               unite_accordee)
from alektor.modele import construire
from alektor.prix import table_versionnee
from lecture_glb import lire
from parametres import Parametres


@pytest.fixture(scope="module")
def prix():
    return table_versionnee()


@pytest.fixture(scope="module")
def modele():
    return construire(Parametres())


@pytest.fixture(scope="module")
def chiffrage(modele, prix):
    return chiffrer(modele, prix)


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
    """Les lignes de quincaillerie de pieces-chiffrees.csv, par référence :
    celles de la rubrique Quincaillerie et, dans les rubriques Nettoyage et
    Portes, celles qui n’ont pas de longueur de découpe (le débit en a toujours une)."""
    lignes = defaultdict(list)
    for ligne in csv.DictReader(io.StringIO(csv_chiffrage(chiffrage)), delimiter=";"):
        if ligne["categorie"] == QUINCAILLERIE or (
                ligne["categorie"] in (NETTOYAGE, PORTES) and not ligne["longueur_mm"]):
            lignes[ligne["reference"]].append(ligne)
    return lignes


def _nombre(texte):
    return float(texte.replace(",", "."))


def _noeuds(document):
    scene = document["scenes"][document["scene"]]
    return [document["nodes"][i] for i in scene["nodes"]]


def _visserie(document):
    return [n for n in _noeuds(document) if catalogue.est_visserie(n["name"])]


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


def test_chaque_reference_de_quincaillerie_chiffree_a_un_noeud(document, chiffree):
    assert any(catalogue.est_visserie(r) for r in chiffree)
    assert any(not catalogue.est_visserie(r) for r in chiffree)
    noms = [n["name"] for n in _noeuds(document)]
    assert sorted(noms) == sorted(chiffree)
    assert len(noms) == len(set(noms))


def test_toute_reference_de_quincaillerie_possible_a_ses_cotes():
    """Pas seulement celles des paramètres par défaut : toute référence qu’une
    règle de chiffrage ou une Sorte dessinée peut compter."""
    possibles = {r.reference for r in REGLES_QUINCAILLERIE}
    possibles |= {s.reference for s in vars(quincaillerie).values()
                  if isinstance(s, quincaillerie.Sorte) and s.reference}
    for reference in sorted(possibles):
        catalogue.cotes(reference)


def test_les_visseries_passent_avant_le_reste(document):
    noms = [n["name"] for n in _noeuds(document)]
    rang = [catalogue.est_visserie(n) for n in noms]
    assert rang == sorted(rang, reverse=True)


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
    for noeud in _visserie(document):
        cotes = catalogue.VISSERIE[noeud["name"]]
        points = _positions(document, binaire, noeud)
        assert len(points) / 3 > 500, noeud["name"]
        hauteur = (max(p[1] for p in points) - min(p[1] for p in points)) * 1000
        assert hauteur >= cotes.longueur_mm - 0.5, noeud["name"]
        rayons = sorted({round((p[0] ** 2 + p[2] ** 2) ** 0.5 * 1000, 1) for p in points})
        assert rayons[-1] > 0.75 * cotes.diametre_mm, noeud["name"]  # tête, écrou ou rondelle


def test_le_filet_est_figure(document, binaire):
    """Le long du filet, le rayon alterne entre le fond et la crête."""
    for noeud in _visserie(document):
        cotes = catalogue.VISSERIE[noeud["name"]]
        points = _positions(document, binaire, noeud)
        rayons = {round((p[0] ** 2 + p[2] ** 2) ** 0.5 * 1000, 2) for p in points}
        crete = cotes.diametre_mm / 2
        assert any(abs(r - crete) < 0.1 for r in rayons), noeud["name"]
        assert any(crete * 0.6 < r < crete * 0.9 for r in rayons), noeud["name"]


def test_chaque_autre_modele_est_detaille_et_a_ses_cotes(document, binaire):
    """Une plaque pliée, un contenant : plus qu’une boîte, et l’encombrement
    annoncé par ses cotes (glTF : y vers le haut, z = −y de FreeCAD)."""
    for noeud in _noeuds(document):
        if catalogue.est_visserie(noeud["name"]):
            continue
        cotes = catalogue.cotes(noeud["name"])
        points = _positions(document, binaire, noeud)
        assert len(points) / 3 > 60, noeud["name"]
        etendue = [(max(p[i] for p in points) - min(p[i] for p in points)) * 1000
                   for i in range(3)]
        x, y, z = cotes.encombrement_mm
        assert etendue == pytest.approx([x, z, y], abs=0.5), noeud["name"]
        assert noeud["extras"]["description"] == cotes.description


def _trous(forme, diametre):
    """Les trous de `diametre` d’une forme : un par axe et par tôle percée
    (deux joues percées pour un même boulon font deux trous), même si OCC
    coupe un trou en deux faces cylindriques."""
    trous = set()
    for face in forme.Faces:
        s = face.Surface
        if type(s).__name__ != "Cylinder" or abs(s.Radius - diametre / 2) > 1e-6:
            continue
        a, c = s.Axis, s.Center
        a = a if (round(a.x, 6), round(a.y, 6), round(a.z, 6)) > (0, 0, 0) else -a
        p = c - a * c.dot(a)
        trous.add((round(a.x, 3), round(a.y, 3), round(a.z, 3),
                   round(p.x, 2), round(p.y, 2), round(p.z, 2),
                   round(face.BoundBox.Center.dot(a), 1)))
    return trous


@pytest.mark.parametrize("reference, attendus", [
    ("SABOT-45x95", {5: 12}),
    ("SABOT-45x145", {5: 12}),
    ("ETRIER-63x175", {5: 12}),
    ("EQUERRE-90", {5: 10, 11: 2}),
    ("PIED-POTEAU-U120", {13: 4, 11: 4}),
    ("PIED-POTEAU-U90", {11: 8}),
])
def test_les_connecteurs_montent_leurs_trous_de_fixation(reference, attendus):
    """Les trous déclarés par les cotes sont percés dans la tôle : un
    cylindre par trou, au diamètre annoncé ; 12 vis par sabot et par étrier
    comme dans la liste chiffrée."""
    cotes = catalogue.cotes(reference)
    assert dict(cotes.trous) == attendus
    forme = catalogue.forme(cotes)
    for diametre, nombre in attendus.items():
        assert len(_trous(forme, diametre)) == nombre, (reference, diametre)


def test_une_reference_de_quincaillerie_sans_modele_est_refusee(chiffrage):
    from dataclasses import replace

    for reference in ("VIS-9x999", "CHEVILLE-INCONNUE"):
        ligne = next(l for l in chiffrage.lignes if l.reference == "VIS-6x120")
        inconnue = replace(chiffrage, lignes=(*chiffrage.lignes, replace(ligne, reference=reference)))
        with pytest.raises(catalogue.QuincaillerieSansModele, match=reference):
            catalogue.glb(inconnue)


def test_catalogue_deterministe(chiffrage, octets, prix):
    autre = chiffrer(construire(Parametres()), prix)
    assert catalogue.glb(autre) == octets
    assert catalogue.csv_catalogue(autre) == catalogue.csv_catalogue(chiffrage)


def test_chaque_quincaillerie_dessinee_mene_a_sa_fiche(modele, document):
    """Le panneau d’une quincaillerie de la vue d’ensemble mène à la fiche de sa
    référence : chaque référence portée par un objet dessiné a son nœud dans le
    catalogue. Une ferrure vendue avec sa pièce n’a pas de référence, et pas de
    lien."""
    from alektor import export

    vue = lire(export.glb(modele))[0]
    dessinees = {n["extras"]["reference"] for n in vue["nodes"]
                 if n.get("extras", {}).get("reference")}
    assert dessinees
    assert dessinees <= {n["name"] for n in _noeuds(document)}
