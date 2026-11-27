"""Module de gestion des véhicules pour le simulateur de trafic.

Ce module définit la classe Vehicule représentant un véhicule en circulation
sur une route donnée avec sa position, sa vitesse et son historique de trajet.
"""

from __future__ import annotations
from typing import Optional, TYPE_CHECKING
import uuid

from ..exceptions import PositionInvalideError, VehiculeInvalideError, VitesseInvalideError

if TYPE_CHECKING:
    from .route import Route


class Vehicule:
    """Représente un véhicule circulant sur une route d'un réseau routier.

    Cette classe gère l'état d'un véhicule, son déplacement en fonction
    du temps et de sa vitesse, ainsi que ses transitions entre différentes routes.

    Attributes:
        identifiant (str): Identifiant unique du véhicule.
        position (float): Position courante sur la route actuelle (en mètres).
        vitesse (float): Vitesse courante du véhicule (en km/h).
        route_actuelle (Optional[Route]): Référence vers la route sur laquelle
            se trouve le véhicule, ou None s'il n'est assigné à aucune route.
        distance_parcourue (float): Distance totale parcourue (en mètres).
        temps_parcours (float): Temps total écoulé en simulation (en secondes).

    Examples:
        >>> v = Vehicule(identifiant="V-001", position=10.0, vitesse=50.0)
        >>> v.identifiant
        'V-001'
        >>> v.position
        10.0
        >>> v.vitesse
        50.0
    """

    def __init__(
        self,
        identifiant: Optional[str] = None,
        position: float = 0.0,
        vitesse: float = 50.0,
        route_actuelle: Optional["Route"] = None,
    ) -> None:
        """Initialise une nouvelle instance de Vehicule.

        Args:
            identifiant (Optional[str]): Identifiant du véhicule. S'il n'est pas fourni,
                un identifiant unique aléatoire est généré.
            position (float): Position initiale sur la route en mètres. Doit être >= 0.
                Par défaut 0.0.
            vitesse (float): Vitesse initiale en km/h. Doit être >= 0.
                Par défaut 50.0.
            route_actuelle (Optional[Route]): Route sur laquelle le véhicule est initialement placé.
                Par défaut None.

        Raises:
            ValueError: Si `position` est négative ou si `vitesse` est négative.

        Examples:
            >>> v = Vehicule("V1", 0.0, 60.0)
            >>> v.vitesse
            60.0
            >>> Vehicule("V2", position=-5.0)
            Traceback (most recent call last):
                ...
            ValueError: La position d'un véhicule ne peut pas être négative.
            >>> Vehicule("V3", vitesse=-10.0)
            Traceback (most recent call last):
                ...
            ValueError: La vitesse d'un véhicule ne peut pas être négative.
        """
        if position < 0:
            raise PositionInvalideError(
                "La position d'un véhicule ne peut pas être négative."
            )
        if vitesse < 0:
            raise VitesseInvalideError(
                "La vitesse d'un véhicule ne peut pas être négative."
            )

        self.identifiant = identifiant or f"V-{uuid.uuid4().hex[:6]}"
        self.position = float(position)
        self.vitesse = float(vitesse)
        self.route_actuelle = route_actuelle
        self.distance_parcourue = 0.0
        self.temps_parcours = 0.0

    def avancer(self, delta_t: float) -> None:
        """Fait avancer le véhicule pendant une durée déterminée.

        La distance parcourue est calculée selon la formule :
        distance = (vitesse / 3.6) * delta_t.
        Si la nouvelle position dépasse la longueur de la route actuelle,
        la position est arrêtée à la longueur maximale de la route.
        Si le véhicule n'est associé à aucune route, il n'avance pas.

        Args:
            delta_t (float): Intervalle de temps en secondes pendant lequel
                le véhicule avance. Doit être >= 0.

        Raises:
            ValueError: Si `delta_t` est négatif.

        Examples:
            >>> from al_traffic_simulator.models.route import Route
            >>> r = Route(nom="R1", longueur=500.0, limite_vitesse=90.0)
            >>> v = Vehicule(identifiant="V1", position=0.0, vitesse=72.0, route_actuelle=r)
            >>> v.avancer(10.0)  # 72 km/h = 20 m/s -> 200m en 10s
            >>> v.position
            200.0
            >>> v.avancer(20.0)  # 20 * 20m = 400m -> dépasse 500m, plafonné à 500.0
            >>> v.position
            500.0
            >>> v.avancer(-5.0)
            Traceback (most recent call last):
                ...
            ValueError: L'intervalle de temps delta_t ne peut pas être négatif.
        """
        if delta_t < 0:
            raise VehiculeInvalideError(
                "L'intervalle de temps delta_t ne peut pas être négatif."
            )
        if self.route_actuelle is None:
            return
        deplacement = 0.0
        # TP3 partie 2 : encadrement try/except de l'instruction critique
        try:
            deplacement = (self.vitesse / 3.6) * delta_t  # km/h -> m/s
        except (TypeError, ZeroDivisionError) as exc:
            raise VehiculeInvalideError(
                f"Impossible de calculer le déplacement avec vitesse={self.vitesse}, delta_t={delta_t}."
            ) from exc
        self.position += deplacement
        self.distance_parcourue += deplacement
        self.temps_parcours += delta_t
        if self.route_actuelle is not None and self.position > self.route_actuelle.longueur:
            self.position = self.route_actuelle.longueur

    def changer_de_route(self, nouvelle_route: "Route", position: float = 0.0) -> None:
        """Transfère le véhicule vers une nouvelle route.

        Le véhicule est retiré de son ancienne route (si elle existe) et
        ajouté à la nouvelle route. Sa vitesse est automatiquement limitée
        à la vitesse maximale autorisée sur la nouvelle route si nécessaire.

        Args:
            nouvelle_route (Route): La route de destination.
            position (float): Position initiale sur la nouvelle route en mètres.
                Doit être comprise entre 0 et la longueur de la nouvelle route.
                Par défaut 0.0.

        Raises:
            TypeError: Si `nouvelle_route` n'est pas renseignée (None).
            PositionInvalideError: Si position négative ou supérieure à la longueur
                de la nouvelle route.
            RoutePleineError: Si la route de destination est pleine (TP3).
                L'état antérieur du véhicule est alors restauré.

        Examples:
            >>> from al_traffic_simulator.models.route import Route
            >>> r1 = Route(nom="R1", longueur=1000.0, limite_vitesse=110.0)
            >>> r2 = Route(nom="R2", longueur=500.0, limite_vitesse=50.0)
            >>> v = Vehicule(identifiant="V1", position=100.0, vitesse=90.0)
            >>> v.changer_de_route(r1, position=50.0)
            >>> v.route_actuelle.nom
            'R1'
            >>> v.position
            50.0
            >>> v.changer_de_route(r2, position=0.0)
            >>> v.vitesse  # Réduite car la limite de R2 est 50 km/h
            50.0
            >>> v.changer_de_route(r2, position=600.0)
            Traceback (most recent call last):
                ...
            ValueError: Position invalide (600.0m) pour une route de longueur 500.0m.
        """
        if nouvelle_route is None:
            raise TypeError("La nouvelle route ne peut pas être None.")
        if position < 0 or position > nouvelle_route.longueur:
            raise PositionInvalideError(
                f"Position invalide ({position}m) pour une route de longueur {nouvelle_route.longueur}m."
            )

        ancienne_route = self.route_actuelle
        position_ancienne = self.position
        vitesse_avant = self.vitesse
        if ancienne_route is not None:
            ancienne_route.retirer_vehicule(self)
        self.route_actuelle = nouvelle_route
        self.position = float(position)
        # TP3 partie 2 : si l'ajout échoue (route pleine, véhicule déjà présent),
        # on restaure l'état antérieur avant de propager l'exception.
        try:
            nouvelle_route.ajouter_vehicule(self)
        except Exception as exc:
            self.route_actuelle = ancienne_route
            self.position = position_ancienne
            self.vitesse = vitesse_avant
            if ancienne_route is not None:
                ancienne_route.ajouter_vehicule(self)
            raise
        self.vitesse = min(self.vitesse, nouvelle_route.limite_vitesse)

    def __repr__(self) -> str:
        """Retourne une représentation textuelle du véhicule.

        Returns:
            str: Description contenant l'identifiant, la position, la vitesse et le nom de la route.

        Examples:
            >>> v = Vehicule(identifiant="V1", position=150.0, vitesse=50.0)
            >>> repr(v)
            'Vehicule(V1, pos=150m, v=50km/h, route=?)'
        """
        route = self.route_actuelle.nom if self.route_actuelle else "?"
        return f"Vehicule({self.identifiant}, pos={self.position:.0f}m, v={self.vitesse:.0f}km/h, route={route})"

