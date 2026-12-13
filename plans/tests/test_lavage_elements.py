"""Chaque élément du lavage seul, et le coffret de la nourrice ouvert dans la
vue 3D (ticket #41, après la relecture du site).

Dans le .glb, le groupe « Lavage » n’a plus ses pièces pour enfants directs :
il a un nœud par élément (coffret de la nourrice, nourrice, lignes, buses),
que la vue 3D affiche ou masque chacun sous la case « Lavage ». La vue ouvre
le coffret (paroi transparente) en le cherchant par son nom : celui du site
est celui du modèle."""

import re
from collections import Counter
from pathlib import Path

import pytest

from alektor import nettoyage
from alektor.export import glb, quincaillerie_lavage
from alektor.modele import construire
from lecture_glb import lire
from parametres import Parametres

DEPOT = Path(__file__).resolve().parents[2]
GLB = DEPOT / "docs-site" / "static" / "plans" / "abri-preau.glb"
GROUPES_TS = DEPOT / "docs-site" / "src" / "components" / "groupes.ts"

ELEMENTS = ("Coffret de la nourrice", "Nourrice", "Lignes", "Buses")
ORGANES = {"Réducteur de pression", "Manomètre", "Vanne à bille motorisée", "Robinet de purge"}


@pytest.fixture(scope="module")
def modele():
    return construire(Parametres())


def _lavage(document):
    nodes = document["nodes"]
    (racine,) = [nodes[i] for i in document["scenes"][0]["nodes"]
                 if nodes[i]["name"] == nettoyage.GROUPE_LAVAGE]
    return {nodes[i]["name"]: [nodes[j] for j in nodes[i].get("children", [])]
            for i in racine["children"]}, [nodes[i] for i in racine["children"]]


def test_quatre_elements_se_partagent_les_designations_du_lavage():
    assert tuple(nettoyage.ELEMENTS_LAVAGE) == ELEMENTS
    toutes = [d for ds in nettoyage.ELEMENTS_LAVAGE.values() for d in ds]
    assert len(toutes) == len(set(toutes))
    assert set(toutes) == nettoyage.NOURRICE | nettoyage.LAVAGE
    assert nettoyage.ELEMENTS_LAVAGE["Coffret de la nourrice"] == {"Coffret de la nourrice"}
    assert nettoyage.ELEMENTS_LAVAGE["Buses"] == {"Adaptateur PA-8S", "Buse 8 VAN"}
    # Ouvert, le coffret montre les organes de la nourrice.
    assert ORGANES <= nettoyage.ELEMENTS_LAVAGE["Nourrice"]


def _element(piece):
    (element,) = [e for e, ds in nettoyage.ELEMENTS_LAVAGE.items() if piece.designation in ds]
    return element


def test_dans_le_glb_le_lavage_a_un_noeud_par_element_et_ses_pieces_dessous(modele):
    document = lire(glb(modele))[0]
    par_element, noeuds = _lavage(document)
    assert tuple(par_element) == ELEMENTS
    for noeud in noeuds:
        assert "mesh" not in noeud and "extras" not in noeud, noeud["name"]
    attendu = {e: [p.nom for p in modele.groupe(nettoyage.GROUPE_LAVAGE)
                   if _element(p) == e] + [p.nom for element, p in quincaillerie_lavage(modele) if element == e]
               for e in ELEMENTS}
    assert {e: [n["name"] for n in enfants] for e, enfants in par_element.items()} == attendu
    for enfants in par_element.values():
        assert enfants and all("mesh" in n for n in enfants)


def test_le_coffret_ferme_n_est_pas_un_cube(modele):
    """Vu de dehors, on lit sa porte : joint, charnières, grenouillères, et ce qui
    le traverse ou le tient."""
    dessinee = Counter(p.designation for e, p in quincaillerie_lavage(modele) if e == "Coffret de la nourrice")
    assert dessinee == {"Joint de la porte du coffret": 1, "Charnière du coffret": 2, "Grenouillère du coffret": 2,
                        "Presse-étoupe du coffret": 3, "Équerre du coffret": 2}


def test_le_glb_commite_a_les_elements_du_lavage():
    par_element, _ = _lavage(lire(GLB.read_bytes())[0])
    assert tuple(par_element) == ELEMENTS


def test_la_vue_ouvre_le_coffret_par_le_nom_de_son_element():
    (nom,) = re.findall(r"export const ELEMENT_COFFRET = '([^']+)';",
                        GROUPES_TS.read_text("utf-8"))
    assert nom in nettoyage.ELEMENTS_LAVAGE
    assert nettoyage.ELEMENTS_LAVAGE[nom] == {"Coffret de la nourrice"}
