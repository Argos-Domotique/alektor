"""La nourrice du Lavage : sortie de la console (ticket #35), puis du Préau
(ticket #47) pour un coffret étroit et debout sur le mur du Pignon technique,
dans son angle arrière, au-dessus de la PHE. On l’ouvre debout derrière
l’Abri, hors de l’enclos ; ses organes sont à hauteur de main ; ses deux
lignes entrent dans l’Abri au plus court ; le réglage du réducteur est
recalculé depuis cette place."""

from collections import Counter

import FreeCAD
import Part
import pytest

from alektor import abri, nettoyage, pignon, preau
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
# Ce que le coffret contient, et combien.
ORGANES = {
    "Réducteur de pression": 1,
    "Manomètre": 1,
    "Nourrice": 1,
    "Vanne à bille motorisée": 2,
    "Robinet de purge": 1,
}
# Ce qu’on lit ou manœuvre : à hauteur de main, au-dessus du sol (mm).
A_LA_MAIN = ("Manomètre", "Vanne à bille motorisée", "Robinet de purge")
HAUTEUR_DE_MAIN = (900, 1600)
# Où l’on se tient devant la porte : la largeur d’une personne, un pas de
# profondeur, debout ; au-dessus de la jupe anti-renard posée à plat.
DEBOUT = (600, 600, 1900)
DEBOUT_DEPUIS_LA_PORTE = 30
DEBOUT_AU_DESSUS_DU_SOL = 10
# La longueur de chaque ligne, de sa vanne à son bouchon, quand le coffret
# était sur le Préau (ticket #35), en mm.
AVANT = {
    "plancher 0,80 m": {"façade": 8547, "arrière": 8522},
    "plancher 1,80 m": {"façade": 8547, "arrière": 8522},
    "20 poules": {"façade": 7860, "arrière": 7835},
    "40 poules": {"façade": 9235, "arrière": 9210},
}


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    return request.param, p, construire(p)


def _de(modele, designation, zone=None):
    return [x for x in nettoyage.pieces(modele) if x.designation == designation
            and (zone is None or f" {zone} " in f" {x.nom} ")]


def _coffret(modele):
    (coffret,) = _de(modele, "Coffret de la nourrice")
    return coffret.forme.BoundBox


def _dans(b, c, tol=TOL) -> bool:
    return (c.XMin - tol <= b.XMin and b.XMax <= c.XMax + tol
            and c.YMin - tol <= b.YMin and b.YMax <= c.YMax + tol
            and c.ZMin - tol <= b.ZMin and b.ZMax <= c.ZMax + tol)


def test_plus_rien_de_la_nourrice_sur_la_console(jeu):
    _, p, modele = jeu
    c = pignon.Console.depuis(p)
    assert not nettoyage.NOURRICE & nettoyage.SUR_LA_CONSOLE
    assert not _de(modele, "Platine de la nourrice")
    console = [x for x in modele.pieces if x.groupe == pignon.GROUPE]
    for piece in _de(modele, "Coffret de la nourrice") + [
            x for x in nettoyage.pieces(modele) if x.designation in ORGANES]:
        b = piece.forme.BoundBox
        # Rien sur le plateau, rien posé sur un bras : le coffret tient au mur.
        assert b.XMin > c.x0 + pignon.PLATEAU_LARGEUR, piece.nom
        for autre in console:
            assert piece.forme.distToShape(autre.forme)[0] > 100, (piece.nom, autre.nom)


def test_le_coffret_est_sur_le_pignon_technique_dans_son_angle_arriere(jeu):
    _, p, modele = jeu
    imp = abri.Implantation(p)
    pimp = preau.Implantation(p)
    c = _coffret(modele)
    # Contre le bardage du Pignon technique, dehors.
    assert -abri.EXT - 10 <= c.XMax < -abri.EXT
    # Dans son angle arrière : la porte au droit du mur arrière, le reste
    # contre le pignon.
    assert c.YMin < imp.P + abri.EXT <= c.YMax
    assert c.YMin > imp.P - 400
    # Il ne dépasse pas de la face du Préau (son côté gauche).
    assert c.XMin >= pimp.X0
    assert c.ZMin >= p.phe * 1000 - TOL


