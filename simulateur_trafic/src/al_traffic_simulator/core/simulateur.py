"""Module principal du simulateur de trafic.

Ce module définit la classe Simulateur qui coordonne le chargement
du réseau, l'exécution temporelle de la simulation, la collecte
des indicateurs et la restitution des résultats.
"""

from __future__ import annotations
from pathlib import Path
from typing import Any, Dict

from ..models.reseau import ReseauRoutier
from .analyseur import Analyseur
from ..out.affichage import Afficheur
from ..out.export import Exporteur
from ..exceptions import (
    ConfigurationInvalideError,
    DonneesManquantesError,
    ParametreInvalideError,
)


def default_config_path() -> Path:
    """Retourne le chemin du réseau de démonstration fourni avec le package.

    La configuration est embarquée dans le paquet (``data/config_reseau.json``)
    afin que ``Simulateur()`` fonctionne après installation, quel que soit le
    répertoire courant.
    """
    return Path(__file__).resolve().parent.parent / "data" / "config_reseau.json"


class Simulateur:
    """Moteur principal de simulation du trafic routier.

    Cette classe pilote l'ensemble des composants :
    - Évolution dynamique du réseau routier
    - Analyse et collecte des indicateurs de performance (vitesses, congestions)
    - Affichage console et génération des visualisations graphiques
    - Export des résultats finaux (JSON, CSV)

    Attributes:
        reseau (ReseauRoutier): Le réseau routier simulé.
        analyseur (Analyseur): Collecteur et agrégateur des métriques.
        afficheur (Afficheur): Module de restitution graphique et console.
        exporteur (Exporteur): Module de sérialisation des sorties.
    """

    def __init__(self, fichier_config: str | Path | None = None) -> None:
        """Initialise le simulateur à partir d'un fichier de configuration.

        Args:
            fichier_config (str | Path | None): Chemin vers le fichier JSON de
                topologie du réseau. Si ``None``, le réseau de démonstration
                embarqué dans le package est utilisé.

        Raises:
            FileNotFoundError: Si le fichier de configuration spécifié n'existe pas.
            ConfigurationInvalideError: Si la configuration contient des erreurs.
        """
        if fichier_config is None:
            fichier_config = default_config_path()
        self.reseau = ReseauRoutier()
        # TP3 partie 2 : encadrement du chargement de configuration
        try:
            self.reseau.charger_depuis_json(fichier_config)
        except FileNotFoundError:
            raise  # conservé tel quel pour compatibilité TP2
        except ConfigurationInvalideError:
            raise  # déjà une erreur métier explicite
        except (KeyError, TypeError, ValueError) as exc:
            raise ConfigurationInvalideError(
                f"Configuration invalide ({fichier_config}) : {exc}"
            ) from exc
        except RuntimeError as exc:  # pragma: no cover - défense en profondeur
            raise ConfigurationInvalideError(
                f"Chargement impossible de la configuration ({fichier_config}) : {exc}"
            ) from exc
        self.analyseur = Analyseur()
        self.afficheur = Afficheur()
        self.exporteur = Exporteur()
        print(f"[Simulateur] {self.reseau}")

    def lancer_simulation(self, n_tours: int = 60, delta_t: float = 60.0) -> Dict[str, Any]:
        """Exécute la boucle de simulation sur un nombre donné de pas de temps.

        À chaque tour, l'état du réseau est mis à jour selon `delta_t`,
        les métriques sont enregistrées par l'analyseur, et l'affichage
        intermédiaire est produit périodiquement. En fin de simulation,
        les statistiques sont calculées, affichées et exportées.

        Args:
            n_tours (int): Nombre de tours de simulation (doit être > 0). Par défaut 60.
            delta_t (float): Durée en secondes de chaque pas de temps (doit être > 0). Par défaut 60.0.

        Returns:
            Dict[str, Any]: Dictionnaire complet des statistiques générées par l'analyseur.

        Raises:
            ParametreInvalideError: Si `n_tours` ou `delta_t` sont inférieurs ou égaux à zéro.
            DonneesManquantesError: Si les données à analyser sont absentes en fin de simulation.
        """
        if n_tours <= 0:
            raise ParametreInvalideError(
                "Le nombre de tours n_tours doit être strictement positif."
            )
        if delta_t <= 0:
            raise ParametreInvalideError(
                "Le pas de temps delta_t doit être strictement positif."
            )

        print(f"\n=== Simulation : {n_tours} tours × {delta_t}s ===\n")
        temps = 0.0

        for tour in range(1, n_tours + 1):
            # TP3 partie 2 : toute erreur métier pendant la boucle n'interrompt
            # pas silencieusement la simulation ; elle est remontée avec du contexte.
            try:
                self.reseau.mettre_a_jour(delta_t)
                temps += delta_t
                self.analyseur.enregistrer(self.reseau, temps)
            except ParametreInvalideError:
                raise
            except (ArithmeticError, AttributeError) as exc:
                raise DonneesManquantesError(
                    f"Données invalides pendant la simulation (tour {tour}, temps {temps}s) : {exc}"
                ) from exc

            if tour % 10 == 0 or tour == n_tours:
                self.afficheur.afficher_console(self.reseau, tour, n_tours, temps)

        # TP3 partie 2 : les calculs statistiques sont des instructions critiques
        try:
            stats = self.analyseur.statistiques(self.reseau)
        except ZeroDivisionError as exc:
            raise DonneesManquantesError(
                "Impossible de calculer les statistiques : division par zéro "
                "(données de simulation manquantes ou vides)."
            ) from exc
        self.afficheur.afficher_resume(stats)
        self.exporteur.exporter_json(stats)
        self.exporteur.exporter_csv(self.analyseur, stats)
        self.afficheur.generer_graphiques(self.analyseur)
        return stats

