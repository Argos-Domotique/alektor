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
