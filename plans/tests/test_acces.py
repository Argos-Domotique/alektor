"""Les accès (ticket #5) : la Rampe des poules et l’escalier de meunier de la
porte de service, vérifiés sur la géométrie du modèle pour plusieurs jeux de
paramètres."""

import csv
import io
import math

import FreeCAD
import Part
import pytest

from alektor import abri, acces, preau
from alektor.export import csv_pieces
from alektor.modele import construire
from parametres import Parametres

JEUX = {
    "plancher 0,80 m": Parametres(hauteur_plancher=0.80),
    "plancher 1,30 m": Parametres(hauteur_plancher=1.30),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}
TOL = 1e-6
V = FreeCAD.Vector


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    return p, construire(p), abri.Implantation(p), preau.Implantation(p)


def _de(modele, designation):
    return [piece for piece in modele.pieces if piece.designation == designation]


def _boite(pieces):
    boite = FreeCAD.BoundBox()
    for piece in pieces:
        boite.add(piece.forme.BoundBox)
    return boite


def _dessus(piece):
    """La face supérieure d’une pièce (celle dont la normale monte le plus)."""
    return max(piece.forme.Faces, key=lambda f: f.normalAt(0, 0).z)


def _pente(piece):
    return math.degrees(math.acos(_dessus(piece).normalAt(0, 0).z))


def _porte(imp, genre):
    (baie,) = [b for b in imp.baies_facade() if b.genre == genre]
    return baie


def _volees(modele):
    """Les plateaux des volées de la Rampe, du haut (contre l’Abri) vers le
    bas."""
    return sorted(_de(modele, "Plateau de rampe"),
                  key=lambda x: -x.forme.BoundBox.YMax)


# --- Rampe -------------------------------------------------------------------


def test_rampe_de_40_cm_de_large_entre_ses_garde_corps(jeu):
    _, modele, _, _ = jeu
    volees = _volees(modele)
    assert volees
    garde_corps = _de(modele, "Garde-corps de rampe")
    for volee in volees:
        b = volee.forme.BoundBox
        assert b.XLength == pytest.approx(400)
        # Un garde-corps de chaque côté, au ras du plateau.
        cotes = [g.forme.BoundBox for g in garde_corps
                 if g.forme.BoundBox.YMin < b.YMax - 1
                 and g.forme.BoundBox.YMax > b.YMin + 1]
        assert any(c.XMax == pytest.approx(b.XMin) for c in cotes)
        assert any(c.XMin == pytest.approx(b.XMax) for c in cotes)


def test_pente_de_la_rampe_au_plus_30_degres(jeu):
    _, modele, _, _ = jeu
    for volee in _volees(modele):
        assert 0 < _pente(volee) <= 30 + 1e-6, volee.nom
        # La Rampe monte vers l’Abri (y croissant).
        assert _dessus(volee).normalAt(0, 0).y < 0


def test_tasseaux_tous_les_15_cm(jeu):
    _, modele, _, _ = jeu
    tasseaux = _de(modele, "Tasseau de rampe")
    assert tasseaux
    for volee in _volees(modele):
        b = volee.forme.BoundBox
        sur = sorted(
            (t.forme.BoundBox for t in tasseaux
             if b.YMin - TOL <= t.forme.BoundBox.Center.y <= b.YMax + TOL),
            key=lambda t: t.Center.y,
        )
        assert len(sur) >= 2, volee.nom
        pente = math.radians(_pente(volee))
        for t0, t1 in zip(sur, sur[1:]):
            le_long = (t1.Center.y - t0.Center.y) / math.cos(pente)
            assert le_long == pytest.approx(150, abs=0.5)
        for t in sur:
            assert t.XLength == pytest.approx(400)


def test_garde_corps_grillages_de_30_cm(jeu):
    _, modele, _, _ = jeu
    garde_corps = _de(modele, "Garde-corps de rampe")
    assert garde_corps
    for g in garde_corps:
        assert "Grillage" in g.materiau
        # 30 cm au-dessus du plateau ou du palier, partout le long.
        assert g.section == "hauteur 300"
    for volee in _volees(modele):
        b = volee.forme.BoundBox
        tranche = Part.makeBox(2000, 10, 10_000, V(b.XMin - 1000, b.Center.y - 5, 0))
        plateau = volee.forme.common(tranche).BoundBox.ZMax
        cotes = [
            g for g in garde_corps
            if g.forme.BoundBox.YMin < b.Center.y < g.forme.BoundBox.YMax
            and abs(g.forme.BoundBox.Center.x - b.Center.x) < 300
        ]
        assert len(cotes) == 2, volee.nom
        for cote in cotes:
            haut = cote.forme.common(tranche).BoundBox.ZMax
            assert haut - plateau == pytest.approx(300, abs=1), cote.nom


