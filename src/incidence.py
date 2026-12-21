"""Build the method-by-operator witness matrix of the E1 run from the shipped weak-mode cache.

E1 is the weak track with every operator and no early stop (`--confirm-weak --gather-timing-data`).
Each cache record lists the method's mutants and, per alive mutant, whether the input search found a
divergence (`witness_candidate_checks[].witness_found`). The operator is the three-letter code in the
mutant file name (for example `task_id_66__149-306_LBI_.dfy`). An operator detects a method when at
least one of its mutants has witness_found true.
"""
import glob
import json
import os
import re

import numpy as np

E1_OPTIONS = "--confirm-weak --gather-timing-data"
OP = re.compile(r"__[0-9-]+_([A-Z]{3})_")


def operator_of(mutant_name):
    m = OP.search(mutant_name)
    if not m:
        raise ValueError(f"no operator code in {mutant_name}")
    return m.group(1)


def load_e1(cache_dir, dataset_prefix):
    """Return {(relative_path, method): record} for E1 records whose dataset starts with dataset_prefix."""
    out = {}
    for p in sorted(glob.glob(os.path.join(cache_dir, "*.json"))):
        with open(p) as f:
            r = json.load(f)
        if r.get("run_options") != E1_OPTIONS or not r["dataset"].startswith(dataset_prefix):
            continue
        key = (r["relative_path"], r["method_name"])
        if key in out:
            raise ValueError(f"two E1 records for {key}")
        out[key] = r
    return out


def method_summary(r):
    pl = r.get("payload") or {}
    generated = {operator_of(m["name"]) for m in pl.get("mutants", [])}
    alive = {operator_of(m["name"]) for m in pl.get("mutants", []) if not m.get("is_killed")}
    detected = {operator_of(c["mutant"]) for c in pl.get("witness_candidate_checks", []) if c.get("witness_found")}
    return {
        "generated_ops": sorted(generated), "alive_ops": sorted(alive), "detected_ops": sorted(detected),
        "num_alive": pl.get("num_alive"), "admissible_inputs": pl.get("witness_baseline_size"),
        "baseline_empty": pl.get("witness_baseline_empty"), "status": r.get("status"),
        "stopped_reason": pl.get("stopped_reason"),
    }


def truth_labels(cert_dir, folders):
    """Certified label per (relative_path, method) from certificate file names <stem>__<method>__<kind>.dfy."""
    out = {}
    for folder in folders:
        for p in glob.glob(os.path.join(cert_dir, folder, "*.dfy")):
            name = os.path.basename(p)[:-4]
            stem, method, kind = name.rsplit("__", 2)
            label = {"witness_weak": "weak", "proved_strong": "strong"}[kind]
            out[(f"{folder}/{stem}.dfy", method)] = label
    return out


def matrix(records, keys):
    """0/1 matrix rows = keys (methods, detected or not), columns = operators seen generating mutants."""
    summaries = {k: method_summary(records[k]) for k in keys if k in records}
    ops = sorted({o for s in summaries.values() for o in s["generated_ops"]})
    col = {o: j for j, o in enumerate(ops)}
    m = np.zeros((len(keys), len(ops)), dtype=np.int64)
    for i, k in enumerate(keys):
        for o in summaries.get(k, {}).get("detected_ops", []):
            m[i, col[o]] = 1
    return m, ops, summaries
