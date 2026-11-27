"""Tests unitaires pour le module Route.

Couvre les cas nominaux, limites, invalides et de cohérence
conformément aux spécifications du TP2.
"""

import pytest
from al_traffic_simulator.exceptions import VehiculeDejaPresentError
from al_traffic_simulator.models.route import Route
from al_traffic_simulator.models.vehicule import Vehicule


# ============================================================================
# 1. CAS NOMINAUX
# ============================================================================

def test_creation_route_valide():
    """Vérifie l'instanciation correcte d'une route avec des valeurs valides."""
    route = Route(nom="Avenue Bourguiba", longueur=1500.0, limite_vitesse=50.0, capacite=30)
    assert route.nom == "Avenue Bourguiba"
    assert route.longueur == 1500.0
    assert route.limite_vitesse == 50.0
    assert route.capacite == 30
    assert len(route.vehicules) == 0


def test_ajouter_vehicule_nominal():
    """Vérifie l'ajout d'un véhicule sur une route."""
    route = Route(nom="R1", longueur=1000.0, limite_vitesse=90.0, capacite=10)
    v = Vehicule(identifiant="V1", vitesse=70.0)

    route.ajouter_vehicule(v)
    assert v in route.vehicules
    assert v.route_actuelle == route
    assert v.vitesse == 70.0


def test_retirer_vehicule_nominal():
    """Vérifie le retrait d'un véhicule existant sur la route."""
    route = Route(nom="R1", longueur=1000.0, limite_vitesse=90.0)
    v = Vehicule(identifiant="V1")

    route.ajouter_vehicule(v)
    assert len(route.vehicules) == 1

    route.retirer_vehicule(v)
    assert len(route.vehicules) == 0
    assert v not in route.vehicules


def test_taux_occupation_nominal():
    """Vérifie le calcul nominal du taux d'occupation."""
    route = Route(nom="R1", longueur=1000.0, limite_vitesse=50.0, capacite=4)
    v1 = Vehicule("V1")
    v2 = Vehicule("V2")

    route.ajouter_vehicule(v1)
    route.ajouter_vehicule(v2)
    assert route.taux_occupation() == 0.5


def test_vitesse_moyenne_nominale():
    """Vérifie la moyenne des vitesses des véhicules présents."""
    route = Route(nom="R1", longueur=1000.0, limite_vitesse=90.0)
    v1 = Vehicule("V1", vitesse=40.0)
    v2 = Vehicule("V2", vitesse=60.0)

    route.ajouter_vehicule(v1)
    route.ajouter_vehicule(v2)
    assert route.vitesse_moyenne() == 50.0


def test_est_congestionee_nominal():
    """Vérifie la détection de congestion par rapport au seuil."""
    route = Route(nom="R1", longueur=1000.0, limite_vitesse=50.0, capacite=10)
    for i in range(6):
        route.ajouter_vehicule(Vehicule(f"V{i}"))

    assert not route.est_congestionee(seuil=0.7)  # 60% < 70%

    route.ajouter_vehicule(Vehicule("V6"))
    assert route.est_congestionee(seuil=0.7)  # 70% >= 70%


def test_mettre_a_jour_vehicules_nominal():
    """Vérifie l'avancement de tous les véhicules sur la route."""
    route = Route(nom="R1", longueur=1000.0, limite_vitesse=72.0, capacite=10)
    v1 = Vehicule("V1", position=0.0, vitesse=72.0)  # 20 m/s
    v2 = Vehicule("V2", position=100.0, vitesse=36.0)  # 10 m/s

    route.ajouter_vehicule(v1)
    route.ajouter_vehicule(v2)
    route.mettre_a_jour_vehicules(5.0)

    assert v1.position == pytest.approx(100.0)  # 0 + 20*5
    assert v2.position == pytest.approx(150.0)  # 100 + 10*5


# ============================================================================
# 2. CAS LIMITES
# ============================================================================

def test_route_vide():
    """Cas limite : route sans véhicules."""
    route = Route(nom="R_vide", longueur=500.0, limite_vitesse=50.0)
    assert route.taux_occupation() == 0.0
    assert route.vitesse_moyenne() == 0.0
    assert not route.est_congestionee()


def test_route_pleine():
    """Cas limite : route à 100% de sa capacité."""
    route = Route(nom="R_pleine", longueur=500.0, limite_vitesse=50.0, capacite=2)
    route.ajouter_vehicule(Vehicule("V1"))
    route.ajouter_vehicule(Vehicule("V2"))

    assert route.taux_occupation() == 1.0
    assert route.est_congestionee()


def test_seuil_congestion_extremites():
    """Cas limite : seuil fixé exactement à 0.0 et 1.0."""
    route = Route(nom="R1", longueur=500.0, limite_vitesse=50.0, capacite=2)
    assert route.est_congestionee(seuil=0.0)  # 0.0 >= 0.0

    route.ajouter_vehicule(Vehicule("V1"))
    assert not route.est_congestionee(seuil=1.0)  # 0.5 < 1.0

    route.ajouter_vehicule(Vehicule("V2"))
    assert route.est_congestionee(seuil=1.0)  # 1.0 >= 1.0


