# cython: language_level=3, boundscheck=False, wraparound=False, cdivision=True
"""Noyau de calcul compilé en C via Cython (TP3, partie 3.b).

Fonction hôte de :mod:`core.perf`, même contrat que
:func:`core.perf.calculer_deplacements_python` (résultats identiques).

Compilation :
    python build_cython.py

Ce fichier NE doit PAS être dans les dépendances d'exécution : si ce module
n'est pas compilé, ``core/perf.py`` bascule sur Numba ou Python pur.
"""

import numpy
cimport numpy as cnp

cnp.import_array()


def calculer_deplacements_cython(cnp.ndarray[cnp.float64_t, ndim=1] vitesses_kmh,
                                 cnp.ndarray[cnp.float64_t, ndim=1] positions,
                                 cnp.ndarray[cnp.float64_t, ndim=1] longueurs,
                                 double delta_t,
                                 double facteur):
    """Calcule les nouvelles positions plafonnées (pure boucle C).

    Args:
        vitesses_kmh: Vitesses des véhicules (km/h).
        positions: Positions courantes (m).
        longueurs: Longueurs de route associées (m).
        delta_t: Pas de temps (s).
        facteur: Facteur de congestion (1.0 nominal).

    Returns:
        numpy.ndarray (float64): Nouvelles positions (m).
    """
    cdef Py_ssize_t n = vitesses_kmh.shape[0]
    cdef cnp.ndarray[cnp.float64_t, ndim=1] positions_new = numpy.empty(n, dtype=numpy.float64)
    cdef cnp.ndarray[cnp.float64_t, ndim=1] deplacements = numpy.empty(n, dtype=numpy.float64)
    cdef Py_ssize_t i
    cdef double deplacement, nouvelle
    for i in range(n):
        deplacement = ((vitesses_kmh[i] * facteur) / 3.6) * delta_t
        nouvelle = positions[i] + deplacement
        if nouvelle > longueurs[i]:
            nouvelle = longueurs[i]
        positions_new[i] = nouvelle
        deplacements[i] = deplacement
    return positions_new, deplacements
