"""Les portes Thyra à leur place dans le modèle (tickets #55 et #56) : où elles sont,
ce qu’elles laissent libre, sur quoi elles se fixent, ce qu’elles coûtent."""

import csv
import io
from pathlib import Path

import FreeCAD
import Part
import pytest

from alektor import abri, portes, preau, reservations
from alektor.chiffrage import DEBIT, OUTILS, PORTES, chiffrer, csv_chiffrage
from alektor.etapes import etape
from alektor.export import csv_pieces, glb
from alektor.modele import construire
from alektor.prix import table_versionnee
from chevauchement import chevauche
from lecture_glb import lire
from parametres import ParametreHorsLimites, Parametres

JEUX = {
    "plancher 0,80 m": Parametres(hauteur_plancher=0.80),
    "plancher 1,80 m": Parametres(hauteur_plancher=1.80),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules": Parametres(nombre_poules=40),
}
DEPOT = Path(__file__).resolve().parents[2]
PAGE = (DEPOT / "docs" / "features" / "plans-abri-preau.mdx").read_text("utf-8")
CADRE = ("Montant du cadre de trappe", "Traverse du cadre de trappe")
TIRE_FOND = 120  # fourni avec la porte, à travers son montant de 80
V = FreeCAD.Vector


@pytest.fixture(params=list(JEUX), scope="module")
def jeu(request):
    p = JEUX[request.param]
    return p, construire(p), abri.Implantation(p)


@pytest.fixture(scope="module")
def modele():
    return construire(Parametres())


@pytest.fixture(scope="module")
def chiffrage(modele):
    return chiffrer(modele, table_versionnee())


def porte_des_poules(modele):
    return next(x for x in modele.portes if x.nom == "Porte des poules")


def trappe(modele, parc):
    return next(x for x in modele.portes if x.nom == f"Trappe vers le {parc}")


def cadre(modele, parc):
    return [x for x in modele.groupe(portes.GROUPE) if x.designation in CADRE and parc in x.nom]


def boite(pieces):
    b = FreeCAD.BoundBox()
    for piece in pieces:
        b.add(piece.forme.optimalBoundingBox(False, False))
    return b


def du_kit(modele, porte):
    return [x for x in modele.groupe(portes.GROUPE) if x.kit == porte.nom]


# --- À sa place -----------------------------------------------------------------


def test_la_porte_des_poules_est_dans_l_abri_rangee_vers_la_porte_de_service(jeu):
    _, modele, imp = jeu
    porte = porte_des_poules(modele)
    assert porte.porte.prereglage == "350 × 450"
    b = boite(du_kit(modele, porte))
    assert b.YMin == pytest.approx(imp.yi0, abs=0.01)  # contre le doublage, côté intérieur
    (baie,) = [x for x in imp.baies_facade() if x.genre == "porte_poules"]
    (service,) = [x for x in imp.baies_facade() if x.genre == "porte_service"]

    def vantail(ouverture):
        return next(x for x in porte.pieces(ouverture) if x.designation == "Vantail").forme.BoundBox

    ferme, ouvert = vantail(0), vantail(1)
    assert ferme.XMin <= baie.clair[0] and ferme.XMax >= baie.clair[1]
    assert baie.clair[1] < ouvert.XMin < ouvert.XMax < service.u0
    assert b.XMax < service.u0  # elle laisse la porte de service libre


def test_les_trappes_sont_cote_preau_rangees_vers_l_abri(jeu):
    """Vu du Préau : à droite pour le Parc A, à gauche pour le Parc B."""
    p, modele, _ = jeu
    pimp = preau.Implantation(p)
    assert [x.nom for x in modele.portes] == [
        "Porte des poules", "Trappe vers le Parc A", "Trappe vers le Parc B"]
    for parc, rangement in (("Parc A", portes.DROITE), ("Parc B", portes.GAUCHE)):
        porte = trappe(modele, parc)
        assert (porte.porte.prereglage, porte.pose.rangement) == ("400 × 500", rangement)
        passage = pimp.porte_de_parc(parc).BoundBox
        assert (passage.YLength, passage.ZLength) == pytest.approx((400, 500))
        # Le passage n’a pas bougé : à 80 cm de l’avant, à 10 cm du terrain.
        assert (passage.Center.y - pimp.Y0, passage.ZMin) == pytest.approx((800, 100))
        b = boite(du_kit(modele, porte))
        if parc == "Parc A":  # contre les lisses, à l’intérieur du Préau
            assert b.XMin == pytest.approx(pimp.X0 + preau.RETRAIT, abs=0.01)
        else:
            assert b.XMax == pytest.approx(pimp.X1 - preau.RETRAIT, abs=0.01)

        def vantail(ouverture):
            return next(x for x in porte.pieces(ouverture) if x.designation == "Vantail").forme.BoundBox

        ferme, ouvert = vantail(0), vantail(1)
        assert ferme.YMin <= passage.YMin and ferme.YMax >= passage.YMax
        assert ferme.ZMin <= passage.ZMin and ferme.ZMax >= passage.ZMax
        assert ouvert.YMin > passage.YMax  # vers l’Abri


