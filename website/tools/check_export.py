"""Check an estimate record downloaded from the bench.

Usage: python3 website/tools/check_export.py <record.json> [data.json]

It confirms the record names the data it came from (package version, data sha256, known claim ids), then recomputes
every count and estimate for both operator sets from the per-method rows in data.json, with its own implementation of
the formulas, and compares them. Exit 0 when everything matches, 1 otherwise.
"""
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
Z975 = 1.959963984540054
TOL = 1e-9


def find_data(arg):
    if arg:
        return arg
    for rel in ("../dist/data.json", "../public/data.json"):
        path = os.path.join(HERE, rel)
        if os.path.exists(path):
            return path
    sys.exit("data.json not found: build the site first")


def unseen(t, counts):
    freq = {k: 0 for k in (1, 2, 3, 4)}
    for c in counts:
        if c in freq:
            freq[c] += 1
    q1, q2, q3, q4 = freq[1], freq[2], freq[3], freq[4]
    shrink = (t - 1) / t
    f0 = shrink * q1 * (q1 - 1) / (2 * (q2 + 1))
    var = (f0 + shrink ** 2 * q1 * (2 * q1 - 1) ** 2 / (4 * (q2 + 1) ** 2)
           + shrink ** 2 * q1 ** 2 * q2 * (q1 - 1) ** 2 / (4 * (q2 + 1) ** 4))
    lo = hi = 0.0
    if f0 > 0 and var > 0:
        k = math.exp(Z975 * math.sqrt(math.log(1 + var / f0 ** 2)))
        lo, hi = f0 / k, f0 * k
    d4 = q4 or 1
    ichao = f0 + (t - 3) / (4 * t) * (q3 / d4) * max(q1 - (t - 3) / (2 * (t - 1)) * q2 * q3 / d4, 0.0)
    return {"T": t, "S_obs": len(counts), "Q1": q1, "Q2": q2, "Q3": q3, "Q4": q4, "chao2_unseen": f0,
            "chao2_lognormal_lo": lo, "chao2_lognormal_hi": hi, "ichao2_unseen": ichao,
            "jack1_unseen": q1 * (t - 1) / t,
            "jack2_unseen": max(0.0, q1 * (2 * t - 3) / t - q2 * (t - 2) ** 2 / (t * (t - 1)))}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    record = json.load(open(sys.argv[1]))
    sets = record.get("sets")
    if not isinstance(sets, dict) or set(sets) != {"a", "b"}:
        print("FAIL estimate record must contain exactly operator sets a and b")
        sys.exit(1)
    data = json.load(open(find_data(sys.argv[2] if len(sys.argv) > 2 else None)))
    problems = []

    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data.json does not match its own data_sha256")
    if record.get("schema") != 1 or record.get("kind") != "dafnycert-unseen-estimate":
        problems.append("not an estimate record")
    if record.get("data_sha256") != data["data_sha256"]:
        problems.append("record was made from different data")
    if record.get("package_version") != data["package_version"]:
        problems.append("package version differs")
    ids = {c["id"] for c in data["claims"]}
    if not record.get("claim_ids") or not set(record["claim_ids"]) <= ids:
        problems.append("unknown or missing claim ids")

    cohort = data["cohorts"].get(record.get("cohort"))
    if cohort is None:
        problems.append("unknown cohort")
    else:
        ops = cohort["operators"]
        for name, s in sorted(record.get("sets", {}).items()):
            if any(o not in ops for o in s["operators"]) or len(set(s["operators"])) != len(s["operators"]):
                problems.append(f"set {name}: operator names not in this cohort")
                continue
            chosen = {ops.index(o) for o in s["operators"]}
            if len(chosen) < 2:
                problems.append(f"set {name}: fewer than 2 operators")
                continue
            counts = [len([i for i in row[4] if i in chosen]) for row in cohort["methods"]]
            want = unseen(len(chosen), [c for c in counts if c])
            want["true_missed"] = sum(1 for row, c in zip(cohort["methods"], counts) if row[2] and c == 0)
            want["missed_within_reach"] = sum(row[9] for row, c in zip(cohort["methods"], counts) if row[2] and c == 0)
            for key, value in want.items():
                got = s.get(key)
                if got is None or abs(got - value) > TOL:
                    problems.append(f"set {name}: {key} is {got}, recomputed {value}")
        case = record.get("selected_case")
        if case:
            rows = [r for r in cohort["methods"] if r[0] == case["file"] and r[1] == case["method"]]
            if len(rows) != 1:
                problems.append("selected case is not in the cohort")
            else:
                for name, key in (("a", "detecting_in_a"), ("b", "detecting_in_b")):
                    chosen = set(record["sets"][name]["operators"])
                    if sorted(case[key]) != sorted(ops[i] for i in rows[0][4] if ops[i] in chosen):
                        problems.append(f"selected case: {key} differs")

    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else "PASS", f"({len(record.get('sets', {}))} operator sets recomputed)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
