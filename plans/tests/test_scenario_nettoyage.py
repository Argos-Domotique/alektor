"""Le scénario du nettoyage (ticket #31) : écrit par le modèle dans les extras de
la scène du .glb, il dit les phases du cycle, leurs pièces actives et les
trajets des fientes et de l’eau, calculés depuis la géométrie. Vérifié pour
plusieurs jeux de paramètres."""

import json

import pytest

from alektor import nettoyage, reservations
from alektor.export import glb
from alektor.modele import construire
from alektor.scenario import PHASES, SEMAINES, scenario
from lecture_glb import lire
from parametres import Parametres

JEUX = {
    "plancher 0,80 m": Parametres(hauteur_plancher=0.80),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}
TOL_M = 0.0015  # points arrondis au millimètre, boîtes au millième de mm
# Toutes les Réservations du nettoyage, retirées par les tickets #27, #28 et #29.
RESERVATIONS_DU_NETTOYAGE = ("Tapis", "Racleur", "Moteur du tapis", "Bac de rétention",
                             "Bac à fientes", "Filtre", "Départ d’épandage", "Buse de lavage")


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    modele = construire(p)
    return p, modele, scenario(modele)


def _par_nom(modele):
    return {x.nom: x for x in modele.pieces}


def _boite_gltf(piece):
    """La boîte englobante de la pièce dans le repère du .glb (m, y vers le haut)."""
    b = piece.forme.BoundBox
    return ((b.XMin / 1000, b.ZMin / 1000, -b.YMax / 1000),
            (b.XMax / 1000, b.ZMax / 1000, -b.YMin / 1000))


def _dans(point, piece, tol=TOL_M):
    bas, haut = _boite_gltf(piece)
    return all(bas[i] - tol <= point[i] <= haut[i] + tol for i in range(3))


def _phase(sc, nom):
    (phase,) = [ph for ph in sc["phases"] if ph["nom"] == nom]
    return phase


def _trajets(phase):
    """Les trajets de la phase, et ceux de chaque semaine."""
    yield from phase["trajets"]
    for variante in phase.get("selon_la_semaine", {}).values():
        yield from variante["trajets"]


def _tous_les_trajets(sc):
    for phase in sc["phases"]:
        yield from _trajets(phase)


def _pieces(phase):
    noms = list(phase["pieces"])
    for variante in phase.get("selon_la_semaine", {}).values():
        noms += variante["pieces"]
    return noms


def _descend(points):
    return all(b[1] <= a[1] for a, b in zip(points, points[1:]))


def test_les_extras_de_la_scene_portent_le_scenario(jeu):
    _, modele, sc = jeu
    document, _ = lire(glb(modele))
    assert document["scenes"][0]["extras"]["nettoyage"] == json.loads(json.dumps(sc))


def test_les_phases_sont_dans_l_ordre_avec_phrase_duree_et_pieces(jeu):
    _, _, sc = jeu
    assert [ph["nom"] for ph in sc["phases"]] == [nom for nom, _ in PHASES]
    assert [ph["numero"] for ph in sc["phases"]] == list(range(1, len(PHASES) + 1))
    for phase in sc["phases"]:
        assert phase["phrase"].endswith("."), phase["nom"]
        assert phase["duree_s"] > 0, phase["nom"]
        assert phase["frequence"] in ("chaque jour", "chaque semaine"), phase["nom"]
        assert _pieces(phase), phase["nom"]
    assert sc["phases"][0]["frequence"] == "chaque jour"
    assert "illustration" in sc["avertissement"]


def test_le_scenario_est_deterministe(jeu):
    p, _, sc = jeu
    assert json.dumps(scenario(construire(p)), ensure_ascii=False) == json.dumps(
        sc, ensure_ascii=False)


def test_chaque_piece_active_nommee_existe_dans_le_modele(jeu):
    _, modele, sc = jeu
    noms = _par_nom(modele)
    for phase in sc["phases"]:
        for nom in _pieces(phase):
            assert nom in noms, (phase["nom"], nom)
            assert noms[nom].groupe == nettoyage.GROUPE, (phase["nom"], nom)
        for trajet in _trajets(phase):
            assert trajet["de"] in noms and trajet["vers"] in noms, (phase["nom"], trajet)


def test_chaque_buse_et_chaque_vanne_apparait_dans_sa_phase(jeu):
    _, modele, sc = jeu
    for mur, nom_phase in (("façade", "Lavage de la zone façade"),
                           ("arrière", "Lavage de la zone arrière")):
        zone = f" zone {mur} "
        buses = {x.nom for x in modele.groupe(nettoyage.GROUPE)
                 if x.designation == "Buse 8 VAN" and zone in f" {x.nom} "}
        (vanne,) = [x.nom for x in modele.groupe(nettoyage.GROUPE)
                    if x.designation == "Vanne à bille motorisée" and zone in f" {x.nom} "]
        assert len(buses) == 4
        for phase in sc["phases"]:
            actives = set(_pieces(phase))
            if phase["nom"] == nom_phase:
                assert buses | {vanne} <= actives, phase["nom"]
                # Chaque buse de la zone arrose : un trajet d’eau part d’elle.
                assert buses == {t["de"] for t in phase["trajets"] if t["nature"] == "eau"}
            else:
                assert not (buses | {vanne}) & actives, (mur, phase["nom"])
    (vanne_3_voies,) = [x.nom for x in modele.groupe(nettoyage.GROUPE)
                        if x.designation == "Vanne 3 voies motorisée"]
    drain = _phase(sc, "Eau filtrée vers le drain du parc au repos")
    assert vanne_3_voies in drain["pieces"]
    assert all(vanne_3_voies not in _pieces(ph) for ph in sc["phases"] if ph is not drain)