def test_le_modele_dessine_les_portes_fermees(jeu):
    _, modele, _ = jeu
    for porte in modele.portes:
        assert [(x.nom, tuple(x.position)) for x in du_kit(modele, porte)] == [
            (x.nom, tuple(x.position)) for x in porte.pieces(0)]


@pytest.mark.parametrize("ouverture", [0, 0.5, 1])
def test_aucune_piece_d_une_porte_ne_chevauche_le_reste(jeu, ouverture):
    """Ni la structure, ni la quincaillerie, ni le nettoyage, ni une Réservation."""
    _, modele, _ = jeu
    autres = [x for x in modele.pieces if not x.kit]
    assert {"Ossature", "Quincaillerie", "Lavage", reservations.GROUPE} <= {x.groupe for x in autres}
    for porte in modele.portes:
        pieces = porte.pieces(ouverture)
        place = boite(pieces)
        place.enlarge(1)
        voisines = [x for x in autres if place.intersect(x.forme.BoundBox)]
        assert voisines
        for piece in pieces:
            for autre in voisines:
                assert not chevauche(piece, autre), f"{piece.nom} × {autre.nom}"


def test_le_passage_est_5_cm_au_dessus_du_sol_et_la_porte_sous_la_fenetre(jeu):
    _, modele, imp = jeu
    porte = porte_des_poules(modele)
    (baie,) = [x for x in imp.baies_facade() if x.genre == "porte_poules"]
    assert baie.clair[2] - imp.sol == pytest.approx(50)
    assert (baie.clair[1] - baie.clair[0], baie.clair[3] - baie.clair[2]) == (350, 450)
    caillebotis = boite([x for x in modele.pieces if x.designation == "Panneau de caillebotis"])
    cadres = boite([x for x in modele.pieces if x.designation == "Cadre de fenêtre"])
    for ouverture in (0, 0.5, 1):
        b = boite(porte.pieces(ouverture))
        assert b.ZMin - caillebotis.ZMax >= 15  # il se soulève et reste amovible
        assert b.ZMax < cadres.ZMin
    # La fenêtre n’a pas bougé.
    assert cadres.ZMin - imp.sol == pytest.approx(870)


def test_le_mur_est_plat_et_plein_autour_du_passage(jeu):
    """Le cadre de la baie fait les quatre côtés, seuil compris, au ras du
    doublage : la porte s’y appuie, et rien n’entre dans la lame d’air."""
    _, modele, imp = jeu
    (baie,) = [x for x in imp.baies_facade() if x.genre == "porte_poules"]
    (cadre,) = [x for x in modele.pieces if x.designation == "Cadre de porte des poules"]
    c0, c1, z0, z1 = baie.clair
    b = cadre.forme.BoundBox
    assert (b.YMin, b.YMax) == pytest.approx((-abri.EXT, imp.yi0))
    bande = Part.makeBox(c1 - c0 + 40, 1, z1 - z0 + 40, V(c0 - 20, imp.yi0 - 1, z0 - 20)).cut(
        Part.makeBox(c1 - c0, 1, z1 - z0, V(c0, imp.yi0 - 1, z0)))
    assert bande.common(cadre.forme).Volume == pytest.approx(bande.Volume)


