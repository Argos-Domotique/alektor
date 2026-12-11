import pytest

from alektor.pdf import A3_PAYSAGE, Document, largeur_texte
from lecture_pdf import formats, textes, verifier_structure


def _document() -> Document:
    document = Document()
    page = document.page()
    page.trait([(10, 10), (410, 287)], epaisseur=0.5)
    page.trait([(10, 10), (20, 10), (20, 20)], ferme=True, tirets=(3, 1))
    page.texte(30, 30, "Coupe A–A : plancher à l’œil (Ø 76,1 × 3,6) 0,30 m², 8°")
    page.texte(30, 40, "Gras centré", taille=5, ancre="centre", gras=True)
    page.texte(30, 50, "Vertical", rotation=90, ancre="droite")
    document.page().texte(10, 10, "Deuxième page")
    return document


def test_pdf_valide_en_a3_paysage():
    octets = _document().octets()
    verifier_structure(octets)
    assert formats(octets) == [pytest.approx(A3_PAYSAGE, abs=0.01)] * 2
    assert A3_PAYSAGE == pytest.approx((420 * 72 / 25.4, 297 * 72 / 25.4))


def test_les_textes_accentues_se_relisent():
    assert textes(_document().octets()) == [
        "Coupe A–A : plancher à l’œil (Ø 76,1 × 3,6) 0,30 m², 8°",
        "Gras centré",
        "Vertical",
        "Deuxième page",
    ]


def test_un_caractere_hors_winansi_est_remplace_et_pas_perdu():
    document = Document()
    document.page().texte(0, 0, "a ≥ b → c")
    assert textes(document.octets()) == ["a >= b -> c"]


def test_identique_d_une_generation_a_l_autre_et_sans_metadonnees():
    octets = _document().octets()
    assert octets == _document().octets()
    for cle in (b"/Info", b"/CreationDate", b"/Producer", b"/Author", b"/ModDate"):
        assert cle not in octets


def test_largeur_texte_pour_centrer():
    assert largeur_texte("ii", 10) < largeur_texte("MM", 10)
    assert largeur_texte("0", 10) == pytest.approx(5.56)
    assert largeur_texte("0", 10, gras=True) > largeur_texte("0", 10)


def test_l_apercu_svg_dessine_la_page_en_millimetres_sur_l_a3():
    """L’aperçu d’une planche sur la page des plans (ticket #43) : la même page
    en SVG, au format A3 paysage, ses traits et ses textes."""
    import xml.etree.ElementTree as ET

    svg = _document().pages[0].svg()
    racine = ET.fromstring(svg)
    ns = "{http://www.w3.org/2000/svg}"
    assert racine.tag == f"{ns}svg"
    assert racine.get("viewBox") == "0 0 420 297"
    assert len(racine.findall(f".//{ns}path")) == 2
    assert [t.text for t in racine.findall(f".//{ns}text")] == [
        "Coupe A–A : plancher à l’œil (Ø 76,1 × 3,6) 0,30 m², 8°",
        "Gras centré",
        "Vertical",
    ]


def test_l_apercu_svg_retourne_l_axe_vertical_du_papier():
    """Le papier a son origine en bas à gauche, le SVG en haut à gauche."""
    document = Document()
    page = document.page()
    page.trait([(10, 10), (410, 287)])
    page.texte(30, 30, "a")
    svg = page.svg()
    assert 'd="M10 287L410 10"' in svg
    assert 'x="30" y="267"' in svg


def test_l_apercu_svg_est_identique_d_une_generation_a_l_autre():
    assert _document().pages[0].svg() == _document().pages[0].svg()