def test_palier_de_60_cm_tous_les_1_20_m_de_hauteur(jeu):
    _, modele, imp, _ = jeu
    paliers = _de(modele, "Plateau de palier de rampe")
    for palier in paliers:
        b = palier.forme.BoundBox
        assert (b.XLength, b.YLength) == (pytest.approx(600), pytest.approx(600))
    # Du terrain à la porte des poules, en passant par chaque palier : jamais
    # plus de 1,20 m de montée sans palier.
    niveaux = sorted([0.0, imp.sol, *(x.forme.BoundBox.ZMax for x in paliers)])
    assert max(b - a for a, b in zip(niveaux, niveaux[1:])) <= 1200 + TOL
    assert len(paliers) == math.ceil(imp.sol / 1200) - 1


def test_un_palier_de_rampe_des_que_le_sol_depasse_1_20_m():
    sans = construire(Parametres(hauteur_plancher=0.80))
    avec = construire(Parametres(hauteur_plancher=1.80))
    assert not _de(sans, "Plateau de palier de rampe")
    assert len(_de(avec, "Plateau de palier de rampe")) == 1


def test_rampe_droite_qui_arrive_face_a_la_porte_des_poules(jeu):
    _, modele, imp, _ = jeu
    porte = _porte(imp, "porte_poules")
    c0, c1, seuil, _ = porte.clair
    volees = _volees(modele)
    paliers = _de(modele, "Plateau de palier de rampe")
    # Aucun virage : volées et paliers dans l’axe de la porte.
    axe = (c0 + c1) / 2
    for piece in volees + paliers:
        assert piece.forme.BoundBox.Center.x == pytest.approx(axe), piece.nom
    # La volée du haut arrive au niveau du Sol, contre le bardage de la façade,
    # 5 cm sous le seuil de la porte.
    haut = volees[0].forme.BoundBox
    assert haut.YMax == pytest.approx(-abri.EXT)
    assert haut.ZMax == pytest.approx(imp.sol) == pytest.approx(seuil - 50)
    # Volées et paliers se suivent sans trou.
    morceaux = sorted(volees + paliers, key=lambda x: -x.forme.BoundBox.YMax)
    for a, b in zip(morceaux, morceaux[1:]):
        assert b.forme.BoundBox.YMax == pytest.approx(a.forme.BoundBox.YMin)
    # La volée du bas part du terrain.
    assert volees[-1].forme.BoundBox.ZMin == pytest.approx(0)


# --- Escalier de service ------------------------------------------------------


def test_palier_de_1_x_1_m_devant_la_porte_de_service(jeu):
    _, modele, imp, _ = jeu
    porte = _porte(imp, "porte_service")
    c0, c1, sol, _ = porte.clair
    platelage = _de(modele, "Lame de platelage")
    assert platelage
    b = _boite(platelage)
    assert b.XLength == pytest.approx(1000)
    assert b.YLength == pytest.approx(1000)
    assert b.ZMax == pytest.approx(sol)
    # Devant la porte : il la déborde des deux côtés, contre la façade.
    assert b.XMin <= c0 and b.XMax >= c1
    assert -abri.EXT - 20 <= b.YMax <= -abri.EXT
    # Garde-corps sur ses deux côtés.
    garde_corps = _de(modele, "Main courante de palier")
    assert len(garde_corps) == 2
    for g in garde_corps:
        assert g.forme.BoundBox.ZMax == pytest.approx(sol + 1000)


def test_escalier_de_meunier_demontable(jeu):
    _, modele, imp, _ = jeu
    limons = _de(modele, "Limon d’escalier de meunier")
    marches = _de(modele, "Marche d’escalier de meunier")
    assert len(limons) == 2
    for limon in limons:
        assert "démontable" in limon.materiau
        b = limon.forme.BoundBox
        assert b.ZMin == pytest.approx(0)
        assert math.degrees(math.atan2(b.ZLength, b.YLength)) == pytest.approx(
            acces.PENTE_ESCALIER, abs=5)
    # Le nombre de marches se calcule depuis la hauteur du Sol : contremarches
    # égales, au plus 20 cm, la dernière est le palier.
    contremarches = math.ceil(imp.sol / acces.CONTREMARCHE_MAX - 1e-9)
    assert len(marches) == contremarches - 1
    niveaux = sorted([0.0, imp.sol, *(m.forme.BoundBox.ZMax for m in marches)])
    hauteurs = [b - a for a, b in zip(niveaux, niveaux[1:])]
    assert max(hauteurs) <= acces.CONTREMARCHE_MAX + TOL
    assert max(hauteurs) - min(hauteurs) == pytest.approx(0, abs=0.5)
    # L’escalier descend du palier vers l’avant du Préau.
    platelage = _boite(_de(modele, "Lame de platelage"))
    escalier = _boite(limons + marches)
    assert escalier.YMax == pytest.approx(platelage.YMin)
    assert platelage.XMin < escalier.XMin and escalier.XMax < platelage.XMax


