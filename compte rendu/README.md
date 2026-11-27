# Compte rendu — TP : Distribution d'un package Python

| Élément | Valeur |
|---|---|
| Étudiant | **Achraf LAMARI** |
| Nom du projet distribué | **`AL-traffic-simulator`** |
| Nom du module importable | **`al_traffic_simulator`** |
| Version | **1.0.0** |
| Python minimal | **3.10** |
| Licence | **MIT** |
| Branche de travail | `tp4-distribution` |
| Branche du compte rendu | `tp4-compte-rendu` |
| Index de test | <https://test.pypi.org/project/AL-traffic-simulator/> |

> Le nom `traffic-simulator` demandé dans l'énoncé a été remplacé par
> `AL-traffic-simulator` afin d'éviter toute collision avec les projets déjà
> publiés par d'autres étudiants. Le nom du module, lui, ne contient pas de
> tiret : `al_traffic_simulator`.

## 1. Organisation du projet

Le code a été réorganisé selon la disposition `src/`, qui sépare clairement le
code source, les tests, les exemples et la documentation :

```text
simulateur_trafic/
├── pyproject.toml
├── README.md
├── LICENSE
├── MANIFEST.in
├── client.py
├── src/
│   └── al_traffic_simulator/
│       ├── __init__.py          # API publique
│       ├── __main__.py          # python -m al_traffic_simulator
│       ├── exceptions.py
│       ├── core/                # simulateur, analyseur, noyau de calcul
│       ├── models/              # Vehicule, Route, ReseauRoutier
│       ├── out/                 # affichage, exports
│       └── data/                # config_reseau.json embarquée
├── tests/
├── examples/
├── scripts/                     # profilage et compilation Cython (TP3)
├── resultats/
└── compte_rendu/
```

Points de la partie 1 :

- [x] Dossier du package identifié : `src/al_traffic_simulator/`.
- [x] Fichier `__init__.py` présent à la racine du package et dans chaque
  sous-package (`core`, `models`, `out`).
- [x] Code source, tests et documentation séparés.
- [x] Imports internes convertis en imports relatifs ; imports publics exposés
  par `al_traffic_simulator/__init__.py`.
- [x] `README.md` rédigé (présentation, fonctionnalités, installation, exemples).
- [x] Fonctionnalités du simulateur inchangées : les 97 tests du TP3 passent.

Vérification des tests :

```text
$ python -m pytest
============================= test session starts =============================
collected 97 items

tests/test_exceptions.py .......................                         [ 23%]
tests/test_parametres.py ...............                                 [ 39%]
tests/test_perf.py ............                                          [ 51%]
tests/test_route.py .....................                                [ 73%]
tests/test_simulation.py .........                                       [ 82%]
tests/test_vehicule.py .................                                 [100%]

============================== 97 passed in 1.35s ==============================
```

## 2. Fichier `pyproject.toml`

Le fichier complet est fourni dans ce dossier : [`pyproject.toml`](pyproject.toml).

Les choix principaux sont les suivants :

| Section / clé | Valeur | Rôle |
|---|---|---|
| `[build-system].requires` | `setuptools>=77`, `wheel` | Outils nécessaires à la construction |
| `[build-system].build-backend` | `setuptools.build_meta` | Backend utilisé par `python -m build` |
| `[project].name` | `AL-traffic-simulator` | Nom du projet sur l'index |
| `[project].version` | `1.0.0` | Version initiale |
| `[project].description` | Package Python de simulation de trafic routier | Description courte |
| `[project].authors` | Achraf LAMARI | Auteur |
| `[project].requires-python` | `>=3.10` | Version minimale de Python |
| `[project].license` | `MIT` | Licence SPDX |
| `[project].dependencies` | `numpy>=1.24`, `matplotlib>=3.5` | Dépendances d'exécution |
| `[project.optional-dependencies].perf` | `numba`, `cython` | Backends d'optimisation optionnels |
| `[tool.setuptools].package-dir` | `{"" = "src"}` | Indique la disposition `src/` |
| `[tool.setuptools.packages.find].where` | `["src"]` | Découverte automatique des packages |
| `[tool.setuptools.package-data]` | `data/*.json` | Embarque le réseau de démonstration |

Le réseau de démonstration est ainsi inclus dans la wheel et dans la sdist :
`Simulateur()` fonctionne après installation, sans dépendre du dossier source.

## 3. Fichier `README.md`

Le fichier complet est fourni dans ce dossier : [`README.md`](README.md). Il
présente le simulateur, ses fonctionnalités, l'installation, un démarrage rapide,
l'utilisation programmatique, le format JSON, la ligne de commande, les tests et
la licence.

## 4. Réponses aux questions

### Partie 2 — `[build-system]` et nom du projet / nom du module

