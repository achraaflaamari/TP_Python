"""Shim de compatibilité : les exceptions métier vivent dans ``exceptions.py``.

Ce fichier ré-exporte les exceptions définies à la racine du projet afin que
``core.exceptions`` reste une adresse d'import valide. Les modules ``models.*``
importent directement ``exceptions`` pour éviter tout import circulaire avec
``core/__init__.py`` (qui charge le simulateur).
"""

from ..exceptions import (  # noqa: F401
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

__all__ = [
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
]
