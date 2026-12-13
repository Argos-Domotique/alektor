"""Le scénario du nettoyage (ticket #31) : écrit par le modèle dans les extras de
la scène du .glb, il dit les phases du cycle, leurs pièces actives et les
trajets des fientes et de l’eau, calculés depuis la géométrie. Vérifié pour
plusieurs jeux de paramètres.

Depuis le ticket #36, la bande avance pendant le lavage : l’eau reste sur son
dessus et part avec elle jusqu’au racleur, qui la fait tomber sur la grille ;
le Bac de rétention n’est plus qu’une sécurité, il se vide par son point bas
sur la même grille (ticket #40). Aucun trajet ne traverse une pièce pleine."""

import json

import FreeCAD
import Part
import pytest

from alektor import abri, nettoyage, reservations
from alektor.export import glb
from alektor.modele import construire
from alektor.scenario import EAU_FILTREE, PHASES, SECOURS, SEMAINES, scenario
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
            assert noms[nom].groupe in nettoyage.GROUPES, (phase["nom"], nom)
        for trajet in _trajets(phase):
            assert trajet["de"] in noms and trajet["vers"] in noms, (phase["nom"], trajet)


def test_chaque_buse_et_chaque_vanne_apparait_dans_sa_phase(jeu):
    _, modele, sc = jeu
    for mur, nom_phase in (("façade", "Lavage de la zone façade"),
                           ("arrière", "Lavage de la zone arrière")):
        zone = f" zone {mur} "
        buses = {x.nom for x in nettoyage.pieces(modele)
                 if x.designation == "Buse 8 VAN" and zone in f" {x.nom} "}
        (vanne,) = [x.nom for x in nettoyage.pieces(modele)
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
    (vanne_3_voies,) = [x.nom for x in nettoyage.pieces(modele)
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


LAVAGES = ("Lavage de la zone façade", "Lavage de la zone arrière")
AVANCE = "Avance du tapis et chute des fientes"
SOLIDES = "Solides vers le bac à fientes"
# Ce que l’eau traverse sans que ce soit une faute : la grille et la chaussette
# filtrent, l’évacuation des bacs, la vanne et le drain sont des conduits. Les fientes
# ne traversent que le caillebotis.
PERMEABLES = {
    "eau": {"Panneau de caillebotis", "Grille filtrante", "Chaussette filtrante",
            "Évacuation de bac", "Vanne 3 voies motorisée", "Drain d’épandage"},
    "fientes": {"Panneau de caillebotis"},
}
TRAVERSEE_MAX = 1.0  # mm : un point posé sur une face, arrondi au millimètre


def _mm(point):
    """.glb (m, y vers le haut) → FreeCAD (mm, z vers le haut)."""
    x, y, z = point
    return FreeCAD.Vector(x * 1000, -z * 1000, y * 1000)


def _lieu(piece):
    (lieu,) = [f"bande {k}" for k in range(1, 5) if f" bande {k} " in f" {piece.nom} "]
    return lieu


def _de_la_bande(modele, designation, lieu):
    (piece,) = [x for x in nettoyage.pieces(modele)
                if x.designation == designation and f" {lieu} " in f" {x.nom} "]
    return piece


def _indices(points, piece):
    return [i for i, pt in enumerate(points) if _dans(pt, piece)]


def _passe_par(points, *pieces):
    """Les points passent par chaque pièce, dans cet ordre."""
    debut = 0
    for piece in pieces:
        suivants = [i for i in _indices(points, piece) if i >= debut]
        if not suivants:
            return False
        debut = suivants[0]
    return True


def test_aucun_trajet_ne_traverse_une_piece_pleine(jeu):
    """La bande en premier : l’eau d’une buse ne tombe plus à travers elle dans
    le Bac de rétention, elle reste dessus. Chaque segment de chaque trajet est
    confronté à toutes les pièces du modèle (sauf les Réservations), hors ce
    que sa nature traverse normalement et la pièce où il finit."""
    _, modele, sc = jeu
    noms = _par_nom(modele)
    pieces = [x for x in modele.pieces if x.groupe != reservations.GROUPE]
    for trajet in _tous_les_trajets(sc):
        permeables = PERMEABLES[trajet["nature"]]
        points = [_mm(pt) for pt in trajet["points"]]
        for a, b in zip(points, points[1:]):
            if (b - a).Length < 1e-6:
                continue
            segment = Part.LineSegment(a, b).toShape()
            boite = segment.BoundBox
            boite.enlarge(1)
            for piece in pieces:
                if piece.designation in permeables or piece is noms[trajet["vers"]]:
                    continue
                if not boite.intersect(piece.forme.BoundBox):
                    continue
                dedans = segment.common(piece.forme).Length
                assert dedans <= TRAVERSEE_MAX, (
                    f"{trajet['nature']} de {trajet['de']} vers {trajet['vers']} traverse "
                    f"{piece.nom} sur {dedans:.1f} mm entre {a} et {b}")


def test_les_trajets_restent_au_dessus_de_la_phe(jeu):
    p, _, sc = jeu
    for trajet in _tous_les_trajets(sc):
        for point in trajet["points"]:
            assert point[1] >= p.phe - TOL_M, (trajet["de"], trajet["vers"], point)


def test_les_fientes_vont_du_caillebotis_au_bac_par_la_bande_le_racleur_et_la_grille(jeu):
    p, modele, sc = jeu
    noms = _par_nom(modele)
    caillebotis = max(x.forme.BoundBox.ZMax for x in modele.groupe(abri.PLANCHER)
                      if x.designation == "Panneau de caillebotis") / 1000
    trajets = _phase(sc, AVANCE)["trajets"]
    assert len(trajets) == len([x for x in modele.pieces if x.designation == "Bac à fientes"])
    for trajet in trajets:
        points = trajet["points"]
        bac = noms[trajet["vers"]]
        lieu = _lieu(bac)
        assert points[0][1] == pytest.approx(caillebotis, abs=TOL_M)
        assert noms[trajet["de"]] is _de_la_bande(modele, "Bande du tapis", lieu)
        assert _passe_par(points, *(_de_la_bande(modele, d, lieu) for d in (
            "Bande du tapis", "Racleur", "Grille filtrante")), bac), trajet


def test_l_eau_de_chaque_buse_part_sur_la_bande_jusqu_au_racleur_puis_sur_la_grille(jeu):
    _, modele, sc = jeu
    noms = _par_nom(modele)
    for nom in LAVAGES:
        trajets = _phase(sc, nom)["trajets"]
        assert trajets, nom
        for trajet in trajets:
            buse, grille = noms[trajet["de"]], noms[trajet["vers"]]
            assert buse.designation == "Buse 8 VAN"
            assert grille.designation == "Grille filtrante"
            lieu = _lieu(grille)
            points = trajet["points"]
            assert _dans(points[0], buse)
            assert _dans(points[-1], grille)
            assert _passe_par(points, buse, *(_de_la_bande(modele, d, lieu) for d in (
                "Bande du tapis", "Racleur")), grille), trajet
            # Sur le dessus de la bande, puis le long d’elle vers le racleur.
            bande = _de_la_bande(modele, "Bande du tapis", lieu)
            sur_la_bande = [pt for pt in points if _dans(pt, bande)]
            assert len(sur_la_bande) >= 2, trajet
            assert all(pt[1] >= bande.forme.BoundBox.ZMax / 1000 - TOL_M
                       for pt in sur_la_bande[:2]), trajet


def test_les_phases_de_lavage_font_avancer_la_bande_jusqu_au_racleur(jeu):
    _, modele, sc = jeu
    tapis = {x.nom for x in nettoyage.pieces(modele)
             if x.designation in ("Bande du tapis", "Rouleau extérieur", "Rouleau du fond",
                                  "Motoréducteur du tapis", "Racleur", "Grille filtrante")}
    for nom in LAVAGES:
        assert tapis <= set(_phase(sc, nom)["pieces"]), nom


def test_chaque_bac_de_retention_se_vide_par_son_point_bas_sur_la_grille(jeu):
    """Ticket #40 : le trajet de secours part du point bas du bac, au pied de
    la rive de bout, passe par l’évacuation et descend jusqu’à la grille sans
    jamais remonter."""
    p, modele, sc = jeu
    noms = _par_nom(modele)
    secours = _phase(sc, SECOURS)
    assert len(secours["trajets"]) == p.bandes_tapis
    for trajet in secours["trajets"]:
        membrane, grille = noms[trajet["de"]], noms[trajet["vers"]]
        assert membrane.designation == "Membrane de bac"
        assert grille.designation == "Grille filtrante"
        lieu = _lieu(membrane)
        assert _lieu(grille) == lieu
        assert _dans(trajet["points"][0], membrane)
        evacuation = _de_la_bande(modele, "Évacuation de bac", lieu)
        assert _passe_par(trajet["points"], membrane, evacuation, grille), trajet
        # Le départ : au point bas, entre la rive de bout et l’évacuation.
        e, m = evacuation.forme.BoundBox, membrane.forme.BoundBox
        x0 = trajet["points"][0][0] * 1000
        assert m.XMin + nettoyage.RIVE[0] - 1 <= x0 <= e.XMax + 1, trajet
        assert _descend(trajet["points"]), trajet


def test_l_eau_filtree_va_de_la_chaussette_au_drain_par_le_collecteur_et_la_vanne(jeu):
    _, modele, sc = jeu
    noms = _par_nom(modele)
    (collecteur,) = [x for x in nettoyage.pieces(modele)
                     if x.designation == "Collecteur d’eau filtrée"]
    (vanne,) = [x for x in nettoyage.pieces(modele)
                if x.designation == "Vanne 3 voies motorisée"]
    for semaine, variante in _phase(sc, EAU_FILTREE)["selon_la_semaine"].items():
        for trajet in variante["trajets"]:
            grille = noms[trajet["de"]]
            chaussette = _de_la_bande(modele, "Chaussette filtrante", _lieu(grille))
            assert _passe_par(trajet["points"], grille, chaussette, collecteur, vanne,
                              noms[trajet["vers"]]), (semaine, trajet)


def test_l_eau_descend_du_racleur_et_des_bacs_de_retention_jusqu_au_drain(jeu):
    """Pour chaque bande et chaque semaine, l’eau du lavage (de chaque buse) et
    celle de l’évacuation de secours finissent sur la grille, là où commence
    l’eau filtrée de la bande, et le trajet complet, jusqu’au drain du parc au
    repos, ne remonte jamais : aucune pompe."""
    p, modele, sc = jeu
    noms = _par_nom(modele)
    drain = _phase(sc, EAU_FILTREE)
    amonts = [t for nom in LAVAGES for t in _phase(sc, nom)["trajets"]]
    amonts += _phase(sc, SECOURS)["trajets"]
    assert len({t["vers"] for t in amonts}) == p.bandes_tapis
    for semaine, variante in drain["selon_la_semaine"].items():
        for amont in amonts:
            (aval,) = [t for t in variante["trajets"] if t["de"] == amont["vers"]]
            assert noms[aval["vers"]].designation == "Drain d’épandage"
            assert _dans(aval["points"][0], noms[amont["vers"]])
            if noms[amont["de"]].designation == "Membrane de bac":
                assert aval["points"][0] == amont["points"][-1], semaine
            else:
                # L’eau d’une buse tombe du racleur à la même hauteur, à son y.
                assert aval["points"][0][1] == pytest.approx(amont["points"][-1][1],
                                                              abs=TOL_M), semaine
            complet = amont["points"] + aval["points"]
            assert _descend(complet), (semaine, complet)


def test_chaque_trajet_de_fientes_finit_dans_un_bac_a_fientes(jeu):
    p, modele, sc = jeu
    noms = _par_nom(modele)
    fientes = [t for t in _tous_les_trajets(sc) if t["nature"] == "fientes"]
    for trajet in fientes:
        bac = noms[trajet["vers"]]
        assert bac.designation == "Bac à fientes", trajet["vers"]
        assert _dans(trajet["points"][-1], bac), (trajet["vers"], trajet["points"][-1])
        assert _descend(trajet["points"]), trajet["points"]
    # Le tapis remplit chaque bac ; les solides de chaque grille glissent dans ses bacs.
    tapis = _phase(sc, AVANCE)["trajets"]
    bacs = {x.nom for x in nettoyage.pieces(modele) if x.designation == "Bac à fientes"}
    assert {t["vers"] for t in tapis} == bacs
    solides = _phase(sc, SOLIDES)["trajets"]
    assert {t["vers"] for t in solides} == bacs
    assert {noms[t["de"]].designation for t in solides} == {"Grille filtrante"}


def test_plus_aucune_reservation_du_nettoyage(jeu):
    _, modele, _ = jeu
    designations = {x.designation for x in modele.groupe(reservations.GROUPE)}
    for retiree in RESERVATIONS_DU_NETTOYAGE:
        assert retiree not in designations
        assert retiree not in reservations.COULEURS
