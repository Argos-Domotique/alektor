import re

import pytest

from alektor import nettoyage
from alektor.modele import construire
from alektor.planches import PLANCHES, planches
from lecture_pdf import formats, textes, verifier_structure
from parametres import Parametres

NOMS = [
    "01-vue-d-ensemble.pdf",
    "02-elevations.pdf",
    "03-chassis-et-pieux.pdf",
    "04-details.pdf",
    "05-plenum-et-console.pdf",
    "06-pose-des-portes.pdf",
    "dp2-plan-de-masse.pdf",
    "dp3-coupe.pdf",
    "dp4-facades.pdf",
]


@pytest.fixture(scope="module")
def modele():
    return construire(Parametres())


@pytest.fixture(scope="module")
def pdf(modele):
    return planches(modele)


@pytest.fixture(scope="module")
def coupe_haute():
    """La coupe pour un plancher à 1,80 m : PHE supposée à 1,50 m."""
    return planches(construire(Parametres(hauteur_plancher=1.80)), ["dp3-coupe.pdf"])


def test_neuf_planches_a3_paysage(pdf):
    assert list(pdf) == NOMS == list(PLANCHES)
    for octets in pdf.values():
        verifier_structure(octets)
        assert formats(octets) == [pytest.approx((1190.55, 841.89), abs=0.01)]


def test_chaque_planche_a_son_cartouche(pdf):
    for nom, octets in pdf.items():
        t = textes(octets)
        assert "Planche" in t
        assert PLANCHES[nom][0] in t  # le titre
        assert "Plancher (dessus du châssis) +0,80 m = PHE supposée +0,50 m + 30 cm (PPRi)" in t


def test_identiques_d_une_generation_a_l_autre(modele, pdf):
    assert planches(construire(Parametres())) == pdf


@pytest.mark.parametrize("plancher, phe", [(0.80, "+0,50 m"), (1.80, "+1,50 m")])
def test_la_coupe_montre_terrain_phe_plancher_et_la_marge(pdf, coupe_haute, plancher, phe):
    octets = pdf["dp3-coupe.pdf"] if plancher == 0.80 else coupe_haute["dp3-coupe.pdf"]
    t = textes(octets)
    assert "Coupe A–A" in t
    assert "±0,00 Terrain naturel" in t
    assert f"{phe} PHE supposée" in t
    plancher_txt = f"+{plancher:.2f} m".replace(".", ",")
    assert f"{plancher_txt} Plancher (dessus du châssis)" in t
    assert "300 : marge PPRi" in t  # la cote entre la PHE et le plancher


def test_facades_les_quatre_cotes_et_la_toiture(pdf):
    t = textes(pdf["dp4-facades.pdf"])
    for titre in ("Façade avant (côté Préau)", "Façade arrière",
                  "Pignon technique (gauche)", "Pignon droit", "Toitures"):
        assert titre in t
    assert t.count("+0,50 m PHE supposée") == 4


def test_plan_de_masse_generique(pdf):
    t = " ".join(textes(pdf["dp2-plan-de-masse.pdf"]))
    assert "générique" in t
    assert "plan de situation" in t and "hors de ce dépôt" in t
    assert "Emprise au sol" in t
    assert "A" in textes(pdf["dp2-plan-de-masse.pdf"])  # la trace de la coupe A–A


def test_chassis_et_pieux_tous_les_pieux_numerotes(modele, pdf):
    t = textes(pdf["03-chassis-et-pieux.pdf"])
    n = len(modele.groupe("Pieux"))
    for i in range(1, n + 1):
        assert t.count(f"P{i}") == 2  # sur le plan et dans le tableau
    assert f"P{n + 1}" not in t
    assert "à confirmer par le fournisseur" in " ".join(t)


