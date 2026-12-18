import csv
import dataclasses
import io
import math
from collections import Counter, defaultdict

import pytest

from alektor.chiffrage import (
    CHUTES, DEBIT, NETTOYAGE, OUTILS, PORTES, QUINCAILLERIE, RUBRIQUES, SUR_DEVIS, chiffrer,
    csv_chiffrage,
)
from alektor import nettoyage
from alektor.export import csv_pieces
from alektor.modele import construire
from alektor.prix import table_versionnee
from parametres import Parametres


@pytest.fixture(scope="module")
def modele():
    return construire(Parametres())


@pytest.fixture(scope="module")
def prix():
    return table_versionnee()


@pytest.fixture(scope="module")
def chiffrage(modele, prix):
    return chiffrer(modele, prix)


def _lignes(chiffrage, categorie):
    return [l for l in chiffrage.lignes if l.categorie == categorie]


def test_le_debit_reprend_la_liste_brute_ligne_pour_ligne(modele, chiffrage):
    brute = list(csv.DictReader(io.StringIO(csv_pieces(modele)), delimiter=";"))
    # Même ordre, mais la liste chiffrée range la rubrique Portes en dernier.
    brute.sort(key=lambda b: b["groupe"] == PORTES)
    debit = _lignes(chiffrage, DEBIT)
    assert [(l.groupe, l.designation, l.section, l.longueur_mm, l.quantite)
            for l in debit] == [
        (b["groupe"], b["designation"], b["section"], int(b["longueur_mm"]),
         int(b["quantite"])) for b in brute
    ]


def test_le_besoin_du_debit_suit_sa_mesure(chiffrage):
    """Au mètre : longueur × quantité (deux fois pour un linteau doublé) ; à la
    surface : largeur lue dans la section × longueur × quantité ; à la pièce :
    la quantité."""
    vus = Counter()
    for l in _lignes(chiffrage, DEBIT):
        vus[l.article.mesure] += 1
        if l.article.mesure == "u":
            assert l.besoin == l.quantite
        elif l.article.mesure == "m":
            plis = 2 if l.section.startswith("2 × ") else 1
            assert l.besoin == pytest.approx(plis * l.longueur_mm * l.quantite / 1000)
        else:
            assert 0 < l.besoin <= l.longueur_mm * l.quantite * 3000 / 1e6
    assert set(vus) == {"u", "m", "m²"}
    xps = next(l for l in _lignes(chiffrage, DEBIT)
               if l.section == "30×546" and l.longueur_mm == 2045)
    assert xps.besoin == pytest.approx(0.546 * 2.045 * 5)


def test_l_achat_couvre_le_besoin_avec_les_chutes(chiffrage):
    lots = defaultdict(list)
    for l in chiffrage.lignes:
        a = l.article
        marge = 1 + CHUTES if l.categorie == DEBIT and a.mesure != "u" else 1
        if l.categorie == DEBIT and a.conditionnement > 1:
            lots[l.groupe, l.reference].append(l)
        else:
            assert l.quantite_achat * a.conditionnement >= l.besoin * marge - 0.01, l
        if a.conditionnement > 1 or a.mesure == "u":
            assert l.quantite_achat == math.ceil(l.quantite_achat)
    # Un lot s’achète une fois pour toutes ses lignes, sur la première : les rives
    # longues et les courtes tiennent dans le même lot de 36 m.
    assert len(lots["Tapis et bacs de rétention", "BOIS-BAC-27x40"]) == 2
    for lignes in lots.values():
        a = lignes[0].article
        marge = 1 + CHUTES if a.mesure != "u" else 1
        besoin = sum(l.besoin for l in lignes) * marge
        assert [l.quantite_achat for l in lignes] == [math.ceil(besoin / a.conditionnement)] + [0] * (len(lignes) - 1)


