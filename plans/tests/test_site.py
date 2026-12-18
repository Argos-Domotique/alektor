import re
from pathlib import Path

DEPOT = Path(__file__).resolve().parents[2]
SITE = DEPOT / "docs-site"


def test_le_site_montre_le_logo_et_le_favicon_alektor():
    """Ticket #44 : logo dans la barre de navigation, favicon dans l’onglet."""
    config = (SITE / "docusaurus.config.ts").read_text("utf-8")
    # Un PNG d’abord, au nom du projet : un navigateur qui ignore les favicons SVG
    # gardait celui d’un autre site servi à la même adresse locale.
    assert "favicon: 'img/favicon-alektor.png'" in config
    assert "rel: 'apple-touch-icon'" in config
    for icone in ("favicon-alektor.png", "apple-touch-icon.png"):
        assert (SITE / "static" / "img" / icone).read_bytes().startswith(b"\x89PNG")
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


def test_la_page_d_un_guide_a_le_format_de_la_notice_de_thyra():
    """« Monter la porte » : une sous-étape à la fois, ses cotes dans l’image, ses
    pièces et sa visserie en cartes ; aucun tableau de cotes, d’outils ou de
    pièces dessous."""
    notice = (SITE / "src" / "components" / "NoticeMontage.tsx").read_text("utf-8")
    assert "‹ Précédent" in notice and "Suivant ›" in notice
    assert "Étape {etape.numero} sur {notice.etapes.length} · {sous.numero}/{etape.sous_etapes.length}" in notice
    assert "— sous-étape {sous.numero} sur {total}" in notice
    assert notice.count("className={styles.titreListe}>") == 2
    assert "Pièces</h4>" in notice and "Visserie et collage</h4>" in notice
    assert "<table" not in notice and "cotes" not in notice.split("*/", 1)[1]


def test_la_liste_d_achat_a_le_format_de_celle_de_thyra():
    liste = (SITE / "src" / "components" / "ListeAchat.tsx").read_text("utf-8")
    for titre in ("Repère", "Groupe", "Pièce", "Article", "Longueur (mm)", "Qté", "P.U.", "Montant",
                  "Où l’acheter", "3D", "Assemblages", "Usage", "Besoin", "Achat"):
        assert f"titre: '{titre}'" in liste, titre
    page = (DEPOT / "docs" / "features" / "liste-des-pieces.mdx").read_text("utf-8")
    assert page.count("<ListeAchat src=") == page.count("[Télécharger la liste chiffrée") == 4
    assert "'features/liste-des-pieces'" in (SITE / "sidebars.ts").read_text("utf-8")
