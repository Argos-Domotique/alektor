# Plans FreeCAD

Le modèle paramétrique de l’Abri et du Préau, en Python, piloté par FreeCAD.

| Fichier | Rôle |
| --- | --- |
| `parametres.py` | **Le seul fichier de paramètres** : nombre de poules, densité, hauteur du plancher (0,80–1,80 m, PPRi), pente du toit de l’Abri et du Préau, débord, Préau, bandes du Tapis, ventilation par 10 poules, nombre de nids. |
| `generer.py` | Script `freecadcmd` : régénère tous les livrables. |
| `alektor/modele.py` | Construit le modèle (liste de pièces) depuis les paramètres. |
| `alektor/chassis.py` | Châssis acier galvanisé et pieux vissés ; hypothèses de dimensionnement. |
| `alektor/preau.py` | Le Préau (qui s’allonge si la Rampe n’y tient pas) : poteaux sur pieux, sablières, chevrons, toit en polycarbonate opale, grillage, filet, jupe anti-renard, portillon, portes des Parcs ; l’enclos et sa surface de confinement. |
| `alektor/acces.py` | Les accès sous le Préau : la Rampe des poules (volées, paliers sur pieux, tasseaux, garde-corps) et le palier de la porte de service avec son escalier de meunier démontable ; la profondeur qu’ils demandent au Préau. |
| `alektor/abri.py` | L’Abri : ossature bois, plancher en caillebotis, murs en couches, toit, fenêtres, portes, ventilation, perchoirs et nids. |
| `alektor/piece.py` | Une pièce : forme FreeCAD et débit (désignation, section, longueur) ; `Collecte` les range par groupe et les nomme. |
| `alektor/export.py` | Vue 3D glTF et liste des pièces CSV, déterministes. |
| `alektor/livrables.py` | Écrit les livrables dans un dossier. |

## Régénérer

FreeCAD 26.3 (même version que la CI) :

```bash
freecadcmd plans/generer.py
```

Sous macOS : `/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd plans/generer.py`.

Les livrables vont dans `docs-site/static/plans/` (publiés avec la documentation) : **commite-les**. La CI (`.github/workflows/plans.yml`) relance le script et échoue s’ils ne correspondent plus au modèle.

## Tests

Les tests tournent avec le Python de FreeCAD. Une fois, créer le venv depuis lui :

```bash
/Applications/FreeCAD.app/Contents/Resources/bin/python -m venv --system-site-packages plans/.venv
plans/.venv/bin/python -m pip install pytest
```

Puis `/t`, ou `cd plans && .venv/bin/python -m pytest`. `tests/conftest.py` rend les modules FreeCAD importables (`FREECAD_LIB` pour un autre emplacement). La CI lance la même suite sous `freecadcmd`.
