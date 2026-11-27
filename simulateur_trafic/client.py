#!/usr/bin/env python3
"""Client indépendant : utilise le package installé ``AL-traffic-simulator``.

Ce script ne dépend d'aucun fichier du projet source. Il crée un petit réseau
routier dans un dossier temporaire, ajoute des véhicules, lance une simulation
et affiche les résultats.

Exécution (après installation du package) :
    python client.py
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from al_traffic_simulator import Simulateur, Vehicule


def construire_configuration() -> dict:
    """Retourne une configuration JSON minimale de réseau routier."""
    return {
        "routes": [
            {
                "nom": "R1",
                "longueur": 2000.0,
                "limite_vitesse": 60.0,
                "capacite": 10,
            },
            {
                "nom": "R2",
                "longueur": 1500.0,
                "limite_vitesse": 50.0,
                "capacite": 10,
            },
        ],
        "intersections": [
            {"id": "I1", "routes_connectees": ["R1", "R2"]},
        ],
        "parametres_simulation": {
            "vitesse_min": 20.0,
            "seuil_congestion": 0.7,
        },
        "vehicules_initiaux": 4,
    }


def main() -> None:
    """Charge un réseau, ajoute des véhicules et lance la simulation."""
    with tempfile.TemporaryDirectory() as dossier_temporaire:
        chemin_config = Path(dossier_temporaire) / "reseau_client.json"
        chemin_config.write_text(
            json.dumps(construire_configuration(), indent=2),
            encoding="utf-8",
        )

        # 1. Chargement du réseau depuis un fichier de configuration.
        simulateur = Simulateur(fichier_config=chemin_config)

        # 2. Ajout explicite de véhicules sur la première route.
        route = simulateur.reseau.routes["R1"]
        for i in range(3):
            vehicule = Vehicule(
                identifiant=f"CLIENT-{i + 1}",
                position=0.0,
                vitesse=45.0,
            )
            route.ajouter_vehicule(vehicule)
            simulateur.reseau.vehicules.append(vehicule)

        print(f"\nVéhicules présents avant simulation : {len(simulateur.reseau.vehicules)}")

        # 3. Exécution de la simulation.
        statistiques = simulateur.lancer_simulation(n_tours=5, delta_t=30.0)

        # 4. Affichage d'un résultat exploitable.
        resume = statistiques["resume"]
        print("\n=== Résultat du client ===")
        print(f"Distance totale : {resume['distance_totale_km']} km")
        print(f"Temps moyen     : {resume['temps_moyen_min']} min")
        print(f"Nb véhicules    : {resume['nb_vehicules']}")
        print(f"Vitesses moyennes par route : {statistiques['vitesses_moyennes']}")

        assert resume["nb_vehicules"] == 7
        assert "vitesses_moyennes" in statistiques
        print("\n[OK] Le package installé fonctionne hors du dossier source.")


if __name__ == "__main__":
    main()
