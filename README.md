# Alektor

**Le poulailler connecté d’ArgOS.**

Alektor est un poulailler pour une trentaine de poules, conçu dès le premier plan pour fonctionner seul : les portes s’ouvrent et se ferment au rythme du soleil, l’abri se nettoie sans qu’on y touche, et chaque besoin (grain, eau, œufs) se mesure. Il rejoint [ArgOS](https://github.com/UlyssouLV/ArgOS), la plateforme domotique auto-hébergée, qui affiche son état et, à terme, ajuste ses règles.

Le nom vient du grec ancien *ἀλέκτωρ*, « coq » : Alektryon, chargé de monter la garde et d’annoncer le lever du soleil, fut changé en coq pour s’être endormi. Comme Argos, il veille.

## Ce que contient ce dépôt

- **La conception** : l’abri, le préau, les parcs et la maternité, modélisés en code dans FreeCAD. Les plans cotés, la vue 3D et la liste des pièces (avec la quincaillerie et les outils) se régénèrent quand un paramètre change (nombre de poules, hauteur du plancher…).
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

Rien n’est construit physiquement tant que les portes et le nettoyage automatiques ne sont pas développés et validés sur un banc d’essai.
