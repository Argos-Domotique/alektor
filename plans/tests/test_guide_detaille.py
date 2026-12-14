"""Les guides détaillés du Tapis et des bacs de rétention (ticket #50), des Bacs
à fientes et du filtre (ticket #51), du Lavage (ticket #52), de la pose des portes (ticket #60) : une opération par sous-étape, des cotes et
des trous lus sur le modèle, chaque vis dessinée à sa place et comptée, des
images dont aucun texte n’en couvre un autre."""

import math
import re
from collections import Counter

import pytest

from alektor import abri, fixations, guides, nettoyage
from alektor.chiffrage import chiffrer
from alektor.image_guide import HAUTEUR, LARGEUR, image
from alektor.modele import construire
from alektor.notice import OPERATIONS, cotes_de_pose, mm, pieces, position
from alektor.prix import table_versionnee
from parametres import Parametres

DETAILLES = (guides.TAPIS, guides.BACS, guides.LAVAGE, guides.PORTES)
JEUX = {
    "par défaut": Parametres(),
    "20 poules": Parametres(nombre_poules=20),
    "40 poules, plancher 1,80 m": Parametres(nombre_poules=40, hauteur_plancher=1.80),
}


@pytest.fixture(scope="module", params=JEUX.values(), ids=JEUX.keys())
def modele(request):
    return construire(request.param)


@pytest.fixture(scope="module", params=DETAILLES, ids=lambda g: g.prefixe)
def guide(request):
    return request.param


@pytest.fixture(scope="module")
def titre(guide):
    return lambda i: f"{i + 1}. {guide.sous_etapes[i].titre}"


@pytest.fixture(scope="module")
def details(modele, guide):
    return [s.detail(modele) for s in guide.sous_etapes]


@pytest.fixture(scope="module")
def images(modele, guide):
    return [image(modele, guide, i) for i in range(1, len(guide.sous_etapes) + 1)]


@pytest.fixture(scope="module")
def donnees(modele, guide):
    return [s for e in guides.donnees(modele, guide)["etapes"] for s in e["sous_etapes"]]


def _numero_de(detail, trou):
    return next(n for n, l in enumerate(cotes_de_pose(detail), 1) if l.trou is trou)


def _cotes(detail):
    return list(detail.cotes) + [c for t in detail.trous for c in t.cotes]


# --- Une opération, son outil ----------------------------------------------------


def test_chaque_sous_etape_fait_une_operation(guide):
    for s in guide.sous_etapes:
        assert s.operation in OPERATIONS, s.titre
        assert s.partie, s.titre
    # Percer et poser ne se mélangent pas : qui perce ne pose ni pièce ni vis.
    for s in guide.sous_etapes:
        if s.operation in ("tracer", "couper", "percer", "vérifier"):
            assert not s.pose, s.titre


def test_percer_nomme_le_diametre_de_chaque_outil(details, guide):
    for s, d in zip(guide.sous_etapes, details):
        outils = " ".join(s.outils)
        if s.operation == "percer":
            assert re.search(r"Ø \d", outils), s.titre
            # Le logement de la collerette se creuse à la fraise, au compas.
            if "Défonceuse" not in outils:
                for t in d.trous:
                    assert f"Ø {mm(t.diametre)}" in outils, (s.titre, t.objet)


def test_visser_nomme_l_embout_et_boulonner_la_cle(guide):
    for s in guide.sous_etapes:
        references = [q.reference or "" for q in s.quincaillerie]
        outils = " ".join(s.outils)
        if any(r.startswith("VIS-") for r in references):
            assert re.search(r"TX\d\d|Pozidriv n° \d", outils), s.titre
        if any("INOX-TH" in r for r in references):
            assert re.search(r"clés plates de \d", outils), s.titre


# --- Les cotes ----------------------------------------------------------------------


