"""Le Nettoyage dans le plénum (ticket #27) : le vrai tapis et les vrais Bacs
de rétention, vérifiés sur la géométrie du modèle pour plusieurs jeux de
paramètres."""

from collections import Counter

import FreeCAD
import Part
import pytest

from alektor import abri, export, nettoyage, reservations
from alektor.chiffrage import chiffrer
from alektor.etapes import ETAPES, etape
from alektor.export import glb
from alektor.modele import construire
from alektor.prix import table_versionnee
from lecture_glb import lire
from parametres import Parametres

JEUX = {
    "plancher 0,80 m": Parametres(hauteur_plancher=0.80),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}
TOL = 1e-6
V = FreeCAD.Vector

# Par bande : ce que la spec demande, et combien.
PAR_BANDE = {
    "Fond de bac": 1,
    "Membrane de bac": 1,
    "Évacuation de bac": 1,
    "Bande du tapis": 1,
    "Rouleau du fond": 1,
    "Tendeur à vis": 2,
    "Racleur": 1,
}
# Communs aux bandes.
COMMUNS = {
    "Rouleau extérieur": 1,
    "Motoréducteur du tapis": 1,
    "Capteur de rotation": 1,
}
# Ce qui tient dans le plénum, sous les lambourdes.
DANS_LE_PLENUM = ("Fond de bac", "Tasseau de bac", "Rive de bac", "Membrane de bac",
                  "Bande du tapis", "Rouleau du fond", "Rouleau extérieur")
RETIREES = ("Tapis", "Racleur", "Moteur du tapis", "Bac de rétention")


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    return p, construire(p)


def _de(modele, designation):
    return [x for x in nettoyage.pieces(modele) if x.designation == designation]


def _dans(petite, grande, tol=TOL):
    return (grande.YMin - tol <= petite.YMin and petite.YMax <= grande.YMax + tol)


def test_le_groupe_nettoyage_montre_chaque_piece_par_bande(jeu):
    p, modele = jeu
    imp = abri.Implantation(p)
    comptes = Counter(x.designation for x in nettoyage.pieces(modele))
    for designation, n in PAR_BANDE.items():
        assert comptes[designation] == n * p.bandes_tapis, designation
    for designation, n in COMMUNS.items():
        assert comptes[designation] == n, designation
    # Des tasseaux sous chaque fond, des rives autour, deux paliers par rouleau.
    assert comptes["Tasseau de bac"] >= 2 * p.bandes_tapis
    assert comptes["Rive de bac"] == 4 * p.bandes_tapis
    assert comptes["Palier"] == 2 * (p.bandes_tapis + 1)
    # Chaque pièce d’une bande est dans sa bande.
    for k, (y0, y1) in enumerate(imp.bandes(), 1):
        bande = FreeCAD.BoundBox(-1e5, y0, -1e5, 1e5, y1, 1e5)
        for designation in PAR_BANDE:
            pieces = [x for x in _de(modele, designation) if f"bande {k} " in x.nom + " "]
            assert len(pieces) == PAR_BANDE[designation], (designation, k)
            for piece in pieces:
                assert _dans(piece.forme.BoundBox, bande), piece.nom


def test_chaque_piece_du_nettoyage_a_un_materiau_reel(jeu):
    _, modele = jeu
    for piece in nettoyage.pieces(modele):
        assert piece.materiau in export.MATERIAUX, piece.nom
        assert not piece.materiau.startswith(export.PREFIXE_RESERVATION), piece.nom
        assert piece.forme.Volume > 0, piece.nom


def test_les_reservations_remplacees_n_existent_plus(jeu):
    _, modele = jeu
    designations = {x.designation for x in modele.groupe(reservations.GROUPE)}
    for retiree in RETIREES:
        assert retiree not in designations
        assert retiree not in reservations.COULEURS
    for restante in ("Coffret technique",):
        assert restante in designations


