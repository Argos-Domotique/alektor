"""Où va chaque vis, boulon et écrou du Tapis et des bacs de rétention (ticket
#50), des Bacs à fientes et du filtre (ticket #51), du Lavage (ticket #52), de la pose des portes (ticket #60) : un
emplacement chacun, calculé depuis le modèle, autant que la liste chiffrée en compte, et aucun qui touche ce qu’il ne doit pas toucher."""

import math
from collections import Counter

import FreeCAD
import Part
import pytest

from alektor import fixations, nettoyage, portes
from alektor.chiffrage import chiffrer
from alektor.modele import construire
from alektor.prix import table_versionnee
from parametres import Parametres

V = FreeCAD.Vector
JEUX = {
    "par défaut": Parametres(),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules, plancher 1,80 m": Parametres(nombre_poules=40, hauteur_plancher=1.80),
}
LONGUEURS = {"VIS-INOX-5x60": (5, 60), "VIS-INOX-6x100": (6, 100), "VIS-INOX-4x30": (4, 30),
             fixations.VIS_ACIER: (5.5, 60)}


@pytest.fixture(scope="module", params=JEUX.values(), ids=JEUX.keys())
def modele(request):
    return construire(request.param)


@pytest.fixture(scope="module")
def lots(modele):
    return fixations.tapis(modele)


@pytest.fixture(scope="module")
def console(modele):
    return fixations.bacs(modele)


@pytest.fixture(scope="module")
def lavage(modele):
    return fixations.lavage(modele)


@pytest.mark.parametrize("groupe, placer", [(nettoyage.GROUPE_TAPIS, fixations.tapis),
                                            (nettoyage.GROUPE_BACS, fixations.bacs),
                                            (nettoyage.GROUPE_LAVAGE, fixations.lavage),
                                            (portes.GROUPE, fixations.portes)])
def test_chaque_fixation_chiffree_a_son_emplacement(modele, groupe, placer):
    places = Counter(e.reference for lot in placer(modele).values() for e in lot
                     if e.reference not in fixations.FOURNIES)
    chiffrees = Counter()
    for ligne in chiffrer(modele, table_versionnee()).lignes:
        if (ligne.groupe == groupe and ligne.categorie == "Quincaillerie" and ligne.mesure == "u"
                and ligne.reference not in fixations.CONSOMMABLES):
            chiffrees[ligne.reference] += round(ligne.quantite)
    assert places == chiffrees


def test_une_rangee_de_vis_se_trace_au_metre_ruban():
    assert nettoyage.rangee(3100, 50, 300) == tuple(50 + 300 * k for k in range(11))
    assert nettoyage.rangee(189, 50, 300) == (50, 139)
    for longueur in (1284, 2789, 3289, 3789):
        r = nettoyage.rangee(longueur, 100, 300)
        assert r[0] == 100 and r[-1] == longueur - 100
        assert all(30 <= b - a <= 330 for a, b in zip(r, r[1:]))


def _corps(e):
    """Le corps de la vis, de sous sa tête à sa pointe."""
    diametre, longueur = LONGUEURS[e.reference]
    return Part.makeCylinder(diametre / 2, longueur, V(*e.point), V(*e.sens))


def test_chaque_fixation_est_sur_la_piece_qu_elle_nomme(modele, lots, console, lavage):
    par_nom = {p.nom: p for p in modele.pieces}
    places = [e for lot in [*lots.values(), *console.values(), *lavage.values()] for e in lot]
    # Les pattes soudées d’une pièce en font partie : la vis du capot les traverse.
    # De même l’équerre boulonnée sur le coffret, ou sur un support : sa vis passe par elle.
    pattes = [(e.sur, e.forme.BoundBox) for e in places if e.forme
              and (e.reference in fixations.FOURNIES or e in lavage["équerres du coffret"] + lavage["équerres des supports"])]
    des_lignes = [e for lot, es in lavage.items() for e in es
                  if lot in ("colliers dehors", "colliers arrière", "colliers façade", "colliers des montées")]
    for lot in [*lots.values(), *console.values(), *lavage.values()]:
        for e in lot:
            boite = par_nom[e.sur].forme.BoundBox
            for sur, patte in pattes:
                if sur == e.sur:
                    boite.add(patte)
            # Un collier des lignes et sa vis sont de part et d’autre des 40 mm qui
            # séparent le tube du mur.
            boite.enlarge(nettoyage.LIGNE_RECUL if e in des_lignes else 20)
            assert boite.isInside(V(*e.point)), (e.reference, e.sur, e.point)


