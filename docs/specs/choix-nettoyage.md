# Choisir le tapis et le lavage et les dessiner dans les plans

Nom : `choix-nettoyage`
Type : documentation (pas de Release)

## Problème

Les plans de l’abri et du préau réservent la place du nettoyage automatique (tapis, racleurs, moteur, bacs de rétention, bac à fientes, filtre, départ d’épandage, buses) par des volumes colorés, sans mécanisme choisi. Le propriétaire ne peut ni commander ce matériel, ni savoir ce qu’il coûte, ni vérifier qu’il tient dans le plénum de 29 cm et sur la console du pignon technique. Il ne voit pas non plus comment les fientes et l’eau circulent, alors que tout doit descendre vers la console sans pompe et rester au-dessus de la PHE.

## Solution

Une comparaison de ce qui se vend mène au choix de chaque élément du nettoyage ; chaque élément choisi est dessiné pour de vrai dans la vue 3D et les plans, à la place de sa Réservation, et chiffré dans la liste des pièces. Le site de documentation montre en plus une animation du cycle complet de nettoyage et de drainage.

Le nettoyage est un **sous-ensemble autonome** : un module « Nettoyage » dans le modèle, une section à lui dans la liste chiffrée, et ses contraintes écrites (place disponible, alimentation, capteurs). Il pourra être sorti plus tard dans son propre dépôt-produit, comme la porte (Thyra), sans tout refaire.

### Le matériel choisi

Choix du grilling du 11 décembre 2026, après une étude de marché (sources sur la page « Matériel du nettoyage »).

- **Tapis** : aucun kit ne se vend pour un petit élevage ; il est assemblé à partir de pièces du commerce. Une **boucle sans fin** par bande (2 bandes de 1,34 m), en polypropylène de 1 mm soudée en usine, tendue entre deux rouleaux en tube galvanisé de 60 à 76 mm de diamètre (ils tiennent dans les ≈ 10 cm que le Bac de rétention laisse sous le haut des lisses d’appui ; le plénum reste de 29 cm). Paliers inox ou thermoplastique, tendeur à vis côté intérieur ; le rouleau extérieur est commun aux deux bandes et entraîné par le moteur. L’enrouleur en va-et-vient (moteur de volet roulant) est écarté : non éprouvé, bande qui déborde, durée de marche courte (ADR 0004).
- **Moteur** : motoréducteur à vis sans fin DOGA 24 V, ≈ 25 N·m (besoin calculé : 15 à 25 N·m avec une marge de 3 pour les fientes collées et le gel), 10 à 30 tr/min, moins d’une minute de marche par jour. Le nettoyage est en **24 V** (moteur et vannes), les portes Thyra en 12 V : le coffret fournira les deux (`choix-coffret`).
- **Détection** : un **capteur de rotation** (aimant et détecteur) sur le rouleau du fond voit un tapis bloqué ou qui patine ; le courant du moteur complète.
- **Racleurs** : un par bande, lame en polyuréthane ou EPDM bridée sur une cornière galvanisée articulée, plaquée par deux ressorts.
- **Bacs de rétention** : un par bande, **membrane EPDM 1,14 mm** sur un fond en contreplaqué extérieur, porté sur toute sa surface par des tasseaux taillés à la pente de 2 % (un bac plein, filtre bouché, pèse ≈ 270 kg : les tubes du châssis à 1,5 m ne suffisent pas). Un **trop-plein** déverse vers le filtre. La tôle inox pliée reste une évolution possible.
- **Bac à fientes** : **quatre bacs plastique norme Europe 600 × 400 × 220 mm**, deux sous chaque bande, sous un **capot fixe** percé d’une fente sous la sortie du tapis (pluie, rongeurs) ; un couvercle ne sert qu’au transport vers le compost.
- **Filtre** : une **grille inclinée en inox perforé** (0,5 à 1 mm) sous la sortie des Bacs de rétention ; l’eau la traverse, les solides glissent dans le bac à fientes ; une chaussette en nylon sous la sortie fait la finition.
- **Départ d’épandage** : un **drain agricole annelé perforé Ø 80 par parc** (25 m chacun, longueur en paramètre), aiguillé par une **vanne 3 voies motorisée** vers le parc au repos (semaine paire ou impaire). Le tuyau poreux est exclu (il demande 0,5 bar, la gravité en donne ≈ 0,1). Les plans dessinent le départ jusqu’au bord de la console : l’emplacement des parcs n’est pas fixé.
- **Lavage** : **8 buses Rain Bird 8 VAN** réglées en demi-cercle (1,0 à 2,1 bar, optimum 2,1 bar ; 4,5 L/min à 2,1 bar), sur adaptateur PA-8S et té, aux 8 places réservées (4 en façade, 4 à l’arrière), sur des **lignes en polyéthylène 25 mm** le long des murs, arrivées par la gaine eau. **2 zones** lavées l’une après l’autre : façade, puis arrière.
- **Nourrice** (rampe de distribution) sur la console, à côté du coffret et hors de lui, dans l’ordre : arrivée depuis le coffret, **réducteur de pression réglé à ≈ 2,4 bar**, **manomètre**, **deux vannes à bille motorisées 24 V « 5 fils »** (une par zone : pas de pression minimale, contacts de position lus par le boîtier), **robinet de purge** (vidange avant le gel). Une coupure de courant laisse une vanne motorisée dans sa position : la règle « tout fermer au redémarrage » et le compteur d’eau couvrent ce risque. La vanne générale et le compteur de chaque circuit restent à `choix-coffret`.