@pytest.mark.parametrize("parc", ["Parc A", "Parc B"])
def test_le_cadre_de_trappe_porte_la_porte_sur_son_pourtour_et_autour_du_passage(jeu, parc):
    """Thyra demande un mur plein autour du passage : 72 mm côté fermeture, 30 dessous,
    59 dessus (sa notice, « Avant le montage »). Côté rangement, le pourtour seulement :
    le vantail ouvert est derrière du grillage, choix du propriétaire."""
    p, modele, _ = jeu
    porte = trappe(modele, parc)
    bois = Part.makeCompound([x.forme for x in cadre(modele, parc)])

    def au_mur(x0, x1, z0, z1):
        """Une plaque de 1 mm derrière la face du mur, en cotes de la fiche."""
        if porte.pose.rangement == portes.GAUCHE:
            x0, x1 = 400 - x1, 400 - x0
        plaque = Part.makeBox(x1 - x0, 1, z1 - z0, V(x0, portes.APPUI_MUR, z0))
        plaque.Placement = porte.pose.placement.multiply(plaque.Placement)
        return plaque

    for nom, bande in {
        "côté fermeture": (-72, 0, -30, 559),
        "dessous": (-72, 944, -30, 0),
        "dessus": (-72, 944, 500, 559),
        "entre passage et rangement": (400, 455, -30, 559),
        "bout du rangement": (904, 944, -30, 559),
    }.items():
        plaque = au_mur(*bande)
        assert plaque.common(bois).Volume == pytest.approx(plaque.Volume, rel=1e-6), nom
    assert au_mur(0, 400, 0, 500).common(bois).Volume < 1e-6  # le passage reste libre
    # Et chaque pièce de la porte qui touche le mur y trouve du bois.
    sens = porte.trous_fixation()[0].sens
    face = au_mur(-200, 1100, -200, 900)
    touchent = 0
    for piece in porte.pieces(0):
        contact = piece.forme.copy()
        contact.translate(sens)
        contact = contact.common(face)
        if contact.Volume > 1e-3:
            touchent += 1
            assert contact.common(bois).Volume == pytest.approx(contact.Volume, rel=1e-3), piece.nom
    assert touchent >= 4  # deux montants, couvre-joint, cloison ou capot


def test_le_cadre_de_trappe_est_en_45x95_dans_l_epaisseur_des_lisses(jeu):
    p, modele, _ = jeu
    pimp = preau.Implantation(p)
    for parc, x0, x1 in (("Parc A", pimp.X0 + 2, pimp.X0 + 47), ("Parc B", pimp.X1 - 47, pimp.X1 - 2)):
        pieces = cadre(modele, parc)
        assert [x.designation for x in pieces].count(CADRE[0]) == 3
        for piece in pieces:
            b = piece.forme.BoundBox
            assert piece.section == "45×95" and "classe 4" in piece.materiau
            assert sorted((b.XLength, b.YLength, b.ZLength))[:2] == pytest.approx([45, 95])
            assert (b.XMin, b.XMax) == pytest.approx((x0, x1))
            assert b.ZMin > 0  # rien n’entre dans le terrain
        # Il tient à la clôture : sous la lisse du milieu, et entre deux lisses basses.
        tout = boite(pieces)
        lisses = [x.forme.BoundBox for x in modele.pieces if x.designation == "Lisse de clôture"
                  and x.forme.BoundBox.XMin == pytest.approx(x0)]
        assert any(l.ZMin == pytest.approx(tout.ZMax) and l.YMin < tout.YMin and l.YMax > tout.YMax
                   for l in lisses)
        assert any(l.YMax == pytest.approx(tout.YMin) for l in lisses)
        assert any(l.YMin == pytest.approx(tout.YMax) for l in lisses)


def test_le_grillage_reste_cote_parc_derriere_le_vantail_ouvert(jeu):
    p, modele, _ = jeu
    pimp = preau.Implantation(p)
    for parc, lieu, x in (("Parc A", "gauche", pimp.X0), ("Parc B", "droite", pimp.X1 - 2)):
        (grillage,) = [g for g in modele.pieces if g.designation == "Grillage de clôture"
                       and g.nom.startswith(f"Grillage de clôture {lieu}")]
        ouvert = next(v for v in trappe(modele, parc).pieces(1) if v.designation == "Vantail").forme.BoundBox
        derriere = Part.makeBox(2, ouvert.YLength, ouvert.ZLength, V(x, ouvert.YMin, ouvert.ZMin))
        assert derriere.common(grillage.forme).Volume == pytest.approx(derriere.Volume)


