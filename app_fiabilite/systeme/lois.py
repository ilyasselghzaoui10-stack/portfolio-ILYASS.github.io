"""Lois de fiabilité utilisées par le moteur de système (exponentielle, Weibull).

Source : cours (R, F, f, λ(t), loi exponentielle, MTBF = T/n) pour la partie
exponentielle ; les formules de Weibull et les intervalles de confiance sont des
méthodes complémentaires, avec leurs hypothèses indiquées.

Convention : le temps est exprimé en HEURES partout dans l'application.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import special, stats



# ----------------------------------------------------------------------------
# Utilitaires
# ----------------------------------------------------------------------------
def trapezoid(y, x) -> float:
    """Intégrale trapézoïdale (écrite ici pour ne pas dépendre de la version de NumPy)."""
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    if y.size < 2:
        return 0.0
    return float(np.sum((y[1:] + y[:-1]) * np.diff(x) / 2.0))


def _as_time(t) -> np.ndarray:
    t = np.asarray(t, dtype=float)
    if np.any(t < 0):
        raise ValueError("Le temps t doit être positif ou nul.")
    return t


# ----------------------------------------------------------------------------
# Loi exponentielle (taux de défaillance constant)  — COURS
# ----------------------------------------------------------------------------
def _check_lambda(lam: float) -> float:
    if lam is None or not np.isfinite(lam) or lam <= 0:
        raise ValueError("Le taux de défaillance λ doit être strictement positif.")
    return float(lam)


def exp_reliability(t, lam):
    """R(t) = exp(-λ t)."""
    return np.exp(-_check_lambda(lam) * _as_time(t))


def exp_failure_prob(t, lam):
    """F(t) = 1 - exp(-λ t)."""
    return -np.expm1(-_check_lambda(lam) * _as_time(t))


def exp_pdf(t, lam):
    """f(t) = λ exp(-λ t)."""
    lam = _check_lambda(lam)
    return lam * np.exp(-lam * _as_time(t))


def exp_hazard(t, lam):
    """λ(t) = λ (constant)."""
    lam = _check_lambda(lam)
    return np.full_like(_as_time(t), lam, dtype=float)


def exp_mean(lam: float) -> float:
    """MTBF (ou MTTF) = 1/λ lorsque λ est constant."""
    return 1.0 / _check_lambda(lam)


# ----------------------------------------------------------------------------
# Loi de Weibull à 2 paramètres (β forme, η échelle) — COMPLÉMENTAIRE
# ----------------------------------------------------------------------------
def _check_weibull(beta: float, eta: float) -> tuple[float, float]:
    if not (np.isfinite(beta) and beta > 0):
        raise ValueError("Le paramètre de forme β doit être strictement positif.")
    if not (np.isfinite(eta) and eta > 0):
        raise ValueError("Le paramètre d'échelle η doit être strictement positif.")
    return float(beta), float(eta)


def weibull_reliability(t, beta, eta):
    """R(t) = exp[-(t/η)^β]."""
    beta, eta = _check_weibull(beta, eta)
    return np.exp(-((_as_time(t) / eta) ** beta))


def weibull_failure_prob(t, beta, eta):
    """F(t) = 1 - exp[-(t/η)^β]."""
    beta, eta = _check_weibull(beta, eta)
    return -np.expm1(-((_as_time(t) / eta) ** beta))


def weibull_pdf(t, beta, eta):
    """f(t) = (β/η) (t/η)^(β-1) exp[-(t/η)^β]."""
    beta, eta = _check_weibull(beta, eta)
    t = _as_time(t)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = (beta / eta) * (t / eta) ** (beta - 1.0) * np.exp(-((t / eta) ** beta))
    return np.where(t == 0, (np.inf if beta < 1 else (1.0 / eta if beta == 1 else 0.0)), out)


def weibull_hazard(t, beta, eta):
    """λ(t) = (β/η) (t/η)^(β-1)  (décroissant si β<1, constant si β=1, croissant si β>1)."""
    beta, eta = _check_weibull(beta, eta)
    t = _as_time(t)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = (beta / eta) * (t / eta) ** (beta - 1.0)
    return np.where(t == 0, (np.inf if beta < 1 else (1.0 / eta if beta == 1 else 0.0)), out)


def weibull_mean(beta: float, eta: float) -> float:
    """MTBF/MTTF = η Γ(1 + 1/β)."""
    beta, eta = _check_weibull(beta, eta)
    return eta * float(special.gamma(1.0 + 1.0 / beta))


def weibull_quantile_life(p: float, beta: float, eta: float) -> float:
    """Durée Bp : instant où F(t) = p, soit t = η (-ln(1-p))^(1/β). B10 : p = 0,10."""
    beta, eta = _check_weibull(beta, eta)
    if not 0 < p < 1:
        raise ValueError("p doit être compris entre 0 et 1 (exclus).")
    return eta * (-math.log1p(-p)) ** (1.0 / beta)


