# Densité plafonnée sur le plancher intérieur

La spec demandait à la fois un Abri de « 3 × 3 m par défaut » et que « la densité est respectée ». Les deux ne tiennent pas ensemble : 30 poules à 3,3 poules/m² demandent √(30 / 3,3) ≈ 3,02 m de côté, arrondi au module le plus proche (0,50 m), soit 3,0 m. Cela fait 3,33 poules/m² sur l’emprise de 9 m², et 3,85 sur le plancher intérieur (2,79 × 2,79 m, une fois retirés l’ossature et le PVC des murs). Arrondir au module supérieur aurait donné un Abri de 3,5 × 3,5 m : environ 36 % de plancher, de murs et de toit en plus, alors que le premier chiffrage dépasse déjà largement la cible.

On garde donc l’Abri de 3 × 3 m. La densité de 3,3 poules/m² (`densite`) reste la **densité visée** : elle donne la taille de l’Abri, arrondie au module le plus proche. Un **plafond** de 4 poules/m² de plancher intérieur (`densite_max`) n’est jamais dépassé : quand l’arrondi le dépasserait, l’Abri passe au module supérieur (34 poules donnent 3,5 m). Les poules ne passent dans l’Abri que la nuit et le temps de pondre, et le Préau de 16 m² les abrite le jour, même pendant un confinement. À titre de repère, l’élevage biologique admet jusqu’à 6 poules pondeuses par m² à l’intérieur.

Un test vérifie le plafond pour chaque troupeau de 1 à 100 poules, et un autre que le retrait intérieur supposé par `parametres.py` est bien celui des murs dessinés. La planche de vue d’ensemble imprime la densité réelle sur l’emprise et à l’intérieur, et non plus la densité visée arrondie.

Décidé à la revue de la version `plans-abri-preau` (10 décembre 2026).
