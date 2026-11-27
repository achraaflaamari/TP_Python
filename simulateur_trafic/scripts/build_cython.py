#!/usr/bin/env python3
"""Compilation Cython du noyau de calcul (TP3, partie 3.b).

Usage (depuis la racine du projet) :
    python scripts/build_cython.py             # compile le noyau Cython (inplace)
    python scripts/build_cython.py --clean     # supprime les artefacts générés

Après compilation, ``al_traffic_simulator.core.perf`` utilisera automatiquement
la version C (fallback automatique si absente : Numba puis Python pur).
"""

import os
import shutil
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parents[1]
SRC = DOSSIER / "src"
PAQUET = SRC / "al_traffic_simulator"
MODULE = "perf_cython"
NOM_EXTENSION = "al_traffic_simulator.core.perf_cython"


def nettoyer() -> None:
    """Supprime les artefacts de compilation Cython."""
    supprimes = 0
    for chemin in PAQUET.rglob("*"):
        nom = chemin.name
        if chemin.is_dir() and nom == "build":
            shutil.rmtree(chemin, ignore_errors=True)
            supprimes += 1
        elif chemin.is_file() and (nom.endswith(".so") or nom == f"{MODULE}.c"):
            chemin.unlink()
            supprimes += 1
    for dossier_build in (DOSSIER / "build",):
        if dossier_build.is_dir():
            shutil.rmtree(dossier_build, ignore_errors=True)
            supprimes += 1
    print(f"[build_cython] {supprimes} artefact(s) supprimé(s).")


def compiler() -> int:
    """Compile le noyau Cython dans le package ``src/al_traffic_simulator``."""
    # --clean : uniquement le nettoyage, pas de compilation --------------------
    if "--clean" in sys.argv:
        nettoyer()
        return 0

    # --- dépendances ---------------------------------------------------------
    try:
        import Cython  # noqa: F401
    except ImportError:
        print("[build_cython] Cython n'est pas installé (pip install cython numpy).")
        print("[build_cython] Le package reste fonctionnel via Numba / Python pur.")
        return 1
    try:
        import numpy
    except ImportError:
        print("[build_cython] numpy manquant : requis pour compiler la version Cython.")
        return 1

    # --- compilation ---------------------------------------------------------
    from setuptools import Extension, setup
    from Cython.Build import cythonize

    source = PAQUET / "core" / f"{MODULE}.pyx"
    ext = Extension(
        NOM_EXTENSION,
        sources=[str(source)],
        include_dirs=[numpy.get_include()],
        define_macros=[("NPY_NO_DEPRECATED_API", "NPY_1_7_API_VERSION")],
    )

    print(f"[build_cython] Compilation de {source.relative_to(DOSSIER)} ...")
    # --inplace place le .so dans src/al_traffic_simulator/core/
    cwd_initial = os.getcwd()
    os.chdir(SRC)
    try:
        setup(
            name="perf_cython-noyau",
            packages=[],  # disjonction de l'auto-découverte (projet multi-packages)
            ext_modules=cythonize([ext], language_level=3),
            script_args=["build_ext", "--inplace"],
        )
    finally:
        os.chdir(cwd_initial)
    print("[build_cython] Terminé. al_traffic_simulator.core.perf utilisera 'cython'.")
    return 0


if __name__ == "__main__":
    sys.exit(compiler())