**Rôle de `[build-system]`.** Cette section décrit l'environnement de
construction, et non l'environnement d'exécution. Elle indique :

- les paquets à installer dans un environnement isolé avant de construire
  (`requires`, ici `setuptools` et `wheel`) ;
- le backend chargé pour fabriquer la sdist et la wheel (`build-backend`, ici
  `setuptools.build_meta`).

Ainsi, `python -m build` crée un environnement temporaire, y installe les
dépendances de construction, puis appelle le backend. L'utilisateur final n'a
pas besoin de setuptools pour *utiliser* le package, seulement pour le
construire ou l'installer depuis une sdist.

**Nom du projet et nom du module.** Le nom du projet (`AL-traffic-simulator`)
est l'identité du paquet sur l'index PyPI/TestPyPI et dans `pip install`. Il est
normalisé par les outils (minuscules, tirets) et peut contenir des tirets. Le nom
du module (`al_traffic_simulator`) est le nom du dossier Python importable ; il
doit être un identifiant Python valide, donc **sans tiret**. C'est ce nom qui est
utilisé dans `import al_traffic_simulator`. Les deux noms sont reliés par la
configuration de découverte des packages dans `pyproject.toml`.

### Partie 3 — sdist et wheel

**La sdist** (source distribution, `.tar.gz`) contient le code source, le
`pyproject.toml`, le README, la licence et les fichiers nécessaires à la
construction. À l'installation, `pip` doit construire la wheel (étape pouvant
nécessiter un compilateur pour les extensions natives). Elle est utile pour
auditer le code, redistribuer les sources, ou installer sur une plateforme pour
laquelle aucune wheel n'est disponible.

**La wheel** (`.whl`) est une distribution déjà construite, prête à être
installée : `pip` se contente de la décompresser dans `site-packages`. Elle est
plus rapide, ne nécessite pas d'outil de build et évite les erreurs de
compilation. Elle peut être universelle (`py3-none-any`, notre cas, car le
package est en Python pur) ou spécifique à une plateforme et à une version de
Python. C'est le format privilégié pour l'installation normale ; la sdist reste
la source de référence et le format de secours.

### Partie 4 — Tester depuis un autre répertoire

Il faut tester le package installé depuis un répertoire extérieur au projet pour
vérifier que les imports proviennent bien de `site-packages` et non du dossier
source. Si l'on exécute le code depuis la racine du projet, Python peut trouver
les modules locaux via le répertoire courant ou `PYTHONPATH` : un module oublié
dans la wheel, un mauvais `package-dir`, un fichier de données non embarqué ou
une dépendance non déclarée peuvent alors passer inaperçus. Le test depuis un
autre répertoire reproduit les conditions réelles d'un utilisateur du package.

### Partie 5 — TestPyPI

TestPyPI est un index de test séparé de PyPI. Il permet de répéter toute la
chaîne de publication (métadonnées, rendu du README, upload, installation) sans
polluer l'index officiel. Il autorise la suppression et la republication de
versions, ce qui est pratique pendant les essais.

Il ne faut pas publier directement une première version non vérifiée sur PyPI
car les versions y sont **permanentes** : une version publiée ne peut pas être
remplacée par une version de même numéro. Une erreur de métadonnées, un fichier
manquant ou un nom mal choisi resterait donc visible et imposerait de publier
une nouvelle version. TestPyPI permet de valider le package avant de prendre ce
risque.

### Partie 6 — Client indépendant

Le fichier [`client.py`](client.py) n'importe que le package installé. Il :

1. crée un petit réseau de deux routes dans un fichier JSON temporaire ;
2. charge ce réseau avec `Simulateur(...)` ;
3. ajoute trois véhicules sur la route `R1` ;
4. lance une simulation de 5 tours de 30 secondes ;
5. affiche la distance totale, le temps moyen, le nombre de véhicules et les
   vitesses moyennes par route.

Il utilise donc plusieurs fonctionnalités du simulateur (chargement de réseau,
véhicules, simulation, statistiques, exports) sans accéder au dossier source.

## 5. Construction des distributions

Commandes exécutées :

```bash
python -m pip install --upgrade build
python -m build
```

Résultat :

```text
Successfully built al_traffic_simulator-1.0.0.tar.gz and
al_traffic_simulator-1.0.0-py3-none-any.whl
```

Contenu du dossier `dist/` (copie dans [`dist/`](dist/)) :

```text
al_traffic_simulator-1.0.0-py3-none-any.whl   30 Ko
al_traffic_simulator-1.0.0.tar.gz              39 Ko
```

Vérification avec Twine :

```bash
python -m pip install --upgrade twine
python -m twine check dist/*
```

Résultat complet dans [`twine_check.txt`](twine_check.txt) :

```text
$ python -m twine check dist/*
Checking dist/al_traffic_simulator-1.0.0-py3-none-any.whl: PASSED
Checking dist/al_traffic_simulator-1.0.0.tar.gz: PASSED
```