def test_devant_la_porte_on_se_tient_debout_hors_de_l_enclos(jeu):
    _, p, modele = jeu
    imp = abri.Implantation(p)
    c = _coffret(modele)
    largeur, profondeur, hauteur = DEBOUT
    y0 = c.YMax + DEBOUT_DEPUIS_LA_PORTE
    debout = Part.makeBox(largeur, profondeur, hauteur - DEBOUT_AU_DESSUS_DU_SOL,
                          FreeCAD.Vector(c.Center.x - largeur / 2, y0, DEBOUT_AU_DESSUS_DU_SOL))
    # Hors de l’enclos : au-delà du grillage qui ferme le dessous de l’Abri.
    assert y0 > imp.P + preau.DEGAGEMENT_ABRI + preau.MAILLE
    d = debout.BoundBox
    for piece in modele.pieces:
        b = piece.forme.BoundBox
        if (b.XMax < d.XMin or d.XMax < b.XMin or b.YMax < d.YMin or d.YMax < b.YMin
                or b.ZMax < d.ZMin or d.ZMax < b.ZMin):
            continue
        assert piece.forme.common(debout).Volume < 1.0, piece.nom


@pytest.mark.parametrize("nom", ["plancher 0,80 m", "20 poules", "40 poules"])
def test_manometre_vannes_et_purge_a_hauteur_de_main(nom):
    modele = construire(JEUX[nom])
    bas, haut = HAUTEUR_DE_MAIN
    for designation in A_LA_MAIN:
        for piece in _de(modele, designation):
            b = piece.forme.BoundBox
            assert bas <= b.ZMin and b.ZMax <= haut, (piece.nom, b.ZMin, b.ZMax)


def test_avec_une_phe_haute_le_coffret_reste_au_plus_bas_au_dessus_d_elle():
    """Plancher à 1,80 m : la PHE passe d’abord ; le coffret est au plus bas
    qu’elle permet, et un marchepied reste à prévoir (point ouvert)."""
    p = JEUX["plancher 1,80 m"]
    c = _coffret(construire(p))
    assert c.ZMin == pytest.approx(p.phe * 1000 + nettoyage.COFFRET_DESSOUS)
    assert c.ZMin > HAUTEUR_DE_MAIN[1]


def test_les_organes_de_la_nourrice_sont_dans_son_coffret_dans_l_ordre(jeu):
    _, _, modele = jeu
    c = _coffret(modele)
    comptes = Counter(x.designation for x in nettoyage.pieces(modele))
    for designation, n in ORGANES.items():
        assert comptes[designation] == n, designation
    for designation in ORGANES:
        for piece in _de(modele, designation):
            assert _dans(piece.forme.BoundBox, c), piece.nom
    # De bas en haut, dans le sens de l’eau : le réducteur, le manomètre, la
    # purge au point bas de la nourrice, puis les vannes.
    centre = {d: min(x.forme.BoundBox.Center.z for x in _de(modele, d))
              for d in ("Réducteur de pression", "Manomètre", "Robinet de purge",
                        "Vanne à bille motorisée")}
    assert list(centre) == sorted(centre, key=centre.get)


def test_l_arrivee_va_du_coffret_technique_au_coffret_de_la_nourrice(jeu):
    _, _, modele = jeu
    (technique,) = [x for x in modele.pieces if x.designation == "Coffret technique"]
    tubes = _de(modele, "Arrivée de la nourrice")
    coudes = _de(modele, "Coude de l’arrivée")
    (coffret,) = _de(modele, "Coffret de la nourrice")
    (reducteur,) = _de(modele, "Réducteur de pression")
    # Un tube PE 25 ne fait pas d’angle droit (ticket #52) : trois tubes droits, un
    # coude entre deux, chaque bout à sa butée dans son raccord.
    assert len(tubes) == 3 and len(coudes) == 2
    for coude, a, b in zip(coudes, tubes, tubes[1:]):
        for tube in (a, b):
            assert 0 < coude.forme.common(tube.forme).Volume, (coude.nom, tube.nom)
    butee = nettoyage.RACCORD[1] - nettoyage.EMBOITEMENT
    assert tubes[0].forme.distToShape(technique.forme)[0] == pytest.approx(butee, abs=0.01)
    assert tubes[2].forme.distToShape(reducteur.forme)[0] == pytest.approx(butee, abs=0.01)
    for piece in tubes + coudes:
        assert piece.forme.common(coffret.forme).Volume < 1.0, piece.nom  # il entre par un trou


def test_les_lignes_partent_du_coffret_de_la_nourrice(jeu):
    _, _, modele = jeu
    c = _coffret(modele)
    for zone in ZONES:
        (raccord,) = _de(modele, "Raccord de la vanne", zone)
        (vanne,) = _de(modele, "Vanne à bille motorisée", zone)
        assert raccord.forme.distToShape(vanne.forme)[0] < 0.01, zone
        r = raccord.forme.BoundBox
        assert c.XMin < r.Center.x < c.XMax and c.YMin < r.Center.y < c.YMax, zone
        # Il tient dans le coffret ; le tube sort par le dessus, par un trou.
        assert _dans(r, c), zone
        premier = min(_de(modele, "Ligne de lavage", zone), key=lambda x: x.forme.BoundBox.ZMin)
        (coffret,) = _de(modele, "Coffret de la nourrice")
        assert premier.forme.BoundBox.ZMin < c.ZMax < premier.forme.BoundBox.ZMax, zone
        assert premier.forme.common(coffret.forme).Volume < 1.0, zone


