"""Tests unitaires pour le moteur de simulation et le réseau routier.

Vérifie l'exécution nominale, la validation des paramètres, l'évolution
des véhicules et le respect des contraintes du réseau selon le TP2.
"""

import json
import pytest
from pathlib import Path

from al_traffic_simulator.core.simulateur import Simulateur
from al_traffic_simulator.models.reseau import ReseauRoutier
from al_traffic_simulator.models.route import Route
from al_traffic_simulator.models.vehicule import Vehicule


# Fixture pour créer un fichier de configuration réseau temporaire
@pytest.fixture
def config_reseau_temporaire(tmp_path):
    """Crée un fichier JSON de configuration réseau minimal et valide."""
    config = {
        "routes": [
            {"nom": "Route_A", "longueur": 1000.0, "limite_vitesse": 60.0, "capacite": 5},
            {"nom": "Route_B", "longueur": 800.0, "limite_vitesse": 50.0, "capacite": 5},
        ],
        "intersections": [
            {"id": "Inter_1", "routes_connectees": ["Route_A", "Route_B"]}
        ],
        "parametres_simulation": {
            "vitesse_min": 20.0,
            "seuil_congestion": 0.7
        },
        "vehicules_initiaux": 4
    }
    fichier = tmp_path / "config_test.json"
    with open(fichier, "w", encoding="utf-8") as f:
        json.dump(config, f)
    return str(fichier)


# ============================================================================
# 1. EXÉCUTION CORRECTE DE LA SIMULATION
# ============================================================================

def test_simulation_execution_nominale(config_reseau_temporaire):
    """Vérifie qu'une simulation avec des paramètres valides s'exécute jusqu'au bout."""
    sim = Simulateur(fichier_config=config_reseau_temporaire)
    stats = sim.lancer_simulation(n_tours=5, delta_t=10.0)

    assert isinstance(stats, dict)
    assert "resume" in stats
    assert "vitesses_moyennes" in stats
    assert "zones_congestion" in stats
    assert "temps_parcours" in stats

    resume = stats["resume"]
    assert resume["nb_vehicules"] == 4
    assert resume["distance_totale_km"] >= 0.0
    assert resume["temps_moyen_min"] == pytest.approx(5 * 10.0 / 60.0, abs=0.1)


# ============================================================================
# 2. GESTION DES PARAMÈTRES INVALIDES
# ============================================================================

def test_simulation_fichier_config_inexistant():
    """Vérifie qu'un chemin de configuration erroné lève FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        Simulateur(fichier_config="chemin/inexistant/config.json")


def test_simulation_n_tours_invalide(config_reseau_temporaire):
    """Vérifie qu'un nombre de tours <= 0 lève ValueError."""
    sim = Simulateur(fichier_config=config_reseau_temporaire)
    with pytest.raises(ValueError, match="n_tours doit être strictement positif"):
        sim.lancer_simulation(n_tours=0, delta_t=10.0)

    with pytest.raises(ValueError, match="n_tours doit être strictement positif"):
        sim.lancer_simulation(n_tours=-5, delta_t=10.0)


def test_simulation_delta_t_invalide(config_reseau_temporaire):
    """Vérifie qu'un delta_t <= 0 lève ValueError."""
    sim = Simulateur(fichier_config=config_reseau_temporaire)
    with pytest.raises(ValueError, match="delta_t doit être strictement positif"):
        sim.lancer_simulation(n_tours=10, delta_t=0.0)

    with pytest.raises(ValueError, match="delta_t doit être strictement positif"):
        sim.lancer_simulation(n_tours=10, delta_t=-15.0)


def test_reseau_mettre_a_jour_delta_t_negatif():
    """Vérifie que la mise à jour du réseau avec delta_t < 0 lève ValueError."""
    reseau = ReseauRoutier()
    with pytest.raises(ValueError, match="delta_t ne peut pas être négatif"):
        reseau.mettre_a_jour(-1.0)


# ============================================================================
# 3. RÈGLES D'ÉVOLUTION DES VÉHICULES
# ============================================================================

def test_vehicules_evoluent_selon_regles_deplacement():
    """Vérifie que les véhicules avancent de manière monotone et incrémentent leur distance."""
    reseau = ReseauRoutier()
    r = Route(nom="R1", longueur=5000.0, limite_vitesse=90.0, capacite=10)
    reseau.routes["R1"] = r

    v = Vehicule(identifiant="V1", position=0.0, vitesse=72.0, route_actuelle=r)
    r.ajouter_vehicule(v)
    reseau.vehicules.append(v)

    # 72 km/h = 20 m/s -> en 10s: +200m
    reseau.mettre_a_jour(delta_t=10.0)

    assert v.position == pytest.approx(200.0)
    assert v.distance_parcourue == pytest.approx(200.0)
    assert v.temps_parcours == pytest.approx(10.0)


def test_vitesse_vehicules_respecte_limites_routes(config_reseau_temporaire):
    """Vérifie qu'aucun véhicule ne roule plus vite que la limite de sa route."""
    sim = Simulateur(fichier_config=config_reseau_temporaire)
    sim.lancer_simulation(n_tours=10, delta_t=20.0)

    for v in sim.reseau.vehicules:
        if v.route_actuelle is not None:
            assert v.vitesse <= v.route_actuelle.limite_vitesse


# ============================================================================
# 4. RESPECT DES CONTRAINTES DU RÉSEAU ROUTIER
# ============================================================================

def test_position_ne_depasse_jamais_longueur_route():
    """Vérifie qu'aucun véhicule ne possède une position strictement supérieure à la longueur de sa route."""
    reseau = ReseauRoutier()
    r = Route(nom="R1", longueur=200.0, limite_vitesse=90.0, capacite=5)
    reseau.routes["R1"] = r

    v = Vehicule(identifiant="V1", position=150.0, vitesse=90.0, route_actuelle=r)
    r.ajouter_vehicule(v)
    reseau.vehicules.append(v)

    # Déplacement important qui dépasserait sans contrainte
    reseau.mettre_a_jour(delta_t=20.0)
    assert v.position <= r.longueur


def test_transition_aux_intersections_en_fin_de_route():
    """Vérifie qu'un véhicule arrivé en fin de route bifurque vers une route connectée."""
    reseau = ReseauRoutier()
    r1 = Route(nom="R1", longueur=100.0, limite_vitesse=90.0)
    r2 = Route(nom="R2", longueur=500.0, limite_vitesse=50.0)
    reseau.routes["R1"] = r1
    reseau.routes["R2"] = r2
    reseau.intersections["I1"] = ["R1", "R2"]

    v = Vehicule(identifiant="V1", position=90.0, vitesse=72.0, route_actuelle=r1)
    r1.ajouter_vehicule(v)
    reseau.vehicules.append(v)

    # Avance de plus de 10m -> atteint 100m sur R1 et doit basculer sur R2 à la position 0.0
    reseau.mettre_a_jour(delta_t=5.0)

    assert v.route_actuelle == r2
    assert v not in r1.vehicules
    assert v in r2.vehicules
    assert v.position >= 0.0
