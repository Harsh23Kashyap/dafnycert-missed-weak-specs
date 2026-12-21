"""AMENDMENT-2 runner: operator-set sensitivity of the unseen-count estimate on the Selection Set.

Part A enumerates every superset of the 12 deployed operators inside the 34 E1 operators (2^22 sets).
Part B draws 100,000 random 12-operator sets. Both use the sealed E1 matrix builder (src/incidence.py),
the sealed estimators (src/capture.py) and the sealed outcome rule (scripts/run_extension.py).

Usage: run_amendment2.py <run_name>     (writes results/extension/<run_name>/)
"""
import json
import math
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PKG))
sys.path.insert(0, PKG)
sys.path.insert(0, os.path.join(ROOT, "toolkit"))

from prt import integrity  # noqa: E402
from src import capture, incidence  # noqa: E402
from scripts.run_extension import COHORTS, DEPLOYED, WORKSPACE, classify, reachable  # noqa: E402

SEAL_A2 = "results/freeze-amendment-2.json"
STREAM_RANDOM = 20261214
STREAM_CHECK = 20261215
N_RANDOM = 100_000
N_CHECK = 2_000
CHUNK = 1 << 18
Z95 = capture.Z95
PCT = [0, 2.5, 25, 50, 75, 97.5, 100]


def chao2_vec(t, s_obs, q1, q2):
    """Vectorized bias-corrected Chao2 (same formulas as capture.chao2_bc) and log-normal interval."""
    t = t.astype(float)
    q1 = q1.astype(float)
    q2 = q2.astype(float)
    a = (t - 1) / t
    f0 = a * q1 * (q1 - 1) / (2 * (q2 + 1))
    var = (a * q1 * (q1 - 1) / (2 * (q2 + 1))
           + a * a * q1 * (2 * q1 - 1) ** 2 / (4 * (q2 + 1) ** 2)
           + a * a * q1 * q1 * q2 * (q1 - 1) ** 2 / (4 * (q2 + 1) ** 4))
    ok = (f0 > 0) & (var > 0)
    safe_f0 = np.where(ok, f0, 1.0)
    c = np.exp(Z95 * np.sqrt(np.log1p(np.where(ok, var, 0.0) / (safe_f0 * safe_f0))))
    lo = np.where(ok, f0 / c, 0.0)
    hi = np.where(ok, f0 * c, 0.0)
    jack1 = q1 * (t - 1) / t
    return f0, lo, hi, jack1


def classify_vec(lo, hi, truth, reach):
    """The sealed rule of scripts/run_extension.classify, vectorized; returns string labels."""
    inside = (lo <= truth) & (truth <= hi)
    below = hi < truth
    out = np.full(lo.shape, "O4", dtype=object)
    out[inside & (hi - lo <= 2 * truth)] = "O1"
    out[inside & (hi - lo > 2 * truth)] = "inconclusive"
    out[below & (lo <= reach) & (reach <= hi)] = "O2"
    out[below & ~((lo <= reach) & (reach <= hi))] = "O3"
    return out


def wilson(k, n):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + Z95 ** 2 / n
    centre = (p + Z95 ** 2 / (2 * n)) / d
    half = Z95 * math.sqrt(p * (1 - p) / n + Z95 ** 2 / (4 * n * n)) / d
    return [centre - half, centre + half]


def pct(x):
    return {str(p): float(v) for p, v in zip(PCT, np.percentile(x, PCT))} if len(x) else {}


def counts(labels):
    u, c = np.unique(labels, return_counts=True)
    return {str(a): int(b) for a, b in zip(u, c)}


def load():
    spec = COHORTS["selection_set"]
    rec = incidence.load_e1(os.path.join(WORKSPACE, ".cache", "dafnycert_weak"), spec["cache_prefix"])
    truth = incidence.truth_labels(os.path.join(WORKSPACE, "dataset", "spec_certificates"), spec["folders"])
    keys = sorted(truth)
    m, ops, summaries = incidence.matrix(rec, keys)
    weak = np.array([truth[k] == "weak" for k in keys])
    reach = np.array([reachable(summaries.get(k)) for k in keys])
    return keys, m, ops, weak, reach


