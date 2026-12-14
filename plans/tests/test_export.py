import csv
import dataclasses
import io
import struct
import zlib
from collections import Counter

import pytest

from alektor.etapes import etape, par_etape
from pathlib import Path

from alektor import nettoyage, portes, reservations
from alektor.export import PREFIXE_RESERVATION, csv_pieces, glb, quincaillerie_lavage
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
        # Un groupe en éléments (le Lavage, ticket #41) : ses pièces sous un
        # nœud par élément, dans l’ordre des éléments.
        pieces = [document["nodes"][j]["name"] for i in racine["children"]
                  for j in (document["nodes"][i].get("children") or [i])]
        attendu = [p.nom for p in modele.groupe(racine["name"])]
        if racine["name"] == nettoyage.GROUPE_LAVAGE:
            # Sa quincaillerie y est dessinée en plus.
            assert sorted(pieces) == sorted(attendu + [p.nom for _, p in quincaillerie_lavage(modele)])
        else:
            assert pieces == attendu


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
    dessinees = [*modele.pieces, *(p for _, p in quincaillerie_lavage(modele))]
    identiques = Counter((p.designation, p.section, p.longueur_mm) for p in dessinees)
    par_nom = {n["name"]: n for n in document["nodes"] if "mesh" in n}
    assert len(par_nom) == len(dessinees)
    for piece in dessinees:
        attendu = {
            "nom": piece.nom,
            "designation": piece.designation,
            "section": piece.section,
            "materiau": piece.materiau,
            "longueur_mm": piece.longueur_mm,
            "identiques": identiques[(piece.designation, piece.section, piece.longueur_mm)],
        }
        if etape(piece) is not None:
            attendu["etape"] = etape(piece).numero
        if piece.fixation is not None:
            # La quincaillerie dit sa référence d’achat et ce qu’elle fixe.
            attendu["reference"] = piece.fixation.reference
            attendu["sous_ensemble"] = piece.fixation.sous_ensemble
            attendu["fixe"] = list(piece.fixation.fixe)
        if piece.kit:
            attendu["lien"] = portes.PAGE_THYRA
            attendu["kit"] = piece.kit  # la porte entière, que les cartes du guide montrent
        assert par_nom[piece.nom]["extras"] == attendu
    pieu = next(n for n in document["nodes"] if n["name"].startswith("Pieu "))
    assert pieu["extras"]["identiques"] == 19
    assert pieu["extras"]["longueur_mm"] == 1600


def test_chaque_piece_porte_son_etape_sauf_les_reservations(document):
    for noeud in document["nodes"]:
        if "mesh" not in noeud:
            continue
        reservation = noeud["extras"]["materiau"].startswith("Réservation")
        assert ("etape" in noeud["extras"]) is not reservation, noeud["name"]
    pieu = next(n for n in document["nodes"] if n["name"].startswith("Pieu "))
    assert pieu["extras"]["etape"] == 1


def test_la_scene_porte_les_etapes_de_montage(modele, document):
    scene = document["scenes"][document["scene"]]
    assert scene["extras"]["etapes"] == par_etape(modele)


def test_csv_liste_des_pieces(modele):
    lignes = list(csv.DictReader(io.StringIO(csv_pieces(modele)), delimiter=";"))
    assert list(lignes[0]) == [
        "groupe", "designation", "section", "materiau", "longueur_mm", "quantite",
    ]
    # Ni Réservations ni quincaillerie dessinée (comptée dans la liste chiffrée).
    achetees = [p for p in modele.pieces
                if p.groupe != "Réservations" and p.fixation is None and not p.kit]
    # Une porte Thyra est achetée entière : une seule pièce de la liste.
    assert sum(int(l["quantite"]) for l in lignes) == len(achetees) + len(modele.portes)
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


def _materiau_de(document, noeud):
    primitive = document["meshes"][noeud["mesh"]]["primitives"][0]
    return document["materials"][primitive["material"]]


def _pieces_reelles(document):
    """Les nœuds des pièces, sans les Réservations (qui ont leurs couleurs)."""
    return [n for n in document["nodes"]
            if "mesh" in n and not n["extras"]["materiau"].startswith("Réservation")]


