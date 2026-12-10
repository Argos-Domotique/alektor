"""Les Réservations et le Pignon technique (ticket #6), vérifiés sur la
géométrie du modèle pour plusieurs jeux de paramètres."""

import csv
import io
from pathlib import Path

import FreeCAD
import Part
import pytest

from alektor import abri, pignon, preau, reservations
from alektor.export import csv_pieces, csv_reservations, glb
from alektor.modele import construire
from lecture_glb import lire
from parametres import Parametres

JEUX = {
    "plancher 0,80 m": Parametres(hauteur_plancher=0.80),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}
TOL = 1e-6

# Chaque Réservation de la spec, par sa désignation.
ATTENDUES = (
    "Porte abri → préau",
    "Trappe préau → Parc A",
    "Trappe préau → Parc B",
    "Tapis",
    "Racleur",
    "Moteur du tapis",
    "Buse de lavage",
    "Bac de rétention",
    "Filtre",
    "Bac à fientes",
    "Coffret technique",
    "Départ d’épandage",
    "Gaine eau",
    "Gaine 230 V",
    "Gaine signaux",
    "Lecteur RFID",
    "Gouttière des œufs",
    "Point de comptage des œufs",
    "Câble chauffant des pipettes",
    "Éclairage d’hiver",
)


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    return p, construire(p)


def _de(modele, designation):
    return [x for x in modele.groupe(reservations.GROUPE) if x.designation == designation]


def _boite(pieces):
    boite = FreeCAD.BoundBox()
    for piece in pieces:
        boite.add(piece.forme.BoundBox)
    return boite


def test_chaque_reservation_de_la_spec_existe(jeu):
    _, modele = jeu
    designations = {x.designation for x in modele.groupe(reservations.GROUPE)}
    for attendue in ATTENDUES:
        assert attendue in designations
    assert designations <= set(reservations.COULEURS)


def test_une_bande_de_tapis_et_un_racleur_par_bande(jeu):
    p, modele = jeu
    tapis = _de(modele, "Tapis")
    assert len(tapis) == p.bandes_tapis
    assert len(_de(modele, "Racleur")) == p.bandes_tapis
    # Côte à côte, sous toute la largeur intérieure (au droit des lisses
    # d’appui près).
    imp = abri.Implantation(p)
    largeur = sum(x.forme.BoundBox.YLength for x in tapis)
    assert largeur >= imp.yi1 - imp.yi0 - 200
    # Ils courent vers le Pignon technique et en sortent.
    for bande in tapis:
        assert bande.forme.BoundBox.XMin < -abri.EXT, bande.nom
        assert bande.forme.BoundBox.ZMax <= imp.sol - abri.CAILLEBOTIS + TOL


def test_bac_de_retention_sous_tout_le_tapis(jeu):
    _, modele = jeu
    bacs = _de(modele, "Bac de rétention")
    for bande in _de(modele, "Tapis"):
        t = bande.forme.BoundBox
        sous = [b for b in bacs
                if b.forme.BoundBox.YMin <= t.YMin + TOL
                and t.YMax <= b.forme.BoundBox.YMax + TOL]
        assert len(sous) == 1, bande.nom
        b = sous[0].forme.BoundBox
        assert b.XMin <= t.XMin + TOL and t.XMax <= b.XMax + TOL, bande.nom
        assert b.ZMax <= t.ZMin + TOL, bande.nom


def _fond(bac, x):
    """Le dessous du bac au droit de x."""
    lame = Part.makeBox(2, 2e5, 2e5, FreeCAD.Vector(x - 1, -1e5, -1e5))
    return bac.forme.common(lame).BoundBox.ZMin


def test_bac_de_retention_en_pente_de_2_pourcent_vers_le_pignon_technique(jeu):
    _, modele = jeu
    for bac in _de(modele, "Bac de rétention"):
        b = bac.forme.BoundBox
        x0, x1 = b.XMin + 50, b.XMax - 50
        pente = (_fond(bac, x1) - _fond(bac, x0)) / (x1 - x0)
        # Le Pignon technique est le mur gauche (x = 0) : le fond y descend.
        assert pente == pytest.approx(0.02, abs=1e-4), bac.nom


def _hors_de(enclos, piece):
    """L’empreinte au sol de la pièce ne recoupe pas l’enclos."""
    b = piece.forme.BoundBox
    empreinte = Part.makeBox(b.XLength, b.YLength, 10, FreeCAD.Vector(b.XMin, b.YMin, 0))
    return empreinte.common(enclos).Volume < TOL


def test_console_du_pignon_technique_hors_de_l_enclos_au_dessus_de_la_phe(jeu):
    p, modele = jeu
    phe = p.phe * 1000
    enclos = preau.Implantation(p).enclos().extrude(FreeCAD.Vector(0, 0, 10))
    console = modele.groupe(pignon.GROUPE)
    assert console
    for piece in console:
        assert piece.forme.BoundBox.ZMin >= phe - TOL, piece.nom
    (plateau,) = [x for x in console if x.designation == "Plateau de console"]
    assert _hors_de(enclos, plateau)
    # Ce que la console porte, hors de l’enclos, au-dessus de la PHE, sur le
    # plateau.
    dessus = plateau.forme.BoundBox.ZMax
    for designation in ("Coffret technique", "Bac à fientes", "Filtre",
                        "Départ d’épandage"):
        (piece,) = _de(modele, designation)
        b = piece.forme.BoundBox
        assert _hors_de(enclos, piece), piece.nom
        assert b.ZMin == pytest.approx(dessus), piece.nom
        assert plateau.forme.BoundBox.isInside(b.XMin, b.YMin, dessus), piece.nom
        assert plateau.forme.BoundBox.isInside(b.XMax, b.YMax, dessus), piece.nom