def part_a(m, ops, weak, reach, progress):
    dcols = [j for j, o in enumerate(ops) if o in DEPLOYED]
    ecols = [j for j, o in enumerate(ops) if o not in DEPLOYED]
    assert len(dcols) == 12 and len(ecols) == 22
    k12 = m[:, dcols].sum(axis=1)
    det_all = m.sum(axis=1) > 0
    s_obs = int((k12 > 0).sum())
    missed = weak & (k12 == 0)
    M = int(missed.sum())
    reach_count = int((missed & reach).sum())
    checks = {"every_superset_detects_same": bool(np.array_equal(k12 > 0, det_all)),
              "S_obs": s_obs, "M": M, "class_a": reach_count,
              "detected_strong": int(((k12 > 0) & ~weak).sum())}
    # bit b of a mask means extra operator ecols[b] is in the set
    bits = (m[:, ecols] * (1 << np.arange(22, dtype=np.int64))).sum(axis=1)
    r1 = bits[k12 == 1]
    r2 = bits[k12 == 2]
    n_sets = 1 << 22
    sizes = np.arange(12, 35)
    f0_bins = np.arange(0, 101)
    hist = np.zeros((len(sizes), len(f0_bins)), dtype=np.int64)
    per_size = {int(s): {"f0": [], "jack1": [], "labels": []} for s in sizes}
    endpoints = {}
    for start in range(0, n_sets, CHUNK):
        masks = np.arange(start, min(start + CHUNK, n_sets), dtype=np.int64)
        q1 = np.zeros(len(masks), dtype=np.int64)
        q2 = np.zeros(len(masks), dtype=np.int64)
        for b in r1:
            x = masks & b
            q1 += x == 0
            q2 += (x != 0) & ((x & (x - 1)) == 0)
        for b in r2:
            q2 += (masks & b) == 0
        pop = np.zeros(len(masks), dtype=np.int64)
        for j in range(22):
            pop += (masks >> j) & 1
        t = 12 + pop
        f0, lo, hi, j1 = chao2_vec(t, s_obs, q1, q2)
        lab = classify_vec(lo, hi, M, reach_count)
        for s in sizes:
            sel = t == s
            if sel.any():
                per_size[int(s)]["f0"].append(f0[sel])
                per_size[int(s)]["jack1"].append(j1[sel])
                per_size[int(s)]["labels"].append(lab[sel])
        b = np.clip(np.floor(f0).astype(np.int64), 0, 100)
        np.add.at(hist, (t - 12, b), 1)
        for name, mk in (("deployed_12", 0), ("all_34", n_sets - 1)):
            if start <= mk < start + CHUNK:
                i = mk - start
                endpoints[name] = {"T": int(t[i]), "Q1": int(q1[i]), "Q2": int(q2[i]), "chao2_unseen": float(f0[i]),
                                   "chao2_lognormal_lo": float(lo[i]), "chao2_lognormal_hi": float(hi[i]),
                                   "jack1_unseen": float(j1[i]), "outcome": str(lab[i])}
    integrity.append_progress(progress, {"part": "A", "step": "sweep", "t": time.time()})
    by_size = {}
    all_f0, all_lab = [], []
    for s in sizes:
        f0 = np.concatenate(per_size[int(s)]["f0"])
        j1 = np.concatenate(per_size[int(s)]["jack1"])
        lab = np.concatenate(per_size[int(s)]["labels"])
        all_f0.append(f0)
        all_lab.append(lab)
        cov = int(np.isin(lab, ["O1", "inconclusive"]).sum())
        by_size[int(s)] = {"sets": int(len(f0)), "chao2_percentiles": pct(f0), "jack1_median": float(np.median(j1)),
                           "interval_contains_M": cov, "share_interval_contains_M": cov / len(f0),
                           "outcomes": counts(lab)}
    all_f0 = np.concatenate(all_f0)
    all_lab = np.concatenate(all_lab)
    cov = int(np.isin(all_lab, ["O1", "inconclusive"]).sum())
    overall = {"sets": int(len(all_f0)), "chao2_percentiles": pct(all_f0), "interval_contains_M": cov,
               "share_interval_contains_M": cov / len(all_f0), "outcomes": counts(all_lab),
               "share_O1": counts(all_lab).get("O1", 0) / len(all_f0)}
    # direct recomputation of a random sample through the sealed estimator
    rng = np.random.default_rng(STREAM_CHECK)
    sample = rng.integers(0, n_sets, N_CHECK)
    worst = 0.0
    for mk in sample:
        cols = dcols + [ecols[j] for j in range(22) if (mk >> j) & 1]
        e = capture.estimate_all(m[:, cols])
        q1 = np.array([int(((m[:, cols].sum(axis=1)) == 1).sum())])
        q2 = np.array([int(((m[:, cols].sum(axis=1)) == 2).sum())])
        f0, lo, hi, _ = chao2_vec(np.array([len(cols)]), s_obs, q1, q2)
        worst = max(worst, abs(e["chao2_unseen"] - f0[0]), abs(e["chao2_lognormal_lo"] - lo[0]),
                    abs(e["chao2_lognormal_hi"] - hi[0]))
    checks["direct_recompute_sets"] = N_CHECK
    checks["direct_recompute_max_abs_diff"] = worst
    integrity.append_progress(progress, {"part": "A", "step": "checks", "t": time.time()})
    return {"population": "supersets of the deployed 12 inside the 34 E1 operators", "extra_operators": [ops[j] for j in ecols],
            "checks": checks, "endpoints": endpoints, "by_size": by_size, "overall": overall,
            "histogram": {"rows_set_size": [int(s) for s in sizes], "cols_chao2_floor": [int(b) for b in f0_bins],
                          "note": "column 100 holds every estimate of 100 or more", "counts": hist.tolist()}}


