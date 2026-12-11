"""Le seul fichier de paramètres du poulailler.

Change une valeur par défaut ci-dessous, puis relance la génération :

    freecadcmd plans/generer.py

Longueurs en mètres, angles en degrés. Une valeur hors des limites (en
particulier un plancher hors de 0,80–1,80 m, règle du PPRi) est refusée avec un
message qui dit pourquoi.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

# Plancher de l’Abri : PHE + 30 cm (PPRi). La PHE n’est pas connue : 0,80 m par
# défaut, réglable de 0,80 à 1,80 m.
PLANCHER_MIN = 0.80
PLANCHER_MAX = 1.80
# Le plancher est à PHE + 30 cm : la PHE que les plans supposent s’en déduit.
# Tout ce qui craint l’eau (coffret, bac à fientes, filtre) reste au-dessus.
MARGE_PHE = 0.30


# Le Préau : ses poteaux arrière se tiennent à côté de l’Abri.
PREAU_DEBORD_MIN = 0.25
PREAU_PROFONDEUR_MIN = 2.0
PENTE_POLYCARBONATE_MIN = 5.0

# Retrait de la face intérieure des murs de l’Abri depuis leur face extérieure
# d’ossature (ossature 95 mm + PVC 10 mm, abri.INT) : le plancher intérieur
# perd deux fois cette épaisseur sur chaque côté (ADR 0003).
RETRAIT_INTERIEUR = 0.105


class ParametreHorsLimites(ValueError):
    """Un paramètre sort des limites admises (PPRi ou bon sens)."""


def _m(valeur: float) -> str:
    """0.8 → « 0,80 m »."""
    return f"{valeur:.2f}".replace(".", ",") + " m"


@dataclass(frozen=True)
class Parametres:
    # Le troupeau : la taille de l’Abri s’en déduit.
    nombre_poules: int = 30
    densite: float = 3.3  # poules par m², visée : donne la taille de l’Abri
    # Plafond, en poules par m² de plancher intérieur : jamais dépassé, l’Abri
    # passe au module supérieur plutôt (ADR 0003).
    densite_max: float = 4.0

    # Le plancher de l’Abri : dessus du châssis acier, au-dessus de PHE + 30 cm.
    hauteur_plancher: float = 0.80

    # Les toits : la pente de l’Abri, le débord des deux.
    pente_toit: float = 15.0  # degrés
    debord_toit: float = 0.30

    # Le Préau. Il déborde l’Abri d’au moins PREAU_DEBORD_MIN de chaque côté.
    # La profondeur est un minimum : le Préau s’allonge pour que la Rampe des
    # poules y tienne (4,90 m pour un plancher à 1,80 m).
    preau_largeur: float = 4.0
    preau_profondeur: float = 4.0
    # Pente propre au toit du Préau (polycarbonate : 5° au moins). À 15° comme
    # l’Abri, son point haut masquerait les sorties d’air hautes de la façade.
    pente_toit_preau: float = 8.0

    # Le Tapis à fientes sous le caillebotis.
    bandes_tapis: int = 2

    # L’épandage de l’eau de lavage : un drain annelé perforé Ø 80 par Parc,
    # de cette longueur (chiffré ; les plans le dessinent jusqu’à la console).
    longueur_drain: float = 25.0

    # Module des panneaux : le côté de l’Abri en est un multiple.
    module_panneaux: float = 0.5

    # Ventilation de l’Abri : section des entrées basses, et autant pour les
    # sorties hautes, en m² par tranche de 10 poules.
    ventilation_par_10_poules: float = 0.10

    # Nids à œufs roulants, sur le mur latéral (Pignon technique), en 2 rangées.
    nombre_nids: int = 6

    def __post_init__(self) -> None:
        if not PLANCHER_MIN <= self.hauteur_plancher <= PLANCHER_MAX:
            raise ParametreHorsLimites(
                f"Hauteur du plancher {_m(self.hauteur_plancher)} refusée : le "
                f"PPRi impose un plancher au-dessus de la PHE + 30 cm, réglable "
                f"de {_m(PLANCHER_MIN)} à {_m(PLANCHER_MAX)}."
            )
        for champ in (
            "nombre_poules",
            "densite",
            "densite_max",
            "bandes_tapis",
            "longueur_drain",
            "module_panneaux",
            "preau_largeur",
            "preau_profondeur",
            "ventilation_par_10_poules",
            "nombre_nids",
        ):
            if getattr(self, champ) <= 0:
                raise ParametreHorsLimites(
                    f"Le paramètre {champ} doit être strictement positif "
                    f"(reçu {getattr(self, champ)})."
                )
        if not 0 < self.pente_toit < 45:
            raise ParametreHorsLimites(
                f"Pente du toit {self.pente_toit}° refusée : entre 0 et 45°."
            )
        if not PENTE_POLYCARBONATE_MIN <= self.pente_toit_preau < 45:
            raise ParametreHorsLimites(
                f"Pente du toit du Préau {self.pente_toit_preau}° refusée : le "
                f"polycarbonate demande au moins {PENTE_POLYCARBONATE_MIN:.0f}° "
                f"(et moins de 45°)."
            )
        if self.preau_largeur < self.abri_largeur + 2 * PREAU_DEBORD_MIN:
            raise ParametreHorsLimites(
                f"Préau de {_m(self.preau_largeur)} de large refusé pour un Abri "
                f"de {_m(self.abri_largeur)} : il doit déborder l’Abri d’au moins "
                f"{_m(PREAU_DEBORD_MIN)} de chaque côté, pour que ses poteaux "
                f"arrière se tiennent à côté de l’Abri et pas devant ses portes."
            )
        if self.preau_profondeur < PREAU_PROFONDEUR_MIN:
            raise ParametreHorsLimites(
                f"Préau de {_m(self.preau_profondeur)} de profondeur refusé : au "
                f"moins {_m(PREAU_PROFONDEUR_MIN)} (palier de la porte de service, "
                f"portes des Parcs)."
            )
        if self.debord_toit < 0:
            raise ParametreHorsLimites("Le débord du toit ne peut pas être négatif.")

    @property
    def phe(self) -> float:
        """La PHE supposée : le plancher moins la marge de 30 cm du PPRi."""
        return round(self.hauteur_plancher - MARGE_PHE, 3)

    @property
    def abri_cote(self) -> float:
        """Côté de l’Abri carré : √(poules / densité), arrondi au module le plus
        proche (30 poules à 3,3/m² → 3,0 m), puis agrandi d’un module tant que le
        plancher intérieur dépasse densite_max (34 poules → 3,5 m)."""
        cote = math.sqrt(self.nombre_poules / self.densite)
        modules = max(1, round(cote / self.module_panneaux))
        while (self.nombre_poules
               > self.densite_max * self._interieur(modules * self.module_panneaux)):
            modules += 1
        return round(modules * self.module_panneaux, 3)

    @staticmethod
    def _interieur(cote: float) -> float:
        """Surface du plancher intérieur, en m², d’un Abri carré de ce côté."""
        return max(0.0, cote - 2 * RETRAIT_INTERIEUR) ** 2

    @property
    def plancher_interieur(self) -> float:
        """Surface du plancher entre les faces intérieures des murs, en m²."""
        return self._interieur(self.abri_cote)

    @property
    def densite_interieure(self) -> float:
        """Poules par m² de plancher intérieur : au plus densite_max."""
        return self.nombre_poules / self.plancher_interieur

    @property
    def abri_largeur(self) -> float:
        """Le long de la façade (côté Préau)."""
        return self.abri_cote

    @property
    def abri_profondeur(self) -> float:
        """De la façade vers l’arrière (sens de la pente du toit)."""
        return self.abri_cote
