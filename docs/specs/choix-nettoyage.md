# Choisir le tapis et le lavage et les dessiner dans les plans

Nom : `choix-nettoyage`
Type : documentation (pas de Release)

## Problème

Les plans de l’abri et du préau réservent la place du nettoyage automatique (tapis, racleurs, moteur, bacs de rétention, bac à fientes, filtre, départ d’épandage, buses) par des volumes colorés, sans mécanisme choisi. Le propriétaire ne peut ni commander ce matériel, ni savoir ce qu’il coûte, ni vérifier qu’il tient dans le plénum de 29 cm et sur la console du pignon technique. Il ne voit pas non plus comment les fientes et l’eau circulent, alors que tout doit descendre vers la console sans pompe et rester au-dessus de la PHE.

## Solution

Une comparaison de ce qui se vend mène au choix de chaque élément du nettoyage ; chaque élément choisi est dessiné pour de vrai dans la vue 3D et les plans, à la place de sa Réservation, et chiffré dans la liste des pièces. Le site de documentation montre en plus une animation du cycle complet de nettoyage et de drainage.

Le nettoyage est un **sous-ensemble autonome** : un module « Nettoyage » dans le modèle, une section à lui dans la liste chiffrée, et ses contraintes écrites (place disponible, alimentation, capteurs). Il pourra être sorti plus tard dans son propre dépôt-produit, comme la porte (Thyra), sans tout refaire.

### Le matériel choisi

