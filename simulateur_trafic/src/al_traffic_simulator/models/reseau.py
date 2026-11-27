"""Module de gestion du réseau routier pour le simulateur de trafic.

Ce module définit la classe ReseauRoutier qui orchestre les routes,
les intersections, la population de véhicules et gère la dynamique
globale des déplacements et changements de routes.
"""

from __future__ import annotations
import json
import random
from pathlib import Path
from typing import Dict, List, Any

from .route import Route
from .vehicule import Vehicule
from ..exceptions import (
    ConfigurationInvalideError,
    ParametreInvalideError,
    RoutePleineError,
    VehiculeDejaPresentError,
)


class ReseauRoutier:
    """Modélise l'ensemble d'un réseau routier composé de routes et d'intersections.

    Cette classe gère le chargement de la topologie du réseau, la génération
    initiale des véhicules, l'évolution temporelle globale et le routage
    des véhicules arrivant aux intersections.

    Attributes:
        routes (Dict[str, Route]): Dictionnaire associant le nom d'une route à son objet Route.
        intersections (Dict[str, List[str]]): Dictionnaire des intersections et des routes connectées.
        vehicules (List[Vehicule]): Liste globale des véhicules circulant sur le réseau.
        seuil_congestion (float): Seuil d'occupation à partir duquel une route est dite congestionnée.

    Examples:
        >>> reseau = ReseauRoutier()
        >>> len(reseau.routes)
        0
        >>> len(reseau.vehicules)
        0
    """

    def __init__(self) -> None:
        """Initialise un nouveau réseau routier vide."""
        self.routes: Dict[str, Route] = {}
        self.intersections: Dict[str, List[str]] = {}
        self.vehicules: List[Vehicule] = []
        self.seuil_congestion = 0.7

    def charger_depuis_json(self, chemin: str | Path) -> None:
        """Charge la configuration du réseau routier depuis un fichier JSON.

        Lit les informations sur les routes, les intersections, les paramètres
        de simulation et génère la population initiale de véhicules.

        Args:
            chemin (str | Path): Chemin vers le fichier de configuration JSON.

        Raises:
            FileNotFoundError: Si le fichier spécifié n'existe pas.
            ValueError: Si le fichier JSON est invalide ou corrompu.
        """
        fichier = Path(chemin)
        if not fichier.is_file():
            raise FileNotFoundError(f"Fichier de configuration introuvable : {chemin}")

        config = {}
        with open(fichier, "r", encoding="utf-8") as f:
            # TP3 partie 2 : un JSON corrompu doit lever une erreur métier claire
            try:
                config = json.load(f)
            except json.JSONDecodeError as exc:
                raise ConfigurationInvalideError(
                    f"Fichier de configuration invalide ({chemin}) : JSON corrompu "
                    f"(ligne {exc.lineno}, colonne {exc.colno}) : {exc.msg}"
                ) from exc

        # TP3 partie 2 : clés obligatoires manquantes -> erreur métier explicite
        try:
            routes_config = config["routes"]
        except (KeyError, TypeError) as exc:
            raise ConfigurationInvalideError(
                f"Fichier de configuration invalide ({chemin}) : clé 'routes' manquante ou mal formée."
            ) from exc

        for r in routes_config:
            try:
                self.routes[r["nom"]] = Route(
                    nom=r["nom"],
                    longueur=r["longueur"],
                    limite_vitesse=r["limite_vitesse"],
                    capacite=r.get("capacite", 20),
                )
            except (KeyError, TypeError) as exc:
                raise ConfigurationInvalideError(
                    f"Fichier de configuration invalide ({chemin}) : définition de route "
                    f"mal formée : {r!r} ({exc})"
                ) from exc

        for inter in config.get("intersections", []):
            try:
                self.intersections[inter["id"]] = inter["routes_connectees"]
            except (KeyError, TypeError) as exc:
                raise ConfigurationInvalideError(
                    f"Fichier de configuration invalide ({chemin}) : définition "
                    f"d'intersection mal formée : {inter!r} ({exc})"
                ) from exc

        params = config.get("parametres_simulation", {})
        self.seuil_congestion = params.get("seuil_congestion", 0.7)

        n = config.get("vehicules_initiaux", 10)
        self._generer_vehicules(n, params.get("vitesse_min", 15))

    def _generer_vehicules(self, n: int, vitesse_min: float) -> None:
        """Place n véhicules sur les routes du réseau sans chevauchement.

        Tente de trouver une position libre respectant un écart minimal (50m)
        sur les routes disponibles pour chaque véhicule créé.

        Args:
            n (int): Nombre de véhicules à instancier.
            vitesse_min (float): Vitesse minimale attribuée aux véhicules.

        Raises:
            ValueError: Si n est négatif ou si vitesse_min est négative.
        """
        if n < 0:
            raise ParametreInvalideError(
                "Le nombre de véhicules ne peut pas être négatif."
            )
        if vitesse_min < 0:
            raise ParametreInvalideError(
                "La vitesse minimale ne peut pas être négative."
            )

        if not self.routes:
            return

        noms = list(self.routes.keys())
        positions_par_route: Dict[str, List[float]] = {nom: [] for nom in noms}
        ecart_min = 50.0  # écart minimum entre 2 véhicules (mètres)

        for i in range(n):
            route = self.routes[random.choice(noms)]
            max_pos = route.longueur * 0.7

            # Chercher une position libre
            position = None
            for _ in range(30):  # max 30 tentatives
                candidat = random.uniform(0, max_pos)
                if all(abs(candidat - p) >= ecart_min for p in positions_par_route[route.nom]):
                    position = candidat
                    break

            # Si aucune position libre trouvée, essayer une autre route
            if position is None:
                for nom in noms:
                    r = self.routes[nom]
                    max_pos = r.longueur * 0.7
                    candidat = random.uniform(0, max_pos)
                    if all(abs(candidat - p) >= ecart_min for p in positions_par_route[nom]):
                        route = r
                        position = candidat
                        break

            if position is None:
                continue

            positions_par_route[route.nom].append(position)
            v = Vehicule(
                identifiant=f"V-{i+1:03d}",
                position=position,
                vitesse=random.uniform(vitesse_min, route.limite_vitesse),
                route_actuelle=route,
            )
            # TP3 partie 2 : si la route est pleine (RoutePleineError) ou que le
            # véhicule est déjà posé (VehiculeDejaPresentError), on passe
            # simplement au véhicule suivant sans faire planter le chargement.
            try:
                route.ajouter_vehicule(v)
            except (RoutePleineError, VehiculeDejaPresentError):
                positions_par_route[route.nom].pop()  # retirer la position réservée
                continue
            self.vehicules.append(v)

    def routes_connectees(self, nom_route: str) -> List[str]:
        """Retourne la liste des routes connectées à une route via les intersections.

        Args:
            nom_route (str): Nom de la route d'origine.

        Returns:
            List[str]: Liste des noms des routes directement accessibles.

        Examples:
            >>> reseau = ReseauRoutier()
            >>> reseau.routes["A"] = Route("A", 1000.0, 50.0)
            >>> reseau.routes["B"] = Route("B", 800.0, 50.0)
            >>> reseau.intersections["I1"] = ["A", "B"]
            >>> reseau.routes_connectees("A")
            ['B']
            >>> reseau.routes_connectees("Inconnue")
            []
        """
        result = set()
        for routes in self.intersections.values():
            if nom_route in routes:
                for r in routes:
                    if r != nom_route and r in self.routes:
                        result.add(r)
        return sorted(list(result))

    def gerer_changements_de_route(self) -> None:
        """Gère les véhicules ayant atteint la fin de leur route actuelle.

        Si le véhicule a atteint la longueur maximale de sa route :
        - S'il existe des routes connectées, il est transféré aléatoirement vers l'une d'elles.
        - Sinon, il est retiré de sa route.
        """
        for v in list(self.vehicules):
            if v.route_actuelle is None:
                continue
            if v.position < v.route_actuelle.longueur:
                continue
            connectees = self.routes_connectees(v.route_actuelle.nom)
            eligibles = [self.routes[nom] for nom in connectees if nom in self.routes]
            if eligibles:
                # TP3 partie 2 : si une route candidate est pleine, on essaie
                # les suivantes ; le véhicule ne doit jamais faire planter la
                # simulation. S'il ne peut aller nulle part, il reste en fin de route.
                random.shuffle(eligibles)
                for nouvelle in eligibles:
                    try:
                        v.changer_de_route(nouvelle, position=0.0)
                        break
                    except RoutePleineError:
                        continue
            else:
                v.route_actuelle.retirer_vehicule(v)

    def mettre_a_jour(self, delta_t: float) -> None:
        """Met à jour l'ensemble des véhicules et des routes pour un pas de temps donné.

        Args:
            delta_t (float): Durée du pas de simulation en secondes (doit être >= 0).

        Raises:
            ValueError: Si `delta_t` est négatif.
        """
        if delta_t < 0:
            raise ParametreInvalideError("L'intervalle delta_t ne peut pas être négatif.")

        for route in self.routes.values():
            route.mettre_a_jour_vehicules(delta_t)
        self.gerer_changements_de_route()

    def etat(self) -> Dict[str, Any]:
        """Fournit un instantané synthétique de l'état de chaque route du réseau.

        Returns:
            Dict[str, Any]: Dictionnaire avec pour chaque route le nombre de véhicules,
            l'occupation, le statut de congestion et la vitesse moyenne.
        """
        return {
            nom: {
                "nb_vehicules": len(r.vehicules),
                "occupation": round(r.taux_occupation(), 2),
                "congestionee": r.est_congestionee(self.seuil_congestion),
                "vitesse_moy": round(r.vitesse_moyenne(), 1),
            }
            for nom, r in self.routes.items()
        }

    def __repr__(self) -> str:
        """Retourne une représentation textuelle du réseau routier.

        Returns:
            str: Description contenant le nombre de routes et de véhicules.

        Examples:
            >>> reseau = ReseauRoutier()
            >>> repr(reseau)
            'ReseauRoutier(0 routes, 0 véhicules)'
        """
        return f"ReseauRoutier({len(self.routes)} routes, {len(self.vehicules)} véhicules)"

