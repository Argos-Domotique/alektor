"""Deux pièces se chevauchent-elles ? Le même contrôle pour tous les blocs."""


def formes_se_chevauchent(a, b) -> bool:
    """Plus d’un mm³ en commun ; un contact (0,5 mm) ne compte pas."""
    ba, bb = a.BoundBox, b.BoundBox
    if (ba.XMax - 0.5 < bb.XMin or bb.XMax - 0.5 < ba.XMin
            or ba.YMax - 0.5 < bb.YMin or bb.YMax - 0.5 < ba.YMin
            or ba.ZMax - 0.5 < bb.ZMin or bb.ZMax - 0.5 < ba.ZMin):
        return False
    return a.common(b).Volume >= 1.0


def chevauche(piece, autre) -> bool:
    return formes_se_chevauchent(piece.forme, autre.forme)
