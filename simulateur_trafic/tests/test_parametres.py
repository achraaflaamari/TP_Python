"""Tests paramétrés pour le simulateur de trafic (TP3, partie 1.2).

Utilise @pytest.mark.parametrize pour couvrir au moins cinq cas différents
d'une même fonctionnalité :
- 2 cas normaux ;
- 1 cas limite ;
- 2 cas invalides ou particuliers.

La fonctionnalité testée est la validation de la vitesse à la création
d'un véhicule et lors de l'avancement (dépassement de limite).
"""

from __future__ import annotations

import pytest

from al_traffic_simulator.core.exceptions import RoutePleineError, VitesseInvalideError
from al_traffic_simulator.models.route import Route
from al_traffic_simulator.models.vehicule import Vehicule


# ============================================================================
# 1. VALIDATION DE LA VITESSE À LA CRÉATION D'UN VÉHICULE (paramétré)
# ============================================================================
# 5 cas : 2 normaux, 1 limite, 2 invalides/particuliers

@pytest.mark.parametrize(
    "vitesse_attendue, cas",
    [
        (50.0, "normal_haute_ville"),        # cas normal 1 : vitesse urbaine
        (130.0, "normal_autoroute"),         # cas normal 2 : vitesse autoroute
        (0.0, "limite_vehicule_arrete"),     # cas limite : vitesse nulle
    ],
)
def test_creation_vehicule_vitesse_parametree(
    vitesse_attendue: float, cas: str, route_valide
):
    """Création d'un véhicule : chaque vitesse valide est conservée exactement."""
    v = Vehicule(identifiant=f"V-{cas}", vitesse=vitesse_attendue, route_actuelle=route_valide)
    # Résultat attendu explicite pour chaque cas
    assert v.vitesse == vitesse_attendue, f"cas={cas}"
    assert v.route_actuelle is route_valide, f"cas={cas}"


@pytest.mark.parametrize(
    "vitesse_invalide, cas",
    [
        (-0.1, "invalide_legèrement_negative"),  # cas invalide 1
        (-120.0, "invalide_tres_negative"),      # cas particulier 2 : valeur extrême
    ],
)
def test_creation_vehicule_vitesse_invalide_parametree(vitesse_invalide: float, cas: str):
    """Création d'un véhicule : une vitesse négative doit lever VitesseInvalideError.

    VitesseInvalideError hérite de ValueError : les tests du TP2 attrapant
    ValueError restent donc valides.
    """
    with pytest.raises(VitesseInvalideError, match="vitesse .* ne peut pas être négative"):
        Vehicule(identifiant=f"V-{cas}", vitesse=vitesse_invalide)


# ============================================================================
# 2. AVANCEMENT DU VÉHICULE SELON DIVERS PAS DE TEMPS (paramétré, fixtures)
# ============================================================================
# 72 km/h = 20 m/s -> distance = 20 * delta_t

@pytest.mark.parametrize(
    "delta_t, deplacement_attendu, cas",
    [
        (10.0, 200.0, "normal_pas_complet"),   # cas normal 1
        (2.5, 50.0, "normal_pas_partiel"),     # cas normal 2
        (0.0, 0.0, "limite_pas_nul"),          # cas limite
    ],
)
def test_avancer_parametree(delta_t, deplacement_attendu, cas, vehicule_valide):
    """Le véhicule avance exactement de (vitesse/3.6) * delta_t sur sa route."""
    position_initiale = vehicule_valide.position  # 100.0 m
    vehicule_valide.avancer(delta_t)
    # Résultat attendu explicite : position initiale + déplacement théorique
    assert vehicule_valide.position == pytest.approx(
        position_initiale + (vehicule_valide.vitesse / 3.6) * delta_t
    ), f"cas={cas}"
    assert vehicule_valide.distance_parcourue == pytest.approx(
        deplacement_attendu
    ), f"cas={cas}"


@pytest.mark.parametrize(
    "delta_t_negative, cas",
    [
        (-1.0, "invalide_petit_pas_negatif"),   # cas invalide 1
        (-60.0, "particulier_tour_rembobine"),  # cas particulier 2
    ],
)
def test_avancer_delta_t_invalide_parametree(delta_t_negative, cas, vehicule_valide):
    """Un pas de temps négatif doit lever une ValueError (message du TP2)."""
    position_avant = vehicule_valide.position
    with pytest.raises(ValueError, match="delta_t ne peut pas être négatif"):
        vehicule_valide.avancer(delta_t_negative)
    # invariant : l'état n'est pas modifié après l'exception
    assert vehicule_valide.position == position_avant


# ============================================================================
# 3. TAUX D'OCCUPATION D'UNE ROUTE SELON SA CAPACITÉ (paramétré, fixture)
# ============================================================================

@pytest.mark.parametrize(
    "nb_vehicules, capacite, occupation_attendue, cas",
    [
        (2, 4, 0.5, "normal_moitie"),     # cas normal 1
        (4, 4, 1.0, "normal_pleine"),     # cas normal 2
        (0, 4, 0.0, "limite_vide"),       # cas limite
    ],
)
def test_taux_occupation_parametree(nb_vehicules, capacite, occupation_attendue, cas):
    """Le taux d'occupation est exactement nb_vehicules / capacite."""
    route = Route(nom=f"R-{cas}", longueur=1000.0, limite_vitesse=50.0, capacite=capacite)
    for i in range(nb_vehicules):
        route.ajouter_vehicule(Vehicule(f"V{i}"))
    assert route.taux_occupation() == pytest.approx(occupation_attendue), f"cas={cas}"


@pytest.mark.parametrize(
    "excedent, cas",
    [
        (1, "particulier_1_de_plus"),   # particulier 1 : 1 au-delà de la capacité
        (3, "particulier_3_de_plus"),   # particulier 2 : nettement au-delà
    ],
)
def test_ajout_au_dela_de_la_capacite_parametree(excedent, cas, route_valide):
    """Cas particuliers : ajouter plus de véhicules que la capacité est refusé.

    La route ValueError hérite ErreurSimulateur ; RoutePleineError est l'exception
    métier spécifique (TP3, partie 2).
    """
    capacite = route_valide.capacite  # 10
    for i in range(capacite):
        route_valide.ajouter_vehicule(Vehicule(f"V{i}"))
    with pytest.raises(RoutePleineError, match="capacite|pleine"):
        route_valide.ajouter_vehicule(Vehicule("V_en_excès"))
    # invariant : la route n'a pas changé (toujours exactement la capacité)
    assert len(route_valide.vehicules) == capacite
