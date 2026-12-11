"""Redondance active (avec cause commune / partage de charge) et passive (Standby).

REDONDANCE ACTIVE : tous les composants fonctionnent en même temps.
  - indépendants           → formules série/parallèle/k-parmi-n (series_parallel.py)
  - cause commune (β-factor) : une partie β du taux de défaillance est une « cause commune »
    qui détruit tous les composants à la fois.
  - partage de charge      : quand un composant tombe, la charge se répartit sur les
    survivants et leur taux de défaillance augmente (modèle à loi de puissance).

REDONDANCE PASSIVE (STANDBY) : un composant principal travaille, les secours attendent.
  La formule du parallèle n'est PAS valable car les secours ne vieillissent pas comme les actifs
  et la bascule peut échouer. On modélise donc le système par une CHAÎNE DE MARKOV
  (composants à taux de défaillance constant) avec :
    - taux de défaillance en service (λa) et en attente (λd ; 0 = secours « froid »),
    - couverture de commutation c = probabilité que la bascule réussisse à la sollicitation,
    - temps de commutation Ts (le système est indisponible pendant la bascule),
    - temps de redémarrage manuel Tm si la bascule automatique échoue,
    - réparation éventuelle (taux μ = 1/MTTR par composant, équipes indépendantes).
  Seul le modèle exponentiel est supporté pour le standby (sinon le processus n'est pas markovien).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.linalg import expm

from systeme.series_parallel import k_of_n, k_of_n_identical


class ModelError(ValueError):
    """Le modèle demandé n'est pas applicable avec ces paramètres."""


# ----------------------------------------------------------------------------
# Redondance active : cause commune et partage de charge
# ----------------------------------------------------------------------------
def active_ccf_reliability(lams, k: int, t, beta_ccf: float):
    """k parmi n actifs avec cause commune (modèle β-factor, composants exponentiels).

        taux indépendant de i : (1-β) λ_i        taux de cause commune : λ_c = β · moyenne(λ_i)
        R_sys(t) = exp(-λ_c t) · R_k-parmi-n[ exp(-(1-β) λ_i t) ]

    Hypothèse : la cause commune détruit tous les composants simultanément.
    """
    lams = np.asarray(lams, dtype=float)
    if np.any(lams <= 0):
        raise ModelError("Tous les λ doivent être > 0.")
    if not 0 <= beta_ccf < 1:
        raise ModelError("β de cause commune doit être dans [0 ; 1[.")
    t = np.asarray(t, dtype=float)
    ri = [np.exp(-(1 - beta_ccf) * lam * t) for lam in lams]
    return np.exp(-beta_ccf * lams.mean() * t) * k_of_n(ri, k)


def load_sharing_reliability(n: int, k: int, lam_nominal: float, gamma: float, t):
    """k parmi n identiques avec partage de charge (processus de mort pure).

    Quand j composants fonctionnent, chacun a le taux  λ(j) = λ_nom · (n/j)^γ
    (λ_nom = taux avec les n composants en marche ; γ = 0 : pas d'effet de charge ;
    γ ≥ 1 : charge très pénalisante). Le système tombe quand il reste moins de k composants.
    """
    if not 1 <= k <= n:
        raise ModelError("k doit vérifier 1 ≤ k ≤ n.")
    if lam_nominal <= 0 or gamma < 0:
        raise ModelError("λ > 0 et γ ≥ 0 requis.")
    states = list(range(n, k - 1, -1))            # j = n, n-1, …, k  ; puis état absorbant « panne »
    m = len(states) + 1
    Q = np.zeros((m, m))
    for idx, j in enumerate(states):
        rate = j * lam_nominal * (n / j) ** gamma
        Q[idx, idx + 1] = rate
        Q[idx, idx] = -rate
    p0 = np.zeros(m)
    p0[0] = 1.0
    return 1.0 - _transient_failure_prob(Q, p0, [m - 1], t)


