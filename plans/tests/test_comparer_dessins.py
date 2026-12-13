import pytest

from alektor.pdf import Document
from comparer_dessins import comparer_pdf, comparer_svg
from comparer_livrables import comparer_dossiers

TOLERANCE = 1.0


def _svg(traits: str = "M10 10L50 10M50 10L90 10", texte: str = "Palier", x: float = 20,
         classe: str = "pose") -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><g stroke="#000">'
            f'<path class="{classe}" d="{traits}"/></g><circle cx="{x}" cy="30" r="12"/>'
            f'<text x="{x}" y="35">{texte}</text></svg>')


@pytest.mark.parametrize("traits", [
    "M10 10L90 10",  # d’un seul morceau
    "M50 10L90 10M10 10L50 10",  # dans un autre ordre
    "M90 10L50 10L10 10",  # dans l’autre sens
    "M10 10.4L90 10.4",  # un arrondi plus loin
])
def test_un_meme_trait_decoupe_autrement_n_est_pas_un_ecart(traits):
    assert comparer_svg(_svg(), _svg(traits), TOLERANCE) == []


@pytest.mark.parametrize("traits", [
    "M10 10L50 10M53 10L90 10",  # un trou dans le trait
    "M10 10L86 10",  # un trait plus court
    "M10 12L90 12",  # un trait déplacé
    "M10 10L90 10M10 10L10 40",  # un trait de plus
])
def test_un_trait_qui_change_est_un_ecart_dans_les_deux_sens(traits):
    assert comparer_svg(_svg(), _svg(traits), TOLERANCE)
    assert comparer_svg(_svg(traits), _svg(), TOLERANCE)


@pytest.mark.parametrize("autre", [dict(texte="Cale"), dict(x=25), dict(classe="deja")])
def test_un_texte_une_position_ou_un_style_qui_change_est_un_ecart(autre):
    assert comparer_svg(_svg(), _svg(**autre), TOLERANCE)


def _pdf(morceaux, texte: str = "Palier", x: float = 20, pages: int = 1, epaisseur: float = 0.25) -> bytes:
    document = Document()
    for _ in range(pages):
        page = document.page()
        for points in morceaux:
            page.trait(points, epaisseur=epaisseur)
        page.brut(b"0.5 0 0 -0.5 10 90 cm 1 0 0 RG 5 5 m 9 9 l S 3 3 4 4 re f")
        page.texte(x, 30, texte + " (n\\1)")
    return document.octets()


def test_un_pdf_se_compare_par_ce_qu_il_montre():
    entier, coupe = [[(10, 10), (90, 10)]], [[(50, 10), (90, 10)], [(10, 10), (50, 10)]]
    assert comparer_pdf(_pdf(entier), _pdf(coupe), TOLERANCE) == []
    assert comparer_pdf(_pdf(entier), _pdf([[(10, 10), (80, 10)]]), TOLERANCE)
    for autre in (dict(texte="Cale"), dict(x=25), dict(pages=2), dict(epaisseur=0.5)):
        assert comparer_pdf(_pdf(entier), _pdf(entier, **autre), TOLERANCE), autre


def test_les_dessins_d_un_dossier_se_comparent_par_ce_qu_ils_montrent(tmp_path):
    commites, regeneres = tmp_path / "commites", tmp_path / "regeneres"
    for dossier, traits in ((commites, "M10 10L50 10M50 10L90 10"), (regeneres, "M10 10L90 10")):
        dossier.mkdir()
        (dossier / "guide-bacs-01-1.svg").write_text(_svg(traits), "utf-8")
    assert comparer_dossiers(commites, regeneres) == []

    # L’aperçu d’une planche est en millimètres : la tolérance y est plus fine.
    (commites / "apercu-dp3-coupe.svg").write_text(_svg("M10 10L90 10"), "utf-8")
    (regeneres / "apercu-dp3-coupe.svg").write_text(_svg("M10 10.5L90 10.5"), "utf-8")
    ecarts = comparer_dossiers(commites, regeneres)
    assert len(ecarts) == 2 and all(e.startswith("apercu-dp3-coupe.svg") for e in ecarts)