def test_l_eau_et_les_fientes_descendent_vers_la_console(jeu):
    """Le racleur déverse dans le bac à fientes, le bac de rétention dans le
    filtre : chacun est en dessous."""
    _, modele = jeu
    (bac_fientes,) = _de(modele, "Bac à fientes")
    (filtre,) = _de(modele, "Filtre")
    f = bac_fientes.forme.BoundBox
    for racleur in _de(modele, "Racleur"):
        r = racleur.forme.BoundBox
        assert f.XMin <= r.XMin and r.XMax <= f.XMax, racleur.nom
        assert f.ZMax <= r.ZMin + TOL, racleur.nom
    g = filtre.forme.BoundBox
    for bac in _de(modele, "Bac de rétention"):
        b = bac.forme.BoundBox
        assert b.XMin == pytest.approx(g.XMin), bac.nom  # son point bas
        assert g.ZMax <= b.ZMin + TOL, bac.nom


def test_aucune_reservation_ne_chevauche_la_structure(jeu):
    _, modele = jeu
    structure = [x for x in modele.pieces if x.groupe != reservations.GROUPE]
    for r in modele.groupe(reservations.GROUPE):
        fr = r.forme
        br = fr.BoundBox
        for piece in structure:
            bs = piece.forme.BoundBox
            if (
                br.XMax - 0.5 < bs.XMin or bs.XMax - 0.5 < br.XMin
                or br.YMax - 0.5 < bs.YMin or bs.YMax - 0.5 < br.YMin
                or br.ZMax - 0.5 < bs.ZMin or bs.ZMax - 0.5 < br.ZMin
            ):
                continue
            assert fr.common(piece.forme).Volume < 1.0, f"{r.nom} × {piece.nom}"


def test_reservations_hors_de_la_liste_des_pieces(jeu):
    _, modele = jeu
    lignes = list(csv.DictReader(io.StringIO(csv_pieces(modele)), delimiter=";"))
    assert reservations.GROUPE not in {ligne["groupe"] for ligne in lignes}
    assert pignon.GROUPE in {ligne["groupe"] for ligne in lignes}


def test_tableau_des_cotes_des_reservations(jeu):
    _, modele = jeu
    lignes = list(csv.DictReader(io.StringIO(csv_reservations(modele)), delimiter=";"))
    assert list(lignes[0]) == [
        "reservation", "nom", "x_mm", "y_mm", "z_mm",
        "longueur_x_mm", "largeur_y_mm", "hauteur_mm",
    ]
    pieces = modele.groupe(reservations.GROUPE)
    assert [ligne["nom"] for ligne in lignes] == [x.nom for x in pieces]
    for ligne, piece in zip(lignes, pieces):
        b = piece.forme.BoundBox
        assert ligne["reservation"] == piece.designation
        assert int(ligne["x_mm"]) == round(b.XMin)
        assert int(ligne["z_mm"]) == round(b.ZMin)
        assert int(ligne["largeur_y_mm"]) == round(b.YLength)
        assert int(ligne["hauteur_mm"]) == round(b.ZLength)


def test_reservations_nommees_colorees_et_masquables_dans_la_vue_3d():
    modele = construire(Parametres())
    document, _ = lire(glb(modele))
    scene = document["scenes"][document["scene"]]
    racines = {document["nodes"][i]["name"]: document["nodes"][i] for i in scene["nodes"]}
    # Un seul nœud racine : la case « Réservations » les affiche ou les masque.
    noeud = racines[reservations.GROUPE]
    enfants = [document["nodes"][i] for i in noeud["children"]]
    assert [n["name"] for n in enfants] == [x.nom for x in modele.groupe(reservations.GROUPE)]
    # Chaque Réservation a sa couleur.
    materiaux = document["materials"]
    couleurs = {}
    for n in enfants:
        designation = document["meshes"][n["mesh"]]["name"]
        primitive = document["meshes"][n["mesh"]]["primitives"][0]
        materiau = materiaux[primitive["material"]]
        assert materiau["name"] == f"Réservation : {designation}"
        couleurs[designation] = tuple(materiau["pbrMetallicRoughness"]["baseColorFactor"][:3])
    assert len(set(couleurs.values())) == len(couleurs)


SITE = Path(__file__).resolve().parents[2] / "docs-site" / "src" / "components"
PAGE_PLANS = Path(__file__).resolve().parents[2] / "docs" / "features" / "plans-abri-preau.mdx"


def test_les_reservations_sont_masquees_a_l_ouverture_de_la_vue():
    """La vue 3D s’ouvre Réservations masquées (ticket #23) : la règle vit dans
    groupes.ts, sur le nom du groupe exporté, et Vue3D l’applique au chargement
    aux cases comme aux nœuds."""
    groupes = (SITE / "groupes.ts").read_text("utf-8")
    assert f"GROUPE_RESERVATIONS = '{reservations.GROUPE}'" in groupes
    vue = (SITE / "Vue3D.tsx").read_text("utf-8")
    assert "visibleAOuverture(" in vue
    assert "visible: true}" not in vue


def test_la_page_dit_que_les_reservations_sont_masquees_par_defaut():
    texte = PAGE_PLANS.read_text("utf-8")
    assert "Les Réservations sont masquées par défaut" in texte
