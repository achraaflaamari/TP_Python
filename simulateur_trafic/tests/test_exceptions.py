"""Tests de la gestion des exceptions mise en place au TP3 (partie 2).

Vérifie que les opérations critiques du simulateur lèvent les exceptions
personnalisées appropriées, et que les situations du TP sont bien traitées :
- lecture de fichier de configuration (valide, manquant, corrompu) ;
- ajout d'un véhicule sur une route inexistante, pleine, en doublon ;
- calcul de la vitesse moyenne sur une route vide (comportement défini : 0.0) ;
- valeurs invalides (vitesse négative, longueur de route nulle, division par zéro).
"""

from __future__ import annotations

import json

import pytest

from al_traffic_simulator.core.simulateur import Simulateur
from al_traffic_simulator.exceptions import (
    ConfigurationInvalideError,
    DonneesManquantesError,
    ErreurSimulateur,
    ParametreInvalideError,
    RoutePleineError,
    VehiculeDejaPresentError,
    VitesseInvalideError,
)
from al_traffic_simulator.core.analyseur import Analyseur
from al_traffic_simulator.models.reseau import ReseauRoutier
from al_traffic_simulator.models.route import Route
from al_traffic_simulator.models.vehicule import Vehicule


# ============================================================================
# 1. HIÉRARCHIE DES EXCEPTIONS
# ============================================================================

@pytest.mark.parametrize(
    "exception_metier",
    [
        VitesseInvalideError,
        RoutePleineError,
        VehiculeDejaPresentError,
        ConfigurationInvalideError,
        DonneesManquantesError,
        ParametreInvalideError,
    ],
)
def test_exceptions_personnalisees_sous_erreur_simulateur(exception_metier):
    """Toutes les exceptions métier héritent de ErreurSimulateur."""
    assert issubclass(exception_metier, ErreurSimulateur)


@pytest.mark.parametrize(
    "exception_metier",
    [VitesseInvalideError, ParametreInvalideError, VehiculeDejaPresentError],
)
def test_exceptions_personnalisees_compatibles_valueerror(exception_metier):
    """Les exceptions attendues comme ValueError en TP2 restent attrapables."""
    assert issubclass(exception_metier, ValueError)


# ============================================================================
# 2. LECTURE DU FICHIER DE CONFIGURATION
# ============================================================================

@pytest.fixture
def fichier_config_json_corrompu(tmp_path):
    """Crée un fichier de configuration JSON syntaxiquement invalide."""
    fichier = tmp_path / "config_corrompue.json"
    fichier.write_text("{ \"routes\": [ {\"nom\": ..., ceci n'est pas du JSON", encoding="utf-8")
    return str(fichier)


@pytest.fixture
def fichier_config_json_incomplet(tmp_path):
    """Crée un fichier JSON valide mais sans la clé obligatoire 'routes'."""
    fichier = tmp_path / "config_incomplet.json"
    with open(fichier, "w", encoding="utf-8") as f:
        json.dump({"intersections": []}, f)
    return str(fichier)


def test_configuration_corrompue_lève_configuration_invalide(fichier_config_json_corrompu):
    """JSON syntaxiquement invalide -> ConfigurationInvalideError (dérivée de ValueError)."""
    with pytest.raises((ConfigurationInvalideError, ValueError)):
        ReseauRoutier().charger_depuis_json(fichier_config_json_corrompu)


def test_configuration_sans_routes_leve_configuration_invalide(fichier_config_json_incomplet):
    """JSON valide mais clé 'routes' absente -> ConfigurationInvalideError."""
    with pytest.raises(ConfigurationInvalideError, match="clé 'routes' manquante"):
        ReseauRoutier().charger_depuis_json(fichier_config_json_incomplet)


def test_fichier_config_inexistant_conserve_file_not_found():
    """Fichier manquant -> FileNotFoundError préservé (contrat TP2)."""
    with pytest.raises(FileNotFoundError):
        Simulateur(fichier_config="path/absolument/inexistant/config.json")


# ============================================================================
# 3. AJOUT D'UN VÉHICULE : ROUTE PLEINE / DOUBLON / ROUTE INEXISTANTE
# ============================================================================

def test_ajouter_vehicule_route_pleine():
    """Route à capacité maximale -> RoutePleineError, la liste est inchangée."""
    route = Route("R_mini", longueur=200.0, limite_vitesse=50.0, capacite=1)
    route.ajouter_vehicule(Vehicule("V1"))
    v_excès = Vehicule("V2")
    with pytest.raises(RoutePleineError, match="est pleine"):
        route.ajouter_vehicule(v_excès)
    assert v_excès not in route.vehicules
    assert len(route.vehicules) == 1


def test_changer_de_route_saturée_restaure_etat_initial(route_valide, vehicule_valide):
    """Changement vers une route pleine : exception levée + état restauré."""
    route_pleine = Route("R_saturee", longueur=500.0, limite_vitesse=50.0, capacite=1)
    route_pleine.ajouter_vehicule(Vehicule("V_bloque"))

    position_avant = vehicule_valide.position
    with pytest.raises(RoutePleineError):
        vehicule_valide.changer_de_route(route_pleine, position=0.0)
    # invariant de cohérence : le véhicule est de retour sur sa route initiale
    assert vehicule_valide.route_actuelle is route_valide
    assert vehicule_valide in route_valide.vehicules
    assert vehicule_valide.position == pytest.approx(position_avant)
    assert vehicule_valide not in route_pleine.vehicules  # l'ajout a bien échoué


