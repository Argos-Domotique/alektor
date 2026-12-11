from pathlib import Path

from alektor.planches import APERCUS, PLANCHES

DEPOT = Path(__file__).resolve().parents[2]
PAGE = DEPOT / "docs" / "features" / "plans-a3.mdx"


def test_la_page_des_plans_montre_chaque_planche_en_apercu_qui_ouvre_son_pdf():
    """Ticket #43 : un aperçu cliquable par planche, à la place des liens."""
    texte = PAGE.read_text("utf-8")
    for nom in PLANCHES:
        assert f'<ApercuPlanche pdf="/plans/{nom}" apercu="/plans/{APERCUS[nom]}"' in texte
        assert (DEPOT / "docs-site" / "static" / "plans" / nom).is_file()
        assert (DEPOT / "docs-site" / "static" / "plans" / APERCUS[nom]).is_file()


def test_la_commande_de_regeneration_quitte_la_page_des_planches_pour_le_readme():
    """Ticket #43 : « Régénérer » s’adresse au développeur ; plans/README.md
    la porte, aperçus compris."""
    texte = PAGE.read_text("utf-8")
    assert "## Régénérer" not in texte
    assert "freecadcmd" not in texte
    readme = (DEPOT / "plans" / "README.md").read_text("utf-8")
    assert "## Régénérer" in readme
    assert "freecadcmd plans/generer.py" in readme
    assert "aperçu" in readme


def test_la_page_dit_que_le_plan_de_situation_est_hors_du_depot():
    texte = PAGE.read_text("utf-8")
    assert "plan de situation (DP1) et le plan de masse sur la parcelle réelle se font hors du dépôt" in texte


PAGE_PLANS = DEPOT / "docs" / "features" / "plans-abri-preau.mdx"


def test_la_page_des_plans_montre_la_liste_chiffree_et_son_csv():
    texte = PAGE_PLANS.read_text("utf-8")
    assert '<TableauPieces src="/plans/pieces-chiffrees.csv" />' in texte
    assert "(pathname:///plans/pieces-chiffrees.csv)" in texte
    assert (DEPOT / "docs-site" / "static" / "plans" / "pieces-chiffrees.csv").is_file()
    assert "plans/prix.csv" in texte


def test_la_page_des_plans_ouvre_les_fiches_du_catalogue():
    """« Voir en 3D » (tableau Quincaillerie) et le lien du panneau de la vue
    d’ensemble ouvrent la vue du catalogue, montée une fois sur la page."""
    texte = PAGE_PLANS.read_text("utf-8")
    assert '<CatalogueQuincaillerie src="/plans/catalogue.glb" />' in texte
    assert "Voir en 3D" in texte
    assert "Voir sa fiche du catalogue" in texte
    assert (DEPOT / "docs-site" / "static" / "plans" / "catalogue.glb").is_file()


def _paragraphes(texte):
    """Les paragraphes de prose de la page (hors front matter, imports,
    intertitres, listes, composants, blocs de code et admonitions), en texte
    lu : la cible d’un lien ne compte pas."""
    import re

    corps = texte.split("---", 2)[2]
    corps = re.sub(r"```.*?```", "", corps, flags=re.S)
    for bloc in re.split(r"\n\s*\n", corps):
        ligne = bloc.strip()
        if not ligne or ligne.startswith(("#", "-", "<", ":::", "import ", "|")):
            continue
        yield re.sub(r"\]\([^)]*\)", "]", ligne).replace("**", "").replace("`", "")


def test_aucun_paragraphe_de_la_page_des_plans_ne_depasse_cinq_lignes():
    """Cinq lignes à 1 400 px font environ 400 caractères dans la colonne du
    site (ticket #24) : au-delà, le texte passe en liste ou se découpe."""
    trop_longs = [p[:60] for p in _paragraphes(PAGE_PLANS.read_text("utf-8")) if len(p) > 400]
    assert trop_longs == []


def test_les_explications_longues_de_la_page_des_plans_se_replient():
    texte = PAGE_PLANS.read_text("utf-8")
    for titre in ("Ce qui est modélisé", "Réservations", "Régénérer"):
        assert f"## {titre}\n\n<details>" in texte, titre


