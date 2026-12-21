"""Discriminating-power simulation for the unseen-count endpoint.

Each weak specification i has a latent ease a_i ~ Normal(mu, sigma); operator j has an offset b_j
taken from the development slice's per-operator detection rates. Detection is Bernoulli with
p_ij = logistic(a_i + b_j). A share z of the population has p_ij = 0 for every operator (the
class no operator can expose). For each scenario the script reports how often the Chao2
log-normal 95% interval contains the true unseen count, how often it lies wholly below it, and
the median interval width.
"""
import argparse
import json

import numpy as np
from scipy.optimize import brentq

from src import capture


def expected_missed(mu, sigma, b, n, z, rng_draws):
    a = mu + sigma * rng_draws
    p = 1 / (1 + np.exp(-(a[:, None] + b[None, :])))
    miss = np.prod(1 - p, axis=1).mean()
    return n * (z + (1 - z) * miss)


def simulate(b, n, target_missed, z, sigma, reps, seed):
    rng = np.random.default_rng(seed)
    draws = rng.standard_normal(20000)
    if n * z > target_missed:
        return None
    mu = brentq(lambda m: expected_missed(m, sigma, b, n, z, draws) - target_missed, -15, 15)
    cover = below = 0
    widths, est, truth = [], [], []
    for _ in range(reps):
        n_zero = rng.binomial(n, z)
        a = mu + sigma * rng.standard_normal(n - n_zero)
        p = 1 / (1 + np.exp(-(a[:, None] + b[None, :])))
        m = (rng.random(p.shape) < p).astype(int)
        m = np.vstack([m, np.zeros((n_zero, len(b)), dtype=int)])
        true_unseen = int((m.sum(axis=1) == 0).sum())
        e = capture.estimate_all(m)
        lo, hi = e["chao2_lognormal_lo"], e["chao2_lognormal_hi"]
        cover += lo <= true_unseen <= hi
        below += hi < true_unseen
        widths.append(hi - lo)
        est.append(e["chao2_unseen"])
        truth.append(true_unseen)
    return {"z": z, "sigma": sigma, "mu": round(mu, 3), "reps": reps,
            "coverage": cover / reps, "interval_below_truth": below / reps,
            "median_width": float(np.median(widths)), "median_estimate": float(np.median(est)),
            "median_truth": float(np.median(truth))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--operator-rates", required=True, help="JSON list of per-operator detection rates")
    ap.add_argument("--n", type=int, default=431)
    ap.add_argument("--missed", type=float, default=27)
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=20261209)
    a = ap.parse_args()
    rates = np.clip(np.array(json.load(open(a.operator_rates))), 1e-4, 1 - 1e-4)
    b = np.log(rates / (1 - rates))
    b = b - b.mean()
    rows = []
    for z in (0.0, 0.03, 0.05):
        for sigma in (1.0, 2.0, 3.0):
            r = simulate(b, a.n, a.missed, z, sigma, a.reps, a.seed)
            if r:
                rows.append(r)
                print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
