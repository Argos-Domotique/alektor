# Intégrer la porte Thyra dans les plans

Nom : `choix-portes`
Type : documentation (pas de Release)

## Problème

Les plans réservent la place des trois portes automatiques (abri → préau, préau → Parc A, préau → Parc B) par des volumes colorés. Le propriétaire ne voit pas ses vraies portes, ne sait pas si elles tiennent, ni sur quoi les fixer, et leur prix manque dans la liste des pièces. La porte est maintenant conçue dans son dépôt, [Thyra](https://github.com/Argos-Domotique/thyra) (`conception-porte`, livrée le 14 décembre 2026).

## Solution

Les trois portes Thyra sont dessinées à leur place, dans la vue 3D et les plans, avec ce qui les porte ; elles entrent dans la liste des pièces chiffrée. La vue 3D montre chaque situation (nuit, confinement, jour) et une animation de deux semaines de vie du poulailler. Une planche A3 et un guide de montage disent comment les poser.

### Les portes et leur pose

Choix du grilling du 14 décembre 2026. Cotes lues dans les fiches d’intégration de Thyra (`integration-350x450.json`, `integration-400x500.json`).

- **Porte des poules** : Thyra 350 × 450, **côté intérieur de l’Abri** (les garde-corps de la Rampe bloquent le côté Préau), vantail rangé vers la porte de service : rangement à **gauche**, vu de l’intérieur.
  - Le passage est **remonté de 5 cm** au-dessus du Sol : le cadre descend 3 cm sous le passage et toucherait le caillebotis, qui doit rester amovible. La Rampe ne change pas.
  - La porte dépasse de ≈ 21 cm dans le Couloir : il garde ≈ 59 cm sur ≈ 92 cm de long, jusqu’à ≈ 71 cm de haut, et 80 cm au-dessus.
  - La **fenêtre ne bouge pas** : la porte s’arrête à ≈ 71 cm du Sol, le cadre de la fenêtre commence à 87 cm.
  - Les six trous de fixation tombent sur du bois de l’ossature ; des potelets sont ajoutés où il en manque.
- **Trappes de parc** : Thyra 400 × 500, **côté Préau**, vantail rangé vers l’Abri : rangement à **droite** pour le Parc A, à **gauche** pour le Parc B, vu du Préau. Les passages ne bougent pas.
  - Chacune se fixe sur un **cadre en ossature bois 45 × 95**, dans l’épaisseur des lisses : montants aux deux bouts et de chaque côté du passage (côté fermeture, un même montant peut servir aux deux), traverse haute et traverse basse. Il donne à la porte l’appui que sa fiche demande sur tout son pourtour et autour du passage, et remplace le petit cadre actuel. Le grillage reste côté Parc.
  - Le panneau plein en contreplaqué est écarté (choix du propriétaire). Le vantail ouvert se range donc derrière du grillage ; une plaque pourra être vissée plus tard si la pluie ou les poules gênent.
- Disparaissent : la trappe guillotine, les gonds et loquets des portes de parc (aucun volet n’y pend), les Réservations « Porte abri → préau », « Trappe préau → Parc A » et « Trappe préau → Parc B ».
- **RFID** : deux Réservations par passage, une de chaque côté, au ras du sol, du côté où la porte se ferme (10 × 30 cm), soit six au lieu de trois. Deux antennes diront plus tard le sens du passage. Celles des nids ne changent pas.

### Le dessin

- Les pièces **visibles** de Thyra (cadre, guidages, vantail et ce qu’il porte, capot, cloison, boîtier, levier, moteur) viennent de son modèle, sans l’électronique ni la visserie : sa vue complète pèse ≈ 15 Mo par porte, celle du poulailler ≈ 11 Mo.
- Elles sont une **copie figée**, commitée ici, tirée d’un **commit précis** de Thyra noté avec elle. Un script la régénère depuis un autre commit. Ni la génération des plans ni la CI ne lisent l’autre dépôt.
- La copie porte aussi la fiche d’intégration : place prise, trous, entrée du câble, masse, consommation, prix et date.
- Un groupe « Portes » dans la vue 3D, avec sa case, ses matériaux dans la légende et son étape de montage. La fiche d’une pièce mène à Thyra pour le détail.

### Le prix

- Une section « Portes » dans la liste chiffrée : **une ligne par porte**, au prix et à la date de sa fiche Thyra, électronique **câblée à la main** (≈ 784 € et 2 × ≈ 791 €, ≈ 2 365 € en tout), avec un lien vers sa liste d’achat ; puis les pièces propres au poulailler (cadres et vis). Les potelets ajoutés derrière les trous de la porte des poules sont des montants de la façade : ils sont comptés avec l’ossature, posée bien avant les portes (~~cadres, potelets, vis~~, revue du 18 décembre 2026).
- L’outillage de Thyra (≈ 274 €) est compté **une seule fois**, avec les outils.
- La documentation dit que le total est un peu surestimé (les lots et boîtes de vis servent aux trois portes), et cite les deux autres façons d’avoir les cartes : circuits nus à souder (≈ 2 500 € les trois portes, ~~≈ 2 493 €~~ : la somme des listes de Thyra fait 2 500,16 €), cartes livrées finies (≈ 2 976 €, une ligne sans prix).

### Situations et animation

- Quatre **Situations** fixes dans la vue 3D : Nuit, Confinement, Jour parc A, Jour parc B. Chacune place les trois vantaux.
- Un bouton « **Animer le poulailler** » joue **deux semaines** en boucle, ≈ 4 s par jour, ≈ 6 s le jour du lavage, sinon il serait illisible :
  - chaque matin, le jour se lève, la porte de l’Abri et celle du Parc de la semaine s’ouvrent, le Tapis avance ;
  - chaque soir, la nuit tombe et tout se ferme ;
  - une fois par semaine, le Lavage, pendant que les poules sont dehors ;
  - semaine paire, Parc A ; semaine impaire, Parc B.
- Commandes : lecture et pause, vitesse, curseur par jour, bouton « Confinement » (les parcs restent fermés), phrase de l’instant (« Semaine paire, mercredi, 8 h : le Parc A est ouvert »).
- Le déroulé est un **scénario écrit par le modèle** dans le `.glb`, comme celui du nettoyage, dont il reprend les mouvements en version courte. « Animer le nettoyage » reste tel quel.
- Heures d’exemple (lever 8 h, coucher 20 h). C’est une illustration, pas le programme du boîtier ; la page le dit.

### Documents

- Une planche A3 « **Pose des portes** » : passages, seuils, cadres des trappes, potelets, trous de fixation, entrée du câble, place prise dans le Couloir. Les autres planches suivent le modèle.
- Un guide « **Poser les portes** », au format exact de la notice de Thyra, sur le site et en PDF : préparer le passage et le support, puis fixer la porte. L’assemblage de la porte renvoie à la notice de Thyra.
- Page des plans, `docs/contexte.md`, `plans/README.md` et glossaire à jour.

## User stories

1. En tant que propriétaire, je vois mes trois vraies portes à leur place dans la vue 3D, et je peux les afficher seules.
2. En tant que propriétaire, je sais que chaque porte tient, s’ouvre et se ferme sans rien toucher.
3. En tant que propriétaire, je sais ce que la porte des poules laisse de passage dans le couloir.
4. En tant que propriétaire, je vois sur quoi se fixe chaque porte et quels bois ajouter.
5. En tant que propriétaire, je lis le prix de chaque porte et le nouveau total, et je vais à la liste d’achat de Thyra.
6. En tant que propriétaire, je connais le prix des deux autres façons d’avoir l’électronique.
7. En tant que propriétaire, je choisis une situation et je vois quelles portes sont ouvertes.
8. En tant que propriétaire, je regarde deux semaines de vie du poulailler, portes et nettoyage compris, avec ou sans confinement.
9. En tant que propriétaire, j’imprime une planche A3 cotée de la pose des portes.
10. En tant que propriétaire, je prépare les passages et je pose les portes en suivant un guide pas à pas.
11. En tant que propriétaire, je garde la place de deux antennes RFID par passage.
12. En tant que mainteneur, je mets à jour les portes depuis un nouveau commit de Thyra avec un script.

## Implémentation et tests

- Un module des portes dans `plans/alektor/`, qui place la copie figée selon le repère de la fiche (en miroir pour un rangement à gauche). Les baies, les cadres de trappe et les Réservations s’y adaptent.
- Tests pytest sous `freecadcmd`, pour plusieurs jeux de paramètres (plancher 0,80 et 1,80 m, 20 et 40 poules) :
  - vantail ouvert, fermé et à mi-course : aucune pièce d’une porte ne chevauche la structure, la quincaillerie, le nettoyage ni une Réservation ;
  - chaque trou de fixation tombe dans du bois ; l’appui demandé par la fiche est présent sur tout le pourtour ;
  - la porte des poules laisse le caillebotis amovible et s’arrête sous la fenêtre ;
  - deux Réservations RFID par passage, une de chaque côté ;
  - les Situations suivent le tableau des portes de `docs/contexte.md` ;
  - le scénario : aucune porte ouverte la nuit, jamais deux Parcs ouverts, aucun Parc ouvert en confinement, Lavage seulement de jour ;
  - le prix des portes est celui de la copie figée, l’outillage compté une fois.
- Côté site, la logique du temps vit dans un module sans three.js, vérifié par le typecheck ; le rendu est vérifié aux tests humains.
- La CI régénère et compare les livrables commités.

## Hors périmètre

- La conception, le programme et l’essai de la porte → dépôt Thyra.
- Les règles qui commandent les portes et leurs vraies heures → `portes-automatiques`.
- L’alimentation 12 V et le câblage → `choix-coffret` ; cette version cote seulement l’entrée du câble de chaque porte.
- Le lecteur RFID et des poules animées qui sortent et rentrent → *Suivi individuel par bague RFID* (Plus tard).
- Une plaque derrière le rangement des trappes → à l’usage.

## Changements apportés aux versions antérieures

| Version | Élément | Avant | Après | À annoter |
| --- | --- | --- | --- | --- |
| plans-abri-preau | Réservations des portes | Trois volumes nommés sans mécanisme choisi | Trois portes Thyra dessinées et chiffrées, groupe « Portes » | #1 |
| plans-abri-preau | Réservations RFID des passages | Une par passage | Deux par passage, une de chaque côté | #1 |
| plans-abri-preau | Porte des poules | Passage au Sol, trappe guillotine | Passage 5 cm au-dessus du Sol, porte coulissante côté intérieur | #1 |
| plans-abri-preau | Couloir | 80 cm libres sur toute la longueur | ≈ 59 cm devant la porte des poules, jusqu’à ≈ 71 cm de haut | #1 |
| plans-abri-preau | Portes de parc | Cadre en U, gonds et loquet | Cadre en ossature qui porte la trappe, sans gonds ni loquet | #1 |
