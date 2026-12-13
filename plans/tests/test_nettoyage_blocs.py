"""Chaque bloc du nettoyage seul dans la vue 3D, et les bacs à fientes sur
glissières (ticket #37, après les tests humains #33).

La case unique « Nettoyage » devient trois cases : « Tapis et bacs de
rétention » (le plénum), « Bacs à fientes et filtre » (la console) et
« Lavage » (la nourrice dans son coffret, les lignes, les buses). Les bacs à
fientes glissent sur des cornières et se sortent comme des tiroirs depuis
l’extérieur de la console, sans démonter le capot : le plateau du coffret
technique est rehaussé pour qu’ils passent dessous."""

import re
from pathlib import Path

import FreeCAD
import Part
import pytest

from alektor import export, nettoyage, pignon
from alektor.chiffrage import chiffrer
from alektor.etapes import etape
from alektor.modele import construire
from alektor.prix import table_versionnee
from lecture_glb import lire
from parametres import Parametres

DEPOT = Path(__file__).resolve().parents[2]
GLB = DEPOT / "docs-site" / "static" / "plans" / "abri-preau.glb"
ANIMATION = DEPOT / "docs-site" / "src" / "components" / "animationNettoyage.ts"

JEUX = {
    "plancher 0,80 m": Parametres(hauteur_plancher=0.80),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}
TAPIS = {
    "Tasseau de bac", "Fond de bac", "Membrane de bac", "Rive de bac", "Évacuation de bac",
    "Bande du tapis", "Rouleau du fond", "Rouleau extérieur", "Palier", "Tendeur à vis",
    "Racleur", "Motoréducteur du tapis", "Capteur de rotation", "Cale de palier",
    "Cale du capteur", "Appui des tasseaux", "Capot du motoréducteur",
}
BACS = {
    "Traverse de berceau", "Glissière de bac à fientes", "Bac à fientes",
    "Capot des bacs à fientes", "Grille filtrante", "Chaussette filtrante",
    "Collecteur d’eau filtrée", "Vanne 3 voies motorisée", "Drain d’épandage",
    "Déflecteur de grille",
}
TOL = 1e-6


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    return p, construire(p)


def _de(modele, designation):
    return [x for x in modele.pieces if x.designation == designation]


# --- Les trois cases ---------------------------------------------------------------


def test_trois_cases_remplacent_la_case_nettoyage(jeu):
    _, modele = jeu
    assert nettoyage.GROUPES == ("Tapis et bacs de rétention", "Bacs à fientes et filtre",
                                 "Lavage")
    assert "Nettoyage" not in modele.groupes()
    assert set(nettoyage.GROUPES) <= set(modele.groupes())


def test_chaque_piece_du_nettoyage_est_dans_le_bloc_de_sa_designation(jeu):
    """Une pièce n’a qu’un groupe : il suffit que chaque bloc ait exactement
    ses désignations, et qu’aucune ne soit dans deux blocs."""
    _, modele = jeu
    attendu = {
        nettoyage.GROUPE_TAPIS: TAPIS,
        nettoyage.GROUPE_BACS: BACS,
        nettoyage.GROUPE_LAVAGE: nettoyage.NOURRICE | nettoyage.LAVAGE,
    }
    for groupe, designations in attendu.items():
        assert {x.designation for x in modele.groupe(groupe)} == designations, groupe
    assert BACS == nettoyage.SUR_LA_CONSOLE
    assert not TAPIS & BACS and not (TAPIS | BACS) & (nettoyage.NOURRICE | nettoyage.LAVAGE)
    assert nettoyage.pieces(modele) == [x for g in nettoyage.GROUPES for x in modele.groupe(g)]


def test_chaque_bloc_a_son_etape_de_montage(jeu):
    _, modele = jeu
    attendue = {
        nettoyage.GROUPE_TAPIS: "Nettoyage du plénum",
        nettoyage.GROUPE_BACS: "Nettoyage sur la console",
        nettoyage.GROUPE_LAVAGE: "Lavage",
    }
    for groupe, nom in attendue.items():
        for piece in modele.groupe(groupe):
            assert etape(piece).nom == nom, piece.nom


def test_le_glb_a_les_trois_cases_et_l_animation_les_connait():
    document = lire(GLB.read_bytes())[0]
    racines = {document["nodes"][i]["name"] for i in document["scenes"][0]["nodes"]}
    assert set(nettoyage.GROUPES) <= racines
    assert "Nettoyage" not in racines
    source = ANIMATION.read_text("utf-8")
    (corps,) = re.findall(r"export const GROUPES_NETTOYAGE = \[(.*?)\];", source, flags=re.S)
    assert tuple(re.findall(r"'([^']+)'", corps)) == nettoyage.GROUPES


# --- Les glissières ------------------------------------------------------------------