# ----------------------------------------------------------------------------
# Outil commun : probabilité d'être dans des états absorbants à l'instant t
# ----------------------------------------------------------------------------
def _transient_failure_prob(Q: np.ndarray, p0: np.ndarray, absorbing: list[int], t):
    t = np.atleast_1d(np.asarray(t, dtype=float))
    if np.any(t < 0):
        raise ModelError("t doit être ≥ 0.")
    out = np.zeros(t.shape)
    uniform = len(t) > 2 and np.allclose(np.diff(t), np.diff(t)[0]) and np.isclose(t[0], 0.0) and np.diff(t)[0] > 0
    if uniform:
        step = expm(Q * np.diff(t)[0])
        p = p0.copy()
        for i in range(len(t)):
            out[i] = p[absorbing].sum()
            p = p @ step
    else:
        for i, ti in enumerate(t):
            out[i] = (p0 @ expm(Q * ti))[absorbing].sum() if ti > 0 else p0[absorbing].sum()
    return np.clip(out, 0.0, 1.0)


# ----------------------------------------------------------------------------
# Redondance passive : modèle de Markov
# ----------------------------------------------------------------------------
@dataclass
class StandbyUnit:
    lam_active: float                  # taux de défaillance en service (pannes/h)
    lam_dormant: float = 0.0           # taux en attente (0 = secours froid)
    mttr: float | None = None          # durée de réparation (h) ; None = non réparable
    name: str = ""


@dataclass
class StandbySpec:
    units: list[StandbyUnit]           # units[0] = composant principal, puis secours par priorité
    coverage: float = 1.0              # c : probabilité de commutation réussie
    switch_time_h: float = 0.0         # Ts : durée de la bascule (indisponibilité)
    restart_time_h: float = 1.0        # Tm : remise en route manuelle après échec de bascule
    notes: list[str] = field(default_factory=list)

    def validate(self):
        if len(self.units) < 2:
            raise ModelError("Un standby demande au moins 2 composants (principal + secours).")
        if len(self.units) > 6:
            raise ModelError("Modèle limité à 6 composants (taille de la chaîne de Markov).")
        for u in self.units:
            if not (u.lam_active > 0):
                raise ModelError("Chaque composant doit avoir un taux de défaillance en service > 0.")
            if u.lam_dormant < 0:
                raise ModelError("Le taux en attente doit être ≥ 0.")
        if not 0.0 <= self.coverage <= 1.0:
            raise ModelError("La couverture de commutation doit être comprise entre 0 et 1.")
        if self.switch_time_h < 0 or self.restart_time_h < 0:
            raise ModelError("Les temps de commutation/redémarrage doivent être ≥ 0.")


def _first(st, ch):
    return st.index(ch)


def _build_chain(spec: StandbySpec, repairable: bool):
    """Construit les états atteignables et la matrice génératrice Q de la chaîne.

    État = (statuts, phase) ; statut d'un composant : 'A' actif, 'S' secours en attente, 'F' en panne.
    phase : 'U' système en marche, 'W' commutation en cours, 'D' système en panne.
    """
    spec.validate()
    n = len(spec.units)
    la = [u.lam_active for u in spec.units]
    ld = [u.lam_dormant for u in spec.units]
    mu = [(1.0 / u.mttr if (u.mttr and u.mttr > 0) else 0.0) for u in spec.units]
    c = spec.coverage
    Ts, Tm = spec.switch_time_h, spec.restart_time_h

    def norm(st, ph):
        if ph == "W" and "S" not in st:
            ph = "D"
        return (st, ph)

    def set_(st, i, ch):
        return st[:i] + (ch,) + st[i + 1:]

    def transitions(state):
        st, ph = state
        out = []
        for j in range(n):                                   # défaillances en attente
            if st[j] == "S" and ld[j] > 0:
                out.append((norm(set_(st, j, "F"), ph), ld[j]))
        if repairable:                                       # réparations
            for k in range(n):
                if st[k] == "F" and mu[k] > 0:
                    if ph == "D" and "S" not in st:          # plus aucun secours : on remet en marche
                        out.append(((set_(st, k, "A"), "U"), mu[k]))
                    else:
                        out.append((norm(set_(st, k, "S"), ph), mu[k]))
        if ph == "U":
            a = _first(st, "A")
            ns = set_(st, a, "F")
            if "S" in ns:
                if Ts > 0:
                    out.append(((ns, "W"), la[a] * c))
                else:
                    tgt = _first(ns, "S")
                    out.append(((set_(ns, tgt, "A"), "U"), la[a] * c))
                if c < 1.0:
                    out.append(((ns, "D"), la[a] * (1 - c)))
            else:
                out.append(((ns, "D"), la[a]))
        elif ph == "W":
            tgt = _first(st, "S")
            out.append(((set_(st, tgt, "A"), "U"), 1.0 / Ts))
        elif ph == "D" and "S" in st:                        # redémarrage manuel
            tgt = _first(st, "S")
            out.append(((set_(st, tgt, "A"), "U"), 1.0 / max(Tm, 1e-9)))
        return out

    init = (("A",) + ("S",) * (n - 1), "U")
    index = {init: 0}
    order = [init]
    edges = []
    i = 0
    while i < len(order):
        s = order[i]
        for ns, rate in transitions(s):
            if rate <= 0:
                continue
            if ns not in index:
                index[ns] = len(order)
                order.append(ns)
            edges.append((index[s], index[ns], rate))
        i += 1
    m = len(order)
    Q = np.zeros((m, m))
    for a, b, r in edges:
        Q[a, b] += r
    return order, Q


