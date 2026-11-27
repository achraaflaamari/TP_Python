"""Module d'exportation des données de simulation.

Ce module définit la classe Exporteur qui permet la persistance
des résultats de simulation aux formats JSON et CSV pour archivage
ou exploitation dans des outils d'analyse externes.
"""

from __future__ import annotations
import json
import csv
from pathlib import Path
from typing import Dict, Any

from ..core.analyseur import Analyseur


class Exporteur:
    """Gère l'exportation des données statistiques et séries temporelles.

    Fournit les méthodes pour sérialiser le rapport global en JSON
    et les historiques fins (routes et véhicules) sous forme de fichiers CSV.

    Attributes:
        dossier (Path): Répertoire cible pour les fichiers exportés.
    """

    def __init__(self, dossier: str = "resultats") -> None:
        """Initialise l'exporteur avec un répertoire cible.

        Args:
            dossier (str): Chemin du dossier où enregistrer les exports.
                Par défaut "resultats".
        """
        self.dossier = Path(dossier)
        self.dossier.mkdir(parents=True, exist_ok=True)

    def exporter_json(self, stats: Dict[str, Any], nom: str = "resultats.json") -> None:
        """Sérialise le dictionnaire de statistiques au format JSON indenté.

        Args:
            stats (Dict[str, Any]): Dictionnaire complet des statistiques.
            nom (str): Nom du fichier JSON de sortie. Par défaut "resultats.json".
        """
        chemin = self.dossier / nom
        with open(chemin, "w", encoding="utf-8") as f:
            json.dump(stats, f, indent=2, ensure_ascii=False)
        print(f"  [Export] {chemin}")

    def exporter_csv(self, analyseur: Analyseur, stats: Dict[str, Any]) -> None:
        """Exporte l'historique temporel des routes et le bilan des véhicules en fichiers CSV.

        Génère deux fichiers :
        - `routes.csv` : Chronologie des taux d'occupation et des vitesses moyennes par route.
        - `vehicules.csv` : Bilan individuel pour chaque véhicule (distance, temps, vitesse moyenne).

        Args:
            analyseur (Analyseur): Collecteur contenant les séries temporelles.
            stats (Dict[str, Any]): Dictionnaire des statistiques contenant le détail des véhicules.
        """
        # Routes
        chemin = self.dossier / "routes.csv"
        routes = list(analyseur.historique_occupation.keys())
        with open(chemin, "w", newline="", encoding="utf-8") as f:
            fields = ["temps_min"] + [f"occ_{r}" for r in routes] + [f"vit_{r}" for r in routes]
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for i, t in enumerate(analyseur.temps):
                row = {"temps_min": round(t / 60, 1)}
                for r in routes:
                    row[f"occ_{r}"] = round(analyseur.historique_occupation[r][i], 3)
                    row[f"vit_{r}"] = round(analyseur.historique_vitesses[r][i], 1)
                writer.writerow(row)
        print(f"  [Export] {chemin}")

        # Véhicules
        chemin = self.dossier / "vehicules.csv"
        parcours = stats.get("temps_parcours", {})
        with open(chemin, "w", newline="", encoding="utf-8") as f:
            fields = ["identifiant", "temps_min", "distance_km", "vitesse_moy_kmh"]
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for ident, data in parcours.items():
                writer.writerow({"identifiant": ident, **data})
        print(f"  [Export] {chemin}")

