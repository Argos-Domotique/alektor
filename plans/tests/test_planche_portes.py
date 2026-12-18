"""La planche A3 « Pose des portes » (ticket #59) : ce qu’elle montre, ses cotes
lues sur le modèle, et rien qui se chevauche."""

from pathlib import Path

import pytest

from alektor import abri
from alektor.modele import construire
from alektor.pdf import Page
from alektor.planches import APERCUS, PLANCHES, documents
from lecture_pdf import textes
from lisibilite import defauts, lignes_de_cote
from parametres import Parametres

POSE = "06-pose-des-portes.pdf"
PAGE = (Path(__file__).resolve().parents[2] / "docs" / "features" / "plans-a3.mdx").read_text("utf-8")
JEUX = {
    "plancher 0,80 m": Parametres(hauteur_plancher=0.80),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    modele = construire(p)
    return p, modele, documents(modele, [POSE])[POSE]


@pytest.fixture
def lus(jeu):
    return textes(jeu[2].octets())


def test_la_planche_montre_les_trois_portes_et_leur_support(lus):
    for titre in ("Porte des poules — support", "Porte des poules — posée",
                  "Porte des poules — place dans le Couloir",
                  "Trappe vers le Parc A — cadre", "Trappe vers le Parc B — cadre",
                  "Trappe vers le Parc A — posée", "Trappe vers le Parc B — posée"):
        assert titre in lus


def test_passages_et_seuils_sont_cotes(jeu, lus):
    p, _, _ = jeu
    assert lus.count("350") >= 2 and "450" in lus  # la porte des poules
    assert lus.count("400") >= 2 and lus.count("500") >= 2  # une trappe de chaque côté
    assert "50 : seuil" in lus
    assert lus.count("100 : seuil") == 2
    # Le niveau du Sol suit le plancher : c’est lui l’origine des hauteurs.
    sol = f"+{abri.Implantation(p).sol / 1000:.2f} m".replace(".", ",")
    assert any(f"Sol ({sol})" in t for t in lus)


def test_les_trous_de_fixation_sont_cotes_depuis_le_passage_et_le_sol(jeu, lus):
    """Cotes des fiches de Thyra : 52 mm d’un côté du passage ; 474 ou 524 de l’autre."""
    _, modele, _ = jeu
    assert lus.count("52") >= 3
    assert lus.count("474") == 1 and lus.count("524") == 2
    assert lus.count("220") == 2 and lus.count("245") == 4  # entre deux trous
    assert lus.count("60") == 1 and lus.count("110") == 2  # du Sol ou du terrain au premier
    assert all(len(x.trous_fixation()) == 6 for x in modele.portes)


def test_les_potelets_et_les_cadres_sont_cotes(jeu, lus):
    """Derrière la porte des poules, l’axe de chaque bois qui monte d’un bout à
    l’autre des trous ; pour une trappe, la face de chaque montant."""
    _, modele, _ = jeu
    poules = modele.portes[0]
    place, hauteurs = poules.encombrement(), [t.centre.z for t in poules.trous_fixation()]
    axes = sorted(b.Center.x for b in (x.forme.BoundBox for x in modele.groupe("Ossature")
                                       if x.designation in ("Montant", "Potelet"))
                  if b.YMax < 100 and b.ZMin < min(hauteurs) and b.ZMax > max(hauteurs)
                  and place.XMin - 40 < b.Center.x < place.XMax + 40)
    assert len(axes) >= 3
    for a, b in zip(axes, axes[1:]):
        assert f"{round(b, 1) - round(a, 1):.0f}" in lus
    assert "504 : baie" in lus
    assert lus.count("95") == 2 * 3  # trois montants par trappe
    montant = next(x for x in modele.pieces if x.designation == "Montant du cadre de trappe")
    assert lus.count(f"{montant.longueur_mm:.0f} : montants") == 2


def test_l_entree_du_cable_est_cotee(lus):
    """À 115 mm du passage côté rangement ; 512 mm au-dessus du Sol, 612 du terrain."""
    assert lus.count("115") == 3
    assert lus.count("512 : câble") == 1 and lus.count("612 : câble") == 2


def test_la_place_prise_dans_le_couloir_est_cotee(jeu, lus):
    _, modele, _ = jeu
    place = modele.portes[0].encombrement()
    imp = abri.Implantation(jeu[0])
    assert f"{place.YMax - imp.yi0:.0f} : porte" in lus
    reste = imp.yi0 + abri.COULOIR - place.YMax
    assert round(reste / 10) == 59
    assert f"{reste:.0f} : passage libre" in lus
    assert "800 : Couloir" in lus
    assert "710" in lus  # jusqu’où elle monte au-dessus du Sol


def test_rien_ne_se_chevauche(jeu):
    svg = jeu[2].page.svg()
    assert len(lignes_de_cote(svg)) > 40  # le contrôle voit bien les cotes
    assert defauts(svg) == []


def test_le_controle_voit_un_chevauchement():
    page = Page()
    page.texte(100, 100, "350")
    page.texte(101, 101, "450")
    page.texte(200, 100, "seul")
    page.trait([(199, 101), (210, 101)], epaisseur=0.13)
    trouves = defauts(page.svg())
    assert any("« 350 » touche « 450 »" in d for d in trouves)
    assert any("traverse « seul »" in d for d in trouves)


def test_la_planche_et_son_apercu_sont_sur_la_page_des_plans():
    assert PLANCHES[POSE] == ("Pose des portes", "06")
    assert f'pdf="/plans/{POSE}" apercu="/plans/{APERCUS[POSE]}"' in PAGE
    # Avec les planches pour construire, pas celles de la déclaration.
    assert PAGE.index(POSE) < PAGE.index("## Pour la déclaration préalable")