Choix du grilling du 11 décembre 2026, après une étude de marché (sources sur la page « Matériel du nettoyage »). Revus après les tests humains du 11 décembre 2026 (#33) : nourrice sortie de la console, chemin de l’eau par le dessus de la bande, bacs à fientes en tiroirs. Revus encore après la relecture du site du 11 décembre 2026 : bacs de rétention vidés au point bas, chaque élément du lavage visible seul, coffret de la nourrice ouvrable, page du matériel illustrée, aperçus des plans, identité du site, et guide de montage détaillé du nettoyage dans cette version.

- **Tapis** : aucun kit ne se vend pour un petit élevage ; il est assemblé à partir de pièces du commerce. Une **boucle sans fin** par bande (2 bandes de 1,34 m), en polypropylène de 1 mm soudée en usine, tendue entre deux rouleaux en tube galvanisé de 60 à 76 mm de diamètre (ils tiennent dans les ≈ 10 cm que le Bac de rétention laisse sous le haut des lisses d’appui ; le plénum reste de 29 cm). Paliers inox ou thermoplastique, tendeur à vis côté intérieur ; le rouleau extérieur est commun aux deux bandes et entraîné par le moteur. L’enrouleur en va-et-vient (moteur de volet roulant) est écarté : non éprouvé, bande qui déborde, durée de marche courte (ADR 0004).
- **Moteur** : motoréducteur à vis sans fin ~~DOGA~~ CMRV040 (ticket #49) 24 V, 8,4 A, ≈ 25 N·m (besoin calculé : 15 à 25 N·m avec une marge de 3 pour les fientes collées et le gel), ~~10 à~~ 30 tr/min, sous un capot qui l’abrite de la pluie, moins d’une minute de marche par jour. Le nettoyage est en **24 V** (moteur et vannes), les portes Thyra en 12 V : le coffret fournira les deux (`choix-coffret`).
- **Détection** : un **capteur de rotation** (aimant et détecteur) sur le rouleau du fond voit un tapis bloqué ou qui patine ; le courant du moteur complète.
- **Racleurs** : un par bande, lame en polyuréthane ou EPDM bridée sur une cornière ~~galvanisée~~ inox articulée (ticket #49), qui passe derrière la lame (relecture du 13 décembre 2026), plaquée par deux ressorts. Le racleur fait tomber ce que porte la bande (fientes chaque jour, eau et résidus au lavage) **sur la grille filtrante**, pas directement dans un bac à fientes.
- **Bacs de rétention** : un par bande, **membrane EPDM 1,14 mm** sur un fond en contreplaqué extérieur, porté sur toute sa surface par des tasseaux taillés à la pente de 2 % (un bac plein, filtre bouché, pèse ≈ 270 kg : les tubes du châssis à 1,5 m ne suffisent pas). ~~Un **trop-plein** déverse vers le filtre~~ (l’eau sous son seuil restait et croupissait : odeur, moustiques) → une **évacuation au point bas, sans seuil**, toujours ouverte, déverse vers le filtre : le bac se vide entièrement et ne garde jamais d’eau. Le bac de rétention est une **sécurité** : il recueille ce qui goutte des bords de la bande et du brin du retour, et une fuite ; l’eau du lavage, elle, reste sur la bande (une bande pleine ne laisse pas passer l’eau). La tôle inox pliée reste une évolution possible.
- **Bac à fientes** : **~~quatre~~ six bacs plastique norme Europe 600 × 400 × 120 mm** (~~220 mm~~ : ils dépassaient le bout bas de la grille, ticket #36), ~~deux~~ trois sous chaque bande (relecture du 13 décembre 2026 : deux ne couvraient pas la largeur de la grille), avec des **déflecteurs** devant les jours entre bacs, sous le bout bas de la grille, sous un **capot fixe** percé d’une fente sous ~~la sortie du tapis~~ le bout bas de la grille (pluie, rongeurs) ; un couvercle ne sert qu’au transport vers le compost. Les bacs sont **sur glissières** : ils se sortent comme des tiroirs depuis l’extérieur de la console, sans démonter le capot ; le plateau du coffret technique est rehaussé pour qu’ils passent dessous (ticket #37).
- **Filtre** : une **grille inclinée en inox perforé** (0,5 à 1 mm) par bande, sous le racleur et sous ~~le trop-plein~~ l’évacuation au point bas du Bac de rétention ; l’eau la traverse, les solides glissent dans le bac à fientes ; une chaussette en nylon sous la sortie fait la finition. La grille est pentue de **≈ 30 à 35°**, pour que des fientes collantes y glissent aussi à sec ; la bonne pente se confirme au `banc-essai`.
- **Départ d’épandage** : un **drain agricole annelé perforé Ø 80 par parc** (25 m chacun, longueur en paramètre), aiguillé par une **vanne 3 voies motorisée** vers le parc au repos (semaine paire ou impaire). Le tuyau poreux est exclu (il demande 0,5 bar, la gravité en donne ≈ 0,1). Les plans dessinent le départ jusqu’au bord de la console : l’emplacement des parcs n’est pas fixé.
- **Lavage** : **8 buses Rain Bird 8 VAN** réglées en demi-cercle (1,0 à 2,1 bar, optimum 2,1 bar ; 4,5 L/min à 2,1 bar), sur adaptateur PA-8S et té, aux 8 places réservées (4 en façade, 4 à l’arrière), sur des **lignes en polyéthylène 25 mm** le long des murs. Depuis la nourrice, les deux lignes ~~**longent l’angle extérieur de l’abri** et~~ entrent ~~par le passage des gaines~~ dans l’Abri par le chemin le plus court depuis le coffret du pignon technique. **2 zones** lavées l’une après l’autre : façade, puis arrière. La bande **avance pendant le lavage** : l’eau et ce que les buses décollent partent avec elle jusqu’au racleur.
- **Nourrice** (rampe de distribution) **hors de la console**, dans un **petit coffret étanche** ~~fixé sur une face libre extérieure du préau, du côté du pignon technique~~ → fixé **sur le mur du pignon technique de l’Abri**, à côté de la console, au-dessus de la PHE, à la place **la plus accessible** : on l’ouvre debout depuis le sol, hors de l’enclos, sans se pencher au-dessus de la console ni des bacs, manomètre lisible et vannes et purge à hauteur de main ; les lignes entrent dans l’Abri par le chemin le plus court (relecture du 11 décembre 2026). La place retenue est **l’angle arrière du pignon**, un coffret étroit et debout, porte tournée vers l’arrière de l’Abri, qui ne dépasse pas de la face du préau ; avec une PHE haute, il reste au-dessus d’elle et un marchepied est à prévoir (choix du propriétaire, ticket #47) ; la console ne garde que le tapis, les bacs, le filtre, le départ d’épandage et le coffret technique. Dans l’ordre : arrivée ~~depuis le coffret technique~~ laissée en attente, bouchée, sous le coffret jusqu’à `choix-coffret` (relecture du 13 décembre 2026), **réducteur de pression réglé à ≈ 2,4 bar**, **manomètre**, ~~deux vannes…, robinet de purge~~ **robinet de purge** au point bas de la nourrice (vidange avant le gel), puis **deux vannes à bille motorisées 24 V** ~~« 5 fils »~~ (une par zone : pas de pression minimale ; ~~contacts de position~~ corps et servomoteur vendus séparément, position rendue par un signal en tension que lit le boîtier, ticket #49) ; la nourrice est debout dans son coffret (ticket #47). Une coupure de courant laisse une vanne motorisée dans sa position : la règle « tout fermer au redémarrage » et le compteur d’eau couvrent ce risque. La vanne générale et le compteur de chaque circuit restent à `choix-coffret`.

### Pression et débit (exigence d’installation)

Pour 2,1 bar aux buses (optimum Rain Bird), une zone de 4 buses demande ≈ 18 L/min ; depuis le coffret de la nourrice sur le pignon technique, la montée aux buses de la façade (~~2,29 m~~ ~~2,08 m~~ 1,98 m, ticket #52) coûte ~~0,22~~ ~~0,20~~ 0,19 bar et la ligne en polyéthylène 25 mm (~~≈ 8,6 m~~ ≈ 7,6 m et ses coudes, toute la zone sur toute la ligne) ≈ ~~0,08~~ 0,07 bar : le réducteur se règle à **≈ 2,4 bar** (calcul du modèle, `nettoyage.hydraulique`) (à la lecture du manomètre, réglage fin sur place). Le réseau doit donner **au moins 18 L/min**. Sous ≈ 2,7 bar d’entrée, le réducteur ne régule plus : avec 2 bar d’entrée, les buses reçoivent ≈ 1,4 bar (≈ 3,8 L/min chacune), encore dans leur plage. La pression statique et le débit du réseau sont à mesurer sur place (point ouvert de `docs/contexte.md`).

### Prix

Les prix entrent dans `plans/prix.csv` au meilleur relevé disponible, datés, avec leur type de fournisseur (« sur devis » quand c’est le cas). La page « Matériel du nettoyage » dit lesquels restent à confirmer par un devis (bande soudée importée, port et douane compris ; ~~paliers ; moteur ; racleurs~~, qui ont leur prix depuis le ticket #49 ; rouleaux ; capots ; grilles et déflecteurs ; collecteur ; drain).

### Dessin

- Chaque élément est dessiné à ses vraies dimensions, simplifié comme la quincaillerie, avec un matériau réel : rien n’empêche le futur rendu photoréaliste (`rendu-realiste`). Les buses (8 VAN, PA-8S, té) sont fidèles en dimensions, en hauteur et en orientation.
- Le nettoyage dans la vue 3D, ses matériaux dans la légende des couleurs, en **trois cases** pour voir chaque bloc seul : « Tapis et bacs de rétention » (bandes, rouleaux, paliers, moteur et son capot, capteur, racleurs, fonds, membranes, tasseaux et leur appui, rives, ~~trop-pleins~~ évacuations), « Bacs à fientes et filtre » (berceau et glissières, bacs, capot, grilles et déflecteurs, chaussettes, collecteur, vanne 3 voies, drains) et « Lavage » (coffret de la nourrice, nourrice, lignes, buses). Les Réservations Tapis, Racleur, Moteur du tapis, Bac de rétention, Bac à fientes, Filtre, Départ d’épandage et Buse de lavage disparaissent ; les autres restent.
- Étapes de montage : « Plancher et plénum » devient trois étapes (lisses d’appui ; nettoyage du plénum : fonds, membranes, rouleaux, bandes, moteur, capteur ; lambourdes et caillebotis). S’ajoutent « Nettoyage sur la console » après la console et « Lavage » ~~après l’isolation et le doublage~~ une fois le préau clos, après « Grillage et filet » (ticket #35).
- Une planche A3 de détail du plénum et de la console.
- Dans la case « Lavage », chaque élément s’affiche aussi seul : coffret de la nourrice, nourrice, lignes, buses. Le coffret de la nourrice s’ouvre dans la vue 3D (porte ouverte ou paroi transparente) pour montrer le réducteur, le manomètre, les vannes et la purge.

### Animation du cycle

- Le modèle Python écrit dans le `.glb` un **scénario du nettoyage** (extras de la scène, comme les étapes) : phases dans l’ordre, chacune avec sa phrase, sa durée et ses pièces actives ; trajets des fientes (caillebotis → tapis → racleur → grille → bac à fientes) et de l’eau (buses → caillebotis → dessus de la bande → racleur → grille → solides au bac à fientes, eau par la chaussette, le collecteur et la vanne 3 voies → drain du parc au repos ; et, en secours, Bac de rétention → ~~trop-plein~~ évacuation au point bas → grille), calculés depuis la géométrie.
- Le site le joue : la bande défile, les fientes tombent sur la grille puis dans les bacs, les buses de la zone façade puis de la zone arrière s’allument pendant que la bande avance, l’eau suit son trajet. Bouton « Animer le nettoyage » dans la vue 3D de la page des plans ; la page « Matériel du nettoyage » ouvre la même vue sur l’animation. Commandes : lecture et pause, curseur par phase, semaine paire ou impaire, vitesse ; temps compressé. Pendant l’animation, la caméra se place sur le pignon technique, murs, bardage, toit et caillebotis deviennent transparents, les Réservations restantes sont masquées.
- C’est une illustration du principe, pas le programme du boîtier ; ni portes, ni arrosage, ni brumisation.

### Guide de montage du nettoyage

- Un guide détaillé, à la manière d’une notice de meuble en kit, pour quelqu’un qui n’y connaît rien, un par bloc : « Tapis et bacs de rétention » (convoyeur : rouleaux, paliers, tendeur, bande, moteur, capteur ; racleur ; bacs de rétention), « Bacs à fientes et filtre » (berceau, glissières, bacs, capot, grilles, chaussettes, collecteur, vanne 3 voies, drains) et « Lavage » (coffret de la nourrice et ses organes, lignes, buses).
- Chaque objet est décomposé en ses pièces ; chaque sous-étape dit quelles pièces, quelle quincaillerie, quel outil, dans quel ordre et quel réglage, avec une vue 3D zoomée sur l’assemblage concerné et ~~des repères numérotés qui renvoient à la liste des pièces~~ → des numéros qui renvoient aux cotes de pose écrites dans l’image, et sous elle une carte par pièce avec sa référence dans la liste (format de Thyra, demande du propriétaire du 13 décembre 2026).
- Les guides du nettoyage sont écrits pour être fusionnés ensuite dans le guide complet de la construction (`guide-montage`).

### Documentation

- Page « Matériel du nettoyage » sur le site : tableaux comparatifs par élément (dimensions, matériaux, alimentation, entretien, prix, où acheter, sources), choix et raisons, exigence de pression et de débit, animation.
- Sur la page « Matériel du nettoyage », chaque pièce retenue a une **image** (un rendu de la pièce tiré du modèle 3D, pas une photo de vendeur), une phrase qui dit **à quoi elle sert**, et un lien vers une **fiche produit** où l’on voit ce qu’on achète (pas un catalogue PDF ni une recherche de place de marché). Un **lexique illustré** explique les termes qu’un débutant ne connaît pas (palier à bande, tendeur, racleur, réducteur, té à compression…).
- Page des plans : un **aperçu** de chaque planche PDF (image cliquable qui ouvre le PDF) à la place de la liste de liens ; la section « Régénérer » quitte la page pour `plans/README.md`, qui la porte déjà.
- Le site a son **logo et son favicon Alektor** ; les couleurs du thème ne portent plus le nom d’un autre projet.
- `docs/contexte.md` porte les décisions ; ADR 0004 pour le principe du tapis ; glossaire : Nourrice, Racleur, Scénario du nettoyage.

## User stories

1. En tant que propriétaire, je lis pour chaque élément du nettoyage ce qui existe, ce qui a été choisi et pourquoi, avec les prix et où acheter.
2. En tant que propriétaire, je vois dans la vue 3D le vrai tapis, ses rouleaux, son moteur et ses racleurs dans le plénum, et les vrais bacs de rétention sous lui ; je peux afficher ce bloc seul.
3. En tant que propriétaire, je vois sur la console les bacs à fientes sur leurs glissières, la grille filtrante et l’aiguillage vers les deux drains, et je peux afficher ce bloc seul ; je sors un bac à fientes comme un tiroir.
4. En tant que propriétaire, je vois les buses à leur vraie place, avec leurs lignes depuis la nourrice.
5. En tant que propriétaire, je lis le prix de tout ce matériel dans la liste des pièces chiffrée, et ce qui reste à confirmer par un devis.
6. En tant que propriétaire, j’imprime une planche A3 du plénum et de la console.
7. En tant que propriétaire, je suis le montage du nettoyage dans les étapes du chantier.
8. En tant que propriétaire, je regarde une animation du cycle : avance du tapis, chute des fientes, lavage par zones, écoulement de l’eau jusqu’au drain du parc au repos selon la semaine.
9. En tant que propriétaire, je sais quelle pression et quel débit mon réseau doit donner, et comment régler le réducteur.
10. En tant que propriétaire, je vois la nourrice avec son réducteur, son manomètre et ses vannes dans son coffret ~~sur le préau~~ sur le mur du pignon technique, où je l’ouvre debout sans gêne, et les lignes jusqu’aux buses.
11. En tant que propriétaire, je comprends par où passe l’eau du lavage : sur la bande, au racleur, sur la grille.
12. En tant que propriétaire, je sais qu’aucune eau ne stagne dans les bacs de rétention.
13. En tant que propriétaire, je vois chaque élément du lavage seul et l’intérieur du coffret de la nourrice.
14. En tant que propriétaire, je vois à quoi ressemble chaque pièce, à quoi elle sert, et la fiche du produit que j’achète.
15. En tant que propriétaire, je parcours les planches en aperçu sur la page des plans.
16. En tant que propriétaire, je monte chaque bloc du nettoyage en suivant un guide pas à pas, sans connaissance préalable.

## Implémentation et tests

- Module `plans/alektor/nettoyage.py` (sous-ensemble autonome) ; les Réservations remplacées sortent de `reservations.py` ; prix dans `plans/prix.csv` ; étapes dans `etapes.py` ; scénario écrit par l’export dans les extras du `.glb`, comparé par `comparer_livrables.py`.
- Tests pytest sous `freecadcmd`, pour plusieurs jeux de paramètres (plancher 0,80 et 1,80 m, 20 et 40 poules) : le tapis, ses rouleaux et le Bac de rétention tiennent dans le plénum ; aucune pièce du nettoyage ne chevauche la structure ni une Réservation restante ; tout ce qui craint l’eau est au-dessus de la PHE ; chaque trajet d’eau du scénario **descend sans jamais remonter** jusqu’au drain (aucune pompe) ; **aucun trajet ne traverse une pièce pleine** (la bande en premier) ; l’évacuation d’un bac de rétention est à son point bas, sans seuil ; le trajet du lavage passe par le dessus de la bande et le racleur ; tout trajet de fientes et d’eau passe par une grille ; un bac à fientes sort de ses glissières sans toucher le capot, les bras ni une autre pièce ; la nourrice n’est plus sur la console ; son coffret est sur le mur du pignon technique, au-dessus de la PHE, sa porte dégagée devant un espace où l’on se tient debout hors de l’enclos ; chaque trajet de fientes finit dans un bac à fientes ; chaque buse et chaque vanne apparaît dans sa phase ; plus aucune Réservation du nettoyage ; chaque pièce du nettoyage a un prix.
- Côté site : la logique « à tel instant, où en est le cycle » vit dans un module sans three.js, vérifié par le typecheck ; le rendu de l’animation est vérifié par les tests humains (captures). Pas de nouvelle suite de tests pour le site.
- Contrôle CI : régénération et comparaison avec les livrables commités.

## Hors périmètre

- Le programme du nettoyage (horaires, enchaînement réel, alertes) → `nettoyage-automatique`.
- ~~Le montage détaillé de chaque bloc (sous-étapes, vues par étape, guide complet, montage en parallèle, avancement) → `guide-montage`.~~ → Les guides des blocs du nettoyage sont dans cette version ; les guides des autres blocs, leur fusion dans le guide complet, le montage en parallèle et l’avancement restent à `guide-montage`.
- L’essai physique du tapis et du lavage → `banc-essai`.
- Le coffret, l’alimentation 24 V et 12 V, le câblage, les vannes générales et les compteurs de circuit → `choix-coffret`.
- Le tracé des drains sur les parcs → `plans-maternite-parcs`.
- L’arrosage du parc au repos et la brumisation → Plus tard.
- Les portes → dépôt Thyra et `choix-portes`.
- Un dépôt-produit pour le tapis : possible plus tard, pas dans cette version.

## Changements apportés aux versions antérieures

| Version | Élément | Avant | Après | À annoter |
| --- | --- | --- | --- | --- |
| plans-abri-preau | Réservations du nettoyage | Volumes nommés sans mécanisme choisi (tapis, racleurs, moteur, bacs de rétention, bac à fientes, filtre, départ d’épandage, buses) | Matériel réel dessiné et chiffré, en trois groupes : « Tapis et bacs de rétention », « Bacs à fientes et filtre », « Lavage » | #1, #6 |
| plans-abri-preau | Étapes de montage | « Plancher et plénum » en une étape | Lisses d’appui, nettoyage du plénum, lambourdes et caillebotis ; plus « Nettoyage sur la console » et « Lavage » | #1, #15 |
