"""Les Réservations : la place de tout ce qui sera automatisé plus tard, sans
mécanisme choisi (→ banc d’essai). Chacune est un volume nommé et coloré,
gardé libre : aucune pièce de la structure n’y entre.

Repère : celui de l’Abri (voir abri.py) ; le Pignon technique est le mur
gauche (x = 0), sa console est décrite dans pignon.py.

Le chemin des fientes et de l’eau, de l’Abri vers la console :

- le Tapis, une bande par travée du plénum (entre deux lisses d’appui), court
  sous le caillebotis et sort par le Pignon technique ; au bout, un racleur par
  bande le vide dans le bac à fientes, posé sur la console ; le moteur du Tapis
  entraîne l’arbre commun des bandes, au bout de la dernière ;
- sous chaque bande, un Bac de rétention étanche recueille l’eau du Lavage. Son
  fond descend de 2 % vers le Pignon technique, jusqu’au-dessus du filtre posé
  sur la console ; l’eau filtrée part par le départ d’épandage.

La console porte aussi le coffret technique, d’où montent les gaines (eau,
230 V, signaux) : elles entrent dans l’Abri par le Pignon technique, au-dessus
des nids, et filent le long du mur arrière. Les buses de lavage et l’éclairage
d’hiver sont au-dessus de la hauteur de circulation, hors du Couloir. La
gouttière des œufs longe le devant de chaque rangée de nids, descend au bout
des nids et sort par le Pignon technique vers le point de comptage.

Les portes : la course et le moteur de la porte des poules sont au-dessus
d’elle, sur le bardage côté Préau ; ceux des trappes vers les Parcs contre les
lisses du Préau, à l’intérieur. Un lecteur RFID se tient à côté de chaque porte
et sous chaque nid. Le câble chauffant suit les deux lignes de pipettes du
Préau.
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
    "Porte abri → préau": (0.90, 0.10, 0.10),
    "Trappe préau → Parc A": (0.95, 0.45, 0.05),
    "Trappe préau → Parc B": (0.95, 0.70, 0.05),
    "Tapis": (0.10, 0.55, 0.95),
    "Racleur": (0.05, 0.25, 0.70),
    "Moteur du tapis": (0.55, 0.10, 0.85),
    "Buse de lavage": (0.00, 0.80, 0.80),
    "Bac de rétention": (0.20, 0.80, 0.30),
    "Filtre": (0.05, 0.45, 0.15),
    "Bac à fientes": (0.55, 0.35, 0.10),
    "Coffret technique": (0.95, 0.10, 0.60),
    "Départ d’épandage": (0.45, 0.70, 0.10),
    "Gaine eau": (0.15, 0.35, 1.00),
    "Gaine 230 V": (1.00, 0.85, 0.00),
    "Gaine signaux": (0.70, 0.70, 0.70),
    "Lecteur RFID": (1.00, 0.30, 0.30),
    "Gouttière des œufs": (0.95, 0.85, 0.55),
    "Point de comptage des œufs": (0.80, 0.55, 0.95),
    "Câble chauffant des pipettes": (1.00, 0.50, 0.40),
    "Éclairage d’hiver": (1.00, 1.00, 0.40),
}

# Le plénum et la console.
PENTE_BAC = 0.02  # vers le Pignon technique
BAC_PROFONDEUR = 30  # au point haut
JEU = 10
FILTRE = 300  # le long de x, sous le point bas des Bacs de rétention
RACLEUR = 60
BAC_FIENTES = 400  # le long de x, sous les racleurs
MOTEUR = (260, 250)  # le long de x, de y
DEPART = (200, 150)  # le long de x, hauteur
COFFRET = (250, 600, 800)  # profondeur, largeur, hauteur

# Dans l’Abri.
BUSE = 80
BUSES_PAR_MUR = 4  # façade et arrière : 8 buses, lavées 3 ou 4 à la fois
BUSES_Z = {"arrière": 1850, "façade": 2050}  # dessous, au-dessus du Sol
LAMPE = (300, 60, 60)
LAMPES = 2
LAMPES_Z = 2150
RFID_NID = 20  # épaisseur de l’antenne sous un nid
GOUTTIERE = abri.GOUTTIERE
COMPTAGE = (200, 100)  # saillie hors du bardage, débord autour de la sortie

# Les portes.
COURSE_PORTE = 600  # course et moteur au-dessus de la porte des poules
COURSE_TRAPPE = 150  # au-dessus de la trappe relevée
EPAISSEUR_PORTE = 60
RFID = (100, 300)  # largeur, hauteur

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


# --- Plénum et Pignon technique -----------------------------------------------


def _plenum(imp: abri.Implantation, c: pignon.Console, pieces: Collecte) -> None:
    bandes = imp.bandes()
    x_bas = c.x1 - FILTRE  # bout du Tapis, point bas des Bacs de rétention
    x_haut = imp.L - abri.MUR - JEU
    z_bas = imp.H
    z_haut = z_bas + PENTE_BAC * (x_haut - x_bas)
    bord = z_haut + BAC_PROFONDEUR
    dessus = imp.H + abri.LISSE_APPUI[1]
    for k, (y0, y1) in enumerate(bandes, 1):
        lieu = f"bande {k}"
        # Le Bac de rétention : fond en pente, bord horizontal.
        contour = Part.makePolygon([
            V(x_bas, y0, z_bas), V(x_haut, y0, z_haut), V(x_haut, y0, bord),
            V(x_bas, y0, bord), V(x_bas, y0, z_bas),
        ])
        bac = Part.Face(contour).extrude(V(0, y1 - y0, 0))
        _volume(pieces, "Bac de rétention", bac, lieu)
        _volume(pieces, "Tapis", _boite(x_bas, x_haut, y0, y1, bord, dessus), lieu)
        _volume(pieces, "Racleur",
                _boite(x_bas - RACLEUR, x_bas, y0, y1, bord, dessus), lieu)
    y_a, y_b = bandes[0][0], bandes[-1][1]
    mx, my = MOTEUR
    _volume(pieces, "Moteur du tapis",
            _boite(x_bas - RACLEUR, x_bas - RACLEUR + mx, y_b, y_b + my, bord, dessus))

    # Sur la console.
    _volume(pieces, "Bac à fientes",
            _boite(x_bas - BAC_FIENTES, x_bas, y_a, y_b, c.dessus, bord - JEU))
    _volume(pieces, "Filtre", _boite(x_bas, c.x1, y_a, y_b, c.dessus, z_bas - JEU))
    dx, dz = DEPART
    _volume(pieces, "Départ d’épandage",
            _boite(c.x1 - dx, c.x1, y_b + JEU, c.y1, c.dessus, c.dessus + dz))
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
    pas = (imp.xi1 - imp.xi0) / BUSES_PAR_MUR
    for lieu, (y0, y1) in (("façade", (imp.yi0, imp.yi0 + BUSE)),
                           ("arrière", (imp.yi1 - BUSE, imp.yi1))):
        z = imp.sol + BUSES_Z[lieu]
        for k in range(BUSES_PAR_MUR):
            xc = imp.xi0 + (k + 0.5) * pas
            _volume(pieces, "Buse de lavage",
                    _boite(xc - BUSE / 2, xc + BUSE / 2, y0, y1, z, z + BUSE), lieu)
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
    y0, y1 = -EXT - EPAISSEUR_PORTE, -EXT
    z = porte.z1  # dessus du cadre
    _volume(pieces, "Porte abri → préau",
            _boite(porte.u0, porte.u1, y0, y1, z, z + COURSE_PORTE))
    largeur, hauteur = RFID
    x = porte.u1 + 35
    _volume(pieces, "Lecteur RFID",
            _boite(x, x + largeur, y0, y1, imp.sol, imp.sol + hauteur), "porte des poules")

    for parc in ("Parc A", "Parc B"):
        b = pimp.porte_de_parc(parc).BoundBox
        if parc == "Parc A":
            x0 = pimp.X0 + preau.RETRAIT
        else:
            x0 = pimp.X1 - preau.RETRAIT - EPAISSEUR_PORTE
        ya, yb = b.YMin - preau.CADRE, b.YMax + preau.CADRE
        _volume(pieces, f"Trappe préau → {parc}",
                _boite(x0, x0 + EPAISSEUR_PORTE, ya, yb, b.ZMin,
                       b.ZMin + 2 * b.ZLength + COURSE_TRAPPE))
        _volume(pieces, "Lecteur RFID",
                _boite(x0, x0 + EPAISSEUR_PORTE, yb + JEU, yb + JEU + largeur,
                       b.ZMin, b.ZMin + hauteur), f"trappe {parc}")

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
    _plenum(imp, c, pieces)
    _abri(imp, pieces)
    return pieces.liste()