def test_chaque_geste_qui_fabrique_ou_pose_est_cote(details, guide, titre):
    for i, (s, d) in enumerate(zip(guide.sous_etapes, details)):
        if s.operation != "vérifier" or d.cotes:
            assert _cotes(d), titre(i)


def _centre_du_cercle(arete):
    """Le centre d’une arête ronde ; `None` pour toute autre."""
    try:
        courbe = arete.Curve
    except TypeError:  # FreeCAD ne sait pas nommer cette courbe (un raccord de formes)
        return None
    return tuple(courbe.Center) if courbe.TypeId == "Part::GeomCircle" else None


def _sommets(formes):
    return [(v.Point.x, v.Point.y, v.Point.z) for f in formes for v in f.Vertexes]


def test_les_cotes_mesurent_le_modele(modele, details, guide, titre):
    """Chaque bout d’une cote est, dans la direction mesurée, un bord, un axe ou
    une fixation du modèle (ou de la pièce dans son état du moment) : aucune
    cote ne flotte."""
    lots = guide.lots(modele)
    points_vis = [e.point for lot in lots.values() for e in lot]
    boites = [p.forme.BoundBox for p in modele.pieces]
    boites += [e.forme.BoundBox for lot in lots.values() for e in lot if e.forme is not None]
    tous = _sommets([p.forme for p in modele.pieces if p.groupe == guide.bloc]) + points_vis
    # L’axe de chaque trou rond percé dans une pièce du bloc.
    tous += [c for p in modele.pieces if p.groupe == guide.bloc for a in p.forme.Edges
             if (c := _centre_du_cercle(a))]
    for i, (s, d) in enumerate(zip(guide.sous_etapes, details)):
        retouchees = [d.retouches[p.designation](p) for p in pieces(modele, s.vue.montrees)
                      if p.designation in d.retouches]
        ici = [f.BoundBox for f in retouchees + list(d.formes) + list(d.decor)]
        sommets = tous + _sommets(retouchees + list(d.formes))
        for c in _cotes(d):
            assert c.valeur > 0, (titre(i), c.quoi)
            ecarts = [abs(u - v) for u, v in zip(c.a, c.b)]
            axe = max(range(3), key=lambda k: ecarts[k])
            if sum(e > 0.01 for e in ecarts) > 1:
                continue  # en biais : la croix de l’incision, le ressort
            nom = "XYZ"[axe]
            connues = [getattr(b, f"{nom}{m}") for b in boites + ici for m in ("Min", "Max")]
            connues += [getattr(b.Center, nom.lower()) for b in boites]
            connues += [p[axe] for p in sommets]
            for bout in (c.a[axe], c.b[axe]):
                pres = min(abs(bout - v) for v in connues)
                # 0,6 mm : un bord de la pente pris entre deux sommets.
                assert pres < 0.6 or nom == "Z", (titre(i), c.objet, c.quoi, bout, pres)


def test_chaque_cote_a_son_numero_sur_l_image_et_sa_ligne_dessous(details, images, donnees, titre):
    """Comme chez Thyra : le dessin ne porte que des numéros cerclés, et les « Cotes
    de pose », dans l’image, disent ce que chacun mesure."""
    for i, (d, im, s) in enumerate(zip(details, images, donnees)):
        lignes = cotes_de_pose(d)
        assert s["cotes"] == [l.texte for l in lignes], titre(i)
        assert len(set(s["cotes"])) == len(lignes), titre(i)
        attendus = Counter({str(n): len(l.cotes) for n, l in enumerate(lignes, 1) if l.cotes})
        assert Counter(e.texte for e in im.etiquettes if e.genre == "cote") == attendus, titre(i)
        assert im.svg.count('class="numero"') == len(lignes), titre(i)
        assert (">Cotes de pose, en mm " in im.svg) == bool(lignes), titre(i)
        for l in lignes:
            for c in l.cotes:
                assert l.texte.startswith(f"{c.objet} : ") and f"{mm(c.valeur)}\u00a0mm" in l.texte, titre(i)
        assert " ".join(e.texte for e in im.etiquettes if e.genre == "ligne") == " ".join(s["cotes"]), titre(i)


