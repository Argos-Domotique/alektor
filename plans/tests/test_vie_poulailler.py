"""Le Scénario du poulailler (ticket #58) : deux semaines de vie écrites par le modèle
dans les extras de la scène du .glb, jouées par « Animer le poulailler ». Le rendu se
vérifie aux tests humains."""

import json
import re
from itertools import pairwise
from pathlib import Path

import pytest

from alektor.export import glb
from alektor.modele import construire
from alektor.scenario import SEMAINES
from alektor.vie_poulailler import vie_poulailler
from lecture_glb import lire
from parametres import Parametres

DEPOT = Path(__file__).resolve().parents[2]
SITE = DEPOT / "docs-site" / "src" / "components"
GLB = DEPOT / "docs-site" / "static" / "plans" / "abri-preau.glb"
PAGE = (DEPOT / "docs" / "features" / "plans-abri-preau.mdx").read_text("utf-8")
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


@pytest.fixture(scope="module")
def extras():
    """Ceux du modèle : le scénario, et ce à quoi il renvoie."""
    return lire(glb(construire(Parametres())))[0]["scenes"][0]["extras"]


@pytest.fixture(scope="module")
def vie(extras):
    return extras["poulailler"]


def _moments(vie):
    return [(jour, moment) for jour in vie["jours"] for moment in jour["moments"]]


def _ouvertes(extras, nom):
    (situation,) = [s for s in extras["portes"]["situations"] if s["nom"] == nom]
    return set(situation["ouvertes"])


def _phases(extras, moment):
    noms = {p["numero"]: p["nom"] for p in extras["nettoyage"]["phases"]}
    return [noms[n] for n in moment["phases"]]


def _de_nuit(vie, moment):
    """Une partie du moment est la nuit : avant le lever ou après le coucher."""
    return moment["debut_h"] < vie["lever_h"] or moment["fin_h"] > vie["coucher_h"]


def test_le_glb_commite_porte_le_scenario(vie):
    assert lire(GLB.read_bytes())[0]["scenes"][0]["extras"]["poulailler"] == vie
    assert json.loads(json.dumps(vie_poulailler())) == vie


def test_deux_semaines_de_sept_jours_la_paire_d_abord(vie):
    assert [(j["semaine"], j["jour"]) for j in vie["jours"]] == [
        (semaine, jour) for semaine in ("paire", "impaire") for jour in JOURS]


def test_chaque_jour_va_de_minuit_a_minuit_sans_trou_en_quatre_secondes_environ(vie):
    durees = []
    for jour in vie["jours"]:
        moments = jour["moments"]
        assert moments[0]["debut_h"] == 0 and moments[-1]["fin_h"] == 24
        assert all(a["fin_h"] == b["debut_h"] for a, b in pairwise(moments))
        assert all(m["debut_h"] < m["fin_h"] and m["duree_s"] > 0 for m in moments)
        durees.append(sum(m["duree_s"] for m in moments))
    assert sum(durees) / len(durees) == pytest.approx(4, abs=0.5)


def test_les_heures_d_exemple_et_la_lumiere_suivent_le_jour_et_la_nuit(vie):
    assert (vie["lever_h"], vie["coucher_h"]) == (8, 20)
    for _, moment in _moments(vie):
        if _de_nuit(vie, moment):
            assert moment["lumiere"] == [0, 0]
        else:
            assert max(moment["lumiere"]) == 1
    # La lumière ne saute jamais, d’un jour à l’autre non plus.
    moments = [m for _, m in _moments(vie)]
    for avant, apres in pairwise([*moments, moments[0]]):
        assert avant["lumiere"][1] == apres["lumiere"][0]


def test_aucune_porte_n_est_ouverte_la_nuit(extras, vie):
    nuits = [m for _, m in _moments(vie) if _de_nuit(vie, m)]
    assert len(nuits) == 2 * len(vie["jours"])
    for moment in nuits:
        for etat in (moment, moment["confinement"]):
            assert _ouvertes(extras, etat["situation"]) == set()
    # Un vantail glisse pendant le moment qui change sa Situation : le soir, il a
    # donc fini au coucher.
    for jour in vie["jours"]:
        (soir,) = [m for m in jour["moments"] if m["fin_h"] == vie["coucher_h"]]
        assert _ouvertes(extras, soir["situation"]) == set()


