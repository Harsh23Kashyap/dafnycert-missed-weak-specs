"""Sealed runner for the unseen-count study (PROTOCOL.md). Refuses to start if the seal is broken and
refuses to overwrite an earlier run directory.

Usage: run_extension.py <run_name>     (writes results/extension/<run_name>/)
"""
import json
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

WORKSPACE = os.path.join(ROOT, "cache", "datasets", "zenodo-23326759-dafnycert", "image", "rootfs", "workspace")
SEEDS = [20261209, 20261210, 20261211, 20261212, 20261213]
N_BOOT = 2000
DEPLOYED = ["AOD", "CAS", "CBE", "CES", "CIR", "COI", "INC", "LVR", "SAR", "VDL", "VER", "VSR"]
COHORTS = {
    "selection_set": {"cache_prefix": "Sample", "folders": ["Sample"], "expected_detected_weak": 404,
                      "expected_weak": 431, "role": "primary"},
    "dafny_synthesis": {"cache_prefix": "dafny_synthesis",
                        "folders": ["dafny_synthesis__RQ1-GPT4", "dafny_synthesis__RQ2-GPT4",
                                    "dafny_synthesis__RQ3-GPT4", "dafny_synthesis__RQ3-PaLM2"],
                        "expected_detected_weak": 50, "expected_weak": 51, "role": "secondary, development-exposed"},
}


def reachable(summary):
    """Class (a): the run had at least one admissible input and at least one alive mutant."""
    if not summary or summary.get("status") != "success":
        return False
    return bool(summary.get("admissible_inputs")) and not summary.get("baseline_empty") and bool(summary.get("num_alive"))


def classify(lo, hi, truth, reach_count):
    if lo <= truth <= hi:
        return "O1" if hi - lo <= 2 * truth else "inconclusive"
    if hi < truth:
        return "O2" if lo <= reach_count <= hi else "O3"
    return "O4"


def boot_summary(m, files, estimator):
    vals = np.concatenate([capture.cluster_bootstrap(m, files, N_BOOT, s, estimator) for s in SEEDS])
    per_seed = [list(np.percentile(capture.cluster_bootstrap(m, files, N_BOOT, s, estimator), [2.5, 97.5]))
                for s in SEEDS]
    return {"pooled_2.5": float(np.percentile(vals, 2.5)), "pooled_97.5": float(np.percentile(vals, 97.5)),
            "per_seed": per_seed, "resamples": int(len(vals))}


def analyse(name, spec, progress):
    rec = incidence.load_e1(os.path.join(WORKSPACE, ".cache", "dafnycert_weak"), spec["cache_prefix"])
    truth = incidence.truth_labels(os.path.join(WORKSPACE, "dataset", "spec_certificates"), spec["folders"])
    keys = sorted(truth)
    m, ops, summaries = incidence.matrix(rec, keys)
    weak = np.array([truth[k] == "weak" for k in keys])
    det = m.sum(axis=1) > 0
    files = np.array([k[0] for k in keys])
    missed = [k for k, w, d in zip(keys, weak, det) if w and not d]
    reach = sum(reachable(summaries.get(k)) for k in missed)
    out = {"cohort": name, "role": spec["role"], "methods": len(keys), "files": int(len(set(files))),
           "e1_records": len(rec), "methods_without_e1_record": sum(k not in rec for k in keys),
           "certified_weak": int(weak.sum()), "detected": int(det.sum()),
           "detected_strong": int((det & ~weak).sum()), "true_missed": len(missed),
           "missed_reachable_class_a": int(reach), "missed_unreachable_class_b": len(missed) - int(reach),
           "operators": ops, "missed_methods": [list(k) for k in missed],
           "check_detected_weak_matches_paper": int((det & weak).sum()) == spec["expected_detected_weak"],
           "check_weak_matches_paper": int(weak.sum()) == spec["expected_weak"]}
    est = capture.estimate_all(m)
    out["all_operators"] = est
    out["outcome"] = classify(est["chao2_lognormal_lo"], est["chao2_lognormal_hi"], len(missed), reach)
    out["abs_error"] = {k: abs(est[k] - len(missed)) for k in ("chao2_unseen", "ichao2_unseen", "jack1_unseen", "jack2_unseen")}
    out["abs_error"]["naive_zero"] = len(missed)
    integrity.append_progress(progress, {"cohort": name, "step": "point estimates", "t": time.time()})
    out["bootstrap_chao2"] = boot_summary(m, files, "chao2_unseen")
    out["bootstrap_jack1"] = boot_summary(m, files, "jack1_unseen")
    integrity.append_progress(progress, {"cohort": name, "step": "bootstrap", "t": time.time()})
    cols = [j for j, o in enumerate(ops) if o in DEPLOYED]
    sub = m[:, cols]
    sub_det = sub.sum(axis=1) > 0
    e12 = capture.estimate_all(sub)
    out["deployed_12_operators"] = {"operators_present": [ops[j] for j in cols], "detected": int(sub_det.sum()),
                                    "true_missed": int((weak & ~sub_det).sum()), "estimates": e12}
    return out


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    problems = integrity.check_seal(PKG)
    if problems:
        sys.exit(f"seal broken, refusing to run: {problems}")
    run_dir = os.path.join(PKG, "results", "extension", sys.argv[1])
    if os.path.exists(run_dir):
        sys.exit(f"{run_dir} exists; results are never overwritten")
    os.makedirs(run_dir)
    progress = os.path.join(run_dir, "progress.jsonl")
    results = {"started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "seeds": SEEDS, "n_boot_per_seed": N_BOOT}
    for name, spec in COHORTS.items():
        results[name] = analyse(name, spec, progress)
        primary = spec["role"] == "primary"
        if primary and not results[name]["check_detected_weak_matches_paper"]:
            results["stopped"] = "primary cohort detected-weak count differs from the paper's 404; see Failure handling"
            break
    results["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    with integrity.open_new(os.path.join(run_dir, "extension.json"), "x") as f:
        json.dump(results, f, indent=1, default=float)
    print(json.dumps({k: (v.get("outcome") if isinstance(v, dict) else v) for k, v in results.items()}))


if __name__ == "__main__":
    main()