@pytest.mark.parametrize("quoi, phrase", [
    ("longueur", "longueur 12 mm"),
    ("centre, depuis le bord côté façade", "centre à 12 mm du bord côté façade"),
    ("depuis l’axe du té", "à 12 mm de l’axe du té"),
    ("de l’un au suivant", "12 mm de l’un au suivant"),
    ("la première, sous le dessus de la cale", "la première à 12 mm sous le dessus de la cale"),
    ("ce qui entre dans le té", "ce qui entre dans le té : 12 mm"),
])
def test_une_cote_se_lit_comme_une_phrase(quoi, phrase):
    assert position(quoi, "12 mm") == phrase


# --- Les trous -----------------------------------------------------------------------


def test_chaque_trou_dit_son_diametre_sa_place_et_son_entraxe(details, images, donnees, guide, titre):
    vus = 0
    for i, (d, im, s) in enumerate(zip(details, images, donnees)):
        for t in d.trous:
            vus += 1
            assert len(t.positions) == 2, titre(i)
            axes = []
            for c in t.positions:
                assert "depuis" in c.quoi, (titre(i), c.quoi)
                # La cote part bien du centre d’un trou.
                assert min(math.dist(c.b, centre) for centre in t.centres) < 0.01, (titre(i), t.objet)
                ecarts = [abs(u - v) for u, v in zip(c.a, c.b)]
                axes.append(ecarts.index(max(ecarts)))
            assert axes[0] != axes[1], (titre(i), t.objet, "les deux positions sont parallèles")
            if len(t.centres) > 1:
                assert t.pas, (titre(i), t.objet)
                for c in t.pas:
                    paires = [math.dist(p, q) for p in t.centres for q in t.centres if p != q]
                    assert min(abs(c.valeur - x) for x in paires) < 0.5, (titre(i), t.objet)
            # Le numéro cerclé du trou, et sa ligne sous l’image.
            n = _numero_de(d, t)
            assert [e.texte for e in im.etiquettes if e.genre == "trou"].count(str(n)) == 1, (titre(i), n)
            combien = f"{len(t.centres)} × " if len(t.centres) > 1 else ""
            assert s["cotes"][n - 1] == (
                f"{t.objet} : {combien}Ø\u00a0{mm(t.diametre)}\u00a0mm, {t.profondeur}"), titre(i)
    assert vus >= {guides.TAPIS: 12, guides.BACS: 7, guides.LAVAGE: 12, guides.PORTES: 11}[guide]


@pytest.mark.parametrize("guide", [guides.TAPIS], ids=["guide-tapis"], indirect=True)
def test_les_trous_de_la_liste_sont_ceux_des_pieces(modele, details, guide):
    """Les trous que le modèle perce se retrouvent dans une étape « percer », à
    leur diamètre et sur leur axe, et inversement."""
    perces = [t for s, d in zip(guide.sous_etapes, details) if s.operation == "percer" for t in d.trous]
    for debut, diametres in (("Fond de bac bande 1 ", (nettoyage.EVACUATION_PERCAGE,)),
                             ("Cale du capteur ", (12,))):
        piece = pieces(modele, (debut,))[0]
        for diametre in diametres:
            faces = [f for f in piece.forme.Faces if f.Surface.TypeId == "Part::GeomCylinder"
                     and abs(2 * f.Surface.Radius - diametre) < 0.01]
            assert faces, piece.nom
            du_guide = [c for t in perces if t.piece == piece.nom and t.diametre == diametre for c in t.centres]
            for face in faces:
                axe, centre = face.Surface.Axis, face.Surface.Center
                ecarts = [((type(axe)(*c) - centre).cross(axe)).Length for c in du_guide]
                assert min(ecarts) < 0.1, (piece.nom, diametre)


