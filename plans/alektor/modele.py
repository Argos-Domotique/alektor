"""Le modèle complet, construit depuis les paramètres."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import FreeCAD

from alektor import portes
from alektor.abri import Implantation, abri
from alektor.acces import acces
from alektor.chassis import boulons_des_pieux, chassis
from alektor.nettoyage import nettoyage
from alektor.pignon import console
from alektor.piece import Piece
from alektor.portes import PortePosee
from alektor.preau import preau, trappes
from alektor.reservations import GROUPE as RESERVATIONS
from alektor.reservations import reservations
from parametres import Parametres


@dataclass(frozen=True)
class Modele:
    parametres: Parametres
    pieces: tuple[Piece, ...]
    portes: tuple[PortePosee, ...] = ()  # les portes Thyra, dessinées fermées

    def groupe(self, nom: str) -> list[Piece]:
        return [piece for piece in self.pieces if piece.groupe == nom]

    def groupes(self) -> list[str]:
        """Les groupes, dans l’ordre de première apparition."""
        return list(dict.fromkeys(piece.groupe for piece in self.pieces))

    def quincaillerie(self, sous_ensemble: str) -> list[Piece]:
        """La quincaillerie dessinée qui sert ce sous-ensemble."""
        return [piece for piece in self.pieces if piece.fixation is not None
                and piece.fixation.sous_ensemble == sous_ensemble]

    def debit(self) -> list[tuple[str, str, str, str, int, int]]:
        """La liste brute : (groupe, désignation, section, matériau, longueur de
        découpe, quantité), une ligne par pièce identique. Sans les Réservations
        (on n’achète rien pour elles) ni la quincaillerie dessinée (comptée par
        la liste chiffrée) ; une porte Thyra y est une seule ligne, en tête de
        son groupe : on l’achète entière, d’après la liste de son dépôt."""
        comptes = Counter(
            (p.groupe, p.designation, p.section, p.materiau, p.longueur_mm)
            for p in self.pieces
            if p.groupe != RESERVATIONS and p.fixation is None and not p.kit
        )
        ordre = {groupe: i for i, groupe in enumerate(self.groupes())}
        lignes = [(portes.GROUPE, x.nom, x.section, portes.MATERIAU,
                   round(x.porte.fiche["cadre"]["longueur_mm"]), 1) for x in self.portes]
        lignes += [(*cle, comptes[cle])
                   for cle in sorted(comptes, key=lambda c: (c[1], c[2], -c[4]))]
        return sorted(lignes, key=lambda l: ordre[l[0]])

    def boite(self, groupe: str) -> FreeCAD.BoundBox:
        boite = FreeCAD.BoundBox()
        for piece in self.groupe(groupe):
            boite.add(piece.forme.BoundBox)
        return boite


def construire(parametres: Parametres) -> Modele:
    p = parametres
    pieces = chassis(
        p.abri_largeur * 1000, p.abri_profondeur * 1000, p.hauteur_plancher * 1000
    )
    pieces += abri(p)
    posees = (Implantation(p).porte_des_poules(), *trappes(p))
    for porte in posees:
        pieces += porte.pieces()
    pieces += preau(p)
    pieces += acces(p)
    pieces += console(p)
    pieces += nettoyage(p)
    pieces += reservations(p)
    pieces += boulons_des_pieux([x for x in pieces if x.designation == "Pieu vissé"])
    # La quincaillerie dessinée en dernier : son groupe ferme la liste.
    pieces = ([x for x in pieces if x.fixation is None]
              + [x for x in pieces if x.fixation is not None])
    return Modele(p, tuple(pieces), posees)
