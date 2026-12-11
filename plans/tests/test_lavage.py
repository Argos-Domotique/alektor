"""Le Lavage (ticket #29) : les 8 buses Rain Bird 8 VAN sur adaptateur PA-8S et
té, et les deux lignes en polyéthylène 25 mm, de leur vanne sur la nourrice à
leurs 4 buses, vérifiés sur la géométrie du modèle pour plusieurs jeux de
paramètres."""

from collections import Counter

import FreeCAD
import Part
import pytest

from alektor import abri, export, nettoyage, reservations
from alektor.chiffrage import chiffrer
from alektor.etapes import ETAPES, etape
from alektor.modele import construire
from alektor.prix import table_versionnee
from parametres import Parametres

JEUX = {
    "plancher 0,80 m": Parametres(hauteur_plancher=0.80),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}
TOL = 1e-6
ZONES = ("zone façade", "zone arrière")
# Par zone : ce que le ticket demande, et combien.
PAR_ZONE = {
    "Buse 8 VAN": 4,
    "Adaptateur PA-8S": 4,
    "Té de la buse": 4,
    "Raccord de la vanne": 1,
    "Bouchon de la ligne": 1,
}


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    return p, construire(p)


def _de(modele, designation, zone=None):
    return [x for x in nettoyage.pieces(modele) if x.designation == designation
            and (zone is None or f" {zone} " in f" {x.nom} ")]


def _lavage(modele, zone=None):
    return [x for x in nettoyage.pieces(modele) if x.designation in nettoyage.LAVAGE
            and (zone is None or f" {zone} " in f" {x.nom} ")]


def test_chaque_zone_a_ses_4_buses_leurs_adaptateurs_tes_et_sa_ligne(jeu):
    _, modele = jeu
    for zone in ZONES:
        comptes = Counter(x.designation for x in _lavage(modele, zone))
        for designation, n in PAR_ZONE.items():
            assert comptes[designation] == n, (zone, designation)
        assert comptes["Ligne de lavage"] >= 3, zone
        assert comptes["Coude de la ligne"] >= 3, zone
    assert set(PAR_ZONE) | {"Ligne de lavage", "Coude de la ligne"} <= nettoyage.LAVAGE
    assert not nettoyage.LAVAGE & nettoyage.SUR_LA_CONSOLE
    for piece in _lavage(modele):
        assert piece.materiau in export.MATERIAUX, piece.nom
        assert piece.forme.Volume > 0, piece.nom


def test_la_reservation_buse_de_lavage_n_existe_plus(jeu):
    _, modele = jeu
    designations = {x.designation for x in modele.groupe(reservations.GROUPE)}
    assert "Buse de lavage" not in designations
    assert "Buse de lavage" not in reservations.COULEURS


def _axe(piece):
    b = piece.forme.BoundBox
    return b.Center.x, b.Center.y


def test_buses_aux_dimensions_du_fabricant_orientees_vers_le_bas_a_leur_hauteur(jeu):
    p, modele = jeu
    imp = abri.Implantation(p)
    diametre, hauteur = nettoyage.BUSE_8VAN
    d_pa, h_pa = nettoyage.PA_8S
    for zone, mur in zip(ZONES, ("façade", "arrière")):
        buses = sorted(_de(modele, "Buse 8 VAN", zone), key=lambda x: _axe(x)[0])
        adaptateurs = _de(modele, "Adaptateur PA-8S", zone)
        tes = _de(modele, "Té de la buse", zone)
        pas = (imp.xi1 - imp.xi0) / 4
        for k, buse in enumerate(buses):
            b = buse.forme.BoundBox
            assert b.XLength == pytest.approx(diametre, abs=0.01), buse.nom
            assert b.ZLength == pytest.approx(hauteur, abs=0.01), buse.nom
            assert b.ZMin == pytest.approx(imp.sol + nettoyage.BUSES_DESSOUS[mur]), buse.nom
            assert b.Center.x == pytest.approx(imp.xi0 + (k + 0.5) * pas), buse.nom
            # Contre son mur.
            y_mur = imp.yi0 if mur == "façade" else imp.yi1
            assert abs(b.Center.y - y_mur) < 60, buse.nom
            # Au-dessus d’elle, sur le même axe vertical : l’adaptateur, puis le té.
            (pa,) = [a for a in adaptateurs if abs(_axe(a)[0] - b.Center.x) < 1]
            (te,) = [t for t in tes if abs(_axe(t)[0] - b.Center.x) < 1]
            a, t = pa.forme.BoundBox, te.forme.BoundBox
            assert a.XLength == pytest.approx(d_pa, abs=0.01) and a.ZLength == pytest.approx(
                h_pa, abs=0.01), pa.nom
            assert a.ZMin == pytest.approx(b.ZMax), pa.nom
            assert t.ZMin == pytest.approx(a.ZMax), te.nom
            assert _axe(pa)[1] == pytest.approx(b.Center.y, abs=0.01)
            assert te.forme.BoundBox.Center.y == pytest.approx(b.Center.y, abs=0.01)