def test_chaque_avant_trou_est_a_la_place_de_sa_vis(modele, details, guide, titre):
    places = [e.point for lot in guide.lots(modele).values() for e in lot]
    for i, (s, d) in enumerate(zip(guide.sous_etapes, details)):
        if s.operation != "percer":
            continue
        for t in d.trous:
            if t.piece.startswith("Fond") or t.diametre >= 11 and t.diametre != 14:
                continue
            sens = [abs(x) for x in t.sens]
            k = sens.index(max(sens))
            for centre in t.centres:
                a_plat = [math.dist(centre[:k] + centre[k + 1:], p[:k] + p[k + 1:]) for p in places]
                assert min(a_plat) < 0.1, (titre(i), t.objet)


# --- Le fond ---------------------------------------------------------------------------


@pytest.mark.parametrize("guide", [guides.TAPIS], ids=["guide-tapis"], indirect=True)
def test_l_image_du_fond_montre_tout_ce_qu_il_faut_pour_le_monter(modele, details, images, guide):
    i = next(i for i, s in enumerate(guide.sous_etapes) if s.titre == "Visser le fond")
    d, im = details[i], images[i]
    legende = "\n".join(l.texte for l in cotes_de_pose(d))
    fond = pieces(modele, ("Fond de bac bande 1 ",))[0].forme.BoundBox
    evacuation = pieces(modele, ("Évacuation de bac bande 1 ",))[0].forme.BoundBox.Center
    tasseaux = pieces(modele, ("Tasseau de bac bande 1 ",))
    for valeur in (fond.XLength, fond.YLength, evacuation.x - fond.XMin, evacuation.y - fond.YMin,
                   nettoyage.VIS_PAS, nettoyage.VIS_FOND_RETRAIT,
                   tasseaux[1].forme.BoundBox.YMin - tasseaux[0].forme.BoundBox.YMin):
        assert f"{mm(valeur)}\u00a0mm" in legende, mm(valeur)
    assert legende.count(f"Ø\u00a0{nettoyage.EVACUATION_PERCAGE}\u00a0mm") == 1
    # Une ligne de vissage en tirets par tasseau, sur son axe.
    assert sorted(a[1] for a, _ in d.axes) == pytest.approx(
        sorted(t.forme.BoundBox.Center.y for t in tasseaux))
    assert "stroke-dasharray" in im.svg


# --- La visserie --------------------------------------------------------------------------


# La cornière est une barre qu’on coupe, le ruban et la colle s’étalent : ce ne
# sont pas des fixations, aucun emplacement ne les attend.
SANS_PLACE = fixations.CONSOMMABLES | {"CORNIERE-INOX-40x40x4"}


def _fournie(article: str) -> str:
    """Le nom, dans fixations.FOURNIES, d’un article livré avec sa pièce ; vide
    s’il en est déjà solidaire (l’écrou d’un passe-paroi)."""
    return next((f for f in fixations.FOURNIES if article.lower().startswith(f)), "")


def test_chaque_fixation_est_dessinee_par_une_seule_sous_etape(modele, details, guide, titre):
    """Les lots sont répartis sans reste ni doublon, et leur compte est celui de
    la quincaillerie de la sous-étape, puis celui de la liste chiffrée."""
    lots = guide.lots(modele)
    poses = Counter(lot for d in details for lot in d.lots)
    assert {nom for nom, lot in lots.items() if lot} <= set(poses)
    assert all(n == 1 for n in poses.values()), poses
    bloc = modele.groupe(guide.bloc)
    total = Counter()
    for i, (s, d) in enumerate(zip(guide.sous_etapes, details)):
        dessines = Counter(e.reference for lot in d.lots for e in lots.get(lot, ()))
        annonces = Counter()
        for q in s.quincaillerie:
            if q.reference not in SANS_PLACE and q.compte(bloc):
                nom = q.reference or _fournie(q.article)
                if nom:
                    annonces[nom] += round(q.compte(bloc))
        assert dessines == annonces, titre(i)
        total += dessines
    chiffree = Counter()
    for ligne in chiffrer(modele, table_versionnee()).lignes:
        if ligne.groupe == guide.bloc and ligne.categorie == "Quincaillerie":
            chiffree[ligne.reference] += ligne.quantite
    for reference in SANS_PLACE:
        chiffree.pop(reference, None)
    # Ce qui est livré avec sa pièce n’est pas chiffré à part.
    assert Counter({r: k for r, k in total.items() if r not in fixations.FOURNIES}) == chiffree