def test_chaque_trou_de_fixation_tombe_dans_du_bois(jeu):
    """Le tire-fond de 120 traverse le montant de 80, et dans l’Abri le doublage de 10 :
    le reste est dans un montant de bois, à 3 diamètres de ses bords."""
    _, modele, imp = jeu
    bois = [x for x in modele.pieces if x.groupe == "Ossature" or x.designation in CADRE]
    for porte in modele.portes:
        doublage = abri.PVC if porte.nom == "Porte des poules" else 0
        trous = porte.trous_fixation()
        assert len(trous) == 6
        for trou in trous:
            vis = Part.makeCylinder(3 * 6, TIRE_FOND - portes.APPUI_MUR - doublage,
                                    trou.centre + trou.sens * doublage, trou.sens)
            pleins = [x for x in bois if x.forme.common(vis).Volume == pytest.approx(vis.Volume, rel=1e-3)]
            assert pleins, f"{porte.nom} : trou {tuple(trou.centre)}"


def test_les_montants_de_la_facade_restent_a_60_cm_au_plus(jeu):
    _, _, imp = jeu
    facade = imp.murs()[0]
    positions = sorted({v.u for v in facade.verticaux})
    portees = [(b.u0, b.u1) for b in facade.baies if b.genre != "ventilation_basse"]
    for a, b in zip(positions, positions[1:]):
        assert b - a >= abri.OSS - 1e-6  # deux montants ne se chevauchent pas
        if not any(u0 <= a + abri.OSS and b <= u1 for u0, u1 in portees):
            assert b - a <= 600 + 1e-6


def test_un_abri_trop_etroit_pour_la_porte_est_refuse():
    with pytest.raises(ParametreHorsLimites, match="porte des poules"):
        construire(Parametres(nombre_poules=10))


# --- Le Couloir ------------------------------------------------------------------


def test_la_largeur_restante_du_couloir_est_celle_que_dit_la_page(jeu):
    _, modele, imp = jeu
    b = boite([x for o in (0, 0.5, 1) for x in porte_des_poules(modele).pieces(o)])
    reste = imp.yi0 + abri.COULOIR - b.YMax
    longueur, haut = b.XLength, b.ZMax - imp.sol
    assert (round(reste / 10), round(longueur / 10), round(haut / 10)) == (59, 92, 71)
    assert (f"garde ≈ {reste / 10:.0f} cm devant la porte des poules, sur ≈ {longueur / 10:.0f} cm "
            f"de long et jusqu’à ≈ {haut / 10:.0f} cm de haut") in PAGE
    # Rien d’autre n’entre dans ce qui reste.
    libre = Part.makeBox(imp.xi1 - imp.xi0, reste - 1, 2000, V(imp.xi0, b.YMax + 1, imp.sol))
    for piece in modele.pieces:
        if libre.BoundBox.intersect(piece.forme.BoundBox):
            assert piece.forme.common(libre).Volume < 1, piece.nom


# --- Les Réservations ------------------------------------------------------------


def test_la_trappe_guillotine_et_sa_reservation_ont_disparu(modele, chiffrage):
    for piece in modele.pieces:
        assert "guillotine" not in f"{piece.designation} {piece.materiau}".lower(), piece.nom
        assert "Porte abri → préau" not in piece.designation
    assert "Porte abri → préau" not in reservations.COULEURS
    assert "guillotine" not in csv_chiffrage(chiffrage).lower()
    assert not any("GUILLOTINE" in reference for reference in table_versionnee())


def test_deux_antennes_rfid_une_de_chaque_cote_du_passage(jeu):
    """Au ras du sol, du côté où la porte se ferme, sans mordre sur le passage."""
    _, modele, imp = jeu
    antennes = [x.forme.BoundBox for x in modele.groupe(reservations.GROUPE)
                if x.designation == "Lecteur RFID" and "porte des poules" in x.nom]
    assert len(antennes) == 2
    dehors, dedans = sorted(antennes, key=lambda b: b.YMin)
    assert dehors.YMax <= -abri.EXT + 1e-6 and dedans.YMin >= imp.yi0 - 1e-6
    (baie,) = [x for x in imp.baies_facade() if x.genre == "porte_poules"]
    for b in antennes:
        assert (b.XLength, b.ZLength) == pytest.approx((100, 300))
        assert b.ZMin == pytest.approx(imp.sol)
        assert b.XMax <= baie.clair[0]  # le vantail se range de l’autre côté