def test_le_drain_suit_le_parc_au_repos_selon_la_semaine(jeu):
    _, modele, sc = jeu
    noms = _par_nom(modele)
    drain = _phase(sc, "Eau filtrée vers le drain du parc au repos")
    assert set(drain["selon_la_semaine"]) == set(SEMAINES)
    # Semaine paire, le Parc A est ouvert : le Parc B se repose (et inversement).
    assert drain["selon_la_semaine"]["paire"]["parc_au_repos"] == "Parc B"
    assert drain["selon_la_semaine"]["impaire"]["parc_au_repos"] == "Parc A"
    for semaine, variante in drain["selon_la_semaine"].items():
        parc = variante["parc_au_repos"]
        (nom_drain,) = [n for n in variante["pieces"]
                        if noms[n].designation == "Drain d’épandage"]
        assert f" {parc} " in f" {nom_drain} ", semaine
        assert variante["trajets"], semaine
        for trajet in variante["trajets"]:
            assert trajet["vers"] == nom_drain, semaine
            assert _dans(trajet["points"][-1], noms[nom_drain]), semaine


def test_chaque_trajet_d_eau_descend_sans_jamais_remonter(jeu):
    _, _, sc = jeu
    eau = [t for t in _tous_les_trajets(sc) if t["nature"] == "eau"]
    assert eau
    for trajet in eau:
        assert len(trajet["points"]) >= 2, trajet["de"]
        assert _descend(trajet["points"]), (trajet["de"], trajet["vers"], trajet["points"])


def test_l_eau_descend_des_bacs_de_retention_jusqu_au_depart_du_drain(jeu):
    """Pour chaque bande et chaque semaine, l’écoulement puis l’eau filtrée
    forment un seul trajet continu, du Bac de rétention au drain du parc au
    repos, qui ne remonte jamais : aucune pompe."""
    p, modele, sc = jeu
    noms = _par_nom(modele)
    ecoulement = _phase(sc, "Écoulement des bacs de rétention jusqu’à la grille")["trajets"]
    drain = _phase(sc, "Eau filtrée vers le drain du parc au repos")
    assert len(ecoulement) == p.bandes_tapis
    for amont in ecoulement:
        assert amont["nature"] == "eau"
        assert noms[amont["de"]].designation == "Membrane de bac"
        assert _dans(amont["points"][0], noms[amont["de"]])
        assert noms[amont["vers"]].designation == "Grille filtrante"
        for semaine, variante in drain["selon_la_semaine"].items():
            (aval,) = [t for t in variante["trajets"] if t["de"] == amont["vers"]]
            assert aval["points"][0] == amont["points"][-1], semaine
            complet = amont["points"] + aval["points"][1:]
            assert _descend(complet), (semaine, complet)
            assert noms[aval["vers"]].designation == "Drain d’épandage"


def test_l_eau_de_chaque_buse_tombe_dans_un_bac_de_retention(jeu):
    _, modele, sc = jeu
    noms = _par_nom(modele)
    for nom in ("Lavage de la zone façade", "Lavage de la zone arrière"):
        for trajet in _phase(sc, nom)["trajets"]:
            assert noms[trajet["de"]].designation == "Buse 8 VAN"
            assert _dans(trajet["points"][0], noms[trajet["de"]])
            assert noms[trajet["vers"]].designation == "Membrane de bac"
            assert _dans(trajet["points"][-1], noms[trajet["vers"]])


def test_chaque_trajet_de_fientes_finit_dans_un_bac_a_fientes(jeu):
    p, modele, sc = jeu
    noms = _par_nom(modele)
    fientes = [t for t in _tous_les_trajets(sc) if t["nature"] == "fientes"]
    for trajet in fientes:
        bac = noms[trajet["vers"]]
        assert bac.designation == "Bac à fientes", trajet["vers"]
        assert _dans(trajet["points"][-1], bac), (trajet["vers"], trajet["points"][-1])
        assert _descend(trajet["points"]), trajet["points"]
    # Le tapis remplit chaque bac ; les solides de chaque grille glissent dans un bac.
    tapis = _phase(sc, "Avance du tapis et chute des fientes")["trajets"]
    bacs = {x.nom for x in modele.groupe(nettoyage.GROUPE) if x.designation == "Bac à fientes"}
    assert {t["vers"] for t in tapis} == bacs
    solides = _phase(sc, "Solides vers le bac à fientes")["trajets"]
    assert len(solides) == p.bandes_tapis
    assert {noms[t["de"]].designation for t in solides} == {"Grille filtrante"}


def test_plus_aucune_reservation_du_nettoyage(jeu):
    _, modele, _ = jeu
    designations = {x.designation for x in modele.groupe(reservations.GROUPE)}
    for retiree in RESERVATIONS_DU_NETTOYAGE:
        assert retiree not in designations
        assert retiree not in reservations.COULEURS
