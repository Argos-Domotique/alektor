# Plans de l’abri et du préau

Nom : `plans-abri-preau`
Type : documentation (pas de Release)

## Problème

Le propriétaire veut sortir ses 30 poules et 2 coqs du hangar et construire lui-même un abri et un préau sur un terrain en zone rouge d’un PPRi. Il ne dessine pas : il lui faut des plans cotés, la liste des pièces avec leurs longueurs de découpe, la quincaillerie, les outils et le prix, pour chiffrer, déposer la déclaration préalable et construire. Tout ce qui sera automatisé plus tard (portes, tapis, lavage, coffret, capteurs) doit avoir sa place dès les plans, pour ne rien démonter le jour où on l’ajoute.

## Solution

Un modèle FreeCAD écrit en Python, piloté par un seul fichier de paramètres, régénère tout : une vue 3D à faire tourner sur la documentation, des plans PDF A3 cotés et une liste des pièces chiffrée. Les emplacements des automatismes futurs y sont des **Réservations** : des volumes nommés, sans mécanisme choisi.

### Paramètres

Un seul fichier : nombre de poules (30), densité (3,3 poules/m²), hauteur du plancher (0,80 m, de 0,80 à 1,80 m), pente du toit de l’abri (15°) et du préau (8°), débord des toits (30 cm), dimensions du préau (4 × 4 m ; la profondeur est un minimum, le préau s’allonge si la rampe des poules n’y tient pas), nombre de bandes de tapis (2). La taille de l’abri se déduit du nombre de poules et de la densité, arrondie au module des panneaux (3 × 3 m par défaut) ; elle grandit d’un module si le plancher intérieur dépasse le plafond de 4 poules/m² (paramètre `densite_max`, ADR 0003). Une valeur hors des limites du PPRi (plancher hors 0,80–1,80 m) est refusée avec un message clair.

### Structure

- Châssis acier galvanisé sur pieux vissés : aucune fosse, aucune dalle, aucun remblai.
- Dimensionnement selon les règles de l’art, hypothèses écrites (neige, vent, charge du plancher), sans note de calcul certifiée ; les plans le disent. Le nombre et la longueur des pieux sont à confirmer par le fournisseur selon le sol.

### Abri

- Ossature bois boulonnée sur le châssis. Au moins 2,00 m sous le point bas du toit.
- Toit monopente à 15°, pente vers l’arrière (à l’opposé du préau), débord de 30 cm, en panneaux sandwich bac acier + 40 mm de PIR : opaque et isolé (voir l’ADR « Toit de l’abri opaque et isolé »).
- Murs, de l’intérieur vers l’extérieur : lames PVC alvéolaire lisses et lavables (angles fermés par des profils étanches), ossature avec 30 mm de XPS entre les montants, lame d’air ventilée, bardage bois.
- Lumière : fenêtres grillagées en façade, surface d’au moins 1/10 du plancher, éclairant les nids sans éblouir les perchoirs.
- Ventilation : entrées basses sous le plancher (l’air traverse le caillebotis), sorties hautes sous le point haut du toit avec volet réglable à la main ; grillage soudé de 13 mm partout ; section ≈ 0,1 m² par 10 poules (paramètre).
- Intérieur : sol en caillebotis plastique en panneaux amovibles ; perchoirs 2 × 3 m étagés à 50 et 80 cm au-dessus du caillebotis, sur la moitié arrière, au-dessus du tapis ; 6 nids roulants sur le mur latéral, gouttière des œufs qui sort côté pignon technique ; couloir de circulation de 80 cm.
- Plénum, entre le châssis et le caillebotis (29 cm) : tapis à fientes en 2 bandes parallèles sous toute la surface (1,34 m dans un abri de 3 m, entre les lisses d’appui qui portent les lambourdes), même arbre, un racleur par bande (emprise réservée), sortant par le pignon technique. Sous le tapis, un **Bac de rétention** étanche en pente de 2 % vers le pignon technique recueille l’eau du lavage et la mène au filtre sans pompe. Le dessous de l’abri reste sec : ombre et bain de poussière.
- Accès du propriétaire : porte de service 0,80 × 1,90 m côté préau, escalier de meunier démontable avec palier de 1 × 1 m, nombre de marches calculé depuis la hauteur du plancher.
- **Rampe** des poules : 40 cm de large, pente ≤ 30°, tasseaux tous les 15 cm, garde-corps grillagés de 30 cm, palier de 60 × 60 cm tous les 1,20 m de hauteur, droite et face à la porte automatique.

