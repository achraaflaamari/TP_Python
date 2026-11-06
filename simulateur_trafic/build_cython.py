#!/usr/bin/env python3
"""Compilation Cython du noyau de calcul (TP3, partie 3.b).

Usage :
    python build_cython.py             # compile core/perf_cython.so (inplace)
    python build_cython.py --clean     # supprime les artefacts générés

Après compilation, ``core/perf.py`` utilisera automatiquement la version C
(fallback automatique si absente : Numba puis Python pur).
"""

import shutil
import sys
from pathlib import Path

DOSSIER = Path(__file__).parent
MODULE = "perf_cython"


def nettoyer() -> None:
    """Supprime les artefacts de compilation Cython."""
    supprimes = 0
    for chemin in DOSSIER.rglob("*"):
        nom = chemin.name
        if chemin.is_dir() and nom == "build":
            shutil.rmtree(chemin, ignore_errors=True)
            supprimes += 1
        elif chemin.is_file() and (nom.endswith(".so") or nom == f"{MODULE}.c"):
            chemin.unlink()
            supprimes += 1
    print(f"[build_cython] {supprimes} artefact(s) supprimé(s).")


def compiler() -> int:
    """Compile core/perf_cython.pyx en module C inplace."""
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

    ext = Extension(
        "core.perf_cython",
        sources=["core/perf_cython.pyx"],
        include_dirs=[numpy.get_include()],
        define_macros=[("NPY_NO_DEPRECATED_API", "NPY_1_7_API_VERSION")],
    )

    print("[build_cython] Compilation de core/perf_cython.pyx ...")
    setup(
        name="perf_cython-noyau",
        packages=[],  # disjonction de l'auto-découverte (projet multi-packages)
        ext_modules=cythonize([ext], language_level=3),
        script_args=["build_ext", "--inplace"],
    )
    print("[build_cython] Terminé. core/perf.py utilisera le backend 'cython'.")
    return 0


if __name__ == "__main__":
    sys.exit(compiler())