> **Remarque — classifieur PyPI.** Le premier essai d'upload a été refusé
> (HTTP 400) car le classifieur `Topic :: Scientific/Engineering :: Simulation`
> n'existe pas dans la liste officielle. Il a été remplacé par
> `Topic :: Scientific/Engineering`, puis les distributions ont été
> reconstruites et vérifiées à nouveau avec Twine.

## 6. Installation dans un environnement vierge

```bash
python -m venv test_env
source test_env/bin/activate          # Windows : test_env\Scripts\activate
python -m pip install dist/al_traffic_simulator-1.0.0-py3-none-any.whl
python -m pip show AL-traffic-simulator
```

Extrait de `pip show` (sortie complète dans
[`installation.txt`](installation.txt)) :

```text
Name: AL-traffic-simulator
Version: 1.0.0
Summary: Package Python de simulation de trafic routier
Author: Achraf LAMARI
License-Expression: MIT
Requires: matplotlib, numpy
```

## 7. Publication sur TestPyPI

Le jeton TestPyPI a été créé sur
<https://test.pypi.org/manage/account/token/> et configuré localement dans
`~/.pypirc`, **hors du dépôt**. Il n'apparaît ni dans le code, ni dans
`pyproject.toml`, ni dans les fichiers remis.

```bash
python -m twine upload --repository testpypi dist/*
```

L'upload a été accepté. La vérification de l'API TestPyPI
(`GET https://test.pypi.org/pypi/AL-traffic-simulator/json`) renvoie
**HTTP 200** et les deux fichiers :

| Fichier | Taille | Upload |
|---|---|---|
| `al_traffic_simulator-1.0.0-py3-none-any.whl` | 30 152 octets | 2026-11-27 08:23:16 UTC |
| `al_traffic_simulator-1.0.0.tar.gz` | 39 893 octets | 2026-11-27 08:23:18 UTC |

Preuve complète : [`testpypi_upload.txt`](testpypi_upload.txt).

Page du package publié :

**<https://test.pypi.org/project/AL-traffic-simulator/>**

Installation depuis TestPyPI (les dépendances sont prises sur l'index officiel
car elles ne sont pas toutes présentes sur TestPyPI) :

```bash
python -m pip install \
  --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ \
  AL-traffic-simulator==1.0.0
```

## 8. Preuve d'exécution du client après installation depuis TestPyPI

Un environnement virtuel neuf (`/tmp/al_traffic_testpypi_env`) a été créé, puis
le package a été installé **depuis TestPyPI**. Le fichier `client.py` a ensuite
été copié dans un répertoire extérieur au projet et exécuté avec cet
interpréteur :

```bash
cd /tmp/al_traffic_client_testpypi
python client.py
```

Extrait (sortie complète dans
[`execution_client_testpypi.txt`](execution_client_testpypi.txt)) :

```text
=== Import depuis TestPyPI ===
module : /tmp/al_traffic_testpypi_env/lib/python3.15/site-packages/al_traffic_simulator/__init__.py
version: 1.0.0

Véhicules présents avant simulation : 7

=== Simulation : 5 tours × 30.0s ===

=== RESUME ===
  Distance totale  : 10.75 km
  Temps moyen      : 2.5 min
  Nb véhicules     : 7

Vitesses moyennes par route : {'R1': 43.1, 'R2': 31.0}

[OK] Le package installé fonctionne hors du dossier source.
```

La sortie `pip show` correspondante est dans
[`testpypi_installation.txt`](testpypi_installation.txt). L'installation de la
wheel locale, réalisée plus tôt dans `test_env`, reste documentée dans
[`installation.txt`](installation.txt) et
[`execution_client.txt`](execution_client.txt).

## 9. Checklist des livrables

| Livrable demandé | Fichier / emplacement |
|---|---|
| `pyproject.toml` complété | [`pyproject.toml`](pyproject.toml) |
| `README.md` | [`README.md`](README.md) |
| Réponses aux questions | Ce document, section 4 |
| Dossier `dist/` (sdist + wheel) | [`dist/`](dist/) |
| Résultat de `twine check` | [`twine_check.txt`](twine_check.txt) |
| Lien TestPyPI | <https://test.pypi.org/project/AL-traffic-simulator/> |
| Preuve d'upload TestPyPI | [`testpypi_upload.txt`](testpypi_upload.txt) |
| Installation depuis TestPyPI | [`testpypi_installation.txt`](testpypi_installation.txt) |
| `client.py` | [`client.py`](client.py) |
| Preuve d'exécution après installation TestPyPI | [`execution_client_testpypi.txt`](execution_client_testpypi.txt) |
| Preuve d'exécution avec la wheel locale | [`execution_client.txt`](execution_client.txt) |