### Préau

- Poteaux bois sur pieux vissés, 2,10 m libres sous le point bas, toit séparé de celui de l’abri en polycarbonate alvéolaire opale 16 mm sur toute la surface. Sa pente est propre au préau (8° par défaut, paramètre) : à 15° il masquait les sorties d’air hautes de l’abri (voir l’ADR « Pente propre au toit du préau »).
- Côtés en grillage soudé de 1,80 m, filet entre le grillage et le toit, jupe anti-renard posée à plat.
- Deux trappes automatiques (réservées) vers le Parc A et le Parc B, un portillon d’homme.
- Le grillage enveloppe aussi le dessous de l’abri : environ 25 m² de confinement.

### Pignon technique

Sur un pignon de l’abri, hors de l’enclos, au-dessus de la PHE, sur une console du châssis : coffret technique, bac à fientes (sortie du racleur), filtre de l’eau de lavage (solides au compost), départ du tuyau d’épandage vers le parc au repos, sortie de la gouttière des œufs.

### Réservations

Volumes nommés, colorés, masquables dans la vue 3D, et tableau de leurs cotes : porte abri → préau, trappes préau → Parc A et Parc B, tapis et racleurs, moteur du tapis, buses de lavage, bac de rétention, filtre, bac à fientes, coffret technique, gaines (eau, 230 V, signaux), lecteurs RFID (trappes et nids), gouttière des œufs et point de comptage, câble chauffant des pipettes, éclairage d’hiver. Aucun mécanisme n’est choisi (→ `banc-essai`).

### Livrables

- Vue 3D glTF sur la documentation, à faire tourner, réservations affichables ou masquables.
- Plans PDF A3 (FreeCAD TechDraw) : vue d’ensemble, élévations, plan du châssis et des pieux, détails ; pour la déclaration préalable, façades, coupe cotée (plancher, PHE et marge de 30 cm) et plan de masse générique sans parcelle. Le plan de situation et le plan de masse sur la parcelle réelle se font **hors du dépôt** (dépôt public).
- Liste des pièces en CSV et en tableau sur la documentation : débit (pièces et longueurs de découpe), quincaillerie, outils, prix. Les prix viennent d’une table tenue à la main et versionnée (référence, prix unitaire, date du relevé, type de fournisseur) ; aucune récupération automatique ; le total affiche la date du relevé le plus ancien.

### Modèle détaillé