def test_aucune_vis_ne_touche_l_acier_ni_une_autre_vis(modele, lots):
    """Une vis trop longue au point bas, où les tasseaux n’ont que 10 mm,
    buterait sur une traverse du châssis ; deux vis au même endroit fendraient
    le bois."""
    acier = [p.forme for p in modele.groupe("Châssis")]
    acier += [p.forme for p in modele.groupe(nettoyage.GROUPE_TAPIS)
              if p.designation.startswith("Rouleau")]
    vis = [(e, _corps(e)) for lot in lots.values() for e in lot
           if e.reference in LONGUEURS and "bande 2" not in e.sur]
    assert len(vis) > 80
    for e, corps in vis:
        if e.reference == fixations.VIS_ACIER:
            continue  # faite pour percer l’acier : voir le test suivant
        for forme in acier:
            if corps.BoundBox.intersect(forme.BoundBox):
                assert corps.common(forme).Volume < 1e-3, (e.reference, e.sur, e.point)
    for i, (e, a) in enumerate(vis):
        for f, b in vis[i + 1:]:
            if a.BoundBox.intersect(b.BoundBox):
                assert a.distToShape(b)[0] > 1.5, (e, f)


def test_les_tasseaux_et_leur_appui_sont_visses_dans_le_chassis(modele, lots):
    """Rien ne tient par son seul poids : chaque tasseau et chaque appui a au
    moins deux vis, et chacune prend dans l’acier du châssis."""
    chassis = [p.forme for p in modele.groupe("Châssis")]
    vis = [e for lot in lots.values() for e in lot if e.reference == fixations.VIS_ACIER]
    par_piece = Counter(e.sur for e in vis)
    for p in modele.groupe(nettoyage.GROUPE_TAPIS):
        # Le second bois de l’appui se visse dans le premier.
        if p.designation == "Tasseau de bac" or (p.designation == "Appui des tasseaux" and p.nom.endswith(" 1")):
            assert par_piece[p.nom] >= 2, p.nom
        elif p.designation == "Appui des tasseaux":
            assert sum(e.sur == p.nom for e in lots["appuis 2"]) >= 2, p.nom
    for e in vis:
        corps = _corps(e)
        assert any(corps.common(f).Volume > 10 for f in chassis
                   if corps.BoundBox.intersect(f.BoundBox)), (e.sur, e.point)


def test_les_vis_ne_percent_ni_l_evacuation_ni_le_passage_des_tiges(modele, lots):
    obstacles = [p.forme for p in modele.groupe(nettoyage.GROUPE_TAPIS)
                 if p.designation == "Évacuation de bac"]
    obstacles += [p.forme.Solids[1] for p in modele.groupe(nettoyage.GROUPE_TAPIS)
                  if p.designation == "Tendeur à vis"]
    for lot in lots.values():
        for e in lot:
            if e.reference in LONGUEURS:
                for forme in obstacles:
                    if _corps(e).BoundBox.intersect(forme.BoundBox):
                        assert _corps(e).common(forme).Volume < 1e-3, (e.reference, e.sur)


def test_les_vis_du_fond_ne_ressortent_pas_sous_les_tasseaux(modele, lots):
    """Au plus 5 mm de pointe, au bout mince, là où c’est le vide de la console."""
    chassis = modele.parametres.hauteur_plancher * 1000
    for e in lots["fond"]:
        assert _corps(e).BoundBox.ZMin > chassis - 5, (e.reference, e.point)


# --- Les Bacs à fientes et le filtre (ticket #51) ------------------------------------

# Tête (sur angles) et corps hors tout, de la face serrée : ce que la vis occupe.
BOULONS = {"INOX-TH-M8x50": (15, 5.3, 8, 50), "INOX-TH-M8x80": (15, 5.3, 8, 80)}
ECROU_M8 = (15, 8.5)


def _volume(e):
    """Ce qu’occupe une fixation de la console."""
    p, sens = V(*e.point), V(*e.sens)
    if e.forme is not None:
        return e.forme
    if e.reference in BOULONS:
        tete, haut, corps, longueur = BOULONS[e.reference]
        return Part.makeCylinder(tete / 2, haut, p - sens * haut, sens).fuse(
            Part.makeCylinder(corps / 2, longueur, p, sens))
    if "ECROU" in e.reference:
        return Part.makeCylinder(ECROU_M8[0] / 2, ECROU_M8[1], p - sens * ECROU_M8[1], sens)
    if e.reference == "VIS-AUTOFOREUSE-4.8x19":
        return Part.makeCylinder(2.4, 19, p, sens)
    return None


