"""Sealed runner for the full-corpus baseline (PROTOCOL.md, Validation scope): re-score Table 5 from the
shipped runs, then recheck all 4,401 shipped certificates with the artifact's validator under Dafny
4.11.0 arm64. Refuses to start if the seal is broken and refuses to overwrite an earlier run.

Usage: run_baseline.py <run_name> [--skip-recheck]
"""
import json
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(PKG))
sys.path.insert(0, PKG)
sys.path.insert(0, os.path.join(ROOT, "toolkit"))

from prt import integrity  # noqa: E402
from src import table5  # noqa: E402

WORKSPACE = os.path.join(ROOT, "cache", "datasets", "zenodo-23326759-dafnycert", "image", "rootfs", "workspace")
REPORTED = {
    "DafnyCert": {"weak_cert": 3055, "weak_heur": 292, "strong_cert": 515, "strong_heur": 32, "tp": 3286, "fp": 61,
                  "tn": 526, "fn": 21, "unk_fp": 0, "unk_fn": 16, "mcc": 0.9004, "mcc_clean": 0.9226},
    "VEB-Check": {"weak_cert": 0, "weak_heur": 3195, "strong_cert": 453, "strong_heur": 0, "tp": 3087, "fp": 108,
                  "tn": 453, "fn": 0, "unk_fp": 26, "unk_fn": 236, "mcc": 0.6569, "mcc_clean": 0.8837},
    "ProofPulse": {"weak_cert": 0, "weak_heur": 3040, "strong_cert": 0, "strong_heur": 805, "tp": 2873, "fp": 167,
                   "tn": 412, "fn": 393, "unk_fp": 8, "unk_fn": 57, "mcc": 0.4881, "mcc_clean": 0.5228},
}


def compare(ours):
    diffs = []
    for sysname, rep in REPORTED.items():
        row = ours["rows"][sysname]
        for k, v in rep.items():
            got = round(row[k], 4) if k.startswith("mcc") else row[k]
            if got != v:
                diffs.append({"system": sysname, "field": k, "reported": v, "ours": got})
    if ours["clean_subset"] != 3570:
        diffs.append({"field": "clean_subset", "reported": 3570, "ours": ours["clean_subset"]})
    return diffs


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    problems = integrity.check_seal(PKG)
    if problems:
        sys.exit(f"seal broken, refusing to run: {problems}")
    run_dir = os.path.join(PKG, "results", "baseline", sys.argv[1])
    if os.path.exists(run_dir):
        sys.exit(f"{run_dir} exists; results are never overwritten")
    os.makedirs(run_dir)
    ours = table5.table5(WORKSPACE)
    ours["differences_from_paper"] = compare(ours)
    with integrity.open_new(os.path.join(run_dir, "table5.json"), "x") as f:
        json.dump(ours, f, indent=1)
    print("table5 differences:", ours["differences_from_paper"])
    if "--skip-recheck" in sys.argv:
        return
    rc = integrity.run_with_receipt(
        [os.path.join(PKG, "scripts", "validator_env.sh"), "dataset/spec_certificates", "--concurrency", "12"],
        os.path.join(run_dir, "recheck-receipt.json.gz"), timeout=4 * 3600)
    tail = (rc["stdout"] or "").strip().splitlines()[-3:]
    with integrity.open_new(os.path.join(run_dir, "recheck-summary.json"), "x") as f:
        json.dump({"returncode": rc["returncode"], "seconds": rc["seconds"], "tail": tail,
                   "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, f, indent=1)
    print("\n".join(tail))


if __name__ == "__main__":
    main()
