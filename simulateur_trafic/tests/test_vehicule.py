"""Tests unitaires pour le module Vehicule.

Couvre les cas nominaux, limites, invalides et de cohérence
conformément aux spécifications du TP2.
"""

import pytest
from al_traffic_simulator.models.vehicule import Vehicule
from al_traffic_simulator.models.route import Route


# ============================================================================
# 1. CAS NOMINAUX
# ============================================================================

def test_creation_vehicule_valide():
    """Vérifie la création d'un véhicule avec des données valides explicites."""
    route = Route(nom="R1", longueur=1000.0, limite_vitesse=90.0)
    v = Vehicule(identifiant="V-100", position=50.0, vitesse=70.0, route_actuelle=route)

    assert v.identifiant == "V-100"
    assert v.position == 50.0
    assert v.vitesse == 70.0
    assert v.route_actuelle == route
    assert v.distance_parcourue == 0.0
    assert v.temps_parcours == 0.0


def test_creation_vehicule_valeurs_par_defaut():
    """Vérifie la création avec les valeurs par défaut et génération de l'ID."""
    v = Vehicule()
    assert v.identifiant.startswith("V-")
    assert v.position == 0.0
    assert v.vitesse == 50.0
    assert v.route_actuelle is None


def test_avancer_nominal():
    """Vérifie le déplacement nominal du véhicule selon la formule v * dt."""
    route = Route(nom="R1", longueur=1000.0, limite_vitesse=90.0)
    v = Vehicule(identifiant="V1", position=0.0, vitesse=72.0, route_actuelle=route)

    # 72 km/h = 20 m/s -> en 10s le véhicule parcourt 200m
    v.avancer(10.0)

    assert v.position == pytest.approx(200.0)
    assert v.distance_parcourue == pytest.approx(200.0)
    assert v.temps_parcours == pytest.approx(10.0)


def test_changer_de_route_nominal():
    """Vérifie le changement de route nominal vers une nouvelle route."""
    r1 = Route(nom="R1", longueur=1000.0, limite_vitesse=100.0)
    r2 = Route(nom="R2", longueur=800.0, limite_vitesse=60.0)
    v = Vehicule(identifiant="V1", position=500.0, vitesse=90.0)

    v.changer_de_route(r1, position=100.0)
    assert v.route_actuelle == r1
    assert v.position == 100.0
    assert v in r1.vehicules

    # Changement vers r2 (limite 60 km/h < 90 km/h)
    v.changer_de_route(r2, position=0.0)
    assert v.route_actuelle == r2
    assert v not in r1.vehicules
    assert v in r2.vehicules
    assert v.position == 0.0
    assert v.vitesse == 60.0


# ============================================================================
# 2. CAS LIMITES
# ============================================================================

def test_vitesse_nulle():
    """Cas limite : véhicule à l'arrêt (vitesse = 0)."""
    route = Route(nom="R1", longueur=500.0, limite_vitesse=50.0)
    v = Vehicule(position=10.0, vitesse=0.0, route_actuelle=route)

    v.avancer(60.0)
    assert v.position == 10.0
    assert v.distance_parcourue == 0.0
    assert v.temps_parcours == 60.0


def test_delta_t_nul():
    """Cas limite : pas de temps nul (delta_t = 0)."""
    route = Route(nom="R1", longueur=500.0, limite_vitesse=50.0)
    v = Vehicule(position=50.0, vitesse=60.0, route_actuelle=route)

    v.avancer(0.0)
    assert v.position == 50.0
    assert v.distance_parcourue == 0.0
    assert v.temps_parcours == 0.0


def test_avancer_plafonnement_fin_de_route():
    """Cas limite : le véhicule dépasse la longueur de la route."""
    route = Route(nom="R1", longueur=300.0, limite_vitesse=90.0)
    v = Vehicule(position=200.0, vitesse=72.0, route_actuelle=route)

    # 72 km/h = 20 m/s -> en 10s: +200m (position théorique 400m > 300m)
    v.avancer(10.0)
    assert v.position == 300.0
    assert v.distance_parcourue == pytest.approx(200.0)