def test_quincaillerie_et_outils_par_sous_ensemble(modele, chiffrage):
    # Ni Réservations ni groupe Quincaillerie : la quincaillerie dessinée est
    # chiffrée avec le sous-ensemble qu’elle fixe.
    groupes = set(modele.groupes()) - {"Réservations", "Quincaillerie"}
    quincaillerie = _lignes(chiffrage, QUINCAILLERIE)
    outils = _lignes(chiffrage, OUTILS)
    assert {l.groupe for l in quincaillerie} == groupes
    assert {l.groupe for l in outils} <= groupes
    assert {"Pieux", "Châssis", "Ossature", "Toit"} <= {l.groupe for l in outils}
    assert all(l.besoin > 0 for l in quincaillerie + outils)
    # Un outil sert à plusieurs sous-ensembles : il n’est acheté qu’une fois.
    assert len({l.reference for l in outils}) == len(outils)
    assert all(l.quantite == 1 for l in outils)


def test_la_quincaillerie_suit_le_modele(modele, chiffrage):
    """Quatre boulons par pieu (platine), deux sabots par lambourde."""
    def besoin(groupe, reference):
        return sum(l.besoin for l in _lignes(chiffrage, QUINCAILLERIE)
                   if l.groupe == groupe and l.reference == reference)

    assert besoin("Pieux", "BOULON-M12x40") == 4 * len(modele.groupe("Pieux"))
    lambourdes = [p for p in modele.groupe("Plancher") if p.designation == "Lambourde"]
    assert besoin("Plancher", "SABOT-45x95") == 2 * len(lambourdes)


def test_la_quincaillerie_grandit_avec_le_troupeau(prix):
    petit = chiffrer(construire(Parametres(nombre_poules=20)), prix)
    grand = chiffrer(construire(Parametres(nombre_poules=40)), prix)
    def vis(c):
        return sum(l.besoin for l in _lignes(c, QUINCAILLERIE)
                   if l.reference == "VIS-BARDAGE-4x50")
    assert vis(grand) > vis(petit)
    assert grand.total > petit.total


def test_chaque_ligne_par_defaut_a_un_prix(chiffrage):
    assert chiffrage.sans_prix == []
    assert all(l.montant is not None for l in chiffrage.lignes)


def test_le_total_est_la_somme_des_montants(chiffrage):
    assert chiffrage.total == pytest.approx(sum(l.montant for l in chiffrage.lignes))
    assert sum(chiffrage.sous_totaux.values()) == pytest.approx(chiffrage.total)
    for l in chiffrage.lignes:
        assert l.montant == pytest.approx(round(l.quantite_achat * l.article.prix_unitaire, 2))


def test_le_total_est_date_du_releve_le_plus_ancien(modele, prix):
    ref = "BOIS-C3-45x95"
    vieux = dict(prix)
    vieux[ref] = dataclasses.replace(prix[ref], date_releve=prix[ref].date_releve.replace(year=2025))
    assert chiffrer(modele, vieux).date_releve == vieux[ref].date_releve
    assert chiffrer(modele, prix).date_releve == min(a.date_releve for a in prix.values()
                                                    if a.reference in {
                                                        l.reference for l in chiffrer(modele, prix).lignes})


def test_une_piece_sans_prix_est_signalee_jamais_comptee_a_zero(modele, prix, chiffrage):
    incomplet = {k: v for k, v in prix.items() if k != "PIEU-VISSE-1600"}
    c = chiffrer(modele, incomplet)
    pieux = [l for l in c.lignes if l.designation == "Pieu vissé"]
    assert pieux and all(l.montant is None and l.article is None for l in pieux)
    assert c.sans_prix == pieux
    assert c.total == pytest.approx(chiffrage.total - sum(
        l.montant for l in chiffrage.lignes if l.designation == "Pieu vissé"))
    sortie = csv_chiffrage(c)
    lignes = list(csv.DictReader(io.StringIO(sortie), delimiter=";"))
    assert [l["montant_eur"] for l in lignes if l["designation"] == "Pieu vissé"] == ["sans prix"]
    total = lignes[-1]
    assert total["categorie"] == "Total"
    assert "1 ligne sans prix" in total["designation"]