def test_les_boulons_du_berceau_ne_se_touchent_pas_et_laissent_passer_les_bacs(modele, console):
    """Les deux boulons d’une équerre ne se gênent pas, et rien du berceau
    n’entre dans la course d’un bac, qui se tire jusqu’au-delà des bras."""
    equerres = [(e, _volume(e)) for e in console["équerres des traverses"] if e.forme is None]
    bras = [(e, _volume(e)) for e in console["boulons des bras"] if e.forme is None]
    assert equerres and bras
    for e, a in equerres:
        for f, b in bras:
            if a.BoundBox.intersect(b.BoundBox):
                assert a.common(b).Volume < 1e-3, (e, f)
    courses = []
    for p in modele.groupe(nettoyage.GROUPE_BACS):
        if p.designation == "Bac à fientes":
            b = p.forme.BoundBox
            courses.append(Part.makeBox(1000, b.YLength, b.ZLength, V(b.XMax - 1000, b.YMin, b.ZMin)))
    for lot in ("équerres des traverses", "boulons des bras", "pattes du capot", "vis des glissières"):
        for e in console[lot]:
            for course in courses:
                volume = _volume(e)
                if volume.BoundBox.intersect(course.BoundBox):
                    assert volume.common(course).Volume < 1e-3, (lot, e.sur, e.point)


# Ce que chaque lot dessiné peut toucher ou pénétrer : la pièce où il s’emboîte.
EMBOITE = {
    "équerres des traverses": (),
    "boulons des bras": (),
    "pattes du capot": ("Capot des bacs à fientes",),
    "embouts": (), "tronçons": (), "réductions": (),
    "manchons": ("Drain d’épandage",),
    "colliers": ("Chaussette filtrante",),
    "appuis des grilles": ("Grille filtrante",),
}


def test_aucune_fixation_dessinee_n_entre_dans_une_piece(modele, console):
    """Le guide dit où poser chaque équerre, patte et raccord : il faut que la
    place soit libre sur le vrai bloc."""
    autour = modele.groupe(nettoyage.GROUPE_BACS) + modele.groupe("Console du pignon technique")
    avec_forme = {lot for lot, es in console.items() if any(e.forme is not None for e in es)}
    assert avec_forme == set(EMBOITE)
    for lot, permises in EMBOITE.items():
        for e in console[lot]:
            if e.forme is None:
                continue
            for p in autour:
                if p.designation in permises or not p.forme.BoundBox.intersect(e.forme.BoundBox):
                    continue
                assert p.forme.common(e.forme).Volume < 1, (lot, e.reference, p.nom)


def test_un_boulon_de_bras_serre_les_deux_equerres_qui_se_font_face(modele, console):
    bras = [p for p in modele.pieces if p.designation == "Bras de console"]
    traverses = [p for p in modele.pieces if p.designation == "Traverse de berceau"]
    boulons = [e for e in console["boulons des bras"] if e.reference == "INOX-TH-M8x80"]
    assert len(boulons) == 2 * len(bras)
    assert len(traverses) == 2 * (len(bras) - 1)


# --- Le Lavage (ticket #52) ----------------------------------------------------------------

# La pièce du modèle où chaque fixation dessinée s’emboîte, ou qu’elle représente.
EMBOITE_LAVAGE = {
    "charnières": (), "grenouillères": (), "équerres du coffret": (), "équerres des supports": (),
    "joint": ("Coffret de la nourrice",),  # le coffret fermé est dessiné d’un bloc
    "presse-étoupes": (),
    "raccord du réducteur": ("Arrivée de la nourrice",),
    "bouchon de l’arrivée": ("Arrivée de la nourrice",),
    "tés réduits": ("Nourrice",), "second départ": ("Nourrice",),
    "réduction": ("Manomètre", "Nourrice"),
    "servomoteurs": ("Vanne à bille motorisée",),
    "câbles": (),
    "colliers de la nourrice": (),
    "colliers dehors": (),
    "colliers arrière": ("Panne",),  # elle affleure le mur à 1 mm près : le pied s’y pose
    "colliers façade": (), "colliers des montées": (),
}


def test_aucune_fixation_du_lavage_n_entre_dans_une_piece(modele, lavage):
    """Charnières, grenouillères, presse-étoupes, colliers : la place est libre sur le
    vrai bloc, jusque dans les 8 mm entre le coffret et le bardage."""
    avec_forme = {lot for lot, es in lavage.items() if any(e.forme is not None for e in es)}
    assert avec_forme == set(EMBOITE_LAVAGE)
    for lot, permises in EMBOITE_LAVAGE.items():
        for e in lavage[lot]:
            if e.forme is None:
                continue
            for p in modele.pieces:
                if p.designation in permises or not p.forme.BoundBox.intersect(e.forme.BoundBox):
                    continue
                assert p.forme.common(e.forme).Volume < 1, (lot, e.reference, p.nom)


