"""La copie figée de la porte Thyra (plans/thyra/, ticket #54) et sa pose dans
le modèle, rangée à droite ou en miroir à gauche."""

import re
from pathlib import Path
from types import SimpleNamespace

import FreeCAD
import Part
import pytest

import copier_thyra
from alektor import portes
from alektor.portes import DROITE, GAUCHE, PREREGLAGES, Pose, porte_thyra

DEPOT = Path(__file__).resolve().parents[2]
FERMEE, OUVERTE = 0, 1
ELECTRONIQUE = re.compile(
    r"carte|résistance|condensateur|module|bornier|diode|fusible|transistor|chargeur"
    r"|capteur reed|contact|led|bouton local|micro-interrupteur", re.I)
VISSERIE = re.compile(r"\bvis\b|écrou|rondelle|rivet|tire-fond|cheville|entretoise|bague", re.I)


@pytest.fixture(params=PREREGLAGES)
def porte(request):
    return porte_thyra(request.param)


def pose(rangement=DROITE, x=0, y=portes.APPUI_MUR, z=0, angle=0):
    """Par défaut, le repère de la fiche d’intégration."""
    return Pose(FreeCAD.Vector(x, y, z), angle, rangement)


def boite(pieces):
    boites = [p.forme.optimalBoundingBox(False, False) for p in pieces]
    return [f(getattr(b, axe + bout) for b in boites)
            for axe in "XYZ" for bout, f in (("Min", min), ("Max", max))]


def test_les_deux_tailles_viennent_du_meme_commit_de_thyra():
    commits = {porte_thyra(p).commit for p in PREREGLAGES}
    assert len(commits) == 1
    assert re.fullmatch(r"[0-9a-f]{40}", commits.pop())


def test_un_prereglage_inconnu_est_refuse():
    with pytest.raises(ValueError, match="300 × 300"):
        porte_thyra("300 × 300")


def test_la_copie_porte_les_pieces_visibles(porte):
    noms = {p.nom for p in porte.pieces(pose())}
    assert {"Montant 1", "Montant 2", "U du haut 1", "Vantail 1", "Crémaillère 1",
            "Boudin EPDM 1", "Aimant 1", "Capot 1", "Cloison arrière 1", "Boîte étanche 1",
            "Couvercle 1", "Levier de débrayage 1", "Moteur 1"} <= noms
    assert len(noms) == len(porte.pieces(pose()))


def test_ni_electronique_ni_visserie(porte):
    for piece in porte.pieces(pose()):
        assert not ELECTRONIQUE.search(piece.designation), piece.nom
        assert not VISSERIE.search(piece.designation), piece.nom


def test_chaque_piece_garde_son_nom_son_materiau_et_sa_section(porte):
    pieces = {p.nom: p for p in porte.pieces(pose())}
    for piece in pieces.values():
        assert piece.nom.startswith(piece.designation)
        assert piece.materiau and piece.section and piece.longueur_mm > 0
        assert piece.forme.isValid() and piece.forme.Volume > 0
    assert pieces["Montant 1"].materiau == "Aluminium 6060, profilé"
    assert pieces["Montant 1"].section == "Tube 40×80×2, 3 trous Ø 7"
    assert pieces["Boîte étanche 1"].section.startswith("Gewiss GW 44 208")


def test_la_fiche_d_integration_accompagne_la_copie(porte):
    fiche = porte.fiche
    largeur, hauteur = map(int, porte.prereglage.split(" × "))
    assert fiche["passage"] == {"largeur_mm": largeur, "hauteur_mm": hauteur}
    assert fiche["masse_kg"] > 0
    assert fiche["consommation"]["tension_V"] == 12
    assert fiche["prix"]["total_eur"] > 0 and fiche["prix"]["outillage_eur"] > 0
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", fiche["prix"]["date_releve"])
    assert fiche["cadre"]["appui_mur_y_mm"] == portes.APPUI_MUR