def test_le_jour_la_porte_des_poules_et_le_parc_de_la_semaine_sont_ouverts(extras, vie):
    """Jamais deux Parcs : celui de la semaine, l’autre se repose."""
    for jour, moment in _moments(vie):
        ouvertes = _ouvertes(extras, moment["situation"])
        assert sum("Parc" in p for p in ouvertes) <= 1
        if moment["lumiere"][1] == 1:
            repos = SEMAINES[jour["semaine"]]
            (parc,) = {"Parc A", "Parc B"} - {repos}
            assert ouvertes == {"Porte des poules", f"Trappe vers le {parc}"}
    assert {m["situation"] for j, m in _moments(vie) if j["semaine"] == "paire"} == {
        "Nuit", "Jour parc A"}


def test_aucun_parc_n_est_ouvert_en_confinement(extras, vie):
    for _, moment in _moments(vie):
        ouvertes = _ouvertes(extras, moment["confinement"]["situation"])
        assert ouvertes == ({"Porte des poules"} if moment["lumiere"][1] == 1 else set())


def test_le_tapis_avance_chaque_matin(extras, vie):
    for jour in vie["jours"]:
        (tapis,) = [m for m in jour["moments"]
                    if "Avance du tapis et chute des fientes" in _phases(extras, m)]
        assert vie["lever_h"] <= tapis["debut_h"] and tapis["fin_h"] <= 12


def test_le_lavage_passe_une_fois_par_semaine_et_de_jour(extras, vie):
    """Le cycle entier, dans l’ordre du scénario du nettoyage."""
    hebdomadaires = [p["nom"] for p in extras["nettoyage"]["phases"]
                     if p["frequence"] == "chaque semaine"]
    for semaine in ("paire", "impaire"):
        laves = {}
        for jour, moment in _moments(vie):
            phases = [p for p in _phases(extras, moment) if p in hebdomadaires]
            if jour["semaine"] == semaine and phases:
                laves.setdefault(jour["jour"], []).extend(phases)
                assert moment["lumiere"] == [1, 1]
                assert "Porte des poules" in _ouvertes(extras, moment["situation"])
        assert list(laves.values()) == [hebdomadaires]


def test_chaque_moment_a_sa_phrase_avec_et_sans_confinement(vie):
    for jour, moment in _moments(vie):
        for etat in (moment, moment["confinement"]):
            assert etat["phrase"].endswith("."), (jour["jour"], moment["debut_h"])
            # Elle suit « Semaine paire, mercredi, 8 h : ».
            assert etat["phrase"][0].islower()
        assert "est ouvert" not in moment["confinement"]["phrase"]
    assert any("le Parc A est ouvert" in m["phrase"] for _, m in _moments(vie))


def test_l_avertissement_dit_une_illustration_avec_des_heures_d_exemple(vie):
    for mot in ("illustration", "heures d’exemple", "pas le programme du boîtier"):
        assert mot in vie["avertissement"]
        assert mot in PAGE


# --- La vue 3D ---------------------------------------------------------------------


def test_la_logique_du_temps_vit_dans_un_module_sans_three_qui_lit_le_scenario(vie):
    source = (SITE / "viePoulailler.ts").read_text("utf-8")
    assert "three'" not in source
    assert "userData?.poulailler" in source
    jour = vie["jours"][0]
    # Le coucher ne sert qu’aux tests : les moments disent déjà la lumière et les portes.
    for cle in {*vie, *jour, *jour["moments"][0]} - {"coucher_h"}:
        assert re.search(rf"\.{cle}\b", source), cle


def test_la_vue_a_le_bouton_et_ses_commandes():
    vue = (SITE / "Vue3D.tsx").read_text("utf-8")
    assert "Animer le poulailler" in vue and "Animer le nettoyage" in vue
    commandes = (SITE / "CommandesPoulailler.tsx").read_text("utf-8")
    for commande in ("'Pause' : 'Lecture'", 'aria-label="Jour"', 'aria-label="Vitesse"',
                     "Confinement", "Arrêter", "avertissement"):
        assert commande in commandes, commande


def test_la_page_decrit_l_animation_du_poulailler():
    assert "#### L’animation du poulailler" in PAGE
    assert "**Animer le poulailler**" in PAGE
