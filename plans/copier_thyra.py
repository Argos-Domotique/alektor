"""Copie la porte Thyra dans plans/thyra/, depuis un commit précis de son dépôt.

    freecadcmd plans/copier_thyra.py --pass <SHA>

Lancé à la main, jamais par la génération des plans ni par la CI. Il télécharge
ce commit (git, réseau), construit la porte avec le modèle de Thyra dans chaque
taille, et écrit par taille :

- porte-<taille>.brep : la forme de chaque pièce visible, porte fermée et
  rangée à droite, dans l’ordre des pièces du JSON ;
- porte-<taille>.json : le commit, la course du vantail, les pièces (nom,
  groupe, désignation, matériau, section, longueur, et si elle suit le vantail)
  et la fiche d’intégration telle que Thyra la publie à ce commit.

VISIBLES et ECARTEES classent chaque pièce de Thyra par son nom, sans son
numéro : un nom nouveau est refusé, à ranger ici dans l’une ou l’autre.

Comme generer.py, freecadcmd importe ce fichier comme un module et rend 0 même
sur une exception : on sort explicitement avec un code d’erreur.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

DEPOT_THYRA = "https://github.com/Argos-Domotique/thyra.git"
SORTIE = Path(__file__).resolve().parent / "thyra"

# Ce que la copie garde : ce qu’on voit de la porte, et le moteur.
VISIBLES = frozenset({
    "Montant", "U du haut", "Couvre-joint", "Patin PEHD", "Cornière de la fente basse",
    "Équerre du U", "Équerre de la cornière avant", "Équerre de la cornière arrière",
    "Vantail", "Crémaillère", "Boudin EPDM", "Aimant",
    "Capot", "Cloison arrière", "Équerre de la cloison",
    "Boîte étanche", "Couvercle", "Support du boîtier", "Presse-étoupe câble",
    "Presse-étoupe capteurs", "Presse-étoupe du levier",
    "Levier de débrayage", "Axe du levier", "Moyeu du levier", "Ressort du levier",
    "Patte du ressort",
    "Moteur",
})
# Ce qu’elle laisse à Thyra, hors du groupe Électronique (écarté en entier).
GROUPE_ELECTRONIQUE = "Électronique"
ECARTEES = frozenset({
    # Cachées dans le boîtier ou sous le capot.
    "Joint à lèvre", "Mousse du joint", "Bague d’arrêt", "Manivelle", "Moyeu de la manivelle",
    "Platine moteur", "Berceau du moteur", "Accouplement", "Arbre", "Pignon",
    # De l’électronique, et les pattes qui ne portent qu’elle.
    "Bouton local", "LED tricolore", "Capteur reed fermée", "Capteur reed ouverte",
    "Patte du capteur fermée", "Patte du capteur ouverte",
})


class CopieImpossible(ValueError):
    """La copie demandée ne peut pas être faite."""


def lire_sha(arguments: list[str]) -> str:
    """Le SHA donné après --pass : complet, pour désigner un seul commit."""
    apres = arguments[arguments.index("--pass") + 1:] if "--pass" in arguments else []
    if len(apres) != 1 or not re.fullmatch(r"[0-9a-f]{40}", apres[0]):
        raise CopieImpossible(
            "donne le SHA complet (40 caractères) d’un commit de Thyra : "
            "freecadcmd plans/copier_thyra.py --pass <SHA>")
    return apres[0]


def est_visible(piece) -> bool:
    nom = re.sub(r" \d+$", "", piece.nom)
    if piece.groupe == GROUPE_ELECTRONIQUE or nom in ECARTEES:
        return False
    if nom not in VISIBLES:
        raise CopieImpossible(
            f"« {nom} » (groupe {piece.groupe}) est nouvelle dans Thyra : "
            "range-la dans VISIBLES ou ECARTEES (plans/copier_thyra.py)")
    return True


def telecharger(sha: str, dossier: Path) -> None:
    def git(*commande):
        subprocess.run(["git", "-C", str(dossier), *commande], check=True)

    git("init", "--quiet")
    git("fetch", "--quiet", "--depth", "1", DEPOT_THYRA, sha)
    git("checkout", "--quiet", "FETCH_HEAD")


def copier(sha: str, depot: Path, sortie: Path) -> list[Path]:
    # « parametres » et « porte » sont ceux de Thyra : rien d’alektor ici.
    sys.path.insert(0, str(depot / "modele"))
    import Part
    from parametres import PREREGLAGES
    from porte.modele import construire

    sortie.mkdir(exist_ok=True)
    ecrits = []
    for prereglage, parametres in PREREGLAGES.items():
        taille = prereglage.replace(" × ", "x")
        fermee = construire(parametres)
        if fermee.parametres.cote_rangement != "droite":
            raise CopieImpossible(f"{prereglage} : la copie attend une porte rangée à droite")
        pieces = [p for p in fermee.pieces if est_visible(p)]
        positions = {p.nom: p.position for p in construire(parametres, "ouverte").pieces}
        for p in pieces:
            course = fermee.course if p.nom in fermee.mobiles else 0
            if abs((positions[p.nom] - p.position).x - course) > 0.01:
                raise CopieImpossible(f"{p.nom} : ne suit pas la course annoncée par Thyra")
        fiche = depot / "docs-site" / "static" / "porte" / f"integration-{taille}.json"
        contenu = {
            "depot": DEPOT_THYRA.removesuffix(".git"),
            "commit": sha,
            "course_mm": round(fermee.course, 3),
            "pieces": [{
                "nom": p.nom,
                "groupe": p.groupe,
                "designation": p.designation,
                "materiau": p.materiau,
                "section": p.section,
                "longueur_mm": p.longueur_mm,
                "suit_le_vantail": p.nom in fermee.mobiles,
            } for p in pieces],
            "fiche": json.loads(fiche.read_text("utf-8")),
        }
        base = sortie / f"porte-{taille}"
        base.with_suffix(".json").write_text(
            json.dumps(contenu, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        Part.makeCompound([p.forme for p in pieces]).exportBrep(str(base.with_suffix(".brep")))
        ecrits += [base.with_suffix(".json"), base.with_suffix(".brep")]
    return ecrits


def main() -> int:
    sys.dont_write_bytecode = True
    try:
        sha = lire_sha(sys.argv)
        with tempfile.TemporaryDirectory() as dossier:
            telecharger(sha, Path(dossier))
            ecrits = copier(sha, Path(dossier), SORTIE)
    except CopieImpossible as erreur:
        sys.stderr.write(f"copier_thyra.py : {erreur}\n")
        return 2
    for chemin in ecrits:
        sys.stderr.write(f"écrit {chemin.relative_to(SORTIE.parent.parent)}\n")
    return 0


# Importé par les tests, il ne fait rien ; freecadcmd l’importe aussi, mais le
# cite dans ses arguments.
if any(Path(a).name == Path(__file__).name for a in sys.argv):
    try:
        code = main()
    except Exception:
        traceback.print_exc()
        code = 1
    sys.stderr.flush()
    sys.stdout.flush()
    os._exit(code)
