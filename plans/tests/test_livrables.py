from alektor.livrables import ecrire_livrables
from parametres import Parametres


def test_ecrit_la_vue_3d_et_la_liste_des_pieces(tmp_path):
    ecrits = ecrire_livrables(Parametres(), tmp_path / "plans")
    assert sorted(f.name for f in ecrits) == ["abri-preau.gltf", "pieces.csv"]
    assert sorted(f.name for f in (tmp_path / "plans").iterdir()) == [
        "abri-preau.gltf", "pieces.csv",
    ]
    assert (tmp_path / "plans" / "pieces.csv").read_text("utf-8").startswith("groupe;")
