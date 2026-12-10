# Feuille de route de dev

Rien n’est construit physiquement avant que les portes et le nettoyage automatiques soient développés et validés sur le banc d’essai. Objectif : les poules emménagent au printemps 2027. Contexte et décisions : [`docs/contexte.md`](../../contexte.md).

## Déjà livré

## Prochaine : Plans de l’abri et du préau

**État.** Ouvrable.

**Nom.** `plans-abri-preau`

**Type.** documentation

**N° prévu.** Aucun (pas de Release).

**Objectif.** Le propriétaire a tout ce qu’il faut pour chiffrer, déclarer et construire l’abri et le préau : un modèle FreeCAD piloté par des paramètres (nombre de poules, hauteur du plancher), une vue 3D à faire tourner, des plans cotés imprimables, et la liste des pièces avec leurs longueurs de découpe, la quincaillerie, les outils et le prix. Les emplacements de tout ce qui sera automatisé plus tard (portes, tapis, buses, coffret technique, gaines, lecteurs, gouttière des œufs) sont réservés dans le modèle. Les plans sont publiés sur la documentation du projet.

**Bloquée par.** Aucune.

**À trancher au grilling.** Le choix des panneaux intérieurs lavables, la pente et le débord du toit, l’accès du propriétaire à l’abri (porte, marche, plateforme).

**Hors périmètre.**

- Les modules de maternité et les parcs → `plans-maternite-parcs`.
- Le choix des moteurs et des capteurs → `banc-essai`.

## Ensuite : Banc d’essai des portes et du nettoyage

**État.** Bloquée : il reste **plans-abri-preau**.

**Nom.** `banc-essai`

**Type.** analyse

**N° prévu.** Aucun (pas de Release).

**Objectif.** Avant de construire, une maquette à l’échelle 1 dans le hangar prouve que les mécanismes tiennent : une porte motorisée avec ses fins de course, une portion de tapis à fientes avec son moteur et son racleur, une électrovanne et une buse de trempage. Le propriétaire sait quels moteurs, capteurs et pièces commander, et les plans sont corrigés si la maquette le demande.

**Bloquée par.**

- **plans-abri-preau** — les dimensions des portes et du tapis viennent des plans.

**Hors périmètre.**

- Le logiciel qui pilote les portes → `portes-automatiques`.
- Le programme de nettoyage → `nettoyage-automatique`.

## Ensuite : Portes automatiques

**État.** Bloquée : il reste **banc-essai**.

**Nom.** `portes-automatiques`

**Type.** mineure

**N° prévu.** **0.1.0**

**Objectif.** Les trois portes (abri → préau, préau → parc A, préau → parc B) s’ouvrent et se ferment seules : l’abri se ferme à la tombée de la nuit et s’ouvre au lever du jour, les parcs s’ouvrent en alternance une semaine sur deux, et un mode confinement garde les poules dans l’abri et le préau. Les règles vivent dans le boîtier du poulailler et s’appliquent même sans ArgOS ; une porte bloquée est signalée.

**Bloquée par.**

- **banc-essai** — le moteur et les capteurs de porte ne sont pas encore choisis ni validés.

**Hors périmètre.**

- Voir et modifier les portes depuis ArgOS → *Le poulailler dans ArgOS* (Plus tard).

## Ensuite : Nettoyage automatique

**État.** Bloquée : il reste **banc-essai**.

**Nom.** `nettoyage-automatique`

**Type.** mineure

**N° prévu.** **0.2.0**

**Objectif.** L’abri se nettoie sans intervention : chaque matin, le tapis avance et vide les fientes dans le bac extérieur ; chaque semaine, quand les poules sont dehors, un trempage puis un rinçage par zones décolle ce qui reste, et l’eau filtrée part vers le parc au repos. Un nettoyage qui échoue (tapis bloqué, pas d’eau) est signalé.

**Bloquée par.**

- **banc-essai** — le moteur du tapis, le racleur et les électrovannes ne sont pas encore validés.

**Hors périmètre.**

- L’arrosage du parc au repos et la brumisation → Plus tard.
- Le grand nettoyage annuel des caillebotis, qui reste manuel.

## Ensuite : Mise en service du poulailler

**État.** Bloquée : il reste **portes-automatiques** et **nettoyage-automatique**.

**Nom.** `mise-en-service`

**Type.** majeure

**N° prévu.** **1.0.0**

**Objectif.** Les poules quittent le hangar : l’abri et le préau sont construits d’après les plans, les portes et le nettoyage automatiques y sont installés et fonctionnent, et le hangar est libéré. La déclaration préalable a été déposée avec les plans.

**Bloquée par.**

- **portes-automatiques** — sans portes automatiques, rien n’est construit.
- **nettoyage-automatique** — sans nettoyage automatique, rien n’est construit.

**À trancher au grilling.** La cote PHE retenue pour la hauteur du plancher, l’ordre du chantier, la clôture provisoire tant que les parcs ne sont pas faits.

**Hors périmètre.**

- Les modules de maternité et les parcs définitifs → `plans-maternite-parcs`.

## Ensuite : Plans de la maternité et des parcs

**État.** Bloquée : il reste **plans-abri-preau**.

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

## Plus tard (pas encore planifié)

### Le poulailler dans ArgOS

Voir l’état du poulailler (portes, nettoyage, alertes) dans ArgOS, puis modifier ses règles depuis ArgOS. Attend le contrat « comment ArgOS parle à un appareil », qui se décide dans la feuille de route d’ArgOS.

### Comptage des œufs et statistiques

Compter chaque jour les œufs qui arrivent au point de ramassage, et suivre la ponte dans le temps (par jour, par mois, par saison).

### Suivi individuel par bague RFID

Savoir quelle poule est dans quel parc ou dans l’abri, et quelle poule pond (lecteurs aux trappes et sous les nids), relié à l’inventaire.

### Mesure du grain

Peser les trois mangeoires et prévenir avant qu’elles soient vides.

### Compteurs d’eau

Mesurer l’eau de l’abreuvoir, du lavage, de l’arrosage et de la brumisation ; une baisse de la consommation des poules est signalée.

### Arrosage automatique du parc au repos

Arroser le parc qui se repose, en reprenant l’eau de lavage filtrée.

### Brumisation contre la chaleur

Rafraîchir l’abri et le préau pendant les fortes chaleurs.

### Éclairage d’hiver

Compléter la lumière du jour en hiver pour soutenir la ponte.

### Ramassage automatique des œufs

Amener les œufs jusqu’à un point de collecte sans intervention.
