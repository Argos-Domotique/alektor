# Plans FreeCAD

Le modèle paramétrique de l’Abri et du Préau, en Python, piloté par FreeCAD.

| Fichier | Rôle |
| --- | --- |
| `parametres.py` | **Le seul fichier de paramètres** : nombre de poules, densité, hauteur du plancher (0,80–1,80 m, PPRi), pente du toit de l’Abri et du Préau, débord, Préau, bandes du Tapis, longueur des drains d’épandage, ventilation par 10 poules, nombre de nids. |
| `generer.py` | Script `freecadcmd` : régénère tous les livrables. |
| `alektor/modele.py` | Construit le modèle (liste de pièces) depuis les paramètres. |
| `alektor/chassis.py` | Châssis acier galvanisé et pieux vissés ; hypothèses de dimensionnement. |
| `alektor/preau.py` | Le Préau (qui s’allonge si la Rampe n’y tient pas) : poteaux sur pieux, sablières, chevrons, toit en polycarbonate opale, grillage, filet, jupe anti-renard, portillon, trappes Thyra des Parcs et leur cadre en bois ; l’enclos et sa surface de confinement. |
| `alektor/acces.py` | Les accès sous le Préau : la Rampe des poules (volées, paliers sur pieux, tasseaux, garde-corps) et le palier de la porte de service avec son escalier de meunier démontable ; la profondeur qu’ils demandent au Préau. |
| `alektor/abri.py` | L’Abri : ossature bois, plénum (lisses d’appui, lambourdes) et caillebotis, murs en couches, toit, fenêtres, portes, ventilation, perchoirs et nids ; les bandes du Tapis et les passages du Pignon technique. |
| `alektor/pignon.py` | La console du Pignon technique : bras de 1,40 m sur les poteaux du châssis et, à leur bout, plateau du coffret technique sur une rehausse en tube debout par bras (les bacs à fientes sortis passent dessous), hors de l’enclos, au-dessus de la PHE. |
| `alektor/nettoyage.py` | Le Nettoyage, sous-ensemble autonome en trois blocs, un groupe chacun dans la vue 3D (« Tapis et bacs de rétention », « Bacs à fientes et filtre », « Lavage ») : dans chaque travée du plénum, le Bac de rétention, une sécurité (tasseaux taillés à 2 % vissés au châssis et sur leur appui, fond CTBX, membrane EPDM passée par-dessus les rives, évacuation au point bas sans seuil) et le Tapis (bande en boucle, rouleaux, paliers, tendeurs, racleur), le motoréducteur 24 V sur le rouleau extérieur commun et le capteur de rotation ; sur la console, les grilles filtrantes pentues à 32° sous les racleurs et les évacuations des bacs de rétention, le collecteur sous elles et ses chaussettes, la vanne 3 voies et le départ des deux drains, puis les bacs à fientes de 120 mm pendus entre les bras sous le bout bas des grilles, chacun sur deux glissières qui le laissent sortir vers le bout des bras, sous un capot fendu ouvert de ce côté ; sur le mur du Pignon technique, la nourrice dans son coffret étanche, et le réglage de son réducteur calculé depuis cette place ; le Lavage (deux lignes PE 25 de la nourrice aux 8 buses, coupées à chaque té, leurs colliers et leurs supports dehors ; buses Rain Bird 8 VAN sur adaptateur PA-8S et té) ; ses contraintes (place, 24 V, capteur) en tête du module. |
| `alektor/scenario.py` | Le scénario du nettoyage (sous-ensemble Nettoyage), une illustration du principe et non le programme du boîtier : les phases dans l’ordre (avance du tapis, lavage de la zone façade puis arrière pendant que la bande avance et porte l’eau au racleur, évacuation des Bacs de rétention en secours par leur point bas, solides vers le bac à fientes, eau filtrée vers le drain du Parc au repos selon la semaine paire ou impaire), chacune avec sa phrase, sa durée et ses pièces actives, et les trajets des fientes et de l’eau en polylignes calculées depuis la géométrie (repère du .glb), qui ne traversent aucune pièce pleine ; l’export l’écrit dans les extras de la scène. |
| `alektor/situations.py` | Les Situations des portes (Nuit, Confinement, Jour parc A, Jour parc B), selon le tableau de `docs/contexte.md` : les portes ouvertes dans chacune, les pièces qui suivent chaque vantail et leur course (repère du .glb) ; l’export les écrit dans les extras de la scène. |
| `alektor/reservations.py` | Les Réservations : volumes nommés et colorés des automatismes futurs (coffret, gaines, RFID, gouttière…), et leurs couleurs. |
| `thyra/` | **La copie figée de la porte [Thyra](https://github.com/Argos-Domotique/thyra)**, par taille (350 × 450, 400 × 500) : `porte-<taille>.brep`, la forme des pièces visibles, et `porte-<taille>.json`, le SHA du commit d’où elle vient, la course du vantail, les pièces (nom, matériau, section, celles qui suivent le vantail) et la fiche d’intégration (place prise, trous de fixation, entrée du câble, masse, consommation, prix, date, outillage). Jamais modifiée à la main. |
| `copier_thyra.py` | Régénère cette copie depuis un commit de Thyra (voir « Mettre à jour la porte Thyra »). |
| `alektor/portes.py` | Lit la copie figée (`porte_thyra`) et la pose contre un mur (`Pose` : bord gauche du passage au seuil, orientation, rangement à droite ou en miroir à gauche), vantail de fermé à ouvert ; ses trous de fixation et l’entrée de son câble à la même place. Une `PortePosee` est une porte nommée à sa place, avec ses pièces et la place qu’elle prend ; `abri.py` pose la porte des poules (350 × 450, côté intérieur, seuil à 5 cm du Sol) et met un montant derrière ses trous, `preau.py` les deux trappes des Parcs (400 × 500, côté Préau, rangées vers l’Abri) sur leur cadre. Donne aussi ses articles à la liste chiffrée (prix et date de la fiche, outillage). Groupe « Portes » de la vue 3D. |
| `alektor/piece.py` | Une pièce : forme FreeCAD et débit (désignation, section, longueur), et pour la quincaillerie dessinée sa `Fixation` (référence, sous-ensemble, pièces fixées) ; `Collecte` les range par groupe et les nomme. |
| `alektor/quincaillerie.py` | La quincaillerie structurelle dessinée simplifiée (boulons, sabots, étriers, équerres, pieds de poteau, gonds et loquets) : formes et références, groupe « Quincaillerie » de la vue 3D ; le châssis, l’abri, le préau et les accès la placent. Le chiffrage compte les objets placés pour ces références ; les vis ne sont pas dessinées ; une ferrure vendue avec sa pièce (gonds du portillon et de la porte de service, crochets des limons) est dessinée sans référence, jamais chiffrée à part. |
| `prix.csv` | **La table de prix**, tenue à la main : référence, article, mesure du besoin (u, m, m²), conditionnement, unité d’achat, prix unitaire TTC, date du relevé, type de fournisseur. Aucune récupération automatique. Les portes Thyra n’y sont pas : leur prix est celui de leur fiche (`thyra/`). |
| `produits.csv` | **Le produit réel de chaque référence du nettoyage** (ticket #49), tenu à la main : nature (acheté, débité, sur devis), produit, vendeur, page, cotes, cotes à mesurer à réception, fabrication. Son prix est dans `prix.csv`. |
| `alektor/produits.py` | Lit et valide `produits.csv` (nature, lien vers une fiche, cotes, fabrication) ; la liste d’achat de chaque guide en tire ses liens et ses fiches. |
| `alektor/prix.py` | Lit et valide `prix.csv` (colonnes, mesure, prix, date, référence en double). |
| `alektor/chiffrage.py` | La liste des pièces chiffrée : débit relié aux références de la table, quincaillerie et outils par sous-ensemble, rangés par rubrique (Débit, Quincaillerie, Nettoyage, Portes, Outils) avec un sous-total chacune, pièces sur devis signalées, chutes, un article vendu par lot acheté une fois par sous-ensemble, total daté du relevé le plus ancien ; une ligne sans prix est signalée, jamais comptée à zéro. |
| `alektor/export.py` | Vue 3D glTF binaire (une couleur par matériau réel, grillage et filet en texture de maille), liste des pièces CSV (sans les Réservations ni la quincaillerie dessinée) et tableau des cotes des Réservations CSV, déterministes. Dessine aussi la quincaillerie du coffret de la nourrice, dans le groupe « Lavage » (`quincaillerie_lavage`), que la liste chiffrée compte par ses règles. |
| `alektor/catalogue.py` | Le catalogue de quincaillerie : un modèle 3D détaillé par référence de la catégorie Quincaillerie de la liste chiffrée, construit depuis ses cotes — `VISSERIE` (tête, empreinte, tige, filet figuré en nervures au pas réel ; écrou et rondelles du boulon montés) et `AUTRES` (sabots, étriers, équerres et pieds de poteau en tôle percée de leurs trous de fixation, ferrures, fils, profilés en tronçon de 250 mm, produits dans leur contenant) — et sa fiche (article, quantité totale, achat, conditionnement, prix, sous-ensembles) : `catalogue.glb` (un nœud par référence, fiche dans les `extras`) et `catalogue.csv`, déterministes. Une quincaillerie chiffrée sans cotes est refusée. |
| `alektor/illustrations.py` | Les dessins des pièces retenues du nettoyage (ticket #42) : la vue axonométrique de chaque pièce nommée du modèle, lignes cachées retirées par TechDraw, écrite en SVG déterministe (`nettoyage-<pièce>.svg`) pour la page « Matériel du nettoyage » et son lexique. Une pièce absente du modèle est refusée. |
| `alektor/guides.py` | Les guides de montage du nettoyage, au format de la notice « Monter la porte » de Thyra : par bloc (Tapis et bacs de rétention, Bacs à fientes et filtre, Lavage), des étapes découpées en sous-étapes (image, consignes, pièces, visserie comptée par les règles de la liste chiffrée ou dite fournie avec une pièce). Écrits en JSON (lu par la page du guide), en images SVG (`guide-<bloc>-<étape>-<sous-étape>.svg`), en notice PDF (`guide-<bloc>.pdf`) et avec leur liste d’achat (`guide-<bloc>-pieces.csv`), déterministes. |
| `alektor/notice_pdf.py` | La notice d’un guide à imprimer, porté de Thyra : A4, couverture et sommaire, une page par sous-étape ; les images SVG y sont retracées en vectoriel, un élément SVG inconnu est refusé. |
| `alektor/notice.py` | Le format des guides : `SousEtape`, et pour une sous-étape détaillée (ticket #50) son opération et son `Detail` : cotes (deux points du modèle), trous (diamètre, deux positions depuis un bord nommé, entraxe), lots de fixations, gros plan ; `cotes_de_pose` écrit chaque cote et chaque trou en une phrase numérotée. |
| `alektor/fixations.py` | **L’emplacement de chaque vis, boulon et écrou** du Tapis et des bacs de rétention (`tapis`, ticket #50), des Bacs à fientes et du filtre (`bacs`, ticket #51) et du Lavage (`lavage`, ticket #52), par lot : point, sens, référence et pièce ; celles livrées avec leur pièce (pattes du capot, crochets de la grille) sont dans `FOURNIES`. La liste chiffrée les compte par ses règles ; un test vérifie que les deux sont égales, et qu’aucune vis à bois ne touche l’acier ni une autre vis. |
| `alektor/image_guide.py` | L’image cotée d’une sous-étape (ticket #50) : vue, cotes, trous, visserie repérée, gros plan, vignette « Déjà monté », et dessous les « Cotes de pose » que les numéros cerclés du dessin appellent. Chaque étiquette cherche une place libre ; s’il n’y en a pas, ou si une ligne de cote sort de son cadre, l’image est refusée (`ImageIllisible`). |
| `alektor/guide_tapis.py` | Le guide du Tapis et des bacs de rétention (tickets #45 et #50) : 63 sous-étapes d’une seule opération et leurs cotes, lues sur le modèle. |
| `alektor/guide_bacs.py` | Le guide des Bacs à fientes et du filtre (tickets #46 et #51) : 37 sous-étapes au même format, cotées depuis le bout ou le flanc d’un bras de la console. |
| `alektor/guide_lavage.py` | Le guide du Lavage (tickets #48 et #52) : 71 sous-étapes au même format ; le coffret de la nourrice, ouvert, est dessiné autour de ses organes, cotés depuis un bord de sa plaque, et chaque tube a sa longueur de coupe. |
| `alektor/etapes.py` | Étapes de montage : l’ordre du chantier (des pieux aux accès), une phrase et les groupes posés par étape ; numéro d’étape dans les extras de chaque pièce du .glb, liste des étapes et de leurs pièces dans ceux de la scène. |
| `alektor/dessin.py` | Les vues des plans : projection TechDraw (lignes cachées retirées), coupe par un plan ; mise en page sur une planche A3 (échelle normalisée, cotes, niveaux, cartouche). |
| `alektor/planches.py` | Les plans A3 et leurs aperçus SVG : vue d’ensemble, élévations, châssis et pieux, détails, détail du plénum et de la console (nomenclature du nettoyage repérée sur les vues) ; plan de masse générique (DP2), coupe avec terrain, PHE et marge de 30 cm (DP3), façades et toitures (DP4). Rien qui localise le terrain. |
| `alektor/pdf.py` | Écrivain PDF vectoriel minimal et déterministe (traits, texte Helvetica) : l’export PDF de TechDraw demande l’interface graphique et date les fichiers. Chaque page s’écrit aussi en SVG, l’aperçu de la planche (`apercu-<planche>.svg`) sur la page des plans A3. |
| `alektor/livrables.py` | Écrit les livrables dans un dossier. |
| `comparer_livrables.py` | Contrôle de la CI : les livrables commités correspondent-ils à une régénération ? (voir « Régénérer ») |
| `comparer_dessins.py` | Compare deux SVG ou deux PDF par ce qu’ils montrent (textes, cotes, tracé des traits à un pixel près). |

## Régénérer

FreeCAD 26.3 (même version que la CI) :

```bash
freecadcmd plans/generer.py
```

Sous macOS : `/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd plans/generer.py`.

Les livrables vont dans `docs-site/static/plans/` (publiés avec la documentation) : **commite-les**. Chaque planche PDF y a son aperçu SVG (`apercu-<planche>.svg`), que la page des plans A3 montre et qui ouvre le PDF. `pieces-chiffrees.csv` y prend ses prix dans `prix.csv` : après un relevé, régénère. La CI (`.github/workflows/plans.yml`) relance le script, puis les tests, et échoue s’ils ne correspondent plus au modèle (`comparer_livrables.py`) : les CSV et les JSON octet pour octet, les SVG (aperçus des planches, dessins et guides du nettoyage) et les PDF par ce qu’ils montrent (`comparer_dessins.py` : mêmes textes et mêmes cotes, traits superposés à un pixel près), les `.glb` par ce qu’ils disent du modèle (pièces et leurs données, matériaux, étapes, scénario du nettoyage, Situations des portes, textures, boîte englobante de chaque mesh à 2 mm près), car OCC ne découpe pas une forme, en lignes vues ou en triangles, de la même façon sous macOS et sous Linux.

## Mettre à jour la porte Thyra

`thyra/` est une copie : ni la génération des plans ni la CI ne lisent le dépôt Thyra. Pour la refaire depuis un autre commit de sa branche `main`, avec son SHA complet (git et le réseau sont nécessaires) :

```bash
freecadcmd plans/copier_thyra.py --pass <SHA>
```

Le script télécharge ce commit dans un dossier temporaire, construit la porte avec le modèle de Thyra et réécrit les quatre fichiers. Il garde le cadre, les guidages, le vantail et ce qu’il porte, le capot, la cloison, le boîtier, le levier et le moteur ; il écarte l’électronique (capteurs, bouton et LED compris) et ce que le boîtier ou le capot cache. La visserie n’est pas dans le modèle de Thyra. Une pièce nouvelle est refusée tant qu’elle n’est pas rangée dans `VISIBLES` ou `ECARTEES`, en tête du script. Ensuite, régénère les livrables, lance les tests et commite le tout.

## Tests

Les tests tournent avec le Python de FreeCAD. Une fois, créer le venv depuis lui :

```bash
/Applications/FreeCAD.app/Contents/Resources/bin/python -m venv --system-site-packages plans/.venv
plans/.venv/bin/python -m pip install pytest
```

Puis `/t`, ou `cd plans && .venv/bin/python -m pytest`. `tests/conftest.py` rend les modules FreeCAD importables (`FREECAD_LIB` pour un autre emplacement) et relance la suite sous `freecadcmd`, comme la CI : le calcul des lignes cachées d’OCC (`TableauRejection`, libTKHLR) déborde parfois de son tas et plante au hasard depuis l’interpréteur du venv, pas sous `freecadcmd` (`ALEKTOR_SANS_FREECADCMD=1` garde le venv).
