"""Les guides de montage du nettoyage (ticket #45), à la manière d’une notice de
meuble en kit, pour quelqu’un qui n’y connaît rien.

Un guide monte un bloc du nettoyage (un groupe de la vue 3D, posé à une étape
du chantier) en **sous-étapes** numérotées, dans l’ordre du montage. Chaque
sous-étape dit :

- les **pièces** qu’elle pose (ou, pour un réglage, celles qu’elle règle), avec
  leur **repère**, le numéro de leur désignation dans la liste des pièces du
  bloc ;
- la **quincaillerie** : par référence de plans/prix.csv, comptée par les
  mêmes règles que la liste chiffrée (la somme des sous-étapes est la ligne
  du chiffrage), ou fournie avec une pièce ;
- les **outils**, les **consignes** dans l’ordre, et le **réglage** qui dit
  quand c’est bon ;
- une **image** (tickets #50 à #52) : une vue cotée avec sa visserie, son gros
  plan et sa vignette « Déjà monté » (alektor/image_guide.py), dont un tableau
  reprend les cotes ; ce que la sous-étape travaille en orange, ce qui est déjà
  posé en gris, et un repère numéroté relié à chaque pièce posée.

Ce format (alektor/notice.py) est celui des trois blocs du nettoyage : le Tapis
et les bacs de rétention (TAPIS, écrit dans alektor/guide_tapis.py), les Bacs à
fientes et le filtre de la console (BACS, écrit dans alektor/guide_bacs.py) et
le Lavage (LAVAGE, écrit dans alektor/guide_lavage.py : la nourrice dans son
coffret, les lignes et les buses). Les guides s’écrivent en JSON (lu par la page
du site) et en SVG, déterministes, régénérés avec les autres livrables et
comparés par la CI : ils se fusionneront dans le guide complet de la
construction (`guide-montage`).
"""

from __future__ import annotations

import json
import math
from collections import Counter

from alektor import etapes
from alektor.chiffrage import reference_debit
from alektor.guide_bacs import BACS
from alektor.guide_lavage import LAVAGE
from alektor.guide_tapis import TAPIS
from alektor.image_guide import image
from alektor.modele import Modele
from alektor.notice import Detail, Guide, SousEtape, mm, pieces
from alektor.prix import table_versionnee
from alektor.produits import A_MESURER, Produit, produits_versionnes

GUIDES = (TAPIS, BACS, LAVAGE)


# --- Données -----------------------------------------------------------------


def etape(guide: Guide) -> etapes.Etape:
    return next(e for e in etapes.ETAPES if guide.bloc in e.groupes)


def reperes(modele: Modele, guide: Guide) -> dict[str, int]:
    """Le repère de chaque désignation : son rang de première apparition dans les
    sous-étapes."""
    ordre: dict[str, int] = {}
    for s in guide.sous_etapes:
        for p in pieces(modele, s.pieces):
            ordre.setdefault(p.designation, len(ordre) + 1)
    return ordre


def reperes_quincaillerie(guide: Guide) -> dict[str, str]:
    """Le repère de chaque référence de quincaillerie : une lettre, dans
    l’ordre de première apparition (les pièces ont les chiffres)."""
    ordre: dict[str, str] = {}
    for s in guide.sous_etapes:
        for q in s.quincaillerie:
            if q.reference:
                ordre.setdefault(q.reference, chr(ord("A") + len(ordre)))
    return ordre


def fiche(produit: Produit, article, cotes_piece: dict[str, object]) -> dict:
    """Ce que la page dit du produit réel : son nom, sa fiche, ses cotes de
    montage, son prix, ou ce qu’il faut demander au devis."""
    return {
        "nature": produit.nature,
        "produit": produit.produit,
        "vendeur": produit.vendeur,
        "url": produit.url,
        "cotes": [c.format(**cotes_piece) for c in produit.cotes],
        "a_mesurer": [f"{c.format(**cotes_piece)} : {A_MESURER}" for c in produit.a_mesurer],
        "fabrication": produit.fabrication.format(**cotes_piece),
        "prix": {"montant_eur": article.prix_unitaire, "unite": article.unite_achat,
                 "date": article.date_releve.isoformat(), "sur_devis": article.type_fournisseur == "sur devis"},
    }


def vue_svg(guide: Guide, numero: int) -> str:
    return f"{guide.prefixe}-{numero:02d}.svg"


def tableau(detail: Detail) -> list[dict]:
    """Les cotes de l’image, une ligne chacune : ce qu’on mesure, d’où, combien."""
    lignes = [{"objet": c.objet, "quoi": c.quoi, "valeur": f"{mm(c.valeur)}\u00a0mm"} for c in detail.cotes]
    for t in detail.trous:
        combien = f"{len(t.centres)} trous, " if len(t.centres) > 1 else ""
        lignes.append({"objet": t.objet, "quoi": "diamètre et profondeur",
                       "valeur": f"{combien}Ø\u00a0{mm(t.diametre)}\u00a0mm, {t.profondeur}"})
        lignes += [{"objet": t.objet, "quoi": c.quoi, "valeur": f"{mm(c.valeur)}\u00a0mm"} for c in t.cotes]
    return lignes


