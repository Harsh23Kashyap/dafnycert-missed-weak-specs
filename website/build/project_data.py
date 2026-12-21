"""Write public/data.json from validated results only.

It stops when a validation did not pass, when a file a validation hashed has changed, when build/cases.json was read
from different E1 records or certificates than the validator saw, or when the estimates recomputed here from the
per-method rows differ from the sealed run record.
"""
import hashlib
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "..", "public", "data.json")
RECORD = "results/extension/primary-1/extension.json"
TABLE5 = "results/baseline/full-1/table5.json"
SWEEP = "results/extension/amendment-2-1/amendment2.json"
Z975 = 1.959963984540054
TOL = 1e-9


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def check_input_hash(rel, expected, validation):
    actual = sha256(os.path.join(PKG, rel))
    if actual == expected:
        return
    if rel in ("PROTOCOL.md", "AMENDMENT-2.md"):
        record = load("PUBLICATION_DOCUMENTS.json")
        assert record.get("schema") == 1 and record.get("scope") == "path-redacted-protocol-documents"
        entry = record.get("files", {}).get(rel, {})
        if entry.get("original_sha256") == expected and entry.get("release_sha256") == actual:
            print(f"Verified path-redacted document: {rel}; historical seal not revalidated")
            return
    raise AssertionError(f"{rel} changed after {validation}")


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def estimates(t, counts):
    """Incidence estimators of the unseen count from the detection count of each detected method."""
    q = {k: sum(1 for c in counts if c == k) for k in (1, 2, 3, 4)}
    q1, q2, q3, q4 = q[1], q[2], q[3], q[4]
    a = (t - 1) / t
    f0 = a * q1 * (q1 - 1) / (2 * (q2 + 1))
    var = (f0 + a * a * q1 * (2 * q1 - 1) ** 2 / (4 * (q2 + 1) ** 2)
           + a * a * q1 * q1 * q2 * (q1 - 1) ** 2 / (4 * (q2 + 1) ** 4))
    if f0 > 0 and var > 0:
        c = math.exp(Z975 * math.sqrt(math.log(1 + var / (f0 * f0))))
        lo, hi = f0 / c, f0 * c
    else:
        lo = hi = 0.0
    q4d = q4 if q4 else 1
    ichao = f0 + ((t - 3) / (4 * t)) * (q3 / q4d) * max(q1 - ((t - 3) / (2 * (t - 1))) * q2 * q3 / q4d, 0.0)
    jack1 = q1 * (t - 1) / t
    jack2 = max(0.0, q1 * (2 * t - 3) / t - q2 * (t - 2) ** 2 / (t * (t - 1)))
    return {"T": t, "S_obs": len(counts), "Q1": q1, "Q2": q2, "Q3": q3, "Q4": q4, "chao2_unseen": f0,
            "chao2_var": var, "chao2_lognormal_lo": lo, "chao2_lognormal_hi": hi, "ichao2_unseen": ichao,
            "jack1_unseen": jack1, "jack2_unseen": jack2}


def reachable(m):
    return bool(m["e1"] and m["status"] == "success" and m["inputs"] and m["inputs_empty"] is False and m["alive"])


def same(a, b):
    if isinstance(a, float) or isinstance(b, float):
        return abs(a - b) <= TOL
    return a == b


def check_cohort(name, cases, rec):
    ops = cases["operators"]
    assert ops == rec["operators"], f"{name}: operator list differs from the record"
    rows = cases["methods"]
    weak = [m for m in rows if m["weak"]]
    det = [m for m in rows if m.get("detecting")]
    missed = [m for m in weak if not m.get("detecting")]
    assert len(rows) == rec["methods"] and len(weak) == rec["certified_weak"], name
    assert len(det) == rec["detected"] and len(missed) == rec["true_missed"], name
    assert [[m["file"], m["method"]] for m in missed] == rec["missed_methods"], f"{name}: missed list differs"
    assert sum(reachable(m) for m in missed) == rec["missed_reachable_class_a"], name
    est = estimates(len(ops), [len(m["detecting"]) for m in det])
    for k, v in est.items():
        assert same(v, rec["all_operators"][k]), f"{name}: {k} {v} != {rec['all_operators'][k]}"
    dep = [i for i, o in enumerate(ops) if o in rec["deployed_12_operators"]["operators_present"]]
    dcounts = [len([i for i in m.get("detecting", []) if i in dep]) for m in rows]
    est12 = estimates(len(dep), [c for c in dcounts if c])
    for k, v in est12.items():
        assert same(v, rec["deployed_12_operators"]["estimates"][k]), f"{name} deployed: {k}"


