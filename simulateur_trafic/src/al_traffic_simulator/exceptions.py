"""Exceptions personnalisées du simulateur de trafic.

Ce module définit la hiérarchie d'exceptions métier du package.
Toutes les exceptions héritent de :class:`ErreurSimulateur`, ce qui permet
de capturer tout problème métier du simulateur avec un seul ``except``,
tout en conservant la compatibilité avec les exceptions standard Python
(``ValueError``, ``FileNotFoundError``) attendues par les tests du TP2.
"""

from __future__ import annotations


class ErreurSimulateur(Exception):
    """Exception de base pour toutes les erreurs métier du simulateur.

    Examples:
        >>> issubclass(ErreurSimulateur, Exception)
        True
        >>> raise ErreurSimulateur("test")
        Traceback (most recent call last):
            ...
        ErreurSimulateur: test
    """


class ParametreInvalideError(ErreurSimulateur, ValueError):
    """Paramètre fourni à une méthode du simulateur est invalide.

    Hérite de :class:`ValueError` afin que le code existant attrapant
    ``ValueError`` continue de fonctionner.

    Examples:
        >>> p = ParametreInvalideError("delta_t invalide")
        >>> isinstance(p, ValueError)
        True
    """


class VehiculeInvalideError(ErreurSimulateur, ValueError):
    """État ou paramètre de véhicule invalide (position, vitesse négative...)."""


class VitesseInvalideError(VehiculeInvalideError):
    """Vitesse fournie invalide (négative ou non numérique)."""


class PositionInvalideError(VehiculeInvalideError):
    """Position fournie invalide (négative ou hors de la route)."""


class RouteInexistanteError(ErreurSimulateur):
    """Tentative de manipuler un véhicule sur une route inexistante."""


class RoutePleineError(ErreurSimulateur):
    """Tentative d'ajouter un véhicule sur une route à pleine capacité."""


class VehiculeDejaPresentError(ErreurSimulateur, ValueError):
    """Tentative d'ajouter un véhicule déjà présent sur la route.

    Hérite de :class:`ValueError` pour rester attrapable par le code
    historique.
    """


class CapaciteInvalideError(ErreurSimulateur, ValueError):
    """Capacité de route invalide (<= 0)."""


class ConfigurationInvalideError(ErreurSimulateur, ValueError):
    """Fichier de configuration manquant, corrompu ou sémantiquement invalide."""


class DonneesManquantesError(ErreurSimulateur):
    """Données nécessaires à un calcul statistique sont absantes ou vides."""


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