def test_deux_antennes_rfid_par_trappe_une_de_chaque_cote(jeu):
    """Au ras du terrain, du côté où la trappe se ferme, sans mordre sur le passage."""
    p, modele, _ = jeu
    pimp = preau.Implantation(p)
    lecteurs = [x for x in modele.groupe(reservations.GROUPE) if x.designation == "Lecteur RFID"]
    assert len([x for x in lecteurs if "nid" not in x.nom]) == 6
    for parc in ("Parc A", "Parc B"):
        antennes = [x.forme.BoundBox for x in lecteurs if parc in x.nom]
        assert len(antennes) == 2
        gauche, droite = sorted(antennes, key=lambda b: b.XMin)
        if parc == "Parc A":
            assert gauche.XMax <= pimp.X0 + 1e-6 and droite.XMin >= pimp.X0 + preau.RETRAIT - 1e-6
        else:
            assert gauche.XMax <= pimp.X1 - preau.RETRAIT + 1e-6 and droite.XMin >= pimp.X1 - 1e-6
        passage = pimp.porte_de_parc(parc).BoundBox
        for b in antennes:
            assert (b.YLength, b.ZLength) == pytest.approx((100, 300))
            assert 0 <= b.ZMin <= 5
            assert passage.YMin - 250 < b.YMax <= passage.YMin


def test_les_reservations_des_trappes_et_leurs_gonds_ont_disparu(modele, chiffrage):
    assert not [x.nom for x in modele.pieces if "Trappe préau" in x.designation]
    assert not [x for x in reservations.COULEURS if "Trappe" in x]
    assert "GONDS-LOQUET" not in {l.reference for l in chiffrage.lignes} | set(table_versionnee())
    equipees = {nom for x in modele.pieces if x.designation == "Gonds et loquet" for nom in x.fixation.fixe}
    assert {nom.rsplit(" ", 1)[0].split(" façade")[0] for nom in equipees} == {"Portillon", "Porte de service"}


# --- La vue 3D -------------------------------------------------------------------


def test_la_porte_a_son_groupe_ses_materiaux_et_son_etape_dans_la_vue_3d(modele):
    document, _ = lire(glb(modele))
    noeuds = document["nodes"]
    racines = {noeuds[i]["name"]: noeuds[i] for i in document["scenes"][document["scene"]]["nodes"]}
    enfants = [noeuds[i] for i in racines["Portes"]["children"]]
    assert {x.nom for x in modele.groupe("Portes")} == {n["name"] for n in enfants}
    materiaux = {document["materials"][document["meshes"][n["mesh"]]["primitives"][0]["material"]]["name"]
                 for n in enfants}
    assert {"Aluminium 6060, profilé", "Aluminium 5754, tôle", "EPDM"} <= materiaux
    etapes = {e["numero"]: e for e in document["scenes"][document["scene"]]["extras"]["etapes"]}
    assert {etapes[n["extras"]["etape"]]["nom"] for n in enfants} == {"Portes"}
    # La fiche d’une pièce de Thyra mène à Thyra ; celle du cadre, non.
    for n in enfants:
        propre = n["extras"]["designation"] in ("Cadre de porte des poules", *CADRE)
        attendu = None if propre else portes.PAGE_THYRA
        assert n["extras"].get("lien") == attendu, n["name"]


def test_la_porte_se_pose_apres_l_ossature_qui_la_porte(modele):
    def numero(groupe):
        return {etape(x).numero for x in modele.groupe(groupe)}.pop()

    assert numero("Ossature") < numero("Isolation et doublage") < numero("Portes")


# --- Le prix -----------------------------------------------------------------------


def test_une_ligne_par_porte_au_prix_et_a_la_date_de_sa_fiche(modele, chiffrage):
    lignes = [l for l in chiffrage.lignes if l.reference.startswith("THYRA-") and l.categorie != OUTILS]
    assert [l.designation for l in lignes] == [x.nom for x in modele.portes]
    for ligne, porte in zip(lignes, modele.portes):
        prix = porte.porte.fiche["prix"]
        assert ligne.rubrique == PORTES and ligne.quantite == 1
        assert ligne.section == f"Thyra {porte.porte.prereglage}"
        assert ligne.montant == pytest.approx(prix["total_eur"])
        assert ligne.article.date_releve.isoformat() == prix["date_releve"]
        assert ligne.lien == "https://argos-domotique.github.io/thyra/docs/porte/liste-des-pieces"
    # Les pièces de la porte s’achètent avec elle : ni débitées, ni chiffrées une à une.
    kit = {x.designation for x in modele.pieces if x.kit}
    en_portes = {l.designation for l in chiffrage.lignes if l.groupe == "Portes"}
    assert kit and not kit & en_portes
    brute = csv.DictReader(io.StringIO(csv_pieces(modele)), delimiter=";")
    assert [l["designation"] for l in brute if l["groupe"] == "Portes"] == [
        "Porte des poules", "Trappe vers le Parc A", "Trappe vers le Parc B",
        "Cadre de porte des poules", "Montant du cadre de trappe",
        "Traverse du cadre de trappe", "Traverse du cadre de trappe"]


