"""Les guides de montage du nettoyage (ticket #45) et de la pose des portes (ticket
#60), au format de la notice « Monter la porte » de Thyra, pour quelqu’un qui n’y
connaît rien.

Un guide monte un bloc (un groupe de la vue 3D, posé à une étape du chantier) en **étapes** (« Le fond »), chacune découpée en **sous-étapes**
d’une seule opération. Chaque sous-étape dit :

- une **image** cotée (alektor/image_guide.py), ses « Cotes de pose » numérotées
  écrites dessous, dans l’image ;
- les **consignes**, dans l’ordre : les outils à sortir, les gestes, puis ce qui
  dit que c’est bon ;
- les **pièces**, avec leur référence ;
- la **visserie** : par référence de plans/prix.csv, comptée par les mêmes
  règles que la liste chiffrée (la somme des sous-étapes est la ligne du
  chiffrage), ou fournie avec une pièce.

Une porte Thyra y est une seule pièce : on l’achète entière et on la monte avec sa
propre notice, à laquelle la sous-étape renvoie (`SousEtape.liens`).

Les quatre guides sont écrits dans alektor/guide_tapis.py (TAPIS),
alektor/guide_bacs.py (BACS), alektor/guide_lavage.py (LAVAGE) et
alektor/guide_portes.py (PORTES). Chacun sort
en JSON (lu par la page du site), en images SVG, en **notice PDF** à imprimer
(alektor/notice_pdf.py), et avec sa **liste d’achat** (CSV, aux colonnes de celle
de Thyra) : déterministes, régénérés avec les autres livrables et comparés par
la CI.
"""

from __future__ import annotations

import csv
import io
import json
import math
from collections import Counter

from alektor import etapes, notice_pdf, portes
from alektor.chiffrage import (OUTILS, SANS_PRIX, SUR_DEVIS, Chiffrage, euros, nombre, reference_debit,
                               unite_accordee)
from alektor.guide_bacs import BACS
from alektor.guide_lavage import LAVAGE
from alektor.guide_portes import PORTES
from alektor.guide_tapis import TAPIS
from alektor.image_guide import image
from alektor.modele import Modele
from alektor.notice import Guide, SousEtape, cotes_de_pose, pieces
from alektor.piece import Piece
from alektor.prix import table_versionnee
from alektor.produits import produits_versionnes

GUIDES = (TAPIS, BACS, LAVAGE, PORTES)


# --- Données -----------------------------------------------------------------


def etape(guide: Guide) -> etapes.Etape:
    return next(e for e in etapes.ETAPES if guide.bloc in e.groupes)


def par_etape(guide: Guide) -> list[tuple[str, list[int]]]:
    """Les étapes du guide, dans l’ordre : leur titre et le rang (depuis 1) de
    leurs sous-étapes dans `guide.sous_etapes`."""
    sortie: list[tuple[str, list[int]]] = []
    for rang, s in enumerate(guide.sous_etapes, start=1):
        if not sortie or sortie[-1][0] != s.partie:
            sortie.append((s.partie, []))
        sortie[-1][1].append(rang)
    return sortie


def vue_svg(guide: Guide, rang: int) -> str:
    """« guide-tapis-02-3.svg » : l’image de la troisième sous-étape de l’étape 2."""
    for numero, (_, rangs) in enumerate(par_etape(guide), start=1):
        if rang in rangs:
            return f"{guide.prefixe}-{numero:02d}-{rangs.index(rang) + 1}.svg"
    raise ValueError(f"{guide.prefixe} n’a pas de sous-étape {rang}")


def fichier_pdf(guide: Guide) -> str:
    return f"{guide.prefixe}.pdf"


def fichier_liste(guide: Guide) -> str:
    return f"{guide.prefixe}-pieces.csv"


def _minuscule(texte: str) -> str:
    """La première lettre en minuscule, sauf d’un sigle (« PE »)."""
    return texte if texte[1:2].isupper() else texte[:1].lower() + texte[1:]


def consignes(s: SousEtape, valeurs: dict[str, object]) -> list[str]:
    """Les outils à sortir, les gestes, puis ce qui dit que c’est bon."""
    bon = _minuscule(s.reglage.format(**valeurs))
    return [f"Outils : {', '.join(_minuscule(o) for o in s.outils)}.", *(c.format(**valeurs) for c in s.consignes),
            f"C’est bon quand : {bon}"]


def _a_acheter(modele: Modele, noms: tuple[str, ...]) -> Counter:
    """Ces pièces comme on les achète, (désignation, section, référence) et leur
    nombre : une porte Thyra entière compte pour une."""
    entieres = {x.nom: (x.nom, x.section, portes.reference(x.porte.prereglage)) for x in modele.portes}

    def cle(p: Piece):
        return entieres[p.kit] if p.kit else (p.designation, p.section, reference_debit(p))

    trouvees = pieces(modele, noms)
    sortie = Counter(cle(p) for p in trouvees)
    return Counter({c: 1 if c in entieres.values() else n for c, n in sortie.items()})


