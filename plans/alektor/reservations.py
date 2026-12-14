"""Les Réservations : la place de tout ce qui sera automatisé plus tard, sans
mécanisme choisi (→ banc d’essai). Chacune est un volume nommé et coloré,
gardé libre : aucune pièce de la structure n’y entre.

Repère : celui de l’Abri (voir abri.py) ; le Pignon technique est le mur
gauche (x = 0), sa console est décrite dans pignon.py.

Le Tapis, ses racleurs et son moteur, les Bacs de rétention sous lui, sur
la console les bacs à fientes, le filtre et le départ d’épandage, et dans
l’Abri les buses de lavage ne sont plus réservés : ils sont dessinés
(nettoyage.py, en trois groupes : nettoyage.GROUPES).

La console porte aussi le coffret technique, d’où montent les gaines (eau,
230 V, signaux) : elles entrent dans l’Abri par le Pignon technique, au-dessus
des nids, et filent le long du mur arrière. L’éclairage d’hiver est
au-dessus de la hauteur de circulation, hors du Couloir. La
gouttière des œufs longe le devant de chaque rangée de nids, descend au bout
des nids et sort par le Pignon technique vers le point de comptage.

Les trois portes sont dessinées (portes.py). Deux antennes RFID encadrent chacune,
une de chaque côté du passage, au ras du sol, du côté où elle se ferme : l’ordre de
lecture dira plus tard le sens. Une autre est sous chaque nid.
Le câble chauffant suit les deux lignes de pipettes du Préau.
"""

from __future__ import annotations

import FreeCAD
import Part

from alektor import abri, pignon, preau
from alektor.abri import EXT
from alektor.piece import Collecte, Piece
from parametres import Parametres

V = FreeCAD.Vector

GROUPE = "Réservations"
MATERIAU = "Réservation : volume gardé libre, mécanisme non choisi"

# Couleur (RVB linéaire) de chaque Réservation dans la vue 3D : vives, pour
# trancher sur la structure, et toutes différentes.
COULEURS = {
    "Coffret technique": (0.95, 0.10, 0.60),
    "Gaine eau": (0.15, 0.35, 1.00),
    "Gaine 230 V": (1.00, 0.85, 0.00),
    "Gaine signaux": (0.70, 0.70, 0.70),
    "Lecteur RFID": (1.00, 0.30, 0.30),
    "Gouttière des œufs": (0.95, 0.85, 0.55),
    "Point de comptage des œufs": (0.80, 0.55, 0.95),
    "Câble chauffant des pipettes": (1.00, 0.50, 0.40),
    "Éclairage d’hiver": (1.00, 1.00, 0.40),
}

# La console.
COFFRET = (250, 600, 800)  # profondeur, largeur, hauteur

# Dans l’Abri.
LAMPE = (300, 60, 60)
LAMPES = 2
LAMPES_Z = 2150
RFID_NID = 20  # épaisseur de l’antenne sous un nid
GOUTTIERE = abri.GOUTTIERE
COMPTAGE = (200, 100)  # saillie hors du bardage, débord autour de la sortie

# Les antennes des portes.
RFID = (100, 300)  # largeur, hauteur
RFID_EPAISSEUR = 60
RFID_JEU_PORTE = 5  # entre une antenne et la porte Thyra, ou le bord de son passage

# Les pipettes du Préau.
PIPETTES = (40, 1000)  # section, longueur
PIPETTES_Z = 450
PIPETTES_RECUL = (200, 1300)  # depuis les lisses d’un côté, depuis l’avant


def _boite(x0, x1, y0, y1, z0, z1) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _segment(a, b, cote) -> Part.Shape:
    """Une gaine droite d’axe a → b (points alignés sur un axe), de section
    carrée `cote`, prolongée de cote/2 aux bouts pour joindre la suivante."""
    d = cote / 2
    return _boite(min(a[0], b[0]) - d, max(a[0], b[0]) + d,
                  min(a[1], b[1]) - d, max(a[1], b[1]) + d,
                  min(a[2], b[2]) - d, max(a[2], b[2]) + d)


def _ajouter(pieces: Collecte, designation, section, longueur, forme, lieu=""):
    pieces.ajouter(GROUPE, designation, MATERIAU, section, max(1, longueur),
                   forme, lieu)


def _cotes(forme: Part.Shape) -> str:
    b = forme.BoundBox
    return f"{round(b.XLength)}×{round(b.YLength)}×{round(b.ZLength)}"


def _volume(pieces: Collecte, designation, forme, lieu=""):
    b = forme.BoundBox
    _ajouter(pieces, designation, _cotes(forme), max(b.XLength, b.YLength, b.ZLength),
             forme, lieu)


# --- Pignon technique -----------------------------------------------


def _console(imp: abri.Implantation, c: pignon.Console, pieces: Collecte) -> None:
    px, py, pz = COFFRET
    yc = (c.y0 + c.y1) / 2
    coffret = _boite(c.x0, c.x0 + px, yc - py / 2, yc + py / 2, c.dessus, c.dessus + pz)
    _volume(pieces, "Coffret technique", coffret)

    # Les gaines, du dessus du coffret au mur arrière, chacune à son niveau.
    xg = c.x0 + px / 2
    pas = abri.GAINES_PAS[0]
    for k, (nom, y, z) in enumerate(imp.gaines()):
        x_int = imp.xi0 + 45 + k * pas
        y_int = imp.yi1 - 45 - k * pas
        chemin = [(xg, y, c.dessus + pz), (xg, y, z), (x_int, y, z),
                  (x_int, y_int, z), (imp.xi1 - 45, y_int, z)]
        for a, b in zip(chemin, chemin[1:]):
            forme = _segment(a, b, abri.GAINE)
            longueur = max(abs(a[i] - b[i]) for i in range(3))
            _ajouter(pieces, f"Gaine {nom}", f"{abri.GAINE}×{abri.GAINE}", longueur,
                     forme)