def trous(detail: Detail) -> list[dict]:
    return [{"objet": t.objet, "piece": t.piece, "diametre_mm": t.diametre, "nombre": len(t.centres),
             "profondeur": t.profondeur,
             "positions": [{"depuis": c.quoi, "valeur": f"{mm(c.valeur)}\u00a0mm"} for c in t.positions],
             "entraxes": [f"{mm(c.valeur)}\u00a0mm" for c in t.pas]} for t in detail.trous]


def detaille(s: SousEtape, modele: Modele) -> dict:
    """Son chapitre, son opération, ses cotes et ses trous (ticket #50)."""
    detail = s.detail(modele)
    return {"partie": s.partie, "operation": s.operation, "cotes": tableau(detail), "trous": trous(detail)}


def donnees(modele: Modele, guide: Guide) -> dict:
    """Le guide tel que la page du site le lit."""
    numeros = reperes(modele, guide)
    valeurs = {"etape": etape(guide).nom, **guide.cotes(modele)}
    bloc = modele.groupe(guide.bloc)
    prix, produits = table_versionnee(), produits_versionnes()
    lettres = reperes_quincaillerie(guide)
    liste = []
    for designation, numero in numeros.items():
        siennes = [p for p in bloc if p.designation == designation]
        variantes = Counter((p.section, p.longueur_mm) for p in siennes)
        reference = reference_debit(siennes[0])
        liste.append({
            "repere": numero,
            "designation": designation,
            "quantite": sum(variantes.values()),
            "dimensions": [{"section": s, "longueur_mm": l, "quantite": q}
                           for (s, l), q in sorted(variantes.items(), key=lambda v: (v[0][0], -v[0][1]))],
            "reference": reference,
            "fiche": fiche(produits[reference], prix[reference], valeurs),
        })
    sous_etapes = []
    for i, s in enumerate(guide.sous_etapes, start=1):
        comptes = Counter(p.designation for p in pieces(modele, s.pieces))
        montrees = {p.designation for p in pieces(modele, s.vue.montrees)}
        sous_etapes.append({
            "numero": i,
            "titre": s.titre,
            "pose": s.pose,
            "pieces": [{"repere": numeros[d], "designation": d, "quantite": q}
                       for d, q in sorted(comptes.items(), key=lambda c: numeros[c[0]])],
            "quincaillerie": [{"article": q.article, "reference": q.reference or "",
                               "repere": lettres.get(q.reference, ""),
                               "fournie_avec": q.fournie_avec,
                               "quantite": math.ceil(round(q.compte(bloc), 6)),
                               "fiche": fiche(produits[q.reference], prix[q.reference], valeurs)
                               if q.reference else None}
                              for q in s.quincaillerie if q.compte(bloc) > 0],
            "outils": list(s.outils),
            "consignes": [c.format(**valeurs) for c in s.consignes],
            "reglage": s.reglage.format(**valeurs),
            "vue": f"/plans/{vue_svg(guide, i)}",
            "reperes": sorted(numeros[d] for d in montrees),
            **detaille(s, modele),
        })
    e = etape(guide)
    return {
        "bloc": guide.bloc,
        "titre": guide.titre,
        "etape": {"numero": e.numero, "nom": e.nom},
        "introduction": guide.introduction.format(**valeurs),
        "pieces": liste,
        "quincaillerie": [
            {"repere": lettre, "reference": reference, "article": prix[reference].article,
             "quantite": sum(q["quantite"] for s in sous_etapes for q in s["quincaillerie"]
                             if q["reference"] == reference),
             "fiche": fiche(produits[reference], prix[reference], valeurs)}
            for reference, lettre in lettres.items()],
        "sous_etapes": sous_etapes,
    }


# --- Vues --------------------------------------------------------------------


def svg(modele: Modele, guide: Guide, numero: int) -> str:
    return image(modele, guide, numero, reperes(modele, guide)).svg


def svgs(modele: Modele, guide: Guide) -> dict[str, str]:
    return {vue_svg(guide, i): svg(modele, guide, i)
            for i in range(1, len(guide.sous_etapes) + 1)}


def livrables(modele: Modele) -> dict[str, str]:
    """Le JSON et les vues de chaque guide, à écrire avec les livrables."""
    sorties: dict[str, str] = {}
    for guide in GUIDES:
        sorties[guide.fichier] = json.dumps(donnees(modele, guide), ensure_ascii=False,
                                            indent=2) + "\n"
        sorties.update(svgs(modele, guide))
    return sorties