def test_bande_rouleaux_et_bac_tiennent_dans_le_plenum_sous_les_lambourdes(jeu):
    p, modele = jeu
    chassis = p.hauteur_plancher * 1000
    lambourdes = min(x.forme.BoundBox.ZMin for x in modele.groupe(abri.PLANCHER)
                     if x.designation == "Lambourde")
    assert lambourdes == pytest.approx(chassis + abri.LISSE_APPUI[1])
    for designation in DANS_LE_PLENUM:
        pieces = _de(modele, designation)
        assert pieces, designation
        for piece in pieces:
            b = piece.forme.BoundBox
            assert b.ZMin >= chassis - TOL, piece.nom
            assert b.ZMax <= lambourdes + TOL, piece.nom


def test_les_rouleaux_font_60_a_76_mm(jeu):
    _, modele = jeu
    for piece in _de(modele, "Rouleau du fond") + _de(modele, "Rouleau extérieur"):
        b = piece.forme.BoundBox
        assert 60 <= b.XLength <= 76 + 1, piece.nom
        assert b.XLength == pytest.approx(b.ZLength, abs=1), piece.nom


def test_la_bande_sort_par_le_pignon_technique_jusqu_au_racleur(jeu):
    _, modele = jeu
    racleurs = _de(modele, "Racleur")
    for bande in _de(modele, "Bande du tapis"):
        b = bande.forme.BoundBox
        assert b.XMin < -abri.EXT, bande.nom
        (racleur,) = [r for r in racleurs if _dans(r.forme.BoundBox, b, tol=50)]
        # La lame, la première vue du dehors, touche la bande ; la cornière et les
        # ressorts sont derrière, sous la bande.
        lame = racleur.forme.BoundBox.XMin + nettoyage.LAME[0]
        assert lame <= b.XMin + TOL and b.XMin - lame < 5, racleur.nom


def test_le_fond_des_bacs_descend_de_2_pourcent_vers_le_pignon_technique(jeu):
    _, modele = jeu
    for fond in _de(modele, "Fond de bac"):
        b = fond.forme.BoundBox
        # Une plaque d’épaisseur constante : sa boîte monte de la pente.
        assert (b.ZLength - nettoyage.FOND) / b.XLength == pytest.approx(
            nettoyage.PENTE, abs=1e-4), fond.nom


def _membrane_dessus(membrane, x, y):
    """Le dessus de la membrane à la verticale de (x, y)."""
    fil = Part.makeBox(0.2, 0.2, 2e5, V(x - 0.1, y - 0.1, -1e5))
    return membrane.forme.common(fil).BoundBox.ZMax


def test_chaque_bac_de_retention_s_evacue_a_son_point_bas_sans_seuil(jeu):
    """Ticket #40 : l’eau ne croupit plus au fond des bacs. L’évacuation est
    contre la rive du point bas, et son entrée n’est pas plus haute que le
    point le plus bas de la membrane : aucun volume d’eau retenu sous elle.
    Plus aucun trop-plein."""
    p, modele = jeu
    designations = {x.designation for x in nettoyage.pieces(modele)}
    assert "Trop-plein" not in designations
    evacuations = _de(modele, "Évacuation de bac")
    assert len(evacuations) == p.bandes_tapis
    for evacuation in evacuations:
        e = evacuation.forme.BoundBox
        lieu = " bande " + evacuation.nom.split(" bande ")[1].split()[0] + " "
        (membrane,) = [x for x in _de(modele, "Membrane de bac") if lieu in x.nom + " "]
        m = membrane.forme.BoundBox
        # Le point bas : au pied du relevé de la rive de bout, côté console.
        # La membrane passe par-dessus la rive et retombe devant elle.
        x_pied = m.XMin + nettoyage.MEMBRANE + nettoyage.RIVE[0] + nettoyage.MEMBRANE
        assert e.XMin - x_pied <= 1, evacuation.nom
        # Le plus bas de la membrane, à côté du trou, au pied de ce relevé.
        y_cote = e.YMax + 10
        point_bas = _membrane_dessus(membrane, x_pied + 0.2, y_cote)
        assert point_bas == pytest.approx(min(
            _membrane_dessus(membrane, x, y_cote)
            for x in (x_pied + 0.2, (m.XMin + m.XMax) / 2, m.XMax - 50)), abs=TOL)
        assert e.ZMax <= point_bas + TOL, evacuation.nom
        # Elle traverse le fond et sort dessous.
        (fond,) = [x for x in _de(modele, "Fond de bac") if lieu in x.nom + " "]
        assert e.ZMin < fond.forme.BoundBox.ZMin, evacuation.nom