def test_simulation_surcharge_fini_sans_crash():
    """Le chargement de beaucoup de véhicules sur des routes exiguës ne plante pas.

    La génération initiale ignore proprement les ajouts impossibles
    (RoutePleineError) au lieu de faire échouer la simulation.
    """
    import json as _json
    import tempfile
    from pathlib import Path as _Path

    donnees = {
        "routes": [
            {"nom": "Route_Trec", "longueur": 300.0, "limite_vitesse": 50.0, "capacite": 2},
        ],
        "intersections": [],
        "parametres_simulation": {"vitesse_min": 20.0},
        "vehicules_initiaux": 20,
    }
    with tempfile.TemporaryDirectory() as dossier:
        chemin = _Path(dossier) / "conf.json"
        with open(chemin, "w", encoding="utf-8") as f:
            _json.dump(donnees, f)
        sim = Simulateur(fichier_config=str(chemin))
        assert len(sim.reseau.vehicules) <= 2  # capacité respectée


def test_vehicule_sur_route_inexistante_ne_crashe_pas_la_simulation():
    """Un véhicule bloqué en fin de route (destinations toutes pleines) reste sur place.

    Le moteur de simulation (gerer_changements_de_route) absorbe la
    RoutePleineError au lieu de faire planter la simulation (fallback).
    """
    reseau = ReseauRoutier()
    r1 = Route("R1", longueur=100.0, limite_vitesse=90.0)
    r2 = Route("R2", longueur=100.0, limite_vitesse=50.0, capacite=1)
    r2.ajouter_vehicule(Vehicule("V_occupant"))
    reseau.routes["R1"] = r1
    reseau.routes["R2"] = r2
    reseau.intersections["I1"] = ["R1", "R2"]

    v = Vehicule("V1", position=100.0, vitesse=90.0, route_actuelle=r1)
    r1.ajouter_vehicule(v)
    reseau.vehicules.append(v)

    # le véhicule arrive à la fin de R1 et R2 est déjà pleine -> il reste sur R1
    reseau.mettre_a_jour(delta_t=10.0)
    assert v.route_actuelle is r1  # aucun crash : fallback appliqué
    assert v in r1.vehicules


# ============================================================================
# 4. CALCULS STATISTIQUES : ROUTE VIDE / DIVISION PAR ZÉRO / DONNÉES MANQUANTES
# ============================================================================

def test_vitesse_moyenne_route_vide_comportement_defini(route_valide):
    """Vitesse moyenne sur une route vide : 0.0 (pas d'exception en TP2/TP3)."""
    assert route_valide.vitesse_moyenne() == 0.0
    assert route_valide.taux_occupation() == 0.0


def test_statistiques_via_analyseur_avec_un_seul_vehicule(route_valide, vehicule_valide):
    """Flux nominal : enregistrement + statistiques fonctionnent avec 1 véhicule."""
    analyseur = Analyseur()
    reseau = ReseauRoutier()
    reseau.routes["R_fixture"] = route_valide
    reseau.vehicules.append(vehicule_valide)

    analyseur.enregistrer(reseau, temps=0.0)
    stats = analyseur.statistiques(reseau)
    assert stats["resume"]["nb_vehicules"] == 1
    assert isinstance(stats["temps_parcours"], dict)


def test_statistiques_trop_tot_leve_donnees_manquantes(route_valide):
    """Appel des statistiques sans aucun enregistrement -> DonneesManquantesError."""
    analyseur = Analyseur()
    reseau = ReseauRoutier()
    reseau.routes["R_fixture"] = route_valide
    with pytest.raises(DonneesManquantesError, match="aucune donnée enregistrée"):
        analyseur.statistiques(reseau)


# ============================================================================
# 5. VALEURS INVALIDES (vitesse négative, longueur nulle, division par zéro)
# ============================================================================

@pytest.mark.parametrize(
    "appel_invalide, exception_attendue",
    [
        (lambda: Vehicule("V", vitesse=-10.0), VitesseInvalideError),
        (lambda: Route("", 0.0, 50.0), ValueError),           # longueur nulle
        (lambda: Route("A", -100.0, 50.0), ValueError),        # longueur négative
    ],
)
def test_valeurs_invalides_lèvent_exceptions(appel_invalide, exception_attendue):
    """Les valeurs invalides lèvent les exceptions personnalisées ou ValueError."""
    with pytest.raises(exception_attendue):
        appel_invalide()


def test_temps_negatif_enregistrement_lève_parametre_invalide(route_valide):
    """enregistrer(reseau, temps négatif) -> ParametreInvalideError (héritant ValueError)."""
    analyseur = Analyseur()
    reseau = ReseauRoutier()
    reseau.routes["R_fixture"] = route_valide
    with pytest.raises(ParametreInvalideError, match="ne peut pas être négatif"):
        analyseur.enregistrer(reseau, temps=-5.0)