def main():
    validations = sorted(f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json"))
    assert validations, "no validation results"
    cases = json.load(open(os.path.join(HERE, "cases.json")))
    unchecked = set()
    for name in validations:
        rec = load(os.path.join("results", name))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            if rel.startswith("E1 records (706 files"):
                assert digest == cases["source"]["e1_digest"], f"cases.json was not read from the E1 records {name} saw"
            elif rel.startswith("certificate file names"):
                assert digest == cases["source"]["certificate_digest"], f"cases.json certificates differ from {name}"
            elif os.path.isfile(os.path.join(PKG, rel)):
                check_input_hash(rel, digest, name)
            else:
                assert rel not in ("PROTOCOL.md", "AMENDMENT-2.md"), f"required document missing: {rel}"
                # a count or an artifact file outside the package (the Table 5 runs, the Sample E1 subset): the
                # validator checked it, and nothing on the page is read from it
                unchecked.add(rel)
    validation = load("results/extension-validation.json")
    assert validation["record"] == RECORD
    record = load(RECORD)
    rerun = load("results/rerun.json")
    assert rerun["matched"] is True and rerun["differences"] in (0, []), "the clean rerun did not match"
    for cohort in ("selection_set", "dafny_synthesis"):
        check_cohort(cohort, cases["cohorts"][cohort], record[cohort])

    sweep_val = load("results/amendment-2-validation.json")
    assert sweep_val["record"] == SWEEP and sweep_val["passed"] is True
    sweep = load(SWEEP)
    pa, pb = sweep["part_a_supersets"], sweep["part_b_random_12"]
    assert pa["checks"]["every_superset_detects_same"] is True and pa["checks"]["M"] == record["selection_set"]["true_missed"]
    rv = sweep_val["recomputed"]["part_a_overall"]
    assert rv["sets"] == pa["overall"]["sets"] and rv["interval_contains_M"] == pa["overall"]["interval_contains_M"]
    for end, rec_key in (("all_34", "all_operators"), ("deployed_12", None)):
        mine = pa["endpoints"][end]
        ref = record["selection_set"][rec_key] if rec_key else record["selection_set"]["deployed_12_operators"]["estimates"]
        assert same(mine["chao2_unseen"], ref["chao2_unseen"]), f"sweep endpoint {end} differs from the run record"

    table5 = load(TABLE5)
    claims = load("claims.json")["claims"]
    text = json.dumps(cases)
    assert not re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", text), "an email address in the case data"

    data = {
        "schema": 1,
        "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "display_values")} for c in claims],
        "provenance": {
            "record": RECORD, "record_sha256": sha256(os.path.join(PKG, RECORD)),
            "validation": "results/extension-validation.json", "validation_checks": validation["n_checks"],
            "validation_failed": validation["n_failed"], "rerun_matched": rerun["matched"],
            "cases": cases["source"], "table5": TABLE5, "table5_sha256": sha256(os.path.join(PKG, TABLE5)),
            "sweep": SWEEP, "sweep_sha256": sha256(os.path.join(PKG, SWEEP)),
            "sweep_validation": "results/amendment-2-validation.json", "sweep_validation_checks": sweep_val["n_checks"],
            "inputs_not_hash_checked_here": sorted(unchecked),
        },
        "sweep": {
            "M": pa["checks"]["M"], "S_obs": pa["checks"]["S_obs"], "sets": pa["overall"]["sets"],
            "overall": pa["overall"], "endpoints": pa["endpoints"],
            "by_size": {k: {"sets": v["sets"], "chao2_percentiles": v["chao2_percentiles"],
                            "share_interval_contains_M": v["share_interval_contains_M"]}
                        for k, v in sorted(pa["by_size"].items(), key=lambda kv: int(kv[0]))},
            "random_12": {"draws": pb["draws"], "keeping_all_404": pb["draws_keeping_all_404"]["draws"],
                          "share": pb["all_draws"]["share"], "share_wilson95": pb["all_draws"]["share_wilson95"],
                          "M_percentiles": pb["all_draws"]["M_percentiles"], "chao2_percentiles": pb["all_draws"]["chao2_percentiles"],
                          "deployed": pb["deployed"], "deployed_position": pb["deployed_position"]},
        },
        "deployed": cases["deployed"],
        "cohorts": {},
        "table5": {"n_truth": table5["n_truth"], "truth_weak": table5["truth_weak"], "rows": table5["rows"],
                   "differences_from_paper": table5["differences_from_paper"]},
    }
    for cohort in ("selection_set", "dafny_synthesis"):
        c, r = cases["cohorts"][cohort], record[cohort]
        data["cohorts"][cohort] = {
            "operators": c["operators"],
            "summary": {k: r[k] for k in ("role", "methods", "files", "certified_weak", "detected", "detected_strong",
                                          "true_missed", "missed_reachable_class_a", "missed_unreachable_class_b",
                                          "methods_without_e1_record", "outcome", "all_operators", "abs_error",
                                          "bootstrap_chao2", "bootstrap_jack1", "deployed_12_operators")},
            # row layout matches MethodRow in src/data.ts; the last field marks a method the run reached
            "methods": [[m["file"], m["method"], int(m["weak"]), int(m["e1"]), m.get("detecting", []),
                         m.get("generated", []), m.get("alive", 0), m.get("inputs", 0), m.get("status") or "none",
                         int(reachable(m))]
                        for m in c["methods"]],
        }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, separators=(",", ":"), sort_keys=True)
    print("wrote", os.path.relpath(OUT, PKG), os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
