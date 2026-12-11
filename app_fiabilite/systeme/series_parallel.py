"""Combinaisons série / parallèle / k parmi n pour des composants INDÉPENDANTS.

Les mêmes fonctions servent pour la fiabilité R_i(t) et pour la disponibilité A_i
(dans les deux cas, ce sont des probabilités d'être en état de marche).

Hypothèses : composants indépendants (aucune cause commune, aucun partage de charge),
chaque composant est soit en marche soit en panne, tous actifs simultanément.
"""

from __future__ import annotations

import numpy as np
from scipy import stats


def _stack(probs) -> np.ndarray:
    arr = [np.atleast_1d(np.asarray(p, dtype=float)) for p in probs]
    if not arr:
        raise ValueError("Il faut au moins un composant.")
    shape = np.broadcast_shapes(*[a.shape for a in arr])
    out = np.stack([np.broadcast_to(a, shape) for a in arr])
    if np.any(out < -1e-12) or np.any(out > 1 + 1e-12):
        raise ValueError("Les probabilités doivent être comprises entre 0 et 1.")
    return np.clip(out, 0.0, 1.0)


def series(probs):
    """Rs = R1 × R2 × … × Rn : un seul composant défaillant suffit à arrêter le système."""
    return np.prod(_stack(probs), axis=0)


def parallel(probs):
    """Rp = 1 − Π(1 − Ri) : le système marche si AU MOINS UN composant marche."""
    return 1.0 - np.prod(1.0 - _stack(probs), axis=0)


def k_of_n(probs, k: int):
    """Probabilité qu'au moins k composants sur n fonctionnent (composants différents autorisés).

    Programmation dynamique (loi de Poisson-binomiale) :
        P_j ← P_j (1 − p_i) + P_{j−1} p_i   pour chaque composant i.
    k = 1 donne le parallèle, k = n donne la série.
    """
    p = _stack(probs)
    n = p.shape[0]
    if not 1 <= k <= n:
        raise ValueError(f"k doit vérifier 1 ≤ k ≤ n (k={k}, n={n}).")
    dist = np.zeros((n + 1,) + p.shape[1:])
    dist[0] = 1.0
    for i in range(n):
        new = dist * (1.0 - p[i])
        new[1:] += dist[:-1] * p[i]
        dist = new
    return np.clip(dist[k:].sum(axis=0), 0.0, 1.0)


def k_of_n_identical(p, n: int, k: int):
    """k parmi n pour n composants identiques : Σ_{j≥k} C(n,j) p^j (1−p)^(n−j)."""
    if not 1 <= k <= n:
        raise ValueError(f"k doit vérifier 1 ≤ k ≤ n (k={k}, n={n}).")
    return stats.binom.sf(k - 1, n, np.asarray(p, dtype=float))


def failure_rate_series_exponential(lams) -> float:
    """Série de composants exponentiels : le système est exponentiel de taux Σ λ_i."""
    lams = np.asarray(lams, dtype=float)
    if np.any(lams <= 0):
        raise ValueError("Tous les λ doivent être strictement positifs.")
    return float(lams.sum())