def test_les_bois_des_portes_et_leurs_vis_sont_chiffres(modele, chiffrage):
    section = [l for l in chiffrage.lignes if l.rubrique == PORTES]
    assert {"Cadre de porte des poules", *CADRE} <= {l.designation for l in section}
    # Le cadre de la porte des poules : 2 vis par angle et 2 par côté. Une trappe : 2 vis en
    # biais à chaque bout de ses 4 traverses, 2 en tête de ses 3 montants.
    vis = {l.reference: l.besoin for l in section if l.reference.startswith("VIS-")}
    assert vis == {"VIS-INOX-5x60": 8 + 8, "VIS-INOX-6x100": 2 * (4 * 4 + 3 * 2)}
    bois = [l for l in section if l.reference == "BOIS-C4-45x95"]
    longueurs = sum(x.longueur_mm for parc in ("Parc A", "Parc B") for x in cadre(modele, parc))
    assert sum(l.besoin for l in bois) == pytest.approx(longueurs / 1000)
    assert all(l.montant for l in section)
    # Les montants qui reçoivent ses tire-fonds sont dans le débit de l’ossature.
    debites = sum(l.quantite for l in chiffrage.lignes if l.categorie == DEBIT
                  and l.designation in ("Montant", "Potelet"))
    assert debites == len([x for x in modele.groupe("Ossature")
                           if x.designation in ("Montant", "Potelet")])


@pytest.mark.parametrize("nombre", [1, 2, 3])
def test_l_outillage_de_thyra_est_compte_une_fois(modele, nombre):
    import dataclasses

    plusieurs = dataclasses.replace(modele, portes=tuple(
        dataclasses.replace(modele.portes[0], nom=f"Porte {k}") for k in range(nombre)))
    c = chiffrer(plusieurs, table_versionnee())
    assert len([l for l in c.lignes if l.reference == "THYRA-350x450"]) == nombre
    outillage = [l for l in c.lignes if l.reference == "THYRA-OUTILLAGE"]
    assert len(outillage) == 1 and outillage[0].rubrique == OUTILS
    assert outillage[0].montant == pytest.approx(modele.portes[0].porte.fiche["prix"]["outillage_eur"])


def test_le_csv_porte_la_section_portes_son_sous_total_et_le_lien(chiffrage):
    lignes = list(csv.DictReader(io.StringIO(csv_chiffrage(chiffrage)), delimiter=";"))
    section = [l for l in lignes if l["categorie"] == PORTES]
    assert section[0]["designation"] == "Porte des poules"
    assert section[0]["lien"] == portes.LISTE_ACHAT
    sous_total = next(l for l in lignes if l["categorie"] == "Sous-total" and l["designation"] == PORTES)
    assert float(sous_total["montant_eur"].replace(",", ".")) == pytest.approx(
        sum(float(l["montant_eur"].replace(",", ".")) for l in section))


# --- La page des plans ---------------------------------------------------------------


def _euros(x):
    return f"≈ {x:,.0f} €".replace(",", " ")


def test_la_page_cite_les_trois_facons_d_avoir_l_electronique():
    """Les trois portes, comptées comme la liste : chacune comme si elle était seule.
    Les totaux par porte sont ceux des listes d’achat de Thyra, au commit copié."""
    petite, grande = (portes.porte_thyra(x).fiche["prix"]["total_eur"] for x in portes.PREREGLAGES)
    assert _euros(petite + 2 * grande) in PAGE
    assert _euros(828.82 + 2 * 835.67) in PAGE  # circuits nus à souder
    assert _euros(987.47 + 2 * 994.32) in PAGE  # cartes livrées finies
    assert portes.LISTE_ACHAT in PAGE
    assert "surestimé" in PAGE


def test_le_tableau_des_pieces_a_la_section_portes():
    tableau = (DEPOT / "docs-site" / "src" / "components" / "TableauPieces.tsx").read_text("utf-8")
    assert f"['{PORTES}', [" in tableau
    assert "l.lien" in tableau
