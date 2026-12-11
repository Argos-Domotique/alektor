from pathlib import Path

DEPOT = Path(__file__).resolve().parents[2]
SITE = DEPOT / "docs-site"


def test_le_site_montre_le_logo_et_le_favicon_alektor():
    """Ticket #44 : logo dans la barre de navigation, favicon dans l’onglet."""
    config = (SITE / "docusaurus.config.ts").read_text("utf-8")
    assert "favicon: 'img/alektor.svg'" in config
    assert "src: 'img/alektor.svg'" in config
    logo = (SITE / "static" / "img" / "alektor.svg").read_text("utf-8")
    assert logo.lstrip().startswith("<svg")
    assert ">Alektor</title>" in logo


def test_les_couleurs_du_theme_portent_le_nom_du_projet():
    """Ticket #44 : plus de `bbass` dans les sources du site."""
    fichiers = [f for f in (SITE / "src").rglob("*") if f.is_file()]
    assert [f for f in fichiers if "bbass" in f.read_text("utf-8").lower()] == []
    assert "--alektor-rouge:" in (SITE / "src" / "css" / "custom.css").read_text("utf-8")
