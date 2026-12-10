from pathlib import Path

from alektor.planches import PLANCHES

DEPOT = Path(__file__).resolve().parents[2]
PAGE = DEPOT / "docs" / "features" / "plans-a3.mdx"


def test_la_page_des_plans_donne_chaque_pdf():
    texte = PAGE.read_text("utf-8")
    for nom in PLANCHES:
        assert f"(pathname:///plans/{nom})" in texte
        assert (DEPOT / "docs-site" / "static" / "plans" / nom).is_file()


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
