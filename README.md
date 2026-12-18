# Alektor

**Le poulailler connecté d’ArgOS.**

Alektor est un poulailler pour une trentaine de poules, conçu dès le premier plan pour fonctionner seul : les portes s’ouvrent et se ferment au rythme du soleil, l’abri se nettoie sans qu’on y touche, et chaque besoin (grain, eau, œufs) se mesure. Il rejoint [ArgOS](https://github.com/UlyssouLV/ArgOS), la plateforme domotique auto-hébergée, qui affiche son état et, à terme, ajuste ses règles.

Le nom vient du grec ancien *ἀλέκτωρ*, « coq » : Alektryon, chargé de monter la garde et d’annoncer le lever du soleil, fut changé en coq pour s’être endormi. Comme Argos, il veille.

<!-- sync:avancement-feuille-de-route -->
<p align="center">
  <a href="docs/dev/feuille-de-route/feuille-de-route-dev.md"><img src="docs/img/avancement-feuille-de-route.svg" alt="Feuille de route : 23 % (3 versions livrées sur 13, 10 restantes)" width="760" /></a>
</p>
<p align="center">
  <b>Ouvrables maintenant</b><br />
  Choisir le coffret technique et le câblage et les dessiner <i>(Prochaine)</i><br />
  Guide de montage par bloc<br />
  Plans de la maternité et des parcs<br />
  Inventaire des poules et des coqs<br />
  Rendu photoréaliste de la vue 3D
</p>
<p align="center">
  <a href="docs/dev/feuille-de-route/feuille-de-route-dev.md"><img src="https://img.shields.io/badge/ouvrables-5-1b6b3a?style=for-the-badge" alt="5 versions ouvrables" /></a>
  <a href="docs/dev/feuille-de-route/feuille-de-route-dev.md"><img src="https://img.shields.io/badge/bloqu%C3%A9es-5-1e3a5f?style=for-the-badge" alt="5 versions bloquées" /></a>
  <a href="docs/dev/feuille-de-route/feuille-de-route-dev.md"><img src="https://img.shields.io/badge/feuille_de_route-%E2%86%92-0f2338?style=for-the-badge" alt="Toute la feuille de route" /></a>
</p>
<!-- /sync:avancement-feuille-de-route -->

## Ce que contient ce dépôt

- **La conception** : l’abri et le préau, modélisés en code dans FreeCAD (la maternité et les parcs viendront ensuite). Les plans A3 cotés (dont les pièces de la déclaration préalable), la vue 3D et la liste des pièces chiffrée (avec la quincaillerie et les outils) se régénèrent quand un paramètre change (nombre de poules, hauteur du plancher…), et se consultent sur [la documentation](https://argos-domotique.github.io/alektor/docs/features/plans-abri-preau). Le [matériel du nettoyage](https://argos-domotique.github.io/alektor/docs/features/materiel-nettoyage) y est comparé, choisi et animé, et trois guides disent comment le monter pas à pas. Les trois portes automatiques [Thyra](https://github.com/Argos-Domotique/thyra) y sont dessinées, chiffrées et animées jour et nuit, avec leur planche et leur guide de pose.
- **L’automatisation** : le boîtier qui pilote les portes, le nettoyage et les mesures, avec ses propres règles. Le poulailler reste sûr même si ArgOS est arrêté.
- **La feuille de route** : ce qui arrive, version par version, dans [`docs/dev/feuille-de-route/feuille-de-route-dev.md`](docs/dev/feuille-de-route/feuille-de-route-dev.md).

## Le poulailler en bref

| Élément | Choix |
| --- | --- |
| Effectif | 30 poules, 2 coqs |
| Abri | 3 × 3 m, sur pieux vissés, plancher surélevé réglable (0,80 à 1,80 m), démontable |
| Sol de l’abri | Caillebotis en panneaux amovibles, tapis à fientes motorisé dessous |
| Nettoyage | Tapis chaque jour ; trempage puis rinçage par zones chaque semaine |
| Préau | 4 × 4 m couvert, sas entre l’abri et les parcs ; mangeoires et abreuvoirs |
| Parcs | Deux parcs de 10 × 15 m, ouverts une semaine sur deux |
| Portes automatiques | Abri → préau, préau → parc A, préau → parc B |
| Maternité | 3 modules (couvaison puis élevage des poussins) |

Le détail des choix et leurs raisons : [`docs/contexte.md`](docs/contexte.md). Le vocabulaire : [`docs/glossaire.md`](docs/glossaire.md).

## Démarrer

Le dépôt suit le cycle du pack `agents/` (voir [`AGENTS.md`](AGENTS.md)) :

1. **« Augmente la feuille de route de dev »** (`/afr`) pour planifier une version.
2. **« Ouvre la version »** pour la spécifier et créer ses tickets.
3. `/implement` sur chaque ticket, puis **« Finalise la version »**.

Les plans se régénèrent avec `freecadcmd plans/generer.py` après un changement de `plans/parametres.py` ; voir [`plans/README.md`](plans/README.md).

Rien n’est construit physiquement tant que les portes et le nettoyage automatiques ne sont pas développés et validés sur un banc d’essai.
