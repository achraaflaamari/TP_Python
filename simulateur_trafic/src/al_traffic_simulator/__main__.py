"""Point d'entrée en ligne de commande : ``python -m al_traffic_simulator``."""

from __future__ import annotations

from .core.simulateur import Simulateur


def main() -> None:
    """Lance une simulation de démonstration sur le réseau embarqué."""
    simulateur = Simulateur()
    simulateur.lancer_simulation(n_tours=60, delta_t=60)


if __name__ == "__main__":
    main()
