# Feuille de route de dev

Rien n’est construit physiquement avant que les portes et le nettoyage automatiques soient développés et validés : les portes dans leur propre dépôt, [Thyra](https://github.com/Argos-Domotique/thyra), le nettoyage sur le banc d’essai. Objectif : les poules emménagent au printemps 2027. Contexte et décisions : [`docs/contexte.md`](../../contexte.md).

## Déjà livré

- **plans-abri-preau** — Plans de l’abri et du préau ([#1](https://github.com/Argos-Domotique/alektor/issues/1), [spec](../../specs/plans-abri-preau.md)) : un modèle FreeCAD piloté par un seul fichier de paramètres régénère la vue 3D (`.glb` téléchargeable, sélection d’une pièce, matériaux réels, quincaillerie dessinée, étapes de montage, légende des couleurs, Réservations masquables), les plans A3 cotés (dont DP2, DP3 et DP4 de la déclaration préalable) et la liste des pièces chiffrée avec son catalogue de quincaillerie ; tous les automatismes futurs y sont réservés, et la CI vérifie les livrables publiés sur la documentation. Premier relevé : ≈ 12 400 € TTC, au-dessus de la cible. Sans Release.

## Ensuite : Intégrer la porte Thyra dans les plans

**État.** Bloquée : il reste **thyra/conception-porte** (1 sur 2).

**Nom.** `choix-portes`

**Type.** documentation

**N° prévu.** Aucun (pas de Release).

**Objectif.** Le propriétaire voit ses vraies portes dans les plans et dans le prix : la porte automatique Thyra, conçue comme un produit à part entière dans son propre dépôt (mécanique, électronique, boîtier, matériaux, API), est dessinée pour de vrai à la place des Réservations de la porte abri → préau et des trappes vers le Parc A et le Parc B, et entre dans la liste des pièces chiffrée. La façade suit la porte (la fenêtre est remontée si la porte ouverte la masque) ; la place de deux antennes RFID, une de chaque côté de chaque passage, reste réservée.

**Bloquée par.**

- **plans-abri-preau** — les Réservations à remplacer sont dans les plans de l’abri et du préau.
- **thyra/conception-porte** — la porte, ses cotes, ses pièces et son API sont conçues dans le dépôt Thyra.

**Hors périmètre.**

- La conception de la porte, son programme et son essai physique → dépôt Thyra.
- Les règles du poulailler qui commandent les portes → `portes-automatiques`.
- L’alimentation et le câblage des portes depuis le coffret → `choix-coffret`.
- Le lecteur RFID et la logique d’entrée et de sortie des poules → *Suivi individuel par bague RFID* (Plus tard).

## Prochaine : Choisir le tapis et le lavage et les dessiner dans les plans

**État.** Ouvrable.

**Nom.** `choix-nettoyage`

**Type.** documentation

**N° prévu.** Aucun (pas de Release).

**Objectif.** Le propriétaire choisit le matériel du nettoyage en connaissance de cause : un comparatif de ce qui existe déjà pour le tapis à fientes, le racleur, le moteur du tapis, le bac à fientes, les bacs de rétention, le filtre, le départ d’épandage, les buses de lavage et les électrovannes (dimensions, matériaux, alimentation, entretien, prix, où les acheter) mène à un choix. Chaque élément choisi est dessiné pour de vrai dans la vue 3D et les plans, à la place de sa Réservation, et entre dans la liste des pièces chiffrée.

**Bloquée par.**

- **plans-abri-preau** — les Réservations à remplacer sont dans les plans de l’abri et du préau.

**Hors périmètre.**

- Le programme de nettoyage → `nettoyage-automatique`.
- L’essai physique du tapis et du lavage → `banc-essai`.
- Le coffret et le câblage → `choix-coffret`.

## Ensuite : Choisir le coffret technique et le câblage et les dessiner

**État.** Bloquée : il reste **choix-nettoyage**.

**Nom.** `choix-coffret`

**Type.** documentation

**N° prévu.** Aucun (pas de Release).

**Objectif.** Le propriétaire sait quel coffret technique, quelle alimentation et quels câbles commander : à partir du matériel de nettoyage choisi et des besoins publiés par les portes Thyra (alimentation 12 V, liaison avec le boîtier), un comparatif mène au choix du coffret, de son contenu (alimentation, protections, place du boîtier de commande) et des gaines eau, 230 V et signaux. Le coffret et les gaines sont dessinés pour de vrai dans la vue 3D et les plans, à la place de leurs Réservations, et entrent dans la liste des pièces chiffrée.

**Bloquée par.**

- **choix-nettoyage** — ce que le coffret alimente et commande dépend du tapis et du lavage choisis.

**À trancher au grilling.** Les besoins des portes Thyra (consommation, liaison filaire ou sans fil) s’ils ne sont pas encore publiés par son dépôt.

**Hors périmètre.**

- Le programme du boîtier → `portes-automatiques` et `nettoyage-automatique`.

## Ensuite : Guide de montage par bloc

**État.** Bloquée : il reste **choix-nettoyage** (1 sur 2).

**Nom.** `guide-montage`

**Type.** documentation

**N° prévu.** Aucun (pas de Release).

**Objectif.** Le propriétaire construit le poulailler bloc par bloc en suivant un guide détaillé, à la manière d’une notice de meuble en kit. Chaque bloc a son guide : pieux et châssis, lisses et plancher, ossature, isolation, bardage, toit, préau, accès, et les blocs du nettoyage (tapis et bacs de rétention, console et bacs à fientes, lavage). Chaque bloc se découpe en sous-étapes, chacune avec ses consignes techniques (quelles pièces, quelle quincaillerie, quel outil, dans quel ordre, quel réglage), une vue 3D zoomée sur l’assemblage concerné et des repères numérotés qui renvoient à la liste des pièces. Les guides de bloc se fusionnent dans le guide complet de montage ; l’ordre entre les blocs dit lequel attend lequel, donc quelles parties se montent en parallèle (par exemple la console et ses bacs à fientes pendant l’ossature).

**Bloquée par.**

- **plans-abri-preau** — le guide se construit sur le modèle détaillé, ses pièces et ses étapes de montage.
- **choix-nettoyage** — les guides des blocs du nettoyage montent son matériel réel (tapis, bacs de rétention, console, bacs à fientes sur glissières, lavage).

**Hors périmètre.**

- Les blocs des portes et du coffret → leurs versions de choix les ajoutent au guide, puis `mise-en-service`.
- Le guide de la maternité et des parcs → `plans-maternite-parcs`.
- Cocher ce qui est monté et suivre l’avancement → `suivi-chantier`.

## Ensuite : Suivre l’avancement du chantier

**État.** Bloquée : il reste **guide-montage**.

**Nom.** `suivi-chantier`

**Type.** mineure

**N° prévu.** **0.1.0**

**Objectif.** Le propriétaire coche dans le guide complet chaque sous-étape montée ; le guide montre ce qui est fait, ce qui reste et ce qui peut démarrer maintenant, en parallèle de ce qui est en cours, et la vue 3D n’affiche que ce qui est déjà monté. L’avancement est gardé dans un fichier versionné du dépôt : partagé entre ceux qui construisent et relu plus tard.

**Bloquée par.**

- **guide-montage** — on coche les sous-étapes du guide complet et on lit son ordre entre les blocs.

**Hors périmètre.**

- Les dates, durées et le planning du chantier → Plus tard.
- Cocher depuis un téléphone sans commit → Plus tard.

## Ensuite : Banc d’essai du nettoyage

**État.** Bloquée : il reste **choix-nettoyage** et **choix-coffret**.

**Nom.** `banc-essai`

**Type.** analyse

**N° prévu.** Aucun (pas de Release).

**Objectif.** Avant de construire, une maquette à l’échelle 1 dans le hangar prouve que les produits choisis tiennent : une portion de tapis à fientes avec son moteur et son racleur, une électrovanne et une buse de trempage, branchées sur le coffret choisi. Le propriétaire commande en confiance, et les plans sont corrigés si la maquette le demande.

**Bloquée par.**

- **choix-nettoyage** — le tapis, le racleur, l’électrovanne et la buse à essayer sont choisis et dessinés dans les plans.
- **choix-coffret** — la maquette se branche sur le coffret et l’alimentation choisis.

**Hors périmètre.**

- Le choix des produits → `choix-nettoyage` et `choix-coffret`.
- L’essai des portes → dépôt Thyra.
- Le programme de nettoyage → `nettoyage-automatique`.

## Ensuite : Portes automatiques

**État.** Bloquée : il reste **choix-portes**, **choix-coffret** et **thyra/firmware-porte**.

**Nom.** `portes-automatiques`

**Type.** mineure

**N° prévu.** **0.2.0**

**Objectif.** Les trois portes (abri → préau, préau → parc A, préau → parc B) s’ouvrent et se ferment seules : l’abri se ferme à la tombée de la nuit et s’ouvre au lever du jour, les parcs s’ouvrent en alternance une semaine sur deux, et un mode confinement garde les poules dans l’abri et le préau. Les règles vivent dans le boîtier du poulailler, qui commande les portes Thyra par leur API, et s’appliquent même sans ArgOS ; une porte bloquée est signalée.

**Bloquée par.**

- **choix-portes** — les portes Thyra et leur API ne sont pas encore dans les plans du poulailler.
- **choix-coffret** — le boîtier qui porte les règles et l’alimentation des portes ne sont pas encore choisis.
- **thyra/firmware-porte** — la porte ne répond pas encore à son API.

**Hors périmètre.**

- Voir et modifier les portes depuis ArgOS → *Le poulailler dans ArgOS* (Plus tard).

## Ensuite : Nettoyage automatique

**État.** Bloquée : il reste **banc-essai**.

**Nom.** `nettoyage-automatique`

**Type.** mineure

**N° prévu.** **0.3.0**

**Objectif.** L’abri se nettoie sans intervention : chaque matin, le tapis avance et vide les fientes dans le bac extérieur ; chaque semaine, quand les poules sont dehors, un trempage puis un rinçage par zones décolle ce qui reste, et l’eau filtrée part vers le parc au repos. Un nettoyage qui échoue (tapis bloqué, pas d’eau) est signalé.

**Bloquée par.**

- **banc-essai** — le moteur du tapis, le racleur et les électrovannes ne sont pas encore validés.

**Hors périmètre.**

- L’arrosage du parc au repos et la brumisation → Plus tard.
- Le grand nettoyage annuel des caillebotis, qui reste manuel.

## Ensuite : Mise en service du poulailler

**État.** Bloquée : il reste **portes-automatiques**, **nettoyage-automatique** et **guide-montage**.

**Nom.** `mise-en-service`

**Type.** majeure

**N° prévu.** **1.0.0**

**Objectif.** Les poules quittent le hangar : l’abri et le préau sont construits d’après les plans, les portes et le nettoyage automatiques y sont installés et fonctionnent, et le hangar est libéré. La déclaration préalable a été déposée avec les plans.

**Bloquée par.**

- **portes-automatiques** — sans portes automatiques, rien n’est construit.
- **nettoyage-automatique** — sans nettoyage automatique, rien n’est construit.
- **guide-montage** — l’abri et le préau se construisent en suivant le guide de montage.

**À trancher au grilling.** La cote PHE retenue pour la hauteur du plancher, l’ordre du chantier, la clôture provisoire tant que les parcs ne sont pas faits.

**Hors périmètre.**

- Les modules de maternité et les parcs définitifs → `plans-maternite-parcs`.

## Ensuite : Plans de la maternité et des parcs

**État.** Ouvrable.

**Nom.** `plans-maternite-parcs`

**Type.** documentation

**N° prévu.** Aucun (pas de Release).

**Objectif.** Le propriétaire a les plans, la liste des pièces et le prix des trois modules de maternité accolés au préau et des deux parcs (grillage, poteaux, jupe anti-renard, portillons), ajustés à l’emplacement réel.

**Bloquée par.**

- **plans-abri-preau** — la maternité et les parcs se raccordent au préau.

**Hors périmètre.**

- L’arrosage automatique des parcs → Plus tard.

## Ensuite : Inventaire des poules et des coqs

**État.** Ouvrable.

**Nom.** `inventaire-volailles`

**Type.** mineure

**N° prévu.** **1.1.0**

**Objectif.** Le propriétaire suit son troupeau dans un espace dédié : chaque poule et chaque coq a une fiche (nom ou numéro, race, date de naissance ou d’arrivée, origine, mère, sortie et motif), le troupeau se lit d’un coup d’œil (effectif, âges, coqs par poule) et les naissances de la maternité s’y enregistrent.

**Bloquée par.** Aucune.

**À trancher au grilling.** Où vit cet espace (le poulailler lui-même ou ArgOS), et comment une fiche est reliée plus tard à une bague RFID.

**Hors périmètre.**

- La ponte par poule, la localisation (quel parc) et les bagues RFID → Plus tard.

## Ensuite : Rendu photoréaliste de la vue 3D

**État.** Ouvrable.

**Nom.** `rendu-realiste`

**Type.** documentation

**N° prévu.** Aucun (pas de Release).

**Objectif.** Le propriétaire voit à quoi l’abri et le préau ressembleront vraiment : la vue 3D passe d’un rendu schématique à un rendu photoréaliste (veinage du bois, tôle, grillage, polycarbonate, éclairage d’ambiance, sol réaliste), sans perdre la sélection des pièces, les cases ni les étapes de montage.

**Bloquée par.**

- **plans-abri-preau** — le rendu habille la vue 3D du modèle détaillé.

**Hors périmètre.**

- Une visite animée ou une vidéo du poulailler.

## Plus tard (pas encore planifié)

### Le poulailler dans ArgOS

Voir l’état du poulailler (portes, nettoyage, alertes) dans ArgOS, puis modifier ses règles depuis ArgOS. Attend le contrat « comment ArgOS parle à un appareil », qui se décide dans la feuille de route d’ArgOS.

### Comptage des œufs et statistiques

Compter chaque jour les œufs qui arrivent au point de ramassage, et suivre la ponte dans le temps (par jour, par mois, par saison). Commencera par choisir le produit réel parmi ce qui existe et le dessiner dans les plans à la place de sa Réservation, avant le programme.

### Suivi individuel par bague RFID

Savoir quelle poule est dans quel parc ou dans l’abri, et quelle poule pond (lecteurs aux trappes et sous les nids), relié à l’inventaire. Commencera par choisir le produit réel parmi ce qui existe et le dessiner dans les plans à la place de sa Réservation, avant le programme.

### Aération automatique

Ouvrir et fermer le volet de la ventilation haute et le châssis des fenêtres selon la température, pour rafraîchir l’abri l’été et le garder sain l’hiver. Commencera par choisir le produit réel parmi ce qui existe et réserver sa place dans les plans, avant le programme.

### Mesure du grain

Peser les trois mangeoires et prévenir avant qu’elles soient vides.

### Compteurs d’eau

Mesurer l’eau de l’abreuvoir, du lavage, de l’arrosage et de la brumisation ; une baisse de la consommation des poules est signalée.

### Arrosage automatique du parc au repos

Arroser le parc qui se repose, en reprenant l’eau de lavage filtrée.

### Brumisation contre la chaleur

Rafraîchir l’abri et le préau pendant les fortes chaleurs.

### Éclairage d’hiver

Compléter la lumière du jour en hiver pour soutenir la ponte. Commencera par choisir le produit réel parmi ce qui existe et le dessiner dans les plans à la place de sa Réservation, avant le programme.

### Ramassage automatique des œufs

Amener les œufs jusqu’à un point de collecte sans intervention. Commencera par choisir le produit réel parmi ce qui existe et le dessiner dans les plans à la place de sa Réservation, avant le programme.

### Câble chauffant des pipettes

Garder l’eau des pipettes du préau hors gel en hiver. Commencera par choisir le produit réel parmi ce qui existe et le dessiner dans les plans à la place de sa Réservation, avant le programme.