def part_b(m, ops, weak, reach, progress):
    n_ops = len(ops)
    rng = np.random.default_rng(STREAM_RANDOM)
    draws = np.array([rng.choice(n_ops, 12, replace=False) for _ in range(N_RANDOM)])
    ind = np.zeros((N_RANDOM, n_ops), dtype=np.int64)
    ind[np.arange(N_RANDOM)[:, None], draws] = 1
    res = {k: np.empty(N_RANDOM) for k in ("S_obs", "M", "class_a", "Q1", "Q2", "f0", "lo", "hi", "jack1", "strong")}
    for start in range(0, N_RANDOM, 10_000):
        sl = slice(start, start + 10_000)
        k = m @ ind[sl].T  # methods by draws
        det = k > 0
        res["S_obs"][sl] = det.sum(axis=0)
        und_weak = weak[:, None] & ~det
        res["M"][sl] = und_weak.sum(axis=0)
        res["class_a"][sl] = (und_weak & reach[:, None]).sum(axis=0)
        res["strong"][sl] = (det & ~weak[:, None]).sum(axis=0)
        res["Q1"][sl] = (k == 1).sum(axis=0)
        res["Q2"][sl] = (k == 2).sum(axis=0)
    f0, lo, hi, j1 = chao2_vec(np.full(N_RANDOM, 12), res["S_obs"], res["Q1"], res["Q2"])
    res["f0"], res["lo"], res["hi"], res["jack1"] = f0, lo, hi, j1
    lab = classify_vec(lo, hi, res["M"], res["class_a"])
    integrity.append_progress(progress, {"part": "B", "step": "draws", "t": time.time()})
    dep = [j for j, o in enumerate(ops) if o in DEPLOYED]
    kd = m[:, dep].sum(axis=1)
    d_s = int((kd > 0).sum())
    d_m = int((weak & (kd == 0)).sum())
    d_q1 = int((kd == 1).sum())
    d_q2 = int((kd == 2).sum())
    df0, dlo, dhi, _ = chao2_vec(np.array([12]), d_s, np.array([d_q1]), np.array([d_q2]))
    d_err = abs(df0[0] - d_m)

    def summary(sel):
        n = int(sel.sum())
        cov = int((sel & (lo <= res["M"]) & (res["M"] <= hi)).sum())
        return {"draws": n, "interval_contains_own_M": cov, "share": cov / n if n else None,
                "share_wilson95": wilson(cov, n), "outcomes": counts(lab[sel]),
                "S_obs_percentiles": pct(res["S_obs"][sel]), "M_percentiles": pct(res["M"][sel]),
                "Q1_percentiles": pct(res["Q1"][sel]), "chao2_percentiles": pct(f0[sel]),
                "error_percentiles": pct((f0 - res["M"])[sel]),
                "share_estimate_below_M": float(((f0 < res["M"]) & sel).sum() / n) if n else None}

    allsel = np.ones(N_RANDOM, dtype=bool)
    covers = res["S_obs"] == d_s
    uniq = len({tuple(sorted(r)) for r in draws.tolist()})
    out = {"draws": N_RANDOM, "unique_sets": uniq, "resampling_stream": STREAM_RANDOM,
           "detected_strong_max": int(res["strong"].max()),
           "all_draws": summary(allsel), "draws_keeping_all_404": summary(covers),
           "deployed": {"S_obs": d_s, "M": d_m, "Q1": d_q1, "Q2": d_q2, "chao2_unseen": float(df0[0]),
                        "lo": float(dlo[0]), "hi": float(dhi[0]), "abs_error": float(d_err)},
           "deployed_position": {
               "share_draws_S_obs_at_or_below": float((res["S_obs"] <= d_s).mean()),
               "share_draws_Q1_at_or_below": float((res["Q1"] <= d_q1).mean()),
               "share_draws_chao2_at_or_below": float((f0 <= df0[0]).mean()),
               "share_draws_abs_error_at_or_below": float((np.abs(f0 - res["M"]) <= d_err).mean())}}
    integrity.append_progress(progress, {"part": "B", "step": "summary", "t": time.time()})
    return out


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    problems = integrity.check_seal(PKG) + integrity.check_seal(PKG, SEAL_A2)
    if problems:
        sys.exit(f"seal broken, refusing to run: {problems}")
    run_dir = os.path.join(PKG, "results", "extension", sys.argv[1])
    if os.path.exists(run_dir):
        sys.exit(f"{run_dir} exists; results are never overwritten")
    os.makedirs(run_dir)
    progress = os.path.join(run_dir, "progress.jsonl")
    out = {"started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "amendment": "AMENDMENT-2.md"}
    keys, m, ops, weak, reach = load()
    out["matrix"] = {"methods": len(keys), "operators": ops, "certified_weak": int(weak.sum())}
    integrity.append_progress(progress, {"step": "matrix loaded", "t": time.time()})
    out["part_a_supersets"] = part_a(m, ops, weak, reach, progress)
    out["part_b_random_12"] = part_b(m, ops, weak, reach, progress)
    out["part_c_transfer_set"] = {"ran": False, "reason": "12-operator records stop at the first confirmed witness; see AMENDMENT-2.md Part C"}
    a = out["part_a_supersets"]["overall"]
    b = out["part_b_random_12"]["all_draws"]
    out["reading_rules"] = {
        "A_share_O1": a["share_O1"], "A_operator_set_dependent": a["share_O1"] < 0.5,
        "B_share_contains_own_M": b["share"], "B_property_of_chosen_cover": b["share"] < 0.5}
    out["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    with integrity.open_new(os.path.join(run_dir, "amendment2.json"), "x") as f:
        json.dump(out, f, indent=1, default=float)
    print(json.dumps(out["reading_rules"]))
    print(json.dumps(out["part_a_supersets"]["endpoints"]))


if __name__ == "__main__":
    main()