### Pression et débit (exigence d’installation)

Pour 2,1 bar aux buses (optimum Rain Bird), une zone de 4 buses demande ≈ 18 L/min ; la montée de la nourrice aux buses (≈ 2,5 m) coûte 0,25 bar et le polyéthylène 25 mm ≈ 0,05 bar : le réducteur se règle à **≈ 2,4 bar** (à la lecture du manomètre, réglage fin sur place). Le réseau doit donner **au moins 18 L/min**. Sous ≈ 2,7 bar d’entrée, le réducteur ne régule plus : avec 2 bar d’entrée, les buses reçoivent ≈ 1,4 à 1,5 bar (≈ 3,8 L/min chacune), encore dans leur plage. La pression statique et le débit du réseau sont à mesurer sur place (point ouvert de `docs/contexte.md`).

### Prix

Les prix entrent dans `plans/prix.csv` au meilleur relevé disponible, datés, avec leur type de fournisseur (« sur devis » quand c’est le cas). La page « Matériel du nettoyage » dit lesquels restent à confirmer par un devis (bande soudée importée, port et douane compris ; paliers ; moteur ; racleurs).

### Dessin

- Chaque élément est dessiné à ses vraies dimensions, simplifié comme la quincaillerie, avec un matériau réel : rien n’empêche le futur rendu photoréaliste (`rendu-realiste`). Les buses (8 VAN, PA-8S, té) sont fidèles en dimensions, en hauteur et en orientation.
- Groupe « Nettoyage » dans la vue 3D, ses matériaux dans la légende des couleurs. Les Réservations Tapis, Racleur, Moteur du tapis, Bac de rétention, Bac à fientes, Filtre, Départ d’épandage et Buse de lavage disparaissent ; les autres restent.
- Étapes de montage : « Plancher et plénum » devient trois étapes (lisses d’appui ; nettoyage du plénum : fonds, membranes, rouleaux, bandes, moteur, capteur ; lambourdes et caillebotis). S’ajoutent « Nettoyage sur la console » après la console et « Lavage » après l’isolation et le doublage.
- Une planche A3 de détail du plénum et de la console.

### Animation du cycle

- Le modèle Python écrit dans le `.glb` un **scénario du nettoyage** (extras de la scène, comme les étapes) : phases dans l’ordre, chacune avec sa phrase, sa durée et ses pièces actives ; trajets des fientes (caillebotis → tapis → racleur → bac à fientes) et de l’eau (buses → Bacs de rétention → grille → solides au bac à fientes, eau par la vanne 3 voies → drain du parc au repos), calculés depuis la géométrie.
- Le site le joue : la bande défile, les fientes tombent dans les bacs, les buses de la zone façade puis de la zone arrière s’allument, l’eau suit son trajet. Bouton « Animer le nettoyage » dans la vue 3D de la page des plans ; la page « Matériel du nettoyage » ouvre la même vue sur l’animation. Commandes : lecture et pause, curseur par phase, semaine paire ou impaire, vitesse ; temps compressé. Pendant l’animation, la caméra se place sur le pignon technique, murs, bardage, toit et caillebotis deviennent transparents, les Réservations restantes sont masquées.
- C’est une illustration du principe, pas le programme du boîtier ; ni portes, ni arrosage, ni brumisation.

