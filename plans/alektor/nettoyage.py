"""Le Nettoyage : sous-ensemble autonome du modèle (spec `choix-nettoyage`).

Il pourra sortir dans son propre dépôt-produit, comme la porte Thyra : tout ce
qu’il dessine vit ici, en trois blocs (ticket #37), chacun un groupe de la vue
3D avec sa case, son étape de montage et sa section dans la liste chiffrée :
« Tapis et bacs de rétention » (le plénum), « Bacs à fientes et filtre » (la
console) et « Lavage » (la nourrice, les lignes, les buses). Ce qu’il demande
au reste du poulailler :

- **place** : dans le plénum, une travée par bande entre deux lisses d’appui,
  du dessus du châssis au dessous des lambourdes (195 mm), et le passage de
  chaque bande dans le Pignon technique (abri.py) ; dehors, au-dessus de la
  console (pignon.py), au-dessus de la PHE ;
- **alimentation** : 24 V continu pour le motoréducteur (moins d’une minute de
  marche par jour) ; le coffret la fournit (`choix-coffret`) ;
- **capteurs** : un capteur de rotation à effet Hall sur un rouleau du fond,
  lu par le boîtier du poulailler (tapis bloqué ou qui patine).

Repère : celui de l’Abri (voir abri.py), le Pignon technique est le mur gauche
(x = 0). Par bande, du bas vers le haut :

- des **tasseaux** posés sur le châssis le long de la bande, taillés à 2 %, qui
  portent sur toute sa surface un **fond** en contreplaqué extérieur : il
  descend vers le Pignon technique et sort de l’Abri, en porte-à-faux, jusqu’au
  bout du tapis au-dessus de la console ;
- une **membrane** EPDM 1,14 mm sur le fond, relevée sur des **rives** en
  tasseau tout autour : c’est le Bac de rétention, une **sécurité** (gouttes
  des bords et du brin du retour de la bande, fuite) ; il se vide à son point
  bas, contre la rive de bout, par l’**évacuation**, une bonde PVC à
  collerette sans seuil, toujours ouverte, qui déverse sur la grille
  filtrante : aucune eau n’y reste (ticket #40 ; le trop-plein d’avant
  laissait croupir l’eau sous son seuil) ;
- la **bande**, une boucle sans fin en polypropylène 1 mm, tendue entre le
  **rouleau du fond** (dans l’Abri, deux **tendeurs à vis**) et le **rouleau
  extérieur**, commun aux bandes et entraîné par le **motoréducteur** 24 V posé
  au bout ; les rouleaux tournent dans des **paliers** posés sur les rives ;
- au bout, dehors, le **racleur** (lame plaquée par deux ressorts contre la
  bande sur le rouleau extérieur) fait tomber ce que porte la bande sur la
  grille filtrante de la console (ADR 0004) : les fientes chaque jour, l’eau
  et ce que les buses décollent pendant le lavage, car la bande avance pendant
  le lavage et l’eau reste sur son dessus (ticket #36).

Sur la console (ticket #28), tout au-dessus de la PHE :

- par bande, une **grille filtrante** en inox perforé, sous le racleur et sous
  l’évacuation, pentue à ≈ 32° (de 30 à 35° pour que des fientes collantes y
  glissent aussi à sec, à confirmer au banc d’essai) : l’eau la traverse, les
  solides glissent jusqu’à son bout bas et tombent dans les bacs ; sous elle,
  le **collecteur d’eau filtrée**, commun aux bandes, posé sur les bras, où
  pend une **chaussette filtrante** sous la chute du racleur ;
- par bande, deux **bacs à fientes** norme Europe 600 × 400 × 120 au-delà du
  collecteur, sous le bout bas de la grille, couverts d’un **capot** fixe en
  tôle fendu sous ce bout bas ; chaque bac glisse sur deux **glissières** en
  cornière d’aluminium posées sur les traverses du berceau (ticket #37) et se
  sort comme un tiroir vers le bout des bras, sans démonter le capot, ouvert
  de ce côté ; le plateau du coffret technique est rehaussé pour qu’il passe
  dessous (pignon.py) ;
- sous le collecteur, la **vanne 3 voies motorisée** envoie l’eau dans le
  **drain d’épandage** du Parc au repos (un par Parc, longueur en paramètre,
  dessiné jusqu’à la console seulement).

La nourrice n’est ni sur la console (ticket #35) ni sur le Préau (ticket
#47) : elle est dans un **coffret** étanche étroit et debout, fixé sur le mur
du Pignon technique dans son angle arrière, sa porte tournée vers l’arrière :
on l’ouvre debout derrière l’Abri, hors de l’enclos, sans console devant soi.
Il ne dépasse pas de la face gauche du Préau. De bas en haut, dans le sens de
l’eau : l’**arrivée** depuis le coffret technique par le fond, le **réducteur
de pression**, le **manomètre**, le **robinet de purge** au point bas de la
nourrice, puis une **vanne à bille motorisée** 24 V par zone (façade, arrière)
sur sa barre ; manomètre, purge et vannes entre 0,9 et 1,6 m du sol tant que
la PHE le permet. `hydraulique` calcule le réglage du réducteur depuis cette
place.

Le Lavage (ticket #29) : de chaque vanne part une **ligne de lavage** en
polyéthylène 25 mm, une par zone. Elle sort par le dessus du coffret, monte
droit contre le Pignon technique, file vers la façade jusqu’à son passage,
près de l’angle arrière (abri.py, au-dessus des gaines et de la hauteur de
circulation), entre par lui, puis longe son mur, façade ou arrière, où un
**té** porte chacune de ses 4 buses ; un **bouchon** la ferme. Chaque **buse
Rain Bird 8 VAN**, réglée en demi-cercle, est vissée sur un **adaptateur
PA-8S**, lui-même vissé sous le té : elle arrose vers le bas, devant le mur.
Les buses de la façade sont au-dessus du Couloir, celles de l’arrière sous le
point bas du toit, toutes au-dessus de la hauteur de circulation.

Les hauteurs commandent : l’eau sort de l’évacuation à 8 mm sous le châssis,
soit 29 cm au-dessus de la PHE, et la grille passe dessous. Pentue à 32° de
l’évacuation jusqu’au-delà du racleur et du collecteur, elle descend de 12 cm :
son bout bas est à 16 cm au-dessus de la PHE. Les bacs pendent donc bas,
entre les bras, sur des **traverses de berceau** 30 mm au-dessus de la PHE, et
ne font que 120 mm de haut (ticket #36 ; ceux de 220 mm du ticket #28
dépasseraient le bout de la grille). Ils sont tournés 600 mm le long des
bras, pour que deux tiennent sous chaque bande (même dans un Abri de 2,5 m),
et placés entre les bras ; le plateau s’arrête avant eux (pignon.py).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import FreeCAD
import Part

from alektor import abri, pignon, reservations
from alektor.chassis import ACIER
from alektor.piece import Collecte, Piece
from parametres import Parametres

V = FreeCAD.Vector

# Les trois blocs (ticket #37) : une case chacun dans la vue 3D.
GROUPE_TAPIS = "Tapis et bacs de rétention"
GROUPE_BACS = "Bacs à fientes et filtre"
GROUPE_LAVAGE = "Lavage"
GROUPES = (GROUPE_TAPIS, GROUPE_BACS, GROUPE_LAVAGE)

# Matériaux réels (un rendu chacun dans export.MATERIAUX).
BOIS = abri.BOIS
CONTREPLAQUE = "Contreplaqué extérieur CTBX 15 mm"
EPDM = "Membrane EPDM 1,14 mm"
PVC = "PVC gris d’évacuation"
POLYPROPYLENE = "Polypropylène blanc 1 mm, boucle soudée en usine"
POLYMERE = "Polymère sans graissage (palier igus)"
INOX = "Inox A2"
RACLEUR = "Lame polyuréthane sur cornière galvanisée, deux ressorts"
MOTEUR = "Motoréducteur à vis sans fin, carter aluminium"
CAPTEUR = "Boîtier plastique étanche, aimant"
BAC_PP = "Polypropylène gris, bac norme Europe"
TOLE = "Tôle d’acier galvanisé 1,5 mm"
INOX_PERFORE = "Inox perforé 1,5 mm, trous Ø1 mm"
NYLON = "Nylon filtrant 200 µm"
PEHD = "PEHD noir soudé"
COFFRET_MATIERE = "Polyester gris clair, coffret étanche IP66"
LAITON = "Laiton"
PE = "Polyéthylène noir PE 25"
MANOMETRE = "Manomètre : boîtier inox, cadran Ø63"
VANNE = "Vanne motorisée : corps laiton, servomoteur 24 V"
DRAIN = "Drain agricole PVC annelé perforé"
BUSE_MATIERE = "Buse Rain Bird : plastique, vis de réglage inox"
ADAPTATEUR = "Plastique noir, adaptateur Rain Bird"
RACCORD_PE = "Polypropylène noir, raccord à compression"
GLISSIERE_MATIERE = "Aluminium, cornière de glissière"

# Le Bac de rétention.
PENTE = 0.02  # vers le Pignon technique
SORTIE = 300  # du bord intérieur de la console au bout du fond (sous lui, le filtre)
JEU = 10  # entre le fond et le mur opposé au Pignon technique
TASSEAU = 45  # largeur d’un tasseau taillé dans un 45×95
TASSEAU_BAS = 10  # hauteur du tasseau au point bas
TASSEAU_PAS = 300  # entraxe au plus, sous le fond
FOND = 15
MEMBRANE = 1.14
RIVE = (27, 40)  # largeur, hauteur
# L’évacuation (ticket #40) : une bonde à collerette sous la membrane, au point
# bas, son entrée au ras du point le plus bas de la membrane : sans seuil.
EVACUATION = 40  # diamètre
EVACUATION_DESSOUS = 8  # sous le dessus du châssis (le filtre est 10 mm plus bas)
EVACUATION_JEU = 0.5  # du pied du relevé de la rive de bout au bord du trou

# Le tapis.
ROULEAU = 60.3  # diamètre (tube galvanisé Ø60,3×2,9)
ROULEAU_SECTION = "Tube Ø60,3×2,9, axes Ø20"
BANDE = 1
BANDE_RETRAIT = 20  # de chaque bout du rouleau au bord de la bande
JEU_HAUT = 4  # sous les lambourdes
JEU_ROULEAU = 7  # entre un rouleau et la rive de bout
PALIER = 50  # le long de x
PALIER_DESSUS = 25  # au-dessus de l’axe
TENDEUR_TIGE = 12  # diamètre
TENDEUR_DESSUS = 15  # de la patte de tension, au-dessus de l’axe

# Le racleur : lame, cornière, ressorts, devant le rouleau extérieur.
LAME = (8, 45)  # épaisseur, hauteur (le bas sous l’axe)
CORNIERE = (40, 4)
RESSORT = (11, 16)  # longueur, diamètre

# Le motoréducteur, au bout du rouleau extérieur, et le capteur.
MOTEUR_CORPS = (120, 200, 80)  # le long de x, de y, hauteur
MOTEUR_JEU = 5
CAPTEUR_CORPS = (28, 30)  # le long de x, hauteur

# Sur la console (ticket #28 ; chemin de l’eau du ticket #36). Hauteurs
# au-dessus de la PHE.
BAC_FIENTES = (600, 400, 120)  # le long de x, de y, hauteur (norme Europe)
BAC_RECUL = 75  # du bout du fond au bout des bacs : le collecteur est entre
BAC_PAROI = 4
BAC_JEU = 20  # entre deux bacs
BAC_DESSOUS = 30  # au-dessus de la PHE : le dessus des traverses
JEU_BRAS = 10  # entre un bac (ou la vanne) et un bras de la console
TRAVERSE = 30  # tube carré, sous les bacs, d’un bras à l’autre
TRAVERSE_SECTION = "Tube carré 30×30×2"
TRAVERSE_RETRAIT = 10  # du bout d’un bac à sa traverse
# Les glissières (ticket #37) : sous chaque grand côté d’un bac, une cornière
# posée sur les traverses ; le bac glisse sur l’aile à plat, l’aile montante le
# guide de l’extérieur. Il se sort vers le bout des bras.
GLISSIERE = (30, 30, 3)  # aile à plat (sous le bac), aile montante, épaisseur
GLISSIERE_SECTION = "Cornière aluminium 30×30×3"
CAPOT = 1.5
CAPOT_JEU = (5, 10)  # au-dessus du bord des bacs, autour d’eux
CAPOT_JUPE = 60
FENTE = (-40, 20)  # du bout bas de la grille : la fente où tombent les solides
# La grille : pentue de 30 à 35° (ticket #36 ; à confirmer au banc d’essai).
PENTE_GRILLE = 32.0  # degrés
GRILLE_EPAISSEUR = 1.5
GRILLE_HAUT = 25  # de l’axe de l’évacuation au bout haut, vers l’Abri
GRILLE_DEBORD = 30  # du bout des bacs au bout bas, au-dessus d’eux
GRILLE_JEU = 3  # sous l’évacuation
CHUTE_JEU = 3  # de la cornière du racleur à la chute de ce que porte la bande
CHAUSSETTE = (80, 100)  # diamètre, longueur
CHAUSSETTE_DEPUIS = 25  # de x_bas à son axe, vers l’extérieur : sous la chute
COLLECTEUR_RECUL = 5  # du bout des bacs (vers l’Abri) à la paroi du collecteur
COLLECTEUR_HAUT = 5  # au-delà du bout haut de la grille
COLLECTEUR_PAROI = 3
COLLECTEUR_JEU = 3  # sous la grille
VANNE_3V = (60, 120, 8)  # diamètre et longueur du corps, tubulure jusqu’au collecteur
VANNE_3V_MOTEUR = (80, 70)  # le long de x, de y
VANNE_3V_ENTREE = 20  # rayon de la tubulure, et de la bonde du collecteur
DRAIN_DIAMETRE = 80
DRAIN_DESSIN = 300  # ce que les plans dessinent du drain, sous la vanne
DRAIN_ECART = 45  # de l’axe de la vanne à l’axe de chaque drain

# La nourrice (ticket #47) : dans un coffret étanche étroit et debout, sur le
# mur du Pignon technique, dans son angle arrière ; sa porte s’ouvre vers
# l’arrière de l’Abri. Étroit : il ne dépasse pas de la face gauche du Préau,
# qui ne déborde l’Abri que de 25 cm au moins (parametres.PREAU_DEBORD_MIN).
COFFRET_NOURRICE = (180, 200, 500)  # largeur (x), profondeur (y, du fond à la porte), hauteur
COFFRET_PAROI = 3
COFFRET_PLAQUE = 15  # plaque de montage contre le fond
COFFRET_MUR = 5  # du bardage du Pignon technique au coffret (fixé par une équerre)
COFFRET_JEU = 10  # du bord arrière du dernier Bac de rétention au fond du coffret
COFFRET_DESSOUS = 320  # au-dessus de la PHE : 2 cm au-dessus du plancher et du grillage
COFFRET_TROU = 4  # jeu d’un presse-étoupe autour de son tube
NOURRICE_AXE = 45  # de la face de la plaque à l’axe de la nourrice
NOURRICE_TUBE = 33  # diamètre du corps en laiton 1"
# Les organes, de bas en haut dans le sens de l’eau, au-dessus du dessous du
# coffret : l’arrivée entre par le fond, le réducteur (sa vis de réglage vers
# la porte), le manomètre (son cadran vers la porte), la purge au point bas de
# la nourrice, puis la barre qui porte les deux vannes.
REDUCTEUR_Z = (25, 115)  # corps
MANOMETRE_Z = 150
PURGE_Z = 200
NOURRICE_BARRE = 280  # axe de la barre : l’axe de la nourrice
NOURRICE_BARRE_LONGUEUR = 140
# De l’arrivée, sous le coffret : elle quitte le coffret technique au-dessus de
# son plateau, rehaussé au ticket #37 (dessus à PHE + 230, voir pignon.py).
ARRIVEE_SOUS = 40
# Les vannes de zone sur la barre : x depuis l’axe. La façade, plus près du
# Pignon technique, entre plus bas : les lignes ne se croisent pas.
VANNES_X = {"arrière": -45, "façade": 45}
VANNE_SORTIE = 200  # haut de la sortie de la vanne, au-dessus de l’axe

# Le Lavage (ticket #29). Rain Bird : la fiche de la série PA (D42454) donne
# 10,4 cm de haut et un taraudage ½″ ; la buse VAN (filetage 5/8″ UNC) fait
# environ 23 mm de diamètre ; les raccords sont ceux du commerce.
BUSE_8VAN = (23, 25)  # diamètre, hauteur sous l’adaptateur
PA_8S = (28, 104)  # diamètre, hauteur
TE_BUSE = (40, 90, 32, 50)  # corps : Ø, longueur ; dérivation ½″ mâle : Ø, sous l’axe
BUSES_PAR_MUR = 4  # la zone façade, puis la zone arrière
BUSES_DESSOUS = {"façade": 2050, "arrière": 1805}  # dessous des buses, au-dessus du Sol
LIGNE = abri.LIGNE_LAVAGE  # diamètre du tube
LIGNE_RECUL = 40  # de la face intérieure du mur longé à l’axe de la ligne
LIGNE_PIGNON = {"arrière": 40, "façade": 90}  # de la face du Pignon technique à la montée

# Le réglage du réducteur (spec : exigence d’installation).
PRESSION_BUSES = 2.1  # bar, optimum Rain Bird 8 VAN
DEBIT_ZONE = 18.0  # L/min : 4 buses à ≈ 4,5 L/min
PE_INTERIEUR = 20.4  # mm, PE 25 PN16
K_COUDE = 0.9  # perte d’un coude, en hauteurs dynamiques
VISCOSITE = 1.0e-6  # m²/s, eau à 20 °C
BAR_PAR_METRE = 0.0981  # colonne d’eau
RACCORD = (40, 45)  # sur la sortie de la vanne : Ø, hauteur
COUDE = (40, 30)  # Ø, longueur de chaque bras depuis le coin
BOUCHON = (40, 40)  # Ø, longueur
BOUCHON_DEPASSE = 100  # de l’axe de la dernière buse au bouchon


@dataclass(frozen=True)
class Plenum:
    """Les cotes du Nettoyage dans le plénum (mm)."""

    bandes: tuple[tuple[float, float], ...]
    x_bas: float  # bout extérieur du fond, au-dessus de la console
    x_haut: float  # bout intérieur du fond
    z_chassis: float  # dessus du châssis
    z_lambourdes: float  # dessous des lambourdes
    axe: float  # z de l’axe des rouleaux

    @staticmethod
    def depuis(p: Parametres) -> Plenum:
        imp = abri.Implantation(p)
        c = pignon.Console.depuis(p)
        z_lambourdes = imp.H + abri.LISSE_APPUI[1]
        return Plenum(
            bandes=tuple(imp.bandes()),
            x_bas=c.x1 - SORTIE,
            x_haut=imp.L - abri.MUR - JEU,
            z_chassis=imp.H,
            z_lambourdes=z_lambourdes,
            axe=z_lambourdes - JEU_HAUT - BANDE - ROULEAU / 2,
        )

    def dessous_fond(self, x: float) -> float:
        return self.z_chassis + TASSEAU_BAS + PENTE * (x - self.x_bas)

    def dessus_membrane(self, x: float) -> float:
        return self.dessous_fond(x) + FOND + MEMBRANE

    def dessus_rive(self, x: float) -> float:
        return self.dessus_membrane(x) + RIVE[1]

    @property
    def x_exterieur(self) -> float:
        """Axe du rouleau extérieur, au-dessus du bout du fond."""
        return self.x_bas + ROULEAU / 2

    @property
    def x_point_bas(self) -> float:
        """Le point bas du bac : au pied du relevé de la membrane sur la rive
        de bout, côté console."""
        return self.x_bas + RIVE[0] + MEMBRANE

    @property
    def x_evacuation(self) -> float:
        """Axe de l’évacuation, au point bas, contre la rive de bout."""
        return self.x_point_bas + EVACUATION_JEU + EVACUATION / 2

    @property
    def x_chute(self) -> float:
        """Là où tombe ce que le racleur fait quitter la bande : passé la lame
        et sa cornière (voir _tapis)."""
        return self.x_exterieur - ROULEAU / 2 - BANDE - LAME[0] - CORNIERE[0] - CHUTE_JEU

    @property
    def x_fond(self) -> float:
        """Axe du rouleau du fond, devant la rive de bout."""
        return self.x_haut - RIVE[0] - JEU_ROULEAU - ROULEAU / 2


def _rampe(pl: Plenum, x0, x1, y0, y1, dessous, epaisseur) -> Part.Shape:
    """Une plaque en pente de x0 à x1 : son dessous suit `dessous(x)`."""
    a, b = dessous(x0), dessous(x1)
    contour = Part.makePolygon([V(x0, y0, a), V(x1, y0, b), V(x1, y0, b + epaisseur),
                                V(x0, y0, a + epaisseur), V(x0, y0, a)])
    return Part.Face(contour).extrude(V(0, y1 - y0, 0))


def _tasseau(pl: Plenum, y0: float) -> Part.Shape:
    """Un tasseau posé à plat sur le châssis, taillé à la pente du fond."""
    x0, x1, z = pl.x_bas, pl.x_haut, pl.z_chassis
    contour = Part.makePolygon([V(x0, y0, z), V(x1, y0, z), V(x1, y0, pl.dessous_fond(x1)),
                                V(x0, y0, pl.dessous_fond(x0)), V(x0, y0, z)])
    return Part.Face(contour).extrude(V(0, TASSEAU, 0))


def _cylindre_y(x, y0, y1, z, diametre) -> Part.Shape:
    return Part.makeCylinder(diametre / 2, y1 - y0, V(x, y0, z), V(0, 1, 0))


def _boite(x0, x1, y0, y1, z0, z1) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _positions_tasseaux(y0: float, y1: float) -> list[float]:
    n = max(2, math.ceil((y1 - y0 - TASSEAU) / TASSEAU_PAS) + 1)
    pas = (y1 - y0 - TASSEAU) / (n - 1)
    return [y0 + k * pas for k in range(n)]


def y_evacuation(y0: float, y1: float, y_cible: float) -> float:
    """Le y de l’évacuation de la bande (y0, y1) : au plus près de y_cible (le
    milieu du bac à fientes sous sa grille), entre deux tasseaux."""
    rayon = EVACUATION / 2 + 2
    tasseaux = _positions_tasseaux(y0, y1)
    libres = [(a + TASSEAU + rayon, b - rayon) for a, b in zip(tasseaux, tasseaux[1:])]
    return round(min((min(max(y_cible, a), b) for a, b in libres),
                     key=lambda y: abs(y - y_cible)), 3)


def _bac(pl: Plenum, y0: float, y1: float, y_ev: float, lieu: str,
         pieces: Collecte) -> None:
    longueur = pl.x_haut - pl.x_bas
    for y in _positions_tasseaux(y0, y1):
        pieces.ajouter(GROUPE_TAPIS, "Tasseau de bac", BOIS, "45×95, taillé à 2 %", longueur,
                       _tasseau(pl, y), lieu)
    # L’évacuation, au point bas, entre deux tasseaux, au-dessus d’une grille.
    x_ev = pl.x_evacuation
    z_ev = pl.z_chassis - EVACUATION_DESSOUS
    trou = Part.makeCylinder(EVACUATION / 2, 500, V(x_ev, y_ev, z_ev))

    def dessus_fond(x):
        return pl.dessous_fond(x) + FOND

    fond = _rampe(pl, pl.x_bas, pl.x_haut, y0, y1, pl.dessous_fond, FOND).cut(trou)
    pieces.ajouter(GROUPE_TAPIS, "Fond de bac", CONTREPLAQUE,
                   f"CTBX 15 mm, largeur {round(y1 - y0)}", longueur, fond, lieu)

    # La membrane : sur tout le fond, relevée contre les rives.
    r, h = RIVE
    nappe = _rampe(pl, pl.x_bas, pl.x_haut, y0, y1, dessus_fond, MEMBRANE)
    releves = [
        _rampe(pl, pl.x_bas + r, pl.x_haut - r, y0 + r, y0 + r + MEMBRANE,
               pl.dessus_membrane, h),
        _rampe(pl, pl.x_bas + r, pl.x_haut - r, y1 - r - MEMBRANE, y1 - r,
               pl.dessus_membrane, h),
        _rampe(pl, pl.x_bas + r, pl.x_bas + r + MEMBRANE, y0 + r, y1 - r,
               pl.dessus_membrane, h),
        _rampe(pl, pl.x_haut - r - MEMBRANE, pl.x_haut - r, y0 + r, y1 - r,
               pl.dessus_membrane, h),
    ]
    membrane = nappe.fuse(releves).removeSplitter().cut(trou)
    developpe = 2 * (r + h)
    pieces.ajouter(GROUPE_TAPIS, "Membrane de bac", EPDM,
                   f"EPDM 1,14 mm, largeur {round(y1 - y0 + developpe)}",
                   longueur + developpe, membrane, lieu)

    # Les rives, posées sur la membrane : deux le long, deux en bout.
    for ya, yb in ((y0, y0 + r), (y1 - r, y1)):
        pieces.ajouter(GROUPE_TAPIS, "Rive de bac", BOIS, "27×40", longueur,
                       _rampe(pl, pl.x_bas, pl.x_haut, ya, yb, pl.dessus_membrane, h),
                       lieu)
    for xa, xb in ((pl.x_bas, pl.x_bas + r), (pl.x_haut - r, pl.x_haut)):
        pieces.ajouter(GROUPE_TAPIS, "Rive de bac", BOIS, "27×40", y1 - y0 - 2 * r,
                       _rampe(pl, xa, xb, y0 + r, y1 - r, pl.dessus_membrane, h), lieu)

    # Son entrée au ras du point le plus bas de la membrane : rien ne reste
    # dessous (ticket #40).
    hauteur = pl.dessus_membrane(pl.x_point_bas) - z_ev
    pieces.ajouter(GROUPE_TAPIS, "Évacuation de bac", PVC,
                   "Bonde PVC Ø40 à collerette, sans seuil", hauteur,
                   Part.makeCylinder(EVACUATION / 2, hauteur, V(x_ev, y_ev, z_ev)), lieu)


def _palier(pl: Plenum, x: float, ya: float, yb: float) -> Part.Shape:
    """Un palier sur la rive (ya, yb), centré sur l’axe x : du dessus de la rive
    à PALIER_DESSUS au-dessus de l’axe."""
    x0, x1 = x - PALIER / 2, x + PALIER / 2
    return _boite(x0, x1, ya, yb, pl.dessus_rive(x1), pl.axe + PALIER_DESSUS)


def _tapis(pl: Plenum, y0: float, y1: float, lieu: str, pieces: Collecte) -> None:
    r = RIVE[0]
    xe, xf, z = pl.x_exterieur, pl.x_fond, pl.axe
    # La bande : une boucle autour des deux rouleaux.
    b0, b1 = y0 + r + BANDE_RETRAIT, y1 - r - BANDE_RETRAIT
    rayon = ROULEAU / 2

    def stade(ray):
        corps = _boite(xe, xf, b0, b1, z - ray, z + ray)
        return corps.fuse([_cylindre_y(xe, b0, b1, z, 2 * ray),
                           _cylindre_y(xf, b0, b1, z, 2 * ray)])

    boucle = stade(rayon + BANDE).cut(stade(rayon)).removeSplitter()
    developpe = 2 * (xf - xe) + math.pi * ROULEAU
    pieces.ajouter(GROUPE_TAPIS, "Bande du tapis", POLYPROPYLENE,
                   f"PP 1 mm, largeur {round(b1 - b0)}", developpe, boucle, lieu)

    # Le rouleau du fond, ses paliers et ses tendeurs.
    pieces.ajouter(GROUPE_TAPIS, "Rouleau du fond", ACIER, ROULEAU_SECTION, y1 - y0 - 2 * r,
                   _cylindre_y(xf, y0 + r, y1 - r, z, ROULEAU), lieu)
    for ya, yb in ((y0, y0 + r), (y1 - r, y1)):
        pieces.ajouter(GROUPE_TAPIS, "Palier", POLYMERE, "Palier à rotule, alésage 20 mm",
                       PALIER, _palier(pl, xf, ya, yb), lieu)
        # Tige filetée du palier à la patte de tension, sur la rive de bout.
        x_tige = xf + PALIER / 2
        tige = Part.makeCylinder(TENDEUR_TIGE / 2, pl.x_haut - x_tige,
                                 V(x_tige, (ya + yb) / 2, z), V(1, 0, 0))
        patte = _boite(pl.x_haut - r, pl.x_haut, ya, yb, pl.dessus_rive(pl.x_haut),
                       z + TENDEUR_DESSUS)
        pieces.ajouter(GROUPE_TAPIS, "Tendeur à vis", INOX, "Tige M12 et patte de tension",
                       pl.x_haut - x_tige, tige.fuse(patte).removeSplitter(), lieu)

    # Le racleur, devant la bande sur le rouleau extérieur.
    devant = xe - rayon - BANDE
    epaisseur, hauteur = LAME
    aile, ep = CORNIERE
    longueur, diametre = RESSORT
    lame = _boite(devant - epaisseur, devant, y0 + r, y1 - r, z - hauteur, z)
    x_c = devant - epaisseur
    corniere = _boite(x_c - aile, x_c, y0 + r, y1 - r, z - hauteur, z - hauteur + ep).fuse(
        _boite(x_c - ep, x_c, y0 + r, y1 - r, z - hauteur, z - hauteur + aile))
    ressorts = [Part.makeCylinder(diametre / 2, longueur,
                                  V(x_c - aile - longueur, y, z - hauteur + aile / 2),
                                  V(1, 0, 0))
                for y in (y0 + r + 150, y1 - r - 150)]
    racleur = lame.fuse([corniere, *ressorts]).removeSplitter()
    pieces.ajouter(GROUPE_TAPIS, "Racleur", RACLEUR, f"Lame de {round(y1 - y0 - 2 * r)}",
                   y1 - y0 - 2 * r, racleur, lieu)


def _commun(pl: Plenum, pieces: Collecte) -> None:
    r = RIVE[0]
    y_a, y_b = pl.bandes[0][0], pl.bandes[-1][1]
    xe, z = pl.x_exterieur, pl.axe
    pieces.ajouter(GROUPE_TAPIS, "Rouleau extérieur", ACIER, ROULEAU_SECTION,
                   y_b - y_a - 2 * r, _cylindre_y(xe, y_a + r, y_b - r, z, ROULEAU))
    for ya, yb in ((y_a, y_a + r), (y_b - r, y_b)):
        pieces.ajouter(GROUPE_TAPIS, "Palier", POLYMERE, "Palier à rotule, alésage 20 mm",
                       PALIER, _palier(pl, xe, ya, yb), "extérieur")
    mx, my, mz = MOTEUR_CORPS
    y0 = y_b + MOTEUR_JEU
    pieces.ajouter(GROUPE_TAPIS, "Motoréducteur du tapis", MOTEUR, "24 V, 25 N·m", my,
                   _boite(xe - mx / 2, xe + mx / 2, y0, y0 + my, z - mz / 2, z + mz / 2))
    # Le capteur sur la rive, contre le palier du rouleau du fond de la bande 1.
    cx, cz = CAPTEUR_CORPS
    x1 = pl.x_fond - PALIER / 2 - 2
    pieces.ajouter(GROUPE_TAPIS, "Capteur de rotation", CAPTEUR, "Effet Hall, 24 V", cx,
                   _boite(x1 - cx, x1, y_a, y_a + r, pl.dessus_rive(x1),
                          pl.dessus_rive(x1) + cz))


# --- Sur la console ------------------------------------------------------------

# Les désignations posées à l’étape « Nettoyage sur la console » (etapes.py).
SUR_LA_CONSOLE = frozenset({
    "Traverse de berceau", "Glissière de bac à fientes", "Bac à fientes",
    "Capot des bacs à fientes", "Grille filtrante", "Chaussette filtrante",
    "Collecteur d’eau filtrée",
    "Vanne 3 voies motorisée", "Drain d’épandage",
})
# Les désignations posées à l’étape « Lavage » (etapes.py) : la nourrice dans
# son coffret sur le Pignon technique, puis les lignes et les buses.
NOURRICE = frozenset({
    "Coffret de la nourrice", "Arrivée de la nourrice", "Réducteur de pression",
    "Manomètre", "Nourrice", "Vanne à bille motorisée", "Robinet de purge",
})
LAVAGE = frozenset({
    "Raccord de la vanne", "Ligne de lavage", "Coude de la ligne", "Té de la buse",
    "Adaptateur PA-8S", "Buse 8 VAN", "Bouchon de la ligne",
})
# Les éléments du Lavage (ticket #41) : chacun s’affiche seul sous la case
# « Lavage » de la vue 3D (un nœud du .glb chacun, export.py). Le coffret est
# seul dans le sien, pour que la vue l’ouvre et montre les organes de la nourrice.
ELEMENTS_LAVAGE = {
    "Coffret de la nourrice": frozenset({"Coffret de la nourrice"}),
    "Nourrice": NOURRICE - {"Coffret de la nourrice"},
    "Lignes": LAVAGE - {"Adaptateur PA-8S", "Buse 8 VAN"},
    "Buses": frozenset({"Adaptateur PA-8S", "Buse 8 VAN"}),
}


@dataclass(frozen=True)
class Console:
    """Les cotes du Nettoyage sur la console (mm)."""

    phe: float
    dessus_bras: float
    x_plateau: float  # bord extérieur du plateau (le coffret y est posé)
    bras: tuple[tuple[float, float], ...]  # (y0, y1) de chaque bras
    bacs: tuple[tuple[tuple[float, float], ...], ...]  # par bande, (y0, y1) de ses bacs
    sous_grille: tuple[int, ...]  # par bande, l’indice du bac sous son évacuation
    evacuations: tuple[float, ...]  # par bande, y de l’évacuation
    racleurs: tuple[tuple[float, float], ...]  # par bande, (y0, y1) du racleur
    x_bas: float
    x_evacuation: float
    x_chute: float
    z_chassis: float
    coffret: tuple[float, float, float, float]  # x0, x1, y0, y1
    longueur_drain_mm: float

    @staticmethod
    def depuis(p: Parametres, pl: Plenum) -> Console:
        c = pignon.Console.depuis(p)
        demi = pignon.BRAS[0] / 2
        bras = tuple((y - demi, y + demi) for y in c.files)
        r = RIVE[0]
        bacs = tuple(_places_des_bacs(y0 + r, y1 - r, bras) for y0, y1 in pl.bandes)
        milieu = (c.y0 + c.y1) / 2
        sous_grille = tuple(min(range(len(b)), key=lambda i: abs(sum(b[i]) / 2 - milieu))
                            for b in bacs)
        evacuations = tuple(y_evacuation(y0, y1, sum(b[i]) / 2)
                            for (y0, y1), b, i in zip(pl.bandes, bacs, sous_grille))
        px, py, _ = reservations.COFFRET
        return Console(
            phe=c.z_bras - pignon.MARGE, dessus_bras=c.z_bras + pignon.BRAS[1],
            x_plateau=c.x0, bras=bras,
            bacs=bacs, sous_grille=sous_grille, evacuations=evacuations, x_bas=pl.x_bas,
            racleurs=tuple((y0 + r, y1 - r) for y0, y1 in pl.bandes),
            x_evacuation=pl.x_evacuation, x_chute=pl.x_chute, z_chassis=pl.z_chassis,
            coffret=(c.x0, c.x0 + px, milieu - py / 2, milieu + py / 2),
            longueur_drain_mm=p.longueur_drain * 1000,
        )

    @property
    def x_bacs(self) -> tuple[float, float]:
        """Les bacs commencent au-delà du collecteur, sous le bout bas des grilles."""
        x1 = self.x_bas - BAC_RECUL
        return x1 - BAC_FIENTES[0], x1

    @property
    def z_bacs(self) -> tuple[float, float]:
        """Posés sur l’aile à plat des glissières, sur les traverses."""
        z0 = self.phe + BAC_DESSOUS + GLISSIERE[2]
        return z0, z0 + BAC_FIENTES[2]

    @property
    def x_grille(self) -> tuple[float, float]:
        """Le bout bas, au-dessus des bacs, et le bout haut, passé l’évacuation."""
        return self.x_bacs[1] - GRILLE_DEBORD, self.x_evacuation + GRILLE_HAUT

    def grille(self, k: int) -> tuple[float, float, float, float]:
        """(x0, x1, y0, y1) de la grille de la bande k (à partir de 0) : de la
        largeur du racleur, sous lui et sous l’évacuation ; son bout bas
        au-dessus des deux bacs de la bande."""
        y0, y1 = self.racleurs[k]
        return (*self.x_grille, y0, y1)

    def dessous_grille(self, x: float) -> float:
        """Le dessous des grilles au droit de x : GRILLE_JEU sous l’évacuation au
        bout haut, puis la pente vers l’extérieur."""
        x1 = self.x_grille[1]
        haut = self.z_chassis - EVACUATION_DESSOUS - GRILLE_JEU - GRILLE_EPAISSEUR
        return haut - (x1 - x) * math.tan(math.radians(PENTE_GRILLE))

    @property
    def x_collecteur(self) -> tuple[float, float]:
        """Sous toute la grille hors des bacs : de leur bout au bout haut."""
        return self.x_bacs[1] + COLLECTEUR_RECUL, self.x_grille[1] + COLLECTEUR_HAUT


def _places_des_bacs(r0: float, r1: float,
                     bras: tuple[tuple[float, float], ...]) -> tuple[tuple[float, float], ...]:
    """(y0, y1) des deux bacs d’une bande, sous son racleur (r0, r1), hors des
    bras, au plus près du milieu de la bande."""
    largeur = BAC_FIENTES[1]
    libres, debut = [], r0
    for a, b in sorted(bras):
        a, b = a - JEU_BRAS, b + JEU_BRAS
        if b <= debut or a >= r1:
            continue
        libres.append((debut, min(a, r1)))
        debut = max(debut, b)
    libres.append((debut, r1))
    departs = [(a, b - largeur) for a, b in libres if b - a >= largeur]
    milieu, ideal = (r0 + r1) / 2, (r0 + r1) / 2 - largeur - BAC_JEU / 2
    meilleur = None
    for i, (a1, b1) in enumerate(departs):
        for a2, b2 in departs[i:]:
            s1 = min(max(ideal, a1), b1)
            s2 = min(max(s1 + largeur + BAC_JEU, a2), b2)
            if s2 < s1 + largeur + BAC_JEU - 1e-9:
                continue
            ecart = abs((s1 + s2 + largeur) / 2 - milieu)
            if meilleur is None or ecart < meilleur[0] - 1e-9:
                meilleur = (ecart, s1, s2)
    if meilleur is None:
        raise ValueError(f"deux bacs à fientes ne tiennent pas sous le racleur "
                         f"({r0:.0f} à {r1:.0f}) entre les bras de la console")
    _, s1, s2 = meilleur
    return tuple((round(s, 3), round(s + largeur, 3)) for s in (s1, s2))


def _bac_ouvert(x0, x1, y0, y1, z0, z1, paroi) -> Part.Shape:
    return _boite(x0, x1, y0, y1, z0, z1).cut(
        _boite(x0 + paroi, x1 - paroi, y0 + paroi, y1 - paroi, z0 + paroi, z1 + 1))


def _bacs_a_fientes(co: Console, pieces: Collecte) -> None:
    x0, x1 = co.x_bacs
    z0, z1 = co.z_bacs
    plat, montante, ep = GLISSIERE
    zt = z0 - ep  # dessus des traverses
    long_x, long_y, haut = BAC_FIENTES
    section = f"Norme Europe {long_x}×{long_y}×{haut}"
    # Les traverses : deux par intervalle entre deux bras qui porte un bac.
    portees = sorted({next((a1, b0) for (_, a1), (b0, _) in zip(co.bras, co.bras[1:])
                           if a1 <= y0 and y1 <= b0)
                      for bande in co.bacs for y0, y1 in bande})
    for ya, yb in portees:
        for xt in (x0 + TRAVERSE_RETRAIT, x1 - TRAVERSE_RETRAIT - TRAVERSE):
            pieces.ajouter(GROUPE_BACS, "Traverse de berceau", ACIER, TRAVERSE_SECTION, yb - ya,
                           _boite(xt, xt + TRAVERSE, ya, yb, zt - TRAVERSE, zt))
    jeu_z, jeu = CAPOT_JEU
    for k, bande in enumerate(co.bacs, 1):
        lieu = f"bande {k}"
        for y0, y1 in bande:
            # Les deux glissières du bac, l’aile montante à l’extérieur.
            for y, sens in ((y0, 1), (y1, -1)):
                ga, gb = sorted((y - sens * ep, y - sens * ep + sens * plat))
                ma, mb = sorted((y - sens * ep, y))
                glissiere = _boite(x0, x1, ga, gb, zt, z0).fuse(
                    _boite(x0, x1, ma, mb, zt, zt + montante)).removeSplitter()
                pieces.ajouter(GROUPE_BACS, "Glissière de bac à fientes", GLISSIERE_MATIERE,
                               GLISSIERE_SECTION, long_x, glissiere, lieu)
            pieces.ajouter(GROUPE_BACS, "Bac à fientes", BAC_PP, section, long_x,
                           _bac_ouvert(x0, x1, y0, y1, z0, z1, BAC_PAROI), lieu)
        # Le capot : un dessus fendu sous le bout bas de la grille, une jupe
        # sur les côtés ; ouvert côté Abri, contre le collecteur, et vers le
        # bout des bras, d’où les bacs se sortent sur leurs glissières.
        ya, yb = bande[0][0] - jeu - CAPOT, bande[-1][1] + jeu + CAPOT
        xa, xb = x0 - jeu - CAPOT, x1 + 3
        za, zb = z1 + jeu_z, z1 + jeu_z + CAPOT
        x_grille = co.x_grille[0]
        dessus = _boite(xa, xb, ya, yb, za, zb).cut(
            _boite(x_grille + FENTE[0], x_grille + FENTE[1], ya + jeu + CAPOT,
                   yb - jeu - CAPOT, za - 1, zb + 1))
        jupes = [_boite(xa, xb, ya, ya + CAPOT, zb - CAPOT_JUPE, za),
                 _boite(xa, xb, yb - CAPOT, yb, zb - CAPOT_JUPE, za)]
        capot = dessus.fuse(jupes).removeSplitter()
        pieces.ajouter(GROUPE_BACS, "Capot des bacs à fientes", TOLE,
                       f"Tôle galvanisée pliée, fente de {FENTE[1] - FENTE[0]}",
                       yb - ya, capot, lieu)


def _filtre(co: Console, pieces: Collecte) -> None:
    epaisseur = GRILLE_EPAISSEUR
    for k in range(len(co.bacs)):
        x0, x1, y0, y1 = co.grille(k)
        a, b = co.dessous_grille(x0), co.dessous_grille(x1)
        contour = Part.makePolygon([V(x0, y0, a), V(x1, y0, b), V(x1, y0, b + epaisseur),
                                    V(x0, y0, a + epaisseur), V(x0, y0, a)])
        grille = Part.Face(contour).extrude(V(0, y1 - y0, 0))
        longueur = math.hypot(x1 - x0, b - a)
        lieu = f"bande {k + 1}"
        pieces.ajouter(GROUPE_BACS, "Grille filtrante", INOX_PERFORE,
                       f"Inox perforé, largeur {round(y1 - y0)}", longueur, grille, lieu)
    # Le collecteur, commun aux bandes, posé sur les bras sous toute la partie
    # des grilles qui n’est pas au-dessus des bacs ; une chaussette pend sous
    # chaque grille, sous la chute du racleur, au droit de l’évacuation.
    xc0, xc1 = co.x_collecteur
    paroi = COLLECTEUR_PAROI
    ys = [co.grille(k)[2:] for k in range(len(co.bacs))]
    yc0, yc1 = min(y for y, _ in ys) - 10, max(y for _, y in ys) + 10
    zc0 = co.dessus_bras
    zc1 = co.dessous_grille(xc0) - COLLECTEUR_JEU
    xv, yv = _place_de_la_vanne(co, (xc0, yc0, yc1))
    bonde = Part.makeCylinder(VANNE_3V_ENTREE, paroi + 2, V(xv, yv, zc0 - 1))
    pieces.ajouter(GROUPE_BACS, "Collecteur d’eau filtrée", PEHD,
                   f"Auge PEHD {round(xc1 - xc0)}×{round(zc1 - zc0)}, sortie Ø40", yc1 - yc0,
                   _bac_ouvert(xc0, xc1, yc0, yc1, zc0, zc1, paroi).cut(bonde))
    diametre, longueur = CHAUSSETTE
    xs = co.x_bas - CHAUSSETTE_DEPUIS
    for k in range(len(co.bacs)):
        y = co.evacuations[k]
        z1 = co.dessous_grille(xs - diametre / 2)
        pieces.ajouter(GROUPE_BACS, "Chaussette filtrante", NYLON, f"Ø{diametre}, 200 µm", longueur,
                       Part.makeCylinder(diametre / 2, longueur, V(xs, y, z1 - longueur)),
                       f"bande {k + 1}")
    _vanne_3_voies(co, (xv, yv, zc0), pieces)


def _place_de_la_vanne(co: Console, collecteur) -> tuple[float, float]:
    """(x, y) de la vanne 3 voies sous le collecteur (xc0, yc0, yc1) : au plus
    près de son milieu, entre deux bras."""
    xc0, yc0, yc1 = collecteur
    diametre, longueur, _ = VANNE_3V
    demi = longueur / 2 + JEU_BRAS
    milieu = (yc0 + yc1) / 2
    candidats = [milieu] + [y for a, b in co.bras for y in (a - demi, b + demi)]
    y = min((y for y in candidats
             if yc0 + demi <= y <= yc1 - demi
             and all(y + demi <= a or y - demi >= b for a, b in co.bras)),
            key=lambda y: abs(y - milieu))
    return xc0 + diametre / 2 + 3, y


def _vanne_3_voies(co: Console, place, pieces: Collecte) -> None:
    x, y, zc0 = place
    diametre, longueur, tubulure = VANNE_3V
    z1 = zc0 - tubulure
    z0 = z1 - diametre
    zc = (z0 + z1) / 2
    corps = Part.makeCylinder(diametre / 2, longueur, V(x, y - longueur / 2, zc), V(0, 1, 0))
    entree = Part.makeCylinder(VANNE_3V_ENTREE, tubulure + 0.5, V(x, y, z1 - 0.5))
    mx, my = VANNE_3V_MOTEUR
    moteur = _boite(x + diametre / 2, x + diametre / 2 + mx, y - my / 2, y + my / 2, z0, z1)
    pieces.ajouter(GROUPE_BACS, "Vanne 3 voies motorisée", VANNE, "DN32, 24 V, 3 voies en L",
                   longueur, corps.fuse([entree, moteur]).removeSplitter())
    for parc, dy in (("Parc A", -DRAIN_ECART), ("Parc B", DRAIN_ECART)):
        pieces.ajouter(GROUPE_BACS, "Drain d’épandage", DRAIN, f"Drain annelé perforé Ø{DRAIN_DIAMETRE}",
                       co.longueur_drain_mm,
                       Part.makeCylinder(DRAIN_DIAMETRE / 2, DRAIN_DESSIN,
                                         V(x, y + dy, z0 - DRAIN_DESSIN)), parc)


@dataclass(frozen=True)
class Nourrice:
    """Les cotes de la nourrice et de son coffret (mm), dans l’angle arrière du
    Pignon technique : le coffret debout contre son bardage, son fond vers la
    façade, sa porte vers l’arrière de l’Abri (y croissants)."""

    coffret: tuple[float, float, float, float, float, float]  # x0, x1, y0, y1, z0, z1
    x: float  # axe vertical de la nourrice
    y: float
    z: float  # axe de la barre des vannes : l’axe de la nourrice
    technique: tuple[float, float, float]  # x, y0, z : où l’arrivée quitte le coffret technique

    @staticmethod
    def depuis(p: Parametres, co: Console) -> Nourrice:
        larg, prof, haut = COFFRET_NOURRICE
        x1 = -abri.EXT - COFFRET_MUR
        # Au-delà du dernier Bac de rétention (sa rive arrière), au-dessus du
        # plancher : rien du Tapis ne passe là.
        y0 = co.racleurs[-1][1] + RIVE[0] + COFFRET_JEU
        z0 = co.phe + COFFRET_DESSOUS
        cx0, cx1, _, cy1 = co.coffret
        return Nourrice(
            coffret=(x1 - larg, x1, y0, y0 + prof, z0, z0 + haut),
            x=x1 - larg / 2,
            y=y0 + COFFRET_PAROI + COFFRET_PLAQUE + NOURRICE_AXE,
            z=z0 + NOURRICE_BARRE,
            technique=((cx0 + cx1) / 2, cy1, z0 - ARRIVEE_SOUS),
        )

    @property
    def dessous(self) -> float:
        return self.coffret[4]

    def vannes(self) -> dict[str, tuple[float, float, float]]:
        """Par mur (façade, arrière), le haut de la sortie de la vanne de sa zone."""
        return {mur: (self.x + dx, self.y, self.z + VANNE_SORTIE)
                for mur, dx in VANNES_X.items()}

    def arrivee(self) -> list[tuple[float, float, float]]:
        """Le chemin de l’arrivée : du dos du coffret technique, au-dessus de son
        plateau et des bras, jusque sous le coffret de la nourrice, puis par son
        fond jusqu’au réducteur."""
        xt, yt, za = self.technique
        return [(xt, yt, za), (xt, self.y, za), (self.x, self.y, za),
                (self.x, self.y, self.dessous + REDUCTEUR_Z[0])]


def _tube(chemin, diametre) -> Part.Shape:
    """Un tube le long d’une polyligne, coudes arrondis (une sphère à chaque coin)."""
    morceaux = [_cylindre(a, b, diametre) for a, b in zip(chemin, chemin[1:])]
    morceaux += [Part.makeSphere(diametre / 2, V(*c)) for c in chemin[1:-1]]
    return morceaux[0].fuse(morceaux[1:]).removeSplitter()


def _longueur(chemin) -> float:
    return sum((V(*b) - V(*a)).Length for a, b in zip(chemin, chemin[1:]))


def _nourrice(nr: Nourrice, reglage: float, pieces: Collecte) -> None:
    x0, x1, cy0, cy1, z0, z1 = nr.coffret
    larg, prof, haut = COFFRET_NOURRICE
    e = COFFRET_PAROI
    x, y, z = nr.x, nr.y, nr.z
    # Le coffret : une boîte fermée, sa plaque de montage contre le fond, percée
    # en dessous pour l’arrivée et au-dessus pour le raccord de chaque ligne.
    caisse = _boite(x0, x1, cy0, cy1, z0, z1).cut(
        _boite(x0 + e, x1 - e, cy0 + e, cy1 - e, z0 + e, z1 - e))
    plaque = _boite(x0 + e, x1 - e, cy0 + e, cy0 + e + COFFRET_PLAQUE, z0 + e, z1 - e)
    trous = [Part.makeCylinder(RACCORD[0] / 2 + COFFRET_TROU / 2, haut, V(xv, yv, z0))
             for xv, yv, _ in nr.vannes().values()]
    trous.append(Part.makeCylinder(LIGNE / 2 + COFFRET_TROU / 2, haut, V(x, y, z0 - 1)))
    coffret = caisse.fuse(plaque).removeSplitter().cut(trous)
    pieces.ajouter(GROUPE_LAVAGE, "Coffret de la nourrice", COFFRET_MATIERE,
                   f"Polyester IP66 {haut}×{larg}×{prof}, plaque de montage", haut, coffret)

    def debout(diametre, za, zb, xd=0):
        return Part.makeCylinder(diametre / 2, zb - za, V(x + xd, y, za))

    def vers_la_porte(diametre, ya, yb, zc):
        return Part.makeCylinder(diametre / 2, yb - ya, V(x, y + ya, zc), V(0, 1, 0))

    r = NOURRICE_TUBE / 2
    # L’arrivée vient du coffret technique (vanne générale et compteur :
    # choix-coffret) et entre par le fond du coffret.
    chemin = nr.arrivee()
    pieces.ajouter(GROUPE_LAVAGE, "Arrivée de la nourrice", PE, "Tube PE 25 et raccords",
                   _longueur(chemin), _tube(chemin, LIGNE))
    za, zb = (z0 + h for h in REDUCTEUR_Z)
    reducteur = debout(50, za, zb).fuse(
        vers_la_porte(60, 0, 60, (za + zb) / 2)).removeSplitter()
    pieces.ajouter(GROUPE_LAVAGE, "Réducteur de pression", LAITON,
                   f"3/4″, réglé à {reglage:.1f} bar".replace(".", ","), zb - za, reducteur)
    # La nourrice : un collecteur debout sur le réducteur, puis la barre des
    # deux départs.
    barre = Part.makeCylinder(r, NOURRICE_BARRE_LONGUEUR,
                              V(x - NOURRICE_BARRE_LONGUEUR / 2, y, z), V(1, 0, 0))
    pieces.ajouter(GROUPE_LAVAGE, "Nourrice", LAITON, "Collecteur laiton 1″, 2 départs",
                   z - zb + NOURRICE_BARRE_LONGUEUR,
                   debout(NOURRICE_TUBE, zb, z).fuse(barre).removeSplitter())
    zm = z0 + MANOMETRE_Z
    tige = vers_la_porte(14, r, 70, zm)
    cadran = vers_la_porte(63, 70, 100, zm)
    pieces.ajouter(GROUPE_LAVAGE, "Manomètre", MANOMETRE, "0–6 bar, Ø63", 63,
                   tige.fuse(cadran).removeSplitter())
    for mur, dx in VANNES_X.items():
        zone, xv = f"zone {mur}", x + dx
        corps = debout(45, z + r, z + 90, dx)
        moteur = Part.makeBox(70, 70, 65, V(xv - 35, y - 35, z + 90))
        sortie = debout(25, z + 155, z + VANNE_SORTIE, dx)
        pieces.ajouter(GROUPE_LAVAGE, "Vanne à bille motorisée", VANNE, "DN20, 24 V, 5 fils",
                       VANNE_SORTIE - r, corps.fuse([moteur, sortie]).removeSplitter(), zone)
    # La purge, au point bas de la nourrice, son levier vers la porte.
    zp = z0 + PURGE_Z
    purge = Part.makeCylinder(15, 50, V(x - r, y, zp), V(-1, 0, 0)).fuse(
        Part.makeBox(10, 60, 10, V(x - r - 45, y, zp + 15))).removeSplitter()
    pieces.ajouter(GROUPE_LAVAGE, "Robinet de purge", LAITON, "1/2″, à boisseau sphérique", 50, purge)


def _cylindre(a, b, diametre) -> Part.Shape:
    va, vb = V(*a), V(*b)
    return Part.makeCylinder(diametre / 2, (vb - va).Length, va, vb - va)


def _vers(a, b, longueur):
    """Le point à `longueur` de a, vers b."""
    d = V(*b) - V(*a)
    d.normalize()
    p = V(*a) + d * longueur
    return p.x, p.y, p.z


@dataclass(frozen=True)
class Ligne:
    """Le tracé d’une ligne de lavage, de sa vanne à son bouchon (mm)."""

    chemin: tuple[tuple[float, float, float], ...]
    buses: tuple[float, ...]  # x de chaque buse, le long du mur
    y_mur: float
    z_mur: float  # axe de la ligne le long du mur

    @staticmethod
    def depuis(imp: abri.Implantation, mur: str, vanne) -> Ligne:
        """De la vanne, droit en haut contre le Pignon technique, puis vers la
        façade jusqu’à son passage, près de l’angle arrière (abri.py) ; par lui
        contre le doublage, puis le long du mur. La ligne de la façade file
        contre le Pignon technique et monte juste avant le Couloir (le toit est
        bas à l’arrière, et le Couloir garde sa hauteur libre) ; celle de
        l’arrière monte d’abord."""
        x_v, y_v, z_v = vanne
        ((_, y_p, z_p),) = [l for l in imp.lignes_lavage() if l[0] == mur]
        x_m = imp.xi0 + LIGNE_PIGNON[mur]
        _, _, _, sous_axe = TE_BUSE
        z_mur = imp.sol + BUSES_DESSOUS[mur] + BUSE_8VAN[1] + PA_8S[1] + sous_axe
        y_mur = imp.yi0 + LIGNE_RECUL if mur == "façade" else imp.yi1 - LIGNE_RECUL
        pas = (imp.xi1 - imp.xi0) / BUSES_PAR_MUR
        xs = tuple(imp.xi0 + (k + 0.5) * pas for k in range(BUSES_PAR_MUR))
        chemin = [(x_v, y_v, z_v + RACCORD[1]), (x_v, y_v, z_p), (x_v, y_p, z_p),
                  (x_m, y_p, z_p)]
        if mur == "façade":
            y_c = imp.yi0 + abri.COULOIR + COUDE[0] / 2
            chemin += [(x_m, y_c, z_p), (x_m, y_c, z_mur), (x_m, y_mur, z_mur)]
        else:
            chemin += [(x_m, y_p, z_mur), (x_m, y_mur, z_mur)]
        chemin.append((xs[-1] + BOUCHON_DEPASSE, y_mur, z_mur))
        return Ligne(tuple(chemin), xs, y_mur, z_mur)


def _ligne(ligne: Ligne, mur: str, vanne, pieces: Collecte) -> None:
    zone = f"zone {mur}"
    x_v, y_v, z_v = vanne
    chemin, y_mur, z_mur = ligne.chemin, ligne.y_mur, ligne.z_mur
    corps, longueur, branche, sous_axe = TE_BUSE
    x_fin = chemin[-1][0]

    pieces.ajouter(GROUPE_LAVAGE, "Raccord de la vanne", RACCORD_PE,
                   "Raccord à compression PE 25 × ¾″ mâle", RACCORD[1],
                   Part.makeCylinder(RACCORD[0] / 2, RACCORD[1], V(x_v, y_v, z_v)), zone)
    for a, b in zip(chemin, chemin[1:]):
        pieces.ajouter(GROUPE_LAVAGE, "Ligne de lavage", PE, "Tube PE 25", (V(*b) - V(*a)).Length,
                       _cylindre(a, b, LIGNE), zone)
    diametre, bras = COUDE
    for avant, coin, apres in zip(chemin, chemin[1:], chemin[2:]):
        coude = Part.makeSphere(diametre / 2, V(*coin)).fuse(
            [_cylindre(coin, _vers(coin, avant, bras), diametre),
             _cylindre(coin, _vers(coin, apres, bras), diametre)]).removeSplitter()
        pieces.ajouter(GROUPE_LAVAGE, "Coude de la ligne", RACCORD_PE, "Coude à compression PE 25",
                       2 * bras, coude, zone)
    pieces.ajouter(GROUPE_LAVAGE, "Bouchon de la ligne", RACCORD_PE, "Bouchon à compression PE 25",
                   BOUCHON[1], _cylindre((x_fin, y_mur, z_mur),
                                         (x_fin + BOUCHON[1], y_mur, z_mur), BOUCHON[0]), zone)

    # Sous chaque té, l’adaptateur puis la buse, tournée vers le bas.
    for x in ligne.buses:
        te = _cylindre((x - longueur / 2, y_mur, z_mur), (x + longueur / 2, y_mur, z_mur),
                       corps).fuse(Part.makeCylinder(branche / 2, sous_axe,
                                                     V(x, y_mur, z_mur - sous_axe)))
        pieces.ajouter(GROUPE_LAVAGE, "Té de la buse", RACCORD_PE,
                       "Té à compression PE 25 × ½″ mâle", longueur, te.removeSplitter(), zone)
        z = z_mur - sous_axe - PA_8S[1]
        pieces.ajouter(GROUPE_LAVAGE, "Adaptateur PA-8S", ADAPTATEUR, "Rain Bird PA-8S, ½″ femelle",
                       PA_8S[1], Part.makeCylinder(PA_8S[0] / 2, PA_8S[1], V(x, y_mur, z)),
                       zone)
        z -= BUSE_8VAN[1]
        pieces.ajouter(GROUPE_LAVAGE, "Buse 8 VAN", BUSE_MATIERE, "Rain Bird 8 VAN, demi-cercle",
                       BUSE_8VAN[1],
                       Part.makeCylinder(BUSE_8VAN[0] / 2, BUSE_8VAN[1], V(x, y_mur, z)),
                       zone)


def pieces(modele) -> list[Piece]:
    """Les pièces du Nettoyage d’un modèle : ses trois blocs, dans l’ordre."""
    return [x for g in GROUPES for x in modele.groupe(g)]


def nettoyage(p: Parametres) -> list[Piece]:
    pl = Plenum.depuis(p)
    co = Console.depuis(p, pl)
    pieces = Collecte(GROUPES)
    for k, (y0, y1) in enumerate(pl.bandes, 1):
        lieu = f"bande {k}"
        _bac(pl, y0, y1, co.evacuations[k - 1], lieu, pieces)
        _tapis(pl, y0, y1, lieu, pieces)
    _commun(pl, pieces)
    _bacs_a_fientes(co, pieces)
    _filtre(co, pieces)
    nr = Nourrice.depuis(p, co)
    _nourrice(nr, hydraulique(p).reglage, pieces)
    imp = abri.Implantation(p)
    for mur, vanne in nr.vannes().items():
        _ligne(Ligne.depuis(imp, mur, vanne), mur, vanne, pieces)
    return pieces.liste()


# --- Le réglage du réducteur ------------------------------------------------------


@dataclass(frozen=True)
class Hydraulique:
    """Ce que coûte la montée de la nourrice aux buses d’une zone, et le réglage
    du réducteur qui en sort (lu au manomètre, à débit nul ≈ à débit établi)."""

    mur: str  # la zone qui commande : celle qui demande le plus
    denivele: float  # m, de l’axe de la nourrice au dessous des buses
    longueur: float  # m, de la vanne à la dernière buse
    montee: float  # bar
    tuyau: float  # bar : frottements et coudes, tout le débit sur toute la ligne
    reglage: float  # bar, arrondi au dixième

    @property
    def total(self) -> float:
        return PRESSION_BUSES + self.montee + self.tuyau


def _hauteur_dynamique() -> tuple[float, float]:
    """(ρv²/2 en bar, coefficient de frottement de Blasius) dans le PE 25 au
    débit d’une zone."""
    d = PE_INTERIEUR / 1000
    v = DEBIT_ZONE / 60_000 / (math.pi * d * d / 4)
    return 1000 * v * v / 2 / 1e5, 0.316 / (v * d / VISCOSITE) ** 0.25


def hydraulique(p: Parametres) -> Hydraulique:
    """Le réglage du réducteur depuis la place de la nourrice : 2,1 bar aux
    buses, plus la montée, plus les pertes du tube (majorées : le débit de
    toute la zone sur toute la ligne) et de ses coudes."""
    nr = Nourrice.depuis(p, Console.depuis(p, Plenum.depuis(p)))
    imp = abri.Implantation(p)
    dynamique, frottement = _hauteur_dynamique()
    zones = []
    for mur, vanne in nr.vannes().items():
        ligne = Ligne.depuis(imp, mur, vanne)
        dessous = imp.sol + BUSES_DESSOUS[mur]
        denivele = (dessous - nr.z) / 1000
        longueur = (_longueur(ligne.chemin) + RACCORD[1]) / 1000
        tuyau = dynamique * (frottement * longueur / (PE_INTERIEUR / 1000)
                             + K_COUDE * (len(ligne.chemin) - 2))
        montee = denivele * BAR_PAR_METRE
        zones.append(Hydraulique(mur, round(denivele, 3), round(longueur, 2),
                                 round(montee, 3), round(tuyau, 3),
                                 round(PRESSION_BUSES + montee + tuyau, 1)))
    return max(zones, key=lambda h: h.total)
