"""Les produits réels du nettoyage et des cadres des portes, tenus à la main et
versionnés (plans/produits.csv, ticket #49).

Une ligne par référence de prix.csv que les guides citent (une porte Thyra a la
sienne dans alektor/portes.py) :

- **nature** : « acheté » (le produit se pose tel quel), « débité » (une matière
  à couper) ou « sur devis » (à faire fabriquer). La colonne **fabrication** dit
  alors ce qu’il faut couper, ou demander au devis ; comme les cotes, c’est un
  gabarit : {racleur_long} y est une cote du modèle (guides.Guide.cotes) ;
- **produit**, **vendeur**, **url** : ce qu’on achète et sa fiche. Un lien mène à
  la fiche du produit, jamais à un PDF ni à une recherche ;
- **cotes** : les dimensions utiles au montage, lues sur la fiche, séparées par
  « | » ; **a_mesurer** : celles que la fiche ne donne pas, à mesurer à
  réception, jamais inventées.

Le prix reste dans prix.csv : une seule source.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

PRODUITS = Path(__file__).resolve().parents[1] / "produits.csv"

COLONNES = ["reference", "nature", "produit", "vendeur", "url", "cotes", "a_mesurer",
            "fabrication"]
ACHETE, DEBITE, DEVIS = "acheté", "débité", "sur devis"
NATURES = (ACHETE, DEBITE, DEVIS)
_RECHERCHE = re.compile(r"/(search|recherche)\b|[?&](q|query|s|search|recherche)=", re.I)


class TableProduitsInvalide(ValueError):
    """Une ligne de la table des produits ne peut pas être lue."""


@dataclass(frozen=True)
class Produit:
    reference: str
    nature: str
    produit: str
    vendeur: str
    url: str  # vide pour un devis sans fiche
    cotes: tuple[str, ...]
    a_mesurer: tuple[str, ...]
    fabrication: str  # gabarit de la demande de devis


def _liste(texte: str) -> tuple[str, ...]:
    return tuple(x.strip() for x in texte.split("|") if x.strip())


def _defaut_du_lien(url: str) -> str | None:
    lien = urlparse(url)
    if lien.scheme != "https" or not lien.netloc:
        return f"lien « {url} » invalide (https)"
    if lien.path.lower().endswith(".pdf"):
        return "le lien mène à un PDF, pas à une fiche produit"
    if _RECHERCHE.search(url):
        return "le lien mène à une recherche, pas à une fiche produit"
    if lien.path in ("", "/") and not lien.query:
        return "le lien mène à une page d’accueil, pas à une fiche produit"
    return None


def _produit(n: int, ligne: dict[str, str]) -> Produit:
    champs = {c: (ligne[c] or "").strip() for c in COLONNES}

    def refus(quoi: str) -> TableProduitsInvalide:
        return TableProduitsInvalide(
            f"produits.csv, ligne {n} ({champs['reference'] or 'sans référence'}) : {quoi}")

    if not champs["reference"]:
        raise refus("référence vide")
    if champs["nature"] not in NATURES:
        raise refus(f"nature « {champs['nature']} » inconnue ({', '.join(NATURES)})")
    if not champs["produit"]:
        raise refus("produit vide")
    if champs["nature"] == DEVIS and not champs["fabrication"]:
        raise refus("fabrication vide : dire ce qu’il faut demander au devis")
    if champs["url"] or champs["nature"] != DEVIS:
        defaut = _defaut_du_lien(champs["url"])
        if defaut:
            raise refus(defaut)
        if not champs["vendeur"]:
            raise refus("vendeur vide")
    cotes, a_mesurer = _liste(champs["cotes"]), _liste(champs["a_mesurer"])
    if not cotes and not a_mesurer:
        raise refus("aucune des cotes utiles au montage, ni lue ni à mesurer")
    return Produit(champs["reference"], champs["nature"], champs["produit"], champs["vendeur"],
                   champs["url"], cotes, a_mesurer, champs["fabrication"])


def lire_produits(texte: str) -> dict[str, Produit]:
    """La table des produits, par référence. Refuse une ligne invalide ou une
    référence en double, en disant laquelle."""
    lecteur = csv.DictReader(io.StringIO(texte), delimiter=";")
    if lecteur.fieldnames != COLONNES:
        raise TableProduitsInvalide(
            f"produits.csv : colonnes attendues {';'.join(COLONNES)}, "
            f"lues {';'.join(lecteur.fieldnames or [])}")
    table: dict[str, Produit] = {}
    for n, ligne in enumerate(lecteur, start=2):
        produit = _produit(n, ligne)
        if produit.reference in table:
            raise TableProduitsInvalide(
                f"produits.csv, ligne {n} : référence {produit.reference} en double")
        table[produit.reference] = produit
    return table


def produits_versionnes() -> dict[str, Produit]:
    return lire_produits(PRODUITS.read_text("utf-8"))