# --- Dans l’Abri ----------------------------------------------------------------


def _abri(imp: abri.Implantation, pieces: Collecte) -> None:
    lx, ly, lz = LAMPE
    pas = (imp.xi1 - imp.xi0) / LAMPES
    z = imp.sol + LAMPES_Z
    for k in range(LAMPES):
        xc = imp.xi0 + (k + 0.5) * pas
        _volume(pieces, "Éclairage d’hiver",
                _boite(xc - lx / 2, xc + lx / 2, imp.yi0, imp.yi0 + ly, z, z + lz))

    # Sous chaque nid, l’antenne de son lecteur RFID.
    largeur, profondeur, _ = abri.NID
    par_rangee = -(-imp.p.nombre_nids // len(abri.NIDS_RANGEES))
    y_nids = imp.yi0 + abri.COULOIR
    for i in range(imp.p.nombre_nids):
        rangee, k = divmod(i, par_rangee)
        z = imp.sol + abri.NIDS_RANGEES[rangee]
        y = y_nids + k * largeur
        _volume(pieces, "Lecteur RFID",
                _boite(imp.xi0, imp.xi0 + profondeur, y, y + largeur, z - RFID_NID, z),
                f"nid {i + 1}")

    # La gouttière des œufs : devant chaque rangée, descente au bout, sortie.
    gx, gz = GOUTTIERE
    x0, x1 = imp.xi0 + profondeur, imp.xi0 + profondeur + gx
    s_y0, s_y1, s_z0, s_z1 = imp.sortie_oeufs()
    hauts = []
    for rangee, dessous in enumerate(abri.NIDS_RANGEES, 1):
        z = imp.sol + dessous
        hauts.append(z + gz)
        _volume(pieces, "Gouttière des œufs",
                _boite(x0, x1, y_nids, s_y1, z, z + gz), f"rangée {rangee}")
    _volume(pieces, "Gouttière des œufs",
            _boite(x0, x1, s_y0, s_y1, s_z0, max(hauts)), "descente")
    _volume(pieces, "Gouttière des œufs",
            _boite(-EXT, x0, s_y0, s_y1, s_z0, s_z1), "sortie")
    saillie, debord = COMPTAGE
    _volume(pieces, "Point de comptage des œufs",
            _boite(-EXT - saillie, -EXT, s_y0 - debord / 2, s_y1 + debord / 2,
                   s_z0 - debord, s_z1 + debord))


# --- Les portes et le Préau ---------------------------------------------------


def _portes(imp: abri.Implantation, pimp: preau.Implantation, pieces: Collecte):
    (porte,) = [b for b in imp.baies_facade() if b.genre == "porte_poules"]
    # Une antenne de chaque côté du passage, du côté où la porte se ferme : sur
    # le bardage à côté de la Rampe, et dans l’Abri au bout du cadre Thyra.
    largeur, hauteur = RFID
    for lieu, x1, y0 in (
            ("Préau", porte.u0 - 35, -EXT - RFID_EPAISSEUR),
            ("Abri", imp.porte_des_poules().encombrement().XMin - RFID_JEU_PORTE, imp.yi0)):
        _volume(pieces, "Lecteur RFID",
                _boite(x1 - largeur, x1, y0, y0 + RFID_EPAISSEUR, imp.sol, imp.sol + hauteur),
                f"porte des poules, côté {lieu}")

    # Pour une trappe : contre les lisses au bout du cadre Thyra, et contre le
    # grillage au bord du passage, posée sur la jupe anti-renard.
    z = preau.MAILLE
    for parc in preau.PARCS:
        passage = pimp.porte_de_parc(parc).BoundBox
        dedans, dehors = pimp.X0 + preau.RETRAIT, pimp.X0 - RFID_EPAISSEUR
        if parc == "Parc B":
            dedans, dehors = pimp.X1 - preau.RETRAIT - RFID_EPAISSEUR, pimp.X1
        for lieu, x0, bord in (("Préau", dedans, pimp.trappe(parc).encombrement().YMin),
                               (parc, dehors, passage.YMin)):
            y1 = bord - RFID_JEU_PORTE
            _volume(pieces, "Lecteur RFID",
                    _boite(x0, x0 + RFID_EPAISSEUR, y1 - largeur, y1, z, z + hauteur),
                    f"trappe vers le {parc}, côté {lieu}")

    section, longueur = PIPETTES
    recul, depuis_avant = PIPETTES_RECUL
    y0 = pimp.Y0 + depuis_avant
    for lieu, x in (("gauche", pimp.X0 + preau.RETRAIT + recul),
                    ("droite", pimp.X1 - preau.RETRAIT - recul - section)):
        _volume(pieces, "Câble chauffant des pipettes",
                _boite(x, x + section, y0, y0 + longueur, PIPETTES_Z,
                       PIPETTES_Z + section), lieu)


def reservations(p: Parametres) -> list[Piece]:
    imp = abri.Implantation(p)
    pimp = preau.Implantation(p)
    c = pignon.Console.depuis(p)
    pieces = Collecte((GROUPE,))
    _portes(imp, pimp, pieces)
    _console(imp, c, pieces)
    _abri(imp, pieces)
    return pieces.liste()

