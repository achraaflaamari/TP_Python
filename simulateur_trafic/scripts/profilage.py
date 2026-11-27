#!/usr/bin/env python3
"""Profilage et benchmark du simulateur de trafic (TP3, partie 3.a).

Produit :
1. **cProfile** : rapport des fonctions les plus coûteuses pendant une
   simulation représentative, sauvegardé dans ``resultats/profiling_cprofile.txt`` ;
2. **Benchmark du noyau** (``core/perf.py``) : comparaison Python pur vs
   Numba vs Cython (si compilé), sauvegardée dans ``resultats/benchmark_noyau.txt``.

Usage :
    python profilage.py                 # cProfile + benchmark
    python profilage.py --compile       # compile d'abord le noyau Cython
    python profilage.py --no-bench      # cProfile uniquement
"""

from __future__ import annotations

import cProfile
import io
import json
import pstats
import random
import subprocess
import sys
import time
from pathlib import Path

DOSSIER = Path(__file__).resolve().parents[1]
SRC = DOSSIER / "src"
DOSSIER_RESULTATS = DOSSIER / "resultats"
FICHIER_CPROFILE = DOSSIER_RESULTATS / "profiling_cprofile.txt"
FICHIER_BENCH = DOSSIER_RESULTATS / "benchmark_noyau.txt"


# ---------------------------------------------------------------------------
# 1. Configuration de simulation représentative ("grosse charge")
# ---------------------------------------------------------------------------