@pytest.mark.parametrize("ouverture", [FERMEE, 0.5, OUVERTE])
@pytest.mark.parametrize("rangement", [DROITE, GAUCHE])
def test_les_formes_tiennent_dans_l_encombrement_de_la_fiche(porte, rangement, ouverture):
    e = porte.fiche["encombrement"]["ouverte" if ouverture == OUVERTE else "fermee"]
    largeur = porte.fiche["passage"]["largeur_mm"]
    x = (e["x_min_mm"], e["x_max_mm"])
    if rangement == GAUCHE:
        x = (largeur - x[1], largeur - x[0])
    x0, x1, y0, y1, z0, z1 = boite(porte.pieces(pose(rangement), ouverture))
    tolerance = 0.11  # la fiche est arrondie au dixième
    assert x[0] - tolerance <= x0 and x1 <= x[1] + tolerance
    assert e["y_min_mm"] - tolerance <= y0 and y1 <= e["y_max_mm"] + tolerance
    assert e["z_min_mm"] - tolerance <= z0 and z1 <= e["z_max_mm"] + tolerance
    # Le cadre remplit l’encombrement en longueur, et touche le mur.
    assert x1 - x0 == pytest.approx(porte.fiche["cadre"]["longueur_mm"], abs=1)
    assert y1 == pytest.approx(portes.APPUI_MUR, abs=0.01)


@pytest.mark.parametrize("rangement", [DROITE, GAUCHE])
def test_les_trous_de_fixation_sont_perces_aux_cotes_de_la_fiche(porte, rangement):
    largeur = porte.fiche["passage"]["largeur_mm"]
    attendus = sorted((t["x_mm"] if rangement == DROITE else largeur - t["x_mm"], t["z_mm"])
                      for t in porte.fiche["trous_fixation"])
    trous = porte.trous_fixation(pose(rangement))
    assert len(trous) >= 6
    lus = sorted((t.centre.x, t.centre.z) for t in trous)
    assert [c for t in lus for c in t] == pytest.approx([c for t in attendus for c in t])
    montants = Part.makeCompound([p.forme for p in porte.pieces(pose(rangement))
                                  if p.designation == "Montant"])
    for trou in trous:
        assert trou.centre.y == portes.APPUI_MUR and tuple(trou.sens) == (0, 1, 0)

        def cylindre(rayon):
            return Part.makeCylinder(rayon, portes.APPUI_MUR, trou.centre, trou.sens * -1)

        assert montants.common(cylindre(trou.diametre_mm / 2 - 0.1)).Volume < 0.01
        assert montants.common(cylindre(trou.diametre_mm / 2 + 1)).Volume > 1


@pytest.mark.parametrize("rangement", [DROITE, GAUCHE])
def test_le_vantail_ferme_le_passage_et_l_ouvre_en_entier(porte, rangement):
    passage = porte.fiche["passage"]
    largeur, hauteur = passage["largeur_mm"], passage["hauteur_mm"]
    libre = Part.makeBox(largeur, 400, hauteur, FreeCAD.Vector(0, -300, 0))

    def vantail(ouverture):
        return next(p for p in porte.pieces(pose(rangement), ouverture)
                    if p.nom == "Vantail 1").forme

    ferme = vantail(FERMEE).BoundBox
    assert ferme.XMin <= 0 and ferme.XMax >= largeur
    assert ferme.ZMin <= 0 and ferme.ZMax >= hauteur
    for piece in porte.pieces(pose(rangement), OUVERTE):
        assert piece.forme.common(libre).Volume < 1, piece.nom
    ouvert = vantail(OUVERTE).BoundBox
    assert ouvert.XMin > largeur if rangement == DROITE else ouvert.XMax < 0


def test_seul_ce_que_porte_le_vantail_le_suit_sur_sa_course(porte):
    for rangement, sens in ((DROITE, 1), (GAUCHE, -1)):
        fermee = porte.pieces(pose(rangement), FERMEE)
        mi_course = porte.pieces(pose(rangement), 0.5)
        deplacees = {a.nom: b.position - a.position for a, b in zip(fermee, mi_course)
                     if (b.position - a.position).Length > 0.01}
        assert set(deplacees) == {"Vantail 1", "Crémaillère 1", "Boudin EPDM 1", "Aimant 1"}
        for ecart in deplacees.values():
            assert tuple(ecart) == pytest.approx((sens * porte.course_mm / 2, 0, 0), abs=0.01)


