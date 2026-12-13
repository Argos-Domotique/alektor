from alektor import guides
from alektor.illustrations import ILLUSTRATIONS
from alektor.livrables import ecrire_livrables
from alektor.planches import APERCUS, PLANCHES
from parametres import Parametres


def test_ecrit_la_vue_3d_la_liste_des_pieces_et_les_plans(tmp_path):
    ecrits = ecrire_livrables(Parametres(), tmp_path / "plans")
    noms = sorted(["abri-preau.glb", "pieces.csv", "pieces-chiffrees.csv",
                   "reservations.csv", "catalogue.glb", "catalogue.csv", *PLANCHES, *APERCUS.values(),
                   *(i.fichier for i in ILLUSTRATIONS),
                   *(f for g in guides.GUIDES
                     for f in (g.fichier, guides.fichier_liste(g), guides.fichier_pdf(g))),
                   *(guides.vue_svg(g, n) for g in guides.GUIDES
                     for n in range(1, len(g.sous_etapes) + 1))])
    assert sorted(f.name for f in ecrits) == noms
    assert sorted(f.name for f in (tmp_path / "plans").iterdir()) == noms
    assert (tmp_path / "plans" / "pieces.csv").read_text("utf-8").startswith("groupe;")
    chiffree = (tmp_path / "plans" / "pieces-chiffrees.csv").read_text("utf-8")
    assert chiffree.startswith("categorie;")
    assert chiffree.splitlines()[-1].startswith("Total;")
    assert (tmp_path / "plans" / "abri-preau.glb").read_bytes().startswith(b"glTF")
    assert (tmp_path / "plans" / "catalogue.glb").read_bytes().startswith(b"glTF")
    assert (tmp_path / "plans" / "catalogue.csv").read_text("utf-8").startswith("reference;")
    for nom in PLANCHES:
        assert (tmp_path / "plans" / nom).read_bytes().startswith(b"%PDF-1.4")
    for nom, apercu in APERCUS.items():
        assert nom in PLANCHES
        assert (tmp_path / "plans" / apercu).read_text("utf-8").startswith("<svg ")