def generer_config_massive(
    nb_routes: int = 8, nb_vehicules: int = 400, chemin: Path = None
) -> str:
    """Génère un fichier de config JSON chargeant un réseau dense pour le profilage."""
    if chemin is None:
        chemin = DOSSIER / "_config_profilage.json"
    random.seed(2026)  # reproductibilité
    routes = [
        {
            "nom": f"Route_{i}",
            "longueur": random.choice([1000.0, 5000.0, 15000.0, 50000.0, 200000.0]),
            "limite_vitesse": random.choice([50.0, 70.0, 90.0, 110.0]),
            "capacite": max(60, nb_vehicules // nb_routes),
        }
        for i in range(nb_routes)
    ]
    intersections = [
        {"id": f"I{i}", "routes_connectees": [routes[i]["nom"], routes[(i + 1) % nb_routes]["nom"]]}
        for i in range(nb_routes - 1)
    ]
    config = {
        "routes": routes,
        "intersections": intersections,
        "vehicules_initiaux": nb_vehicules,
        "parametres_simulation": {"vitesse_min": 15.0, "seuil_congestion": 0.7},
    }
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    return str(chemin)


# ---------------------------------------------------------------------------
# 2. Profilage avec cProfile
# ---------------------------------------------------------------------------


def profilage_cprofile() -> None:
    """Exécute une simulation complète sous cProfile et sauvegarde le rapport."""
    # import tardif : le CWD doit être le dossier du package pour les imports intra
    sys.path.insert(0, str(SRC))
    os_cwd = str(DOSSIER)
    import os

    import contextlib

    print("[profilage] Génération de la configuration de test ...")
    chemin_config = generer_config_massive()

    print("[profilage] Profilage d'une simulation (300 tours, 400 véhicules) ...")
    profil = cProfile.Profile()

    with contextlib.redirect_stdout(io.StringIO()), _dans_dossier(os_cwd):
        profil.enable()
        try:
            from al_traffic_simulator.core.simulateur import Simulateur

            simulateur = Simulateur(fichier_config=chemin_config)
            simulateur.lancer_simulation(n_tours=300, delta_t=10.0)
        finally:
            profil.disable()

    rapport = io.StringIO()
    statistiques = pstats.Stats(profil, stream=rapport)
    statistiques.sort_stats(pstats.SortKey.CUMULATIVE)
    statistiques.print_stats(25)
    statistiques.sort_stats("tottime")
    statistiques.print_stats(25)
    texte = rapport.getvalue()

    # tri croissant du temps : identification des fonctions cibles d'optimisation
    en_tete = (
        "=" * 78 + "\nProfilage cProfile — Simulation 300 tours / 400 véhicules / delta_t=10s\n"
        "Fonctions les plus coûteuses (tri par temps cumulé puis par temps brut)\n" + "=" * 78 + "\n\n"
    )
    FICHIER_CPROFILE.write_text(en_tete + texte, encoding="utf-8")
    print(
        f"[profilage] Rapport cProfile sauvegardé : {FICHIER_CPROFILE.relative_to(DOSSIER)} "
        f"({len(texte.splitlines())} lignes)"
    )


class _dans_dossier:
    """Context manager temporaire de changement de répertoire."""

    def __init__(self, dossier: str) -> None:
        self._dossier = dossier
        self._precedent = None

    def __enter__(self):
        import os

        self._precedent = os.getcwd()
        os.chdir(self._dossier)
        return self

    def __exit__(self, *args) -> None:
        import os

        os.chdir(self._precedent)


# ---------------------------------------------------------------------------
# 3. Benchmark du noyau optimisé (Python pur vs Numba vs Cython)
# ---------------------------------------------------------------------------


def benchmark_noyau(taille: int = 200_000) -> None:
    """Compare les implémentations du noyau sur un grand pas de simulation."""
    sys.path.insert(0, str(SRC))
    with _dans_dossier(str(DOSSIER)):
        import numpy as np

        from al_traffic_simulator.core.perf import (
            calculer_deplacements,
            calculer_deplacements_python,
            HAVE_CYTHON,
            HAVE_NUMBA,
            IMPL_ACTIVE,
        )

        rng = np.random.default_rng(2026)
        vitesses = rng.uniform(10.0, 110.0, size=taille)
        positions = rng.uniform(0.0, 500.0, size=taille)
        longueurs = np.full(taille, 1000.0)
        delta_t, facteur = 10.0, 0.5

        lignes = [
            "=" * 78,
            f"Benchmark du noyau de déplacements (N = {taille} véhicules, 1 pas de temps)",
            f"Backends disponibles : cython={HAVE_CYTHON}, numba={HAVE_NUMBA}, "
            f"actif = {IMPL_ACTIVE}",
            "=" * 78,
            "",
        ]

        impl_à_tester = [
            ("python", calculer_deplacements_python),
        ]
        if HAVE_NUMBA:
            from al_traffic_simulator.core.perf import calculer_deplacements_numba as f_numba

            # 'warmup' : la première compilation JIT n'est pas mesurée
            f_numba(vitesses, positions, longueurs, delta_t, facteur)
            impl_à_tester.append(("numba", f_numba))
        if HAVE_CYTHON:
            from al_traffic_simulator.core.perf_cython import calculer_deplacements_cython as f_cython

            impl_à_tester.append(("cython", f_cython))

        ref_pos, ref_dep = calculer_deplacements_python(vitesses, positions, longueurs, delta_t, facteur)
        temps_par_backend = {}
        for nom, fonction in impl_à_tester:
            debut = time.perf_counter()
            pos, dep = fonction(vitesses, positions, longueurs, delta_t, facteur)
            duree = time.perf_counter() - debut
            # équivalence numérique exacte des résultats ?
            identique = np.array_equal(np.asarray(pos), np.asarray(ref_pos)) and np.array_equal(
                np.asarray(dep), np.asarray(ref_dep)
            )
            temps_par_backend[nom] = duree
            lignes.append(f"{nom:>8} : {duree * 1e3:10.3f} ms | résultats identiques à python : {identique}")

        baseline = temps_par_backend["python"]
        lignes.append("")
        for nom, duree in temps_par_backend.items():
            lignes.append(f"accélération python/{nom}: ×{baseline / duree:.1f}")

        # benchmark end-to-end de la simulation optimisée vs boucle classique ----
        chemin_config = generer_config_massive(nb_vehicules=800)
        from al_traffic_simulator.core.simulateur import Simulateur

        for _label in ("boucle classique (seuil<64)",):
            # petite simulation sans backend pour référence
            pass
        debut = time.perf_counter()
        with contextlib_redirect_stdout():
            sim = Simulateur(fichier_config=chemin_config)
            sim.lancer_simulation(n_tours=200, delta_t=10.0)
        lignes.append("")
        lignes.append(f"simulation 800 véhicules × 200 tours (backend actif) : "
                      f"{(time.perf_counter() - debut) * 1e3:.1f} ms "
                      f"(chemin vectorisé actif: {IMPL_ACTIVE})")

        FICHIER_BENCH.write_text("\n".join(lignes) + "\n", encoding="utf-8")
        print("\n".join(lignes))
        print(f"\n[profilage] Benchmark sauvegardé : {FICHIER_BENCH.relative_to(DOSSIER)}")


class contextlib_redirect_stdout:
    """Redirige stdout vers un buffer sans dépendre d'un import global."""

    def __init__(self) -> None:
        self._buffer = io.StringIO()

    def __enter__(self):
        import contextlib

        return contextlib.redirect_stdout(self._buffer)

    def __exit__(self, *args) -> None:
        pass


# ---------------------------------------------------------------------------
# point d'entrée
# ---------------------------------------------------------------------------


def principale() -> int:
    DOSSIER_RESULTATS.mkdir(exist_ok=True)
    if "--compile" in sys.argv:
        lancer_build = subprocess.run(
            [sys.executable, str(DOSSIER / "scripts" / "build_cython.py")],
            cwd=str(DOSSIER),
        )
        if lancer_build.returncode != 0:
            print("[profilage] Compilation Cython impossible : fallback Numba/Python.")
        try:
            (SRC / "al_traffic_simulator" / "core").glob("perf_cython*.so")
        except OSError:
            pass
    profilage_cprofile()
    if "--no-bench" not in sys.argv:
        benchmark_noyau()
    return 0


if __name__ == "__main__":
    raise SystemExit(principale())
