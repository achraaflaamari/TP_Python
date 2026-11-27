"""Tests du noyau de calcul optimisé (TP3, partie 3).

Vérifie l'équivalence numérique exacte entre les 3 implémentations du noyau
(Cython / Numba / Python pur) et l'équivalence de la simulation via le
chemin vectorisé et la boucle classique de ``Route.mettre_a_jour_vehicules``.
"""

from __future__ import annotations

import numpy as np
import pytest

from al_traffic_simulator.core.perf import (
    IMPL_ACTIVE,
    calculer_deplacements,
    calculer_deplacements_python,
    HAVE_CYTHON,
    HAVE_NUMBA,
)
from al_traffic_simulator.models.route import Route
from al_traffic_simulator.models.vehicule import Vehicule


# ---------------------------------------------------------------------------
# 1. ÉQUIVALENCE NUMÉRIQUE DU NOYAU
# ---------------------------------------------------------------------------

# Cas simples, résultats attendus calculés à la main :
# deplacement = ((vitesse * facteur) / 3.6) * delta_t
@pytest.mark.parametrize(
    "vitesse, position, longueur, delta_t, facteur, position_attendue",
    [
        (72.0, 0.0, 1000.0, 10.0, 1.0, 200.0),       # 72 km/h = 20 m/s × 10 s
        (72.0, 0.0, 1000.0, 10.0, 0.5, 100.0),       # congestion ×0.5
        (90.0, 900.0, 1000.0, 10.0, 1.0, 1000.0),    # dépassement -> plafonné
        (50.0, 100.0, 1000.0, 0.0, 1.0, 100.0),      # delta_t nul -> immobile
        (0.0, 50.0, 1000.0, 10.0, 1.0, 50.0),        # vitesse nulle
    ],
)
def test_noyau_python_cas_attendus(vitesse, position, longueur, delta_t, facteur, position_attendue):
    """Le noyau Python-pur reproduit exactement la formule de Vehicule.avancer()."""
    positions, deplacements = calculer_deplacements_python(
        [vitesse], [position], [longueur], delta_t, facteur
    )
    assert positions[0] == position_attendue
    assert deplacements[0] == pytest.approx(((vitesse * facteur) / 3.6) * delta_t)


def test_noyau_dispatch_backend_connu():
    """Le dispatch sélectionne un backend disponible et renvoie son nom."""
    positions, deplacements, backend = calculer_deplacements(
        [72.0], [100.0], [1000.0], 10.0, 1.0
    )
    assert backend == IMPL_ACTIVE
    assert backend in {"python", "numba", "cython"}
    assert positions[0] == pytest.approx(300.0)
    assert deplacements[0] == pytest.approx(200.0)


def test_noyau_equivalence_exacte_multi_backends():
    """Sur des données aléatoires, tous les backends disponibles donnent le
    strict même résultat bit-à-bit que l'implémentation Python de référence."""
    rng = np.random.default_rng(7)
    n = 500
    vitesses = rng.uniform(10.0, 130.0, size=n).tolist()
    positions = rng.uniform(0.0, 500.0, size=n).tolist()
    longueurs = [1000.0] * n

    ref_pos, ref_dep = calculer_deplacements_python(vitesses, positions, longueurs, 10.0, 1.0)
    pos_kernel, dep_kernel, _ = calculer_deplacements(vitesses, positions, longueurs, 10.0, 1.0)

    assert pos_kernel == ref_pos  # égalité stricte (pas d'approx)
    assert dep_kernel == ref_dep


def test_noyau_liste_vide():
    """Une liste vide de véhicules renvoie une liste vide, quel que soit le backend."""
    positions, deplacements, _ = calculer_deplacements([], [], [], 10.0, 1.0)
    assert positions == []
    assert deplacements == []


# ---------------------------------------------------------------------------
# 2. ROUTE : BOUCLE CLASSIQUE == CHEMIN VECTORISÉ
# ---------------------------------------------------------------------------