def donnees(modele: Modele, guide: Guide) -> dict:
    """Le guide tel que la page du site et la notice PDF le lisent."""
    valeurs = {"etape": etape(guide).nom, **guide.cotes(modele)}
    bloc = modele.groupe(guide.bloc)
    prix = table_versionnee()

    def sous_etape(numero: int, rang: int) -> dict:
        s = guide.sous_etapes[rang - 1]
        siennes = _a_acheter(modele, s.pieces)
        suivre = {"liens": [{"texte": t, "url": u} for t, u in s.liens]} if s.liens else {}
        return {
            "numero": numero,
            "image": vue_svg(guide, rang),
            "titre": s.titre,
            "consignes": consignes(s, valeurs),
            **suivre,
            "cotes": [l.texte for l in cotes_de_pose(s.detail(modele))],
            "pieces": [{"designation": d, "section": section, "quantite": q, "references": [r]}
                       for (d, section, r), q in siennes.items()],
            "quincaillerie": [{"designation": q.article,
                               "article": prix[q.reference].article if q.reference else q.article,
                               "reference": q.reference or "", "fournie_avec": q.fournie_avec,
                               "quantite": math.ceil(round(q.compte(bloc), 6)),
                               "mesure": prix[q.reference].mesure if q.reference else "u"}
                              for q in s.quincaillerie if q.compte(bloc) > 0],
        }

    e = etape(guide)
    return {
        "bloc": guide.bloc,
        "titre": guide.titre,
        "etape_du_chantier": {"numero": e.numero, "nom": e.nom},
        "introduction": guide.introduction.format(**valeurs),
        "pdf": fichier_pdf(guide),
        "liste": fichier_liste(guide),
        "etapes": [{"numero": n, "titre": titre,
                    "sous_etapes": [sous_etape(k, rang) for k, rang in enumerate(rangs, start=1)]}
                   for n, (titre, rangs) in enumerate(par_etape(guide), start=1)],
    }


# Ce qu’une sous-étape demande sous « Outils » et qui ne s’achète pas.
SANS_ACHAT = frozenset({"À la main, sans clé", "Une deuxième personne"})
OUTILS_DE_THYRA = "Ceux de la notice de Thyra"  # une ligne chiffrée, au prix de leur liste

# --- Liste d’achat ---------------------------------------------------------------

PIECES, QUINCAILLERIE, OUTILLAGE = "Pièces", "Quincaillerie", "Outillage"
# Les colonnes de la liste d’achat de Thyra, puis ce que dit la fiche d’une pièce.
COLONNES_LISTE = [
    "categorie", "groupe", "designation", "section", "materiau", "longueur_mm", "quantite", "mesure",
    "besoin", "reference", "article", "quantite_achat", "unite_achat", "prix_unitaire_eur", "montant_eur",
    "date_releve", "type_fournisseur", "lien", "signalement", "cotes", "a_mesurer", "fabrication"]


def _cotes_de_la_porte(posee: portes.PortePosee) -> tuple[str, ...]:
    """Les cotes utiles à la pose, lues dans la fiche d’intégration de Thyra."""
    f = posee.porte.fiche
    p, (a, b) = f["passage"], (f["encombrement"]["fermee"][f"z_{bout}_mm"] for bout in ("min", "max"))
    return (f"passage de {p['largeur_mm']} × {p['hauteur_mm']} mm",
            f"cadre de {f['cadre']['longueur_mm']} mm de long", f"{round(b - a)} mm de haut, boîtier compris",
            f"{nombre(f['masse_kg'])} kg".replace(".", ","))