def _contacts(pieces):
    """Les paires de pièces qui se touchent (ou se recouvrent)."""
    voisins = {x.nom: set() for x in pieces}
    for i, a in enumerate(pieces):
        ba = a.forme.BoundBox
        for b in pieces[i + 1:]:
            bb = b.forme.BoundBox
            if (ba.XMax + 0.01 < bb.XMin or bb.XMax + 0.01 < ba.XMin
                    or ba.YMax + 0.01 < bb.YMin or bb.YMax + 0.01 < ba.YMin
                    or ba.ZMax + 0.01 < bb.ZMin or bb.ZMax + 0.01 < ba.ZMin):
                continue
            if a.forme.distToShape(b.forme)[0] < 0.01:
                voisins[a.nom].add(b.nom)
                voisins[b.nom].add(a.nom)
    return voisins


def test_chaque_ligne_est_continue_de_sa_vanne_a_ses_4_buses(jeu):
    _, modele = jeu
    for zone in ZONES:
        (vanne,) = _de(modele, "Vanne à bille motorisée", zone)
        pieces = [vanne] + _lavage(modele, zone)
        voisins = _contacts(pieces)
        vus, a_voir = {vanne.nom}, [vanne.nom]
        while a_voir:
            for v in voisins[a_voir.pop()] - vus:
                vus.add(v)
                a_voir.append(v)
        assert vus == {x.nom for x in pieces}, (zone, {x.nom for x in pieces} - vus)
        # La vanne ne touche que le raccord de sa ligne ; chaque buse ne touche
        # que son adaptateur (elle est au bout).
        assert {n.rsplit(" ", 1)[0] for n in voisins[vanne.nom]} == {
            f"Raccord de la vanne {zone}"}
        for buse in _de(modele, "Buse 8 VAN", zone):
            assert [n.startswith("Adaptateur PA-8S") for n in voisins[buse.nom]] == [True]
    # Les deux lignes ne se touchent pas.
    facade, arriere = (_lavage(modele, z) for z in ZONES)
    for a in facade:
        for b in arriere:
            assert a.forme.distToShape(b.forme)[0] > 1, f"{a.nom} × {b.nom}"


def _dans_l_abri(imp, forme):
    interieur = Part.makeBox(imp.xi1 - imp.xi0, imp.yi1 - imp.yi0, 5000,
                             FreeCAD.Vector(imp.xi0, imp.yi0, imp.sol))
    return forme.common(interieur)