def test_les_lignes_montent_du_coffret_et_entrent_au_plus_court(jeu):
    nom, p, modele = jeu
    imp = abri.Implantation(p)
    c = _coffret(modele)
    for zone, mur in zip(ZONES, ("façade", "arrière")):
        dehors = [x.forme.BoundBox for x in _de(modele, "Ligne de lavage", zone)
                  if x.forme.BoundBox.XMax < -abri.EXT]
        assert dehors, zone
        # Dehors, elles montent droit du coffret, contre le pignon : rien
        # au-dessus de la console ni de son coffret technique.
        for b in dehors:
            assert b.ZMin >= c.ZMin and b.ZMax > c.ZMax, zone
            assert b.XMin >= c.XMin - TOL, zone
        # Plus court que depuis le Préau.
        vanne = {m: v for m, v in nettoyage.Nourrice.depuis(
            p, nettoyage.Console.depuis(p, nettoyage.Plenum.depuis(p))).vannes().items()}[mur]
        ligne = nettoyage.Ligne.depuis(imp, mur, vanne)
        assert nettoyage._longueur(ligne.chemin) < AVANT[nom][mur], zone


def _chevauche(a, b) -> bool:
    ba, bb = a.forme.BoundBox, b.forme.BoundBox
    if (ba.XMax - 0.5 < bb.XMin or bb.XMax - 0.5 < ba.XMin
            or ba.YMax - 0.5 < bb.YMin or bb.YMax - 0.5 < ba.YMin
            or ba.ZMax - 0.5 < bb.ZMin or bb.ZMax - 0.5 < ba.ZMin):
        return False
    return a.forme.common(b.forme).Volume >= 1.0


def test_la_nourrice_ne_chevauche_rien(jeu):
    """Un tube et le raccord où il s’emboîte se recouvrent, rien d’autre."""
    _, _, modele = jeu
    nourrice = [x for x in nettoyage.pieces(modele)
                if x.designation in nettoyage.NOURRICE]
    for piece in nourrice:
        for autre in modele.pieces:
            if autre is not piece and not {piece.designation, autre.designation} <= {
                    "Arrivée de la nourrice", "Coude de l’arrivée"}:
                assert not _chevauche(piece, autre), f"{piece.nom} × {autre.nom}"


# --- La pression ----------------------------------------------------------------


def test_le_reglage_du_reducteur_est_recalcule_depuis_la_nouvelle_place(jeu):
    _, p, modele = jeu
    h = nettoyage.hydraulique(p)
    (nourrice,) = _de(modele, "Nourrice")
    buses = _de(modele, "Buse 8 VAN", f"zone {h.mur}")
    # L’axe de la nourrice : celui du té et du coude dont partent les vannes.
    axe = nourrice.forme.BoundBox.ZMax - nettoyage.NOURRICE_DEPART
    denivele = buses[0].forme.BoundBox.ZMin - axe
    assert h.denivele == pytest.approx(denivele / 1000, abs=0.005)
    assert h.montee == pytest.approx(h.denivele * 0.0981, abs=0.001)
    assert 0 < h.tuyau < 0.15
    assert h.reglage == pytest.approx(nettoyage.PRESSION_BUSES + h.montee + h.tuyau, abs=0.05)
    assert h.reglage == pytest.approx(2.4, abs=0.05)


# --- Le prix et l’étape ---------------------------------------------------------


@pytest.mark.parametrize("nom", list(JEUX))
def test_le_coffret_et_la_nourrice_sont_chiffres(nom):
    c = chiffrer(construire(JEUX[nom]), table_versionnee())
    lignes = [l for l in c.lignes if l.groupe in nettoyage.GROUPES
              and l.designation in nettoyage.NOURRICE]
    assert {l.designation for l in lignes} == nettoyage.NOURRICE
    assert [(l.designation, l.section) for l in lignes if l.montant is None] == []


def test_le_coffret_et_la_nourrice_se_posent_a_l_etape_lavage():
    noms = [e.nom for e in ETAPES]
    assert noms.index("Lavage") > noms.index("Isolation et doublage")
    modele = construire(Parametres())
    for piece in nettoyage.pieces(modele):
        if piece.designation in nettoyage.NOURRICE:
            assert etape(piece).nom == "Lavage", piece.nom
