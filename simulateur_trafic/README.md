# Rapport TP3 — Tests avancés, couverture du code et optimisation du package Python

Projet : `simulateur_trafic` (v0.2.0) — branche `tp3`
Python 3.15, venv locale `simulateur_trafic/.venv`

## 1. Travail réalisé

### Partie 1 — Fixtures et tests paramétrés
| Livrable | Fichier | Détail |
|---|---|---|
| Fixtures | `tests/conftest.py` | `route_valide` (Route 1000 m / 90 km/h / cap. 10) et `vehicule_valide` (72 km/h à 100 m), utilisées par `test_vehicule.py`, `test_route.py`, `test_parametres.py`, `test_exceptions.py` |
| Tests paramétrés | `tests/test_parametres.py` | 3 jeux paramétrés et **≥ 5 cas** : vitesse de création (2 normaux + 1 limite + 2 invalides), `avancer(delta_t)` (2 normaux + 1 limite + 2 invalides), taux d'occupation & dépassement de capacité. Chaque cas vérifie le résultat attendu explicitement. |

### Partie 2 — Gestion des exceptions
Hiérarchie créée dans `exceptions.py` (base : `ErreurSimulateur`) :

| Exception | Parent(s) | Levée par |
|---|---|---|
| `VitesseInvalideError` | `ErreurSimulateur, ValueError` | `Vehicule.__init__` (vitesse négative) |
| `PositionInvalideError` | idem | `Vehicule.__init__` / `changer_de_route` (position hors route) |
| `VehiculeInvalideError` | idem | `avancer()` (delta_t négatif, calcul impossible) |
| `RoutePleineError` | `ErreurSimulateur` | `Route.ajouter_vehicule()` (capacité atteinte) |
| `VehiculeDejaPresentError` | `ErreurSimulateur, ValueError` | `Route.ajouter_vehicule()` (doublon) |
| `CapaciteInvalideError` | `ErreurSimulateur, ValueError` | `Route.__init__` (capacité <= 0) |
| `ConfigurationInvalideError` | idem | `reseau.charger_depuis_json` (JSON corrompu / clé manquante), `Simulateur.__init__` |
| `ParametreInvalideError` | idem | `delta_t`/`n_tours`/`temps`/`seuil` invalides |
| `DonneesManquantesError` | `ErreurSimulateur` | `analyseur.statistiques` (aucun enregistrement), `ZeroDivisionError` converti |

Blocages `try/except` ajoutés autour des instructions critiques :
- `vehicule.avancer()` : calcul du déplacement (TypeError/ZeroDivisionError) + restauration d'état dans `changer_de_route()`
- `route.ajouter_vehicule()` : pleine / doublon -> exceptions métier
- `reseau.charger_depuis_json()` : `json.JSONDecodeError` -> `ConfigurationInvalideError` ; `FileNotFoundError` **préservé** (contrat TP2)
- `reseau._generer_vehicules()` / `gerer_changements_de_route()` : absorbe `RoutePleineError` (fallback : le véhicule reste en fin de route ou est ignoré)
- `simulateur.lancer_simulation()` : boucle et agrégation statistiques encadrées
- `analyseur.*` : divisions par zéro -> `DonneesManquantesError`

**Adaptation minimale documentée** : `test_ajouter_vehicule_deja_present` (TP2) attend désormais `VehiculeDejaPresentError` au lieu d'un ajout silencieux — changement de contract demandé par l'énoncé.

### Rapport de couverture (`pytest --cov`, lignes non exécutées affichées)

| Module | Couverture |
|---|---|
| `exceptions.py` | 100 % |
| `out/export.py` | 100 % |
| `models/route.py` | 94.5 % |
| `out/affichage.py` | 95.0 % |
| `models/reseau.py` | 90.4 % |
| `models/vehicule.py` | 92.9 % |
| `core/analyseur.py` | 85.0 % |
| `core/perf.py` | 65.6 % (branches fallback backend ; le code JIT/C n'est pas tracé par coverage) |
| `core/simulateur.py` | 80.0 % |
| **Total** | **88.5 %** — 97 tests, tous passants |

Rapport complet : `pytest --cov=models --cov=core --cov=out --cov=exceptions --cov-report=term-missing` (config `[tool.coverage]` dans `pyproject.toml`).

## 2. Partie 3 — Profiling et optimisation

### 2.a Profilage cProfile (`profilage.py` → `resultats/profiling_cprofile.txt`)
Simulation 300 tours × 10 s, 400 véhicules, 8 routes (2.15 s total) :
- **`reseau.gerer_changements_de_route`** : fonction métier hotspot (0.40 s cumulés, 0.05 s brut) — routage aléatoire + appels `changer_de_route` par objet
- `reseau.mettre_a_jour` : 0.49 s cumulés (ensemble de la mise à jour pas de temps)
- matplotlib (génération de graphiques) : 1.56 s — hors noyau de simulation (I/O)
- Aussi : la boucle `Vehicule.avancer`/`Route.mettre_a_jour_vehicules` est le cœur à optimiser.

### 2.b/2.c Optimisation : Cython + Numba (`core/perf.py`)
Extraction du noyau numérique (déplacement + plafonnement) en une fonction vectorisée numpy, 3 implémentations équivalentes :
1. **Cython** (`core/perf_cython.pyx`, compilée via `python build_cython.py`)
2. **Numba** (`@numba.njit(cache=True)`, `core/perf.py`)
3. **Python pur** (référence, fallback garantissant la non-régression)

Intégration : `Route.mettre_a_jour_vehicules()` utilise le chemin vectorisé
au-delà de 64 véhicules (résultats bit-à-bit identiques à la boucle historique ;
fallback auto au moindre problème).

**Benchmark** (N = 200 000 vecteurs, `resultats/benchmark_noyau.txt`) :

| Backend | Durée (ms) | Accélération | Résultats identiques |
|---|---|---|---|
| Python pur | 108.3 | ×1.0 | (référence) |
| Numba     | 6.97  | ×15.5 | ✔ exacte |
| Cython    | 1.05  | ×103 | ✔ exacte |

## 3. Non-régression
- Les 85 tests du TP2 + TP3 P1/P2 passent sans modification (sauf le 1 documenté ci-dessus) ; 12 nouveaux tests noyau/profiling (`tests/test_perf.py`) → **97 tests au total**.
- `main.py` s'exécute normalement et produit les exports/graphiques.
- `numba`/`cython` sont *optionnels à l'exécution* : sans eux, tout fonctionne via le fallback Python pur.

## 4. Reproductibilité
```bash
cd simulateur_trafic
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python build_cython.py                                          # backend Cython
python -m pytest --cov=models --cov=core --cov=out --cov=exceptions \
       --cov-report=term-missing                                # tests + couverture
python profilage.py                                             # cProfile + benchmark
```
