from alektor.livrables import ecrire_livrables
from parametres import Parametres


def test_ecrit_la_vue_3d_et_la_liste_des_pieces(tmp_path):
    ecrits = ecrire_livrables(Parametres(), tmp_path / "plans")
    noms = ["abri-preau.gltf", "pieces.csv", "reservations.csv"]
    assert sorted(f.name for f in ecrits) == noms
    assert sorted(f.name for f in (tmp_path / "plans").iterdir()) == noms
    assert (tmp_path / "plans" / "pieces.csv").read_text("utf-8").startswith("groupe;")
