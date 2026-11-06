#!/usr/bin/env python3
"""Point d'entrée du simulateur de trafic routier."""

from core.simulateur import Simulateur

simu = Simulateur(fichier_config="data/config_reseau.json")
simu.lancer_simulation(n_tours=60, delta_t=60) 
