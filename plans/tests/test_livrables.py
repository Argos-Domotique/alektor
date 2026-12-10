from alektor.livrables import ecrire_livrables
from alektor.planches import PLANCHES
from parametres import Parametres


def test_ecrit_la_vue_3d_la_liste_des_pieces_et_les_plans(tmp_path):
    ecrits = ecrire_livrables(Parametres(), tmp_path / "plans")
    noms = sorted(["abri-preau.gltf", "pieces.csv", "reservations.csv", *PLANCHES])
    assert sorted(f.name for f in ecrits) == noms
    assert sorted(f.name for f in (tmp_path / "plans").iterdir()) == noms
    assert (tmp_path / "plans" / "pieces.csv").read_text("utf-8").startswith("groupe;")
    for nom in PLANCHES:
        assert (tmp_path / "plans" / nom).read_bytes().startswith(b"%PDF-1.4")
