"""Les Situations des portes (ticket #57) : le modèle écrit dans les extras de la
scène du .glb ce que chacune ouvre et la course de chaque vantail ; la vue 3D place
les vantaux d’après lui. Le rendu se vérifie aux tests humains."""

import re
from pathlib import Path

import pytest

from alektor import portes
from alektor.export import glb
from alektor.modele import construire
from lecture_glb import lire
from parametres import Parametres

DEPOT = Path(__file__).resolve().parents[2]
SITE = DEPOT / "docs-site" / "src" / "components"
CONTEXTE = (DEPOT / "docs" / "contexte.md").read_text("utf-8")
PAGE = (DEPOT / "docs" / "features" / "plans-abri-preau.mdx").read_text("utf-8")
COLONNES = {
    "Abri → préau": "Porte des poules",
    "Préau → parc A": "Trappe vers le Parc A",
    "Préau → parc B": "Trappe vers le Parc B",
}
JEUX = {
    "par défaut": Parametres(),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    modele = construire(JEUX[request.param])
    document, _ = lire(glb(modele))
    return modele, document


def tableau_des_portes():
    """Le tableau de « ## Les portes », par Situation : les portes ouvertes. La ligne
    « Jour » en dit deux, une par semaine, nommées d’après le Parc ouvert."""
    section = CONTEXTE.split("\n## Les portes\n", 1)[1].split("\n## ", 1)[0]
    lignes = [[c.strip() for c in l.strip("|").split("|")]
              for l in section.splitlines() if l.startswith("|")]
    entete, _, *corps = lignes
    noms = [COLONNES[c] for c in entete[1:]]
    attendu = {}
    for nom, *etats in corps:
        assert all(re.match(r"(ouverte|fermée)\b", e) for e in etats), nom
        if not any("semaine" in e for e in etats):
            attendu[nom] = {p for p, e in zip(noms, etats) if e.startswith("ouverte")}
            continue
        for semaine in ("paire", "impaire"):
            ouvertes = {p for p, e in zip(noms, etats) if e.startswith("ouverte")
                        and ("semaine" not in e or f"(semaine {semaine})" in e)}
            (parc,) = [p.removeprefix("Trappe vers le Parc ") for p in ouvertes if "Parc" in p]
            attendu[f"{nom} parc {parc}"] = ouvertes
    return attendu


def test_les_situations_suivent_le_tableau_des_portes(jeu):
    modele, document = jeu
    ecrites = document["scenes"][0]["extras"]["portes"]["situations"]
    assert [s["nom"] for s in ecrites] == ["Nuit", "Confinement", "Jour parc A", "Jour parc B"]
    assert {s["nom"]: set(s["ouvertes"]) for s in ecrites} == tableau_des_portes()
    assert {p for s in ecrites for p in s["ouvertes"]} == {p.nom for p in modele.portes}


def test_seules_les_pieces_du_vantail_bougent_sur_la_course_de_la_copie(jeu):
    """Déplacés de leur course, les nœuds nommés sont là où le modèle dessine la porte
    ouverte ; aucune autre pièce ne change de place."""
    modele, document = jeu
    noeuds = {n["name"]: n for n in document["nodes"] if "mesh" in n}
    vantaux = document["scenes"][0]["extras"]["portes"]["vantaux"]
    assert [v["porte"] for v in vantaux] == [p.nom for p in modele.portes]
    for vantail, porte in zip(vantaux, modele.portes):
        course = vantail["course"]
        assert sum(c * c for c in course) ** 0.5 == pytest.approx(porte.porte.course_mm / 1000)
        assert len(vantail["pieces"]) == len(porte.porte.mobiles) >= 3
        for piece in porte.pieces(1):
            x, y, z = piece.position
            ouverte = (x / 1000, z / 1000, -y / 1000)
            decalage = course if piece.nom in vantail["pieces"] else (0, 0, 0)
            place = [a + b for a, b in zip(noeuds[piece.nom]["translation"], decalage)]
            assert place == pytest.approx(ouverte, abs=0.0011), piece.nom


def test_chaque_vantail_ouvre_vers_son_rangement(jeu):
    """Vers la porte de service (x croissants) pour la porte des poules, vers l’Abri
    (y croissants dans le modèle, z décroissants dans le .glb) pour les trappes."""
    _, document = jeu
    courses = {v["porte"]: v["course"] for v in document["scenes"][0]["extras"]["portes"]["vantaux"]}
    poules, a, b = (courses[nom] for nom in COLONNES.values())
    assert poules[0] > 0 and poules[1:] == [0, 0]
    assert a == b and a[2] < 0 and a[:2] == [0, 0]


# --- La vue 3D ---------------------------------------------------------------------


def test_la_vue_lit_les_situations_dans_un_module_sans_three():
    source = (SITE / "situationsPortes.ts").read_text("utf-8")
    assert "three'" not in source
    assert "userData?.portes" in source
    # Les noms viennent du modèle : la vue n’en recopie aucun.
    vue = (SITE / "Vue3D.tsx").read_text("utf-8")
    for nom in ("Confinement", "Jour parc", *COLONNES.values()):
        assert f"'{nom}" not in source + vue


def test_la_page_presente_les_quatre_situations():
    for nom in ("Nuit", "Confinement", "Jour parc A", "Jour parc B"):
        assert f"**{nom}**" in PAGE