def test_changer_de_route_extremites():
    """Cas limite : changement de route positionné exactement à 0 ou à la longueur max."""
    route = Route(nom="R1", longueur=500.0, limite_vitesse=70.0)
    v = Vehicule()

    v.changer_de_route(route, position=0.0)
    assert v.position == 0.0

    v.changer_de_route(route, position=500.0)
    assert v.position == 500.0


# ============================================================================
# 3. CAS INVALIDES
# ============================================================================

def test_position_negative_leve_erreur():
    """Cas invalide : instanciation avec une position négative."""
    with pytest.raises(ValueError, match="position .* ne peut pas être négative"):
        Vehicule(position=-1.0)


def test_vitesse_negative_leve_erreur():
    """Cas invalide : instanciation avec une vitesse négative."""
    with pytest.raises(ValueError, match="vitesse .* ne peut pas être négative"):
        Vehicule(vitesse=-50.0)


def test_avancer_delta_t_negatif_leve_erreur():
    """Cas invalide : avancer avec un pas de temps négatif."""
    route = Route(nom="R1", longueur=500.0, limite_vitesse=50.0)
    v = Vehicule(route_actuelle=route)
    with pytest.raises(ValueError, match="delta_t ne peut pas être négatif"):
        v.avancer(-10.0)


def test_changer_de_route_sans_route_leve_erreur():
    """Cas invalide : nouvelle_route passée à None."""
    v = Vehicule()
    with pytest.raises(TypeError, match="ne peut pas être None"):
        v.changer_de_route(None)


def test_changer_de_route_position_negative_leve_erreur():
    """Cas invalide : position négative sur la nouvelle route."""
    route = Route(nom="R1", longueur=500.0, limite_vitesse=50.0)
    v = Vehicule()
    with pytest.raises(ValueError, match="Position invalide"):
        v.changer_de_route(route, position=-5.0)


def test_changer_de_route_position_superieure_longueur_leve_erreur():
    """Cas invalide : position au-delà de la longueur de la nouvelle route."""
    route = Route(nom="R1", longueur=500.0, limite_vitesse=50.0)
    v = Vehicule()
    with pytest.raises(ValueError, match="Position invalide"):
        v.changer_de_route(route, position=550.0)


# ============================================================================
# 4. COHÉRENCE
# ============================================================================

def test_vehicule_sans_route_n_avance_pas():
    """Cohérence : un véhicule sans route ne doit pas avancer."""
    v = Vehicule(position=0.0, vitesse=100.0, route_actuelle=None)
    v.avancer(30.0)
    assert v.position == 0.0
    assert v.distance_parcourue == 0.0
    assert v.temps_parcours == 0.0


def test_conservation_vitesse_si_limite_superieure():
    """Cohérence : changer vers une route avec une limite plus élevée conserve la vitesse."""
    r1 = Route(nom="R1", longueur=1000.0, limite_vitesse=50.0)
    r2 = Route(nom="R2", longueur=1000.0, limite_vitesse=110.0)
    v = Vehicule(vitesse=50.0)
    v.changer_de_route(r1)
    v.changer_de_route(r2)
    assert v.vitesse == 50.0


def test_cumul_trajet_multiple():
    """Cohérence : les déplacements successifs s'additionnent correctement."""
    route = Route(nom="R1", longueur=5000.0, limite_vitesse=90.0)
    v = Vehicule(vitesse=36.0, route_actuelle=route)  # 36 km/h = 10 m/s

    v.avancer(10.0)  # +100m
    v.avancer(20.0)  # +200m
    v.avancer(30.0)  # +300m

    assert v.position == pytest.approx(600.0)
    assert v.distance_parcourue == pytest.approx(600.0)
    assert v.temps_parcours == pytest.approx(60.0)
