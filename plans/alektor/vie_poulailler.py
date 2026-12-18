"""Le Scénario du poulailler : deux semaines de vie que le site joue en boucle, ≈ 4 s
par jour (spec `choix-portes`, ticket #58).

C’est une **illustration avec des heures d’exemple, pas le programme du boîtier**.
Chaque jour, de minuit à minuit, est une suite de moments : ses heures, sa durée à
l’écran, la lumière à son début et à sa fin, la Situation des portes (`situations.py`),
une phrase, et les phases du scénario du nettoyage (`scenario.py`, par leur numéro)
dont il rejoue les mouvements en version courte. `confinement` porte la Situation et
la phrase qui les remplacent quand les Parcs restent fermés.

Un vantail glisse pendant le moment qui change sa Situation : le soir finit donc au
coucher, toutes les portes fermées. L’export l’écrit dans les extras de la scène.
"""

from __future__ import annotations

from alektor.scenario import AVANCE, PHASES, SEMAINES
from alektor.situations import CONFINEMENT, JOUR_DE_PARC, NUIT

AVERTISSEMENT = ("Une illustration avec des heures d’exemple (lever à 8 h, coucher à 20 h), "
                 "pas le programme du boîtier.")
LEVER_H, COUCHER_H = 8, 20
JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
JOUR_DU_LAVAGE = "mercredi"
# Le Parc ouvert : celui qui ne se repose pas (scenario.SEMAINES).
PARC_OUVERT = {semaine: next(parc for parc in JOUR_DE_PARC if parc != repos)
               for semaine, repos in SEMAINES.items()}

NUMEROS = {nom: numero for numero, (nom, _) in enumerate(PHASES, start=1)}
TAPIS = (NUMEROS[AVANCE],)
FACADE = (NUMEROS["Lavage de la zone façade"],)
ARRIERE = (NUMEROS["Lavage de la zone arrière"],)
# Ce qui suit le lavage, joué d’un coup : bacs de rétention, solides, eau filtrée.
SUITES = tuple(n for n in NUMEROS.values() if n not in TAPIS + FACADE + ARRIERE)


def _moment(debut_h: float, fin_h: float, duree_s: float, lumiere: tuple[int, int],
            normal: tuple[str, str], confinement: tuple[str, str], phases=()) -> dict:
    """`normal` et `confinement` : la Situation et la phrase."""
    return {"debut_h": debut_h, "fin_h": fin_h, "duree_s": duree_s, "lumiere": list(lumiere),
            "situation": normal[0], "phrase": normal[1],
            "confinement": {"situation": confinement[0], "phrase": confinement[1]},
            "phases": list(phases)}


def _moments(semaine: str, lavage: bool) -> list[dict]:
    parc, repos = PARC_OUVERT[semaine], SEMAINES[semaine]

    def nuit(debut_h, fin_h, duree_s):
        etat = (NUIT, "il fait nuit, toutes les portes sont fermées.")
        return _moment(debut_h, fin_h, duree_s, (0, 0), etat, etat)

    def jour(debut_h, fin_h, duree_s, phrase, phrase_confinement, phases=(), lumiere=(1, 1)):
        return _moment(debut_h, fin_h, duree_s, lumiere, (JOUR_DE_PARC[parc], phrase),
                       (CONFINEMENT, phrase_confinement), phases)

    fermes = "les deux Parcs restent fermés"
    soir = (NUIT, "la nuit tombe, toutes les portes se ferment.")
    moments = [
        nuit(0, LEVER_H, 0.6),
        jour(LEVER_H, 8.5, 0.6,
             f"le jour se lève, la porte des poules et la trappe vers le {parc} s’ouvrent.",
             f"le jour se lève, la porte des poules s’ouvre, {fermes}.", lumiere=(0, 1)),
        jour(8.5, 9, 0.9,
             f"le tapis avance et évacue les fientes de la nuit, le {parc} est ouvert.",
             f"le tapis avance et évacue les fientes de la nuit, {fermes}.", TAPIS),
    ]
    libre_des = 9
    if lavage:
        for k, (phases, duree_s, action) in enumerate((
                (FACADE, 0.8, "lavage de la zone façade"),
                (ARRIERE, 0.8, "lavage de la zone arrière"),
                (SUITES, 1.0, "fin du lavage, les solides vont aux bacs à fientes et l’eau "
                              f"filtrée au drain du {repos}"))):
            moments.append(jour(9 + k / 2, 9.5 + k / 2, duree_s,
                                f"{action}, pendant que les poules sont dehors.",
                                f"{action}, pendant que les poules sont sous le préau.", phases))
        libre_des = 10.5
    return moments + [
        jour(libre_des, COUCHER_H - 0.5, 0.5 if lavage else 0.9,
             f"le {parc} est ouvert, le {repos} se repose.",
             f"les poules restent sous le préau, {fermes}."),
        _moment(COUCHER_H - 0.5, COUCHER_H, 0.6, (1, 0), soir, soir),
        nuit(COUCHER_H, 24, 0.4),
    ]


def vie_poulailler() -> dict:
    """Le scénario, tel que l’export l’écrit : semaine paire puis impaire, du lundi au
    dimanche."""
    return {
        "avertissement": AVERTISSEMENT,
        "lever_h": LEVER_H,
        "coucher_h": COUCHER_H,
        "jours": [{"semaine": semaine, "jour": jour,
                   "moments": _moments(semaine, jour == JOUR_DU_LAVAGE)}
                  for semaine in SEMAINES for jour in JOURS],
    }
