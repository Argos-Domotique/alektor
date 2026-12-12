import re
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


def test_aucun_iterateur_n_est_deplie_par_trois_points():
    """Docusaurus compile le site en mode « loose » : `[...m.values()]` y devient
    `[].concat(m.values())`, qui ne déplie rien. La vue 3D des plans ne se
    chargeait plus. `Array.from` à la place, pour les itérateurs et les Set."""
    for fichier in (SITE / "src").rglob("*.ts*"):
        source = fichier.read_text("utf-8")
        assert not re.search(r"\[\.\.\.[^\],]*\.(values|keys|entries)\(\)", source), fichier.name
        for nom in re.findall(r"const (\w+) = new (?:Set|Map)\b", source):
            assert f"[...{nom}]" not in source, f"{fichier.name} : {nom}"


def test_l_accueil_montre_le_poulailler_anime_puis_a_tourner():
    accueil = (SITE / "src" / "pages" / "index.tsx").read_text("utf-8")
    assert accueil.index("<AnimationPoulailler src={MODELE} />") < accueil.index(
        "<VuePoulailler src={MODELE} />")
    (modele,) = re.findall(r"const MODELE = '([^']+)'", accueil)
    assert (SITE / "static" / modele.lstrip("/")).is_file()
    for retire in ("ChangelogListe", "BugsConnusAccueil", "FeuilleDeRouteAccueil"):
        assert retire not in accueil


def test_le_menu_n_a_plus_changelog_bugs_ni_adr():
    config = (SITE / "docusaurus.config.ts").read_text("utf-8")
    for libelle in ("Changelog", "Bugs", "ADR"):
        assert f"label: '{libelle}'" not in config


def test_le_guide_montre_une_etape_a_la_fois_comme_la_notice_de_thyra():
    guide = (SITE / "src" / "components" / "GuideMontage.tsx").read_text("utf-8")
    assert "‹ Précédent" in guide and "Suivant ›" in guide
    assert "sous_etapes[indice]" in guide
    assert "<VuePiece" in guide
