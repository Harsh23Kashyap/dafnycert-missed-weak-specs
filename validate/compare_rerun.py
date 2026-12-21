"""Compare a clean rerun of the sealed extension with the original run, field by field.

PROTOCOL.md (Rerun tolerance): the extension is deterministic given the seeds, so every number
must be identical. Only wall-clock fields are excluded.

Usage: python validate/compare_rerun.py <original dir> <rerun dir> <out rerun.json> <command> [<command> ...]
"""
import hashlib
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUDED = {"started", "finished", "t"}


def walk(a, b, path, compared, diffs):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in EXCLUDED:
                continue
            p = f"{path}.{k}" if path else k
            if k not in a or k not in b:
                diffs.append({"field": p, "original": a.get(k, "<absent>"), "rerun": b.get(k, "<absent>")})
                continue
            walk(a[k], b[k], p, compared, diffs)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            diffs.append({"field": path, "original": f"length {len(a)}", "rerun": f"length {len(b)}"})
            return
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}[{i}]", compared, diffs)
    else:
        compared.append(path)
        # exact: same type class and same value (floats bit-identical through repr)
        if type(a) is not type(b) or repr(a) != repr(b):
            diffs.append({"field": path, "original": a, "rerun": b})


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    orig, rerun, out, commands = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    if os.path.exists(out):
        sys.exit(f"refusing to overwrite {out}")
    compared, diffs = [], []
    a = json.load(open(os.path.join(orig, "extension.json")))
    b = json.load(open(os.path.join(rerun, "extension.json")))
    walk(a, b, "", compared, diffs)
    pa = [json.loads(l) for l in open(os.path.join(orig, "progress.jsonl"))]
    pb = [json.loads(l) for l in open(os.path.join(rerun, "progress.jsonl"))]
    walk({"progress": pa}, {"progress": pb}, "", compared, diffs)
    rec = {
        "label": "clean rerun",
        "environment": ("fresh uv venv built from environment/uv.lock into environment/rerun-1/.venv with UV_NO_CACHE=1; "
                        "PYTHONPYCACHEPREFIX set to an empty directory, PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1, "
                        "python -B; new run directory; same sealed runner and inputs"),
        "commands": commands,
        "original": os.path.relpath(os.path.abspath(orig), PKG),
        "rerun": os.path.relpath(os.path.abspath(rerun), PKG),
        "inputs": {os.path.relpath(os.path.abspath(p), PKG): sha256(p) for p in
                   (os.path.join(orig, "extension.json"), os.path.join(rerun, "extension.json"))},
        "compared": compared,
        "n_compared": len(compared),
        "excluded_fields": sorted(EXCLUDED),
        "tolerances": {"all compared fields": "exact (PROTOCOL.md, Rerun tolerance)"},
        "matched": not diffs,
        "differences": diffs,
    }
    with open(out, "x") as fh:
        json.dump(rec, fh, indent=1)
    print(json.dumps({"matched": rec["matched"], "n_compared": len(compared), "n_differences": len(diffs)}))


if __name__ == "__main__":
    main()
