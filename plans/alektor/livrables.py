"""Écrit les livrables du modèle dans un dossier : vue 3D, listes CSV (liste
brute, liste chiffrée au prix de plans/prix.csv, Réservations), catalogue de
quincaillerie (.glb et résumé CSV), plans PDF A3 et leurs aperçus SVG,
dessins SVG des pièces retenues du nettoyage, et guides de montage des portes et du
nettoyage (JSON, images SVG, listes d’achat CSV et notices PDF)."""

from __future__ import annotations

from pathlib import Path

from alektor import catalogue, guides, illustrations
from alektor.chiffrage import chiffrer, csv_chiffrage
from alektor.export import csv_pieces, csv_reservations, glb
from alektor.modele import construire
from alektor.planches import planches_et_apercus
from alektor.prix import Article, table_versionnee
from parametres import Parametres


def ecrire_livrables(parametres: Parametres, dossier: Path,
                     prix: dict[str, Article] | None = None) -> list[Path]:
    modele = construire(parametres)
    prix = table_versionnee() if prix is None else prix
    dossier.mkdir(parents=True, exist_ok=True)
    chiffrage = chiffrer(modele, prix)
    pdf, apercus = planches_et_apercus(modele)
    textes_guides, notices = guides.livrables(modele, chiffrage)
    sorties = {
        "pieces.csv": csv_pieces(modele),
        "pieces-chiffrees.csv": csv_chiffrage(chiffrage),
        "reservations.csv": csv_reservations(modele),
        "catalogue.csv": catalogue.csv_catalogue(chiffrage),
        **illustrations.svgs(modele),
        **textes_guides,
        **apercus,
    }
    binaires = {"abri-preau.glb": glb(modele), "catalogue.glb": catalogue.glb(chiffrage),
                **pdf, **notices}
    ecrits = []
    for nom, contenu in sorties.items():
        chemin = dossier / nom
        chemin.write_text(contenu, encoding="utf-8", newline="\n")
        ecrits.append(chemin)
    for nom, octets in binaires.items():
        chemin = dossier / nom
        chemin.write_bytes(octets)
        ecrits.append(chemin)
    return ecrits