def test_vue_d_ensemble_et_details(pdf):
    t = textes(pdf["01-vue-d-ensemble.pdf"])
    assert "Caractéristiques" in t
    assert "3,00 m × 3,00 m (9,0 m²)" in t
    t = textes(pdf["04-details.pdf"])
    for titre in ("Rampe des poules", "Palier et escalier de service",
                  "Console du pignon technique"):
        assert any(ligne.startswith(titre) for ligne in t)


DETAIL = "05-plenum-et-console.pdf"


def test_le_detail_nomme_chaque_piece_du_nettoyage_du_plenum_et_de_la_console(modele, pdf):
    """La nomenclature de la planche donne chaque pièce du plénum et de la
    console (le Lavage dans l’Abri reste à la vue 3D), et chaque repère est
    posé sur une vue : son numéro figure dans la nomenclature et sur la vue."""
    t = textes(pdf[DETAIL])
    attendues = ({x.designation for x in nettoyage.pieces(modele)}
                 - nettoyage.LAVAGE - nettoyage.NOURRICE)
    assert len(attendues) == 27  # appui des tasseaux, capot du moteur et déflecteurs compris
    for designation in attendues:
        assert designation in t, designation
    # Ni le Lavage dans l’Abri, ni la nourrice : elle n’est plus sur la console.
    for designation in nettoyage.LAVAGE | nettoyage.NOURRICE:
        assert designation not in t, designation
    for n in range(1, len(attendues) + 1):
        assert t.count(str(n)) >= 2, n


def test_le_detail_coupe_dans_l_axe_de_l_evacuation_au_point_bas(pdf):
    """Ticket #40 : plus de trop-plein ; la coupe passe par l’évacuation au
    point bas du Bac de rétention."""
    texte = " ".join(textes(pdf[DETAIL]))
    assert "trop-plein" not in texte.lower()
    assert "Évacuation de bac" in texte
    assert "axe de l’évacuation au point bas" in texte


def test_le_detail_cote_plenum_pente_rouleaux_et_console_au_dessus_de_la_phe(pdf):
    t = textes(pdf[DETAIL])
    assert "Détail du plénum et de la console" in t  # le cartouche
    assert "290 : plénum" in t
    assert "pente 2 %" in t
    assert t.count("Ø60,3") >= 2  # rouleau extérieur et rouleau du fond
    assert "+0,73 m Plateau (PHE + 230)" in t  # la console au-dessus de la PHE
    assert t.count("230") >= 2  # et sa cote, sur la sortie du tapis et sur la console
    assert "+0,50 m PHE supposée" in t


def test_le_detail_montre_la_pente_de_la_grille_a_confirmer(pdf):
    """La grille reçoit ce que le racleur fait tomber : sa pente, ≈ 30 à 35°,
    est à confirmer au banc d’essai (ticket #36)."""
    t = textes(pdf[DETAIL])
    assert "grille 32°, à confirmer au banc d’essai" in t


def test_le_detail_suit_la_phe(modele):
    t = textes(planches(construire(Parametres(hauteur_plancher=1.80)), [DETAIL])[DETAIL])
    assert "+1,50 m PHE supposée" in t
    assert "+1,73 m Plateau (PHE + 230)" in t


# Rien qui localise le terrain : pas de coordonnées, de référence cadastrale,
# d’adresse ni d’orientation, et aucune métadonnée.
_LOCALISANT = [
    r"\d+[,.]\d+\s*°\s*[NSEO]\b",  # 43,61° N
    r"\b(latitude|longitude|gps|wgs|lambert)\b",
    r"\bcadastr",
    r"\bsection [A-Z]{1,2}\b",
    r"\bparcelle n",
    r"\b(rue|chemin|route|lieu-dit|avenue|impasse)\b",
    r"\bnord\b",
]


def test_aucune_donnee_qui_localise_le_terrain(pdf):
    for nom, octets in pdf.items():
        texte = "\n".join(textes(octets)).lower()
        for motif in _LOCALISANT:
            assert not re.search(motif, texte, re.IGNORECASE), (nom, motif)
        for cle in (b"/Info", b"/Author", b"/Producer", b"/CreationDate"):
            assert cle not in octets
