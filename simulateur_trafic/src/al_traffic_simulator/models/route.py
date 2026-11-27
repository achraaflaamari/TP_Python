"""Module de gestion des routes pour le simulateur de trafic.

Ce module définit la classe Route qui modélise un tronçon routier
avec ses caractéristiques physiques (longueur, vitesse limite, capacité)
et gère les véhicules qui y circulent.
"""

from __future__ import annotations
from typing import List, TYPE_CHECKING

from ..exceptions import (
    CapaciteInvalideError,
    ParametreInvalideError,
    RoutePleineError,
    VehiculeDejaPresentError,
    VehiculeInvalideError,
)

if TYPE_CHECKING:
    from .vehicule import Vehicule


class Route:
    """Modélise une route ou un tronçon routier du réseau.

    Cette classe gère la longueur, la limitation de vitesse, la capacité
    d'accueil de la route, la présence des véhicules et le calcul d'indicateurs
    de trafic (taux d'occupation, congestion, vitesse moyenne).

    Attributes:
        nom (str): Nom ou identifiant de la route.
        longueur (float): Longueur de la route en mètres.
        limite_vitesse (float): Vitesse maximale autorisée en km/h.
        capacite (int): Capacité nominale en nombre de véhicules.
        vehicules (List[Vehicule]): Liste des véhicules actuellement présents sur la route.

    Examples:
        >>> route = Route("Boulevard", longueur=1000.0, limite_vitesse=50.0, capacite=10)
        >>> route.nom
        'Boulevard'
        >>> route.taux_occupation()
        0.0
    """

    def __init__(
        self,
        nom: str,
        longueur: float,
        limite_vitesse: float,
        capacite: int = 20,
    ) -> None:
        """Initialise une nouvelle instance de Route.

        Args:
            nom (str): Nom de la route (ne doit pas être vide).
            longueur (float): Longueur en mètres (doit être > 0).
            limite_vitesse (float): Vitesse limite autorisée en km/h (doit être > 0).
            capacite (int): Capacité en nombre de véhicules (doit être > 0). Par défaut 20.

        Raises:
            ValueError: Si `nom` est vide, ou si `longueur`, `limite_vitesse` ou `capacite` sont <= 0.

        Examples:
            >>> r = Route("A1", 2000.0, 110.0, 50)
            >>> r.longueur
            2000.0
            >>> Route("", 1000.0, 90.0)
            Traceback (most recent call last):
                ...
            ValueError: Le nom de la route ne peut pas être vide.
            >>> Route("A1", -100.0, 90.0)
            Traceback (most recent call last):
                ...
            ValueError: La longueur de la route doit être strictement positive.
            >>> Route("A1", 1000.0, 0.0)
            Traceback (most recent call last):
                ...
            ValueError: La limite de vitesse doit être strictement positive.
            >>> Route("A1", 1000.0, 90.0, capacite=0)
            Traceback (most recent call last):
                ...
            ValueError: La capacité de la route doit être strictement positive.
        """
        if not nom or not nom.strip():
            raise ValueError("Le nom de la route ne peut pas être vide.")
        if longueur <= 0:
            raise ValueError("La longueur de la route doit être strictement positive.")
        if limite_vitesse <= 0:
            raise ValueError("La limite de vitesse doit être strictement positive.")
        if capacite <= 0:
            raise CapaciteInvalideError(
                "La capacité de la route doit être strictement positive."
            )

        self.nom = nom.strip()
        self.longueur = float(longueur)
        self.limite_vitesse = float(limite_vitesse)
        self.capacite = int(capacite)
        self.vehicules: List["Vehicule"] = []

    def ajouter_vehicule(self, vehicule: "Vehicule") -> None:
        """Ajoute un véhicule sur la route.

        Assigne cette route comme route actuelle du véhicule et adapte
        sa vitesse si elle dépasse la limite autorisée sur cette route.

        Args:
            vehicule (Vehicule): Le véhicule à ajouter sur la route.

        Raises:
            TypeError: Si l'objet passé n'est pas fourni (None).
            VehiculeDejaPresentError: Si le véhicule est déjà présent sur la route (TP3).
            RoutePleineError: Si la route a atteint sa capacité maximale (TP3).

        Examples:
            >>> from al_traffic_simulator.models.vehicule import Vehicule
            >>> r = Route("R1", 1000.0, 50.0, 5)
            >>> v = Vehicule("V1", vitesse=70.0)
            >>> r.ajouter_vehicule(v)
            >>> v in r.vehicules
            True
            >>> v.vitesse  # Plafonnée à la limite de la route
            50.0
            >>> v.route_actuelle.nom
            'R1'
            >>> from al_traffic_simulator.exceptions import VehiculeDejaPresentError
            >>> r.ajouter_vehicule(v)
            Traceback (most recent call last):
                ...
            VehiculeDejaPresentError: Le véhicule V1 est déjà présent sur la route R1.
        """
        if vehicule is None:
            raise TypeError("Le véhicule ne peut pas être None.")

        if vehicule in self.vehicules:
            raise VehiculeDejaPresentError(
                f"Le véhicule {vehicule.identifiant} est déjà présent sur la route {self.nom}."
            )
        if len(self.vehicules) >= self.capacite:
            raise RoutePleineError(
                f"La route {self.nom} est pleine ({self.capacite} véhicules) : "
                f"impossible d'ajouter {vehicule.identifiant}."
            )

        self.vehicules.append(vehicule)
        vehicule.route_actuelle = self
        if vehicule.vitesse > self.limite_vitesse:
            vehicule.vitesse = self.limite_vitesse

    def retirer_vehicule(self, vehicule: "Vehicule") -> None:
        """Retire un véhicule de la route s'il y est présent.

        Args:
            vehicule (Vehicule): Le véhicule à retirer de la route.

        Examples:
            >>> from al_traffic_simulator.models.vehicule import Vehicule
            >>> r = Route("R1", 1000.0, 90.0)
            >>> v = Vehicule("V1")
            >>> r.ajouter_vehicule(v)
            >>> len(r.vehicules)
            1
            >>> r.retirer_vehicule(v)
            >>> len(r.vehicules)
            0
        """
        if vehicule in self.vehicules:
            self.vehicules.remove(vehicule)

    def mettre_a_jour_vehicules(self, delta_t: float) -> None:
        """Met à jour le déplacement de tous les véhicules présents sur la route.

        Applique un coefficient de réduction de vitesse (0.5) en cas de
        congestion (taux d'occupation >= 0.7) pour modéliser le ralentissement.

        Args:
            delta_t (float): Durée du pas de simulation en secondes (doit être >= 0).

        Raises:
            ValueError: Si `delta_t` est négatif.

        Examples:
            >>> from al_traffic_simulator.models.vehicule import Vehicule
            >>> r = Route("R1", 1000.0, 72.0, capacite=10)
            >>> v = Vehicule("V1", position=0.0, vitesse=72.0)
            >>> r.ajouter_vehicule(v)
            >>> r.mettre_a_jour_vehicules(5.0)  # 72 km/h = 20 m/s -> 100m en 5s
            >>> v.position
            100.0
            >>> r.mettre_a_jour_vehicules(-1.0)
            Traceback (most recent call last):
                ...
            ValueError: L'intervalle de temps delta_t ne peut pas être négatif.
        """
        if delta_t < 0:
            raise ParametreInvalideError(
                "L'intervalle de temps delta_t ne peut pas être négatif."
            )

        # Ralentissement simple si congestion
        taux = self.taux_occupation()
        facteur = 0.5 if taux >= 0.7 else 1.0

        # TP3 partie 3 : chemin rapide vectorisé (Cython / Numba) au-delà d'un
        # seuil de véhicules (identique numériquement, fallback au moindre souci)
        if len(self.vehicules) >= 64:
            try:
                self._mettre_a_jour_vectorise(delta_t, facteur)
                return
            except Exception:
                pass  # faible perf backend absent/broken -> chemin classique

        for v in list(self.vehicules):
            vitesse_origine = v.vitesse
            v.vitesse = min(v.vitesse, self.limite_vitesse) * facteur
            v.avancer(delta_t)
            v.vitesse = vitesse_origine  # restaurer pour le prochain calcul

    def _mettre_a_jour_vectorise(self, delta_t: float, facteur: float) -> None:
        """Met à jour les véhicules via le noyau optimisé (core.perf, TP3).

        Passage d'état route -> tableaux numpy -> noyau (Cython/Numba/Python pur),
        puis réécriture des attributs des objets Vehicule. Résultats identiques
        à la boucle classique. Import tardif pour éviter toute circularité.
        """
        from ..core.perf import calculer_deplacements

        vehicules = list(self.vehicules)
        if not vehicules:
            return
        vitesses = [min(v.vitesse, self.limite_vitesse) for v in vehicules]
        positions = [v.position for v in vehicules]
        longueurs = [self.longueur for v in vehicules]

        nouvelles_positions, deplacements, _backend = calculer_deplacements(
            vitesses, positions, longueurs, delta_t, facteur
        )
        for v, nouvelle, deplacement in zip(vehicules, nouvelles_positions, deplacements):
            v.position = nouvelle
            v.distance_parcourue += deplacement
            v.temps_parcours += delta_t

    def taux_occupation(self) -> float:
        """Calcule le taux d'occupation de la route.

        Le taux est le rapport entre le nombre de véhicules présents
        et la capacité nominale de la route.

        Returns:
            float: Taux d'occupation (ex: 0.5 pour 50%).

        Examples:
            >>> from al_traffic_simulator.models.vehicule import Vehicule
            >>> r = Route("R1", 1000.0, 50.0, capacite=2)
            >>> r.taux_occupation()
            0.0
            >>> r.ajouter_vehicule(Vehicule("V1"))
            >>> r.taux_occupation()
            0.5
        """
        return len(self.vehicules) / self.capacite if self.capacite > 0 else 0.0

    def est_congestionee(self, seuil: float = 0.7) -> bool:
        """Indique si la route est considérée comme congestionnée.

        Args:
            seuil (float): Seuil de congestion (entre 0.0 et 1.0). Par défaut 0.7.

        Returns:
            bool: True si le taux d'occupation est supérieur ou égal au seuil, False sinon.

        Raises:
            ValueError: Si `seuil` n'est pas compris entre 0.0 et 1.0.

        Examples:
            >>> from al_traffic_simulator.models.vehicule import Vehicule
            >>> r = Route("R1", 1000.0, 50.0, capacite=10)
            >>> r.est_congestionee()
            False
            >>> for i in range(7):
            ...     r.ajouter_vehicule(Vehicule(f"V{i}"))
            >>> r.est_congestionee()
            True
            >>> r.est_congestionee(seuil=1.5)
            Traceback (most recent call last):
                ...
            ValueError: Le seuil de congestion doit être compris entre 0.0 et 1.0.
        """
        if not (0.0 <= seuil <= 1.0):
            raise ParametreInvalideError(
                "Le seuil de congestion doit être compris entre 0.0 et 1.0."
            )
        return self.taux_occupation() >= seuil

    def vitesse_moyenne(self) -> float:
        """Calcule la vitesse moyenne des véhicules actuellement sur la route.

        Returns:
            float: Vitesse moyenne en km/h, ou 0.0 si aucun véhicule n'est présent.

        Examples:
            >>> from al_traffic_simulator.models.vehicule import Vehicule
            >>> r = Route("R1", 1000.0, 100.0)
            >>> r.vitesse_moyenne()
            0.0
            >>> r.ajouter_vehicule(Vehicule("V1", vitesse=40.0))
            >>> r.ajouter_vehicule(Vehicule("V2", vitesse=60.0))
            >>> r.vitesse_moyenne()
            50.0
        """
        if not self.vehicules:
            return 0.0
        return sum(v.vitesse for v in self.vehicules) / len(self.vehicules)

    def __repr__(self) -> str:
        """Retourne une représentation textuelle de la route.

        Returns:
            str: Informations sur le nom, longueur, vitesse limite et nombre de véhicules.

        Examples:
            >>> r = Route("R1", 500.0, 70.0)
            >>> repr(r)
            'Route(R1, 500.0m, 70.0km/h, 0 veh)'
        """
        return f"Route({self.nom}, {self.longueur}m, {self.limite_vitesse}km/h, {len(self.vehicules)} veh)"

