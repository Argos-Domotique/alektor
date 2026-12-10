import csv
import io
import struct
from collections import Counter

import pytest

from alektor.export import csv_pieces, glb
from alektor.modele import construire
from lecture_glb import lire
from parametres import Parametres


@pytest.fixture(scope="module")
def modele():
    return construire(Parametres())


@pytest.fixture(scope="module")
def lu(modele):
    return lire(glb(modele))


@pytest.fixture(scope="module")
def document(lu):
    return lu[0]


@pytest.fixture(scope="module")
def binaire(lu):
    return lu[1]


def _positions(document, donnees, accessor_index):
    accessor = document["accessors"][accessor_index]
    vue = document["bufferViews"][accessor["bufferView"]]
    debut = vue.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    n = accessor["count"] * 3
    return struct.unpack_from(f"<{n}f", donnees, debut)


def test_gltf_2_0_avec_un_noeud_par_groupe_et_par_piece(modele, document):
    assert document["asset"]["version"] == "2.0"
    scene = document["scenes"][document["scene"]]
    racines = [document["nodes"][i] for i in scene["nodes"]]
    assert [n["name"] for n in racines] == modele.groupes()
    for racine in racines:
        enfants = [document["nodes"][i]["name"] for i in racine["children"]]
        assert enfants == [p.nom for p in modele.groupe(racine["name"])]


def test_glb_buffer_unique_dans_le_chunk_binaire(document, binaire):
    """Un .glb : le buffer n’a pas d’URI, il est le chunk BIN (complété à un
    multiple de 4 octets)."""
    assert len(document["buffers"]) == 1
    buffer = document["buffers"][0]
    assert "uri" not in buffer
    assert buffer["byteLength"] <= len(binaire) < buffer["byteLength"] + 4
    for vue in document["bufferViews"]:
        assert vue.get("byteOffset", 0) + vue["byteLength"] <= buffer["byteLength"]


def test_gltf_en_metres_y_vers_le_haut(modele, document, binaire):
    """Le glTF a y vers le haut : le sommet est le haut du toit de l’Abri, la
    pointe des pieux sous zéro."""
    y_max, y_min = -1e9, 1e9
    for noeud in document["nodes"]:
        if "mesh" not in noeud:
            continue
        ty = noeud["translation"][1]
        for primitive in document["meshes"][noeud["mesh"]]["primitives"]:
            accessor = document["accessors"][primitive["attributes"]["POSITION"]]
            y_max = max(y_max, accessor["max"][1] + ty)
            y_min = min(y_min, accessor["min"][1] + ty)
            ys = _positions(document, binaire, primitive["attributes"]["POSITION"])[1::3]
            assert min(ys) == pytest.approx(accessor["min"][1], abs=1e-4)
            assert max(ys) == pytest.approx(accessor["max"][1], abs=1e-4)
    assert y_max == pytest.approx(modele.boite("Toit").ZMax / 1000, abs=1e-3)
    assert y_min == pytest.approx(-1.5, abs=1e-3)


def test_les_pieces_identiques_partagent_un_maillage(modele, document):
    pieux = [n for n in document["nodes"] if n["name"].startswith("Pieu ")]
    assert len(pieux) == len(modele.groupe("Pieux"))
    assert len({n["mesh"] for n in pieux}) == 1
    assert len({tuple(n["translation"]) for n in pieux}) == len(pieux)


def test_glb_identique_octet_par_octet_d_une_generation_a_l_autre(modele):
    assert glb(modele) == glb(construire(Parametres()))


def test_chaque_piece_porte_ses_donnees_dans_ses_extras(modele, document):
    """Ouvert dans un logiciel 3D, chaque pièce dit ce qu’elle est et combien
    il y en a d’identiques (même désignation, section et longueur)."""
    identiques = Counter((p.designation, p.section, p.longueur_mm) for p in modele.pieces)
    par_nom = {n["name"]: n for n in document["nodes"] if "mesh" in n}
    assert len(par_nom) == len(modele.pieces)
    for piece in modele.pieces:
        assert par_nom[piece.nom]["extras"] == {
            "nom": piece.nom,
            "designation": piece.designation,
            "section": piece.section,
            "materiau": piece.materiau,
            "longueur_mm": piece.longueur_mm,
            "identiques": identiques[(piece.designation, piece.section, piece.longueur_mm)],
        }
    pieu = next(n for n in document["nodes"] if n["name"].startswith("Pieu "))
    assert pieu["extras"]["identiques"] == 19
    assert pieu["extras"]["longueur_mm"] == 1600


def test_csv_liste_des_pieces(modele):
    lignes = list(csv.DictReader(io.StringIO(csv_pieces(modele)), delimiter=";"))
    assert list(lignes[0]) == [
        "groupe", "designation", "section", "materiau", "longueur_mm", "quantite",
    ]
    achetees = [p for p in modele.pieces if p.groupe != "Réservations"]
    assert sum(int(l["quantite"]) for l in lignes) == len(achetees)
    pieux = [l for l in lignes if l["designation"] == "Pieu vissé"]
    assert pieux == [{
        "groupe": "Pieux",
        "designation": "Pieu vissé",
        "section": "Tube Ø76,1×3,6, hélice Ø250, platine 200×200×10",
        "materiau": "Acier S235 galvanisé à chaud",
        "longueur_mm": "1600",
        "quantite": "19",  # 9 sous le châssis, 6 sous le Préau, 4 sous le palier de service
    }]
    poutres = [l for l in lignes if l["designation"] == "Poutre"]
    assert poutres[0]["longueur_mm"] == "3000"
    assert poutres[0]["quantite"] == "3"


def test_couverture_du_preau_et_grillage_translucides(document):
    """On voit à travers le polycarbonate opale et le grillage ; le reste est
    opaque."""
    materiaux = {m["name"]: m for m in document["materials"]}
    for nom in ("Couverture du préau", "Grillage et filet"):
        assert materiaux[nom]["alphaMode"] == "BLEND"
        assert materiaux[nom]["doubleSided"] is True
        assert materiaux[nom]["pbrMetallicRoughness"]["baseColorFactor"][3] < 1
    for nom in ("Châssis", "Charpente du préau", "Clôture du préau"):
        assert "alphaMode" not in materiaux[nom]
        assert materiaux[nom]["pbrMetallicRoughness"]["baseColorFactor"][3] == 1
