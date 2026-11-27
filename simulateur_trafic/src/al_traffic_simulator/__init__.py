"""AL-traffic-simulator : simulation de trafic routier en Python.

Le package expose une API publique unique pour construire un réseau, créer
des véhicules, lancer une simulation et exporter les résultats.

Examples:
    >>> from al_traffic_simulator import Route, Vehicule
    >>> route = Route("R1", longueur=1000.0, limite_vitesse=90.0)
    >>> vehicule = Vehicule("V1", vitesse=72.0)
    >>> route.ajouter_vehicule(vehicule)
    >>> vehicule.vitesse
    72.0
"""

from __future__ import annotations

from .core import Analyseur, Simulateur
from .core.simulateur import default_config_path
from .exceptions import (
    CapaciteInvalideError,
    ConfigurationInvalideError,
    DonneesManquantesError,
    ErreurSimulateur,
    ParametreInvalideError,
    PositionInvalideError,
    RouteInexistanteError,
    RoutePleineError,
    VehiculeDejaPresentError,
    VehiculeInvalideError,
    VitesseInvalideError,
)
from .models import ReseauRoutier, Route, Vehicule
from .out import Afficheur, Exporteur

__version__ = "1.0.0"

__all__ = [
    "Simulateur",
    "Analyseur",
    "ReseauRoutier",
    "Route",
    "Vehicule",
    "Afficheur",
    "Exporteur",
    "default_config_path",
    "ErreurSimulateur",
    "ParametreInvalideError",
    "VehiculeInvalideError",
    "VitesseInvalideError",
    "PositionInvalideError",
    "RouteInexistanteError",
    "RoutePleineError",
    "VehiculeDejaPresentError",
    "CapaciteInvalideError",
    "ConfigurationInvalideError",
    "DonneesManquantesError",
    "__version__",
]