def liste_achat(modele: Modele, guide: Guide, chiffrage: Chiffrage) -> str:
    """Tout ce qu’il faut acheter pour le bloc, séparateur « ; » : ses pièces et
    sa quincaillerie, au prix et au lien de leur produit, l’outillage que nomment
    ses sous-étapes (sans prix : on l’a souvent déjà ; celui de Thyra, d’un bloc, au
    prix de sa liste), les sous-totaux et le total, outillage non compris."""
    valeurs = guide.cotes(modele)
    produits = produits_versionnes()
    entieres = {x.nom: x for x in modele.portes}
    sortie = io.StringIO()
    ecrivain = csv.DictWriter(sortie, COLONNES_LISTE, delimiter=";", lineterminator="\n", restval="")
    ecrivain.writeheader()

    def sans_separateur(texte: str) -> str:  # le site lit un CSV sans guillemets
        return texte.replace(" ; ", ", ").replace(";", ",").replace('"', "″")

    def ecrire(**champs):
        ecrivain.writerow({c: sans_separateur(str(v)) for c, v in champs.items()})

    lignes = [l for l in chiffrage.lignes if l.groupe == guide.bloc and l.categorie != OUTILS]
    sous_totaux = {}
    for categorie, siennes in ((PIECES, [l for l in lignes if l.longueur_mm is not None]),
                               (QUINCAILLERIE, [l for l in lignes if l.longueur_mm is None])):
        for l in siennes:
            a, produit = l.article, produits.get(l.reference)
            lien = produit.url if produit else l.lien
            porte = entieres.get(l.designation)
            vendeur = produit.vendeur if produit else "Thyra, pièce par pièce" if porte else ""
            cotes = produit.cotes if produit else _cotes_de_la_porte(porte) if porte else ()
            ecrire(categorie=categorie, groupe=l.groupe, designation=l.designation, section=l.section,
                   materiau=l.materiau, longueur_mm="" if l.longueur_mm is None else l.longueur_mm,
                   quantite=l.quantite, mesure=l.mesure, besoin=nombre(l.besoin, 0 if l.mesure == "u" else 2),
                   reference=l.reference, article=a.article if a else "", quantite_achat=nombre(l.quantite_achat),
                   unite_achat=unite_accordee(a.unite_achat, l.quantite_achat) if a else "",
                   prix_unitaire_eur=euros(a.prix_unitaire) if a else "",
                   montant_eur=SANS_PRIX if l.montant is None else euros(l.montant),
                   date_releve=a.date_releve.isoformat() if a else "",
                   type_fournisseur=vendeur, lien=lien,
                   signalement=SUR_DEVIS if l.sur_devis else ("" if lien else "sans lien"),
                   cotes=", ".join(c.format(**valeurs) for c in cotes),
                   a_mesurer=", ".join(c.format(**valeurs) for c in produit.a_mesurer) if produit else "",
                   fabrication=produit.fabrication.format(**valeurs) if produit else "")
        sous_totaux[categorie] = round(sum(l.montant or 0 for l in siennes), 2)
    outils: dict[str, list[str]] = {}
    for n, (_, rangs) in enumerate(par_etape(guide), start=1):
        for k, rang in enumerate(rangs, start=1):
            for outil in guide.sous_etapes[rang - 1].outils:
                if outil not in SANS_ACHAT:
                    outils.setdefault(outil, []).append(f"{n}.{k}")
    chiffres = {OUTILS_DE_THYRA: l for l in chiffrage.lignes
                if l.groupe == guide.bloc and l.reference == portes.OUTILLAGE}
    for outil, ou in outils.items():
        prix = {}
        if outil in chiffres:
            l = chiffres[outil]
            prix = dict(reference=l.reference, quantite_achat=nombre(l.quantite_achat),
                        prix_unitaire_eur=euros(l.article.prix_unitaire), montant_eur=euros(l.montant),
                        date_releve=l.article.date_releve.isoformat(), lien=l.lien)
            outil = f"{l.article.article}, {euros(l.montant)} €"
        ecrire(categorie=OUTILLAGE, groupe=guide.bloc, article=outil,
               designation=("Sous-étape " if len(ou) == 1 else "Sous-étapes ") + ", ".join(ou), **prix)
    for categorie, montant in sous_totaux.items():
        ecrire(categorie="Sous-total", designation=categorie, montant_eur=euros(montant))
    manquants = sum(l.montant is None for l in lignes)
    ecrire(categorie="Total", designation=f"Total partiel ({manquants} {SANS_PRIX})" if manquants else "Total",
           montant_eur=euros(sum(sous_totaux.values())),
           date_releve=min(l.article.date_releve for l in lignes if l.article).isoformat())
    return sortie.getvalue()


# --- Vues --------------------------------------------------------------------


def svg(modele: Modele, guide: Guide, rang: int) -> str:
    return image(modele, guide, rang).svg


def svgs(modele: Modele, guide: Guide) -> dict[str, str]:
    return {vue_svg(guide, i): svg(modele, guide, i)
            for i in range(1, len(guide.sous_etapes) + 1)}


def livrables(modele: Modele, chiffrage: Chiffrage) -> tuple[dict[str, str], dict[str, bytes]]:
    """De chaque guide : le JSON, les images et la liste d’achat ; puis la notice
    PDF, à écrire avec les livrables."""
    textes: dict[str, str] = {}
    binaires: dict[str, bytes] = {}
    for guide in GUIDES:
        contenu, images = donnees(modele, guide), svgs(modele, guide)
        textes[guide.fichier] = json.dumps(contenu, ensure_ascii=False, indent=2) + "\n"
        textes[fichier_liste(guide)] = liste_achat(modele, guide, chiffrage)
        textes.update(images)
        binaires[fichier_pdf(guide)] = notice_pdf.notice_pdf(contenu, images).octets()
    return textes, binaires
