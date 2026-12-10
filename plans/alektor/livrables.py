"""Écrit les livrables du modèle dans un dossier."""

from __future__ import annotations

from pathlib import Path

from alektor.export import csv_pieces, gltf
from alektor.modele import construire
from parametres import Parametres


def ecrire_livrables(parametres: Parametres, dossier: Path) -> list[Path]:
    modele = construire(parametres)
    dossier.mkdir(parents=True, exist_ok=True)
    sorties = {
        "abri-preau.gltf": gltf(modele),
        "pieces.csv": csv_pieces(modele),
    }
    ecrits = []
    for nom, contenu in sorties.items():
        chemin = dossier / nom
        chemin.write_text(contenu, encoding="utf-8", newline="\n")
        ecrits.append(chemin)
    return ecrits
