"""Ticket #42 : chaque pièce retenue du nettoyage a une image tirée du modèle
3D, une phrase « à quoi ça sert » et une fiche produit ; un lexique illustré
explique les termes du métier."""

import re
from pathlib import Path

import pytest

from alektor import illustrations
from alektor.modele import construire
from parametres import Parametres

DEPOT = Path(__file__).resolve().parents[2]
PAGE = DEPOT / "docs" / "features" / "materiel-nettoyage.mdx"
STATIQUE = DEPOT / "docs-site" / "static"

FICHE = re.compile(r'<FichePiece image="([^"]+)" nom="([^"]+)">(.*?)</FichePiece>', re.S)


@pytest.fixture(scope="module")
def dessins():
    return illustrations.svgs(construire(Parametres()))


def test_chaque_illustration_est_un_svg_tire_du_modele(dessins):
    assert set(dessins) == {i.fichier for i in illustrations.ILLUSTRATIONS}
    for nom, svg in dessins.items():
        assert nom.startswith("nettoyage-") and nom.endswith(".svg")
        assert svg.startswith('<svg xmlns="http://www.w3.org/2000/svg"'), nom
        assert "<path " in svg and 'fill="none"' in svg, nom
        assert svg.rstrip().endswith("</svg>"), nom


def test_une_illustration_refuse_une_piece_absente_du_modele():
    modele = construire(Parametres())
    faute = illustrations.Illustration("nettoyage-x.svg", "X", ("Pièce qui n’existe pas",))
    with pytest.raises(KeyError):
        illustrations.pieces(modele, faute)


def test_les_illustrations_sont_deterministes(dessins):
    assert illustrations.svgs(construire(Parametres())) == dessins


def _section(texte, titre):
    debut = texte.index(f"\n## {titre}\n")
    fin = texte.find("\n## ", debut + 1)
    return texte[debut:fin if fin >= 0 else None]


def _sections(texte):
    return re.findall(r"\n## ([^\n]+)\n", texte)


def test_chaque_option_retenue_a_son_image_son_role_et_sa_fiche_produit():
    texte = PAGE.read_text("utf-8")
    vues = 0
    for titre in _sections(texte):
        if titre == "Lexique":  # des définitions, pas des achats
            continue
        section = _section(texte, titre)
        retenues = len(re.findall(r"^\| \*\*[^|]*\(retenu", section, flags=re.M))
        fiches = FICHE.findall(section)
        assert len(fiches) >= retenues, titre
        vues += retenues
        for image, nom, corps in fiches:
            assert image.startswith("/plans/nettoyage-"), nom
            assert (STATIQUE / image.lstrip("/")).is_file(), image
            assert "**À quoi ça sert** :" in corps, nom
            assert re.search(r"\*\*Fiche produit\*\* : \[[^\]]+\]\(https://", corps), nom
    assert vues >= 13


# Une fiche produit montre ce qu’on achète : ni PDF (catalogue, fiche
# technique), ni recherche, ni annuaire d’exposants.
NE_MONTRE_PAS_LE_PRODUIT = re.compile(r"\.pdf\b|/pdf/|/media/\d|[?&](q|query|k|search)=|/search|/expo/",
                                      re.I)


def test_les_fiches_produit_montrent_ce_qu_on_achete():
    for _, nom, corps in FICHE.findall(PAGE.read_text("utf-8")):
        fiche = corps.split("**Fiche produit** :", 1)
        if len(fiche) < 2:
            continue
        for lien in re.findall(r"\]\((https://[^)]+)\)", fiche[1]):
            assert not NE_MONTRE_PAS_LE_PRODUIT.search(lien), (nom, lien)


def test_le_lexique_illustre_explique_les_termes_du_debutant():
    lexique = _section(PAGE.read_text("utf-8"), "Lexique")
    termes = {nom: (image, corps) for image, nom, corps in FICHE.findall(lexique)}
    for terme in ("Palier", "Tendeur", "Racleur", "Réducteur de pression", "Té à compression"):
        assert terme in termes, terme
        image, corps = termes[terme]
        assert (STATIQUE / image.lstrip("/")).is_file(), image
        assert len(corps.strip()) > 60, terme


def test_la_page_date_ses_prix_releves():
    texte = PAGE.read_text("utf-8")
    assert "**11 décembre 2026**" in _section(texte, "Lire les prix")
