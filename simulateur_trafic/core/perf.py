"""Noyau de calcul numérique optimisé pour le simulateur de trafic (TP3, partie 3).

Contient le calcul des déplacements des véhicules appliqué à chaque pas
de simulation de la classe :class:`models.route.Route` :

    deplacement = ((vitesse_km_h) * facteur_congestion) / 3.6 * delta_t
    nouvelle_position = min(position + deplacement, longueur_route)

Trois implémentations équivalentes (mêmes résultats numériques) :
1. **Cython**  : ``core/perf_cython.pyx``, compilé en C (boucle native) ;
2. **Numba**   : ``@numba.njit`` sur la boucle numérique (compilation à la volée) ;
3. **Python pur**: implémentation de référence (toujours disponible).

Le dispatch automatique se fait via :func:`calculer_deplacements`.
Aucun backend n'est obligatoire : le package fonctionne sans numba ni cython
(fallback pure Python), garantissant la non-régression du code existant.
"""

from __future__ import annotations

from typing import List, Sequence, Tuple

import numpy as np

# ---------------------------------------------------------------------------
# Détection des backends optionnels
# ---------------------------------------------------------------------------


def _charger_cython():
    """Tente de charger la version compilée Cython du noyau. None si absente."""
    try:
        from core.perf_cython import calculer_deplacements_cython  # type: ignore

        return calculer_deplacements_cython
    except (ImportError, ModuleNotFoundError):
        return None


def _charger_numba():
    """Tente de charger numba. None si absente."""
    try:
        import numba  # type: ignore

        return numba
    except (ImportError, ModuleNotFoundError):
        return None


_CYTHON_KERNEL = _charger_cython()
_NUMBA_MOD = _charger_numba()

HAVE_CYTHON = _CYTHON_KERNEL is not None
HAVE_NUMBA = _NUMBA_MOD is not None

#: Nom du backend réellement utilisé en production (cython | numba | python).
IMPL_ACTIVE = "cython" if HAVE_CYTHON else "numba" if HAVE_NUMBA else "python"


# ---------------------------------------------------------------------------
# 1. Implémentation pure Python (référence, toujours disponible)
# ---------------------------------------------------------------------------


def calculer_deplacements_python(
    vitesses_kmh: Sequence[float],
    positions: Sequence[float],
    longueurs: Sequence[float],
    delta_t: float,
    facteur: float,
) -> Tuple[List[float], List[float]]:
    """Compute (nouvelles_positions, deplacements) — implémentation de référence.

    La formule reproduit fidèlement celle de ``Vehicule.avancer()`` :
    deplacement = ((vitesse * facteur) / 3.6) * delta_t.

    Returns:
        Tuple[List[float], List[float]]: (nouvelles positions, déplacements),
        positions plafonnées à la longueur de route.
    """
    positions_nouvelles: List[float] = []
    deplacements: List[float] = []
    for v, p, l in zip(vitesses_kmh, positions, longueurs):
        deplacement = ((v * facteur) / 3.6) * delta_t
        nouvelle = p + deplacement
        if nouvelle > l:
            nouvelle = l
        positions_nouvelles.append(nouvelle)
        deplacements.append(deplacement)
    return positions_nouvelles, deplacements


# ---------------------------------------------------------------------------
# 2. Implémentation Numba (jit sur la boucle numérique)
# ---------------------------------------------------------------------------

if _NUMBA_MOD is not None:  # pragma: no branch - dépend de l'environnement
    @_NUMBA_MOD.njit(cache=True)  # fastmath=False : résultats identiques au Python
    def calculer_deplacements_numba(
        vitesses_kmh, positions, longueurs, delta_t, facteur
    ):
        """Version JIT du noyau (mêmes résultats que calculer_deplacements_python)."""
        n = vitesses_kmh.shape[0]
        positions_nouvelles = np.empty(n, dtype=np.float64)
        deplacements = np.empty(n, dtype=np.float64)
        for i in range(n):
            deplacement = ((vitesses_kmh[i] * facteur) / 3.6) * delta_t
            nouvelle = positions[i] + deplacement
            if nouvelle > longueurs[i]:
                nouvelle = longueurs[i]
            positions_nouvelles[i] = nouvelle
            deplacements[i] = deplacement
        return positions_nouvelles, deplacements


# ---------------------------------------------------------------------------
# 3. Dispatch automatique + API stable
# ---------------------------------------------------------------------------


def _vers_numpy(sequence: Sequence[float]) -> np.ndarray:
    """Convertit une séquence de nombres en ndarray float64."""
    if isinstance(sequence, np.ndarray):
        return sequence.astype(np.float64, copy=False)
    return np.asarray(list(sequence), dtype=np.float64)


def calculer_deplacements(
    vitesses_kmh: Sequence[float],
    positions: Sequence[float],
    longueurs: Sequence[float],
    delta_t: float,
    facteur: float,
) -> Tuple[List[float], List[float], str]:
    """API stable du noyau optimisé : choisit le backend disponible.

    Ordre de priorité : Cython compilé > Numba jit > Python pur.

    Returns:
        Tuple[List[float], List[float], str]: (positions, deplacements, backend).
    """
    if not len(vitesses_kmh):
        return [], [], "python"

    if HAVE_CYTHON:
        pos, dep = _CYTHON_KERNEL(
            _vers_numpy(vitesses_kmh),
            _vers_numpy(positions),
            _vers_numpy(longueurs),
            float(delta_t),
            float(facteur),
        )
        return list(pos), list(dep), "cython"

    if HAVE_NUMBA:
        pos, dep = calculer_deplacements_numba(
            _vers_numpy(vitesses_kmh),
            _vers_numpy(positions),
            _vers_numpy(longueurs),
            float(delta_t),
            float(facteur),
        )
        return list(pos), list(dep), "numba"

    pos, dep = calculer_deplacements_python(vitesses_kmh, positions, longueurs, delta_t, facteur)
    return pos, dep, "python"


__all__ = [
    "calculer_deplacements",
    "calculer_deplacements_python",
    "calculer_deplacements_numba",
    "IMPL_ACTIVE",
    "HAVE_NUMBA",
    "HAVE_CYTHON",
]
