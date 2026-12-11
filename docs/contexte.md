# Contexte du projet

**À lire en premier par tout agent qui travaille dans ce dépôt.** C’est la mémoire du projet : pourquoi il existe, ce qui est décidé et pourquoi, ce qui reste ouvert. Les plans FreeCAD traduisent ces choix en cotes ; la feuille de route les découpe en versions.

**Tenir ce fichier à jour.** Toute décision qui change un choix ci-dessous met ce fichier à jour dans le même commit (et un ADR sous `docs/adr/` si la décision est structurante). Une décision remplacée reste citée avec ce qui l’a remplacée.

**Dépôt public.** Ne jamais écrire ici, ni ailleurs dans le dépôt, l’adresse, les coordonnées, le numéro de parcelle ou toute donnée qui localise le terrain ou identifie son propriétaire.

## Pourquoi ce projet

- Le poulailler actuel occupe une partie d’un hangar qui sert aussi au matériel professionnel du propriétaire. **Objectif : sortir les poules du hangar** dans un poulailler extérieur, avec des parcs délimités (aujourd’hui les poules circulent partout).
- Le propriétaire construit tout lui-même, à condition d’avoir les pièces, les cotes, les quantités, la quincaillerie et les outils. Il ne dessine pas : **les plans sont du code** (FreeCAD piloté par Python, paramétrique).
- Projet personnel, mais pensé comme une **brique de l’écosystème ArgOS**.

## L’écosystème ArgOS

