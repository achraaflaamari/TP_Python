# AL-traffic-simulator

**AL-traffic-simulator** est un package Python de simulation de trafic routier.
Il permet de décrire un réseau de routes et d'intersections, d'y placer des
véhicules, de simuler leur circulation pas à pas, puis d'analyser et d'exporter
les résultats (vitesses moyennes, taux d'occupation, congestions, temps de
parcours).

Le package est distribué sous le nom **`AL-traffic-simulator`** et s'importe
avec le nom de module **`al_traffic_simulator`** (sans tiret).

## Fonctionnalités

- Modélisation de **routes** (longueur, vitesse limite, capacité) et d'un
  **réseau routier** avec intersections.
- Gestion des **véhicules** : position, vitesse, déplacement, changement de
  route aux intersections.
- **Simulation** configurable (nombre de tours, pas de temps) avec ralentissement
  automatique en cas de congestion.
- **Statistiques** : vitesses moyennes, zones de congestion, temps et distance
  de parcours par véhicule.
- **Exports** JSON et CSV, plus génération de graphiques PNG avec Matplotlib.
- **Exceptions métier** explicites (`ErreurSimulateur` et ses sous-classes).
- Noyau de calcul optionnel **Cython / Numba** avec repli automatique en Python
  pur : le package fonctionne sans backend compilé.
- Réseau de démonstration embarqué dans le package.

## Installation

Depuis PyPI (ou TestPyPI pour la version de test) :

```bash
python -m pip install AL-traffic-simulator
```

Pour TestPyPI, installez le package depuis TestPyPI et ses dépendances depuis
l'index officiel :

```bash
python -m pip install \
  --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ \
  AL-traffic-simulator
```

## Démarrage rapide

```python
from al_traffic_simulator import Simulateur

# Utilise le réseau de démonstration embarqué dans le package.
simulateur = Simulateur()

# 10 tours de 60 secondes (10 minutes de trafic).
statistiques = simulateur.lancer_simulation(n_tours=10, delta_t=60)

print(statistiques["resume"])
```

Les résultats sont également écrits dans le dossier `resultats/` :
`resultats.json`, `routes.csv`, `vehicules.csv`, `occupation_routes.png` et
`vitesses_routes.png`.

## Utilisation programmatique

### Construire un réseau à la main

```python
from al_traffic_simulator import ReseauRoutier, Route, Vehicule

reseau = ReseauRoutier()

route_a = Route("Route_A", longueur=1000.0, limite_vitesse=60.0, capacite=10)
route_b = Route("Route_B", longueur=800.0, limite_vitesse=50.0, capacite=10)
reseau.routes["Route_A"] = route_a
reseau.routes["Route_B"] = route_b
reseau.intersections["I1"] = ["Route_A", "Route_B"]

vehicule = Vehicule("V-001", position=0.0, vitesse=50.0)
route_a.ajouter_vehicule(vehicule)
reseau.vehicules.append(vehicule)

reseau.mettre_a_jour(delta_t=10.0)
print(vehicule.position)  # position après 10 secondes
print(reseau.etat())      # occupation et congestion par route
```

### Charger un réseau depuis un fichier JSON

```python
from al_traffic_simulator import Simulateur

simulateur = Simulateur("mon_reseau.json")
statistiques = simulateur.lancer_simulation(n_tours=30, delta_t=30)
```

Format attendu :

```json
{
  "routes": [
    {"nom": "R1", "longueur": 1500, "limite_vitesse": 50, "capacite": 25}
  ],
  "intersections": [
    {"id": "I1", "routes_connectees": ["R1", "R2"]}
  ],
  "vehicules_initiaux": 25,
  "parametres_simulation": {
    "vitesse_min": 15,
    "seuil_congestion": 0.7
  }
}
```

## Ligne de commande

Après installation, le point d'entrée suivant lance une simulation de
démonstration :

```bash
al-traffic-simulator
```

ou, de façon équivalente :

```bash
python -m al_traffic_simulator
```

## Structure du projet

```text
simulateur_trafic/
├── pyproject.toml
├── README.md
├── LICENSE
├── src/
│   └── al_traffic_simulator/
│       ├── __init__.py
│       ├── __main__.py
│       ├── exceptions.py
│       ├── core/          # simulateur, analyseur, noyau de calcul
│       ├── models/        # Vehicule, Route, ReseauRoutier
│       ├── out/           # affichage, exports
│       └── data/          # configuration du réseau de démonstration
├── tests/
├── examples/
└── scripts/               # profilage et compilation Cython (TP3)
```

## Tests

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

Avec la couverture :

```bash
python -m pytest --cov=al_traffic_simulator --cov-report=term-missing
```

## Publication

```bash
python -m pip install --upgrade build twine
python -m build
python -m twine check dist/*
python -m twine upload --repository testpypi dist/*
```

## Licence

Ce projet est distribué sous licence MIT. Voir le fichier `LICENSE`.

## Auteur

Achraf LAMARI