def test_un_materiau_3d_par_materiau_reel(document):
    """Les pièces se distinguent par leur matériau, plus par leur groupe : deux
    pièces de même matériau partagent le même matériau 3D, deux matériaux
    différents ont des couleurs distinctes."""
    par_materiau = {}
    for noeud in _pieces_reelles(document):
        materiau = _materiau_de(document, noeud)
        assert materiau["name"] == noeud["extras"]["materiau"]
        primitive = document["meshes"][noeud["mesh"]]["primitives"][0]
        assert par_materiau.setdefault(materiau["name"], primitive["material"]) == primitive["material"]
    assert {"Résineux traité autoclave classe 3", "Résineux traité autoclave classe 4",
            "Douglas ou mélèze, sans traitement", "Acier S235 galvanisé à chaud",
            "Contreplaqué extérieur CTBX 22 mm", "PVC alvéolaire lisse, lavable",
            "Polycarbonate alvéolaire opale 16 mm, face anti-UV",
            "Panneau sandwich bac acier / mousse PIR"} <= set(par_materiau)
    couleurs = [tuple(document["materials"][i]["pbrMetallicRoughness"]["baseColorFactor"][:3])
                for i in par_materiau.values()]
    assert len(set(couleurs)) == len(couleurs)


LEGENDE = Path(__file__).resolve().parents[2] / "docs-site" / "src" / "components" / "legende.ts"


def test_les_materiaux_du_glb_se_lisent_en_legende(modele, document):
    """La légende de la vue 3D se lit dans les matériaux du .glb : un matériau
    « Réservation : <désignation> » par Réservation, avec sa couleur, et un
    matériau par matériau réel des pièces, nommé comme lui. Rien d’autre."""
    noms = [m["name"] for m in document["materials"]]
    assert len(set(noms)) == len(noms)
    attendues = {p.designation for p in modele.groupe(reservations.GROUPE)}
    lues = {}
    for m in document["materials"]:
        if m["name"].startswith(PREFIXE_RESERVATION):
            lues[m["name"][len(PREFIXE_RESERVATION):]] = m["pbrMetallicRoughness"]["baseColorFactor"][:3]
    assert set(lues) == attendues
    for designation, couleur in lues.items():
        assert tuple(couleur) == reservations.COULEURS[designation]
    reels = {p.materiau for g in modele.groupes() if g != reservations.GROUPE
             for p in modele.groupe(g)} | {p.materiau for _, p in quincaillerie_lavage(modele)}
    assert {n for n in noms if not n.startswith(PREFIXE_RESERVATION)} == reels


def test_la_legende_du_site_lit_le_prefixe_des_reservations():
    """Le site trie Réservations et Matériaux sur le même préfixe que l’export."""
    assert f"'{PREFIXE_RESERVATION}'" in LEGENDE.read_text("utf-8")


def test_un_materiau_inconnu_est_refuse(modele):
    """Pas de couleur par défaut : un nouveau matériau doit recevoir la sienne."""
    piece = dataclasses.replace(modele.groupe("Pieux")[0], materiau="Bambou")
    with pytest.raises(KeyError, match="Bambou"):
        glb(dataclasses.replace(modele, pieces=(piece,)))


def _png(document, binaire, index_image):
    image = document["images"][index_image]
    assert image["mimeType"] == "image/png"
    assert "uri" not in image
    vue = document["bufferViews"][image["bufferView"]]
    return binaire[vue["byteOffset"]:vue["byteOffset"] + vue["byteLength"]]


def _pixels_gris_alpha(png):
    """Décode le PNG gris + alpha 8 bits, sans filtre, qu’écrit l’export."""
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    decalage, idat, entete = 8, b"", None
    while decalage < len(png):
        (taille,), type_ = struct.unpack_from(">I", png, decalage), png[decalage + 4:decalage + 8]
        contenu = png[decalage + 8:decalage + 8 + taille]
        assert zlib.crc32(type_ + contenu) == struct.unpack_from(">I", png, decalage + 8 + taille)[0]
        if type_ == b"IHDR":
            entete = struct.unpack(">IIBBBBB", contenu)
        elif type_ == b"IDAT":
            idat += contenu
        decalage += 12 + taille
    largeur, hauteur, profondeur, genre = entete[:4]
    assert (profondeur, genre) == (8, 4)  # 8 bits, gris + alpha
    brut = zlib.decompress(idat)
    lignes = [brut[y * (1 + 2 * largeur):(y + 1) * (1 + 2 * largeur)] for y in range(hauteur)]
    assert all(ligne[0] == 0 for ligne in lignes)
    return largeur, hauteur, [ligne[2::2] for ligne in lignes]


