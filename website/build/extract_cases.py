"""Write build/cases.json: one row per certified method with the operators that generated a mutant for it and the
operators whose mutant had a witness, read from the shipped E1 records through the separately implemented validator's
loaders. It needs the unpacked artifact in the shared cache, so it runs once on this laptop; the build reads the
committed cases.json and checks it against the validated record.

Usage: python3 build/extract_cases.py
"""
import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "cases.json")


def load_validator():
    spec = importlib.util.spec_from_file_location("validate_extension", os.path.join(PKG, "validate", "validate_extension.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    v = load_validator()
    truth = v.load_truth()
    e1, e1_files = v.load_e1()
    cert_files = [os.path.join(v.CERT_DIR, f, n) for fs in v.COHORTS.values() for f in fs
                  for n in os.listdir(os.path.join(v.CERT_DIR, f)) if n.endswith(".dfy")]
    out = {
        "source": {
            "artifact": "Zenodo 10.5281/zenodo.23326759, 429.zip, .cache/dafnycert_weak and dataset/spec_certificates",
            "e1_files": len(e1_files), "e1_digest": v.dir_digest(e1_files),
            "certificate_files": len(cert_files), "certificate_digest": v.dir_digest(cert_files),
        },
        "deployed": v.DEPLOYED,
        "cohorts": {},
    }
    for cohort in v.COHORTS:
        keys = sorted(k for k, t in truth.items() if t["cohort"] == cohort)
        ops = sorted({op for k in keys if k in e1 for op in e1[k]["generated"]})
        col = {o: i for i, o in enumerate(ops)}
        rows = []
        for k in keys:
            r = e1.get(k)
            row = {"file": k[0], "method": k[1], "weak": truth[k]["label"] == "weak", "e1": r is not None}
            if r is not None:
                row.update({
                    "generated": [col[o] for o in r["generated"]],
                    "detecting": [col[o] for o in r["detecting"] if o in col],
                    "alive": r["num_alive"], "inputs": r["baseline_size"],
                    "inputs_empty": r["baseline_empty"], "status": r["status"],
                })
            rows.append(row)
        out["cohorts"][cohort] = {"operators": ops, "methods": rows}
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote", os.path.relpath(OUT, PKG), {c: len(d["methods"]) for c, d in out["cohorts"].items()})


if __name__ == "__main__":
    main()