def test_le_moteur_est_sur_le_rouleau_exterieur_et_le_capteur_sur_un_rouleau_du_fond(jeu):
    _, modele = jeu
    (rouleau,) = _de(modele, "Rouleau extérieur")
    (moteur,) = _de(modele, "Motoréducteur du tapis")
    (capteur,) = _de(modele, "Capteur de rotation")
    r, m, c = rouleau.forme.BoundBox, moteur.forme.BoundBox, capteur.forme.BoundBox
    assert m.XMin <= r.Center.x <= m.XMax and m.ZMin <= r.Center.z <= m.ZMax
    # Son arbre creux est enfilé sur l’axe, au-delà de la dernière rive, sans
    # recouvrir le rouleau (ticket #49).
    rives = max(x.forme.BoundBox.YMax for x in _de(modele, "Rive de bac"))
    assert m.YMin >= rives
    assert m.YMin < r.YMax <= m.YMax
    assert moteur.forme.common(rouleau.forme).Volume < 1.0
    fonds = [x.forme.BoundBox for x in _de(modele, "Rouleau du fond")]
    # Couché face au flanc du rouleau, à portée de l’aimant, sur la bande de
    # rouleau que le tapis laisse nue.
    bande = min(x.forme.BoundBox.YMin for x in _de(modele, "Bande du tapis"))
    assert c.YMax <= bande
    jeux = [f.XMin + (f.XLength - nettoyage.ROULEAU) / 2 - c.XMax for f in fonds]
    assert any(nettoyage.AIMANT[1] < j <= nettoyage.AIMANT[1] + 5 for j in jeux)


def test_chaque_palier_porte_sur_une_cale_ou_sur_sa_rive_entaillee(jeu):
    """Le palier du commerce a son axe à 20 mm de sa semelle (ticket #49) : une
    cale le met à hauteur d’axe, ou la rive est entaillée si la place manque."""
    _, modele = jeu
    supports = _de(modele, "Cale de palier") + _de(modele, "Rive de bac")
    for palier in _de(modele, "Palier"):
        assert min(palier.forme.distToShape(s.forme)[0] for s in supports) < 0.01, palier.nom
        for s in supports:
            assert palier.forme.common(s.forme).Volume < 1.0, (palier.nom, s.nom)


def _chevauche(a, b) -> bool:
    ba, bb = a.forme.BoundBox, b.forme.BoundBox
    if (ba.XMax - 0.5 < bb.XMin or bb.XMax - 0.5 < ba.XMin
            or ba.YMax - 0.5 < bb.YMin or bb.YMax - 0.5 < ba.YMin
            or ba.ZMax - 0.5 < bb.ZMin or bb.ZMax - 0.5 < ba.ZMin):
        return False
    return a.forme.common(b.forme).Volume >= 1.0


def test_aucune_piece_du_nettoyage_ne_chevauche_la_structure_ni_une_reservation(jeu):
    _, modele = jeu
    autres = [x for x in modele.pieces if x.groupe not in nettoyage.GROUPES]
    for piece in nettoyage.pieces(modele):
        for autre in autres:
            assert not _chevauche(piece, autre), f"{piece.nom} × {autre.nom}"


@pytest.fixture(scope="module")
def prix():
    return table_versionnee()


@pytest.mark.parametrize("nom", list(JEUX))
def test_chaque_piece_du_nettoyage_a_un_prix(prix, nom):
    c = chiffrer(construire(JEUX[nom]), prix)
    lignes = [l for l in c.lignes if l.groupe in nettoyage.GROUPES]
    assert {l.designation for l in lignes} >= set(PAR_BANDE) | set(COMMUNS)
    assert [(l.designation, l.section) for l in lignes if l.montant is None] == []