# --- Sous le Préau -----------------------------------------------------------


def test_le_preau_s_allonge_pour_que_la_rampe_y_tienne():
    defaut = preau.Implantation(Parametres())
    assert defaut.D == pytest.approx(4000)
    haut = preau.Implantation(Parametres(hauteur_plancher=1.80))
    assert haut.D == pytest.approx(4900)
    assert haut.D % 100 == pytest.approx(0)
    # Une profondeur demandée plus grande est gardée.
    grand = preau.Implantation(Parametres(hauteur_plancher=1.80, preau_profondeur=5))
    assert grand.D == pytest.approx(5000)


def test_rampe_et_escalier_tiennent_sous_le_preau(jeu):
    _, modele, _, pimp = jeu
    accès = modele.groupe(acces.GROUPE)
    assert accès
    interieur = (
        pimp.X0 + preau.RETRAIT, pimp.X1 - preau.RETRAIT,
        pimp.Y0 + preau.RETRAIT, -abri.EXT,
    )
    for piece in accès:
        b = piece.forme.BoundBox
        assert interieur[0] - TOL <= b.XMin and b.XMax <= interieur[1] + TOL, piece.nom
        assert interieur[2] - TOL <= b.YMin and b.YMax <= interieur[3] + TOL, piece.nom
    for piece in modele.groupe("Pieux"):
        if "palier" in piece.nom:
            c = piece.forme.BoundBox.Center
            assert interieur[0] < c.x < interieur[1], piece.nom
            assert interieur[2] < c.y < interieur[3], piece.nom


def test_on_aborde_le_pied_de_la_rampe_et_de_l_escalier(jeu):
    """Devant le pied de la Rampe et de l’escalier, 50 cm libres : rien ne
    gêne, ni poteau, ni lisse, ni grillage."""
    _, modele, _, _ = jeu
    for pieds in (_de(modele, "Plateau de rampe"),
                  _de(modele, "Limon d’escalier de meunier")):
        b = _boite(pieds)
        abord = Part.makeBox(b.XLength, acces.DEGAGEMENT, 1000,
                             V(b.XMin, b.YMin - acces.DEGAGEMENT, 0))
        for piece in modele.pieces:
            if piece.groupe == "Pieux" or piece.designation == "Jupe anti-renard":
                continue
            forme = piece.forme
            if forme.BoundBox.intersect(abord.BoundBox):
                assert forme.common(abord).Volume < TOL, piece.nom


def test_poteaux_des_paliers_sur_pieux_vissés(jeu):
    _, modele, _, _ = jeu
    poteaux = _de(modele, "Poteau de palier")
    assert poteaux
    pieux = modele.groupe("Pieux")
    for poteau in poteaux:
        b = poteau.forme.BoundBox
        assert b.ZMin == pytest.approx(100)
        assert any(
            p.forme.BoundBox.isInside(b.Center.x, b.Center.y, 0) for p in pieux
        ), poteau.nom


def test_pieces_des_acces_dans_la_liste_des_pieces(jeu):
    _, modele, _, _ = jeu
    lignes = list(csv.DictReader(io.StringIO(csv_pieces(modele)), delimiter=";"))
    assert acces.GROUPE in {ligne["groupe"] for ligne in lignes}
    designations = {ligne["designation"] for ligne in lignes}
    for attendu in (
        "Plateau de rampe", "Longeron de rampe", "Tasseau de rampe",
        "Garde-corps de rampe", "Lame de platelage", "Solive de palier",
        "Poteau de palier", "Limon d’escalier de meunier",
        "Marche d’escalier de meunier", "Main courante de palier",
    ):
        assert attendu in designations


@pytest.mark.parametrize("hauteur", [0.80, 1.80])
def test_aucune_piece_des_acces_ne_chevauche_une_autre(hauteur):
    modele = construire(Parametres(hauteur_plancher=hauteur))
    pieces = [(x, x.forme) for x in modele.pieces]
    for i, (a, fa) in enumerate(pieces):
        ba = fa.BoundBox
        for b, fb in pieces[i + 1:]:
            # Les pieux des paliers comptent : leurs platines ne doivent pas
            # toucher celles du châssis ni du Préau.
            if acces.GROUPE not in (a.groupe, b.groupe) and not (
                "palier" in a.nom or "palier" in b.nom
            ):
                continue
            if a.fixation or b.fixation:
                continue  # un boulon traverse ce qu’il fixe : test_quincaillerie
            bb = fb.BoundBox
            if (
                ba.XMax - 0.5 < bb.XMin or bb.XMax - 0.5 < ba.XMin
                or ba.YMax - 0.5 < bb.YMin or bb.YMax - 0.5 < ba.YMin
                or ba.ZMax - 0.5 < bb.ZMin or bb.ZMax - 0.5 < ba.ZMin
            ):
                continue
            assert fa.common(fb).Volume < 1.0, f"{a.nom} × {b.nom}"
