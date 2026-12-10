import pytest

from parametres import Parametres, ParametreHorsLimites


def test_valeurs_par_defaut_de_la_spec():
    p = Parametres()
    assert p.nombre_poules == 30
    assert p.densite == pytest.approx(3.3)
    assert p.densite_max == pytest.approx(4.0)
    assert p.hauteur_plancher == pytest.approx(0.80)
    assert p.pente_toit == pytest.approx(15)
    assert p.debord_toit == pytest.approx(0.30)
    assert p.pente_toit_preau == pytest.approx(8)
    assert (p.preau_largeur, p.preau_profondeur) == (4.0, 4.0)
    assert p.bandes_tapis == 2
    assert p.ventilation_par_10_poules == pytest.approx(0.10)
    assert p.nombre_nids == 6


@pytest.mark.parametrize("hauteur", [0.80, 1.20, 1.80])
def test_plancher_dans_les_limites_du_ppri(hauteur):
    assert Parametres(hauteur_plancher=hauteur).hauteur_plancher == hauteur


@pytest.mark.parametrize("hauteur", [0.79, 0.0, 1.81, 3.0])
def test_plancher_hors_limites_refuse_avec_un_message_clair(hauteur):
    with pytest.raises(ParametreHorsLimites) as erreur:
        Parametres(hauteur_plancher=hauteur)
    message = str(erreur.value)
    assert "plancher" in message
    assert "0,80" in message and "1,80" in message
    assert "PPRi" in message


@pytest.mark.parametrize(
    ("poules", "cote"),
    [(30, 3.0), (20, 2.5), (40, 3.5)],
)
def test_taille_abri_depuis_poules_et_densite(poules, cote):
    p = Parametres(nombre_poules=poules)
    assert (p.abri_largeur, p.abri_profondeur) == (cote, cote)


@pytest.mark.parametrize("poules", range(1, 101))
def test_la_densite_interieure_ne_depasse_jamais_le_plafond(poules):
    p = Parametres(nombre_poules=poules, preau_largeur=20.0)
    assert p.densite_interieure <= p.densite_max


def test_l_abri_par_defaut_reste_sous_le_plafond():
    p = Parametres()
    assert p.abri_cote == 3.0
    assert p.plancher_interieur == pytest.approx(2.79 ** 2)
    assert p.densite_interieure == pytest.approx(30 / 2.79 ** 2)
    assert p.densite_interieure <= 4.0


def test_l_abri_passe_au_module_superieur_quand_le_plafond_serait_depasse():
    # √(34 / 3,3) ≈ 3,21 m s’arrondit à 3,0 m : 34 / 2,79² ≈ 4,37 poules/m².
    assert Parametres(nombre_poules=34).abri_cote == 3.5


def test_un_plafond_plus_bas_agrandit_l_abri():
    assert Parametres(densite_max=3.5).abri_cote == 3.5


@pytest.mark.parametrize(
    "champ",
    ["nombre_poules", "densite", "densite_max", "bandes_tapis", "ventilation_par_10_poules", "nombre_nids"],
)
def test_valeur_nulle_refusee(champ):
    with pytest.raises(ParametreHorsLimites):
        Parametres(**{champ: 0})


@pytest.mark.parametrize("pente", [4.9, 0, 45])
def test_pente_du_toit_du_preau_hors_limites_refusee(pente):
    with pytest.raises(ParametreHorsLimites) as erreur:
        Parametres(pente_toit_preau=pente)
    assert "polycarbonate" in str(erreur.value)


def test_preau_qui_ne_deborde_pas_l_abri_refuse():
    with pytest.raises(ParametreHorsLimites) as erreur:
        Parametres(preau_largeur=3.0)
    assert "Préau" in str(erreur.value)


def test_preau_trop_court_refuse():
    with pytest.raises(ParametreHorsLimites) as erreur:
        Parametres(preau_profondeur=1.5)
    assert "Préau" in str(erreur.value)
