"""Les guides détaillés du Tapis et des bacs de rétention (ticket #50), des Bacs
à fientes et du filtre (ticket #51) : une opération par sous-étape, des cotes et
des trous lus sur le modèle, chaque vis dessinée à sa place et comptée, des
images dont aucun texte n’en couvre un autre."""

import math
import re
from collections import Counter

import pytest

from alektor import fixations, guides, nettoyage
from alektor.chiffrage import chiffrer
from alektor.image_guide import HAUTEUR, LARGEUR, image
from alektor.modele import construire
from alektor.notice import OPERATIONS, mm, pieces
from alektor.prix import table_versionnee
from parametres import Parametres

DETAILLES = (guides.TAPIS, guides.BACS)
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
    numeros = guides.reperes(modele, guide)
    return [image(modele, guide, i, numeros) for i in range(1, len(guide.sous_etapes) + 1)]


@pytest.fixture(scope="module")
def donnees(modele, guide):
    return guides.donnees(modele, guide)["sous_etapes"]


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
            assert re.search(r"TX\d\d", outils), s.titre
        if any("INOX-TH" in r for r in references):
            assert re.search(r"clés plates de \d", outils), s.titre


# --- Les cotes ----------------------------------------------------------------------


def test_chaque_geste_qui_fabrique_ou_pose_est_cote(details, guide, titre):
    for i, (s, d) in enumerate(zip(guide.sous_etapes, details)):
        if s.operation != "vérifier" or d.cotes:
            assert _cotes(d), titre(i)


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


def test_le_tableau_repete_chaque_cote_de_l_image(details, images, donnees, titre):
    for i, (d, im, s) in enumerate(zip(details, images, donnees)):
        sur_l_image = Counter(e.texte for e in im.etiquettes if e.genre == "cote")
        assert sur_l_image == Counter(mm(c.valeur) for c in _cotes(d)), titre(i)
        for texte in sur_l_image:
            assert f">{texte}</text>" in im.svg, titre(i)
        au_tableau = Counter(l["valeur"] for l in s["cotes"] if "Ø" not in l["valeur"])
        assert au_tableau == Counter({f"{t}\u00a0mm": n for t, n in sur_l_image.items()}), titre(i)
        for ligne in s["cotes"]:
            assert ligne["objet"] and ligne["quoi"], titre(i)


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
            texte = f"Ø {mm(t.diametre)}"
            if len(t.centres) > 1:
                texte = f"{len(t.centres)} × {texte}"
            assert texte in [e.texte for e in im.etiquettes if e.genre == "trou"], (titre(i), texte)
        assert [(t["diametre_mm"], t["nombre"], len(t["positions"])) for t in s["trous"]] \
            == [(t.diametre, len(t.centres), 2) for t in d.trous]
    assert vus >= {guides.TAPIS: 12, guides.BACS: 7}[guide]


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
    fond = pieces(modele, ("Fond de bac bande 1 ",))[0].forme.BoundBox
    evacuation = pieces(modele, ("Évacuation de bac bande 1 ",))[0].forme.BoundBox.Center
    tasseaux = pieces(modele, ("Tasseau de bac bande 1 ",))
    textes = Counter(e.texte for e in im.etiquettes)
    for valeur in (fond.XLength, fond.YLength, evacuation.x - fond.XMin, evacuation.y - fond.YMin,
                   nettoyage.VIS_PAS, nettoyage.VIS_FOND_RETRAIT,
                   tasseaux[1].forme.BoundBox.YMin - tasseaux[0].forme.BoundBox.YMin):
        assert textes[mm(valeur)] >= 1, mm(valeur)
    assert textes[f"Ø {nettoyage.EVACUATION_PERCAGE}"] == 1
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


# --- Les images --------------------------------------------------------------------------------


def test_aucun_texte_n_en_couvre_un_autre(images, titre):
    for i, im in enumerate(images):
        for k, e in enumerate(im.etiquettes):
            x0, y0, x1, y1 = e.boite
            assert 0 <= x0 and 0 <= y0 and x1 <= LARGEUR and y1 <= HAUTEUR, (titre(i), e)
            for o in im.etiquettes[k + 1:]:
                a0, b0, a1, b1 = o.boite
                assert x1 <= a0 or a1 <= x0 or y1 <= b0 or b1 <= y0, (titre(i), e, o)


def test_les_textes_restent_lisibles_sur_un_telephone(images, titre):
    """L’image tient dans 340 px de large au moins : un texte de 14 y fait
    encore 6,6 px, une cote de 19, 9 px ; on l’ouvre en grand d’un appui."""
    for i, im in enumerate(images):
        for classe, corps in re.findall(r'class="(\w+)" [^>]*font-size="(\d+)"', im.svg):
            assert int(corps) >= {"cote": 19, "trou": 19, "article": 16}.get(classe, 14), (titre(i), classe)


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