def test_retirer_vehicule_non_present():
    """Cas limite : tenter de retirer un véhicule qui n'est pas sur la route."""
    route = Route(nom="R1", longueur=500.0, limite_vitesse=50.0)
    v = Vehicule("V1")
    # Ne doit pas lever d'erreur
    route.retirer_vehicule(v)
    assert len(route.vehicules) == 0


def test_ajouter_vehicule_deja_present():
    """Cas limite / TP3 : ajouter un même véhicule deux fois lève VehiculeDejaPresentError.

    Contrat modifié en TP3 (partie 2) : l'ajout silencieux sans doublon est
    remplacé par une exception métier explicite.
    """
    route = Route(nom="R1", longueur=500.0, limite_vitesse=50.0)
    v = Vehicule("V1")
    route.ajouter_vehicule(v)
    with pytest.raises(VehiculeDejaPresentError, match="est déjà présent"):
        route.ajouter_vehicule(v)
    assert len(route.vehicules) == 1  # invariant : pas de doublon


# ============================================================================
# 3. CAS INVALIDES
# ============================================================================

def test_nom_vide_leve_erreur():
    """Cas invalide : nom vide ou espaces."""
    with pytest.raises(ValueError, match="Le nom de la route ne peut pas être vide"):
        Route(nom="", longueur=500.0, limite_vitesse=50.0)
    with pytest.raises(ValueError, match="Le nom de la route ne peut pas être vide"):
        Route(nom="   ", longueur=500.0, limite_vitesse=50.0)


def test_longueur_negative_ou_nulle_leve_erreur():
    """Cas invalide : longueur <= 0."""
    with pytest.raises(ValueError, match="longueur .* doit être strictement positive"):
        Route(nom="R1", longueur=0.0, limite_vitesse=50.0)
    with pytest.raises(ValueError, match="longueur .* doit être strictement positive"):
        Route(nom="R1", longueur=-100.0, limite_vitesse=50.0)


def test_limite_vitesse_negative_ou_nulle_leve_erreur():
    """Cas invalide : vitesse limite <= 0."""
    with pytest.raises(ValueError, match="limite de vitesse doit être strictement positive"):
        Route(nom="R1", longueur=500.0, limite_vitesse=0.0)
    with pytest.raises(ValueError, match="limite de vitesse doit être strictement positive"):
        Route(nom="R1", longueur=500.0, limite_vitesse=-50.0)


def test_capacite_negative_ou_nulle_leve_erreur():
    """Cas invalide : capacité <= 0."""
    with pytest.raises(ValueError, match="capacité .* doit être strictement positive"):
        Route(nom="R1", longueur=500.0, limite_vitesse=50.0, capacite=0)
    with pytest.raises(ValueError, match="capacité .* doit être strictement positive"):
        Route(nom="R1", longueur=500.0, limite_vitesse=50.0, capacite=-10)


def test_ajouter_vehicule_none_leve_erreur():
    """Cas invalide : passage de None à ajouter_vehicule."""
    route = Route(nom="R1", longueur=500.0, limite_vitesse=50.0)
    with pytest.raises(TypeError, match="ne peut pas être None"):
        route.ajouter_vehicule(None)


def test_seuil_congestion_invalide_leve_erreur():
    """Cas invalide : seuil de congestion hors intervalle [0.0, 1.0]."""
    route = Route(nom="R1", longueur=500.0, limite_vitesse=50.0)
    with pytest.raises(ValueError, match="seuil de congestion doit être compris entre 0.0 et 1.0"):
        route.est_congestionee(seuil=-0.1)
    with pytest.raises(ValueError, match="seuil de congestion doit être compris entre 0.0 et 1.0"):
        route.est_congestionee(seuil=1.2)


def test_mettre_a_jour_delta_t_negatif_leve_erreur():
    """Cas invalide : delta_t négatif."""
    route = Route(nom="R1", longueur=500.0, limite_vitesse=50.0)
    with pytest.raises(ValueError, match="delta_t ne peut pas être négatif"):
        route.mettre_a_jour_vehicules(-5.0)


# ============================================================================
# 4. COHÉRENCE
# ============================================================================

def test_vitesse_vehicule_plafonnee_par_limite_route():
    """Cohérence : si un véhicule roule plus vite que la route, sa vitesse est bridée."""
    route = Route(nom="Zone30", longueur=500.0, limite_vitesse=30.0)
    v = Vehicule("V1", vitesse=90.0)

    route.ajouter_vehicule(v)
    assert v.vitesse == 30.0


def test_ralentissement_en_cas_de_congestion():
    """Cohérence : lors d'une congestion (taux >= 70%), la vitesse de déplacement est réduite de 50%."""
    route = Route(nom="R_cong", longueur=1000.0, limite_vitesse=72.0, capacite=2)
    # Ajouter 2 véhicules pour être à 100% de capacité (> 70%)
    v1 = Vehicule("V1", position=0.0, vitesse=72.0)  # 72 km/h = 20 m/s
    v2 = Vehicule("V2", position=0.0, vitesse=72.0)

    route.ajouter_vehicule(v1)
    route.ajouter_vehicule(v2)

    # Sans congestion en 10s: 20 m/s * 10s = 200m
    # Avec facteur 0.5 congestion: 10 m/s * 10s = 100m
    route.mettre_a_jour_vehicules(10.0)

    assert v1.position == pytest.approx(100.0)
    # La vitesse nominale de l'objet véhicule est restaurée pour le prochain tour
    assert v1.vitesse == 72.0