def test_buses_et_lignes_au_dessus_de_la_hauteur_de_circulation_hors_du_couloir(jeu):
    p, modele = jeu
    imp = abri.Implantation(p)
    couloir = Part.makeBox(imp.xi1 - imp.xi0, abri.COULOIR, abri.HAUTEUR_LIBRE,
                           FreeCAD.Vector(imp.xi0, imp.yi0, imp.sol))
    assert abri.HAUTEUR_CIRCULATION <= abri.HAUTEUR_LIBRE
    for piece in _lavage(modele):
        dedans = _dans_l_abri(imp, piece.forme)
        if dedans.Volume > TOL:
            assert dedans.BoundBox.ZMin >= imp.sol + abri.HAUTEUR_CIRCULATION - TOL, piece.nom
        assert piece.forme.common(couloir).Volume < TOL, piece.nom
    # Les lignes entrent dans l’Abri, les buses y sont tout entières.
    for designation in ("Ligne de lavage", "Buse 8 VAN"):
        for piece in _de(modele, designation):
            if designation == "Buse 8 VAN":
                assert _dans_l_abri(imp, piece.forme).Volume == pytest.approx(
                    piece.forme.Volume), piece.nom


def test_les_lignes_entrent_par_leur_passage_pres_de_l_angle_arriere(jeu):
    """Ticket #47 : au plus court depuis le coffret de la nourrice, dans l’angle
    arrière du Pignon technique, plus par le passage des gaines."""
    p, modele = jeu
    imp = abri.Implantation(p)
    baies = {b.nom: b for b in imp.baies_pignon_technique()}
    passage = baies["Passage des lignes de lavage"]
    assert passage.u0 > baies["Passage des gaines"].u1
    assert passage.u1 < imp.yi1
    for zone in ZONES:
        traversent = [x for x in _de(modele, "Ligne de lavage", zone)
                      if x.forme.BoundBox.XMin < 0 < x.forme.BoundBox.XMax]
        assert len(traversent) == 1, zone
        b = traversent[0].forme.BoundBox
        assert passage.u0 <= b.YMin and b.YMax <= passage.u1, zone
        assert passage.z0 <= b.ZMin and b.ZMax <= passage.z1, zone


def _chevauche(a, b) -> bool:
    ba, bb = a.forme.BoundBox, b.forme.BoundBox
    if (ba.XMax - 0.5 < bb.XMin or bb.XMax - 0.5 < ba.XMin
            or ba.YMax - 0.5 < bb.YMin or bb.YMax - 0.5 < ba.YMin
            or ba.ZMax - 0.5 < bb.ZMin or bb.ZMax - 0.5 < ba.ZMin):
        return False
    return a.forme.common(b.forme).Volume >= 1.0


def test_le_lavage_ne_chevauche_ni_la_structure_ni_une_reservation_ni_le_nettoyage(jeu):
    _, modele = jeu
    lavage = _lavage(modele)
    autres = [x for x in modele.pieces if x.designation not in nettoyage.LAVAGE
              or x.groupe not in nettoyage.GROUPES]
    for piece in lavage:
        for autre in autres:
            assert not _chevauche(piece, autre), f"{piece.nom} × {autre.nom}"


# --- Le prix ----------------------------------------------------------------


@pytest.fixture(scope="module")
def prix():
    return table_versionnee()


@pytest.mark.parametrize("nom", list(JEUX))
def test_buses_adaptateurs_tes_tube_et_raccords_sont_chiffres(prix, nom):
    c = chiffrer(construire(JEUX[nom]), prix)
    lignes = [l for l in c.lignes if l.groupe in nettoyage.GROUPES
              and l.designation in nettoyage.LAVAGE]
    assert {l.designation for l in lignes} == nettoyage.LAVAGE
    assert [(l.designation, l.section) for l in lignes if l.montant is None] == []
    buses = [l for l in lignes if l.designation == "Buse 8 VAN"]
    assert sum(l.besoin for l in buses) == 8


# --- L’étape de montage ---------------------------------------------------------


def test_l_etape_lavage_suit_le_doublage_et_le_grillage_du_preau():
    noms = [e.nom for e in ETAPES]
    assert noms.index("Lavage") == noms.index("Grillage et filet") + 1
    assert noms.index("Lavage") > noms.index("Isolation et doublage")
    modele = construire(Parametres())
    for piece in _lavage(modele):
        assert etape(piece).nom == "Lavage", piece.nom
