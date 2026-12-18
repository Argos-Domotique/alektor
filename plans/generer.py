"""Régénère tous les livrables des plans depuis parametres.py.

    freecadcmd plans/generer.py

Écrit dans docs-site/static/plans/ (publié avec la documentation) : la vue 3D
glTF binaire (.glb), la liste des pièces et le tableau des Réservations en CSV, le catalogue
de quincaillerie (.glb et résumé CSV), les plans PDF A3 (construction et déclaration préalable), les dessins SVG des pièces retenues du nettoyage et les guides de montage du nettoyage et des portes (JSON et vues SVG). Ces fichiers sont commités ; la CI relance ce
script et échoue s’ils ne correspondent plus au modèle.

freecadcmd importe ce fichier comme un module (pas en __main__) et rend 0 même
sur une exception : on sort donc explicitement avec un code d’erreur.
"""

import os
import sys
import traceback
from pathlib import Path

ICI = Path(__file__).resolve().parent
SORTIE = ICI.parent / "docs-site" / "static" / "plans"

sys.path.insert(0, str(ICI))


def main() -> int:
    from alektor.livrables import ecrire_livrables
    from parametres import Parametres, ParametreHorsLimites

    try:
        parametres = Parametres()
    except ParametreHorsLimites as erreur:
        sys.stderr.write(f"parametres.py : {erreur}\n")
        return 2
    for chemin in ecrire_livrables(parametres, SORTIE):
        sys.stderr.write(f"écrit {chemin.relative_to(ICI.parent)}\n")
    return 0


try:
    code = main()
except Exception:
    traceback.print_exc()
    code = 1
sys.stderr.flush()
sys.stdout.flush()
os._exit(code)
