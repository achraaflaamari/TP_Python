"""Module de visualisation et de restitution des résultats.

Ce module définit la classe Afficheur qui permet le suivi textuel
en temps réel dans le terminal, l'affichage du bilan global
et la génération de graphiques d'évolution (occupation, vitesses).
"""

from __future__ import annotations
from pathlib import Path
from typing import Dict, Any

from ..models.reseau import ReseauRoutier
from ..core.analyseur import Analyseur


class Afficheur:
    """Gère l'affichage console et les visualisations graphiques du simulateur.

    Permet de suivre en console l'évolution de la simulation pas à pas,
    d'afficher le résumé final et d'enregistrer des graphiques au format PNG.

    Attributes:
        dossier (Path): Répertoire cible pour les fichiers graphiques exportés.
    """

    def __init__(self, dossier: str = "resultats") -> None:
        """Initialise l'afficheur avec un dossier de destination.

        Args:
            dossier (str): Répertoire où seront stockés les graphiques.
                Par défaut "resultats".
        """
        self.dossier = Path(dossier)
        self.dossier.mkdir(parents=True, exist_ok=True)

    def afficher_console(self, reseau: ReseauRoutier, tour: int, n_tours: int, temps: float) -> None:
        """Affiche l'état courant de chaque route du réseau dans le terminal.

        Args:
            reseau (ReseauRoutier): Le réseau routier contenant l'état des routes.
            tour (int): Numéro du tour courant de simulation.
            n_tours (int): Nombre total de tours prévus.
            temps (float): Temps de simulation écoulé en secondes.
        """
        print(f"-- Tour {tour}/{n_tours} | t={temps/60:.0f} min --")
        for nom, info in reseau.etat().items():
            statut = "CONGESTION" if info["congestionee"] else "OK"
            print(f"  {nom:35s} veh={info['nb_vehicules']:2d}  "
                  f"occ={info['occupation']:.0%}  v={info['vitesse_moy']:5.1f} km/h  [{statut}]")
        print()

    def afficher_resume(self, stats: Dict[str, Any]) -> None:
        """Affiche un résumé textuel clair des statistiques globales en fin de simulation.

        Args:
            stats (Dict[str, Any]): Dictionnaire complet des statistiques issues de l'Analyseur.
        """
        r = stats["resume"]
        print("=== RESUME ===")
        print(f"  Distance totale  : {r['distance_totale_km']} km")
        print(f"  Temps moyen      : {r['temps_moyen_min']} min")
        print(f"  Nb véhicules     : {r['nb_vehicules']}")
        print("\n  Vitesses moyennes :")
        for nom, v in stats["vitesses_moyennes"].items():
            print(f"    {nom:35s} {v:.1f} km/h")
        if stats["zones_congestion"]:
            print("\n  Zones de congestion :")
            for nom, prop in stats["zones_congestion"].items():
                print(f"    {nom:35s} {prop:.0%} du temps")
        print()

    def generer_graphiques(self, analyseur: Analyseur) -> None:
        """Génère et sauvegarde les courbes temporelles d'occupation et de vitesse.

        Crée deux fichiers PNG dans le dossier de résultats :
        - `occupation_routes.png` : Évolution de l'occupation par rapport au seuil.
        - `vitesses_routes.png` : Évolution de la vitesse moyenne sur chaque route.

        Args:
            analyseur (Analyseur): L'instance contenant les historiques temporels.
        """
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except ImportError:
            print("[Affichage] matplotlib non disponible.")
            return

        temps_min = [t / 60 for t in analyseur.temps]

        # Occupation
        fig, ax = plt.subplots(figsize=(10, 5))
        for nom, vals in analyseur.historique_occupation.items():
            ax.plot(temps_min, vals, label=nom)
        ax.axhline(0.7, color="red", linestyle="--", label="Seuil congestion")
        ax.set_xlabel("Temps (min)")
        ax.set_ylabel("Occupation")
        ax.set_title("Occupation des routes")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(self.dossier / "occupation_routes.png", dpi=100)
        plt.close(fig)

        # Vitesses
        fig, ax = plt.subplots(figsize=(10, 5))
        for nom, vals in analyseur.historique_vitesses.items():
            ax.plot(temps_min, vals, label=nom)
        ax.set_xlabel("Temps (min)")
        ax.set_ylabel("Vitesse (km/h)")
        ax.set_title("Vitesses moyennes par route")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(self.dossier / "vitesses_routes.png", dpi=100)
        plt.close(fig)

        print(f"[Graphiques] sauvegardés dans {self.dossier}/")

