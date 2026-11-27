"""Module d'analyse et de calcul des métriques de trafic.

Ce module définit la classe Analyseur qui enregistre l'historique
des vitesses et occupations du réseau et calcule les indicateurs statistiques
(vitesses moyennes, congestions, temps de parcours des véhicules).
"""

from __future__ import annotations
from typing import Dict, List, Any
from collections import defaultdict

from ..models.reseau import ReseauRoutier
from ..models.vehicule import Vehicule
from ..exceptions import DonneesManquantesError, ParametreInvalideError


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
            ParametreInvalideError: Si `temps` est négatif.
            DonneesManquantesError: Si le calcul d'un indicateur est impossible.
        """
        if temps < 0:
            raise ParametreInvalideError("Le temps de simulation ne peut pas être négatif.")

        self.temps.append(temps)
        for nom, route in reseau.routes.items():
            # TP3 partie 2 : instructions critiques encadrées (division / zéro,
            # indicateur impossible à calculer)
            try:
                vitesse_moy = route.vitesse_moyenne()
            except ZeroDivisionError as exc:
                raise DonneesManquantesError(
                    f"Division par zéro en calculant la vitesse moyenne de la route {nom}."
                ) from exc
            try:
                occupation = route.taux_occupation()
            except ZeroDivisionError as exc:
                raise DonneesManquantesError(
                    f"Division par zéro en calculant le taux d'occupation de la route {nom}."
                ) from exc
            self.historique_vitesses[nom].append(vitesse_moy)
            self.historique_occupation[nom].append(occupation)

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
            raise ParametreInvalideError(
                "Le seuil de congestion doit être compris entre 0.0 et 1.0."
            )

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

        Raises:
            DonneesManquantesError: Si un calcul statistique est impossible (division par zéro).
        """
        # TP3 partie 2 : encadrement des divisions par zéro (données manquantes)
        resultats: Dict[str, Dict[str, float]] = {}
        for v in vehicules:
            try:
                temps_heures = v.temps_parcours / 3600
                distance_km = v.distance_parcourue / 1000
                vitesse_moy = (distance_km / temps_heures) if v.temps_parcours > 0 else 0.0
            except ZeroDivisionError as exc:
                raise DonneesManquantesError(
                    f"Calcul de parcours impossible pour le véhicule {v.identifiant} "
                    f"(temps de parcours nul ou données manquantes)."
                ) from exc
            resultats[v.identifiant] = {
                "temps_min": round(v.temps_parcours / 60, 2),
                "distance_km": round(distance_km, 2),
                "vitesse_moy_kmh": round(vitesse_moy, 1),
            }
        return resultats

    def statistiques(self, reseau: ReseauRoutier) -> Dict[str, Any]:
        """Génère un rapport synthétique complet des métriques de simulation.

        Agrège les vitesses moyennes, les congestions, les parcours individuels
        et un résumé global (distance totale, temps moyen, nombre de véhicules).

        Args:
            reseau (ReseauRoutier): Le réseau routier évalué.

        Returns:
            Dict[str, Any]: Dictionnaire hiérarchique regroupant toutes les statistiques.

        Raises:
            DonneesManquantesError: Si aucune donnée de simulation n'a été enregistrée.
        """
        # TP3 partie 2 : donnée manquante explicite si rien n'a été enregistré
        if len(self.temps) == 0:
            raise DonneesManquantesError(
                "Impossible de générer les statistiques : aucune donnée enregistrée "
                "(enregistrer() n'a jamais été appelé)."
            )
        parcours = self.temps_parcours(reseau.vehicules)
        distances = [v.distance_parcourue for v in reseau.vehicules]
        temps = [v.temps_parcours for v in reseau.vehicules]
        # TP3 partie 2 : division par zéro encadrée pour la moyenne temporelle
        try:
            temps_moyen = sum(temps) / len(temps) if temps else 0
        except ZeroDivisionError as exc:
            raise DonneesManquantesError(
                "Impossible de calculer le temps moyen : aucun véhicule sur le réseau."
            ) from exc
        return {
            "vitesses_moyennes": {k: round(v, 1) for k, v in self.vitesses_moyennes().items()},
            "zones_congestion": self.zones_congestion(reseau.seuil_congestion),
            "temps_parcours": parcours,
            "resume": {
                "distance_totale_km": round(sum(distances) / 1000, 2),
                "temps_moyen_min": round(temps_moyen / 60, 2),
                "nb_vehicules": len(reseau.vehicules),
            },
        }

