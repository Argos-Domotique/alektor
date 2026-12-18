"""Les Situations des portes : l’état voulu des trois ensemble, selon le tableau des
portes de docs/contexte.md (spec `choix-portes`, ticket #57).

L’export les écrit dans les extras de la scène du .glb, avec la course de chaque
vantail : le modèle dessine les portes fermées, la vue 3D déplace les pièces
nommées ici. Rien d’une porte ne bouge en dehors de ces pièces.
"""

from __future__ import annotations

from alektor import portes
from alektor.modele import Modele
from alektor.scenario import point_glb

POULES, PARC_A, PARC_B = portes.POULES, portes.trappe("Parc A"), portes.trappe("Parc B")

NUIT, CONFINEMENT = "Nuit", "Confinement"
# La Situation du jour où ce Parc est ouvert.
JOUR_DE_PARC = {"Parc A": "Jour parc A", "Parc B": "Jour parc B"}

# Les portes ouvertes dans chaque Situation, les autres sont fermées. Un seul Parc
# à la fois : le Parc A les semaines paires, le Parc B les impaires.
SITUATIONS = {
    NUIT: (),
    CONFINEMENT: (POULES,),
    JOUR_DE_PARC["Parc A"]: (POULES, PARC_A),
    JOUR_DE_PARC["Parc B"]: (POULES, PARC_B),
}


def situations(modele: Modele) -> dict:
    """Ce que la vue 3D lit : par porte, les pièces qui suivent son vantail et leur
    course de fermé à ouvert (repère du .glb, mètres) ; puis les Situations."""
    return {
        "vantaux": [{"porte": porte.nom, "course": point_glb(*porte.course()),
                     "pieces": porte.pieces_du_vantail()} for porte in modele.portes],
        "situations": [{"nom": nom, "ouvertes": list(ouvertes)}
                       for nom, ouvertes in SITUATIONS.items()],
    }
