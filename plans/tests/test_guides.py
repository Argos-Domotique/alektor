"""Les guides de montage des blocs du nettoyage et de la pose des portes, au format de la notice
« Monter la porte » de Thyra : des étapes découpées en sous-étapes, chacune avec
une image cotée, ses consignes, ses pièces et sa visserie ; une notice PDF et une
liste d’achat par bloc."""

import csv
import io
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest

from alektor import guides, nettoyage, notice_pdf, portes
from alektor.chiffrage import chiffrer
from alektor.modele import construire
from alektor.prix import table_versionnee
from lecture_glb import lire
from lecture_pdf import formats, textes, verifier_structure
from parametres import Parametres

DEPOT = Path(__file__).resolve().parents[2]
STATIQUE = DEPOT / "docs-site" / "static"

# Le guide, sa page sur le site et l’étape du chantier où il se monte.
PAGES = {
    guides.TAPIS: ("guide-tapis-et-bacs-de-retention", "Nettoyage du plénum"),
    guides.BACS: ("guide-bacs-a-fientes-et-filtre", "Nettoyage sur la console"),
    guides.LAVAGE: ("guide-lavage", "Lavage"),
    guides.PORTES: ("guide-portes", "Portes"),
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


def _sous_etapes(donnees) -> list[dict]:
    return [s for e in donnees["etapes"] for s in e["sous_etapes"]]


def _premieres(donnees) -> dict[str, int]:
    """La sous-étape où chaque désignation apparaît d’abord."""
    premiere = {}
    for rang, s in enumerate(_sous_etapes(donnees), start=1):
        for p in s["pieces"]:
            premiere.setdefault(p["designation"], rang)
    return premiere


def test_chaque_bloc_du_nettoyage_et_les_portes_ont_leur_guide():
    assert set(PAGES) == set(guides.GUIDES)
    assert {g.bloc for g in guides.GUIDES} == {*nettoyage.GROUPES, portes.GROUPE}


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
    assert donnees["etape_du_chantier"]["nom"] == PAGES[guide][1]


def test_chaque_sous_etape_dit_ses_consignes_ses_pieces_et_sa_visserie(guide, donnees):
    etapes = donnees["etapes"]
    assert [e["numero"] for e in etapes] == list(range(1, len(etapes) + 1))
    assert len({e["titre"] for e in etapes}) == len(etapes)
    for e in etapes:
        assert [s["numero"] for s in e["sous_etapes"]] == list(range(1, len(e["sous_etapes"]) + 1))
    sous_etapes = _sous_etapes(donnees)
    assert len(sous_etapes) == len(guide.sous_etapes)
    references = {l["reference"] for l in _liste(guide) if l["categorie"] == "Pièces"}
    for ecrite, s in zip(guide.sous_etapes, sous_etapes):
        assert s["titre"] == ecrite.titre
        # Les outils d’abord, puis les gestes, et ce qui dit que c’est bon.
        assert s["consignes"][0].lower() == f"Outils : {', '.join(ecrite.outils)}.".lower()
        assert len(s["consignes"]) == len(ecrite.consignes) + 2
        assert s["consignes"][-1].startswith("C’est bon quand : ") and len(s["consignes"][-1]) > 38
        for texte in s["consignes"]:
            assert "{" not in texte and "}" not in texte, texte
        assert s["pieces"], s["titre"]
        for p in s["pieces"]:
            assert p["quantite"] >= 1 and p["section"]
            assert set(p["references"]) <= references, p["designation"]
        for q in s["quincaillerie"]:
            assert q["article"] and q["quantite"] >= 1


def _liste(guide) -> list[dict]:
    texte = (STATIQUE / "plans" / guides.fichier_liste(guide)).read_text("utf-8")
    return list(csv.DictReader(io.StringIO(texte), delimiter=";"))


def test_la_liste_d_achat_est_celle_du_bloc_dans_la_liste_chiffree(modele, guide):
    """Les colonnes de la liste de Thyra ; chaque ligne chiffrée du bloc, une fois ;
    un lien vers son vendeur, ou la ligne dit pourquoi elle n’en a pas."""
    texte = (STATIQUE / "plans" / guides.fichier_liste(guide)).read_text("utf-8")
    assert texte == guides.liste_achat(modele, guide, chiffrer(modele, table_versionnee()))
    assert '"' not in texte  # le site lit un CSV sans guillemets
    lignes = _liste(guide)
    toutes = [l for l in chiffrer(modele, table_versionnee()).lignes if l.groupe == guide.bloc]
    chiffrees = [l for l in toutes if l.categorie != "Outils"]
    achats = [l for l in lignes if l["categorie"] in ("Pièces", "Quincaillerie")]
    assert Counter((l["designation"], l["reference"], l["longueur_mm"]) for l in achats) == Counter(
        (l.designation, l.reference, "" if l.longueur_mm is None else str(l.longueur_mm)) for l in chiffrees)
    for l in achats:
        assert l["lien"].startswith("https://") or l["signalement"], l["designation"]
        assert "{" not in "".join(l.values()), l["designation"]
    total = next(l for l in lignes if l["categorie"] == "Total")
    assert float(total["montant_eur"].replace(",", ".")) == pytest.approx(sum(l.montant for l in chiffrees), abs=0.01)
    # L’outillage est à part : seul celui que chiffre le bloc (Thyra) y a son prix et son lien.
    outillage = [l for l in lignes if l["categorie"] == "Outillage"]
    chiffre = [l for l in outillage if l["reference"]]
    assert [(l["reference"], l["montant_eur"], l["lien"]) for l in chiffre] == [
        (l.reference, guides.euros(l.montant), l.lien) for l in toutes if l.categorie == "Outils"]
    assert all(l["montant_eur"] in l["article"] for l in chiffre)
    demandes = {o for s in guide.sous_etapes for o in s.outils} - guides.SANS_ACHAT
    assert {l["article"] for l in outillage if not l["reference"]} == demandes - {guides.OUTILS_DE_THYRA}
    assert bool(chiffre) == (guides.OUTILS_DE_THYRA in demandes)


def test_la_notice_s_imprime_en_a4_une_page_par_sous_etape(guide, donnees):
    octets = (STATIQUE / "plans" / guides.fichier_pdf(guide)).read_bytes()
    verifier_structure(octets)
    assert set(tuple(round(x) for x in f) for f in formats(octets)) == {(595, 842)}
    dits = textes(octets)
    for e in donnees["etapes"]:
        for s in e["sous_etapes"]:
            assert f"{e['numero']}.{s['numero']} — sous-étape {s['numero']} sur {len(e['sous_etapes'])}" in dits


def test_la_notice_mesure_l_apostrophe_a_sa_vraie_chasse():
    """L’apostrophe typographique fait 222 millièmes de corps en Helvetica : comptée
    plus étroite, un texte calé à droite déborde de son image."""
    assert notice_pdf.largeur("’", 10) == pytest.approx(2.22)
    assert notice_pdf.largeur("l’abri", 10) == pytest.approx(
        notice_pdf.largeur("l", 10) + 2.22 + notice_pdf.largeur("abri", 10))


def test_aucun_texte_d_une_image_ne_sort_de_son_cadre(vues):
    """Dans la notice, chaque texte d’une image (« vu de l’intérieur de l’abri »…)
    tient entre ses bords, mesuré comme la notice le trace. Les « Cotes de pose »
    sous l’image n’y sont pas : la notice les écrit en texte."""
    for nom, svg in vues.items():
        racine = ET.fromstring(svg)
        for tableau in racine.findall("{http://www.w3.org/2000/svg}g[@class='tableau-cotes']"):
            racine.remove(tableau)
        largeur_image = float(racine.get("viewBox").split()[2])
        for t in racine.iter("{http://www.w3.org/2000/svg}text"):
            texte, corps = "".join(t.itertext()), float(t.get("font-size"))
            etendue = notice_pdf.largeur(texte, corps, t.get("font-weight") == "bold")
            x0 = float(t.get("x")) - etendue * {"start": 0, "middle": 0.5, "end": 1}[t.get("text-anchor")]
            assert 0 <= x0 and x0 + etendue <= largeur_image, (nom, texte)


def test_chaque_sous_etape_tient_sur_sa_page(guide, donnees, vues):
    """Aucune sous-étape ne déborde sur une page presque vide : la notice a la
    couverture, « Avant de commencer », puis une page par sous-étape."""
    document = notice_pdf.notice_pdf(donnees, vues)
    assert len(document.pages) == 2 + len(_sous_etapes(donnees))


def test_le_tapis_se_monte_dans_l_ordre(modele):
    """Rien ne se pose sur ce qui n’est pas encore là : les rives avant la membrane
    qui passe par-dessus, le bac avant le tapis,
    le tapis avant le racleur et le moteur."""
    premiere = _premieres(guides.donnees(modele, guides.TAPIS))
    ordre = ["Tasseau de bac", "Fond de bac", "Rive de bac", "Membrane de bac",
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
    reglages = [rang for rang, s in enumerate(guides.LAVAGE.sous_etapes, start=1) if not s.pose]
    assert reglages[0] < premiere["Ligne de lavage"]
    assert reglages[-1] == len(_sous_etapes(donnees))


def test_les_portes_se_posent_dans_l_ordre(modele):
    """Les bois qui les portent avant les portes, et chaque porte fixée avant son
    boîtier : c’est l’ordre de la notice de Thyra."""
    donnees = guides.donnees(modele, guides.PORTES)
    titres = [s["titre"] for s in _sous_etapes(donnees)]
    ordre = ["Visser le cadre dans l’ossature", "Visser les cadres aux lisses",
             "Assembler les trois portes sur l’établi", "Visser la porte des poules", "Visser les deux trappes",
             "Monter les boîtiers et essayer"]
    assert [titres.index(t) for t in ordre] == sorted(titres.index(t) for t in ordre)


def test_une_porte_est_une_seule_piece_du_guide(modele):
    """On achète une porte Thyra entière : ni son vantail ni ses vis n’ont de carte."""
    posees = {p["designation"]: (p["section"], p["quantite"], p["references"])
              for s in _sous_etapes(guides.donnees(modele, guides.PORTES)) for p in s["pieces"]}
    for porte in modele.portes:
        taille = porte.porte.prereglage
        assert posees[porte.nom] == (f"Thyra {taille}", 1, [portes.reference(taille)])
    assert not {p.designation for p in modele.pieces if p.kit} & set(posees)


def test_le_guide_des_portes_mene_a_la_notice_de_thyra_de_la_bonne_taille(modele):
    """Là où la porte s’assemble sur l’établi, et là où son boîtier se monte : dans la
    page, dans la notice imprimée et sur la page du site."""
    donnees = guides.donnees(modele, guides.PORTES)
    avec = [s for s in _sous_etapes(donnees) if s.get("liens")]
    assert [s["titre"] for s in avec] == ["Assembler les trois portes sur l’établi", "Monter les boîtiers et essayer"]
    page = (DEPOT / "docs" / "features" / "guide-portes.mdx").read_text("utf-8")
    dits = "".join(textes((STATIQUE / "plans" / "guide-portes.pdf").read_bytes()))
    for porte in modele.portes:
        taille = porte.porte.prereglage
        quoi = "la porte des poules" if porte.nom == "Porte des poules" else "les deux trappes"
        adresse = portes.notice(taille)
        assert adresse.endswith(f"/notice-{taille.replace(' × ', 'x')}.pdf")
        for s in avec:
            assert {"texte": f"Notice de Thyra, porte {taille} : {quoi}", "url": adresse} in s["liens"]
        assert adresse in page and adresse in dits
    assembler = " ".join(avec[0]["consignes"])
    assert f"étapes {portes.ETAPES_ETABLI}" in assembler and f"étape {portes.ETAPE_MUR}" in assembler
    assert f"étapes {portes.ETAPES_BOITIER}" in " ".join(avec[1]["consignes"])


def test_le_guide_du_lavage_regle_le_reducteur_a_la_valeur_du_modele(modele):
    """Le réglage lu au manomètre est celui que `hydraulique` calcule depuis la
    place de la nourrice ; l’essai d’étanchéité et la purge avant le gel sont
    dits."""
    donnees = guides.donnees(modele, guides.LAVAGE)
    reglage = f"{nettoyage.hydraulique(modele.parametres).reglage:.1f}".replace(".", ",")
    textes = [" ".join(s["consignes"]) for s in _sous_etapes(donnees)]
    assert any(f"{reglage} bar" in t and "manomètre" in t for t in textes)
    assert any("étanch" in t for t in textes)
    assert any("gel" in t and "purge" in t for t in textes)


def test_la_quincaillerie_du_guide_est_celle_de_la_liste_chiffree(modele, guide, donnees):
    prix = table_versionnee()
    du_guide = Counter()
    for s in _sous_etapes(donnees):
        for q in s["quincaillerie"]:
            if q["reference"]:
                assert q["reference"] in prix, q["reference"]
                du_guide[q["reference"]] += q["quantite"]
    chiffree = Counter()
    for ligne in chiffrer(modele, prix).lignes:
        if ligne.groupe == guide.bloc and ligne.categorie == "Quincaillerie":
            chiffree[ligne.reference] += ligne.quantite
    assert du_guide == chiffree


def test_chaque_sous_etape_a_son_image(donnees, vues):
    images = [s["image"] for s in _sous_etapes(donnees)]
    assert list(vues) == images
    for nom, svg in vues.items():
        assert svg.startswith('<svg xmlns="http://www.w3.org/2000/svg"'), nom
        assert 'class="pose"' in svg, nom


def test_chaque_piece_d_une_sous_etape_a_sa_vue_3d(donnees):
    """La carte d’une pièce la cherche dans le .glb par sa désignation, celle
    d’une quincaillerie dans le catalogue par sa référence."""
    def extras(nom):
        document = lire((STATIQUE / "plans" / nom).read_bytes())[0]
        return [n.get("extras", {}) for n in document["nodes"] if "mesh" in n]
    noeuds = extras("abri-preau.glb")
    sections = {(e.get("designation"), e.get("section")) for e in noeuds}
    entieres = {e["kit"] for e in noeuds if "kit" in e}  # une porte Thyra s’y montre entière
    designations = {d for d, _ in sections} | entieres
    references = {e.get("reference") for e in extras("catalogue.glb")}
    for s in _sous_etapes(donnees):
        # La carte choisit la pièce par sa désignation et sa section.
        assert {(p["designation"], p["section"]) for p in s["pieces"] if p["designation"] not in entieres} <= sections
        assert {q["fournie_avec"] for q in s["quincaillerie"] if not q["reference"]} <= designations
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
    assert "<Etapes notice={guide} />" in texte
    assert "<TelechargerNotice notice={guide} />" in texte
    # Les titres de « Monter la porte » : ce qui précède, les étapes, la notice.
    assert re.findall(r"^## (.+)$", texte, re.M) == [
        "Avant de commencer", "Les étapes", "Télécharger la notice"]
    barre = (DEPOT / "docs-site" / "sidebars.ts").read_text("utf-8")
    assert f"'features/{page}'" in barre