def test_deux_glissieres_par_bac_sous_ses_grands_cotes(jeu):
    _, modele = jeu
    bacs = _de(modele, "Bac à fientes")
    glissieres = _de(modele, "Glissière de bac à fientes")
    assert len(glissieres) == 2 * len(bacs)
    traverses = _de(modele, "Traverse de berceau")
    for bac in bacs:
        b = bac.forme.BoundBox
        siennes = [g for g in glissieres
                   if g.forme.BoundBox.YMin < b.YMax and b.YMin < g.forme.BoundBox.YMax]
        assert len(siennes) == 2, bac.nom
        for g in siennes:
            gb = g.forme.BoundBox
            # Toute la longueur du bac, le long des bras.
            assert gb.XMin == pytest.approx(b.XMin) and gb.XMax == pytest.approx(b.XMax)
            assert g.longueur_mm == round(b.XLength)
            # Le bac pose dessus, et l’aile montante le guide de l’extérieur.
            assert gb.ZMax > b.ZMin + 10
            assert g.forme.common(bac.forme).Volume < 1.0, g.nom
            dessous = Part.makeBox(b.XLength, b.YLength, 1,
                                   FreeCAD.Vector(b.XMin, b.YMin, b.ZMin - 1))
            assert g.forme.common(dessous).Volume > 0, g.nom
            # Posée sur les traverses.
            assert any(abs(t.forme.BoundBox.ZMax - gb.ZMin) < 0.01
                       and t.forme.common(Part.makeBox(*(gb.XLength, gb.YLength, 1),
                                                       FreeCAD.Vector(gb.XMin, gb.YMin,
                                                                      gb.ZMin - 1))).Volume > 0
                       for t in traverses), g.nom


def _chevauche(forme, autre) -> bool:
    a, b = forme.BoundBox, autre.forme.BoundBox
    if (a.XMax - 0.5 < b.XMin or b.XMax - 0.5 < a.XMin
            or a.YMax - 0.5 < b.YMin or b.YMax - 0.5 < a.YMin
            or a.ZMax - 0.5 < b.ZMin or b.ZMax - 0.5 < a.ZMin):
        return False
    return forme.common(autre.forme).Volume >= 1.0


def test_un_bac_sorti_vers_l_exterieur_ne_touche_rien(jeu):
    """Le volume que balaie un bac tiré sur ses glissières jusqu’à être sorti
    de la console (au-delà du bout des bras) ne touche ni le capot, ni les
    bras, ni le plateau et sa rehausse, ni le coffret technique, ni une autre
    pièce."""
    p, modele = jeu
    console = pignon.Console.depuis(p)
    capots = _de(modele, "Capot des bacs à fientes")
    assert capots
    for bac in _de(modele, "Bac à fientes"):
        b = bac.forme.BoundBox
        dehors = console.x0 - b.XLength - 50
        balaye = Part.makeBox(b.XMax - dehors, b.YLength, b.ZLength,
                              FreeCAD.Vector(dehors, b.YMin, b.ZMin))
        for autre in modele.pieces:
            if autre is not bac:
                assert not _chevauche(balaye, autre), f"{bac.nom} × {autre.nom}"


def test_le_capot_reste_ouvert_du_cote_ou_sortent_les_bacs(jeu):
    p, modele = jeu
    for capot in _de(modele, "Capot des bacs à fientes"):
        c = capot.forme.BoundBox
        bacs = [x for x in _de(modele, "Bac à fientes")
                if c.YMin < x.forme.BoundBox.YMin and x.forme.BoundBox.YMax < c.YMax]
        assert len(bacs) == (2 if p.nombre_poules == 20 else 3), capot.nom
        # Le capot couvre les bacs par-dessus.
        assert all(c.ZMax > x.forme.BoundBox.ZMax for x in bacs)


def test_le_plateau_passe_au_dessus_des_bacs_sur_ses_rehausses(jeu):
    p, modele = jeu
    (plateau,) = _de(modele, "Plateau de console")
    rehausses = _de(modele, "Rehausse du plateau")
    bras = _de(modele, "Bras de console")
    assert len(rehausses) == len(bras)
    for r in rehausses:
        rb = r.forme.BoundBox
        assert r.groupe == pignon.GROUPE
        assert any(abs(x.forme.BoundBox.ZMax - rb.ZMin) < 0.01
                   and abs(x.forme.BoundBox.Center.y - rb.Center.y) < 0.01 for x in bras)
        assert rb.ZMax == pytest.approx(plateau.forme.BoundBox.ZMin)
    haut = max(x.forme.BoundBox.ZMax for x in _de(modele, "Bac à fientes"))
    assert plateau.forme.BoundBox.ZMin > haut


def test_glissieres_et_rehausses_sont_chiffrees(jeu):
    _, modele = jeu
    c = chiffrer(modele, table_versionnee())
    assert not c.sans_prix
    glissieres = [l for l in c.lignes if l.designation == "Glissière de bac à fientes"]
    assert glissieres and all(l.reference == "ALU-CORNIERE-30x30x3" for l in glissieres)
    assert all(l.groupe == nettoyage.GROUPE_BACS for l in glissieres)
    rehausses = [l for l in c.lignes if l.designation == "Rehausse du plateau"]
    assert rehausses and all(l.reference == "ACIER-TR-120x60x4" for l in rehausses)
    boulons = [l for l in c.lignes if l.reference == "BOULON-M12x200"
               and l.groupe == pignon.GROUPE]
    assert boulons and boulons[0].quantite == 2 * len(_de(modele, "Rehausse du plateau"))


def test_la_glissiere_a_un_rendu_dans_la_vue_3d(jeu):
    _, modele = jeu
    for g in _de(modele, "Glissière de bac à fientes"):
        assert g.materiau in export.MATERIAUX
