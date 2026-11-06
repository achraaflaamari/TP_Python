"""Module d'analyse et de calcul des métriques de trafic.

Ce module définit la classe Analyseur qui enregistre l'historique
des vitesses et occupations du réseau et calcule les indicateurs statistiques
(vitesses moyennes, congestions, temps de parcours des véhicules).
"""

from __future__ import annotations
from typing import Dict, List, Any
from collections import defaultdict

from models.reseau import ReseauRoutier
from models.vehicule import Vehicule


class Analyseur:
    """Collecteur et calculateur de statistiques pour la simulation de trafic.

    Enregistre les valeurs instantanées de vitesse et d'occupation au fil
    des pas de simulation et fournit des méthodes d'agrégation statistique.

    Attributes:
        historique_vitesses (Dict[str, List[float]]): Historique des vitesses moyennes par route.
        historique_occupation (Dict[str, List[float]]): Historique des taux d'occupation par route.
        temps (List[float]): Liste des timestamps de simulation enregistrés (en secondes).
    """

    def __init__(self) -> None:
        """Initialise un nouvel analyseur avec des historiques vides."""
        self.historique_vitesses: Dict[str, List[float]] = defaultdict(list)
        self.historique_occupation: Dict[str, List[float]] = defaultdict(list)
        self.temps: List[float] = []

    def enregistrer(self, reseau: ReseauRoutier, temps: float) -> None:
        """Enregistre un instantané de l'état du réseau pour le temps donné.

        Args:
            reseau (ReseauRoutier): Le réseau routier dont on extrait l'état.
            temps (float): Le temps courant de la simulation en secondes.

        Raises:
            ValueError: Si `temps` est négatif.
        """
        if temps < 0:
            raise ValueError("Le temps de simulation ne peut pas être négatif.")

        self.temps.append(temps)
        for nom, route in reseau.routes.items():
            self.historique_vitesses[nom].append(route.vitesse_moyenne())
            self.historique_occupation[nom].append(route.taux_occupation())

    def vitesses_moyennes(self) -> Dict[str, float]:
        """Calcule la vitesse moyenne historique pour chaque route enregistrée.

        Returns:
            Dict[str, float]: Dictionnaire associant à chaque route sa vitesse moyenne en km/h.
        """
        return {
            nom: (sum(vals) / len(vals) if vals else 0.0)
            for nom, vals in self.historique_vitesses.items()
        }

    def zones_congestion(self, seuil: float = 0.7) -> Dict[str, float]:
        """Calcule la proportion de temps passée en congestion pour chaque route.

        Args:
            seuil (float): Seuil d'occupation définissant la congestion (entre 0.0 et 1.0).
                Par défaut 0.7.

        Returns:
            Dict[str, float]: Dictionnaire associant aux routes congestionnées
            la proportion de temps passée au-delà du seuil (entre 0.0 et 1.0).

        Raises:
            ValueError: Si `seuil` n'est pas compris entre 0.0 et 1.0.
        """
        if not (0.0 <= seuil <= 1.0):
            raise ValueError("Le seuil de congestion doit être compris entre 0.0 et 1.0.")

        result = {}
        for nom, occupations in self.historique_occupation.items():
            if occupations:
                prop = sum(1 for o in occupations if o >= seuil) / len(occupations)
                if prop > 0:
                    result[nom] = round(prop, 2)
        return result

    def temps_parcours(self, vehicules: List[Vehicule]) -> Dict[str, Dict[str, float]]:
        """Calcule les statistiques individuelles de parcours pour une liste de véhicules.

        Args:
            vehicules (List[Vehicule]): Liste des véhicules à analyser.

        Returns:
            Dict[str, Dict[str, float]]: Dictionnaire indexé par identifiant de véhicule
            contenant le temps de trajet en minutes, la distance en km et la vitesse moyenne en km/h.
        """
        return {
            v.identifiant: {
                "temps_min": round(v.temps_parcours / 60, 2),
                "distance_km": round(v.distance_parcourue / 1000, 2),
                "vitesse_moy_kmh": round(
                    (v.distance_parcourue / 1000) / (v.temps_parcours / 3600)
                    if v.temps_parcours > 0 else 0, 1
                ),
            }
            for v in vehicules
        }

    def statistiques(self, reseau: ReseauRoutier) -> Dict[str, Any]:
        """Génère un rapport synthétique complet des métriques de simulation.

        Agrège les vitesses moyennes, les congestions, les parcours individuels
        et un résumé global (distance totale, temps moyen, nombre de véhicules).

        Args:
            reseau (ReseauRoutier): Le réseau routier évalué.

        Returns:
            Dict[str, Any]: Dictionnaire hiérarchique regroupant toutes les statistiques.
        """
        parcours = self.temps_parcours(reseau.vehicules)
        distances = [v.distance_parcourue for v in reseau.vehicules]
        temps = [v.temps_parcours for v in reseau.vehicules]
        return {
            "vitesses_moyennes": {k: round(v, 1) for k, v in self.vitesses_moyennes().items()},
            "zones_congestion": self.zones_congestion(reseau.seuil_congestion),
            "temps_parcours": parcours,
            "resume": {
                "distance_totale_km": round(sum(distances) / 1000, 2),
                "temps_moyen_min": round(sum(temps) / len(temps) / 60, 2) if temps else 0,
                "nb_vehicules": len(reseau.vehicules),
            },
        }