### Documentation

- Page « Matériel du nettoyage » sur le site : tableaux comparatifs par élément (dimensions, matériaux, alimentation, entretien, prix, où acheter, sources), choix et raisons, exigence de pression et de débit, animation.
- `docs/contexte.md` porte les décisions ; ADR 0004 pour le principe du tapis ; glossaire : Nourrice, Racleur, Scénario du nettoyage.

## User stories

1. En tant que propriétaire, je lis pour chaque élément du nettoyage ce qui existe, ce qui a été choisi et pourquoi, avec les prix et où acheter.
2. En tant que propriétaire, je vois dans la vue 3D le vrai tapis, ses rouleaux, son moteur et ses racleurs dans le plénum, et les vrais bacs de rétention sous lui.
3. En tant que propriétaire, je vois sur la console les bacs à fientes, la grille filtrante, la nourrice avec son réducteur, son manomètre et ses vannes, et l’aiguillage vers les deux drains.
4. En tant que propriétaire, je vois les buses à leur vraie place, avec leurs lignes depuis la nourrice.
5. En tant que propriétaire, je lis le prix de tout ce matériel dans la liste des pièces chiffrée, et ce qui reste à confirmer par un devis.
6. En tant que propriétaire, j’imprime une planche A3 du plénum et de la console.
7. En tant que propriétaire, je suis le montage du nettoyage dans les étapes du chantier.
8. En tant que propriétaire, je regarde une animation du cycle : avance du tapis, chute des fientes, lavage par zones, écoulement de l’eau jusqu’au drain du parc au repos selon la semaine.
9. En tant que propriétaire, je sais quelle pression et quel débit mon réseau doit donner, et comment régler le réducteur.

## Implémentation et tests

- Module `plans/alektor/nettoyage.py` (sous-ensemble autonome) ; les Réservations remplacées sortent de `reservations.py` ; prix dans `plans/prix.csv` ; étapes dans `etapes.py` ; scénario écrit par l’export dans les extras du `.glb`, comparé par `comparer_livrables.py`.
- Tests pytest sous `freecadcmd`, pour plusieurs jeux de paramètres (plancher 0,80 et 1,80 m, 20 et 40 poules) : le tapis, ses rouleaux et le Bac de rétention tiennent dans le plénum ; aucune pièce du nettoyage ne chevauche la structure ni une Réservation restante ; tout ce qui craint l’eau est au-dessus de la PHE ; chaque trajet d’eau du scénario **descend sans jamais remonter** jusqu’au drain (aucune pompe) ; chaque trajet de fientes finit dans un bac à fientes ; chaque buse et chaque vanne apparaît dans sa phase ; plus aucune Réservation du nettoyage ; chaque pièce du nettoyage a un prix.
- Côté site : la logique « à tel instant, où en est le cycle » vit dans un module sans three.js, vérifié par le typecheck ; le rendu de l’animation est vérifié par les tests humains (captures). Pas de nouvelle suite de tests pour le site.
- Contrôle CI : régénération et comparaison avec les livrables commités.

## Hors périmètre

- Le programme du nettoyage (horaires, enchaînement réel, alertes) → `nettoyage-automatique`.
- L’essai physique du tapis et du lavage → `banc-essai`.
- Le coffret, l’alimentation 24 V et 12 V, le câblage, les vannes générales et les compteurs de circuit → `choix-coffret`.
- Le tracé des drains sur les parcs → `plans-maternite-parcs`.
- L’arrosage du parc au repos et la brumisation → Plus tard.
- Les portes → dépôt Thyra et `choix-portes`.
- Un dépôt-produit pour le tapis : possible plus tard, pas dans cette version.

## Changements apportés aux versions antérieures

| Version | Élément | Avant | Après | À annoter |
| --- | --- | --- | --- | --- |
| plans-abri-preau | Réservations du nettoyage | Volumes nommés sans mécanisme choisi (tapis, racleurs, moteur, bacs de rétention, bac à fientes, filtre, départ d’épandage, buses) | Matériel réel dessiné et chiffré, groupe « Nettoyage » | #1, #6 |
| plans-abri-preau | Étapes de montage | « Plancher et plénum » en une étape | Lisses d’appui, nettoyage du plénum, lambourdes et caillebotis ; plus « Nettoyage sur la console » et « Lavage » | #1, #15 |
