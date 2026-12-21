"""Compare every clean-rerun output with its original, field by field (PROTOCOL.md, Rerun tolerance: exact).

Pairs (original, rerun, files):
  primary extension   results/extension/primary-1      results/extension/primary-rerun-2      extension.json, progress.jsonl
  AMENDMENT-2         results/extension/amendment-2-1  results/extension/amendment-2-rerun-1  amendment2.json, progress.jsonl
  Table 5 re-score    results/baseline/full-1          results/baseline/full-rerun-1          table5.json
Only wall-clock fields are excluded. Floats must be bit-identical (compared through repr).

Usage: python validate/compare_reruns.py <out rerun.json> <environment text> <command> [<command> ...]
"""
import hashlib
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUDED = {"started", "finished", "t"}
PAIRS = [
    ("primary extension", "results/extension/primary-1", "results/extension/primary-rerun-2", ["extension.json", "progress.jsonl"]),
    ("AMENDMENT-2", "results/extension/amendment-2-1", "results/extension/amendment-2-rerun-1", ["amendment2.json", "progress.jsonl"]),
    ("Table 5 re-score", "results/baseline/full-1", "results/baseline/full-rerun-1", ["table5.json"]),
]


def load(path):
    if path.endswith(".jsonl"):
        return [json.loads(line) for line in open(path)]
    return json.load(open(path))


def walk(a, b, path, compared, diffs):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in EXCLUDED:
                continue
            p = f"{path}.{k}"
            if k not in a or k not in b:
                diffs.append({"field": p, "original": a.get(k, "<absent>"), "rerun": b.get(k, "<absent>")})
            else:
                walk(a[k], b[k], p, compared, diffs)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            diffs.append({"field": path, "original": f"length {len(a)}", "rerun": f"length {len(b)}"})
            return
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}[{i}]", compared, diffs)
    else:
        compared.append(path)
        if type(a) is not type(b) or repr(a) != repr(b):
            diffs.append({"field": path, "original": a, "rerun": b})


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    out, env, commands = sys.argv[1], sys.argv[2], sys.argv[3:]
    if os.path.exists(out):
        sys.exit(f"refusing to overwrite {out}")
    compared, diffs, pairs, inputs = [], [], [], {}
    for label, orig, rerun, files in PAIRS:
        c0, d0 = len(compared), len(diffs)
        for f in files:
            pa, pb = os.path.join(PKG, orig, f), os.path.join(PKG, rerun, f)
            inputs[f"{orig}/{f}"] = sha256(pa)
            inputs[f"{rerun}/{f}"] = sha256(pb)
            walk(load(pa), load(pb), f"{rerun}/{f}", compared, diffs)
        pairs.append({"label": label, "original": orig, "rerun": rerun, "files": files,
                      "n_compared": len(compared) - c0, "n_differences": len(diffs) - d0})
    rec = {"label": "clean rerun", "environment": env, "commands": commands, "pairs": pairs, "inputs": inputs,
           "compared": compared, "n_compared": len(compared), "excluded_fields": sorted(EXCLUDED),
           "tolerances": {"all compared fields": "exact (PROTOCOL.md, Rerun tolerance)"},
           "matched": not diffs, "differences": diffs}
    with open(out, "x") as fh:
        json.dump(rec, fh, indent=1)
    print(json.dumps({"matched": rec["matched"], "n_compared": len(compared), "n_differences": len(diffs),
                      "pairs": [(p["label"], p["n_compared"], p["n_differences"]) for p in pairs]}))


if __name__ == "__main__":
    main()
