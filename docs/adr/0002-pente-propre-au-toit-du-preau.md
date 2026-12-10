# Pente propre au toit du préau

La spec donnait une seule pente (15°) aux deux toits. Le toit du préau descend vers les parcs et son point haut est contre la façade de l’abri, là où sont les sorties d’air hautes (sous le point haut du toit de l’abri). À 15°, il monte de 1,07 m sur 4 m et masque le bas de ces sorties (17 cm sur 25 avec 20 poules). Le toit du préau a donc sa propre pente, **8° par défaut** (paramètre `pente_toit_preau`, refusé sous 5°, minimum du polycarbonate alvéolaire), et ses chevrons sont pendus à la sablière arrière par des étriers au lieu de reposer dessus, pour gagner la hauteur de la sablière. Le toit de l’abri garde 15°.

Le toit du préau doit aussi laisser 2,00 m au-dessus du palier de la porte de service (au niveau du sol de l’abri) : avec un plancher haut, il monte, et son point bas dépasse alors les 2,10 m minimum (2,42 m par défaut). Un test vérifie, pour chaque jeu de paramètres, que le toit du préau reste sous les sorties d’air hautes.

Décidé pendant le ticket « Préau : structure, toit, grillage et filet » de la version `plans-abri-preau` (10 décembre 2026).
