"""Ticket #45 : le guide de montage du bloc « Tapis et bacs de rétention », à la
manière d’une notice de meuble en kit. Il pose le format des guides du
nettoyage : des sous-étapes numérotées, chacune avec ses pièces, sa
quincaillerie, ses outils, son réglage et une vue zoomée sur son assemblage,
dont les repères numérotés renvoient à la liste des pièces du bloc."""

import json
import re
from collections import Counter
from pathlib import Path

import pytest

from alektor import guides, nettoyage
from alektor.chiffrage import chiffrer
from alektor.modele import construire
from alektor.prix import table_versionnee
from parametres import Parametres

DEPOT = Path(__file__).resolve().parents[2]
STATIQUE = DEPOT / "docs-site" / "static"
PAGE = DEPOT / "docs" / "features" / "guide-tapis-et-bacs-de-retention.mdx"
GUIDE = guides.TAPIS

JEUX = {
    "par défaut": Parametres(),
    "40 poules, plancher 1,80 m": Parametres(nombre_poules=40, hauteur_plancher=1.80),
}


@pytest.fixture(scope="module")
def modele():
    return construire(Parametres())


@pytest.fixture(scope="module")
def donnees(modele):
    return guides.donnees(modele, GUIDE)


@pytest.fixture(scope="module")
def vues(modele):
    return guides.svgs(modele, GUIDE)


@pytest.mark.parametrize("parametres", JEUX.values(), ids=JEUX.keys())
def test_chaque_piece_du_bloc_est_posee_par_une_seule_sous_etape(parametres):
    modele = construire(parametres)
    posees = Counter()
    for sous_etape in GUIDE.sous_etapes:
        if sous_etape.pose:
            posees.update(p.nom for p in guides.pieces(modele, sous_etape.pieces))
    attendues = {p.nom for p in modele.groupe(nettoyage.GROUPE_TAPIS)}
    assert set(posees) == attendues
    assert all(n == 1 for n in posees.values()), [n for n, k in posees.items() if k > 1]


def test_le_guide_est_celui_de_l_etape_du_bloc(donnees):
    assert donnees["bloc"] == nettoyage.GROUPE_TAPIS
    assert donnees["etape"]["nom"] == "Nettoyage du plénum"


def test_la_liste_des_pieces_numerote_chaque_designation_du_bloc(modele, donnees):
    liste = donnees["pieces"]
    assert [p["repere"] for p in liste] == list(range(1, len(liste) + 1))
    comptes = Counter(p.designation for p in modele.groupe(nettoyage.GROUPE_TAPIS))
    assert {p["designation"]: p["quantite"] for p in liste} == dict(comptes)
    for p in liste:
        assert p["dimensions"], p["designation"]


def test_chaque_sous_etape_dit_ses_pieces_sa_quincaillerie_ses_outils_et_son_reglage(donnees):
    sous_etapes = donnees["sous_etapes"]
    assert [s["numero"] for s in sous_etapes] == list(range(1, len(sous_etapes) + 1))
    assert len(sous_etapes) >= 8
    reperes = {p["repere"]: p["designation"] for p in donnees["pieces"]}
    for s in sous_etapes:
        assert s["titre"] and s["consignes"], s["numero"]
        assert s["pieces"], s["numero"]
        for p in s["pieces"]:
            assert reperes[p["repere"]] == p["designation"]
            assert p["quantite"] >= 1
        assert isinstance(s["quincaillerie"], list)
        for q in s["quincaillerie"]:
            assert q["article"] and q["quantite"] >= 1
        assert s["outils"], s["numero"]
        assert len(s["reglage"]) > 20, s["numero"]


def test_les_pieces_se_posent_dans_l_ordre_du_montage(donnees):
    """Rien ne se pose sur ce qui n’est pas encore là : le bac avant le tapis,
    le tapis avant le racleur et le moteur."""
    premiere = {}
    for s in donnees["sous_etapes"]:
        for p in s["pieces"]:
            premiere.setdefault(p["designation"], s["numero"])
    ordre = ["Tasseau de bac", "Fond de bac", "Membrane de bac", "Rive de bac",
             "Bande du tapis", "Tendeur à vis", "Rouleau extérieur", "Racleur"]
    assert [premiere[d] for d in ordre] == sorted(premiere[d] for d in ordre)
    assert premiere["Évacuation de bac"] <= premiere["Membrane de bac"]
    assert premiere["Motoréducteur du tapis"] > premiere["Rouleau extérieur"]


def test_la_quincaillerie_du_guide_est_celle_de_la_liste_chiffree(modele, donnees):
    prix = table_versionnee()
    du_guide = Counter()
    for s in donnees["sous_etapes"]:
        for q in s["quincaillerie"]:
            if q["reference"]:
                assert q["reference"] in prix, q["reference"]
                du_guide[q["reference"]] += q["quantite"]
    chiffree = Counter()
    for ligne in chiffrer(modele, prix).lignes:
        if ligne.groupe == nettoyage.GROUPE_TAPIS and ligne.categorie == "Quincaillerie":
            chiffree[ligne.reference] += ligne.quantite
    assert du_guide == chiffree


def test_chaque_sous_etape_a_sa_vue_et_ses_reperes(donnees, vues):
    assert set(vues) == {s["vue"].rsplit("/", 1)[1] for s in donnees["sous_etapes"]}
    liste = {p["repere"] for p in donnees["pieces"]}
    for s in donnees["sous_etapes"]:
        svg = vues[s["vue"].rsplit("/", 1)[1]]
        assert svg.startswith('<svg xmlns="http://www.w3.org/2000/svg"'), s["numero"]
        montres = sorted(int(n) for n in re.findall(r'<text [^>]*class="repere"[^>]*>(\d+)</text>', svg))
        assert montres, s["numero"]
        assert montres == sorted(set(montres)), s["numero"]
        assert set(montres) <= liste
        assert set(montres) == set(s["reperes"]), s["numero"]
        # Les pièces de la sous-étape sont en trait fort, ce qui est déjà
        # posé en trait léger.
        assert 'class="pose"' in svg, s["numero"]


def test_chaque_piece_du_bloc_a_un_repere_dans_au_moins_une_vue(donnees):
    vus = {r for s in donnees["sous_etapes"] for r in s["reperes"]}
    assert vus == {p["repere"] for p in donnees["pieces"]}


def test_les_vues_sont_deterministes(modele, vues):
    assert guides.svgs(modele, GUIDE) == vues


def test_une_vue_refuse_une_piece_absente_du_modele(modele):
    with pytest.raises(KeyError):
        guides.pieces(modele, ("Pièce qui n’existe pas",))


def test_les_livrables_du_guide_sont_commites(modele, donnees, vues):
    commite = json.loads((STATIQUE / "plans" / GUIDE.fichier).read_text("utf-8"))
    assert commite == donnees
    for nom in vues:
        assert (STATIQUE / "plans" / nom).is_file(), nom


def test_la_page_du_guide_lit_le_guide_du_modele():
    texte = PAGE.read_text("utf-8")
    assert f"import guide from '@site/static/plans/{GUIDE.fichier}';" in texte
    assert "<GuideMontage guide={guide} />" in texte
    barre = (DEPOT / "docs-site" / "sidebars.ts").read_text("utf-8")
    assert "'features/guide-tapis-et-bacs-de-retention'" in barre