def test_une_piece_inconnue_de_la_table_est_signalee(modele, prix):
    """Une pièce qu’aucune règle ne relie à une référence : sans prix aussi."""
    from alektor import chiffrage as module
    regles = [r for r in module.REGLES_DEBIT if r.reference != "PERCHOIR-40x40"]
    c = chiffrer(modele, prix, regles_debit=regles)
    perchoirs = [l for l in c.lignes if l.designation == "Perchoir"]
    assert perchoirs and all(l.reference == "" and l.montant is None for l in perchoirs)
    assert set(map(id, perchoirs)) <= set(map(id, c.sans_prix))


def test_csv_chiffre(chiffrage):
    lignes = list(csv.DictReader(io.StringIO(csv_chiffrage(chiffrage)), delimiter=";"))
    assert list(lignes[0]) == [
        "categorie", "groupe", "designation", "section", "materiau",
        "longueur_mm", "quantite", "mesure", "besoin", "reference", "article",
        "quantite_achat", "unite_achat", "prix_unitaire_eur", "montant_eur",
        "date_releve", "type_fournisseur", "lien",
    ]
    detail = [l for l in lignes if l["categorie"] in RUBRIQUES]
    assert len(detail) == len(chiffrage.lignes)
    sous_totaux = [l for l in lignes if l["categorie"] == "Sous-total"]
    assert [l["designation"] for l in sous_totaux] == [DEBIT, QUINCAILLERIE, NETTOYAGE, PORTES, OUTILS]
    total = lignes[-1]
    assert total["categorie"] == "Total"
    assert float(total["montant_eur"].replace(",", ".")) == pytest.approx(chiffrage.total, abs=0.005)
    assert total["date_releve"] == chiffrage.date_releve.isoformat()
    assert sum(float(l["montant_eur"].replace(",", ".")) for l in detail) == pytest.approx(
        chiffrage.total, abs=0.05)


def test_csv_chiffre_identique_d_une_generation_a_l_autre(modele, prix, chiffrage):
    assert csv_chiffrage(chiffrage) == csv_chiffrage(chiffrer(construire(Parametres()), prix))


def test_csv_chiffre_sans_guillemets(chiffrage):
    """La documentation lit le CSV en coupant sur « ; » : aucun champ ne doit
    contenir le séparateur, donc aucun guillemet."""
    sortie = csv_chiffrage(chiffrage)
    assert '"' not in sortie
    largeur = len(sortie.splitlines()[0].split(";"))
    assert all(len(l.split(";")) == largeur for l in sortie.splitlines())


@pytest.mark.parametrize("plancher", [0.80, 1.80])
@pytest.mark.parametrize("poules", [30, 40])
def test_aucune_ligne_sans_prix_pour_un_parametre_admis(prix, plancher, poules):
    """Aux bornes du plancher (0,80 et 1,80 m), à 30 et 40 poules : le palier
    de rampe (plateau CTBX, poteaux 70×70) a aussi son prix."""
    c = chiffrer(construire(Parametres(hauteur_plancher=plancher, nombre_poules=poules)), prix)
    assert [(l.groupe, l.designation, l.section) for l in c.sans_prix] == []


def _unites(chiffrage):
    lignes = list(csv.DictReader(io.StringIO(csv_chiffrage(chiffrage)), delimiter=";"))
    return {(l["reference"], l["quantite_achat"]): l["unite_achat"]
            for l in lignes if l["categorie"] in RUBRIQUES}


def test_l_unite_d_achat_s_accorde_au_pluriel(chiffrage):
    unites = _unites(chiffrage)
    pieux = next(u for (ref, q), u in unites.items() if ref == "PIEU-VISSE-1600")
    assert pieux == "pièces"
    for (ref, q), u in unites.items():
        quantite = float(q.replace(",", "."))
        if u in ("m", "m²"):
            continue
        assert u.split()[0].endswith(("s", "x")) == (quantite > 1), (ref, q, u)


@pytest.mark.parametrize("unite, pluriel", [
    ("pièce", "pièces"), ("boîte de 100", "boîtes de 100"), ("jeu", "jeux"),
    ("lot de 10", "lots de 10"), ("m", "m"), ("m²", "m²"),
])
def test_pluriel_d_une_unite_d_achat(unite, pluriel):
    from alektor.chiffrage import unite_accordee
    assert unite_accordee(unite, 1) == unite
    assert unite_accordee(unite, 2) == pluriel
    assert unite_accordee(unite, 1.5) == pluriel