Ajouté après les premiers tests humains (#9) : la vue 3D lisible comme un schéma ne laissait pas voir chaque pièce, les portes des parcs se perdaient dans le grillage. Priorité : comprendre et vérifier, puis construire avec, puis montrer.

- **Format** : la vue 3D passe au `.glb` (glTF binaire), toujours déterministe et contrôlé par la CI, téléchargeable depuis la page (« Télécharger le modèle 3D (.glb) ») pour l’ouvrir dans un logiciel 3D. Pas de fichier FreeCAD ni STEP livré : ils se datent et casseraient le contrôle CI.
- **Sélection d’une pièce** : un clic met la pièce en surbrillance et affiche son nom, sa désignation, sa section, son matériau, sa longueur de découpe et sa quantité (« 1 des 6 identiques »), portés par le modèle (`extras` de chaque nœud). Pas de prix par pièce : il se calcule par référence d’achat.
- **Matériaux** : une couleur et un aspect par matériau réel (résineux classe 3 et 4, douglas, acier galvanisé, CTBX, PVC, polycarbonate, aluminium…), sans texture image ; seule exception, le grillage et le filet en texture de maille transparente.
- **Quincaillerie** : la quincaillerie structurelle visible (platines et boulons des pieux, pieds de poteau, sabots, équerres, étriers, gonds, loquets) est dessinée simplifiée dans la vue d’ensemble, à sa place ; les vis n’y figurent pas. Pour une référence dessinée, le chiffrage compte les objets placés (une seule source) ; les autres gardent leurs règles de calcul.
- **Catalogue de quincaillerie** : chaque référence de quincaillerie, vis comprises, a un modèle 3D détaillé et une fiche (quantité, prix, conditionnement, sous-ensembles où elle sert), ouverts par « Voir en 3D » dans le tableau Quincaillerie ou depuis le panneau d’une pièce.
- **Étapes de montage** : un curseur ajoute les pièces dans l’ordre du chantier (pieux, châssis, plancher, ossature, bardage, toit, préau, accès…), avec une phrase et la liste des pièces de l’étape. Pas de vue éclatée.
- **Rendu** : ombres portées, lumière d’environnement, sol herbeux, bouton de capture d’écran. Pas de photo-réalisme poussé.

### Lisibilité

Ajouté après le second passage des tests humains (#9) : les blocs colorés des Réservations ne disaient pas ce qu’ils représentaient, ils encombraient les étapes de montage dès la première, et la page était trop dense pour s’y retrouver.

- **Légende** : à côté de la vue 3D, une légende repliable donne la couleur de chaque Réservation (ce qu’elle réserve) et de chaque matériau des pièces ; elle se lit dans le modèle, pas dans une liste recopiée.
- **Réservations masquées par défaut** : la case Réservations est décochée à l’ouverture de la vue ; on la coche pour voir la place des automatismes futurs.
- **Page aérée** : la page des plans est découpée en intertitres courts et listes brèves ; les explications longues (ce qui est modélisé, Réservations, régénération) se replient.

### Génération

Un script `freecadcmd` régénère tous les livrables en local ; les livrables sont commités pour que la documentation se publie sans FreeCAD. La CI relance le script (FreeCAD installé dans le runner) et échoue si les livrables commités ne correspondent plus au modèle.

## User stories

1. En tant que propriétaire, je change le nombre de poules ou la hauteur du plancher et je relance un seul script pour obtenir des plans, une vue 3D et une liste des pièces à jour.
2. En tant que propriétaire, je fais tourner l’abri et le préau en 3D sur la documentation, et j’affiche ou masque les emplacements des automatismes futurs.
3. En tant que propriétaire, j’imprime des plans A3 cotés pour construire le châssis, l’abri et le préau.
4. En tant que propriétaire, je lis la liste des pièces avec les longueurs de découpe, la quincaillerie, les outils et un prix total daté.
5. En tant que propriétaire, je joins à ma déclaration préalable les façades, la coupe avec la PHE et le plan de masse générique.
6. En tant que propriétaire, je suis prévenu si un paramètre sort des règles du PPRi.
7. En tant que propriétaire, je clique sur une pièce de la vue 3D pour savoir ce que c’est, sa section, son matériau et sa longueur de découpe.
8. En tant que propriétaire, je vois comment les pièces tiennent ensemble (quincaillerie à sa place) et je consulte chaque référence de quincaillerie en 3D avec sa quantité et son prix.
9. En tant que propriétaire, je suis les étapes de montage dans l’ordre du chantier.
10. En tant que propriétaire, je télécharge le modèle 3D pour l’ouvrir dans un logiciel, et je fais une capture d’écran lisible pour la montrer.

## Implémentation et tests

- Code Python du modèle et du script de génération dans le dépôt ; paramètres dans un seul fichier.
- Tests pytest sous `freecadcmd` : le modèle se construit pour plusieurs jeux de paramètres (plancher à 0,80 et 1,80 m, 20 et 40 poules) ; un plancher hors 0,80–1,80 m est refusé ; aucune pièce sous le niveau du sol à part les pieux ; la densité ne dépasse jamais le plafond sur le plancher intérieur ; les réservations ne chevauchent pas la structure ; la rampe respecte pente, largeur et paliers ; la liste des pièces est cohérente (quantités, débit, total).
- Contrôle CI : régénération et comparaison avec les livrables commités.

## Hors périmètre

- Les modules de maternité et les parcs → `plans-maternite-parcs`.
- Le choix des moteurs, capteurs, bande du tapis, bac et électrovannes → `banc-essai`.
- L’emplacement du compost (stock polluant, terrain en zone rouge) : ajouté aux points ouverts du contexte.
- Une note de calcul de structure certifiée.
- Le plan de situation et tout ce qui localise le terrain.
- Un guide de montage détaillé (sous-étapes, consignes techniques, vues zoomées sur chaque assemblage) → `guide-montage`.
- Un rendu photoréaliste (textures, éclairage d’ambiance) → `rendu-realiste`.
- Le choix des produits réels qui remplacent les Réservations, et leur dessin dans les plans → `choix-portes`, `choix-nettoyage` et `choix-coffret`.

## Changements apportés aux versions antérieures

Aucun.
