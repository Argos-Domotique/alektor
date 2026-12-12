"""Les guides de montage des blocs du nettoyage, à la manière d’une notice de
meuble en kit. Le format est posé par le guide du Tapis et des bacs de
rétention (ticket #45) et repris par ceux des Bacs à fientes et du filtre
(ticket #46) et du Lavage (ticket #48) : des sous-étapes numérotées, chacune avec ses pièces, sa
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
from lecture_glb import lire
from parametres import Parametres

DEPOT = Path(__file__).resolve().parents[2]
STATIQUE = DEPOT / "docs-site" / "static"

# Le guide, sa page sur le site et l’étape du chantier où il se monte.
PAGES = {
    guides.TAPIS: ("guide-tapis-et-bacs-de-retention", "Nettoyage du plénum"),
    guides.BACS: ("guide-bacs-a-fientes-et-filtre", "Nettoyage sur la console"),
    guides.LAVAGE: ("guide-lavage", "Lavage"),
}

JEUX = {
    "par défaut": Parametres(),
    "40 poules, plancher 1,80 m": Parametres(nombre_poules=40, hauteur_plancher=1.80),
}


@pytest.fixture(scope="module")
def modele():
    return construire(Parametres())


@pytest.fixture(scope="module", params=list(PAGES), ids=lambda g: g.prefixe)
def guide(request):
    return request.param


@pytest.fixture(scope="module")
def donnees(modele, guide):
    return guides.donnees(modele, guide)


@pytest.fixture(scope="module")
def vues(modele, guide):
    return guides.svgs(modele, guide)


def _premieres(donnees) -> dict[str, int]:
    """La sous-étape où chaque désignation apparaît d’abord."""
    premiere = {}
    for s in donnees["sous_etapes"]:
        for p in s["pieces"]:
            premiere.setdefault(p["designation"], s["numero"])
    return premiere


def test_chaque_bloc_du_nettoyage_monte_en_atelier_a_son_guide():
    assert set(PAGES) == set(guides.GUIDES)
    assert {g.bloc for g in guides.GUIDES} == set(nettoyage.GROUPES)


@pytest.mark.parametrize("parametres", JEUX.values(), ids=JEUX.keys())
@pytest.mark.parametrize("le_guide", list(PAGES), ids=lambda g: g.prefixe)
def test_chaque_piece_du_bloc_est_posee_par_une_seule_sous_etape(le_guide, parametres):
    modele = construire(parametres)
    posees = Counter()
    for sous_etape in le_guide.sous_etapes:
        if sous_etape.pose:
            posees.update(p.nom for p in guides.pieces(modele, sous_etape.pieces))
    attendues = {p.nom for p in modele.groupe(le_guide.bloc)}
    assert set(posees) == attendues
    assert all(n == 1 for n in posees.values()), [n for n, k in posees.items() if k > 1]


def test_le_guide_est_celui_de_l_etape_du_bloc(guide, donnees):
    assert donnees["bloc"] == guide.bloc
    assert donnees["etape"]["nom"] == PAGES[guide][1]


def test_la_liste_des_pieces_numerote_chaque_designation_du_bloc(modele, guide, donnees):
    liste = donnees["pieces"]
    assert [p["repere"] for p in liste] == list(range(1, len(liste) + 1))
    comptes = Counter(p.designation for p in modele.groupe(guide.bloc))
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
        # Aucun gabarit de cote oublié dans le texte.
        for texte in s["consignes"] + [s["reglage"]]:
            assert "{" not in texte and "}" not in texte, texte


def test_le_tapis_se_monte_dans_l_ordre(modele):
    """Rien ne se pose sur ce qui n’est pas encore là : le bac avant le tapis,
    le tapis avant le racleur et le moteur."""
    premiere = _premieres(guides.donnees(modele, guides.TAPIS))
    ordre = ["Tasseau de bac", "Fond de bac", "Membrane de bac", "Rive de bac",
             "Bande du tapis", "Tendeur à vis", "Rouleau extérieur", "Racleur"]
    assert [premiere[d] for d in ordre] == sorted(premiere[d] for d in ordre)
    assert premiere["Évacuation de bac"] <= premiere["Membrane de bac"]
    assert premiere["Motoréducteur du tapis"] > premiere["Rouleau extérieur"]


def test_les_bacs_a_fientes_et_le_filtre_se_montent_dans_l_ordre(modele):
    """Le berceau porte les glissières, qui portent les bacs, que couvre le
    capot ; le collecteur précède la vanne qu’il alimente par-dessous, la vanne
    les drains qu’elle aiguille, et la grille, accrochée en dernier au-dessus
    du collecteur, emporte sa chaussette."""
    premiere = _premieres(guides.donnees(modele, guides.BACS))
    ordre = ["Traverse de berceau", "Glissière de bac à fientes", "Bac à fientes",
             "Capot des bacs à fientes"]
    assert [premiere[d] for d in ordre] == sorted(premiere[d] for d in ordre)
    eau = ["Collecteur d’eau filtrée", "Vanne 3 voies motorisée", "Drain d’épandage"]
    assert [premiere[d] for d in eau] == sorted(premiere[d] for d in eau)
    assert premiere["Chaussette filtrante"] < premiere["Grille filtrante"]
    assert premiere["Collecteur d’eau filtrée"] < premiere["Grille filtrante"]


def test_le_lavage_se_monte_dans_le_sens_de_l_eau(modele):
    """Le coffret d’abord, puis les organes de la nourrice de bas en haut, dans
    le sens de l’eau ; le réducteur se règle et la nourrice s’éprouve avant
    les lignes ; chaque ligne part de sa vanne, porte ses tés avant son bouchon,
    l’adaptateur précède sa buse, et l’essai vient en dernier."""
    donnees = guides.donnees(modele, guides.LAVAGE)
    premiere = _premieres(donnees)
    ordre = ["Coffret de la nourrice", "Arrivée de la nourrice", "Réducteur de pression",
             "Nourrice", "Vanne à bille motorisée", "Raccord de la vanne", "Ligne de lavage",
             "Té de la buse", "Bouchon de la ligne", "Adaptateur PA-8S", "Buse 8 VAN"]
    assert [premiere[d] for d in ordre] == sorted(premiere[d] for d in ordre)
    assert premiere["Nourrice"] < premiere["Manomètre"] < premiere["Raccord de la vanne"]
    assert premiere["Nourrice"] < premiere["Robinet de purge"] < premiere["Raccord de la vanne"]
    # On coupe les tubes d’une ligne, puis on les monte avec leurs coudes.
    assert premiere["Coude de la ligne"] == premiere["Ligne de lavage"] + 1
    assert premiere["Support des lignes"] < premiere["Ligne de lavage"]
    reglages = [s["numero"] for s in donnees["sous_etapes"] if not s["pose"]]
    assert reglages[0] < premiere["Ligne de lavage"]
    assert reglages[-1] == len(donnees["sous_etapes"])


def test_le_guide_du_lavage_regle_le_reducteur_a_la_valeur_du_modele(modele):
    """Le réglage lu au manomètre est celui que `hydraulique` calcule depuis la
    place de la nourrice ; l’essai d’étanchéité et la purge avant le gel sont
    dits."""
    donnees = guides.donnees(modele, guides.LAVAGE)
    reglage = f"{nettoyage.hydraulique(modele.parametres).reglage:.1f}".replace(".", ",")
    textes = [" ".join(s["consignes"] + [s["reglage"]]) for s in donnees["sous_etapes"]]
    assert any(f"{reglage} bar" in t and "manomètre" in t for t in textes)
    assert any("étanch" in t for t in textes)
    assert any("gel" in t and "purge" in t for t in textes)


def test_la_quincaillerie_du_guide_est_celle_de_la_liste_chiffree(modele, guide, donnees):
    prix = table_versionnee()
    du_guide = Counter()
    for s in donnees["sous_etapes"]:
        for q in s["quincaillerie"]:
            if q["reference"]:
                assert q["reference"] in prix, q["reference"]
                du_guide[q["reference"]] += q["quantite"]
    chiffree = Counter()
    for ligne in chiffrer(modele, prix).lignes:
        if ligne.groupe == guide.bloc and ligne.categorie == "Quincaillerie":
            chiffree[ligne.reference] += ligne.quantite
    assert du_guide == chiffree


def test_chaque_sous_etape_a_sa_vue_et_ses_reperes(donnees, vues):
    assert set(vues) == {s["vue"].rsplit("/", 1)[1] for s in donnees["sous_etapes"]}
    liste = {p["repere"] for p in donnees["pieces"]}
    for s in donnees["sous_etapes"]:
        svg = vues[s["vue"].rsplit("/", 1)[1]]
        assert svg.startswith('<svg xmlns="http://www.w3.org/2000/svg"'), s["numero"]
        montres = sorted(int(n) for n in re.findall(r'<text [^>]*class="repere"[^>]*>(\d+)</text>', svg))
        # Percer une équerre, tracer un bras ou couper un tube ne montre aucune
        # pièce numérotée du bloc.
        assert montres or s.get("operation") in ("tracer", "couper", "percer"), s["numero"]
        assert montres == sorted(set(montres)), s["numero"]
        assert set(montres) <= liste
        assert set(montres) == set(s["reperes"]), s["numero"]
        # Les pièces de la sous-étape sont en trait fort, ce qui est déjà
        # posé en trait léger.
        assert 'class="pose"' in svg, s["numero"]


def test_chaque_piece_du_bloc_a_un_repere_dans_au_moins_une_vue(donnees):
    vus = {r for s in donnees["sous_etapes"] for r in s["reperes"]}
    assert vus == {p["repere"] for p in donnees["pieces"]}


def test_chaque_piece_d_une_sous_etape_a_sa_vue_3d(donnees):
    """La carte d’une pièce la cherche dans le .glb par sa désignation, celle
    d’une quincaillerie dans le catalogue par sa référence."""
    def extras(nom):
        document = lire((STATIQUE / "plans" / nom).read_bytes())[0]
        return [n.get("extras", {}) for n in document["nodes"] if "mesh" in n]
    designations = {e.get("designation") for e in extras("abri-preau.glb")}
    references = {e.get("reference") for e in extras("catalogue.glb")}
    for s in donnees["sous_etapes"]:
        assert {p["designation"] for p in s["pieces"]} <= designations
        assert {q["reference"] for q in s["quincaillerie"] if q["reference"]} <= references


def test_les_vues_sont_deterministes(modele, guide, vues):
    assert guides.svgs(modele, guide) == vues


def test_les_guides_ont_des_vues_distinctes():
    prefixes = [g.prefixe for g in guides.GUIDES]
    fichiers = [g.fichier for g in guides.GUIDES]
    assert len(set(prefixes)) == len(prefixes)
    assert len(set(fichiers)) == len(fichiers)


def test_une_vue_refuse_une_piece_absente_du_modele(modele):
    with pytest.raises(KeyError):
        guides.pieces(modele, ("Pièce qui n’existe pas",))


def test_les_livrables_du_guide_sont_commites(guide, donnees, vues):
    commite = json.loads((STATIQUE / "plans" / guide.fichier).read_text("utf-8"))
    assert commite == donnees
    for nom in vues:
        assert (STATIQUE / "plans" / nom).is_file(), nom


def test_la_page_du_guide_lit_le_guide_du_modele(guide):
    page = PAGES[guide][0]
    texte = (DEPOT / "docs" / "features" / f"{page}.mdx").read_text("utf-8")
    assert f"import guide from '@site/static/plans/{guide.fichier}';" in texte
    assert "<GuideMontage guide={guide} />" in texte
    barre = (DEPOT / "docs-site" / "sidebars.ts").read_text("utf-8")
    assert f"'features/{page}'" in barre
