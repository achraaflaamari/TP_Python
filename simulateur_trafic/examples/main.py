#!/usr/bin/env python3
"""Exemple d'utilisation du package installé : simulation du réseau embarqué."""

from __future__ import annotations

from al_traffic_simulator import Simulateur


def main() -> None:
    """Charge le réseau de démonstration et lance 60 minutes de simulation."""
    simulateur = Simulateur()
    simulateur.lancer_simulation(n_tours=60, delta_t=60)


if __name__ == "__main__":
    main()