def test_chaque_article_est_nomme_et_compte_sur_son_image(modele, details, images, guide, titre):
    lots = guide.lots(modele)
    for i, (d, im) in enumerate(zip(details, images)):
        references = Counter(e.reference for lot in d.lots for e in lots.get(lot, ()))
        textes = [e.texte for e in im.etiquettes if e.genre == "article"]
        for reference, n in references.items():
            etiquette = [t for t in textes if f" × {reference}" in t]
            assert len(etiquette) == 1, (titre(i), reference)
            montres = int(etiquette[0].split(" × ")[0])
            assert montres == n or f"({n} en tout)" in etiquette[0], (titre(i), etiquette)
            assert 1 <= montres <= n


def _hauteur(im):
    return int(re.search(r'viewBox="0 0 \d+ (\d+)"', im.svg)[1])


# --- Les images --------------------------------------------------------------------------------


def test_aucun_texte_n_en_couvre_un_autre(images, titre):
    for i, im in enumerate(images):
        for k, e in enumerate(im.etiquettes):
            x0, y0, x1, y1 = e.boite
            assert 0 <= x0 and 0 <= y0 and x1 <= LARGEUR and y1 <= _hauteur(im), (titre(i), e)
            assert (y0 >= HAUTEUR) == (e.genre == "ligne"), (titre(i), e)
            for o in im.etiquettes[k + 1:]:
                a0, b0, a1, b1 = o.boite
                assert x1 <= a0 or a1 <= x0 or y1 <= b0 or b1 <= y0, (titre(i), e, o)


def test_les_textes_restent_lisibles_sur_un_telephone(images, titre):
    """L’image tient dans 340 px de large au moins : un texte de 14 y fait
    encore 6,6 px."""
    for i, im in enumerate(images):
        for classe, corps in re.findall(r'class="(\w+)" [^>]*font-size="(\d+)"', im.svg):
            assert int(corps) >= {"article": 16}.get(classe, 14), (titre(i), classe)


def test_chaque_image_situe_la_sous_etape(images, titre):
    for i, im in enumerate(images):
        assert im.svg.count('class="vignette"') == 1, titre(i)
        assert ">Déjà monté</text>" in im.svg, titre(i)


def test_un_gros_plan_montre_ce_que_la_vue_ne_peut_pas_montrer(details, images, titre):
    """Aucune cote n’est dessinée en moins de 6 px : plus petite, elle passe sur
    le gros plan, qui existe dès qu’une cote ou un trou y est envoyé."""
    assert sum('class="gros-plan"' in im.svg for im in images) >= 8
    for i, (d, im) in enumerate(zip(details, images)):
        assert ('class="gros-plan"' in im.svg) == (d.loupe is not None), titre(i)
        if any(c.loupe for c in _cotes(d)) or any(t.loupe for t in d.trous):
            assert d.loupe is not None, titre(i)
        assert len(im.cotes) == len(_cotes(d)), titre(i)
        for cote, longueur in im.cotes:
            assert longueur >= 6, (titre(i), cote.objet, cote.quoi, longueur)


# --- Le berceau, le collecteur et la grille, depuis un repère visible ------------------------------