def _finalize(Q):
    Q = Q.copy()
    np.fill_diagonal(Q, 0.0)
    np.fill_diagonal(Q, -Q.sum(axis=1))
    return Q


def standby_reliability(spec: StandbySpec, t, repairable: bool | None = None):
    """R(t) : probabilité qu'il n'y ait AUCUNE panne du système avant t.

    Les états « système en panne » sont absorbants. Une commutation en cours (durée Ts)
    est tolérée et ne compte pas comme défaillance (elle pèse sur la disponibilité).
    Si `repairable` est vrai, les composants en secours/en panne peuvent être réparés
    avant la panne du système (ce qui améliore R).
    """
    rep = any(u.mttr for u in spec.units) if repairable is None else repairable
    order, Q = _build_chain(spec, rep)
    down = [i for i, (_, ph) in enumerate(order) if ph == "D"]
    for i in down:
        Q[i, :] = 0.0
    Q = _finalize(Q)
    p0 = np.zeros(len(order))
    p0[0] = 1.0
    return 1.0 - _transient_failure_prob(Q, p0, down, t)


def standby_mttf(spec: StandbySpec, repairable: bool | None = None) -> float:
    """Temps moyen jusqu'à la première panne du SYSTÈME : MTTF = -p0 · Q_TT^{-1} · 1."""
    rep = any(u.mttr for u in spec.units) if repairable is None else repairable
    order, Q = _build_chain(spec, rep)
    trans = [i for i, (_, ph) in enumerate(order) if ph != "D"]
    for i, (_, ph) in enumerate(order):
        if ph == "D":
            Q[i, :] = 0.0
    Q = _finalize(Q)
    QT = Q[np.ix_(trans, trans)]
    try:
        x = np.linalg.solve(QT, -np.ones(len(trans)))
    except np.linalg.LinAlgError as e:
        raise ModelError("Chaîne dégénérée : MTTF non calculable.") from e
    return float(x[trans.index(0)])


def standby_availability(spec: StandbySpec) -> float:
    """Disponibilité en régime permanent (tous les composants doivent être réparables).

    Résout πQ = 0, Σπ = 1 ; A = Σ π(états « système en marche »).
    Les phases « commutation en cours » et « panne » comptent comme indisponibles.
    """
    if not all(u.mttr and u.mttr > 0 for u in spec.units):
        raise ModelError("La disponibilité d'un standby exige un MTTR > 0 pour chaque composant.")
    order, Q = _build_chain(spec, True)
    Q = _finalize(Q)
    m = len(order)
    A = Q.T.copy()
    A[-1, :] = 1.0
    b = np.zeros(m)
    b[-1] = 1.0
    try:
        pi = np.linalg.solve(A, b)
    except np.linalg.LinAlgError as e:
        raise ModelError("Chaîne non ergodique : disponibilité non calculable.") from e
    if np.any(pi < -1e-8):
        raise ModelError("Solution stationnaire invalide (probabilités négatives).")
    up = [i for i, (_, ph) in enumerate(order) if ph == "U"]
    return float(np.clip(pi[up].sum(), 0.0, 1.0))
