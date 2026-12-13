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
  bas, contre la rive de bout, par l’**évacuation**, un passe-paroi PVC dont
  la collerette est noyée dans le fond, sans seuil, toujours ouvert, qui
  déverse sur la grille
  filtrante : aucune eau n’y reste (ticket #40 ; le trop-plein d’avant
  laissait croupir l’eau sous son seuil) ;
- la **bande**, une boucle sans fin en polypropylène 1 mm, tendue entre le
  **rouleau du fond** (dans l’Abri, deux **tendeurs à vis**, une équerre et une
  tige filetée qui poussent chaque palier vers le fond) et le **rouleau
  extérieur**, commun aux bandes et entraîné par le **motoréducteur** 24 V
  enfilé sur son axe ; les rouleaux tournent dans des **paliers** à semelle,
  vissés sur les rives par des **cales** qui les mettent à hauteur d’axe ;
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
- sous le collecteur, entre deux bras, la **vanne 3 voies motorisée** envoie
  l’eau dans le **drain d’épandage** du Parc au repos (un par Parc, de chaque
  côté de la vanne, longueur en paramètre, dessiné à son départ seulement) ;
  l’embout, le tube, la réduction et le manchon qui les relient sont placés par
  fixations.py (ticket #51).

La nourrice n’est ni sur la console (ticket #35) ni sur le Préau (ticket
#47) : elle est dans un **coffret** étanche étroit et debout, fixé sur le mur
du Pignon technique dans son angle arrière, sa porte tournée vers l’arrière :
on l’ouvre debout derrière l’Abri, hors de l’enclos, sans console devant soi.
Il ne dépasse pas de la face gauche du Préau. De bas en haut, dans le sens de
l’eau : l’**arrivée** par le fond, en attente dessous, le **réducteur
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

Les cotes des pièces du commerce sont celles de leurs fiches produit
(plans/produits.csv, ticket #49) ; une cote que la fiche ne donne pas est
dessinée au plus vraisemblable et dite « à mesurer à réception » dans les
guides.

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

import itertools
import math
from dataclasses import dataclass

import FreeCAD
import Part

from alektor import abri, chassis, pignon, reservations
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
RACLEUR = "Lame polyuréthane sur cornière inox"
MOTEUR = "Motoréducteur à vis sans fin, carter aluminium"
CAPTEUR = "Capteur cylindrique fileté M12"
TENDEUR = "Équerre galvanisée, tige filetée inox"
BAC_PP = "Polypropylène gris, bac norme Europe"
TOLE = "Tôle d’acier galvanisé 1,5 mm"
INOX_PERFORE = "Inox perforé 1 mm, trous Ø1 mm"
NYLON = "Nylon filtrant 200 µm"
PEHD = "PEHD noir soudé"
COFFRET_MATIERE = "PVC expansé blanc 10 mm, plaques collées"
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
# Entre le fond et le mur opposé au Pignon technique. Le fond se fait de deux
# pièces d’un panneau de 3100×1530 : à 16 mm, le bout tient dans la chute.
JEU = 16
TASSEAU = 45  # largeur d’un tasseau taillé dans un 45×95
TASSEAU_BAS = 10  # hauteur du tasseau au point bas
TASSEAU_PAS = 300  # entraxe au plus, sous le fond
FOND = 15
MEMBRANE = 1.14
RIVE = (27, 40)  # largeur, hauteur
# Chaque tasseau est vissé au châssis : une vis bois sur acier par traverse du bout,
# sa tête noyée pour qu’il reste au plus 35 mm de bois sous elle.
VIS_CHASSIS = (60, 35, 12)  # longueur, bois traversé au plus, diamètre du logement
# Les tasseaux s’arrêtent avant la dernière traverse, que la lisse basse couvre : deux
# 45×95 debout contre elle, au ras de son dessus, portent leur bout haut.
APPUI = (45, 95)  # épaisseur, hauteur
APPUI_JEU = 2  # à chaque bout, entre les poutres
APPUI_VIS = (150, 400, 60)  # du bout, pas ; décalage des vis du second sur celles du premier
APPUI_LOGEMENT = (30, 12)  # Ø, profondeur : où se noient les têtes des boulons du châssis
# La membrane passe par-dessus les rives, vissées avant elle : aucune vis ne la perce
# sous le niveau de l’eau, et le bois des rives reste au sec. Elle finit au ras de
# leur bord extérieur, agrafée sur leur dessus ; au bout pignon, elle retombe devant
# la rive et le chant du fond.
AGRAFE = (7, 50, 100)  # du bord extérieur de la rive ; du bout, pas
# L’évacuation (ticket #40) : un passe-paroi PVC Ø40 au point bas, sa collerette
# noyée dans le fond, son entrée au ras du point le plus bas de la membrane :
# sans seuil.
EVACUATION = 40  # diamètre du tuyau
EVACUATION_PERCAGE = 54
EVACUATION_COLLERETTE = (80, 5)  # diamètre ; épaisseur à mesurer à réception
EVACUATION_ECROU = 12  # hauteur de l’écrou, sous le fond : à mesurer à réception
EVACUATION_DESSOUS = 8  # sous le dessus du châssis (le filtre est 10 mm plus bas)
# Ses vis (ticket #50) : une rangée sur l’axe de chaque tasseau. Tant que le
# tasseau fait moins de 45 mm de haut, une vis de 60 ressortirait dessous et,
# dans un Abri plus grand, buterait sur une traverse du châssis : une 4×30 y
# suffit, le bac pèse dessus.
PANNEAU_CTBX = 3100  # la longueur d’un panneau de contreplaqué : le fond se fait en deux
VIS_PAS = 300
VIS_FOND_RETRAIT = 50  # du bout de chaque panneau à sa première vis
VIS_RIVE_RETRAIT = 100  # du bout d’une rive : décalée des vis du fond, qu’elle recouvre
EVACUATION_JEU = 0.5  # du pied du relevé de la rive de bout à la collerette

# Le tapis.
ROULEAU = 60.3  # diamètre (tube galvanisé Ø60,3×2,9)
ROULEAU_SECTION = "Tube Ø60,3×2,9, axes Ø20"
PALIER_SECTION = "Palier à semelle ESTM-20, alésage 20"
BANDE = 1
BANDE_RETRAIT = 20  # de chaque bout du rouleau au bord de la bande
JEU_HAUT = 4  # sous les lambourdes
JEU_ROULEAU = 7  # entre un rouleau et la rive de bout
AXE = 20  # diamètre des axes soudés aux bouts des rouleaux
ROULEAU_JEU = 3  # entre le rouleau du fond et la membrane relevée sur chaque rive
AXE_DEPASSE = 22  # du bout du rouleau au bout de l’axe, passé le palier
# Le palier à semelle igus ESTM-20 : posé sur la rive, un trou de chaque côté.
PALIER = 62  # le long de x
PALIER_LARGEUR = 16  # la semelle, sur une rive de 27
PALIER_AXE = 20  # de la base à l’axe
PALIER_HAUT = 40
PALIER_TROUS = (46, 9, 14, 8.6)  # entraxe, diamètre, lamage : diamètre, profondeur
# Les cales qui mettent les paliers à hauteur d’axe, sciées dans un 45×95. Celles du
# dehors dépassent le bout de la rive : la vis du palier n’en fend pas le bout.
CALE_DEPASSE = 10
CALE_PALIER = {"extérieur": 120, "fond": 90}  # longueur, le long de x
# Leurs vis, depuis le bout de la cale côté pignon ; au fond une seule, car les
# deux vis du palier traversent aussi la cale. Celles des cales hautes sont noyées.
CALE_VIS = {"extérieur": (40, 85), "fond": (45,)}
CALE_VIS_NOYEE = {"extérieur": 30, "fond": 0}
CALE_MINIMUM = 5  # plus mince, c’est la rive qu’on entaille
# Le tendeur : une équerre vissée sur la rive, côté Pignon technique du palier,
# et une tige filetée M10 qui pousse le palier vers le fond de l’Abri.
TENDEUR_EQUERRE = (60, 40, 50, 3)  # pied, largeur, aile debout (60 recoupée), épaisseur (à mesurer)
TENDEUR_VIS = (15, 45)  # du pli de l’équerre à ses deux vis
TENDEUR_RECUL = 95  # de l’axe du rouleau à l’aile debout
TENDEUR_TIGE = (10, 120)  # diamètre, longueur

# Le racleur : une lame devant le rouleau extérieur, et sa cornière au dos, sous le
# rouleau : devant, rien ne dépasse où les fientes s’arrêteraient. Ses charnières et
# ses ressorts sont placés par fixations.py.
RACLEUR_JEU = 3  # de la rive de bout à la bande : la membrane et les charnières y tiennent
LAME = (10, 100)  # épaisseur, hauteur (le haut à l’axe, le bas devant la rive de bout)
CORNIERE = (40, 4)
CORNIERE_BAS = 27  # du bas de la lame au dessous de la cornière : au-dessus des charnières
LAME_VIS = (50, 200, 49)  # des boulons : du bout, pas, au-dessus du bas de la lame
CHARNIERE = (40, 1.5)  # ouverte, épaisseur
CHARNIERE_BOUT = 100  # du bout du racleur au milieu d’une charnière
CHARNIERE_TROUS = (24, 20)  # entraxes, le long de la broche et en travers (à mesurer)
CHARNIERE_SOUS = 1  # du dessus de la rive de bout à la broche, dessous
RESSORT = 10  # diamètre
RESSORT_VIS = (125, 10)  # sur le flanc de la rive longue : du bout, sous son dessus
RESSORT_TROU = 8  # du bord de l’aile couchée de la cornière au trou où il s’accroche

# Le motoréducteur CMRV040, enfilé sur l’axe du rouleau extérieur.
MOTEUR_CARTER = (101, 78, 121.5)  # le long de x, de y (l’arbre creux), hauteur
MOTEUR_AXE = 50  # de la base du carter à l’axe de sortie
MOTEUR_ARBRE = 18  # alésage de l’arbre creux
MOTEUR_VIS = 40  # de l’axe de sortie à celui de la vis, donc du moteur
MOTEUR_CORPS = (81, 155)  # diamètre, longueur du moteur à courant continu
MOTEUR_JEU = 5
MOTEUR_PATTES = (70, 60)  # entraxes de ses trous Ø6,5 : le long de x, de y
# Les deux équerres qui l’empêchent de tourner : une aile sous une patte, l’autre
# contre la cale. Des vis de 30 : plus longues, elles toucheraient le rouleau.
MOTEUR_EQUERRE_BORD = 10  # du bord de l’équerre à ses trous
MOTEUR_EQUERRE_VIS = (15, 32)  # sous le pli
# Son capot (le moteur est donné IP40 : rien contre la pluie) : un toit, trois côtés
# et un fond sous le réducteur, pincé par les deux boulons des pattes ; ouvert dessous
# côté moteur, pour l’air et les câbles.
CAPOT_MOTEUR = (12, 10, 40)  # jeu autour ; au-dessus ; ce que le toit couvre de la cale
# Le capteur NJK-5002, couché face à l’aimant collé sur la bande nue du rouleau.
CAPTEUR_CORPS = (12, 40)  # diamètre ; longueur à mesurer à réception
CAPTEUR_Y = 36  # du bord du Bac à l’axe du capteur
CAPTEUR_PORTEE = 4  # de l’aimant au bout du capteur (portée lue : environ 5)
AIMANT = (10, 3)
CAPTEUR_CALE = (22, 45, 15)  # épaisseur (x), largeur (y), au-dessus de l’axe
CAPTEUR_CALE_VIS = (15, (7, 20))  # en biais à 45° : au-dessus de la rive ; du bord du Bac
CAPTEUR_CALE_X = 48  # de l’axe du rouleau à la cale

# Sur la console (ticket #28 ; chemin de l’eau du ticket #36). Hauteurs
# au-dessus de la PHE.
BAC_FIENTES = (600, 400, 120)  # le long de x, de y, hauteur (norme Europe)
BAC_RECUL = 75  # du bout du fond au bout des bacs : le collecteur est entre
BAC_PAROI = (15, 5)  # côtés (rebord compris : intérieur 570×370), fond
BAC_JEU = 20  # entre deux bacs
# Les bacs d’une bande couvrent toute la largeur qu’ils peuvent entre les bras ; là où
# ils ne vont pas (bord, jour entre deux bacs, bras de la console), un déflecteur
# boulonné sur la grille renvoie les fientes au-dessus du bac voisin.
DEFLECTEUR = 1.5  # la tôle
DEFLECTEUR_PIED = 20  # l’aile couchée sur la grille, du côté du bac
DEFLECTEUR_DANS_LE_BAC = 20  # du dehors du bac au pied du pan : au-delà de son rebord
DEFLECTEUR_PENTE = 50.0  # degrés, sauf si le racleur est trop près
DEFLECTEUR_JEU = 5  # sous la lame du racleur
DEFLECTEUR_BOULONS = (-5, 55)  # du bord des bacs de la grille à ses boulons, à l’horizontale
BAC_DESSOUS = 30  # au-dessus de la PHE : le dessus des traverses
# Entre un bac et un bras de la console : le boulon de la traverse et le pied du
# capot (ticket #51 ; 10 mm n’y laissaient pas la place d’une tête de boulon).
JEU_BRAS = 65
TRAVERSE = 30  # tube carré, sous les bacs, d’un bras à l’autre
TRAVERSE_SECTION = "Tube carré 30×30×2"
TRAVERSE_RETRAIT = 10  # du bout d’un bac à sa traverse
# Ses attaches (ticket #51) : à chaque bout, une équerre dont une aile passe sous
# la traverse et l’autre monte contre le flanc du bras. Sur un bras du milieu, un
# même boulon serre les deux équerres qui se font face.
BERCEAU_EQUERRE = (60, 40, 3)  # aile, largeur, épaisseur (à mesurer à réception)
BERCEAU_PERCAGE = 9  # pour un boulon M8
BERCEAU_BOULON_TRAVERSE = 16  # du bout de la traverse
BERCEAU_BOULON_BRAS = 25  # au-dessus du dessous du bras
RONDELLE_M8 = (22, 1.5)  # diamètre, épaisseur
# Les glissières (ticket #37) : sous chaque grand côté d’un bac, une cornière
# posée sur les traverses ; le bac glisse sur l’aile à plat, l’aile montante le
# guide de l’extérieur. Il se sort vers le bout des bras.
GLISSIERE = (30, 30, 3)  # aile à plat (sous le bac), aile montante, épaisseur
GLISSIERE_SECTION = "Cornière aluminium 30×30×3"
GLISSIERE_VIS = 15  # du bord extérieur de la glissière à ses vis, sur l’axe des traverses
GLISSIERE_PERCAGE = (5, 10)  # trou, fraisure (la tête, à mesurer à réception)
CAPOT = 1.5
CAPOT_JEU = (5, 10)  # au-dessus du bord des bacs, autour d’eux
CAPOT_JUPE = 60
# Ses quatre pattes, pliées vers l’extérieur : un pied posé sur chaque traverse.
# Vissées aux glissières, leurs vis dépasseraient dans la course des bacs.
CAPOT_PATTE = (30, 18, 1.5)  # largeur, pied (au-delà de la jupe), épaisseur
CAPOT_PATTE_VIS = 10  # de la jupe à la vis
FENTE = (-40, 20)  # du bout bas de la grille : la fente où tombent les solides
# La grille : pentue de 30 à 35° (ticket #36 ; à confirmer au banc d’essai).
PENTE_GRILLE = 32.0  # degrés
GRILLE_EPAISSEUR = 1
GRILLE_HAUT = 25  # de l’axe de l’évacuation au bout haut, vers l’Abri
GRILLE_DEBORD = 30  # du bout des bacs au bout bas, au-dessus d’eux
GRILLE_JEU = 3  # sous l’évacuation
CHUTE_JEU = 3  # de la lame du racleur à la chute de ce que porte la bande
CHAUSSETTE = (100, 90)  # diamètre, longueur une fois l’ourlet replié
CHAUSSETTE_DEPUIS = 15  # de x_bas à son axe, vers l’extérieur : sous la chute
COLLECTEUR_RECUL = 5  # du bout des bacs (vers l’Abri) à la paroi du collecteur
COLLECTEUR_HAUT = 5  # au-delà du bout haut de la grille
COLLECTEUR_PAROI = 3
COLLECTEUR_JEU = 3  # sous la grille
COLLECTEUR_PATTE = (40, 20)  # largeur ; au-delà de l’axe du bras où elle est vissée
# Les appuis de la grille sur les bords du collecteur : deux crochets à cheval
# sur celui des bacs, deux pattes boulonnées sur celui du pignon technique.
GRILLE_PATTE = (20, 100)  # largeur ; du côté de la grille à leur axe
GRILLE_PATTE_VIS = (5, 15)  # trou ; sous le bord du collecteur
VANNE_3V = (60, 120, 8)  # diamètre et longueur du corps, tubulure jusqu’au collecteur
VANNE_3V_MOTEUR = (80, 70)  # le long de x, de y
VANNE_3V_ENTREE = 20  # rayon de la tubulure, et de la bonde du collecteur
DRAIN_DIAMETRE = 80
DRAIN_DESSIN = 300  # ce que les plans dessinent de chaque drain
DRAIN_COURBE = 240  # le rayon de sa descente, à la sortie du manchon
# De chaque sortie de la vanne à son drain (ticket #51), dans l’axe de la vanne :
# un embout, un tronçon de tube, une réduction excentrée vers le bas, un manchon.
# Longueurs du dessin, à mesurer à réception (sauf le tronçon, qu’on coupe).
EMBOUT = (50, 33, 26)  # diamètre, longueur hors du filetage, emboîtement du tube
TRONCON = (40, 200)  # diamètre, longueur
REDUCTION = (47, 85, 45, 25, 14)  # Ø du petit bout, longueur, bout Ø 80, emboîtement, excentrement
MANCHON = (86, 100, 48)  # diamètre, longueur, emboîtement de chaque côté


def _raccords_drain() -> tuple[float, ...]:
    """Depuis l’axe de la vanne : le bout de l’embout, le départ du tronçon, de
    la réduction, du manchon et du drain, enfin le bout du manchon."""
    embout = VANNE_3V[1] / 2 + EMBOUT[1]
    tube = embout - EMBOUT[2]
    reduction = tube + TRONCON[1] - REDUCTION[3]
    manchon = reduction + REDUCTION[1] - MANCHON[2]
    bout = manchon + MANCHON[1]
    return embout, tube, reduction, manchon, bout - MANCHON[2], bout


RACCORDS_DRAIN = _raccords_drain()

# La nourrice (ticket #47) : dans un coffret étanche étroit et debout, sur le
# mur du Pignon technique, dans son angle arrière ; sa porte s’ouvre vers
# l’arrière de l’Abri. Étroit : il ne dépasse pas de la face gauche du Préau,
# qui ne déborde l’Abri que de 25 cm au moins (parametres.PREAU_DEBORD_MIN).
# Aucun coffret du commerce n’est à la fois aussi étroit et assez haut : il se
# fait en plaques de PVC expansé collées (ticket #49).
COFFRET_NOURRICE = (190, 220, 520)  # largeur (x), profondeur (y, du fond à la porte), hauteur
COFFRET_PAROI = 10
COFFRET_PLAQUE = 10  # doublage du fond, qui porte les colliers
COFFRET_MUR = 8  # du bardage du Pignon technique au coffret : la tête des vis des charnières y tient
COFFRET_JEU = 10  # du bord arrière du dernier Bac de rétention au fond du coffret
# Au-dessus de la PHE, 7 cm au-dessus du plancher : l’équerre du dessous se visse
# dans l’ossature (ticket #52 ; à 2 cm, il n’y avait plus de mur derrière elle), et
# le coude de l’arrivée tient sous le presse-étoupe.
COFFRET_DESSOUS = 370
# La porte est un couvercle : une plaque et son retour collé, dans le prolongement
# des flancs, pour que charnières et grenouillères se vissent à plat des deux côtés
# du joint (ticket #52 ; une porte plate n’offrait que sa tranche de 10 mm).
COFFRET_PORTE = 35  # profondeur du couvercle, plaque comprise
COFFRET_JOINT = 5  # la mousse, entre le corps et le couvercle
CHARNIERE_Z = (40, 480)  # du dessous du coffret au milieu de chaque charnière : hors des servomoteurs
CHARNIERE_PERCAGE = 4.5  # pour une vis M4
# Une grenouillère dessus, une dessous : du côté opposé au pignon, elles
# dépasseraient de la face du Préau.
GRENOUILLERE = (90, 13.5, 12)  # longueur, largeur, hauteur (à mesurer)
GRENOUILLERE_X = 40  # du flanc opposé au pignon à son axe
GRENOUILLERE_TROUS = (-45, -20, 10, 20)  # du milieu du joint à ses trous (à mesurer)
PRESSE_ETOUPE = 40  # filetage des presse-étoupes : le trou dans le coffret
PRESSE_ETOUPE_CORPS = (48, 28, 12)  # Ø, hauteur dehors, contre-écrou dedans (à mesurer)
# Les câbles des servomoteurs sortent par le dessous, où la pluie n’entre pas.
COFFRET_CABLES = (16, 35, 30, 60)  # Ø ; du flanc opposé au pignon au premier ; pas ; du dos
# Les équerres du coffret : l’une dessus, l’autre dessous, une aile au mur.
COFFRET_EQUERRE = (40, 60, 3)  # largeur, ailes, épaisseur (à mesurer)
COFFRET_EQUERRE_MUR = (20, 45)  # de l’aile du coffret aux deux vis du mur
COFFRET_EQUERRE_COFFRET = (25, 45)  # de l’aile du mur aux deux vis du coffret
COFFRET_EQUERRE_Y = (20, 30)  # du dos du coffret : les vis du mur, celles du coffret
NOURRICE_COLLIERS = (246.5, 297.5)  # sur les jonctions des tés, au-dessus du dessous du coffret
COLLIER_PERCAGE = 9  # pour un boulon M8
# De la face de la plaque à l’axe de la nourrice : la place du collier et de son
# boulon M8×50, qui sort de 27 mm de la plaque (ticket #52 ; ~~45~~).
NOURRICE_AXE = 54
NOURRICE_TUBE = 33  # diamètre des raccords en laiton 3/4″
MAMELON_TUBE = 26.4  # diamètre d’un filetage 3/4″
# Les organes, de bas en haut dans le sens de l’eau, au-dessus du dessous du
# coffret. La colonne : le raccord de l’arrivée, le réducteur (94 entre bouts, sa
# vis vers la porte), un té 3/4″×1/2″ pour le manomètre, un autre pour la purge,
# un té 3/4″ égal ; 3 mm de mamelon entre deux. Le haut du té égal est le départ
# de la façade ; sa branche, un mamelon de 60 et un coude font celui de l’arrière.
REDUCTEUR_Z = (100, 194)  # corps
REDUCTEUR_CORPS = (52, 129)  # diamètre du bouton, encombrement vers la porte
TE_REDUIT = (48, 25)  # longueur, de l’axe au bout de la branche
MANOMETRE_Z = 221
PURGE_Z = 272
PURGE = (45, 12, 24, 22)  # longueur, filetage vissé, corps, manette depuis l’axe
NOURRICE_Z = 330.5  # axe du té égal et du coude : l’axe de la nourrice
NOURRICE_DEPART = 31.5  # de cet axe au bout d’un départ
NOURRICE_ENTRAXE = 91  # 31,5 + (60 − 2 × 16) + 31,5, filets vissés à fond
# L’arrivée est laissée en attente sous le coffret, bouchée : son raccordement au
# coffret technique viendra avec lui (`choix-coffret`), et rien ne court sur la console.
ARRIVEE_ATTENTE = 200  # ce qu’elle dépasse sous le coffret
# Les vannes de zone sur les deux départs : x depuis le milieu du coffret. La
# façade, plus près du Pignon technique, entre plus bas : les lignes ne se
# croisent pas.
VANNES_X = {"arrière": -NOURRICE_ENTRAXE / 2, "façade": NOURRICE_ENTRAXE / 2}
MAMELON = 3  # ce qu’un mamelon 3/4″ laisse entre deux pièces
VANNE_CORPS = (36, 58, 56)  # largeur, longueur dans le sens de l’eau, hauteur
VANNE_PIED = 18  # de l’axe au dos du corps
VANNE_MOTEUR = (65, 82, 85)  # servomoteur : largeur, long côté, hauteur (vers la porte)
VANNE_SORTIE = NOURRICE_DEPART + MAMELON + VANNE_CORPS[1]  # au-dessus de l’axe

# Le Lavage (ticket #29). Rain Bird : la fiche de la série PA (D42454) donne
# 10,4 cm de haut et un taraudage ½″ ; la buse VAN (filetage 5/8″ UNC) fait
# environ 23 mm de diamètre ; les raccords sont ceux du commerce.
BUSE_8VAN = (23, 25)  # diamètre, hauteur sous l’adaptateur
PA_8S = (28, 104)  # diamètre, hauteur
TE_BUSE = (56, 160, 32, 84)  # corps : Ø, longueur ; dérivation ½″ mâle : Ø, sous l’axe
BUSES_PAR_MUR = 4  # la zone façade, puis la zone arrière
BUSES_DESSOUS = {"façade": 2050, "arrière": 1815}  # dessous des buses, au-dessus du Sol
LIGNE = abri.LIGNE_LAVAGE  # diamètre du tube
LIGNE_RECUL = 40  # de la face intérieure du mur longé à l’axe de la ligne
# De la face du Pignon technique à la montée : la distance des colliers au mur, pour
# les deux lignes (ticket #52 ; ~~100~~ pour la façade, où aucun collier n’atteignait le mur).
LIGNE_PIGNON = {"arrière": LIGNE_RECUL, "façade": LIGNE_RECUL}
COLLIER_PAS = 600  # au plus, entre deux colliers d’un même tube
COLLIER_MINIMUM = 60  # entre deux raccords plus proches, pas la place d’un collier
COLLIER = (20, 31)  # largeur, diamètre (à mesurer)
# Dehors, les deux lignes passent à 61 et 152 mm du bardage : des supports en
# contreplaqué, debout contre lui, portent leurs colliers (ticket #52).
SUPPORT = (175, 15, 100)  # largeur (x), épaisseur (y), hauteur
SUPPORT_Z = (450, 900, 1350)  # du dessus du coffret au milieu de chaque support
SUPPORT_COLLIER = 30  # au-dessus du milieu du support
SUPPORT_EQUERRE = -25  # du milieu du support à celui de son équerre
SUPPORT_VIS_MUR = (13, 12)  # du dos de l’équerre ; de part et d’autre de son milieu
SUPPORT_VIS = (20, 12)  # les deux boulons : du mur ; de part et d’autre du milieu

# Le réglage du réducteur (spec : exigence d’installation).
PRESSION_BUSES = 2.1  # bar, optimum Rain Bird 8 VAN
DEBIT_ZONE = 18.0  # L/min : 4 buses à ≈ 4,5 L/min
PE_INTERIEUR = 20.4  # mm, PE 25 PN16
K_COUDE = 0.9  # perte d’un coude, en hauteurs dynamiques
VISCOSITE = 1.0e-6  # m²/s, eau à 20 °C
BAR_PAR_METRE = 0.0981  # colonne d’eau
RACCORD = (56, 68)  # sur la sortie de la vanne : Ø, hauteur (81 dont 13 vissés)
COUDE = (56, 69)  # Ø, longueur de chaque bras depuis le coin (à mesurer à réception)
BOUCHON = (56, 65)  # Ø, longueur
BOUCHON_DEPASSE = 100  # de l’axe de la dernière buse au bouchon
# Ce qui entre d’un tube dans un raccord à compression, jusqu’à sa butée : aucune
# fiche ne le donne, à mesurer à réception avant de couper.
EMBOITEMENT = 50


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
        """Le dessus de la membrane qui couvre la rive : ce qui se pose dessus."""
        return self.dessus_membrane(x) + RIVE[1]

    def dessus_bois_rive(self, x: float) -> float:
        return self.dessus_rive(x) - MEMBRANE

    @property
    def assise_palier(self) -> float:
        """Le dessous des paliers, donc le dessus de leurs cales."""
        return self.axe - PALIER_AXE

    @property
    def cale_au_fond(self) -> bool:
        """Y a-t-il la place d’une cale sous les paliers du fond ? Sinon (bandes
        longues : la pente monte la rive), la rive est entaillée."""
        x = self.x_fond + CALE_PALIER["fond"] / 2
        return self.assise_palier - self.dessus_rive(x) >= CALE_MINIMUM

    @property
    def x_exterieur(self) -> float:
        """Axe du rouleau extérieur, au-dessus du bout du fond."""
        return self.x_bas + ROULEAU / 2 - RACLEUR_JEU

    @property
    def x_lame(self) -> float:
        """La face de la lame du racleur qui touche la bande."""
        return self.x_exterieur - ROULEAU / 2 - BANDE

    @property
    def x_point_bas(self) -> float:
        """Le point bas du bac : au pied du relevé de la membrane sur la rive
        de bout, côté console."""
        return self.x_bas + RIVE[0] + MEMBRANE

    @property
    def x_evacuation(self) -> float:
        """Axe de l’évacuation, au point bas, contre la rive de bout."""
        return self.x_point_bas + EVACUATION_JEU + EVACUATION_COLLERETTE[0] / 2

    @property
    def x_chute(self) -> float:
        """Là où tombe ce que le racleur fait quitter la bande : passé la lame,
        seule devant (voir _tapis)."""
        return self.x_lame - LAME[0] - CHUTE_JEU

    @property
    def x_fond(self) -> float:
        """Axe du rouleau du fond, devant la rive de bout."""
        return self.x_haut - RIVE[0] - JEU_ROULEAU - ROULEAU / 2


def rangee(longueur: float, retrait: float, pas: float) -> tuple[float, ...]:
    """Une rangée de fixations telle qu’on la trace au mètre ruban : la première
    à `retrait` du bout, puis tous les `pas`, la dernière à `retrait` de
    l’autre bout. Le dernier intervalle prend le reste (de 0,1 à 1,1 pas)."""
    utile = longueur - 2 * retrait
    n = max(1, math.ceil(utile / pas - 0.1 - 1e-9))
    return tuple(retrait + k * pas for k in range(n)) + (longueur - retrait,)


def vis_du_chassis(pl: Plenum, largeur: float) -> tuple[tuple[float, float], ...]:
    """Les vis d’un tasseau dans le châssis : x, et la profondeur où sa tête est
    noyée ; sur la première et la dernière traverse qui passent sous lui."""
    demi = chassis.POUTRE[0] / 2
    axes = [min(max(x, demi), largeur - demi) for x in chassis.positions(largeur)]
    sous = [x for x in axes if pl.x_bas + demi < x < pl.x_haut - demi]
    return tuple((x, max(0.0, pl.dessous_fond(x) - pl.z_chassis - VIS_CHASSIS[1]))
                 for x in dict.fromkeys((sous[0], sous[-1])))


def travees_du_chassis(p: Parametres) -> tuple[tuple[float, float], ...]:
    """(y0, y1) entre les poutres du châssis, là où tient un appui des tasseaux."""
    largeur, demi = p.abri_profondeur * 1000, chassis.POUTRE[0] / 2
    axes = [min(max(y, chassis.POTEAU / 2), largeur - chassis.POTEAU / 2)
            for y in chassis.positions(largeur)]
    return tuple((a + demi + APPUI_JEU, b - demi - APPUI_JEU) for a, b in zip(axes, axes[1:]))


def x_des_appuis(p: Parametres) -> float:
    """La face de la dernière traverse contre laquelle l’appui est vissé."""
    return p.abri_largeur * 1000 - chassis.POTEAU / 2 - chassis.POUTRE[0] / 2


def _appuis(p: Parametres, pl: Plenum, pieces: Collecte) -> None:
    ep, haut = APPUI
    d, creux = APPUI_LOGEMENT
    x = x_des_appuis(p)
    for k, (y0, y1) in enumerate(travees_du_chassis(p), 1):
        tetes = [_cylindre((x - creux, y, pl.z_chassis - chassis.POUTRE[1] + z),
                           (x, y, pl.z_chassis - chassis.POUTRE[1] + z), d)
                 for y in (y0 - APPUI_JEU + chassis.BOULON_DU_BOUT, y1 + APPUI_JEU - chassis.BOULON_DU_BOUT)
                 for z in chassis.BOULONS_POUTRE_Z]
        for rang in (1, 2):
            forme = _boite(x - rang * ep, x - (rang - 1) * ep, y0, y1, pl.z_chassis - haut, pl.z_chassis)
            pieces.ajouter(GROUPE_TAPIS, "Appui des tasseaux", BOIS, "45×95", y1 - y0,
                           forme.cut(tetes) if rang == 1 else forme, f"travée {k}")


def panneaux_du_fond(longueur: float) -> tuple[tuple[float, float], ...]:
    """Où vont les pièces du fond, bout à bout, depuis le point bas."""
    if longueur <= PANNEAU_CTBX:
        return ((0, longueur),)
    return ((0, PANNEAU_CTBX), (PANNEAU_CTBX, longueur))


def vis_du_fond(longueur: float) -> tuple[tuple[float, str], ...]:
    """Les vis du fond sur un tasseau : distance du point bas, référence."""
    places = [a + s for a, b in panneaux_du_fond(longueur)
              for s in rangee(b - a, VIS_FOND_RETRAIT, VIS_PAS)]
    return tuple((s, "VIS-INOX-5x60" if TASSEAU_BAS + PENTE * s + FOND >= 60 else "VIS-INOX-4x30")
                 for s in places)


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
    rayon = EVACUATION_COLLERETTE[0] / 2 + 2
    tasseaux = _positions_tasseaux(y0, y1)
    libres = [(a + TASSEAU + rayon, b - rayon) for a, b in zip(tasseaux, tasseaux[1:])]
    return round(min((min(max(y_cible, a), b) for a, b in libres),
                     key=lambda y: abs(y - y_cible)), 3)


def decoupe_membrane(longueur: float, largeur: float) -> tuple[float, float]:
    """La pièce à découper dans le rouleau pour un bac de longueur × largeur."""
    h = RIVE[1]
    return longueur + 2 * h + h + FOND, largeur + 2 * h


def _membrane(pl: Plenum, y0: float, y1: float) -> Part.Shape:
    """Sur le fond, contre les rives, par-dessus elles jusqu’à leur bord extérieur,
    et devant le bout pignon jusqu’au bas du fond."""
    r, h, m = RIVE[0], RIVE[1], MEMBRANE
    xa, xb = pl.x_bas, pl.x_haut

    def dessus_fond(x):
        return pl.dessous_fond(x) + FOND

    cuvette = _rampe(pl, xa, xb, y0, y1, dessus_fond, h + m).cut(
        _rampe(pl, xa + r + m, xb - r - m, y0 + r + m, y1 - r - m, pl.dessus_membrane, 2 * h))
    bois = [_rampe(pl, xa, xb, ya, yb, dessus_fond, h) for ya, yb in ((y0, y0 + r), (y1 - r, y1))]
    bois += [_rampe(pl, x0, x1, y0, y1, dessus_fond, h) for x0, x1 in ((xa, xa + r), (xb - r, xb))]
    retombee = _boite(xa - m, xa, y0, y1, pl.dessous_fond(xa), pl.dessus_rive(xa))
    return cuvette.cut(bois).fuse(retombee)


def _bac(pl: Plenum, y0: float, y1: float, y_ev: float, lieu: str,
         pieces: Collecte) -> None:
    longueur = pl.x_haut - pl.x_bas
    for y in _positions_tasseaux(y0, y1):
        pieces.ajouter(GROUPE_TAPIS, "Tasseau de bac", BOIS, "45×95, taillé à 2 %", longueur,
                       _tasseau(pl, y), lieu)
    # L’évacuation, au point bas, entre deux tasseaux, au-dessus d’une grille.
    x_ev = pl.x_evacuation
    z_ev = pl.z_chassis - EVACUATION_DESSOUS
    collerette, ep_collerette = EVACUATION_COLLERETTE
    # L’entrée au ras du point le plus bas de la membrane : rien ne reste
    # dessous (ticket #40). La collerette se noie dans un lamage du fond.
    z_entree = pl.dessus_membrane(pl.x_point_bas)
    trou = Part.makeCylinder(EVACUATION_PERCAGE / 2, 500, V(x_ev, y_ev, z_ev))
    lamage = Part.makeCylinder(collerette / 2, 500, V(x_ev, y_ev, z_entree - ep_collerette))

    def dessus_fond(x):
        return pl.dessous_fond(x) + FOND

    fond = _rampe(pl, pl.x_bas, pl.x_haut, y0, y1, pl.dessous_fond, FOND).cut([trou, lamage])
    pieces.ajouter(GROUPE_TAPIS, "Fond de bac", CONTREPLAQUE,
                   f"CTBX 15 mm, largeur {round(y1 - y0)}", longueur, fond, lieu)

    # L’entaille d’un palier du fond, là où la place manque sous lui.
    entaille = _boite(pl.x_fond - CALE_PALIER["fond"] / 2, pl.x_fond + CALE_PALIER["fond"] / 2,
                      y0, y1, pl.assise_palier, pl.z_lambourdes)
    r, h = RIVE
    membrane = _membrane(pl, y0, y1).cut(lamage)
    if not pl.cale_au_fond:  # la rive entaillée, la membrane suit l’entaille
        membrane = membrane.cut(entaille)
    decoupe = decoupe_membrane(longueur, y1 - y0)
    pieces.ajouter(GROUPE_TAPIS, "Membrane de bac", EPDM,
                   f"EPDM 1,14 mm, largeur {round(decoupe[1])}", decoupe[0],
                   membrane.removeSplitter(), lieu)

    # Les rives, vissées sur le fond, sous la membrane : deux le long, deux en
    # bout. Là où la place manque sous un palier du fond, la rive est entaillée.
    for ya, yb in ((y0, y0 + r), (y1 - r, y1)):
        rive = _rampe(pl, pl.x_bas, pl.x_haut, ya, yb, dessus_fond, h)
        if not pl.cale_au_fond:
            rive = rive.cut(entaille)
        pieces.ajouter(GROUPE_TAPIS, "Rive de bac", BOIS, "27×40", longueur, rive, lieu)
    for xa, xb in ((pl.x_bas, pl.x_bas + r), (pl.x_haut - r, pl.x_haut)):
        pieces.ajouter(GROUPE_TAPIS, "Rive de bac", BOIS, "27×40", y1 - y0 - 2 * r,
                       _rampe(pl, xa, xb, y0 + r, y1 - r, dessus_fond, h), lieu)

    # Le passe-paroi : collerette, corps fileté, écrou sous le fond, sortie Ø40.
    z_fond = pl.dessous_fond(x_ev - collerette / 2)
    hauteur = z_entree - z_ev

    def rond(diametre, za, zb):
        return Part.makeCylinder(diametre / 2, zb - za, V(x_ev, y_ev, za))

    passe_paroi = rond(collerette, z_entree - ep_collerette, z_entree).fuse([
        rond(EVACUATION_PERCAGE - 2, z_fond - EVACUATION_ECROU, z_entree),
        rond(collerette, z_fond - EVACUATION_ECROU, z_fond),
        rond(EVACUATION, z_ev, z_entree)]).removeSplitter().cut(rond(EVACUATION - 6, z_ev - 1, z_entree + 1))
    pieces.ajouter(GROUPE_TAPIS, "Évacuation de bac", PVC,
                   "Passe-paroi PVC Ø40, collerette Ø80 noyée, au point bas, sans seuil", hauteur,
                   passe_paroi, lieu)


def _axe_de_rouleau(pl: Plenum, x: float, y0: float, y1: float) -> Part.Shape:
    """Le rouleau de y0 à y1, et l’axe qui dépasse à chaque bout."""
    return _cylindre_y(x, y0, y1, pl.axe, ROULEAU).fuse(
        _cylindre_y(x, y0 - AXE_DEPASSE, y1 + AXE_DEPASSE, pl.axe, AXE)).removeSplitter()


def _palier(pl: Plenum, x: float, ya: float, yb: float) -> Part.Shape:
    """Un palier à semelle, au milieu de la rive (ya, yb), centré sur l’axe x."""
    y = (ya + yb - PALIER_LARGEUR) / 2
    z = pl.assise_palier
    entraxe, trou, lamage, profondeur = PALIER_TROUS
    semelle = profondeur + 3
    corps = _boite(x - PALIER / 2, x + PALIER / 2, y, y + PALIER_LARGEUR, z, z + semelle).fuse(
        _cylindre_y(x, y, y + PALIER_LARGEUR, z + PALIER_AXE, PALIER_HAUT))
    outils = [_cylindre_y(x, y - 1, y + PALIER_LARGEUR + 1, z + PALIER_AXE, AXE)]
    for xt in (x - entraxe / 2, x + entraxe / 2):
        outils += [Part.makeCylinder(trou / 2, semelle + 2, V(xt, (ya + yb) / 2, z - 1)),
                   Part.makeCylinder(lamage / 2, 50, V(xt, (ya + yb) / 2, z + semelle - profondeur))]
    return corps.removeSplitter().cut(outils)


def _cale_de_palier(pl: Plenum, x0: float, bout: str, ya: float, yb: float, lieu: str,
                    pieces: Collecte) -> None:
    """La cale entre la rive (ya, yb) et un palier : son dessous suit la rive."""
    longueur = CALE_PALIER[bout]
    x1, z = x0 + longueur, pl.assise_palier
    contour = Part.makePolygon([V(x0, ya, pl.dessus_rive(x0)), V(x1, ya, pl.dessus_rive(x1)),
                                V(x1, ya, z), V(x0, ya, z), V(x0, ya, pl.dessus_rive(x0))])
    pieces.ajouter(GROUPE_TAPIS, "Cale de palier", BOIS,
                   f"45×95, sciée à {round(yb - ya)}×{math.ceil(z - pl.dessus_rive(x0))}", longueur,
                   Part.Face(contour).extrude(V(0, yb - ya, 0)), lieu)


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

    # Le rouleau du fond, ses cales, ses paliers et ses tendeurs.
    pieces.ajouter(GROUPE_TAPIS, "Rouleau du fond", ACIER, ROULEAU_SECTION,
                   y1 - y0 - 2 * (r + ROULEAU_JEU),
                   _axe_de_rouleau(pl, xf, y0 + r + ROULEAU_JEU, y1 - r - ROULEAU_JEU), lieu)
    pied, largeur, debout, ep = TENDEUR_EQUERRE
    diametre, longueur = TENDEUR_TIGE
    for ya, yb, ye in ((y0, y0 + r, y0), (y1 - r, y1, y1 - largeur)):
        if pl.cale_au_fond:
            _cale_de_palier(pl, xf - CALE_PALIER["fond"] / 2, "fond", ya, yb, lieu, pieces)
        pieces.ajouter(GROUPE_TAPIS, "Palier", POLYMERE, PALIER_SECTION, PALIER,
                       _palier(pl, xf, ya, yb), lieu)
        # L’équerre sur la rive, l’aile debout vers le palier ; la tige la
        # traverse et pousse le corps du palier vers le fond de l’Abri.
        x_aile = xf - TENDEUR_RECUL
        z0 = pl.dessus_rive(x_aile)
        trou = Part.makeCylinder(diametre / 2 + 0.5, 3 * ep, V(x_aile - 2 * ep, (ya + yb) / 2, z),
                                 V(1, 0, 0))
        equerre = _boite(x_aile - pied, x_aile, ye, ye + largeur, z0, z0 + ep).fuse(
            _boite(x_aile - ep, x_aile, ye, ye + largeur, z0, z0 + debout)).removeSplitter().cut(trou)
        tige = Part.makeCylinder(diametre / 2, longueur,
                                 V(xf - PALIER_HAUT / 2 - longueur, (ya + yb) / 2, z), V(1, 0, 0))
        pieces.ajouter(GROUPE_TAPIS, "Tendeur à vis", TENDEUR,
                       f"Équerre 40×60×60 et tige M{diametre}×{longueur}", longueur,
                       Part.makeCompound([equerre, tige]), lieu)

    pieces.ajouter(GROUPE_TAPIS, "Racleur", RACLEUR, f"Lame PU {LAME[1]}×{LAME[0]}",
                   y1 - y0 - 2 * r, Part.makeCompound(parties_du_racleur(pl, y0, y1)), lieu)


def parties_du_racleur(pl: Plenum, y0: float, y1: float) -> tuple[Part.Shape, Part.Shape]:
    """La lame, devant la bande, et la cornière à son dos, l’aile couchée en bas,
    sous le rouleau."""
    ya, yb = y0 + RIVE[0], y1 - RIVE[0]
    epaisseur, hauteur = LAME
    aile, ep = CORNIERE
    x, bas = pl.x_lame, pl.axe - hauteur
    z = bas + CORNIERE_BAS
    return (_boite(x - epaisseur, x, ya, yb, bas, pl.axe),
            _boite(x, x + aile, ya, yb, z, z + ep).fuse(
                _boite(x, x + ep, ya, yb, z, z + aile)).removeSplitter())


def _moteur(pl: Plenum, y0: float) -> Part.Shape:
    """Le réducteur, enfilé sur l’axe, et son moteur couché vers l’extérieur."""
    lx, ly, lz = MOTEUR_CARTER
    x, z = pl.x_exterieur, pl.axe
    diametre, longueur = MOTEUR_CORPS
    carter = _boite(x - lx / 2, x + lx / 2, y0, y0 + ly, z - MOTEUR_AXE, z - MOTEUR_AXE + lz)
    moteur = Part.makeCylinder(diametre / 2, longueur,
                               V(x - lx / 2 - longueur, y0 + ly / 2, z + MOTEUR_VIS), V(1, 0, 0))
    return carter.fuse(moteur).removeSplitter().cut(
        _cylindre_y(x, y0 - 1, y0 + ly + 1, z, MOTEUR_ARBRE))


def _capot_moteur(pl: Plenum, y0: float) -> Part.Shape:
    """Le capot de tôle autour du motoréducteur posé à partir de y0 : un toit, le
    dehors, les deux bouts, et sous le réducteur un fond que ses boulons pincent."""
    jeu, dessus, couvre = CAPOT_MOTEUR
    e = CAPOT
    lx, ly, lz = MOTEUR_CARTER
    xa, xb = pl.x_exterieur - lx / 2 - MOTEUR_CORPS[1] - jeu, pl.x_exterieur + lx / 2 + jeu
    yb = y0 + ly + jeu
    # Le fond est sous les équerres, elles-mêmes sous les pattes.
    zf = pl.axe - MOTEUR_AXE - TENDEUR_EQUERRE[3] - e
    z1 = pl.axe - MOTEUR_AXE + lz + dessus
    return _boite(xa, xb, y0 - MOTEUR_JEU - couvre, yb, z1, z1 + e).fuse([
        _boite(xa, xb, yb - e, yb, zf, z1),
        _boite(xa, xa + e, y0, yb, zf, z1), _boite(xb - e, xb, y0, yb, zf, z1),
        _boite(pl.x_exterieur - lx / 2, xb, y0, yb, zf, zf + e)]).removeSplitter()


def _commun(pl: Plenum, pieces: Collecte) -> None:
    r = RIVE[0]
    y_a, y_b = pl.bandes[0][0], pl.bandes[-1][1]
    xe, z = pl.x_exterieur, pl.axe
    y_m = y_b + MOTEUR_JEU
    # Du côté du moteur, l’axe est tourné à Ø18 et traverse son arbre creux.
    rouleau = _axe_de_rouleau(pl, xe, y_a + r, y_b - r).fuse([
        _cylindre_y(xe, y_b - r, y_m, z, AXE),
        _cylindre_y(xe, y_m, y_m + MOTEUR_CARTER[1], z, MOTEUR_ARBRE)]).removeSplitter()
    pieces.ajouter(GROUPE_TAPIS, "Rouleau extérieur", ACIER, ROULEAU_SECTION,
                   y_b - y_a - 2 * r, rouleau)
    for ya, yb in ((y_a, y_a + r), (y_b - r, y_b)):
        _cale_de_palier(pl, pl.x_bas - CALE_DEPASSE, "extérieur", ya, yb, "extérieur", pieces)
        pieces.ajouter(GROUPE_TAPIS, "Palier", POLYMERE, PALIER_SECTION, PALIER,
                       _palier(pl, xe, ya, yb), "extérieur")
    pieces.ajouter(GROUPE_TAPIS, "Motoréducteur du tapis", MOTEUR, "24 V, 25 N·m, 30 tr/min",
                   MOTEUR_CARTER[1], _moteur(pl, y_m))
    capot = _capot_moteur(pl, y_m)
    pieces.ajouter(GROUPE_TAPIS, "Capot du motoréducteur", TOLE, "Tôle galvanisée pliée",
                   capot.BoundBox.XLength, capot)
    # Le capteur, couché face à l’aimant collé sur la bande nue du rouleau du
    # fond de la bande 1 ; sa cale, sur la rive, laisse passer la tige du
    # tendeur.
    diametre, longueur = CAPTEUR_CORPS
    x1 = pl.x_fond - ROULEAU / 2 - AIMANT[1] - CAPTEUR_PORTEE
    pieces.ajouter(GROUPE_TAPIS, "Capteur de rotation", CAPTEUR, "NJK-5002, M12", longueur,
                   Part.makeCylinder(diametre / 2, longueur, V(x1 - longueur, y_a + CAPTEUR_Y, z),
                                     V(1, 0, 0)))
    ep, largeur, dessus = CAPTEUR_CALE
    xc = pl.x_fond - CAPTEUR_CALE_X
    z0 = pl.dessus_rive(xc)
    trous = [Part.makeCylinder(6, 2 * ep, V(xc - 1.5 * ep, y_a + y, z), V(1, 0, 0))
             for y in (r / 2, CAPTEUR_Y)]
    pieces.ajouter(GROUPE_TAPIS, "Cale du capteur", BOIS,
                   f"45×95, sciée à {ep}×{math.ceil(z + dessus - z0)}", largeur,
                   _boite(xc - ep, xc, y_a, y_a + largeur, z0, z + dessus).cut(trous))


# --- Sur la console ------------------------------------------------------------

# Les désignations posées à l’étape « Nettoyage sur la console » (etapes.py).
SUR_LA_CONSOLE = frozenset({
    "Traverse de berceau", "Glissière de bac à fientes", "Bac à fientes",
    "Capot des bacs à fientes", "Grille filtrante", "Déflecteur de grille", "Chaussette filtrante",
    "Collecteur d’eau filtrée",
    "Vanne 3 voies motorisée", "Drain d’épandage",
})
# Les désignations posées à l’étape « Lavage » (etapes.py) : la nourrice dans
# son coffret sur le Pignon technique, puis les lignes et les buses.
NOURRICE = frozenset({
    "Coffret de la nourrice", "Arrivée de la nourrice",
    "Réducteur de pression", "Manomètre", "Nourrice", "Vanne à bille motorisée", "Robinet de purge",
})
LAVAGE = frozenset({
    "Raccord de la vanne", "Support des lignes", "Ligne de lavage", "Coude de la ligne",
    "Té de la buse", "Adaptateur PA-8S", "Buse 8 VAN", "Bouchon de la ligne",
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
    x_racleur: float  # la face de la lame des racleurs côté bande
    z_racleur: float  # leur bas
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
            x_racleur=pl.x_lame, z_racleur=pl.axe - LAME[1],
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
        au-dessus des bacs de la bande."""
        y0, y1 = self.racleurs[k]
        return (*self.x_grille, y0, y1)

    def dessous_grille(self, x: float) -> float:
        """Le dessous des grilles au droit de x : GRILLE_JEU sous l’évacuation au
        bout haut, puis la pente vers l’extérieur."""
        x1 = self.x_grille[1]
        haut = self.z_chassis - EVACUATION_DESSOUS - GRILLE_JEU - GRILLE_EPAISSEUR
        return haut - (x1 - x) * math.tan(math.radians(PENTE_GRILLE))

    @property
    def hauteur_deflecteur(self) -> float:
        """La plus grande qui tienne sous la lame du racleur."""
        return (self.z_racleur - DEFLECTEUR_JEU - DEFLECTEUR - GRILLE_EPAISSEUR
                - self.dessous_grille(self.x_racleur))

    def deflecteurs(self, k: int) -> tuple[tuple[float, float, int], ...]:
        """(y0, y1, sens) de ce qu’aucun bac de la bande k ne couvre : `sens` 1 au bord
        côté façade (le pan descend vers l’arrière), -1 au bord côté arrière, 0 entre
        deux bacs (deux pans)."""
        return _deflecteurs(*self.racleurs[k], self.bacs[k])

    @property
    def x_collecteur(self) -> tuple[float, float]:
        """Sous toute la grille hors des bacs : de leur bout au bout haut."""
        return self.x_bacs[1] + COLLECTEUR_RECUL, self.x_grille[1] + COLLECTEUR_HAUT

    @property
    def y_collecteur(self) -> tuple[float, float]:
        """L’auge, sans ses pattes : 10 mm au-delà des grilles."""
        return self.racleurs[0][0] - 10, self.racleurs[-1][1] + 10

    @property
    def z_collecteur(self) -> tuple[float, float]:
        return self.dessus_bras, self.dessous_grille(self.x_collecteur[0]) - COLLECTEUR_JEU

    @property
    def bras_du_collecteur(self) -> tuple[float, float]:
        """L’axe des deux bras où se vissent ses pattes : le premier au-delà de
        chaque bout."""
        axes = [(a + b) / 2 for a, b in self.bras]
        y0, y1 = self.y_collecteur
        return max(y for y in axes if y < y0), min(y for y in axes if y > y1)

    @property
    def vanne(self) -> tuple[float, float]:
        """(x, y) de la vanne 3 voies sous le collecteur : au milieu de
        l’intervalle entre deux bras le plus proche du milieu du collecteur (ses
        raccords et ses drains partent de part et d’autre, ticket #51), et assez
        loin des bacs pour que les drains ne les touchent pas."""
        y0, y1 = self.y_collecteur
        milieux = [(a1 + b0) / 2 for (_, a1), (b0, _) in zip(self.bras, self.bras[1:])
                   if b0 - a1 >= 2 * RACCORDS_DRAIN[-1] and y0 < (a1 + b0) / 2 < y1]
        if not milieux:
            raise ValueError("la vanne 3 voies et ses raccords ne tiennent entre aucun des bras "
                             "de la console")
        return (self.x_collecteur[0] + DRAIN_DIAMETRE / 2 + 5,
                min(milieux, key=lambda y: (round(abs(y - (y0 + y1) / 2), 3), y)))

    @property
    def z_vanne(self) -> float:
        """L’axe de ses deux sorties."""
        return self.dessus_bras - VANNE_3V[2] - VANNE_3V[0] / 2

    @property
    def z_drain(self) -> float:
        """L’axe des drains à leur départ, sous celui de la vanne : la réduction
        est excentrée vers le bas, aucune eau n’y reste."""
        return self.z_vanne - REDUCTION[4]


def _deflecteurs(r0, r1, bacs) -> tuple[tuple[float, float, int], ...]:
    d = DEFLECTEUR_DANS_LE_BAC
    places = []
    # Au bord, la bande s’arrête BANDE_RETRAIT avant le racleur : rien n’y tombe.
    if bacs[0][0] + d > r0 + BANDE_RETRAIT:
        places.append((r0, bacs[0][0] + d, 1))
    places += [(a1 - d, b0 + d, 0) for (_, a1), (b0, _) in zip(bacs, bacs[1:])]
    if bacs[-1][1] - d < r1 - BANDE_RETRAIT:
        places.append((bacs[-1][1] - d, r1, -1))
    return tuple(tuple(round(v, 3) for v in p) for p in places)


def _pan(place) -> float:
    """La largeur d’un pan du déflecteur : entière au bord, la moitié entre deux bacs."""
    y0, y1, sens = place
    return (y1 - y0) / (1 if sens else 2)


def _places_des_bacs(r0: float, r1: float,
                     bras: tuple[tuple[float, float], ...]) -> tuple[tuple[float, float], ...]:
    """(y0, y1) des bacs d’une bande, sous son racleur (r0, r1) : autant qu’il en
    tient entre les bras, placés pour que le plus large des déflecteurs, donc le
    moins raide, soit le plus étroit possible."""
    largeur, pas = BAC_FIENTES[1], BAC_FIENTES[1] + BAC_JEU
    deborde = CAPOT_JEU[1] + CAPOT  # au-delà du racleur, la place de la jupe du capot
    rangees = []  # par intervalle entre deux bras : les départs possibles de sa rangée
    for (_, a), (b, _) in zip(bras, bras[1:]):
        y0, y1 = max(a + JEU_BRAS, r0 - deborde), min(b - JEU_BRAS, r1 + deborde)
        n = math.floor((y1 - y0 + BAC_JEU) / pas + 1e-9)
        if n < 1:
            continue
        jeu = y1 - y0 - (n * pas - BAC_JEU)
        crans = max(1, round(jeu / 5))
        rangees.append([tuple((y0 + jeu * c / crans + j * pas, y0 + jeu * c / crans + j * pas + largeur)
                              for j in range(n)) for c in range(crans + 1)])
    if not rangees:
        raise ValueError(f"aucun bac à fientes ne tient sous le racleur ({r0:.0f} à {r1:.0f}) "
                         "entre les bras de la console")

    def cout(choix):
        bacs = tuple(b for rangee in choix for b in rangee)
        pans = [round(_pan(p), 1) for p in _deflecteurs(r0, r1, bacs)] or [0.0]
        ecart = abs(sum(bacs[0] + bacs[-1]) - 2 * (r0 + r1)) if len(bacs) > 1 else 0.0
        return max(pans), round(sum(pans), 1), round(ecart, 1)

    meilleur = min(itertools.product(*rangees), key=cout)
    return tuple((round(a, 3), round(b, 3)) for rangee in meilleur for a, b in rangee)


def forme_deflecteur(co: Console, place) -> Part.Shape:
    """Un déflecteur sur sa grille, du bord bas de celle-ci jusque sous la lame."""
    y0, y1, sens = place
    largeur = _pan(place)
    h = min(largeur * math.tan(math.radians(DEFLECTEUR_PENTE)), co.hauteur_deflecteur)
    if math.degrees(math.atan2(h, largeur)) < PENTE_GRILLE:
        raise ValueError(f"un déflecteur de {largeur:.0f} mm serait moins raide que la grille : les "
                         "bacs à fientes laissent trop de place à côté d’eux")
    pied, e = DEFLECTEUR_PIED, DEFLECTEUR
    ligne = {1: [(y0, h), (y1, 0), (y1 + pied, 0)], -1: [(y0 - pied, 0), (y0, 0), (y1, h)],
             0: [(y0 - pied, 0), (y0, 0), ((y0 + y1) / 2, h), (y1, 0), (y1 + pied, 0)]}[sens]
    xa, xb = co.x_grille[0], co.x_racleur
    za, zb = (co.dessous_grille(x) + GRILLE_EPAISSEUR for x in (xa, xb))
    contour = ligne + [(y, z + e) for y, z in reversed(ligne)]
    points = [V(xa, y, za + z) for y, z in contour]
    return Part.Face(Part.makePolygon(points + points[:1])).extrude(V(xb - xa, 0, zb - za))


def _bac_ouvert(x0, x1, y0, y1, z0, z1, paroi, fond=None) -> Part.Shape:
    return _boite(x0, x1, y0, y1, z0, z1).cut(
        _boite(x0 + paroi, x1 - paroi, y0 + paroi, y1 - paroi,
               z0 + (paroi if fond is None else fond), z1 + 1))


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
            retrait = BERCEAU_EQUERRE[2]
            pieces.ajouter(GROUPE_BACS, "Traverse de berceau", ACIER, TRAVERSE_SECTION,
                           yb - ya - 2 * retrait,
                           _boite(xt, xt + TRAVERSE, ya + retrait, yb - retrait, zt - TRAVERSE, zt))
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
                           _bac_ouvert(x0, x1, y0, y1, z0, z1, *BAC_PAROI), lieu)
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
        for place in co.deflecteurs(k):
            pieces.ajouter(GROUPE_BACS, "Déflecteur de grille", TOLE,
                           f"Tôle galvanisée pliée, {'un pan' if place[2] else 'deux pans'} sur "
                           f"{round(place[1] - place[0])}",
                           (co.x_racleur - x0) / math.cos(math.radians(PENTE_GRILLE)),
                           forme_deflecteur(co, place), lieu)
    # Le collecteur, commun aux bandes, posé sur les bras sous toute la partie
    # des grilles qui n’est pas au-dessus des bacs ; une chaussette pend sous
    # chaque grille, sous la chute du racleur, au droit de l’évacuation.
    xc0, xc1 = co.x_collecteur
    paroi = COLLECTEUR_PAROI
    yc0, yc1 = co.y_collecteur
    zc0, zc1 = co.z_collecteur
    xv, yv = co.vanne
    bonde = Part.makeCylinder(VANNE_3V_ENTREE, paroi + 2, V(xv, yv, zc0 - 1))
    pieces.ajouter(GROUPE_BACS, "Collecteur d’eau filtrée", PEHD,
                   f"Auge PEHD {round(xc1 - xc0)}×{round(zc1 - zc0)}, sortie Ø40", yc1 - yc0,
                   _bac_ouvert(xc0, xc1, yc0, yc1, zc0, zc1, paroi).cut(bonde)
                   .fuse(_pattes_du_collecteur(co)).removeSplitter())
    diametre, longueur = CHAUSSETTE
    xs = co.x_bas - CHAUSSETTE_DEPUIS
    for k in range(len(co.bacs)):
        y = co.evacuations[k]
        z1 = co.dessous_grille(xs - diametre / 2)
        pieces.ajouter(GROUPE_BACS, "Chaussette filtrante", NYLON, f"Ø{diametre}, 200 µm", longueur,
                       Part.makeCylinder(diametre / 2, longueur, V(xs, y, z1 - longueur)),
                       f"bande {k + 1}")
    _vanne_3_voies(co, (xv, yv, zc0), pieces)


def _pattes_du_collecteur(co: Console) -> list[Part.Shape]:
    """Le fond prolongé, à chaque bout, jusque sur le bras voisin."""
    xc = sum(co.x_collecteur) / 2
    demi, depasse = COLLECTEUR_PATTE[0] / 2, COLLECTEUR_PATTE[1]
    (y0, y1), (a, b) = co.y_collecteur, co.bras_du_collecteur
    return [_boite(xc - demi, xc + demi, ya, yb, co.dessus_bras, co.dessus_bras + COLLECTEUR_PAROI)
            for ya, yb in ((a - depasse, y0 + 1), (y1 - 1, b + depasse))]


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
    for parc, sens in (("Parc A", -1), ("Parc B", 1)):
        pieces.ajouter(GROUPE_BACS, "Drain d’épandage", DRAIN, f"Drain annelé perforé Ø{DRAIN_DIAMETRE}",
                       co.longueur_drain_mm, _depart_de_drain(x, y, sens, co.z_drain), parc)


def _depart_de_drain(x, y, sens, z) -> Part.Shape:
    """Le début d’un drain : droit dans son manchon, puis il descend en courbe et
    passe sous le bras suivant."""
    debut, bout = RACCORDS_DRAIN[-2:]
    rayon, droit = DRAIN_DIAMETRE / 2, bout - debut
    vers = V(0, sens, 0)
    tube = Part.makeCylinder(rayon, droit, V(x, y + sens * debut, z), vers)
    cercle = Part.Face(Part.Wire(Part.makeCircle(rayon, V(x, y + sens * bout, z), vers)))
    angle = math.degrees((DRAIN_DESSIN - droit) / DRAIN_COURBE)
    courbe = cercle.revolve(V(x, y + sens * bout, z - DRAIN_COURBE), V(-sens, 0, 0), angle)
    return tube.fuse(courbe).removeSplitter()


@dataclass(frozen=True)
class Nourrice:
    """Les cotes de la nourrice et de son coffret (mm), dans l’angle arrière du
    Pignon technique : le coffret debout contre son bardage, son fond vers la
    façade, sa porte vers l’arrière de l’Abri (y croissants)."""

    coffret: tuple[float, float, float, float, float, float]  # x0, x1, y0, y1, z0, z1
    x: float  # milieu du coffret, entre les deux départs
    y: float
    z: float  # axe du té égal et du coude des départs : l’axe de la nourrice

    @staticmethod
    def depuis(p: Parametres, co: Console) -> Nourrice:
        larg, prof, haut = COFFRET_NOURRICE
        x1 = -abri.EXT - COFFRET_MUR
        # Au-delà du dernier Bac de rétention (sa rive arrière), au-dessus du
        # plancher : rien du Tapis ne passe là.
        y0 = co.racleurs[-1][1] + RIVE[0] + COFFRET_JEU
        z0 = co.phe + COFFRET_DESSOUS
        return Nourrice(
            coffret=(x1 - larg, x1, y0, y0 + prof, z0, z0 + haut),
            x=x1 - larg / 2,
            y=y0 + COFFRET_PAROI + COFFRET_PLAQUE + NOURRICE_AXE,
            z=z0 + NOURRICE_Z,
        )

    @property
    def dessous(self) -> float:
        return self.coffret[4]

    @property
    def x_colonne(self) -> float:
        """La colonne (réducteur, tés) est sous le départ de la façade."""
        return self.x + VANNES_X["façade"]

    def vannes(self) -> dict[str, tuple[float, float, float]]:
        """Par mur (façade, arrière), le haut de la sortie de la vanne de sa zone."""
        return {mur: (self.x + dx, self.y, self.z + VANNE_SORTIE)
                for mur, dx in VANNES_X.items()}

    def cables(self) -> list[tuple[float, float]]:
        """(x, y) des deux trous du dessous où passent les câbles."""
        _, flanc, pas, dos = COFFRET_CABLES
        return [(self.coffret[0] + flanc + k * pas, self.coffret[2] + dos) for k in range(2)]

    def arrivee(self) -> list[tuple[float, float, float]]:
        """Le chemin de l’arrivée : en attente sous le coffret, droit par son fond
        jusqu’au réducteur."""
        return [(self.x_colonne, self.y, self.dessous - ARRIVEE_ATTENTE),
                (self.x_colonne, self.y, self.dessous + REDUCTEUR_Z[0])]


def troncons(chemin, depart: float, arrivee: float) -> list[tuple]:
    """Les tubes à couper le long d’un chemin, d’une butée à l’autre : à chaque angle,
    celle d’un coude ; aux deux bouts, à `depart` et `arrivee` mm du point (vers
    l’intérieur du chemin ; négatif, au-delà)."""
    coude = COUDE[1] - EMBOITEMENT
    fin = len(chemin) - 2
    return [(_vers(a, b, depart if k == 0 else coude), _vers(b, a, arrivee if k == fin else coude))
            for k, (a, b) in enumerate(zip(chemin, chemin[1:]))]


def _coudes(chemin, designation: str, zone: str, pieces: Collecte) -> None:
    diametre, bras = COUDE
    for avant, coin, apres in zip(chemin, chemin[1:], chemin[2:]):
        coude = Part.makeSphere(diametre / 2, V(*coin)).fuse(
            [_cylindre(coin, _vers(coin, avant, bras), diametre),
             _cylindre(coin, _vers(coin, apres, bras), diametre)]).removeSplitter()
        pieces.ajouter(GROUPE_LAVAGE, designation, RACCORD_PE, "Coude à compression PE 25",
                       2 * bras, coude, zone)


def _places(visible: float, pas: float) -> list[float]:
    """Des appuis à égale distance, au plus `pas`, sur la longueur visible d’un tube."""
    if visible < COLLIER_MINIMUM:
        return []
    combien = math.ceil(visible / pas - 1e-9)
    return [visible * (k + 0.5) / combien for k in range(combien)]


def colliers(pieces: list[Piece]) -> list[tuple]:
    """(point de l’axe, sens vers le mur, nom du tube ou du support) de chaque collier
    des lignes : dedans, contre le mur que le tube longe ; dehors, sur les supports."""
    places = []
    for p in pieces:
        b = p.forme.BoundBox
        if p.designation == "Support des lignes":
            places += [((x, b.YMax + LIGNE_RECUL, b.Center.z + SUPPORT_COLLIER), (0.0, -1.0, 0.0), p.nom)
                       for x in _x_des_lignes(b.XMin)]
        if p.designation != "Ligne de lavage" or b.XMin < 0:
            continue
        axe = max(range(3), key=lambda k: (b.XLength, b.YLength, b.ZLength)[k])
        long_ = (b.XLength, b.YLength, b.ZLength)[axe]
        if axe == 0:
            vers = (0.0, -1.0, 0.0) if " façade " in p.nom else (0.0, 1.0, 0.0)
        else:
            vers = (-1.0, 0.0, 0.0)
        for s in _places(long_ - 2 * EMBOITEMENT, COLLIER_PAS):
            point = [b.Center.x, b.Center.y, b.Center.z]
            point[axe] = (b.XMin, b.YMin, b.ZMin)[axe] + EMBOITEMENT + s
            places.append((tuple(point), vers, p.nom))
    return places


def _x_des_lignes(x_support: float) -> list[float]:
    """x des deux montées, depuis le bout d’un support : ils sont au milieu du coffret."""
    milieu = x_support + SUPPORT[0] - COFFRET_MUR - COFFRET_NOURRICE[0] / 2
    return [milieu + dx for dx in VANNES_X.values()]


def _longueur(chemin) -> float:
    return sum((V(*b) - V(*a)).Length for a, b in zip(chemin, chemin[1:]))


def parties_de_la_nourrice(nr: Nourrice) -> dict[str, Part.Shape]:
    """Les raccords vissés l’un dans l’autre, dans l’ordre du montage : la colonne de
    tés, 3 mm de mamelon entre deux, puis le tube de 60 et le coude du second départ."""
    xc, y, z = nr.x_colonne, nr.y, nr.z
    x2 = nr.x + VANNES_X["arrière"]
    z0, rayon, depart = nr.dessous, NOURRICE_TUBE / 2, NOURRICE_DEPART
    demi, branche = TE_REDUIT[0] / 2, TE_REDUIT[1]

    def debout(r, za, zb, x=xc):
        return Part.makeCylinder(r, zb - za, V(x, y, za))

    def vers_le_second(r, xa, xb):
        return Part.makeCylinder(r, xa - xb, V(xa, y, z), V(-1, 0, 0))

    zm, zp, filet = z0 + MANOMETRE_Z, z0 + PURGE_Z, MAMELON_TUBE / 2
    return {
        "té du manomètre": debout(rayon, zm - demi, zm + demi).fuse(
            Part.makeCylinder(13, branche, V(xc, y, zm), V(0, 1, 0))),
        "té de la purge": debout(rayon, zp - demi, zp + demi).fuse(
            Part.makeCylinder(13, branche, V(xc, y, zp), V(-1, 0, 0))),
        "té égal": debout(rayon, z - depart, z + depart).fuse(vers_le_second(rayon, xc, xc - depart)),
        "mamelons": Part.makeCompound([debout(filet, h - MAMELON, h) for h in
                                       (zm - demi, zp - demi, z - depart)]),
        "tube de 60": vers_le_second(filet, xc - depart, x2 + depart),
        "coude": debout(rayon, z, z + depart, x2).fuse(
            [vers_le_second(rayon, x2 + depart, x2), Part.makeSphere(rayon, V(x2, y, z))]),
    }


def _nourrice(nr: Nourrice, reglage: float, pieces: Collecte) -> None:
    x0, x1, cy0, cy1, z0, z1 = nr.coffret
    larg, prof, haut = COFFRET_NOURRICE
    e = COFFRET_PAROI
    xc, y, z = nr.x_colonne, nr.y, nr.z
    # Le coffret : une boîte de plaques collées, son fond doublé, percée en
    # dessous pour l’arrivée et au-dessus pour chaque ligne, par un presse-étoupe.
    caisse = _boite(x0, x1, cy0, cy1, z0, z1).cut(
        _boite(x0 + e, x1 - e, cy0 + e, cy1 - e, z0 + e, z1 - e))
    plaque = _boite(x0 + e, x1 - e, cy0 + e, cy0 + e + COFFRET_PLAQUE, z0 + e, z1 - e)
    trous = [Part.makeCylinder(PRESSE_ETOUPE / 2, 3 * e, V(xv, yv, z1 - 2 * e))
             for xv, yv, _ in nr.vannes().values()]
    trous.append(Part.makeCylinder(PRESSE_ETOUPE / 2, 3 * e, V(xc, y, z0 - e)))
    trous += [Part.makeCylinder(COFFRET_CABLES[0] / 2, 3 * e, V(xt, yt, z0 - e)) for xt, yt in nr.cables()]
    coffret = caisse.fuse(plaque).removeSplitter().cut(trous)
    pieces.ajouter(GROUPE_LAVAGE, "Coffret de la nourrice", COFFRET_MATIERE,
                   f"Plaques de PVC 10 mm, {haut}×{larg}×{prof} hors tout", haut, coffret)

    def debout(diametre, za, zb, x=xc):
        return Part.makeCylinder(diametre / 2, zb - za, V(x, y, za))

    def vers_la_porte(diametre, ya, yb, zc):
        return Part.makeCylinder(diametre / 2, yb - ya, V(xc, y + ya, zc), V(0, 1, 0))

    # L’arrivée entre par le fond du coffret ; dessous, elle est en attente, bouchée,
    # jusqu’à ce que le coffret technique l’alimente (choix-coffret).
    a, b = nr.arrivee()
    b = (*b[:2], b[2] - (RACCORD[1] - EMBOITEMENT))
    pieces.ajouter(GROUPE_LAVAGE, "Arrivée de la nourrice", PE, "Tube PE 25",
                   _longueur((a, b)), _cylindre(a, b, LIGNE))
    za, zb = (z0 + h for h in REDUCTEUR_Z)
    bouton, encombrement = REDUCTEUR_CORPS
    reducteur = debout(40, za, zb).fuse(
        vers_la_porte(bouton, 0, encombrement - bouton / 2, (za + zb) / 2)).removeSplitter()
    pieces.ajouter(GROUPE_LAVAGE, "Réducteur de pression", LAITON,
                   f"3/4″, réglé à {reglage:.1f} bar".replace(".", ","), zb - za, reducteur)
    # La nourrice : la colonne de tés sur le réducteur, puis le mamelon et le
    # coude du second départ.
    branche, zm, zp = TE_REDUIT[1], z0 + MANOMETRE_Z, z0 + PURGE_Z
    parties = list(parties_de_la_nourrice(nr).values())
    pieces.ajouter(GROUPE_LAVAGE, "Nourrice", LAITON, "Raccords laiton 3/4″, 2 départs",
                   z + NOURRICE_DEPART - zb + NOURRICE_ENTRAXE, parties[0].fuse(parties[1:]).removeSplitter())
    pieces.ajouter(GROUPE_LAVAGE, "Manomètre", MANOMETRE, "0–6 bar, Ø63", 63,
                   vers_la_porte(14, branche, 60, zm).fuse(
                       vers_la_porte(63, 60, 90, zm)).removeSplitter())
    largeur, longueur, hauteur = VANNE_CORPS
    mx, mz, my = VANNE_MOTEUR
    for mur, dx in VANNES_X.items():
        xv, zv = nr.x + dx, z + VANNE_SORTIE - longueur
        corps = _boite(xv - largeur / 2, xv + largeur / 2, y - VANNE_PIED,
                       y - VANNE_PIED + hauteur, zv, zv + longueur)
        milieu, y_m = zv + longueur / 2, y - VANNE_PIED + hauteur
        moteur = _boite(xv - mx / 2, xv + mx / 2, y_m, y_m + my, milieu - mz / 2, milieu + mz / 2)
        mamelon = debout(26, zv - MAMELON, zv, xv)
        pieces.ajouter(GROUPE_LAVAGE, "Vanne à bille motorisée", VANNE, "Corps 3/4″ et servomoteur 24 V",
                       longueur, corps.fuse([moteur, mamelon]).removeSplitter(), f"zone {mur}")
    # La purge, au point bas de la nourrice, sa manette vers la porte.
    long_p, visse, corps_p, manette = PURGE
    xp = xc - branche
    purge = Part.makeCylinder(corps_p / 2, long_p - visse, V(xp, y, zp), V(-1, 0, 0)).fuse(
        _boite(xp - 25, xp - 5, y, y + manette, zp - 5, zp + 5)).removeSplitter()
    pieces.ajouter(GROUPE_LAVAGE, "Robinet de purge", LAITON, "1/2″, à boisseau sphérique",
                   long_p, purge)


def _cylindre(a, b, diametre) -> Part.Shape:
    va, vb = V(*a), V(*b)
    return Part.makeCylinder(diametre / 2, (vb - va).Length, va, vb - va)


def _vers(a, b, longueur):
    """Le point à `longueur` de a, vers b."""
    d = V(*b) - V(*a)
    d.normalize()
    p = V(*a) + d * longueur
    return p.x, p.y, p.z


def _boite_coffret(nr: Nourrice, porte: bool) -> Part.Shape:
    """Où est le couvercle (porte), ou tout ce qui est devant le corps du coffret."""
    x0, x1, _, y1, z0, z1 = nr.coffret
    recul = COFFRET_PORTE + (0 if porte else COFFRET_JOINT)
    return _boite(x0 - 1, x1 + 1, y1 - recul, y1 + 1, z0 - 1, z1 + 1)


def corps_du_coffret(nr: Nourrice, coffret: Part.Shape) -> Part.Shape:
    """Le coffret sans sa porte : on voit ses organes et sa plaque de montage."""
    return coffret.cut(_boite_coffret(nr, False))


def broche_des_charnieres(nr: Nourrice) -> tuple[float, float]:
    """(x, y) de l’axe des charnières : au milieu du joint, flanc côté pignon."""
    return nr.coffret[1], nr.coffret[3] - COFFRET_PORTE - COFFRET_JOINT / 2


def porte_du_coffret(nr: Nourrice, coffret: Part.Shape, ouverte: bool = False) -> Part.Shape:
    """Le couvercle, fermé, ou ouvert d’un quart de tour vers l’arrière."""
    porte = coffret.common(_boite_coffret(nr, True))
    if ouverte:
        x, y = broche_des_charnieres(nr)
        porte.rotate(V(x, y, 0), V(0, 0, 1), -90)
    return porte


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

    def tubes(self) -> list[tuple]:
        """Chaque tube à couper, de butée à butée : un entre deux coudes, puis, le
        long du mur, un entre deux tés (ils coupent la ligne, ticket #52)."""
        *avant, (a, b) = troncons(self.chemin, -EMBOITEMENT, -EMBOITEMENT)
        te = TE_BUSE[1] / 2 - EMBOITEMENT
        bouts = [a[0], *(x + s * te for x in self.buses for s in (-1, 1)), b[0]]
        return avant + [((x0, a[1], a[2]), (x1, a[1], a[2])) for x0, x1 in zip(bouts[::2], bouts[1::2])]


def _supports(nr: Nourrice, pieces: Collecte) -> None:
    """Dehors, derrière les deux montées, de quoi poser leurs colliers."""
    largeur, epaisseur, hauteur = SUPPORT
    y1 = nr.y - LIGNE_RECUL
    for dz in SUPPORT_Z:
        z = nr.coffret[5] + dz
        pieces.ajouter(GROUPE_LAVAGE, "Support des lignes", CONTREPLAQUE, f"15 mm, largeur {hauteur}", largeur,
                       _boite(-abri.EXT - largeur, -abri.EXT, y1 - epaisseur, y1, z - hauteur / 2, z + hauteur / 2))


def _ligne(ligne: Ligne, mur: str, vanne, pieces: Collecte) -> None:
    zone = f"zone {mur}"
    x_v, y_v, z_v = vanne
    chemin, y_mur, z_mur = ligne.chemin, ligne.y_mur, ligne.z_mur
    corps, longueur, branche, sous_axe = TE_BUSE
    x_fin = chemin[-1][0]

    pieces.ajouter(GROUPE_LAVAGE, "Raccord de la vanne", RACCORD_PE,
                   "Raccord à compression PE 25 × ¾″ mâle", RACCORD[1],
                   Part.makeCylinder(RACCORD[0] / 2, RACCORD[1], V(x_v, y_v, z_v)), zone)
    for a, b in ligne.tubes():
        pieces.ajouter(GROUPE_LAVAGE, "Ligne de lavage", PE, "Tube PE 25", (V(*b) - V(*a)).Length,
                       _cylindre(a, b, LIGNE), zone)
    _coudes(chemin, "Coude de la ligne", zone, pieces)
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
    _appuis(p, pl, pieces)
    for k, (y0, y1) in enumerate(pl.bandes, 1):
        lieu = f"bande {k}"
        _bac(pl, y0, y1, co.evacuations[k - 1], lieu, pieces)
        _tapis(pl, y0, y1, lieu, pieces)
    _commun(pl, pieces)
    _bacs_a_fientes(co, pieces)
    _filtre(co, pieces)
    nr = Nourrice.depuis(p, co)
    _nourrice(nr, hydraulique(p).reglage, pieces)
    _supports(nr, pieces)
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