MAILLES = {
    "Grillage de clôture": "Maille 50×25 mm",
    "Jupe anti-renard": "Maille 50×25 mm",
    "Filet": "Maille 25 mm",
    "Grille de ventilation haute": "Maille 13 mm",
    "Grille de ventilation basse": "Maille 13 mm",
    "Grillage de fenêtre": "Maille 13 mm",
    "Garde-corps de rampe": "Maille 13 mm",
}


def test_grillage_filet_et_grilles_en_maille_transparente(document, binaire):
    """Le grillage, le filet et les grilles de ventilation portent une texture
    de maille embarquée, transparente entre les fils ; aucune autre pièce n’a
    de texture."""
    textures = document["textures"]
    assert len(textures) == len(document["images"]) == 3
    noms = {}
    for noeud in _pieces_reelles(document):
        materiau = _materiau_de(document, noeud)
        primitive = document["meshes"][noeud["mesh"]]["primitives"][0]
        texture = materiau["pbrMetallicRoughness"].get("baseColorTexture")
        designation = noeud["extras"]["designation"]
        if designation in MAILLES or designation == "Portillon":
            assert texture is not None, designation
            assert "TEXCOORD_0" in primitive["attributes"]
            assert materiau["alphaMode"] == "BLEND"
            assert materiau["doubleSided"] is True
            image = document["images"][textures[texture["index"]]["source"]]
            noms.setdefault(designation, image["name"])
        else:
            assert texture is None, designation
            assert "TEXCOORD_0" not in primitive["attributes"]
    assert {d: n for d, n in noms.items() if d in MAILLES} == MAILLES
    for texture in textures:
        echantillonneur = document["samplers"][texture["sampler"]]
        assert echantillonneur["wrapS"] == echantillonneur["wrapT"] == 10497  # répété
        largeur, hauteur, alphas = _pixels_gris_alpha(_png(document, binaire, texture["source"]))
        valeurs = {a for ligne in alphas for a in ligne}
        assert valeurs == {0, 255}  # des fils opaques, des trous transparents
        trous = sum(a == 0 for ligne in alphas for a in ligne)
        assert trous > largeur * hauteur * 0.6  # on voit à travers


def test_la_maille_est_a_l_echelle(document, binaire):
    """Une répétition de la texture couvre une maille réelle : sur le filet
    (à plat, maille 25 mm), u et v sont les coordonnées au sol divisées par
    0,025 m."""
    filet = next(n for n in document["nodes"] if n.get("extras", {}).get("designation") == "Filet")
    attributs = document["meshes"][filet["mesh"]]["primitives"][0]["attributes"]
    positions = _positions(document, binaire, attributs["POSITION"])
    accessor = document["accessors"][attributs["TEXCOORD_0"]]
    vue = document["bufferViews"][accessor["bufferView"]]
    assert accessor["type"] == "VEC2"
    uv = struct.unpack_from(f"<{accessor['count'] * 2}f", binaire, vue["byteOffset"])
    normales = _positions(document, binaire, attributs["NORMAL"])
    for i in range(accessor["count"]):
        if abs(normales[3 * i + 1]) > 0.99:  # face du dessus ou du dessous
            assert uv[2 * i] == pytest.approx(positions[3 * i] / 0.025, abs=1e-2)
            assert uv[2 * i + 1] == pytest.approx(positions[3 * i + 2] / 0.025, abs=1e-2)


def test_seul_le_polycarbonate_est_translucide_sans_maille(document):
    """On voit à travers le polycarbonate opale ; les matériaux pleins sont
    opaques."""
    materiaux = {m["name"]: m for m in document["materials"]}
    poly = materiaux["Polycarbonate alvéolaire opale 16 mm, face anti-UV"]
    assert poly["alphaMode"] == "BLEND"
    assert poly["doubleSided"] is True
    assert poly["pbrMetallicRoughness"]["baseColorFactor"][3] < 1
    for nom in ("Acier S235 galvanisé à chaud", "Résineux traité autoclave classe 3",
                "Panneau sandwich bac acier / mousse PIR"):
        assert "alphaMode" not in materiaux[nom]
        assert materiaux[nom]["pbrMetallicRoughness"]["baseColorFactor"][3] == 1
