"""Fixtures partagées pour les tests du simulateur de trafic (TP3).

Fournit des fixtures réutilisables :
- ``route_valide`` : une route valide prête à l'emploi ;
- ``vehicule_valide`` : un véhicule valide, placé sur la route valide.

Ces fixtures sont utilisées dans plusieurs modules de test (test_vehicule.py,
test_route.py, test_parametres.py, test_exceptions.py).
"""

from __future__ import annotations

import pytest

from al_traffic_simulator.models.route import Route
from al_traffic_simulator.models.vehicule import Vehicule


@pytest.fixture
def route_valide() -> Route:
    """Retourne une route valide (1000 m, 90 km/h, capacité 10)."""
    return Route(nom="R_fixture", longueur=1000.0, limite_vitesse=90.0, capacite=10)


@pytest.fixture
def vehicule_valide(route_valide: Route) -> Vehicule:
    """Retourne un véhicule valide placé sur la route valide (72 km/h à 100 m)."""
    return Vehicule(
        identifiant="V_fixture",
        position=100.0,
        vitesse=72.0,
        route_actuelle=route_valide,
    )