def test_la_vue_3d_et_ses_consignes_viennent_en_haut_de_la_page_des_plans():
    texte = PAGE_PLANS.read_text("utf-8")
    vue = texte.index('<Vue3D src="/plans/abri-preau.glb" />')
    assert vue < texte.index("<details>")
    assert vue < texte.index("## Liste des pièces")


def test_les_ancres_de_la_page_des_plans_restent_hors_des_blocs_replies():
    """La table des matières et plans-a3 visent #liste-des-pièces et
    #tableau-des-cotes : un intertitre dans un bloc replié serait invisible."""
    import re

    texte = PAGE_PLANS.read_text("utf-8")
    hors_blocs = re.sub(r"<details>.*?</details>", "", texte, flags=re.S)
    assert "\n## Liste des pièces\n" in hors_blocs
    assert "\n### Tableau des cotes\n" in hors_blocs


PAGE_MATERIEL = DEPOT / "docs" / "features" / "materiel-nettoyage.mdx"
CONTEXTE = DEPOT / "docs" / "contexte.md"


def _section(texte, titre):
    debut = texte.index(f"\n## {titre}\n")
    fin = texte.find("\n## ", debut + 1)
    return texte[debut:fin if fin >= 0 else None]


def test_le_chemin_de_l_eau_du_lavage_est_decrit_sur_la_page_du_materiel():
    """Ticket #36 : l’eau du lavage reste sur le dessus de la bande jusqu’au
    racleur, qui la fait tomber sur la grille ; le Bac de rétention est une
    sécurité qui se vide sur la même grille."""
    texte = PAGE_MATERIEL.read_text("utf-8")
    racleurs = _section(texte, "Racleurs")
    assert "grille" in racleurs and "lavage" in racleurs
    retention = _section(texte, "Bacs de rétention")
    assert "sécurité" in retention and "grille" in retention
    filtre = _section(texte, "Filtre")
    assert "racleur" in filtre and "30 à 35°" in filtre and "banc d’essai" in filtre
    assert "600 × 400 × 120" in _section(texte, "Bacs à fientes")


def test_les_bacs_de_retention_s_evacuent_au_point_bas_dans_la_documentation():
    """Ticket #40 : la page du matériel, la liste chiffrée, la planche A3 et le
    contexte disent évacuation au point bas ; le trop-plein remplacé reste
    cité, barré."""
    retention = _section(PAGE_MATERIEL.read_text("utf-8"), "Bacs de rétention")
    contexte = CONTEXTE.read_text("utf-8")
    for texte in (retention, contexte):
        assert "point bas, sans seuil" in texte
        assert "~~trop-plein" in texte.lower() or "~~un trop-plein" in texte.lower()
        assert "ticket #40" in texte
    chiffree = (DEPOT / "docs-site" / "static" / "plans" / "pieces-chiffrees.csv").read_text("utf-8")
    assert "Évacuation de bac" in chiffree and "point bas" in chiffree
    assert "Trop-plein" not in chiffree and "trop-plein" not in chiffree


def test_le_contexte_decrit_le_chemin_de_l_eau_du_lavage():
    texte = CONTEXTE.read_text("utf-8")
    for mot in ("dessus de la bande", "30 à 35°", "banc d’essai", "ticket #36"):
        assert mot in texte, mot


PAGE_MATERIEL_NETTOYAGE = DEPOT / "docs" / "features" / "materiel-nettoyage.mdx"

# Relevés morts aux tests humains de la version (#33) : 404 et 410.
LIENS_MORTS = (
    "ammeraalbeltech.com/globalassets/documents/product/ultrascraper-fr.pdf",
    "hellopro.fr/toitures-4-57m-ep-1-14mm-epdm-2000635-6708975-produit.html",
)


def test_la_page_du_materiel_du_nettoyage_ne_cite_plus_de_lien_mort():
    texte = PAGE_MATERIEL_NETTOYAGE.read_text("utf-8")
    for lien in LIENS_MORTS:
        assert lien not in texte