def test_mettre_a_jour_chemin_vectorise_equivalent_boucle_classique():
    """La route met à jour identiquement via le noyau et via la boucle historique.

    Deux routes clones (même capacité, véhicules de mêmes caractéristiques), l'une
    passe par _mettre_a_jour_vectorise, l'autre par la boucle classique : état
    final strictement identique.
    """
    route_noyau = Route("R_noyau", longueur=2000.0, limite_vitesse=90.0, capacite=100)
    route_classique = Route("R_classique", longueur=2000.0, limite_vitesse=90.0, capacite=100)
    for i in range(80):  # 80 >= 64 : chemin vectorisé déclenché
        vitesse = 20.0 + (i % 60) * 1.2
        route_noyau.ajouter_vehicule(Vehicule(f"VN{i}", position=i * 7.0, vitesse=vitesse))
        route_classique.ajouter_vehicule(Vehicule(f"VC{i}", position=i * 7.0, vitesse=vitesse))

    route_noyau._mettre_a_jour_vectorise(10.0, 1.0)
    # Boucle classique historique, identique à celle de mettre_a_jour_vehicules :
    for v in list(route_classique.vehicules):
        vitesse_origine = v.vitesse
        v.vitesse = min(v.vitesse, route_classique.limite_vitesse) * 1.0
        v.avancer(10.0)
        v.vitesse = vitesse_origine  # restaurer pour le prochain calcul

    for vn, vc in zip(route_noyau.vehicules, route_classique.vehicules):
        assert vn.position == pytest.approx(vc.position)
        assert vn.distance_parcourue == pytest.approx(vc.distance_parcourue)
        assert vn.temps_parcours == pytest.approx(vc.temps_parcours)


def test_mettre_a_jour_grande_route_conservation_quantity():
    """Sur une grosse route (chemin vectorisé, pas de congestion), distance_parcourue
    = déplacement non plafonné et position plafonnée à la longueur (contrat de avancer())."""
    route = Route("R_big", longueur=1000.0, limite_vitesse=90.0, capacite=200)
    for i in range(100):  # 100/200 = 50% : pas de congestion, facteur 1.0
        route.ajouter_vehicule(Vehicule(f"V{i}", position=900.0, vitesse=90.0))

    route.mettre_a_jour_vehicules(10.0)  # 90 km/h = 25 m/s × 10 = 250 m

    for v in route.vehicules:
        assert v.position == 1000.0          # plafonné exactement à la longueur
        assert v.distance_parcourue == pytest.approx(250.0)  # non plafonné
        assert v.temps_parcours == pytest.approx(10.0)


def test_mettre_a_jour_grande_route_congestion_facteur_50():
    """Via le chemin vectorisé, le ralentissement en congestion (>=70%) s'applique aussi."""
    route = Route("R_cong", longueur=1000.0, limite_vitesse=90.0, capacite=200)
    for i in range(150):  # 150/200 = 75% >= 70% -> facteur 0.5
        route.ajouter_vehicule(Vehicule(f"V{i}", position=900.0, vitesse=90.0))

    route.mettre_a_jour_vehicules(10.0)

    for v in route.vehicules:
        # 90 km/h = 25 m/s ; congestion : 12.5 m/s × 10 s = 125 m
        assert v.position == 1000.0
        assert v.distance_parcourue == pytest.approx(125.0)


def test_backends_optionnels_disponibles():
    """État documenté des backends (dépend de l'environnement CI/local)."""
    assert IMPL_ACTIVE in {"python", "numba", "cython"}
    if IMPL_ACTIVE == "cython":
        assert HAVE_CYTHON and HAVE_NUMBA
    elif IMPL_ACTIVE == "numba":
        assert HAVE_NUMBA and not HAVE_CYTHON
    else:
        assert not (HAVE_NUMBA or HAVE_CYTHON)