@pytest.mark.parametrize("guide", [guides.BACS], ids=["guide-bacs"], indirect=True)
def test_le_bloc_de_la_console_se_cote_depuis_un_repere_visible(modele, guide, details):
    """Les traverses et les bacs depuis le bout des bras, les glissières et le
    collecteur depuis le flanc d’un bras, la hauteur de la grille depuis leur
    dessus : jamais depuis la PHE, qu’on ne voit pas."""
    def boites(nom):
        return [p.forme.BoundBox for p in pieces(modele, (nom,))]

    par_titre = {s.titre: d for s, d in zip(guide.sous_etapes, details)}
    bras, t1, t2 = boites("Bras de console ")[0], *(b for k in (1, 2) for b in boites(f"Traverse de berceau {k}"))
    glissieres = boites("Glissière de bac à fientes bande 1 ")
    (grille,), (auge,) = boites("Grille filtrante bande 1 "), boites("Collecteur d’eau filtrée ")
    attendues = {
        "Percer les bras": [t1.Center.x - bras.XMin, t2.Center.x - t1.Center.x],
        "Boulonner les traverses entre les bras": [t1.Center.x - bras.XMin, t1.ZMax - bras.ZMin],
        "Tracer la place des glissières": [glissieres[0].YMin - bras.YMax],
        "Visser les glissières": [glissieres[0].YMin - bras.YMax],
        "Poser le collecteur sur les bras": [-auge.XMax],
        "Accrocher les grilles au collecteur": [grille.ZMin - bras.ZMax, grille.ZMax - bras.ZMax],
        "Vérifier la pente des grilles": [grille.XLength, grille.ZLength],
    }
    for titre_, valeurs in attendues.items():
        cotes = [c.valeur for c in _cotes(par_titre[titre_])]
        for valeur in valeurs:
            assert min(abs(valeur - c) for c in cotes) < 0.6, (titre_, valeur, cotes)
    pente = math.degrees(math.atan2(grille.ZLength, grille.XLength))
    assert pente == pytest.approx(nettoyage.PENTE_GRILLE, abs=1)
    for s in guide.sous_etapes:
        assert "PHE" not in " ".join(s.consignes) + s.reglage, s.titre


# --- Le Lavage : le coffret ouvert, et les longueurs à couper ------------------------------------------

LAVAGE = pytest.mark.parametrize("guide", [guides.LAVAGE], ids=["guide-lavage"], indirect=True)
ORGANES = {"Réducteur de pression", "Nourrice", "Manomètre", "Robinet de purge", "Vanne à bille motorisée",
           "Raccord de la vanne"}


def _par_titre(guide, details):
    return {s.titre: (s, d) for s, d in zip(guide.sous_etapes, details)}


def _mesures(detail):
    """Les cotes d’une sous-étape : (quoi, axe, valeur)."""
    sortie = []
    for c in _cotes(detail):
        ecarts = [abs(u - v) for u, v in zip(c.a, c.b)]
        sortie.append((c.quoi, "xyz"[ecarts.index(max(ecarts))], c.valeur))
    return sortie


