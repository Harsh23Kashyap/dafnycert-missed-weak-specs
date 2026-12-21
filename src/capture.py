"""Incidence-based estimators of the number of individuals never detected.

Here an individual is a weak specification and an occasion is a mutation operator: a method is
detected by an operator when that operator yields a verified mutant that diverges on an admissible
input. Formulas follow Chao (1987) for Chao2 and its variance, Chiu, Wang, Walther and Chao (2014)
for iChao2, and Burnham and Overton (1978) for the incidence jackknife.
"""
import math

import numpy as np

Z95 = 1.959963984540054


def frequency_counts(incidence):
    """incidence: 0/1 array, rows = detected or undetected individuals, columns = occasions.
    Returns (T, S_obs, Q) where Q[k] is the number of individuals detected by exactly k occasions."""
    m = np.asarray(incidence, dtype=np.int64)
    t = m.shape[1]
    k = m.sum(axis=1)
    k = k[k > 0]
    q = np.bincount(k, minlength=t + 1)
    return t, int(len(k)), q


def chao2_bc(t, s_obs, q):
    """Bias-corrected Chao2: point estimate of S, its variance, and the unseen count f0."""
    q1, q2 = float(q[1]), float(q[2])
    a = (t - 1) / t
    f0 = a * q1 * (q1 - 1) / (2 * (q2 + 1))
    var = (a * q1 * (q1 - 1) / (2 * (q2 + 1))
           + a * a * q1 * (2 * q1 - 1) ** 2 / (4 * (q2 + 1) ** 2)
           + a * a * q1 * q1 * q2 * (q1 - 1) ** 2 / (4 * (q2 + 1) ** 4))
    return s_obs + f0, var, f0


def ichao2(t, s_obs, q):
    s, _, f0 = chao2_bc(t, s_obs, q)
    q1, q2, q3, q4 = (float(q[i]) if len(q) > i else 0.0 for i in (1, 2, 3, 4))
    if q4 == 0:
        q4 = 1.0
    extra = ((t - 3) / (4 * t)) * (q3 / q4) * max(q1 - ((t - 3) / (2 * (t - 1))) * q2 * q3 / q4, 0.0)
    return s + extra, f0 + extra


def jackknife1(t, s_obs, q):
    f0 = float(q[1]) * (t - 1) / t
    return s_obs + f0, f0


def jackknife2(t, s_obs, q):
    q1, q2 = float(q[1]), float(q[2])
    f0 = q1 * (2 * t - 3) / t - q2 * (t - 2) ** 2 / (t * (t - 1))
    f0 = max(f0, 0.0)
    return s_obs + f0, f0


def lognormal_interval_unseen(f0, var):
    """Chao's log-normal 95% interval for the unseen count, which keeps the lower end at or above zero."""
    if f0 <= 0 or var <= 0:
        return 0.0, 0.0
    c = math.exp(Z95 * math.sqrt(math.log(1 + var / (f0 * f0))))
    return f0 / c, f0 * c


def estimate_all(incidence):
    t, s_obs, q = frequency_counts(incidence)
    s_c2, var_c2, f0_c2 = chao2_bc(t, s_obs, q)
    lo, hi = lognormal_interval_unseen(f0_c2, var_c2)
    s_i, f0_i = ichao2(t, s_obs, q)
    s_j1, f0_j1 = jackknife1(t, s_obs, q)
    s_j2, f0_j2 = jackknife2(t, s_obs, q)
    return {
        "T": t, "S_obs": s_obs, "Q1": int(q[1]), "Q2": int(q[2]),
        "Q3": int(q[3]) if len(q) > 3 else 0, "Q4": int(q[4]) if len(q) > 4 else 0,
        "chao2_unseen": f0_c2, "chao2_var": var_c2, "chao2_lognormal_lo": lo, "chao2_lognormal_hi": hi,
        "ichao2_unseen": f0_i, "jack1_unseen": f0_j1, "jack2_unseen": f0_j2,
    }


def cluster_bootstrap(incidence, clusters, n_boot, seed, estimator="chao2_unseen"):
    """Resample clusters (files) with replacement; return the estimator's value per resample.

    incidence covers every individual in the cohort, detected or not, so a resample draws
    whole files whether or not their methods were detected."""
    m = np.asarray(incidence, dtype=np.int64)
    clusters = np.asarray(clusters)
    ids, inv = np.unique(clusters, return_inverse=True)
    rows_by = [np.flatnonzero(inv == i) for i in range(len(ids))]
    rng = np.random.default_rng(seed)
    out = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, len(ids), len(ids))
        rows = np.concatenate([rows_by[i] for i in pick])
        out[b] = estimate_all(m[rows])[estimator]
    return out