- **ArgOS** ([UlyssouLV/ArgOS](https://github.com/UlyssouLV/ArgOS)) : plateforme domotique auto-hébergée, aujourd’hui la vidéosurveillance (Caméras). Demain : lampes, portails, téléviseurs…
- Organisation GitHub **Argos-Domotique** : un dépôt par « direction » qui a sa propre technique et son propre rythme de versions. **alektor** est le premier. ArgOS y sera transféré plus tard.
- **[Thyra](https://github.com/Argos-Domotique/thyra)** (du grec *θύρα*, « porte ») : la porte automatique du poulailler, conçue comme un produit à part entière dans son propre dépôt (mécanique, électronique et boîtier propres, matériaux, firmware, API publiée, documentation sur GitHub Pages). Alektor l’intègre dans ses plans quand sa première version est livrée (`choix-portes`, bloquée par `thyra/conception-porte`). Le contrat de la porte vit côté Thyra ; alektor ne fixe que ses contraintes (cotes des passages, place disponible, 12 V depuis le coffret, au-dessus de la PHE, extérieur poussiéreux). D’autres éléments (tapis, coffret) pourront suivre le même chemin.
- Contrat : un appareil (ici le poulailler) est **autonome** ; ArgOS lit son état, modifie ses Règles et le supervise. Le document qui fixe ce dialogue vit côté ArgOS.
- Méthode : le pack `agents/` (cycle Ouvre → `/implement` → Finalise, feuille de route au format du pack). Pas de SonarQube ni de suivi d’avancement HTML pour ce dépôt ; documentation Docusaurus sur GitHub Pages (plans, vue 3D, liste des pièces).

## Ouvert à ce jour

- **Cote PHE** du terrain inconnue : à obtenir (DDTM, repère de crue). Plancher dessiné à 0,80 m par défaut, réglable.
- **Déclaration préalable** à déposer avec les plans ; issue inconnue.
- **Emplacement exact** des parcs à ajuster sur place (contrainte de largeur) ; l’abri et le préau priment.
- **Emplacement du compost** : un tas de compost est un stock polluant, interdit sous la PHE ; à placer hors zone inondable ou hors d’eau. À décider.
- **Pression et débit du réseau d’eau** inconnus (entre 2 et 4 bar supposés) : à mesurer sur place, la pression statique avec un manomètre vissé sur un robinet, le débit avec un seau et un chronomètre. Le lavage demande au moins 18 L/min et règle son réducteur à ≈ 2,4 bar (voir Le nettoyage).

# Conception initiale

Issue du grilling du 10 décembre 2026.

## Contraintes du terrain

Le terrain est en **zone rouge de danger (Rn)** d’un plan de prévention du risque inondation (PPRi), et en zone A (agricole) du PLU. La crue de référence a dépassé **0,5 m** d’eau sur le terrain (définition de l’aléa fort du PPRi).

Ce que le règlement du PPRi impose ou interdit, et ce qu’on en fait :

| Règle du PPRi | Conséquence pour Alektor |
| --- | --- |
| Construction nouvelle interdite par principe | Déclaration préalable déposée **avec les plans** ; abri démontable, transparent aux crues |
| Plancher à la cote des plus hautes eaux (PHE) + 30 cm | Plancher réglable de **0,80 à 1,80 m** ; 0,80 m par défaut tant que la PHE n’est pas connue |
| Pas de remblai ni d’affouillement | Pieux vissés, aucune fosse, aucune dalle ; jupe anti-renard posée à plat |
| Clôtures transparentes à l’écoulement | Grillage uniquement, aucun muret |
| Équipements électriques au-dessus de la PHE ; réseaux coupables | Coffret technique en hauteur, vanne générale d’eau |
| Pas de stock polluant sous la PHE | Bac à fientes et eaux de lavage hors d’eau |

Une structure de plus de 5 m² d’emprise, posée plus de trois mois, est une construction même démontable. Construire sans autorisation en zone PPRi expose aussi au refus d’indemnisation catastrophe naturelle (Code des assurances, L125-6).

## Principe de fonctionnement

- Le poulailler est **autonome** : ses règles (horaires du soleil, programme de nettoyage, seuils) vivent dans son boîtier. ArgOS **modifie ces règles et supervise** ; une panne d’ArgOS ne laisse jamais la porte ouverte la nuit.
- **Tout ce qui sera automatisé plus tard est prévu dès les plans** (gaines, supports, emplacements) : aucune déconstruction le jour où on l’ajoute.

## L’ensemble

- **30 poules, 2 coqs.** Environ 1 coq pour 10 à 15 poules ; au-delà, combats et poules abîmées.
- **Abri 3 × 3 m** (≈ 3,3 poules/m² d’emprise, 3,85 sur le plancher intérieur ; plafond de 4 poules/m² intérieurs, au-delà l’abri passe au module supérieur : ADR 0003), ossature bois boulonnée sur châssis acier galvanisé et pieux vissés, au moins 2,00 m sous plafond. Murs : PVC alvéolaire lisse et lavable à l’intérieur, 30 mm de XPS, bardage bois. ~~Toit clair et isolé~~ → **toit opaque et isolé** (panneaux sandwich bac acier + PIR), la lumière par des fenêtres grillagées en façade : un toit translucide fait serre l’été et goutte de condensation l’hiver ([ADR 0001](adr/0001-toit-abri-opaque-isole.md)). Ventilation basse sous le caillebotis et haute avec volet réglable, grillage de 13 mm. Le dessous reste ouvert et sec (un bac de rétention sous le tapis recueille l’eau du lavage) : ombre l’été, bain de poussière ; il est inclus dans l’enclos du préau.
- **Accès** : les poules montent par une rampe à tasseaux (40 cm, pente 30°, garde-corps grillagés de 30 cm, palier de 60 × 60 cm sur pieux tous les 1,20 m de hauteur), droite et face à la porte des poules ; le propriétaire par une porte de service, un palier de 1 × 1 m sur pieux avec garde-corps et un escalier de meunier démontable (contremarches d’au plus 20 cm), sous le préau. **La profondeur du préau est un minimum** : une rampe droite à 30° ne tient pas dans 4 m au-delà d’un plancher d’environ 1,35 m (il faut 4,29 m de rampe à 1,80 m, plus 50 cm pour aborder son pied) ; le préau s’allonge alors au décimètre, jusqu’à 4,90 m pour un plancher à 1,80 m (≈ 29,4 m² de confinement). Choix du 10 décembre 2026, préféré à un préau plus profond par défaut, à un refus du plancher ou à une rampe en biais. (Ces cotes valaient 4,70 m et 1,50 m avant que le plénum passe à 29 cm, voir Pignon technique.)
- **Pignon technique** : sur le pignon gauche de l’abri (côté nids), hors de l’enclos et au-dessus de la PHE, une console prolonge le châssis et porte le coffret technique, le bac à fientes, le filtre de l’eau de lavage et le départ d’épandage ; la sortie de la gouttière des œufs et le point de comptage sont sur le même pignon. **Tout descend vers la console sans pompe, et la console reste au-dessus de la PHE** : le tapis et les bacs de rétention sont donc dans le plénum, au-dessus du châssis, et non dessous (sous le châssis, il ne reste que 30 cm jusqu’à la PHE pour le bac, le filtre et la console). Le plénum passe ainsi de 19,5 à **29 cm** : lisses d’appui 45×195 entre les bandes du tapis, lambourdes 45×95 au-dessus ; le sol de l’abri monte de 9,5 cm. Les bandes font 1,34 m (et non 1,40 m) dans un abri de 3 m : le pignon garde ses montants d’angle et un montant entre deux passages. Choix du 10 décembre 2026 (ticket #6).
- **Préau 4 × 4 m** (plus profond si la rampe ne tient pas, voir Accès), toit séparé en polycarbonate opale, couvert et sous filet : sas entre l’abri et les parcs, lieu de confinement (influenza aviaire, crue). Sol en terre et copeaux, renouvelé à la main. Centré devant la façade de l’abri sans la toucher, sur ses propres poteaux et pieux ; il déborde l’abri d’au moins 25 cm de chaque côté (ses poteaux arrière à côté de l’abri, pas devant ses portes). Son toit descend vers les parcs à **8°** et non 15° : à 15°, il masquait les sorties d’air hautes de l’abri ([ADR 0002](adr/0002-pente-propre-au-toit-du-preau.md)) ; 2,10 m libres au moins, 2,00 m au-dessus du palier de la porte de service. Grillage de 1,80 m, filet jusqu’au toit, jupe à plat ; le grillage ferme aussi le dessous de l’abri : ≈ 25,8 m² de confinement par défaut. Portillon d’homme au milieu de l’avant, porte vers le parc A dans le côté gauche et vers le parc B dans le côté droit (à déplacer quand l’emplacement des parcs sera fixé).
- **Deux parcs de 10 × 15 m**, ouverts en alternance une semaine sur deux. L’herbe tient à partir d’environ 10 m² par poule avec 4 à 6 semaines de repos par parc. Grillage 1,80 m, jupe anti-renard à plat.
- **Maternité : 3 modules** accolés au préau, chacun un nid-cabane surélevé de 1 × 1 m et un parc couvert de 1 × 2 m. Couvaison (21 jours) isolée, puis élevage des poussins (6 à 8 semaines) avec la mère. Les jeunes coqs quittent le groupe vers 3 mois.

## Les portes

| Situation | Abri → préau | Préau → parc A | Préau → parc B |
| --- | --- | --- | --- |
| Nuit | fermée | fermée | fermée |
| Confinement | ouverte | fermée | fermée |
| Jour | ouverte | ouverte (semaine paire) | ouverte (semaine impaire) |

Choix du 10 décembre 2026 (grilling de `choix-portes`), qui remplace « choisir une porte du commerce » :

- **Concevoir nos portes** (Thyra) à partir de composants du commerce remplaçables (moteur, boîtier prévu plus large), plutôt qu’acheter une porte complète : plan exact dès maintenant et coûts maîtrisés. La seule porte du commerce pilotable de l’extérieur, l’AXT VSF/r (≈ 121 € le moteur seul, vantail et glissières en plus), reste la référence et la solution de repli ; Omlet (trou de 19,5 × 30 cm), ChickenGuard (fermé), Kerbl Duo Smart (cloud seul) et Run-Chicken (Bluetooth seul) sont écartés, et aucune porte toute faite ne fait 400 × 500.
- Exigences remises à Thyra : qualité, esthétique, robustesse, sécurité (bord souple, force limitée, arrêt et recul sur obstacle, verrouillage contre renard et fouine), un boîtier électronique propre à la porte, deux capteurs de position par porte (l’état « fermée » ou « bloquée » vient d’eux, jamais du moteur), et une API.
- Côté alektor : les gonds et le loquet orphelins posés sur les cadres des portes de parc (aucun volet n’y pend) sont à retirer ; la fenêtre de la façade, seule lumière du jour de l’abri (toit opaque, ADR 0001), est remontée si la porte des poules ouverte la masque ; la place de deux antennes RFID, une de chaque côté de chaque passage, reste réservée (le lecteur et la logique d’entrée et de sortie viennent avec le suivi RFID). Le coulissement latéral n’est possible pour la porte des poules que côté intérieur (les garde-corps de la rampe touchent le bardage côté préau), et pour les trappes de parc que vers l’arrière du préau ; Thyra tranche.

## Le nettoyage

- Sol de l’abri entièrement en **caillebotis plastique**, posé en panneaux amovibles : les fientes traversent.
- Dessous, un **tapis à fientes motorisé** qui avance chaque matin et se vide, par un racleur, dans un bac extérieur. Les perchoirs (2 × la largeur intérieure, soit 5,6 m dans un abri de 3 m : le doublage des murs prend la différence) sont au-dessus du tapis : c’est là que tombe l’essentiel des fientes, la nuit.
- Chaque semaine, **trempage puis rinçage** par zones : buses basse pression (réseau, environ 2 bar et 15 L/min, soit 3 à 4 buses à la fois ; ~~2 bar et 15 L/min~~ → 18 L/min et réducteur à ≈ 2,4 bar, voir les choix du 11 décembre ci-dessous). Le trempage ramollit ce qui colle aux croisements des lattes.
- L’eau de lavage est **filtrée** (les solides vont au compost) puis **épandue** par un tuyau perforé posé au sol sur le parc au repos, loin du puits (plus de 35 m) : pas de rejet ponctuel, la nappe est proche.
- Une fois par an, les panneaux sortent pour un grand nettoyage.

Choix du 11 décembre 2026 (grilling de `choix-nettoyage`, spec `docs/specs/choix-nettoyage.md`), après une étude de marché : aucun tapis à fientes ne se vend pour un petit élevage. Les options comparées, leurs prix relevés et leurs sources sont sur la page « Matériel du nettoyage » du site (`docs/features/materiel-nettoyage.mdx`, ticket #26).

- Le nettoyage est un **sous-ensemble autonome** du modèle (module, section de la liste chiffrée, contraintes écrites) : il pourra devenir un produit à part, comme Thyra.
- **Tapis** : une boucle sans fin par bande, en polypropylène de 1 mm soudée en usine, sur rouleaux en tube galvanisé de 60 à 76 mm (ils tiennent dans les ≈ 10 cm que le Bac de rétention laisse dans le plénum de 29 cm), paliers inox ou thermoplastique, tendeur à vis ; motoréducteur à vis sans fin **24 V** d’environ 25 N·m sur le rouleau extérieur commun ; capteur de rotation sur le rouleau du fond ; un racleur à ressorts par bande ([ADR 0004](adr/0004-tapis-en-boucle-sans-fin-assemble.md)). Le nettoyage est en 24 V, les portes Thyra en 12 V : le coffret fournit les deux.
- **Bacs de rétention** : membrane EPDM 1,14 mm sur un fond en contreplaqué extérieur porté sur toute sa surface par des tasseaux taillés à 2 % (un bac plein pèse ≈ 270 kg), avec un trop-plein vers le filtre ; l’inox plié reste une évolution possible.
- **Bacs à fientes** : quatre bacs norme Europe 600 × 400 × 220 mm, deux par bande, sous un capot fixe fendu sous la sortie du tapis.
- **Filtre** : grille inclinée en inox perforé (0,5 à 1 mm) dont les solides glissent dans le bac à fientes, chaussette en nylon en finition.
- **Épandage** : un drain annelé perforé Ø 80 par parc (25 m), aiguillé par une vanne 3 voies motorisée vers le parc au repos ; le tuyau poreux, qui demande 0,5 bar, est exclu (la gravité donne ≈ 0,1 bar).
- **Lavage** : 8 buses Rain Bird 8 VAN en demi-cercle (1,0 à 2,1 bar, optimum 2,1) sur lignes en polyéthylène 25 mm, en 2 zones (façade, puis arrière). **Nourrice** sur la console : réducteur de pression, manomètre, une vanne à bille motorisée 24 V « 5 fils » par zone (pas de pression minimale, position lue par le boîtier), robinet de purge. Une coupure de courant laisse une vanne motorisée dans sa position : le boîtier ferme tout au redémarrage, le compteur d’eau surveille.
- **Exigence d’installation** : pour 2,1 bar aux buses, le réducteur se règle à ≈ 2,4 bar (montée de ≈ 2,5 m, 0,25 bar ; tuyau ≈ 0,05 bar) et le réseau donne au moins 18 L/min. Sous ≈ 2,7 bar d’entrée, le réducteur ne régule plus : avec 2 bar, les buses reçoivent ≈ 1,4 à 1,5 bar, encore dans leur plage.
- **Dessin du plénum** (ticket #27) : module `plans/alektor/nettoyage.py`, groupe « Nettoyage » de la vue 3D, section « Nettoyage » de la liste chiffrée ; les Réservations Tapis, Racleur, Moteur du tapis et Bac de rétention sont retirées. Par bande : tasseaux 45×95 taillés à 2 % posés sur les traverses du châssis (10 mm au point bas), fond CTBX 15 mm qui sort en porte-à-faux de 40 cm jusqu’au-dessus de la console, membrane EPDM relevée sur des rives 27×40, trop-plein PVC Ø 40 au point bas au-dessus du filtre ; rouleaux Ø 60,3 (le plus petit des 60 à 76 mm : l’axe est à 16 cm du châssis, la bande passe à 4 mm sous les lambourdes et à 3 ou 4 cm au-dessus de la membrane au rouleau du fond), paliers sur les rives, racleur devant le rouleau extérieur au-dessus du bac à fientes, motoréducteur au bout du rouleau extérieur, capteur sur un rouleau du fond. Le montage du plancher se fait en trois étapes : lisses d’appui (leur propre groupe), nettoyage du plénum, lambourdes et caillebotis. Prix relevés le 11 décembre 2026 ; bande, paliers, moteur et racleurs « sur devis ».
- **Dessin de la console** (ticket #28) : les Réservations Bac à fientes, Filtre et Départ d’épandage sont retirées, le matériel est dessiné et chiffré (groupe « Nettoyage », étape « Nettoyage sur la console » juste après la console). Les hauteurs ont imposé un écart à la spec : l’eau sort du trop-plein 8 mm sous le châssis, soit 29 cm au-dessus de la PHE ; un bac de 22 cm posé sur le plateau (11 cm au-dessus de la PHE) aurait son bord *au-dessus* de cette sortie, et la grille n’aurait pu y verser ses solides. Les quatre bacs **pendent donc entre les bras**, sur des traverses en tube 30×30 dont le dessus est à 3 cm au-dessus de la PHE (bord des bacs à 25 cm), et le **plateau ne garde que le bout des bras** (290 mm, coffret et nourrice). Les bacs sont tournés 600 mm le long des bras, pour que deux tiennent sous chaque bande même dans un Abri de 2,5 m, et placés entre les bras ; les bras passent de 1,10 à **1,30 m**. Par bande, une grille inclinée (≈ 13°) sous le trop-plein, son bout bas au-dessus d’un bac (le trop-plein est déplacé au droit de ce bac, entre deux tasseaux) ; une chaussette sous chaque grille pend dans un **collecteur** en PEHD commun, posé sur les bras ; la vanne 3 voies est dessous, entre deux bras, et les deux drains partent sous elle (dessinés sur 30 cm, chiffrés sur leur longueur, paramètre `longueur_drain`, 25 m). La nourrice est montée sur une platine en PEHD posée sur le plateau, à côté du coffret. Prix relevés le 11 décembre 2026 ; capot, grille et collecteur sur devis, manomètre, nourrice et purge estimés.
- **Dessin du lavage** (ticket #29) : la Réservation Buse de lavage est retirée ; les 8 buses Rain Bird 8 VAN, chacune sur un adaptateur PA-8S vissé sous un té à compression, sont dessinées et chiffrées, tournées vers le bas, aux places réservées (4 en façade, 4 à l’arrière), et les deux lignes PE 25 aussi (une par zone, de sa vanne sur la nourrice à un bouchon après sa dernière buse, coudes et raccord compris ; étape « Lavage » juste après « Isolation et doublage »). Les lignes montent le long de la gaine eau et entrent avec elle par le **passage des gaines**, agrandi vers le haut pour elles. **Hauteur de circulation** : 1,80 m au-dessus du sol de l’Abri ; buses et lignes restent au-dessus dans l’Abri. Les buses de la façade sont à 2,05 m (au-dessus du Couloir, qui garde 2,00 m), celles de l’arrière à 1,805 m (sous le point bas du toit, à 2,00 m). Dimensions : Rain Bird publie la hauteur (10,4 cm) et le taraudage ½″ de la série PA, mais pas les dimensions de la buse VAN ni la hauteur du PA-8S simple : buse Ø 23 × 25 mm et adaptateur Ø 28 × 104 mm, à vérifier à réception. Prix relevés le 11 décembre 2026 ; coudes, raccord et bouchons estimés.
- **Planche A3 du plénum et de la console** (ticket #30) : `05-plenum-et-console.pdf`, régénérée avec les autres. Quatre vues : la coupe du plénum le long de la bande 1 (plan dans l’axe de son trop-plein, qui tranche aussi la grille, la chaussette, le collecteur et un bac à fientes), la sortie du tapis sur la console à plus grande échelle, la console vue depuis le pignon (coupée juste derrière la platine, qui cacherait la nourrice), et le rouleau du fond coupé au bord de la bande (paliers, tendeur, capteur de rotation). Elle cote la hauteur du plénum, la pente des bacs de rétention, le diamètre des rouleaux et la hauteur du plateau de la console au-dessus de la PHE ; une nomenclature repère chaque pièce du nettoyage du plénum et de la console sur une vue. Le Lavage dans l’Abri (lignes, buses) n’y est pas : il monte jusque sous le toit, il reste à la vue 3D. Comme les autres planches, sans la quincaillerie.
- **Scénario du nettoyage** (ticket #31) : `plans/alektor/scenario.py` l’écrit dans les extras de la scène du `.glb` (clé `nettoyage`, à côté des étapes), comparé par `comparer_livrables.py`. Six phases : avance du tapis et chute des fientes (chaque jour, ≈ 45 s), lavage de la zone façade puis de la zone arrière (≈ 5 min chacune), écoulement des bacs de rétention jusqu’à la grille, solides vers le bac à fientes, eau filtrée vers le drain du parc au repos ; durées d’ordre de grandeur, le site compresse le temps. Semaine paire, le Parc A est ouvert, l’eau va donc au drain du **Parc B** ; semaine impaire, au Parc A. Les trajets partent des pièces dessinées (dessus de la membrane, du trop-plein, de la grille, fond des bacs) dans le repère du `.glb` (m, y vers le haut) ; l’eau d’une buse tombe dans le Bac de rétention de la bande la plus proche. Une illustration du principe, pas le programme du boîtier.
- Le site montre une **animation du cycle** (avance du tapis, lavage par zones, écoulement jusqu’au drain du parc au repos), jouée depuis un scénario écrit par le modèle ; les tests prouvent que chaque trajet d’eau descend jusqu’au drain.

## Nourriture, eau, œufs

- **3 mangeoires à pédale** (anti-rats), environ 20 kg chacune, espacées sous le préau et chacune pesée. Consommation : environ 3,5 kg de grain par jour.
- **6 pipettes** sur le réseau, après un réducteur de pression et un compteur, en deux points ; une cuvette de secours l’été.
- **6 nids à œufs roulants** ; la gouttière mène tous les œufs à un point unique (emplacement du futur comptage). Ordre de grandeur : environ 500 œufs par mois en moyenne pour 30 poules, la moitié en hiver.

## Coffret technique

Fixé contre l’abri, au-dessus de la PHE, ouvert depuis l’extérieur : arrivée d’eau avec une électrovanne et un compteur par circuit (abreuvoir, lavage, arrosage, brumisation), arrivée 230 V protégée, et le boîtier qui porte les règles du poulailler et parle à ArgOS.

## Ordre de réalisation

1. Plans FreeCAD paramétriques et liste des pièces (le budget réel en sort ; cible ≈ 3 000 à 4 000 € de gros œuvre). Livré par la version `plans-abri-preau` pour l’abri et le préau ; la maternité et les parcs restent à dessiner (`plans-maternite-parcs`).
   - Le modèle vit sous `plans/` (un seul fichier de paramètres, `plans/parametres.py`) ; ses livrables, commités sous `docs-site/static/plans/`, sont vérifiés par la CI contre une régénération avec FreeCAD 26.3 : les CSV et les PDF octet pour octet, les `.glb` par ce qu’ils disent du modèle (pièces, données, matériaux, étapes, textures, boîtes englobantes à 2 mm près), car OCC ne triangule pas une forme pareil sous macOS et sous Linux (`plans/comparer_livrables.py`, choisi à la finalisation, le 10 décembre 2026, plutôt que des `.glb` générés par la CI ou un maillage rendu identique).
   - Les plans A3 (construction, et DP2 plan de masse générique, DP3 coupe, DP4 façades pour la déclaration préalable) en font partie : TechDraw calcule les vues, un petit écrivain PDF les met en page sans date ni métadonnée (l’export PDF de TechDraw demande l’interface graphique). Le plan de situation (DP1) et le plan de masse sur la parcelle réelle se font hors du dépôt. Le dessus du châssis acier est la cote du plancher réglée par le PPRi.
   - La liste des pièces chiffrée (débit, quincaillerie et outils par sous-ensemble) prend ses prix dans `plans/prix.csv`, tenue à la main et versionnée, sans récupération automatique ; le total est daté du relevé le plus ancien, une pièce sans prix est signalée et jamais comptée à zéro.
   - La quincaillerie structurelle (boulons, sabots, étriers, équerres, pieds de poteau, gonds et loquets) est dessinée simplifiée à sa place dans la vue 3D, groupe « Quincaillerie » masquable, et le chiffrage compte ces objets pour leur référence (une seule source) ; les vis restent comptées par règle et ne sont pas dessinées ; les planches A3 n’affichent pas cette quincaillerie (tickets #17 et #18).
   - Le **catalogue de quincaillerie** (`catalogue.glb` et `catalogue.csv`) montre à part, de près, chaque référence de la catégorie Quincaillerie de la liste chiffrée : un modèle détaillé construit depuis ses cotes (pour la visserie : tête, empreinte, tige, filet figuré en nervures au pas réel plutôt qu’en hélice, pour garder un fichier léger et déterministe ; le boulon avec l’écrou et les deux rondelles vendus avec lui) et sa fiche reprise de la liste chiffrée (quantité totale de tous les sous-ensembles, conditionnement, prix, sous-ensembles) (ticket #19). Les sabots, étriers, équerres et pieds de poteau y sont percés de leurs trous de fixation (12 par sabot et par étrier, comme les vis comptées) ; un profilé vendu au mètre (bande de rive, profil d’obturation) est figuré par un tronçon de 250 mm, le closoir par une onde, un produit (mastic, mousse, galvanisation) par son contenant ; une agrafe ou une attache vendue en boîte par une pièce (ticket #20).
   - Le catalogue se consulte sur la page des plans : le bouton « Voir en 3D » de chaque ligne du tableau Quincaillerie, et le lien « Voir sa fiche du catalogue » du panneau d’une quincaillerie dessinée dans la vue d’ensemble, ouvrent une fenêtre avec la vue tournante de la référence (même chargement et mêmes contrôles que la vue d’ensemble) et sa fiche ; chaque fiche a son adresse, l’ancre `#fiche-<référence>` (ticket #21).
   - Sous la vue d’ensemble, une **légende des couleurs** repliable donne la couleur de chaque Réservation et de chaque matériau des pièces ; elle se lit dans les matériaux du `.glb` (un matériau « `Réservation : <désignation>` » par Réservation, un par matériau réel, nommé comme lui), sans liste recopiée dans le site (ticket #22).
   - La vue s’ouvre **Réservations masquées** : leurs blocs colorés encombraient la vue et apparaissaient dès l’étape 1 des étapes de montage alors qu’ils ne se montent pas ; la case les affiche à toutes les étapes (ticket #23).
   - Une ferrure vendue avec sa pièce (gonds et loquet du portillon et de la porte de service, crochets des limons de l’escalier) est dessinée mais jamais chiffrée à part ; la porte de service est supposée vendue ferrée (à confirmer au devis). Les pieds de poteau du préau ont leurs joues sur les faces gauche et droite des poteaux : les lisses de clôture d’angle sont entaillées à leur passage.
   - Le premier relevé (10 décembre 2026) est un ordre de grandeur, ≈ 12 400 € TTC outils compris (≈ 9 900 € de débit, 1 300 € de quincaillerie, 1 250 € d’outils) : au-dessus de la cible de 3 000 à 4 000 €, à confirmer par de vrais devis.
2. Banc d’essai à l’échelle 1 dans le hangar : moteurs de porte, fins de course, tapis et racleur, électrovanne et buse.
3. Portes automatiques et nettoyage automatique, autonomes, avec leur état visible dans ArgOS.
4. Construction ; les poules emménagent au printemps 2027.
5. Ensuite, sans rien démonter : comptage des œufs, inventaire des poules (bagues RFID, âge, ponte, localisation), pesées du grain, compteurs d’eau, arrosage, brumisation, éclairage d’hiver.

## Côté ArgOS

Hors de ce dépôt, dans la feuille de route d’ArgOS : le contrat « comment ArgOS parle à un appareil », l’alerte de crue (Vigicrues), les Caméras sur les parcs.

## Sources

- Règlement et rapport de présentation du PPRi applicable au terrain (Géorisques) ; références exactes hors du dépôt.
- [GitHub Actions — usage gratuit des runners standard en dépôt public](https://docs.github.com/en/billing/managing-billing-for-github-actions/about-billing-for-github-actions)