@LAVAGE
def test_ce_qui_se_passe_dans_le_coffret_le_montre_ouvert(modele, guide, details, images, titre):
    """De la nourrice à la purge, chaque organe est dessiné dans le coffret ouvert,
    sa plaque de montage visible autour de lui, et la vignette situe le coffret sur
    le mur du pignon technique."""
    (coffret,) = pieces(modele, ("Coffret de la nourrice ",))
    b = coffret.forme.BoundBox
    plaque = [b.XMin + nettoyage.COFFRET_PAROI, b.XMax - nettoyage.COFFRET_PAROI,
              b.ZMin + nettoyage.COFFRET_PAROI, b.ZMax - nettoyage.COFFRET_PAROI]
    face = b.YMin + nettoyage.COFFRET_PAROI + nettoyage.COFFRET_PLAQUE
    concernees = 0
    for i, (s, d, im) in enumerate(zip(guide.sous_etapes, details, images)):
        dedans = [p for p in pieces(modele, s.vue.montrees) if p.designation in ORGANES
                  or p.nom == "Arrivée de la nourrice 1"]
        if not dedans or s.titre == "Couper le tube de l’arrivée":
            continue
        concernees += 1
        assert "Coffret de la nourrice " in s.vue.contexte, titre(i)
        assert "Coffret de la nourrice " in s.vue.cadre, titre(i)
        assert s.vue.direction == (0.0, 1.0, 0.0), (titre(i), "par la porte")
        ouvert = d.retouches["Coffret de la nourrice"](coffret).BoundBox
        assert ouvert.YMax < b.YMax - nettoyage.COFFRET_PORTE, (titre(i), "la porte cache les organes")
        # La plaque, derrière tout organe : sa face est une face du coffret dessiné.
        faces = [f.BoundBox for f in d.retouches["Coffret de la nourrice"](coffret).Faces]
        assert any(abs(f.YMin - face) < 0.01 and f.YLength < 0.01
                   and [f.XMin, f.XMax, f.ZMin, f.ZMax] == pytest.approx(plaque, abs=0.01) for f in faces), titre(i)
        assert im.svg.count('class="vignette"') == 1 and "Coffret de la nourrice " in d.vignette_montre, titre(i)
    assert concernees >= 14
    assert "Lame de bardage gauche " in guide.situe


@LAVAGE
def test_chaque_organe_est_cote_depuis_un_bord_de_la_plaque(modele, guide, details):
    """Le réducteur, le manomètre, la purge, les vannes et les raccords, dans les deux
    directions ; les deux lignes de cote partent des bords de la plaque."""
    (coffret,) = pieces(modele, ("Coffret de la nourrice ",))
    b, e = coffret.forme.BoundBox, nettoyage.COFFRET_PAROI
    par_titre = _par_titre(guide, details)
    for nom in ("Visser le réducteur sur son raccord", "Visser les deux tés réduits", "Visser le té égal",
                "Visser le second départ", "Visser le manomètre", "Visser le robinet de purge",
                "Visser les corps des vannes", "Loger la nourrice dans ses colliers",
                "Visser les raccords des lignes sur les vannes", "Boulonner les colliers de la nourrice"):
        cotes = _cotes(par_titre[nom][1])
        assert any(abs(c.a[0] - (b.XMax - e)) < 0.01 and abs(c.a[0] - c.b[0]) > 1
                   and "bord de la plaque" in c.quoi for c in cotes), nom
        assert any(abs(c.a[2] - (b.ZMin + e)) < 0.01 and abs(c.a[2] - c.b[2]) > 1
                   and "bas de la plaque" in c.quoi for c in cotes), nom


@LAVAGE
def test_le_coffret_ses_trous_et_ses_passages_sont_cotes(modele, guide, details):
    (coffret,) = pieces(modele, ("Coffret de la nourrice ",))
    b = coffret.forme.BoundBox
    par_titre = _par_titre(guide, details)
    coin = abri.Implantation(modele.parametres).P + abri.EXT
    for nom in ("Tracer la place du coffret sur le mur", "Visser le coffret au mur"):
        valeurs = [v for _, _, v in _mesures(par_titre[nom][1])]
        for attendue in (b.ZMin, coin - b.YMin):  # depuis le sol, depuis l’angle
            assert min(abs(v - attendue) for v in valeurs) < 0.01, (nom, attendue)
    # Les passages de tube sont percés dans le modèle : leur diamètre et leur axe.
    perces = [c.Curve for a in coffret.forme.Edges for c in [a] if a.Curve.TypeId == "Part::GeomCircle"
              and abs(2 * a.Curve.Radius - nettoyage.PRESSE_ETOUPE) < 0.01]
    centres = {(round(c.Center.x, 1), round(c.Center.y, 1)) for c in perces}
    du_guide = {(round(x, 1), round(y, 1))
                for nom in ("Percer le dessous pour l’arrivée et les câbles", "Percer le dessus pour les deux lignes")
                for t in par_titre[nom][1].trous if t.diametre == nettoyage.PRESSE_ETOUPE for x, y, _ in t.centres}
    assert centres == du_guide and len(centres) == 2  # la façade est à l’aplomb de l’arrivée