def test_les_vis_du_coffret_et_des_supports_tiennent_dans_l_ossature(modele, lavage):
    """La vis de 100 traverse le bardage et son vide : il lui faut au moins 40 mm de bois
    d’ossature au bout, et jamais le bord de la pièce."""
    bois = [p for p in modele.groupe("Ossature") if p.designation in ("Montant", "Lisse basse", "Lisse haute")]
    vis = [e for lot in ("vis du coffret", "vis des supports") for e in lavage[lot]]
    assert len(vis) == 10
    for e in vis:
        prise = sum(_corps(e).common(p.forme).Volume for p in bois) / (math.pi * 3 ** 2)
        assert prise >= 40, (e.reference, e.point, prise)


def test_aucun_boulon_du_coffret_ne_touche_un_organe(modele, lavage):
    """Les vis M4 ressortent de 13 mm dans le coffret."""
    organes = [p for p in modele.groupe(nettoyage.GROUPE_LAVAGE)
               if p.designation not in ("Coffret de la nourrice", "Support des lignes")]
    for lot in ("charnières", "grenouillères", "équerres du coffret", "équerres des supports"):
        for e in lavage[lot]:
            if e.reference != fixations.M4:
                continue
            corps = Part.makeCylinder(3.5, 25, V(*e.point), V(*e.sens))
            for p in organes:
                if corps.BoundBox.intersect(p.forme.BoundBox):
                    assert corps.common(p.forme).Volume < 1e-3, (lot, e.point, p.nom)


def test_un_collier_tient_chaque_tube_entre_deux_raccords(modele, lavage):
    """Dedans, chaque tube visible sur plus de 60 mm a un collier au moins, et jamais
    plus de 60 cm entre deux appuis."""
    for p in modele.groupe(nettoyage.GROUPE_LAVAGE):
        b = p.forme.BoundBox
        if p.designation != "Ligne de lavage" or b.XMin < 0:
            continue
        siens = [e for lot in lavage.values() for e in lot if e.reference == "COLLIER-PE-25" and e.sur == p.nom]
        visible = p.longueur_mm - 2 * nettoyage.EMBOITEMENT
        assert len(siens) >= visible / nettoyage.COLLIER_PAS or visible < nettoyage.COLLIER_MINIMUM, p.nom


# --- Les portes (ticket #60) -----------------------------------------------------------------

TIRE_FOND = (6, 120)  # fourni avec la porte Thyra


@pytest.fixture(scope="module")
def pose(modele):
    return fixations.portes(modele)


def _prise(corps, diametre, pieces):
    """La longueur de vis (mm) prise dans ces pièces."""
    return sum(corps.common(p.forme).Volume for p in pieces) / (math.pi * (diametre / 2) ** 2)


def _bois(modele):
    return [p for p in modele.groupe("Ossature") + modele.groupe(portes.GROUPE) + modele.groupe("Clôture du préau")
            if not p.kit]


def test_chaque_vis_des_cadres_prend_dans_le_bois_qu_elle_tient(modele, pose):
    """Au moins 30 mm dans la pièce suivante, et la pointe ne ressort nulle part."""
    bois = _bois(modele)
    vis = [e for lot in pose.values() for e in lot if e.reference in LONGUEURS]
    assert len(vis) == 16 + 44
    for e in vis:
        corps, (diametre, longueur) = _corps(e), LONGUEURS[e.reference]
        proches = [p for p in bois if p.forme.BoundBox.intersect(corps.BoundBox)]
        dans = [p for p in proches if p.nom == e.sur]
        suivantes = [p for p in proches if p.nom != e.sur]
        if e in pose["angles du cadre"]:  # le cadre est une seule pièce du modèle
            assert _prise(corps, diametre, dans) == pytest.approx(longueur, abs=0.5), e
            continue
        assert _prise(corps, diametre, suivantes) >= 30, (e.sur, e.point)
        pointe = V(*e.point) + V(*e.sens) * longueur
        assert any(p.forme.isInside(pointe, 0.1, True) for p in suivantes), (e.sur, e.point)


def test_les_tire_fonds_prennent_30_mm_dans_le_bois(modele, pose):
    bois = _bois(modele)
    tire_fonds = [e for lot in pose.values() for e in lot if e.reference == fixations.TIRE_FOND]
    assert len(tire_fonds) == 6 * len(modele.portes)
    for e in tire_fonds:
        corps = Part.makeCylinder(3, TIRE_FOND[1], V(*e.point), V(*e.sens))
        assert _prise(corps, 6, [p for p in bois if p.forme.BoundBox.intersect(corps.BoundBox)]) >= 29.5, e


def test_aucune_vis_des_portes_n_en_touche_une_autre(pose):
    corps = [(e, Part.makeCylinder(3, TIRE_FOND[1], V(*e.point), V(*e.sens))
              if e.reference == fixations.TIRE_FOND else _corps(e)) for lot in pose.values() for e in lot]
    for i, (e, a) in enumerate(corps):
        for f, b in corps[i + 1:]:
            if a.BoundBox.intersect(b.BoundBox):
                assert a.distToShape(b)[0] > 1.5, (e, f)