# --- La section Nettoyage ----------------------------------------------------

DEVIS = {"BANDE-PP-1", "TUBE-GALVA-60", "CAPOT-BACS-FIENTES", "GRILLE-INOX-PERFOREE",
         "COLLECTEUR-PEHD", "DRAIN-ANNELE-80"}


def test_chaque_piece_du_nettoyage_est_dans_sa_section_avec_un_prix(modele, chiffrage):
    """Toutes les pièces des sous-ensembles du nettoyage, débit et
    quincaillerie, sont dans la section Nettoyage, chacune avec un prix non
    nul (celui de son lot, s’il est déjà acheté sur une autre ligne) ; aucune
    autre section n’en compte."""
    du_nettoyage = [l for l in chiffrage.lignes
                    if l.groupe in nettoyage.GROUPES and l.categorie != OUTILS]
    assert {l.categorie for l in du_nettoyage} == {DEBIT, QUINCAILLERIE}
    assert all(l.rubrique == NETTOYAGE for l in du_nettoyage)
    achetes = {(l.groupe, l.reference) for l in du_nettoyage if l.montant}
    for l in du_nettoyage:
        assert l.article is not None and l.article.prix_unitaire > 0, l
        assert l.montant > 0 or (l.article.conditionnement > 1 and (l.groupe, l.reference) in achetes), l
    assert [l for l in chiffrage.lignes if l.rubrique == NETTOYAGE] == du_nettoyage
    pieces = {p.designation for p in modele.pieces if p.groupe in nettoyage.GROUPES
              and p.fixation is None}
    assert pieces <= {l.designation for l in du_nettoyage if l.categorie == DEBIT}


def test_le_total_est_la_somme_des_sous_totaux_avec_le_nettoyage(chiffrage):
    st = chiffrage.sous_totaux
    assert list(st) == list(RUBRIQUES) == [DEBIT, QUINCAILLERIE, NETTOYAGE, PORTES, OUTILS]
    assert st[NETTOYAGE] > 0
    assert chiffrage.total == pytest.approx(sum(st.values()))
    assert st[NETTOYAGE] == pytest.approx(sum(
        l.montant for l in chiffrage.lignes if l.groupe in nettoyage.GROUPES
        and l.categorie != OUTILS))


def test_les_pieces_sur_devis_du_nettoyage_sont_signalees(chiffrage):
    nettoyage_ = [l for l in chiffrage.lignes if l.rubrique == NETTOYAGE]
    sur_devis = {l.reference for l in nettoyage_ if l.sur_devis}
    assert DEVIS <= sur_devis
    assert all(l.article.type_fournisseur == SUR_DEVIS for l in nettoyage_ if l.sur_devis)
    assert all(l.montant > 0 for l in nettoyage_ if l.sur_devis)


def test_le_csv_porte_la_section_nettoyage_et_son_sous_total(chiffrage):
    lignes = list(csv.DictReader(io.StringIO(csv_chiffrage(chiffrage)), delimiter=";"))
    section = [l for l in lignes if l["categorie"] == NETTOYAGE]
    assert len(section) == sum(1 for l in chiffrage.lignes if l.rubrique == NETTOYAGE)
    assert all(l["groupe"] in nettoyage.GROUPES for l in section)
    assert not [l for l in lignes if l["categorie"] in (DEBIT, QUINCAILLERIE)
                and l["groupe"] in nettoyage.GROUPES]
    assert DEVIS <= {l["reference"] for l in section if l["type_fournisseur"] == SUR_DEVIS}
    sous_total = next(l for l in lignes if l["categorie"] == "Sous-total"
                      and l["designation"] == NETTOYAGE)
    assert float(sous_total["montant_eur"].replace(",", ".")) == pytest.approx(
        chiffrage.sous_totaux[NETTOYAGE], abs=0.005)
    assert sum(float(l["montant_eur"].replace(",", ".")) for l in section) == pytest.approx(
        chiffrage.sous_totaux[NETTOYAGE], abs=0.05)
