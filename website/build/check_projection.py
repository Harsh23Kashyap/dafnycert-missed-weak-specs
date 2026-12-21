"""Compare every field in dist/data.json back to claims.json, the run record, the Table 5 replay and build/cases.json,
and check that every number the built page prints inside a [data-claim] span is one of that claim's display values.
Exit 1 on any difference."""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
DIST = os.path.join(HERE, "..", "dist")


def load(path):
    with open(path) as f:
        return json.load(f)


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    data = load(os.path.join(DIST, "data.json"))
    problems = []
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the data")

    claims = {c["id"]: c for c in load(os.path.join(PKG, "claims.json"))["claims"]}
    if [c["id"] for c in data["claims"]] != list(claims):
        problems.append("claim ids or order differ from claims.json")
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src or src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")

    prov = data["provenance"]
    record = load(os.path.join(PKG, prov["record"]))
    if sha256(os.path.join(PKG, prov["record"])) != prov["record_sha256"]:
        problems.append("run record hash differs")
    if sha256(os.path.join(PKG, prov["table5"])) != prov["table5_sha256"]:
        problems.append("Table 5 replay hash differs")
    cases = load(os.path.join(HERE, "cases.json"))
    if prov["cases"] != cases["source"]:
        problems.append("case source digests differ from build/cases.json")
    if data["deployed"] != cases["deployed"]:
        problems.append("deployed operator list differs")

    for name, cohort in data["cohorts"].items():
        rec, cs = record[name], cases["cohorts"][name]
        if cohort["operators"] != cs["operators"] or cohort["operators"] != rec["operators"]:
            problems.append(f"{name}: operators differ")
        for k, v in cohort["summary"].items():
            if rec[k] != v:
                problems.append(f"{name}: summary field {k} differs from the run record")
        if len(cohort["methods"]) != len(cs["methods"]):
            problems.append(f"{name}: method count differs")
        for row, m in zip(cohort["methods"], cs["methods"]):
            want = [m["file"], m["method"], int(m["weak"]), int(m["e1"]), m.get("detecting", []), m.get("generated", []),
                    m.get("alive", 0), m.get("inputs", 0), m.get("status") or "none"]
            if row[:9] != want:
                problems.append(f"{name}: row {m['file']} {m['method']} differs")
                break

    t5 = load(os.path.join(PKG, prov["table5"]))
    for k in ("n_truth", "truth_weak", "rows", "differences_from_paper"):
        if data["table5"][k] != t5[k]:
            problems.append(f"table5 field {k} differs")

    sw = load(os.path.join(PKG, prov["sweep"]))
    if sha256(os.path.join(PKG, prov["sweep"])) != prov["sweep_sha256"]:
        problems.append("AMENDMENT-2 record hash differs")
    pa, pb = sw["part_a_supersets"], sw["part_b_random_12"]
    if data["sweep"]["overall"] != pa["overall"] or data["sweep"]["endpoints"] != pa["endpoints"]:
        problems.append("sweep overall or endpoints differ from the AMENDMENT-2 record")
    for k, v in data["sweep"]["by_size"].items():
        src = pa["by_size"][k]
        if v != {"sets": src["sets"], "chao2_percentiles": src["chao2_percentiles"], "share_interval_contains_M": src["share_interval_contains_M"]}:
            problems.append(f"sweep size {k} differs from the AMENDMENT-2 record")
    r = data["sweep"]["random_12"]
    if r["share"] != pb["all_draws"]["share"] or r["deployed"] != pb["deployed"] or r["draws"] != pb["draws"]:
        problems.append("random-12 summary differs from the AMENDMENT-2 record")

    html = open(os.path.join(DIST, "index.html"), encoding="utf-8").read()
    for cid, text in re.findall(r'<span data-claim="(C\d+)">([^<]*)</span>', html):
        if cid not in claims or text.strip() not in claims[cid]["display_values"]:
            problems.append(f"page prints '{text}' under {cid}, which is not one of its display values")

    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