def test_les_etapes_du_plenum_remplacent_plancher_et_plenum():
    noms = [e.nom for e in ETAPES]
    assert "Plancher et plénum" not in noms
    i = noms.index("Lisses d’appui")
    assert noms[i:i + 3] == ["Lisses d’appui", "Nettoyage du plénum",
                             "Lambourdes et caillebotis"]
    modele = construire(Parametres())
    numero = {e.nom: e.numero for e in ETAPES}
    for piece in nettoyage.pieces(modele):
        if piece.designation not in (nettoyage.SUR_LA_CONSOLE | nettoyage.NOURRICE
                                     | nettoyage.LAVAGE):
            assert etape(piece).nom == "Nettoyage du plénum", piece.nom
    for piece in modele.pieces:
        if piece.designation == "Lisse d’appui":
            assert etape(piece).nom == "Lisses d’appui"
        elif piece.designation in ("Lambourde", "Panneau de caillebotis", "Lisse de rive"):
            assert etape(piece).nom == "Lambourdes et caillebotis"
    assert numero["Console"] < numero["Lisses d’appui"]


def test_la_legende_donne_les_materiaux_du_nettoyage():
    modele = construire(Parametres())
    document, _ = lire(glb(modele))
    noms = {m["name"] for m in document["materials"]}
    for piece in nettoyage.pieces(modele):
        assert piece.materiau in noms, piece.nom


def test_le_bout_des_tasseaux_cote_fond_porte_sur_son_appui(jeu):
    """Le bout côté fond s’arrêtait 41 mm avant la dernière traverse, dans le
    vide : un appui vissé contre elle le porte (relecture du 13 décembre 2026)."""
    _, modele = jeu
    porteurs = [x.forme for x in modele.groupe("Châssis")]
    porteurs += [x.forme for x in _de(modele, "Appui des tasseaux")]
    for tasseau in _de(modele, "Tasseau de bac"):
        b = tasseau.forme.BoundBox
        bout = tasseau.forme.common(Part.makeBox(150, b.YLength + 2, b.ZLength + 2,
                                                 V(b.XMax - 150, b.YMin - 1, b.ZMin - 1)))
        assert min(bout.distToShape(f)[0] for f in porteurs) < 0.01, tasseau.nom


def test_la_membrane_passe_par_dessus_les_rives(jeu):
    """Elle étanche et protège leur bois : elle couvre leur dessus."""
    _, modele = jeu
    membranes = _de(modele, "Membrane de bac")
    for rive in _de(modele, "Rive de bac"):
        b = rive.forme.BoundBox
        (membrane,) = [m for m in membranes if m.nom.split("bande ")[1].split()[0]
                       == rive.nom.split("bande ")[1].split()[0]]
        x, y = b.Center.x, b.Center.y
        bois = _membrane_dessus(rive, x, y)
        assert _membrane_dessus(membrane, x, y) == pytest.approx(bois + nettoyage.MEMBRANE, abs=0.05), rive.nom


def test_rien_n_arrete_les_fientes_sous_la_lame_du_racleur(jeu):
    """La cornière passe derrière la lame : devant, elle faisait une tablette de 40 mm."""
    _, modele = jeu
    for racleur in _de(modele, "Racleur"):
        b = racleur.forme.BoundBox
        # Du côté où tombent les fientes, une seule face, d’un bout à l’autre de la
        # lame : rien ne dépasse devant que la tête des boulons, à part.
        face = Part.makeBox(1, b.YLength - 2, b.ZLength - 2, V(b.XMin, b.YMin + 1, b.ZMin + 1))
        assert racleur.forme.common(face).Volume == pytest.approx(face.Volume, rel=0.02), racleur.nom


def test_le_motoreducteur_est_sous_son_capot(jeu):
    """Son moteur n’est donné que pour IP40 : la pluie ne doit pas l’atteindre."""
    _, modele = jeu
    (moteur,) = _de(modele, "Motoréducteur du tapis")
    (capot,) = _de(modele, "Capot du motoréducteur")
    m, c = moteur.forme.BoundBox, capot.forme.BoundBox
    assert c.XMin < m.XMin and m.XMax < c.XMax and c.ZMax > m.ZMax
    assert capot.forme.common(moteur.forme).Volume < 1.0
