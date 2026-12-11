"""L’animation du cycle de nettoyage sur le site (ticket #32). Le rendu se vérifie
aux tests humains (captures) ; ici, ce dont il dépend : la logique temporelle
vit dans un module sans three.js, les groupes et les pièces qu’il nomme sont
ceux du .glb commité, et les deux pages ouvrent la vue sur l’animation."""

import re
from pathlib import Path

import pytest

from alektor import nettoyage, reservations
from lecture_glb import lire

DEPOT = Path(__file__).resolve().parents[2]
SITE = DEPOT / "docs-site" / "src" / "components"
GLB = DEPOT / "docs-site" / "static" / "plans" / "abri-preau.glb"
PAGE_PLANS = DEPOT / "docs" / "features" / "plans-abri-preau.mdx"
PAGE_MATERIEL = DEPOT / "docs" / "features" / "materiel-nettoyage.mdx"
CYCLE = SITE / "cycleNettoyage.ts"
ANIMATION = SITE / "animationNettoyage.ts"


@pytest.fixture(scope="module")
def document():
    return lire(GLB.read_bytes())[0]


def _racines(document):
    scene = document["scenes"][0]
    return {document["nodes"][i]["name"]: i for i in scene["nodes"]}


def _noms_sous(document, indice):
    noeud = document["nodes"][indice]
    yield noeud["name"]
    for enfant in noeud.get("children", []):
        yield from _noms_sous(document, enfant)


def _liste_ts(source, constante):
    (corps,) = re.findall(rf"export const {constante} = \[(.*?)\];", source, flags=re.S)
    return re.findall(r"'([^']+)'", corps)


def test_la_logique_temporelle_vit_dans_un_module_sans_three():
    source = CYCLE.read_text("utf-8")
    assert "three" not in re.findall(r"from '([^']+)'", source) + re.findall(
        r"import\('([^']+)'\)", source)
    assert "from 'three'" not in source
    for fonction in ("scenarioDeLaScene", "instant", "dureeDuCycle", "debutDePhase"):
        assert f"export function {fonction}(" in source, fonction


def test_les_groupes_rendus_transparents_sont_des_groupes_du_glb(document):
    """Murs, bardage, toit et caillebotis : si un groupe est renommé dans le
    modèle, l’animation ne le rendrait plus transparent sans rien dire."""
    groupes = _liste_ts(CYCLE.read_text("utf-8"), "GROUPES_TRANSPARENTS")
    assert set(groupes) <= set(_racines(document))
    assert {"Ossature", "Bardage", "Toit", "Plancher"} <= set(groupes)


def test_les_groupes_cadres_et_celui_des_reservations_sont_ceux_du_glb(document):
    """Les trois blocs du nettoyage (ticket #37) : l’animation les connaît tous."""
    racines = _racines(document)
    assert tuple(_liste_ts(ANIMATION.read_text("utf-8"), "GROUPES_NETTOYAGE")) == nettoyage.GROUPES
    assert set(nettoyage.GROUPES) <= set(racines)
    assert reservations.GROUPE in racines


def test_chaque_piece_active_du_scenario_est_un_noeud_d_un_bloc_du_nettoyage(document):
    """La vue allume les pièces actives en les cherchant, par leur nom glTF,
    sous les trois groupes du Nettoyage."""
    racines = _racines(document)
    noms = {nom for g in nettoyage.GROUPES for nom in _noms_sous(document, racines[g])}
    scenario = document["scenes"][0]["extras"]["nettoyage"]
    for phase in scenario["phases"]:
        actives = list(phase["pieces"])
        for variante in phase.get("selon_la_semaine", {}).values():
            actives += variante["pieces"]
        assert set(actives) <= noms, phase["nom"]


def test_le_module_lit_les_cles_que_le_modele_ecrit(document):
    source = CYCLE.read_text("utf-8")
    scenario = document["scenes"][0]["extras"]["nettoyage"]
    phase = scenario["phases"][-1]
    for cle in ("phases", "numero", "nom", "frequence", "duree_s", "phrase", "pieces",
                "trajets", "selon_la_semaine", "avertissement"):
        assert cle in scenario or cle in phase, cle
        assert re.search(rf"\.{cle}\b", source), cle
    for semaine, variante in phase["selon_la_semaine"].items():
        assert f"'{semaine}'" in source
        assert "parc_au_repos" in variante
    assert "userData?.nettoyage" in source


def test_la_vue_3d_a_le_bouton_animer_le_nettoyage():
    vue = (SITE / "Vue3D.tsx").read_text("utf-8")
    assert "Animer le nettoyage" in vue
    assert "scenarioDeLaScene(gltf.scene.userData)" in vue
    for commande in ('aria-label="Phases du nettoyage"', 'aria-label="Semaine"',
                     'aria-label="Vitesse"', "Arrêter"):
        assert commande in vue, commande


def test_la_page_materiel_du_nettoyage_ouvre_la_vue_sur_l_animation():
    texte = PAGE_MATERIEL.read_text("utf-8")
    assert "import Vue3D from '@site/src/components/Vue3D';" in texte
    assert '<Vue3D src="/plans/abri-preau.glb" animer />' in texte


def test_la_page_des_plans_decrit_l_animation():
    texte = PAGE_PLANS.read_text("utf-8")
    assert "#### L’animation du nettoyage" in texte
    for mot in ("Animer le nettoyage", "Parc A", "Parc B", "Arrêter", "transparents"):
        assert mot in texte, mot