@LAVAGE
def test_chaque_tube_a_sa_longueur_de_coupe(modele, guide, details, donnees):
    """Une cote « longueur à couper » par tube, celle de la pièce du modèle, sur l’image
    et dans sa légende."""
    attendues = Counter(round(p.longueur_mm, 1) for p in modele.groupe(guide.bloc)
                        if p.designation in ("Ligne de lavage", "Arrivée de la nourrice"))
    cotees, au_tableau = Counter(), 0
    for s, d, j in zip(guide.sous_etapes, details, donnees):
        a_couper = [c for c in d.cotes if c.quoi == "longueur à couper"]
        assert not a_couper or s.operation == "couper"
        cotees.update(round(c.valeur, 1) for c in a_couper)
        au_tableau += sum(" : longueur à couper " in l for l in j["cotes"])
    assert sum(cotees.values()) == sum(attendues.values()) == au_tableau
    assert sorted(cotees.elements()) == pytest.approx(sorted(attendues.elements()), abs=0.6)


@LAVAGE
def test_chaque_coude_collier_te_et_buse_a_sa_place(modele, guide, details):
    """Le centre de chacun se retrouve, par les cotes mises bout à bout, depuis un mur,
    le sol ou l’abri, dans les deux directions du mur qui le porte."""
    par_titre = _par_titre(guide, details)
    lots = fixations.lavage(modele)

    def atteints(noms, axe):
        """Les positions que donnent les cotes de ces sous-étapes le long d’un axe."""
        return [bout[axe] for nom in noms for c in _cotes(par_titre[nom][1]) for bout in (c.a, c.b)
                if max(range(3), key=lambda k: abs(c.a[k] - c.b[k])) == axe]

    def verifier(quoi, centre, axes, noms):
        for axe in axes:
            assert min(abs(v - centre[axe]) for v in atteints(noms, axe)) < 0.6, (quoi, "xyz"[axe], noms)

    for mur, zone in (("arrière", "de l’arrière"), ("façade", "de la façade")):
        dehors, dedans = f"Monter la ligne {zone} dehors", f"Monter la ligne {zone} le long du pignon"
        tracer, long_du_mur = f"Tracer la ligne {zone} sur le pignon", f"Monter la ligne et les tés du mur {zone}"
        ligne = fixations.nourrice(modele).vannes()[mur]
        chemin = nettoyage.Ligne.depuis(abri.Implantation(modele.parametres), mur, ligne).chemin
        for coin in chemin[1:3]:
            verifier("coude", coin, (1, 2), (dehors,))
        for coin in chemin[3:-1]:
            verifier("coude", coin, (1, 2), (tracer, dedans))
        for te in pieces(modele, (f"Té de la buse zone {mur} ",)):
            verifier("té", (te.forme.BoundBox.Center.x, 0, chemin[-1][2]), (0, 2), (long_du_mur,))
        for e in lots[f"colliers {mur}"]:
            if e.reference == "COLLIER-PE-25":
                verifier("collier", e.point, (0,) if e.sens[1] else (1,), (f"Visser les colliers de la ligne {zone}",))
        buses = pieces(modele, (f"Buse 8 VAN zone {mur} ",))
        verifier("buse", (0, 0, buses[0].forme.BoundBox.ZMin), (2,), ("Visser les buses",))
    for e in lots["colliers des montées"]:
        if e.reference == "COLLIER-PE-25":
            verifier("collier", e.point, (1, 2), ("Visser le collier de la montée",))
    x = pieces(modele, ("Buse 8 VAN zone arrière 1",))[0].forme.BoundBox.Center.x
    verifier("buse", (x, 0, 0), (0,), ("Régler le demi-cercle des buses",))