@pytest.mark.parametrize("ouverture", [FERMEE, OUVERTE])
def test_la_porte_rangee_a_gauche_est_le_miroir_de_la_droite(porte, ouverture):
    largeur = porte.fiche["passage"]["largeur_mm"]
    droite = porte.pieces(pose(DROITE), ouverture)
    gauche = porte.pieces(pose(GAUCHE), ouverture)
    assert [p.nom for p in gauche] == [p.nom for p in droite]
    for d, g in zip(droite, gauche):
        xd0, xd1, *reste_d = boite([d])
        xg0, xg1, *reste_g = boite([g])
        assert (xg0, xg1) == pytest.approx((largeur - xd1, largeur - xd0), abs=0.01), d.nom
        assert reste_g == pytest.approx(reste_d, abs=0.01), d.nom
        assert g.forme.Volume == pytest.approx(d.forme.Volume, rel=1e-4)
    cable = porte.fiche["entree_cable"]
    assert porte.entree_cable(pose(GAUCHE)).x == pytest.approx(largeur - cable["x_mm"])
    assert porte.entree_cable(pose(DROITE)).x == pytest.approx(cable["x_mm"])


def test_une_ouverture_hors_de_la_course_est_refusee(porte):
    with pytest.raises(ValueError, match="ouverture"):
        porte.pieces(pose(), 1.2)


def test_un_rangement_inconnu_est_refuse():
    with pytest.raises(ValueError, match="rangement"):
        pose("haut")


@pytest.mark.parametrize("angle, x, vers_le_mur", [
    (0, (1, 0, 0), (0, 1, 0)), (90, (0, 1, 0), (-1, 0, 0)), (180, (-1, 0, 0), (0, -1, 0)),
])
def test_la_porte_se_pose_contre_n_importe_quel_mur(porte, angle, x, vers_le_mur):
    """Le bord gauche du passage, au seuil, sur la face du mur : c’est là que
    le cadre s’appuie, quelle que soit l’orientation."""
    p = pose(x=1000, y=2000, z=500, angle=angle)
    x, vers_le_mur = FreeCAD.Vector(*x), FreeCAD.Vector(*vers_le_mur)
    origine = FreeCAD.Vector(1000, 2000, 500)
    sommets = [(v.Point - origine) for piece in porte.pieces(p) for v in piece.forme.Vertexes]
    e = porte.fiche["encombrement"]["fermee"]
    assert max(v.dot(vers_le_mur) for v in sommets) == pytest.approx(0, abs=0.01)
    assert min(v.dot(x) for v in sommets) == pytest.approx(e["x_min_mm"], abs=0.11)
    for trou, cote in zip(porte.trous_fixation(p), porte.fiche["trous_fixation"]):
        assert tuple(trou.sens) == pytest.approx(tuple(vers_le_mur), abs=1e-9)
        assert tuple(trou.centre) == pytest.approx(
            tuple(origine + x * cote["x_mm"] + FreeCAD.Vector(0, 0, cote["z_mm"])), abs=1e-6)


def test_ni_la_generation_ni_la_ci_ne_lisent_le_depot_thyra():
    flux = [f.read_text("utf-8") for f in (DEPOT / ".github" / "workflows").glob("*.yml")]
    assert flux and not any("copier_thyra" in f or "Argos-Domotique/thyra" in f for f in flux)
    for module in [DEPOT / "plans" / "generer.py", *(DEPOT / "plans" / "alektor").glob("*.py")]:
        texte = module.read_text("utf-8")
        assert not re.search(r"import copier_thyra|from copier_thyra|subprocess|urllib\.request",
                             texte), module.name


def test_le_script_de_copie_demande_un_sha_complet():
    sha = porte_thyra(PREREGLAGES[0]).commit
    assert copier_thyra.lire_sha(["freecadcmd", "copier_thyra.py", "--pass", sha]) == sha
    for arguments in ([], ["--pass"], ["--pass", "main"], ["--pass", sha[:7]]):
        with pytest.raises(copier_thyra.CopieImpossible, match="SHA complet"):
            copier_thyra.lire_sha(arguments)


def test_le_script_de_copie_refuse_une_piece_qu_il_ne_connait_pas():
    """Une pièce ajoutée à Thyra est classée à la main : ni oubliée, ni copiée
    sans qu’on le sache."""
    def visible(nom, groupe="Boîtier"):
        return copier_thyra.est_visible(SimpleNamespace(nom=nom, groupe=groupe))

    assert visible("Moyeu du levier 1")
    assert not visible("Moyeu de la manivelle 1")
    assert not visible("Nouveau module 1", "Électronique")
    with pytest.raises(copier_thyra.CopieImpossible, match="Serrure"):
        visible("Serrure 1")


def test_le_readme_dit_comment_regenerer_la_copie():
    readme = (DEPOT / "plans" / "README.md").read_text("utf-8")
    assert "## Mettre à jour la porte Thyra" in readme
    assert "freecadcmd plans/copier_thyra.py --pass <SHA>" in readme
